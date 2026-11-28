"""Filesystem migration and public packaging checks using local fixtures."""
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import devkit


class DistributionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.bundle, self.target = self.base / 'bundle', self.base / 'source'
        self.bundle.mkdir()
        self.target.mkdir()
        self.git('init', '-q', '-b', 'main')
        (self.target / 'go.mod').write_text('module github.com/xtls/xray-core\n', encoding='utf-8')
        self.git('add', 'go.mod')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                 'commit', '-qm', 'Initial checkout')
        self.write('.agents/scripts/tool.py', 'print("owned tool")\n')
        self.write('.codex/agents/reader.toml', 'name = "reader"\n')
        self.write('.agents/dependencies/pins.json', '{"schema":1}\n')
        self.write('docs/WORKFLOW.md', 'Read source before changes.\n')
        self.write('README.md', 'Independent distribution\n')
        self.refresh()

    def write(self, name, data):
        path = self.bundle / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding='utf-8', newline='\n')

    def refresh(self):
        (self.bundle / devkit.MANIFEST).write_text(json.dumps(devkit.build_manifest(self.bundle)), encoding='utf-8')

    def git(self, *args):
        return subprocess.run(['git', '-c', 'maintenance.auto=false',
                               '-c', 'core.hooksPath=' + os.devnull, *args],
                              cwd=self.target, check=True, capture_output=True, timeout=20)

    def legacy_block(self, line):
        return f'{devkit.BEGIN}\n{line}\n{devkit.END}'.encode()

    def legacy_install(self):
        files = {name: (self.bundle / name).read_bytes() for name in (
            '.agents/scripts/tool.py', '.codex/agents/reader.toml',
            '.agents/dependencies/pins.json', 'docs/WORKFLOW.md')}
        blocks = {'AGENTS.md': self.legacy_block('Legacy instructions.'),
                  '.gitignore': self.legacy_block('.local/\n.codex/config.toml')}
        for name, data in {**files, **{k: v + b'\n' for k, v in blocks.items()}}.items():
            path = self.target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.write(devkit.LEGACY_MANIFEST, json.dumps({
            'schema': 1, 'release_manifests': {'published-fixture': 'fixture manifest'},
            'files': {key: [devkit.installed_sha(data)] for key, data in files.items()},
            'blocks': {key: [devkit.installed_sha(data)] for key, data in blocks.items()},
        }))
        self.refresh()
        state = self.target / devkit.STATE
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({
            'schema': 1, 'target': str(self.target),
            'files': {key: devkit.installed_sha(data) for key, data in files.items()},
            'blocks': {key: devkit.installed_sha(data) for key, data in blocks.items()},
        }), encoding='utf-8')

    def test_migration_preview_runs_without_writing(self):
        self.legacy_install()
        before = {p: p.read_bytes() for p in self.target.rglob('*') if p.is_file()}
        result = devkit.migrate(self.target, root=self.bundle)
        self.assertEqual(result['status'], 'PLANNED')
        self.assertIn('.agents/dependencies/pins.json', result['remove'])
        self.assertIn('AGENTS.md', result['rewrite'])
        self.assertEqual(before, {p: p.read_bytes() for p in self.target.rglob('*') if p.is_file()})

    def test_fresh_checkout_requires_no_migration(self):
        with self.assertRaisesRegex(ValueError, 'No legacy DevKit receipt'):
            devkit.migrate(self.target, root=self.bundle)
        self.assertFalse((self.target / '.agents').exists())

    def test_migration_preserves_changed_unmanaged_and_tracked_files(self):
        self.legacy_install()
        changed = self.target / '.agents/scripts/tool.py'
        changed.write_bytes(b'local improvement\n')
        unmanaged = changed.with_name('my_tool.py')
        unmanaged.write_bytes(b'my file\n')
        tracked = self.target / 'docs/WORKFLOW.md'
        self.git('add', 'docs/WORKFLOW.md')
        settings = self.target / '.codex/config.toml'
        settings.write_bytes(b'local settings\n')
        with (self.target / 'AGENTS.md').open('ab') as handle:
            handle.write(b'\nHuman instructions.\r\n')
        gitignore = self.target / '.gitignore'
        original_ignore = gitignore.read_bytes()
        result = devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertEqual(result['status'], 'MIGRATED')
        self.assertEqual(result['preserved'][changed.relative_to(self.target).as_posix()], 'locally changed')
        self.assertEqual(result['preserved']['docs/WORKFLOW.md'], 'tracked by Git')
        self.assertIn('.codex/config.toml', result['settings_to_review'])
        self.assertEqual((self.target / 'AGENTS.md').read_bytes(), b'\nHuman instructions.\r\n')
        self.assertEqual(gitignore.read_bytes(), original_ignore)
        self.assertEqual(settings.read_bytes(), b'local settings\n')
        self.assertEqual(changed.read_bytes(), b'local improvement\n')
        self.assertEqual(unmanaged.read_bytes(), b'my file\n')
        self.assertEqual(tracked.read_bytes(), b'Read source before changes.\n')
        self.assertFalse((self.target / '.agents/dependencies/pins.json').exists())
        self.assertEqual(devkit.migrate(self.target, apply=True, root=self.bundle)['status'],
                         'ALREADY_MIGRATED')

    def test_recognizes_legacy_crlf_and_keeps_neighboring_instructions_exact(self):
        self.legacy_install()
        owned = self.target / '.agents/scripts/tool.py'
        owned.write_bytes(owned.read_bytes().replace(b'\n', b'\r\n'))
        guidance = self.target / 'AGENTS.md'
        leading = 'Café préface.\r\n\r\n'.encode()
        trailing = '\r\nCafé conclusion.\n'.encode()
        guidance.write_bytes(leading + guidance.read_bytes().replace(b'\n', b'\r\n') + trailing)
        devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertFalse(owned.exists())
        self.assertEqual(guidance.read_bytes(), leading + trailing)

    def test_modified_managed_guidance_is_preserved(self):
        self.legacy_install()
        path = self.target / 'AGENTS.md'
        original = path.read_bytes().replace(b'Legacy instructions.', b'Edited instructions.')
        path.write_bytes(original)
        result = devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertEqual(result['preserved']['AGENTS.md'], 'changed or ambiguous managed block')
        self.assertEqual(path.read_bytes(), original)

    def test_hardlinked_target_is_rejected_before_other_changes(self):
        self.legacy_install()
        peer = self.base / 'unrelated.txt'
        peer.write_text('other work', encoding='utf-8')
        guidance = self.target / 'AGENTS.md'
        guidance.unlink()
        os.link(peer, guidance)
        with self.assertRaisesRegex(ValueError, 'aliased'):
            devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertEqual(peer.read_text(), 'other work')
        self.assertTrue((self.target / '.agents/scripts/tool.py').exists())

    def test_legacy_receipt_cannot_claim_source_or_generated_settings(self):
        self.legacy_install()
        state = self.target / devkit.STATE
        original = json.loads(state.read_text())
        for name in ('go.mod', '.agents/../go.mod', '.local/workspace/context.json'):
            with self.subTest(name=name):
                state.write_text(json.dumps({**original, 'files': {name: 'a' * 64}}))
                with self.assertRaisesRegex(ValueError, 'payload path|Unsafe distribution path'):
                    devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertTrue((self.target / '.agents/scripts/tool.py').exists())

    def test_migration_preserves_unpublished_paths_and_hashes_named_by_receipt(self):
        self.legacy_install()
        owner_note = self.target / 'docs/owner-only.md'
        owner_note.write_bytes(b'User-owned note.\n')
        tool = self.target / '.agents/scripts/tool.py'
        tool.write_bytes(b'Local tooling file.\n')
        guidance = self.target / 'AGENTS.md'
        modified_block = self.legacy_block('Local instructions.')
        guidance.write_bytes(modified_block + b'\n')
        state_path = self.target / devkit.STATE
        state = json.loads(state_path.read_text())
        for name, path in [('docs/owner-only.md', owner_note), ('.agents/scripts/tool.py', tool)]:
            state['files'][name] = devkit.installed_sha(path.read_bytes())
        state['blocks']['AGENTS.md'] = devkit.installed_sha(modified_block)
        state_path.write_text(json.dumps(state))
        result = devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertEqual(result['preserved']['docs/owner-only.md'], 'no matching published 1.x file')
        self.assertEqual(result['preserved']['.agents/scripts/tool.py'], 'no matching published 1.x file')
        self.assertEqual(result['preserved']['AGENTS.md'], 'no matching published 1.x block')
        self.assertEqual(owner_note.read_bytes(), b'User-owned note.\n')
        self.assertEqual(tool.read_bytes(), b'Local tooling file.\n')
        self.assertEqual(guidance.read_bytes(), modified_block + b'\n')
        self.assertFalse((self.target / '.agents/dependencies/pins.json').exists())

    def test_migration_rejects_changed_public_catalog(self):
        self.legacy_install()
        catalog = self.bundle / devkit.LEGACY_MANIFEST
        catalog.write_bytes(catalog.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'differs from the DevKit manifest'):
            devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertTrue((self.target / '.agents/scripts/tool.py').exists())

    def test_bundle_mutation_or_sensitive_payload_refuses_packaging(self):
        self.write('.agents/scripts/tool.py', 'unexpected\n')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            devkit.verify(self.bundle)
        self.refresh()
        self.write('.agents/auth.json', '{"secret":"synthetic"}')
        with self.assertRaisesRegex(ValueError, 'Credential'):
            devkit.build_manifest(self.bundle)

    def test_archive_contains_only_manifest_allowlist_not_host_state_or_git(self):
        self.write('.local/personal.txt', 'synthetic host data')
        self.write('.git/config', 'synthetic git identity')
        self.write('unreviewed.txt', 'not public')
        self.write('README.ru.md', 'Russian quickstart\n')
        self.write('README.zh-CN.md', 'Chinese quickstart\n')
        self.refresh()
        output = self.base / 'public.zip'
        devkit.archive(output, self.bundle)
        with zipfile.ZipFile(output) as handle:
            names = handle.namelist()
            self.assertIn('xray-core-devkit/devkit-manifest.json', names)
            self.assertIn('xray-core-devkit/README.ru.md', names)
            self.assertIn('xray-core-devkit/README.zh-CN.md', names)
            self.assertFalse(any('/.local/' in n or '/.git/' in n or 'unreviewed' in n for n in names))

    def test_archive_rejects_payload_substitution_after_verify(self):
        verify = devkit.verify
        output = self.base / 'archive.zip'

        def verify_then_change(root):
            manifest = verify(root)
            self.write('.agents/scripts/tool.py', 'changed after verify\n')
            return manifest

        with patch.object(devkit, 'verify', side_effect=verify_then_change):
            with self.assertRaisesRegex(ValueError, 'changed during packaging'):
                devkit.archive(output, self.bundle)
        self.assertFalse(output.exists())
        self.assertFalse(list(self.base.glob('.devkit-package-*')))

    def test_archive_does_not_replace_concurrently_created_output(self):
        output = self.base / 'archive.zip'
        method = 'rename' if os.name == 'nt' else 'link'
        publish = getattr(os, method)

        def publish_after_collision(candidate, destination):
            destination.write_bytes(b'concurrent owner')
            publish(candidate, destination)

        with patch.object(devkit.os, method, side_effect=publish_after_collision):
            with self.assertRaises(FileExistsError):
                devkit.archive(output, self.bundle)
        self.assertEqual(output.read_bytes(), b'concurrent owner')
        self.assertFalse(list(self.base.glob('.devkit-package-*')))

    def test_retry_after_state_write_failure_finishes_retirement(self):
        self.legacy_install()
        state_path = self.target / devkit.STATE
        original = devkit.atomic_write

        def interrupted(path, data):
            if path == state_path:
                raise OSError('synthetic state failure')
            return original(path, data)

        with patch.object(devkit, 'atomic_write', side_effect=interrupted):
            with self.assertRaisesRegex(OSError, 'state failure'):
                devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertEqual(json.loads(state_path.read_text())['schema'], 1)
        self.assertFalse((self.target / '.agents/scripts/tool.py').exists())
        self.assertNotIn(devkit.BEGIN, (self.target / 'AGENTS.md').read_text())
        result = devkit.migrate(self.target, apply=True, root=self.bundle)
        self.assertEqual(result['status'], 'MIGRATED')
        self.assertEqual(result['remove'], [])
        self.assertEqual(result['rewrite'], [])


if __name__ == '__main__':
    unittest.main()
