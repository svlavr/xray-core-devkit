"""Read-only toolkit startup; no fetch, indexing, build or publication."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from workspace import ROOT, verify, git, remote_inventory, standalone
from session import source_info, source_scope


def check(source=None):
    verified = verify()
    if source is not None:
        return {'configuration': verified, **source_info(ROOT, source_scope(ROOT, source), verified)}
    if standalone():
        raise ValueError('The standalone DevKit requires --source <absolute Xray checkout>')
    from source_size import startup_check
    return {'cwd': str(ROOT), 'branch': git('branch', '--show-current'),
            'head': git('rev-parse', 'HEAD'), 'selected_baseline': verified['baseline'],
            'baseline_kind': verified['baseline_kind'], 'remotes': remote_inventory(),
            'tools': 'installed in this checkout', 'dirty': git('status', '--short'),
            'startup_skill': str(ROOT / '.agents/skills/xray-core-start/SKILL.md'),
            'configuration': verified, 'source_size': startup_check()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Absolute Xray Git checkout')
    try:
        print(json.dumps(check(parser.parse_args().source), indent=2))
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'Startup blocked: {error}', file=sys.stderr)
        raise SystemExit(1)
