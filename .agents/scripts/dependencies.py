"""Install and inspect pinned Xray analysis tools in an explicit local directory."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

from resource_guard import run, plain_path

ROOT = Path(__file__).resolve().parents[2]
LOCKS = Path(__file__).resolve().parents[1] / 'dependencies'
FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
OPTIONAL = ('deadcode', 'gitnexus', 'repomix', 'ast-grep')
PACKAGE_ENTRYPOINTS = {
    'gitnexus': 'dist/cli/index.js',
    'repomix': 'bin/repomix.cjs',
    'ast-grep': 'ast-grep.exe' if os.name == 'nt' else 'ast-grep',
}


def metadata():
    value = json.loads((LOCKS / 'analysis-lock.json').read_text(encoding='utf-8'))
    if value.get('schema') != 1:
        raise ValueError('Unsupported dependency lock')
    return value


def safe_file(path):
    path = plain_path(path)
    if path.exists():
        information = path.lstat()
        if not stat.S_ISREG(information.st_mode) or information.st_nlink != 1:
            raise ValueError('Dependency file must be regular and unaliased: ' + str(path))
    return path


def npm_command(node):
    npm = shutil.which('npm.cmd' if os.name == 'nt' else 'npm')
    candidates = [Path(node).parent / 'node_modules/npm/bin/npm-cli.js']
    if npm:
        candidates.extend([Path(npm).parent / 'node_modules/npm/bin/npm-cli.js',
                           Path(npm).resolve().parent.parent / 'lib/node_modules/npm/bin/npm-cli.js'])
        if os.name != 'nt':
            candidates.append(Path(npm).resolve())
    for candidate in candidates:
        if candidate.is_file():
            return [str(node), str(candidate)]
    raise RuntimeError('npm-cli.js is unavailable; install Node with npm')


def selection(extras):
    unknown = set(extras or ()) - set(OPTIONAL)
    if unknown:
        raise ValueError('Unknown optional tools: ' + ', '.join(sorted(unknown)))
    return ('gopls', *(name for name in OPTIONAL if name in (extras or ())))


def executable(tools, name):
    return tools / 'bin' / (name + ('.exe' if os.name == 'nt' else ''))


def go_identity(go, binary, command_path):
    """Read compiled module metadata without running the installed binary."""
    if not go or not binary.is_file():
        return None
    env = {**os.environ, 'GOTOOLCHAIN': 'local', 'GOWORK': 'off'}
    result = run([go, 'version', '-m', str(binary)], env=env, cwd=ROOT,
                 stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8',
                 timeout=15, creationflags=FLAGS)
    if result.returncode:
        return None
    fields = [line.strip().split() for line in result.stdout.splitlines()[1:]]
    if ['path', command_path] not in fields:
        return None
    for field in fields:
        if (len(field) >= 3 and field[0] == 'mod'
                and (command_path == field[1] or command_path.startswith(field[1] + '/'))):
            return field[2]
    return None


def installed(tools, extras=()):
    locks = metadata()
    selected = selection(extras)
    tools = plain_path(tools)
    go = shutil.which('go')
    result = {'tools': str(tools), 'selected': list(selected), 'go_tools': {}, 'npm': {}}
    for name in selected:
        if name in locks['go_tools']:
            command_path, expected = locks['go_tools'][name].rsplit('@', 1)
            binary = safe_file(executable(tools, name))
            actual = go_identity(go, binary, command_path)
            result['go_tools'][name] = {
                'exists': binary.is_file(), 'path': str(binary),
                'expected': expected, 'actual': actual, 'matches': actual == expected,
            }
            continue
        specification = locks['npm'][name]
        destination = tools / name
        package = destination / 'node_modules' / specification['package']
        package_json = package / 'package.json'
        try:
            actual = json.loads(package_json.read_text(encoding='utf-8')).get('version')
        except (FileNotFoundError, json.JSONDecodeError):
            actual = None
        entrypoint = package / PACKAGE_ENTRYPOINTS[name]
        if name == 'ast-grep':
            entrypoint = safe_file(executable(tools, name))
        pinned = all((destination / filename).is_file()
                     and (destination / filename).read_bytes() == (LOCKS / name / filename).read_bytes()
                     for filename in ('package.json', 'package-lock.json'))
        result['npm'][name] = {
            'expected': specification['version'], 'actual': actual, 'path': str(entrypoint),
            'matches': actual == specification['version'] and pinned and entrypoint.is_file(),
        }
    result['status'] = 'READY' if all(
        entry['matches'] for key in ('go_tools', 'npm') for entry in result[key].values()) else 'INCOMPLETE'
    return result


def atomic_copy(source, destination, *, executable_file=False):
    """An interrupted copy leaves either the previous complete file or the pinned bytes."""
    destination = safe_file(destination)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.xray-deps-', delete=False) as handle:
            temporary = Path(handle.name)
            with source.open('rb') as original:
                shutil.copyfileobj(original, handle)
            handle.flush()
            os.fsync(handle.fileno())
        if executable_file and os.name != 'nt':
            temporary.chmod(0o755)
        os.replace(temporary, destination)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def provision(tools, extras=()):
    locks = metadata()
    selected = selection(extras)
    tools = tools.absolute()
    plain_path(tools)
    if tools != tools.resolve():
        raise ValueError('Tools root must be a direct canonical path')
    go = shutil.which('go')
    if not go:
        raise RuntimeError('Install Go first; see docs/DEPENDENCIES.md')
    selected_go = [name for name in selected if name in locks['go_tools']]
    selected_npm = [name for name in selected if name in locks['npm']]
    npm = None
    if selected_npm:
        node = shutil.which('node')
        if not node:
            raise RuntimeError('Install Node with npm for the selected optional tools; see docs/DEPENDENCIES.md')
        npm = npm_command(node)

    plain_path(tools / 'bin')
    for name in selected_go:
        safe_file(executable(tools, name))
    if 'ast-grep' in selected_npm:
        safe_file(executable(tools, 'ast-grep'))
    for name in selected_npm:
        destination = plain_path(tools / name)
        plain_path(destination / 'node_modules')
        for filename in ('package.json', 'package-lock.json'):
            target = safe_file(destination / filename)
            if target.exists() and target.read_bytes() != (LOCKS / name / filename).read_bytes():
                raise ValueError('Existing dependency metadata differs: ' + str(target))

    tools.mkdir(parents=True, exist_ok=True)
    (tools / 'bin').mkdir(exist_ok=True)
    env = {**os.environ, 'GOBIN': str(tools / 'bin'), 'GOWORK': 'off'}
    for name in selected_go:
        specification = locks['go_tools'][name]
        package, version = specification.rsplit('@', 1)
        if go_identity(go, executable(tools, name), package) != version:
            run([go, 'install', specification], env=env, cwd=ROOT, timeout=600, check=True,
                stdin=subprocess.DEVNULL, creationflags=FLAGS)
    for name in selected_npm:
        destination = tools / name
        destination.mkdir(exist_ok=True)
        for filename in ('package.json', 'package-lock.json'):
            target = destination / filename
            if not target.exists():
                atomic_copy(LOCKS / name / filename, target)
        # npm ci reconstructs a partially installed node_modules on retry.
        run([*npm, 'ci', '--no-audit', '--no-fund'], cwd=destination, timeout=900, check=True,
            stdin=subprocess.DEVNULL, creationflags=FLAGS)
    if 'ast-grep' in selected_npm:
        package = tools / 'ast-grep/node_modules/@ast-grep/cli'
        binary = package / PACKAGE_ENTRYPOINTS['ast-grep']
        if not binary.is_file():
            raise RuntimeError('Pinned ast-grep package did not provide its binary')
        atomic_copy(binary, executable(tools, 'ast-grep'), executable_file=True)
    return installed(tools, extras)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'status'])
    parser.add_argument('--tools', type=Path, required=True)
    optional = parser.add_mutually_exclusive_group()
    optional.add_argument('--with', dest='extras', action='append', choices=OPTIONAL, default=[],
                          help='Include one optional tool; may be repeated')
    optional.add_argument('--all', action='store_true', help='Include all optional tools')
    args = parser.parse_args(argv)
    extras = OPTIONAL if args.all else args.extras
    result = provision(args.tools, extras) if args.action == 'install' else installed(args.tools, extras)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'READY' else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print('DEPENDENCIES_REFUSED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
