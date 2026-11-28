"""Resolve Xray source independently from the installed DevKit."""
import os
from pathlib import Path
import shutil
import subprocess


MODULE = 'github.com/xtls/xray-core'
GIT_ENVIRONMENT = (
    'GIT_DIR', 'GIT_COMMON_DIR', 'GIT_WORK_TREE', 'GIT_IMPLICIT_WORK_TREE',
    'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
    'GIT_QUARANTINE_PATH', 'GIT_NAMESPACE', 'GIT_REPLACE_REF_BASE', 'GIT_GRAFT_FILE',
    'GIT_SHALLOW_FILE',
)


def validate_source_git_environment():
    for name in GIT_ENVIRONMENT:
        if name in os.environ:
            raise ValueError('Clear the repository-specific Git environment before selecting source: ' + name)


def git_environment():
    """Omit inherited per-command configuration from local source reads."""
    return {key: value for key, value in os.environ.items()
            if key not in {'GIT_CONFIG_COUNT', 'GIT_CONFIG_PARAMETERS'}
            and not key.startswith(('GIT_CONFIG_KEY_', 'GIT_CONFIG_VALUE_'))}


def git_command(*args, checkout, binary=None):
    validate_source_git_environment()
    executable = binary or shutil.which('git')
    if not executable:
        raise RuntimeError('Git executable unavailable')
    return [
        str(executable), '--no-optional-locks', '--no-pager', '--no-replace-objects',
        '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', '-c', 'core.fsmonitor=false',
        '-c', 'core.hooksPath=' + os.devnull, '-C', str(checkout), *args,
    ]


def checkout_git(*args, checkout, timeout=20, binary=None):
    result = subprocess.run(
        git_command(*args, checkout=checkout, binary=binary), stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding='utf-8', timeout=timeout, env=git_environment(),
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Git source check failed: ' + args[0])
    return result.stdout.strip()


def validate_source_checkout(path, *, binary=None):
    root = Path(path).resolve(strict=True)

    def git(*args):
        return checkout_git(*args, checkout=root, binary=binary)

    if not root.is_dir() or Path(git('rev-parse', '--show-toplevel')).resolve() != root:
        raise ValueError('Source must name the top level of an existing Xray Git checkout')
    if git('for-each-ref', '--count=1', '--format=%(refname)', 'refs/replace/'):
        raise ValueError('Source contains Git replacement refs')
    if (root / git('rev-parse', '--git-path', 'info/grafts')).exists():
        raise ValueError('Source contains Git grafts')
    go_mod = root / 'go.mod'
    if not go_mod.is_file() or go_mod.resolve() != go_mod:
        raise ValueError('Source requires a regular go.mod in the selected checkout')
    head = git('rev-parse', '--verify', 'HEAD^{commit}')
    for declaration in (git('show', head + ':go.mod'), go_mod.read_text(encoding='utf-8')):
        if not any(line.split() == ['module', MODULE] for line in declaration.splitlines()):
            raise ValueError('Source must contain the Xray-core Go module in HEAD and the worktree')
    return root
