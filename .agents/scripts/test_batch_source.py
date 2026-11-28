"""Standalone advisory admission and source checkout provenance."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import agent_batch as batch
from source_checkout import checkout_git
from test_agent_batch import packet


class BatchSourceTests(unittest.TestCase):
    def test_standalone_missing_source_is_rejected_before_host_access(self):
        runner = Path(__file__).with_name('orchestration.py')
        if not batch.workspace.standalone():
            self.skipTest('CLI preflight only applies to a standalone distribution')
        result = subprocess.run([sys.executable, str(runner), 'batch', 'result.json'],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 2)
        self.assertIn('require --source', result.stderr)

    def test_plan_freezes_exact_source_revision_and_real_dirty_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'source'
            source.mkdir()
            def git(*args):
                return checkout_git(*args, checkout=source)

            git('init', '-q', '-b', 'main')
            (source / 'go.mod').write_text('module github.com/xtls/xray-core\n')
            owner = source / 'owner.go'
            owner.write_bytes(b'package owner\n')
            git('add', 'go.mod', 'owner.go')
            git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                'commit', '-qm', 'Fixture')
            head = git('rev-parse', 'HEAD')
            owner.write_bytes(b'package dirty\n')
            selected = packet()
            selected['sources']['committed'] = {'paths': ['owner.go'], 'ref': head}
            for job in selected['jobs']:
                job['inputs'].append('committed')
            path = root / 'packet.json'
            path.write_text(json.dumps(selected), encoding='utf-8')
            data = {'distribution': 'Fixture', 'city': '/srv/city', 'user': 'worker'}
            with patch.object(batch.workspace, 'standalone', return_value=True), \
                    patch.object(batch, 'tooling_identity', return_value={'manifest_sha256': 'a' * 64}), \
                    patch.object(batch.workspace, 'git', side_effect=AssertionError('Read from toolkit Git')), \
                    patch.dict(os.environ, {'GIT_CONFIG_COUNT': '127'}):
                with self.assertRaisesRegex(ValueError, '--source'):
                    batch.plan_batch(data, path, root / 'unbound')
                self.assertFalse((root / 'unbound').exists())
                planned = batch.plan_batch(data, path, root / 'group', source=source)
                self.assertEqual(planned['source']['root'], str(source.resolve()))
                self.assertEqual(planned['source_head'], head)
                new_packet = json.loads(Path(planned['batches'][0]['packet']).read_text())
                outputs = batch.snapshot_inputs(data, new_packet, planned['source'], 'fixed')
                self.assertEqual(outputs[3]['current/owner.go'], b'package dirty\n')
                self.assertEqual(outputs[3]['committed/owner.go'], b'package owner\n')
                self.assertIn('tooling/one/.agents/CODEX_PACK.md', outputs[6])
                self.assertNotIn('current/.agents/CODEX_PACK.md', outputs[3])
                owner.write_bytes(b'package changed\n')
                with self.assertRaisesRegex(RuntimeError, 'Planned inputs changed'):
                    batch.snapshot_inputs(data, new_packet, planned['source'], 'fixed')
                selected['sources']['committed']['paths'] = ['.codex/agents/example.toml']
                with self.assertRaisesRegex(ValueError, 'cannot include tooling'):
                    batch.source_binding(source, selected)


    def test_bound_replay_rejects_other_root_and_reuses_immutable_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / 'public'
            source.mkdir()
            other = root / 'other'
            other.mkdir()
            data = {'distribution': 'Fixture', 'city': '/srv/city', 'user': 'worker'}
            file = root / 'packet.json'
            selected = packet()
            file.write_text(json.dumps(selected), encoding='utf-8')
            frozen = {'root': str(source), 'head': 'a' * 40, 'branch': 'main',
                      'tooling_identity': {'manifest_sha256': 'b' * 64}}
            evidence = {'linux': '/frozen', 'source_head': frozen['head'], 'files': {}}
            with patch.object(batch.workspace, 'standalone', return_value=True), \
                    patch.object(batch, 'STATE', root / 'state'), \
                    patch.object(batch, 'source_binding', return_value=frozen) as bind, \
                    patch.object(batch, 'snapshot', return_value=evidence) as capture, \
                    patch.object(batch, 'verify_frozen_batch') as verify, \
                    patch.object(batch, 'Native'), patch.object(batch, 'enqueue'):
                first = batch.run_batch(data, file, None, source=source)
                with self.assertRaisesRegex(ValueError, 'different source checkout'):
                    batch.run_batch(data, file, None, source=other)
                second = batch.run_batch(data, file, None, source=source)
                self.assertEqual(first, second)
                self.assertEqual(first['source'], frozen)
                bind.assert_called_once_with(source, selected)
                capture.assert_called_once_with(data, selected, source=frozen)
                verify.assert_called_once()


if __name__ == '__main__':
    unittest.main()
