"""Check the reviewed public distribution for host paths and credential patterns."""
from html import unescape
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

import devkit


def markdown_anchors(data):
    """Find section IDs for headings and explicit anchors in shipped Markdown."""
    headings = set()
    explicit = set()
    fence = ''
    previous = ''
    lines = data.splitlines()
    if lines and lines[0] == '---' and '---' in lines[1:]:
        lines = lines[lines.index('---', 1) + 1:]
    for line in lines:
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if marker and not fence:
            fence = marker[1]
            previous = ''
            continue
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ''
            continue
        explicit.update(re.findall(r'<a\s+(?:id|name)=["\']([^"\']+)["\']', line))
        heading = re.match(r'^ {0,3}#{1,6}\s+(.+?)(?:\s+#+)?\s*$', line)
        if heading:
            title = heading[1]
        elif previous and re.fullmatch(r' {0,3}(?:=+|-+)\s*', line):
            title = previous
        else:
            previous = line.strip()
            continue
        previous = ''
        plain = re.sub(r'\[([^\]]+)\]\([^)]+\)|<[^>]+>', r'\1', title)
        plain = re.sub(r'(?<!\w)(_+)(.+?)\1(?!\w)', r'\2', plain)
        plain = unescape(plain).lower().replace(' ', '-')
        slug = ''.join(c for c in plain if c in '-_' or unicodedata.category(c)[0] in 'LMN')
        anchor = slug
        suffix = 1
        while anchor in headings:
            anchor = f'{slug}-{suffix}'
            suffix += 1
        headings.add(anchor)
    return headings | explicit


def audit(root=devkit.ROOT):
    manifest = devkit.verify(root)
    findings = []
    anchors = {}
    expressions = [
        ('personal-profile-path', re.compile(r'(?i)(?:[a-z]:[\\/]+Users[\\/]+(?!Public\b|<)[^\s"\'<>]+|/home/(?!<|worker/)[a-z0-9_-]+/)')),
        ('private-key', re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')),
        ('github-token', re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b')),
        ('credential-url', re.compile(r'https?://[^\s/@:]+:[^\s/@]+@[^\s/"\'<>]+')),
        ('private-project-input', re.compile(r'(?i)\.private[\\/]+(?:docs[\\/]|workspace\.json\b)')),
    ]
    for name in manifest['files']:
        data = (root / name).read_text(encoding='utf-8')
        if name.endswith('.md'):
            # Verify local documentation links against the distributed files, including ZIP installs.
            for link in re.finditer(r'\]\(([^\s)]+)\)', data):
                target = urlsplit(link.group(1))
                if target.scheme or target.netloc:
                    continue
                path = unquote(target.path)
                if path.startswith('/'):
                    dest = root / path.lstrip('/')
                elif path:
                    dest = (root / name).parent / path
                else:
                    dest = root / name
                try:
                    entry = dest.resolve().relative_to(root.resolve()).as_posix()
                except ValueError:
                    entry = None
                if entry in manifest['files'] and entry.endswith('.md') and target.fragment:
                    if entry not in anchors:
                        anchors[entry] = markdown_anchors((root / entry).read_text(encoding='utf-8'))
                    if unquote(target.fragment) in anchors[entry]:
                        continue
                    kind = 'missing-markdown-anchor'
                elif entry == devkit.MANIFEST or entry in manifest['files']:
                    continue
                elif entry and any(item.startswith(entry.rstrip('/') + '/') for item in manifest['files']):
                    continue
                else:
                    kind = 'missing-distribution-link'
                findings.append({'file': name, 'kind': kind,
                                 'line': data.count('\n', 0, link.start()) + 1})
        if name.endswith('package-lock.json'):
            lock = json.loads(data)
            for package in lock.get('packages', {}).values():
                if str(package.get('resolved', '')).startswith(('file:', 'git+file:', '/', 'C:', 'D:', 'E:')):
                    findings.append({'file': name, 'kind': 'local-dependency-resolution'})
        for kind, pattern in expressions:
            for match in pattern.finditer(data):
                if kind == 'credential-url' and Path(name).name.startswith('test_'):
                    hostname = urlsplit(match.group()).hostname or ''
                    if hostname.endswith('.invalid'):
                        # Reserved-domain negative policy fixtures contain no
                        # usable account or endpoint; keep their regression.
                        continue
                # Do not print potential credentials, only their location.
                findings.append({'file': name, 'kind': kind,
                                 'line': data.count('\n', 0, match.start()) + 1})
    if findings:
        return {'status': 'REVIEW_REQUIRED', 'findings': findings}
    return {'status': 'PASS', 'files': len(manifest['files']),
            'boundary': 'Generic pattern check plus explicit manifest; human content review remains required'}


if __name__ == '__main__':
    try:
        result = audit()
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result['status'] == 'PASS' else 1)
    except (OSError, ValueError) as error:
        print('AUDIT_REFUSED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
