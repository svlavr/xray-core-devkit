"""Exercise worktree selection against independent local Git repositories."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from source_checkout import checkout_git
from source_worktree import common_dir, prepare, revision


class WorktreeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix='xray-worktree-test-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.repository('xray source', 'package app\n')

    def repository(self, name, code):
        repo = self.root / name
        repo.mkdir()
        checkout_git('init', '-q', '-b', 'main', checkout=repo)
        (repo / 'go.mod').write_text('module github.com/xtls/xray-core\n', encoding='utf-8')
        (repo / 'app').mkdir()
        (repo / 'app/source.go').write_text(code, encoding='utf-8')
        checkout_git('add', '.', checkout=repo)
        checkout_git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                     'commit', '-qm', 'Initial', checkout=repo)
        return repo

    def cli(self, cwd, target, *args):
        script = Path(__file__).with_name('source_worktree.py').resolve()
        return subprocess.run(
            [sys.executable, '-B', str(script), '--target', str(target), '--branch', 'codex/topic', *args],
            cwd=cwd, capture_output=True, text=True, timeout=45,
        )

    def assert_no_registration(self, target):
        self.assertFalse(target.exists())
        self.assertEqual(checkout_git('branch', '--format=%(refname:short)', checkout=self.source), 'main')

    def test_cli_uses_explicit_repo_when_launched_in_another_xray_checkout(self):
        other = self.repository('other fork', 'package app\n\nconst Other = true\n')
        base = revision(self.source, 'HEAD')
        ref = 'refs/remotes/upstream/pr/123'
        checkout_git('update-ref', ref, base, checkout=self.source)
        target = self.root / 'public task'
        result = self.cli(other, target, '--repo', str(self.source), '--start', ref, '--expect', base)
        self.assertEqual(result.returncode, 0, result.stderr)
        info = json.loads(result.stdout)
        self.assertEqual(Path(info['source_repo']), self.source)
        self.assertEqual(Path(info['source_root']), target)
        self.assertEqual(info['branch'], 'codex/topic')
        self.assertEqual(info['head'], base)
        self.assertEqual(Path(info['git_common_dir']), common_dir(self.source))
        self.assertNotEqual(common_dir(target), common_dir(other))
        self.assertEqual(revision(target, 'HEAD'), base)
        self.assertEqual((target / 'app/source.go').read_text(encoding='utf-8'), 'package app\n')
        self.assertEqual(checkout_git('status', '--porcelain', checkout=target), '')
        self.assertEqual(checkout_git('branch', '--format=%(refname:short)', checkout=other), 'main')
        for name in ('.agents', '.codex', 'devkit.py'):
            self.assertFalse((target / name).exists())

    def test_cli_requires_repo_before_registration(self):
        target = self.root / 'missing source'
        base = revision(self.source, 'HEAD')
        result = self.cli(self.source, target, '--start', 'HEAD', '--expect', base)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('required: --repo', result.stderr)
        self.assert_no_registration(target)

    def test_ref_drift_is_rejected_before_registration(self):
        target = self.root / 'drift'
        with self.assertRaisesRegex(ValueError, '--expect'):
            prepare(self.source, target, 'codex/topic', start='refs/heads/main', expect='1' * 40)
        self.assert_no_registration(target)

    def test_existing_branch_is_neither_reset_nor_reused_implicitly(self):
        target = self.root / 'existing'
        base = revision(self.source, 'HEAD')
        checkout_git('branch', 'codex/topic', base, checkout=self.source)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            prepare(self.source, target, 'codex/topic', start='HEAD', expect=base)
        self.assertFalse(target.exists())
        info = prepare(self.source, target, 'codex/topic', expect=base)
        self.assertEqual(revision(target, 'HEAD'), base)
        self.assertEqual(info['head'], base)
        with self.assertRaisesRegex(RuntimeError, 'already used|already checked out'):
            prepare(self.source, self.root / 'second', 'codex/topic', expect=base)
        self.assertEqual(revision(target, 'HEAD'), base)

    def test_wrong_git_path_or_environment_is_refused(self):
        target = self.root / 'wrong'
        with self.assertRaisesRegex(ValueError, 'top level'):
            prepare(self.source / 'app', target, 'codex/topic', start='HEAD')
        with patch.dict(os.environ, {'GIT_DIR': str(self.source / '.git')}):
            with self.assertRaisesRegex(ValueError, 'GIT_DIR'):
                prepare(self.source, target, 'codex/topic', start='HEAD')
        self.assert_no_registration(target)

    def test_aliased_destination_parent_is_refused(self):
        alias = self.root / 'alias'
        try:
            alias.symlink_to(self.source, target_is_directory=True)
        except OSError:
            if os.name != 'nt':
                raise
            import _winapi
            _winapi.CreateJunction(str(self.source), str(alias))
        with self.assertRaisesRegex(ValueError, 'direct'):
            prepare(self.source, alias / 'nested', 'codex/topic', start='HEAD')
        self.assert_no_registration(self.source / 'nested')

    def test_branch_tip_requires_xray_module(self):
        target = self.root / 'wrong module'
        checkout_git('switch', '-qc', 'not-xray', checkout=self.source)
        (self.source / 'go.mod').write_text('module example.com/unrelated\n', encoding='utf-8')
        checkout_git('add', 'go.mod', checkout=self.source)
        checkout_git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                     'commit', '-qm', 'Different module', checkout=self.source)
        checkout_git('switch', '-q', 'main', checkout=self.source)
        with self.assertRaisesRegex(ValueError, 'selected revision'):
            prepare(self.source, target, 'codex/topic', start='refs/heads/not-xray')
        self.assertFalse(target.exists())
        self.assertEqual(checkout_git('branch', '--list', 'codex/topic', checkout=self.source), '')


if __name__ == '__main__':
    unittest.main()
