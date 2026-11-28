"""Public audit must distinguish reserved negative fixtures from actual endpoints."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit
import devkit


class AuditTests(unittest.TestCase):
    def check(self, name, text):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
            (root / devkit.MANIFEST).write_text(json.dumps(devkit.build_manifest(root)), encoding='utf-8')
            return audit.audit(root)

    def test_reserved_negative_fixture_is_not_a_credential_leak(self):
        self.assertEqual(self.check('tests/test_policy.py', 'https://user:secret@example.invalid')['status'], 'PASS')

    def test_nonfixture_or_nonreserved_endpoint_remains_a_finding(self):
        for name, endpoint in [('docs/SETUP.md', 'https://' + 'user:secret@example.invalid'),
                               ('tests/test_policy.py', 'https://' + 'user:secret@example.com')]:
            result = self.check(name, endpoint)
            self.assertEqual(result['status'], 'REVIEW_REQUIRED')
            self.assertNotIn('secret', json.dumps(result))

    def test_personal_profile_path_is_reported_without_its_content(self):
        text = 'C:' + '/Users/' + 'synthetic-user/file'
        result = self.check('docs/SETUP.md', text)
        self.assertEqual(result['findings'][0]['kind'], 'personal-profile-path')
        self.assertNotIn('synthetic-user', json.dumps(result))

    def test_unshipped_project_guidance_is_reported(self):
        result = self.check('docs/SETUP.md', 'Read ' + '.private' + '/docs/project.md.')
        self.assertIn('private-project-input', [f['kind'] for f in result['findings']])

    def test_local_guide_links_must_exist_in_the_distribution(self):
        text = '## Setup\n[here](guide.md#setup)'
        self.assertEqual(self.check('docs/guide.md', text)['status'], 'PASS')
        result = self.check('docs/guide.md', '[translation](zh-CN/GUIDE.md)')
        self.assertEqual(result['findings'][0]['kind'], 'missing-distribution-link')

    def test_local_links_need_existing_markdown_anchors(self):
        text = '# Setup\n[here](#old-setup)\n[there](guide.md#other-old-setup)'
        result = self.check('docs/guide.md', text)
        self.assertEqual(result['findings'], [
            {'file': 'docs/guide.md', 'kind': 'missing-markdown-anchor', 'line': 2},
            {'file': 'docs/guide.md', 'kind': 'missing-markdown-anchor', 'line': 3},
        ])

    def test_markdown_anchors_support_unicode_and_duplicate_headings(self):
        text = ('# 从 1.x 迁移\n# Настройки и агенты\n# Code `DispatchLink`\n'
                '# Code `DispatchLink`\n<a name="workspace"></a>\n'
                '[zh](#%E4%BB%8E-1x-%E8%BF%81%E7%A7%BB) [ru](#настройки-и-агенты) '
                '[duplicate](#code-dispatchlink-1) [named](#workspace)')
        self.assertEqual(self.check('docs/guide.md', text)['status'], 'PASS')

    def test_markdown_headings_in_code_do_not_create_anchors(self):
        text = '```text\n# Other setup\n```\n[invalid](#other-setup)'
        result = self.check('docs/guide.md', text)
        self.assertEqual(result['findings'][0]['kind'], 'missing-markdown-anchor')


if __name__ == '__main__':
    unittest.main()
