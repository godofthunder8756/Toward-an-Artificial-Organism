"""Replay handoff studies on Windows even when Git converted source line endings."""

import argparse
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from tools import engineering_run


LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
STUDIES = {
    'p7be': 'run_p7be_stationary_spending_and_repair',
    'p7bf': 'run_p7bf_shared_estimate_world_earnings',
    'p7bg': 'run_p7bg_earned_consequences_and_linked_renewal',
}
TEXT = {'.json', '.md', '.py', '.txt'}


def matches_line_endings(checkout, frozen, expected):
    canonical = frozen.replace(b'\r\n', b'\n')
    return (checkout.replace(b'\r\n', b'\n') == canonical
            and any(sha256(form).hexdigest() == expected for form in
                    (frozen, canonical, canonical.replace(b'\n', b'\r\n'))))


def verify_source(path, expected, revision):
    checking = (LAB / path.replace('\\', '/')).resolve()
    git_path = checking.relative_to(ROOT).as_posix()
    current = checking.read_bytes()
    if sha256(current).hexdigest() == expected:
        return False
    if checking.suffix in TEXT:
        frozen = subprocess.check_output(['git', 'cat-file', 'blob', f'{revision}:{git_path}'], cwd=ROOT)
        if matches_line_endings(current, frozen, expected):
            return True
    raise ValueError(f'Source differs from its frozen content: {path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', choices=STUDIES)
    parser.add_argument('--check-sources', action='store_true')
    args = parser.parse_args()
    os.chdir(LAB)
    study = importlib.import_module(STUDIES[args.study])
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    manifest = saved['sources'] | saved['provenance']['modules_sha256']
    frozen = saved['provenance']['git_head']
    if args.check_sources:
        converted = sum(verify_source(path, expected, frozen) for path, expected in manifest.items())
        print(f'Checked {len(manifest)} sources, including {converted} Git line-ending equivalents')
        return

    def verified_digest(path):
        verify_source(path, manifest[path], frozen)
        return manifest[path]

    inputs = study.world.inputs if args.study == 'p7bg' else study.inputs
    with (patch.object(engineering_run, 'sha', verified_digest),
          patch.object(sys, 'argv', [sys.argv[0], '--verify'])):
        engineering_run.run(study.__name__, study.OUT, study.SOURCES, inputs, study.job, study.report,
                            study.study.FILES.read_file, study.__doc__)


if __name__ == '__main__':
    main()
