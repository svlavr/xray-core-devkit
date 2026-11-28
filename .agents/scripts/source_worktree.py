"""Prepare a worktree from an explicitly selected Xray Git repository."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from source_checkout import MODULE, checkout_git, validate_source_checkout


SHA = re.compile(r'[0-9a-f]{40}')


def revision(repo, ref):
    return checkout_git('rev-parse', '--verify', '--end-of-options', ref + '^{commit}', checkout=repo)


def common_dir(repo):
    path = checkout_git('rev-parse', '--path-format=absolute', '--git-common-dir', checkout=repo)
    return Path(path).resolve()


def prepare(repo, target, branch, *, start=None, expect=None):
    original_repo = Path(repo).absolute()
    repo = validate_source_checkout(original_repo)
    if repo != original_repo:
        raise ValueError('Select a direct path to the source repository')

    target = Path(target).absolute()
    if os.path.lexists(target):
        raise ValueError('Worktree destination already exists: ' + str(target))
    parent = target.parent.resolve(strict=True)
    if not parent.is_dir() or parent != target.parent or target.name == '..':
        raise ValueError('Select a worktree destination with a direct, existing parent directory')
    if target.is_relative_to(repo):
        raise ValueError('Select a destination outside the source checkout')

    if branch.startswith('-') or checkout_git('check-ref-format', '--branch', branch, checkout=repo) != branch:
        raise ValueError('Use a literal local branch name')
    local_ref = 'refs/heads/' + branch
    branches = checkout_git('for-each-ref', '--format=%(refname)', local_ref, checkout=repo).splitlines()
    existing = local_ref in branches
    if start is None and not existing:
        raise ValueError('Branch does not exist. Supply --start to create it')
    if start is not None and existing:
        raise ValueError('Branch already exists. Omit --start to attach it at its current revision')
    if start is not None and start != 'HEAD' and not (start.startswith('refs/') or SHA.fullmatch(start)):
        raise ValueError('Use HEAD, a full commit SHA, or a fully qualified local Git ref as --start')
    if start is not None and start.startswith('refs/'):
        checkout_git('check-ref-format', start, checkout=repo)

    base = revision(repo, start or local_ref)
    if expect is not None and (not SHA.fullmatch(expect) or base != expect):
        raise ValueError('The selected revision does not match --expect')
    module = checkout_git('show', base + ':go.mod', checkout=repo)
    if not any(line.split() == ['module', MODULE] for line in module.splitlines()):
        raise ValueError('The selected revision does not contain the Xray-core Go module')

    git_dir = common_dir(repo)
    flags = ('-c', 'submodule.recurse=false', 'worktree', 'add', '--no-checkout', '--no-guess-remote')
    selection = ('--', str(target), branch) if existing else ('--no-track', '-b', branch, '--', str(target), base)
    checkout_git(*flags, *selection, checkout=repo, timeout=90)
    try:
        if (checkout_git('symbolic-ref', 'HEAD', checkout=target) != local_ref
                or revision(target, 'HEAD') != base or common_dir(target) != git_dir):
            raise RuntimeError('The worktree repository, branch or revision changed while preparing source')
        checkout_git('-c', 'submodule.recurse=false', 'read-tree', '-mu', base, checkout=target, timeout=90)
        validate_source_checkout(target)
        if revision(target, 'HEAD') != base or checkout_git('status', '--porcelain', checkout=target):
            raise RuntimeError('The worktree changed while preparing source')
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        raise RuntimeError(f'Worktree {target} is registered. Inspect the partial checkout: {error}') from error

    return {'source_repo': str(repo), 'source_root': str(target), 'branch': branch,
            'head': base, 'git_common_dir': str(git_dir)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True, help='Xray checkout that owns the source branch')
    parser.add_argument('--target', type=Path, required=True, help='New worktree path')
    parser.add_argument('--branch', required=True, help='Local branch to create or attach')
    parser.add_argument('--start', help='Commit or local Git ref for a new branch')
    parser.add_argument('--expect', help='Expected full commit SHA, checked before branch creation')
    args = parser.parse_args()
    try:
        result = prepare(args.repo, args.target, args.branch, start=args.start, expect=args.expect)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
