"""Dependency setup must reject aliases before invoking any installer."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import dependencies


class DependencyPathTests(unittest.TestCase):
    def test_hardlinked_binary_cannot_overwrite_unrelated_file(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder).resolve()
            tools = base / 'tools'
            (tools / 'bin').mkdir(parents=True)
            peer = base / 'other-application'
            peer.write_bytes(b'preserve unrelated application')
            binary = tools / 'bin' / ('ast-grep.exe' if os.name == 'nt' else 'ast-grep')
            os.link(peer, binary)
            with patch.object(dependencies.shutil, 'which', return_value=sys.executable), \
                 patch.object(dependencies, 'npm_command', return_value=[sys.executable]), \
                 patch.object(dependencies, 'run') as install:
                with self.assertRaisesRegex(ValueError, 'unaliased'):
                    dependencies.provision(tools, ('ast-grep',))
                install.assert_not_called()
            self.assertEqual(peer.read_bytes(), b'preserve unrelated application')

    def test_reparse_or_symlink_bin_is_rejected_before_install(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder).resolve()
            tools = base / 'tools'
            tools.mkdir()
            other = base / 'other'
            other.mkdir()
            try:
                (tools / 'bin').symlink_to(other, target_is_directory=True)
            except OSError:
                if os.name != 'nt':
                    self.skipTest('Host does not permit test directory symlinks')
                import _winapi
                _winapi.CreateJunction(str(other), str(tools / 'bin'))
            with patch.object(dependencies.shutil, 'which', return_value=sys.executable), \
                 patch.object(dependencies, 'npm_command', return_value=[sys.executable]), \
                 patch.object(dependencies, 'run') as install:
                with self.assertRaisesRegex(ValueError, 'links/reparse'):
                    dependencies.provision(tools)
                install.assert_not_called()
            self.assertFalse(list(other.iterdir()))


class DependencySelectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tools = Path(temporary.name).resolve() / 'tools'

    def test_first_install_and_reuse_only_require_go(self):
        with patch.object(dependencies.shutil, 'which', side_effect=self.go_only), \
             patch.object(dependencies, 'run', side_effect=self.fake_go) as run:
            first = dependencies.provision(self.tools)
            second = dependencies.provision(self.tools)
        self.assertEqual(first, second)
        self.assertEqual(first['status'], 'READY')
        self.assertEqual(first['selected'], ['gopls'])
        self.assertEqual(first['npm'], {})
        self.assertEqual(sum(args[0][1] == 'install' for args, _ in run.call_args_list), 1)
        self.assertEqual([entry.name for entry in self.tools.iterdir()], ['bin'])

    def test_selected_npm_install_requires_node_before_writing(self):
        commands = {'go': sys.executable}
        with patch.object(dependencies.shutil, 'which', side_effect=commands.get), \
             patch.object(dependencies, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'Node with npm'):
                dependencies.provision(self.tools, ('repomix',))
        self.assertFalse(self.tools.exists())
        run.assert_not_called()

    def test_status_detects_stale_existing_go_binary(self):
        binary = dependencies.executable(self.tools, 'gopls')
        binary.parent.mkdir(parents=True)
        binary.write_text('v0.23.0', encoding='utf-8')
        with patch.object(dependencies.shutil, 'which', side_effect=self.go_only), \
             patch.object(dependencies, 'run', side_effect=self.fake_go):
            status = dependencies.installed(self.tools)
            self.assertEqual(status['status'], 'INCOMPLETE')
            self.assertEqual(status['go_tools']['gopls']['actual'], 'v0.23.0')
            self.assertEqual(dependencies.provision(self.tools)['status'], 'READY')

    def test_retry_completes_optional_install_after_npm_failure(self):
        attempts = 0

        def install(command, **kwargs):
            nonlocal attempts
            if command[1] != 'ci':
                return self.fake_go(command, **kwargs)
            attempts += 1
            destination = kwargs['cwd']
            entrypoint = destination / 'node_modules/repomix/bin/repomix.cjs'
            entrypoint.parent.mkdir(parents=True, exist_ok=True)
            if attempts == 1:
                raise subprocess.CalledProcessError(1, command)
            entrypoint.write_bytes(b'package entrypoint')
            entrypoint.parent.parent.joinpath('package.json').write_text(
                '{"version": "' + dependencies.metadata()['npm']['repomix']['version'] + '"}',
                encoding='utf-8')
            return subprocess.CompletedProcess(command, 0)

        with patch.object(dependencies.shutil, 'which', return_value=sys.executable), \
             patch.object(dependencies, 'npm_command', return_value=[sys.executable]), \
             patch.object(dependencies, 'run', side_effect=install):
            extras = ('repomix',)
            with self.assertRaises(subprocess.CalledProcessError):
                dependencies.provision(self.tools, extras)
            self.assertEqual(dependencies.installed(self.tools, extras)['status'], 'INCOMPLETE')
            self.assertEqual(dependencies.installed(self.tools)['status'], 'READY')
            result = dependencies.provision(self.tools, extras)
        self.assertEqual(result['status'], 'READY')
        self.assertEqual(result['selected'], ['gopls', 'repomix'])
        self.assertFalse((self.tools / 'gitnexus').exists())
        self.assertEqual(attempts, 2)

    @staticmethod
    def go_only(name):
        if name != 'go':
            raise AssertionError('Baseline must not look for ' + name)
        return sys.executable

    @staticmethod
    def fake_go(command, **kwargs):
        if command[1] == 'install':
            path, version = command[2].rsplit('@', 1)
            binary = dependencies.executable(Path(kwargs['env']['GOBIN']).parent, path.split('/')[-1])
            binary.write_text(version, encoding='utf-8')
            return subprocess.CompletedProcess(command, 0)
        if command[1:3] == ['version', '-m']:
            binary = Path(command[3])
            module = 'golang.org/x/tools/gopls'
            output = '\n'.join([f'{binary}: go1.27.0', f'  path {module}',
                                f'  mod {module} {binary.read_text()}'])
            return subprocess.CompletedProcess(command, 0, stdout=output)
        raise AssertionError(command)


if __name__ == '__main__':
    unittest.main()
