"""Verify or package Xray Core DevKit, or migrate a legacy source installation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
MANIFEST = 'devkit-manifest.json'
LEGACY_MANIFEST = 'legacy-1x-manifest.json'
STATE = '.local/workspace/devkit-install.json'
BEGIN = '<!-- xray-core-devkit:begin -->'
END = '<!-- xray-core-devkit:end -->'
LEGACY_PREFIXES = ('.agents/', '.codex/agents/', 'docs/', 'examples/')
LEGACY_BLOCKS = ('AGENTS.md', '.gitignore')
LEGACY_SETTINGS = ('.codex/config.toml', '.codex/hooks.json', '.local/workspace/context.json')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def installed_sha(data):
    # The distribution is LF-pinned. A target checkout can legitimately expand
    # text to CRLF through its own Git settings; this is not a local code edit.
    return sha(data.replace(b'\r\n', b'\n'))


def relative(value):
    if not isinstance(value, str) or not value or '\\' in value or ':' in value:
        raise ValueError('Expected a relative POSIX path')
    p = PurePosixPath(value)
    if p.is_absolute() or any(x in ('', '.', '..') or x.endswith((' ', '.')) for x in value.split('/')):
        raise ValueError('Unsafe distribution path: ' + value)
    if any(ord(c) < 32 for c in value):
        raise ValueError('Control character in distribution path')
    return p.as_posix()


def plain(root, value):
    """Do not follow user symlinks, reparse points or aliased files."""
    path = root / relative(value)
    for item in [root, *[root.joinpath(*path.relative_to(root).parts[:i])
                         for i in range(1, len(path.relative_to(root).parts) + 1)]]:
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Refusing linked or reparse path: ' + str(item))
        if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise ValueError('Refusing aliased file: ' + str(item))
    if not path.resolve().is_relative_to(root):
        raise ValueError('Path escapes selected root')
    return path


def public_files(root=ROOT):
    """Deliberate public allowlist; host state and Git ancestry never enter it."""
    files = []
    for folder in ('.agents', '.codex/agents', 'docs', 'examples', 'dependencies', 'tests'):
        base = root / folder
        if base.is_dir():
            for path in sorted(base.rglob('*')):
                rel = path.relative_to(root).as_posix()
                if '__pycache__' in path.parts or path.suffix == '.pyc':
                    continue
                if path.is_file():
                    plain(root, rel)
                    if any(part in {'.local', '.private', '.git', 'node_modules', '.codex-remote-attachments'}
                           for part in path.relative_to(root).parts):
                        raise ValueError('Host/private data inside public payload: ' + rel)
                    if path.name.lower() in {'auth.json', 'credentials.json', '.env'} or path.name.startswith('.env.'):
                        raise ValueError('Credential filename inside public payload: ' + rel)
                    if rel in {'.agents/project.json', '.agents/public-export.json',
                               '.agents/metrics/modules.json', '.agents/metrics/source-size.json',
                               '.agents/metrics/shared-integration.json'}:
                        raise ValueError('Project-specific input inside public payload: ' + rel)
                    files.append(rel)
    for name in ('devkit.py', 'audit.py', 'README.md', 'README.ru.md', 'README.zh-CN.md',
                 'LICENSE', 'NOTICE', 'THIRD_PARTY_NOTICES.md', 'AGENTS.md', '.gitignore', '.gitattributes', LEGACY_MANIFEST):
        if (root / name).is_file():
            plain(root, name)
            files.append(name)
    return sorted(set(files))


def build_manifest(root=ROOT):
    return {'schema': 1, 'name': 'xray-core-devkit',
            'files': {p: sha((root / p).read_bytes()) for p in public_files(root)}}


def read_manifest(root=ROOT):
    value = json.loads((root / MANIFEST).read_text(encoding='utf-8'))
    if value.get('schema') != 1 or value.get('name') != 'xray-core-devkit' or not value.get('files'):
        raise ValueError('Unsupported or empty devkit manifest')
    seen = set()
    for name, digest in value['files'].items():
        relative(name)
        if name.casefold() in seen or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('Invalid or aliased manifest entry')
        seen.add(name.casefold())
    return value


def verify(root=ROOT):
    expected = read_manifest(root)
    actual = build_manifest(root)
    if expected != actual:
        changed = sorted(p for p in expected['files'].keys() | actual['files'].keys()
                         if expected['files'].get(p) != actual['files'].get(p))
        raise ValueError('Public manifest mismatch: ' + ', '.join(changed))
    return expected


def atomic_write(path, data):
    """Keep old bytes intact if a write is interrupted before replacement."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix='.devkit-', suffix='.tmp', dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def tracked_files(target):
    command = ['git', '--no-optional-locks', '--no-pager', '--no-replace-objects', '-c', 'core.fsmonitor=false',
               '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(target)]
    for name in ('GIT_DIR', 'GIT_COMMON_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
                 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE'):
        if os.environ.get(name):
            raise ValueError('Clear the repository-specific Git setting ' + name)

    def git(*args):
        result = subprocess.run([*command, *args], capture_output=True, check=False, timeout=20,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode:
            raise ValueError(result.stderr.decode('utf-8', errors='replace').strip())
        return result.stdout.decode('utf-8', errors='surrogateescape')

    if Path(git('rev-parse', '--show-toplevel').strip()).resolve() != target:
        raise ValueError('Select the root of the installed Xray Git checkout')
    # Check both snapshots. A staged removal does not transfer custody to DevKit.
    return {name.casefold() for name in (
        git('ls-files', '--cached', '-z') + git('ls-tree', '-r', '--name-only', '-z', 'HEAD')
    ).split('\0') if name}


def legacy_catalog(root):
    """Check published 1.x ownership separately from the target's mutable receipt."""
    data = plain(root.resolve(), LEGACY_MANIFEST).read_bytes()
    if read_manifest(root)['files'].get(LEGACY_MANIFEST) != sha(data):
        raise ValueError('Published 1.x catalog is missing from or differs from the DevKit manifest')
    catalog = json.loads(data)
    if catalog.get('schema') != 1 or not catalog.get('release_manifests'):
        raise ValueError('Unsupported published 1.x catalog')
    return catalog


def receipt(target, state_path):
    try:
        state = json.loads(state_path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise ValueError('No legacy DevKit receipt at ' + str(state_path)) from None
    if (not isinstance(state, dict) or state.get('schema') not in (1, 2)
            or not isinstance(state.get('target'), str) or Path(state['target']) != target):
        raise ValueError('Legacy receipt belongs to another checkout or uses an unsupported schema')
    if state['schema'] == 2:
        if state.get('status') != 'MIGRATED':
            raise ValueError('Unsupported migration receipt')
        return state
    for key in ('files', 'blocks'):
        values = state.get(key)
        if not isinstance(values, dict):
            raise ValueError('Invalid legacy receipt field: ' + key)
        seen = set()
        for name, digest in values.items():
            relative(name)
            if (name.casefold() in seen or not isinstance(digest, str)
                    or not re.fullmatch('[0-9a-f]{64}', digest)):
                raise ValueError('Invalid or aliased legacy receipt entry: ' + name)
            seen.add(name.casefold())
            if key == 'files' and (not name.startswith(LEGACY_PREFIXES)
                                   or any(part.lower() in {'.git', '.local', '.private'}
                                          for part in PurePosixPath(name).parts)):
                raise ValueError('Invalid legacy payload path: ' + name)
        if key == 'blocks' and set(values) != set(LEGACY_BLOCKS):
            raise ValueError('Invalid legacy managed blocks')
    return state


def without_managed_block(data, digest):
    """Return exact surrounding bytes or None if the existing block was changed."""
    begin, end = BEGIN.encode(), END.encode()
    if begin not in data and end not in data:
        return data
    if data.count(begin) != 1 or data.count(end) != 1:
        return None
    start = data.index(begin)
    stop = data.index(end) + len(end)
    if not (start == 0 or data[start - 1:start] == b'\n'):
        return None
    if installed_sha(data[start:stop]) != digest:
        return None
    if data[stop:stop + 2] == b'\r\n':
        stop += 2
    elif data[stop:stop + 1] == b'\n':
        stop += 1
    elif stop != len(data):
        return None
    return data[:start] + data[stop:]


def migrate(target, *, apply=False, root=ROOT):
    """Retire the legacy source-local copy using its installed file hashes."""
    selected = target.absolute()
    target = selected.resolve()
    if selected != target or target == root.resolve():
        raise ValueError('Select a direct path to the separate, installed Xray checkout')
    module = plain(target, 'go.mod')
    if (not module.is_file() or not re.search(r'^module\s+github\.com/xtls/xray-core\s*$',
                                               module.read_text(encoding='utf-8'), re.M)):
        raise ValueError('Target is not an Xray Go module')
    tracked = tracked_files(target)
    state_path = plain(target, STATE)
    state = receipt(target, state_path)
    if state['schema'] == 2:
        return {**state, 'status': 'ALREADY_MIGRATED'}

    catalog = legacy_catalog(root)
    remove = {}
    rewrite = {}
    preserved = {}
    for name, digest in sorted(state['files'].items()):
        if digest not in catalog['files'].get(name, ()):
            preserved[name] = 'no matching published 1.x file'
            continue
        path = plain(target, name)
        if not path.exists():
            continue
        relatives = (PurePosixPath(name), *PurePosixPath(name).parents)
        if any(item.as_posix().casefold() in tracked for item in relatives):
            preserved[name] = 'tracked by Git'
        elif not path.is_file():
            preserved[name] = 'now a non-file'
        else:
            data = path.read_bytes()
            if installed_sha(data) == digest:
                remove[name] = data
            else:
                preserved[name] = 'locally changed'
    for name, digest in sorted(state['blocks'].items()):
        if digest not in catalog['blocks'].get(name, ()):
            preserved[name] = 'no matching published 1.x block'
            continue
        path = plain(target, name)
        if not path.exists():
            continue
        if not path.is_file():
            preserved[name] = 'now a non-file'
            continue
        data = path.read_bytes()
        cleaned = without_managed_block(data, digest)
        if cleaned is None:
            preserved[name] = 'changed or ambiguous managed block'
        elif cleaned != data:
            if name == '.gitignore':
                # Keep legacy settings and the local receipt out of Git status.
                preserved[name] = 'retained ignore rules for local settings'
            else:
                rewrite[name] = (data, cleaned)
    settings = [name for name in LEGACY_SETTINGS if os.path.lexists(target / name)]
    report = {'schema': 2, 'status': 'MIGRATED' if apply else 'PLANNED', 'target': str(target),
              'remove': sorted(remove), 'rewrite': sorted(rewrite), 'preserved': preserved,
              'settings_to_review': settings}
    if not apply:
        return report
    # Check all paths before the first change. Leave the v1 receipt in place
    # until completion so an interrupted run can resume from existing bytes.
    for name, original in [*remove.items(), *((n, pair[0]) for n, pair in rewrite.items())]:
        if plain(target, name).read_bytes() != original:
            raise ValueError('Path changed during migration planning: ' + name)
    for name, (original, cleaned) in rewrite.items():
        path = plain(target, name)
        if path.read_bytes() != original:
            raise ValueError('Managed block changed during migration: ' + name)
        atomic_write(path, cleaned)
    for name, original in remove.items():
        path = plain(target, name)
        if path.read_bytes() != original:
            raise ValueError('Managed file changed during migration: ' + name)
        path.unlink()
    atomic_write(state_path, (json.dumps(report, indent=2) + '\n').encode('utf-8'))
    return report


def archive(output, root=ROOT):
    root = root.resolve()
    manifest_data = plain(root, MANIFEST).read_bytes()
    manifest = verify(root)
    if json.loads(manifest_data) != manifest:
        raise ValueError('DevKit manifest changed during packaging')
    output = output.absolute()
    if os.path.lexists(output):
        raise ValueError('Archive already exists; select a new output path')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.devkit-package-', dir=output.parent) as staging:
        candidate = Path(staging) / 'archive.zip'
        with zipfile.ZipFile(candidate, 'x', compression=zipfile.ZIP_DEFLATED) as handle:
            for name, digest in manifest['files'].items():
                data = plain(root, name).read_bytes()
                if sha(data) != digest:
                    raise ValueError('Public file changed during packaging: ' + name)
                handle.writestr('xray-core-devkit/' + name, data)
            handle.writestr('xray-core-devkit/' + MANIFEST, manifest_data)
        digest = sha(candidate.read_bytes())
        # Publish the complete archive and refuse a destination created meanwhile.
        # POSIX rename would replace it. Windows rename already refuses that case.
        if os.name == 'nt':
            os.rename(candidate, output)
        else:
            os.link(candidate, output)
    return {'status': 'PACKAGED', 'output': str(output),
            'files': len(manifest['files']) + 1, 'sha256': digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('manifest', help='Regenerate hashes after reviewing public files')
    sub.add_parser('verify', help='Verify the complete public distribution')
    migration = sub.add_parser('migrate', help='Retire a legacy copy in an existing Xray checkout')
    migration.add_argument('--target', type=Path, required=True)
    mode = migration.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true', help='Preview retirement (default)')
    mode.add_argument('--apply', action='store_true', help='Apply the legacy retirement')
    package = sub.add_parser('package')
    package.add_argument('--output', type=Path, default=ROOT / '.local/dist/xray-core-devkit.zip')
    args = parser.parse_args()
    if args.action == 'manifest':
        value = build_manifest()
        atomic_write(ROOT / MANIFEST, (json.dumps(value, indent=2) + '\n').encode('utf-8'))
        result = {'status': 'MANIFEST_WRITTEN', 'files': len(value['files'])}
    elif args.action == 'verify':
        result = {'status': 'VERIFIED', 'files': len(verify()['files'])}
    elif args.action == 'package':
        result = archive(args.output)
    else:
        result = migrate(args.target, apply=args.apply)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print('DEVKIT_REFUSED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
