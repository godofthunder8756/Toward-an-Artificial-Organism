"""Replay handoff studies on Windows even when Git converted source line endings."""

import argparse
from hashlib import sha256
import importlib
import json
import os
from operator import attrgetter
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import numpy as np

from tools import engineering_run


LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
STUDIES = {
    'p7be': ('run_p7be_stationary_spending_and_repair', None),
    'p7bf': ('run_p7bf_shared_estimate_world_earnings', None),
    'p7bg': ('run_p7bg_earned_consequences_and_linked_renewal', 'world'),
    'p7bh': ('run_p7bh_record_consequence_credit', None),
    'p7bj': ('run_p7bj_paid_witness_protection', 'reserve'),
    'p7bk': ('run_p7bk_route_conditioned_renewal', None),
    'p7bt': ('run_p7bt_record_port_maintenance', 'trained'),
    'p7bu': ('run_p7bu_dual_record_readers', 'previous.trained'),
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


def verify_archives(study, rows):
    scorer = study if hasattr(study, 'assess') else study.reference
    for row in rows:
        archive = study.study.FILES.read_file(row['archive'])
        for law, _ in study.study.relay.LAWS:
            for booking in study.study.signed.parent.MODES:
                prefix = f'{law}_{booking}_'
                arrays = {key[len(prefix):]: values for key, values in archive.items() if key.startswith(prefix)}
                with patch.object(scorer, 'ARMS', study.ARMS):
                    score = scorer.assess(arrays) | {'offsets': len(np.unique(arrays['offset']))}
                if score != row['result'][law][booking]:
                    raise ValueError(f'Archive did not reproduce the score for {row["seed"]} {law} {booking}')
    if (study.OUT / 'REPORT.md').read_text(encoding='utf-8') != study.report(rows):
        raise ValueError('Archived scores did not reproduce the report')
    print(f'Rescored {len(rows)} substrate archives and reproduced the report')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', choices=STUDIES)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check-sources', action='store_true', help='Verify the frozen source manifest')
    mode.add_argument('--check-archives', action='store_true', help='Verify sources and rescore archived arrays')
    args = parser.parse_args()
    os.chdir(LAB)
    module, parent = STUDIES[args.study]
    study = importlib.import_module(module)
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    manifest = saved['sources'] | saved['provenance']['modules_sha256']
    frozen = saved['provenance']['git_head']
    if args.check_sources or args.check_archives:
        converted = sum(verify_source(path, expected, frozen) for path, expected in manifest.items())
        print(f'Checked {len(manifest)} sources, including {converted} Git line-ending equivalents')
        if args.check_archives:
            verify_archives(study, saved['runs'])
        return

    def verified_digest(path):
        verify_source(path, manifest[path], frozen)
        return manifest[path]

    inputs = attrgetter(f'{parent}.inputs')(study) if parent else study.inputs
    with (patch.object(engineering_run, 'sha', verified_digest),
          patch.object(sys, 'argv', [sys.argv[0], '--verify'])):
        engineering_run.run(study.__name__, study.OUT, study.SOURCES, inputs, study.job, study.report,
                            study.study.FILES.read_file, study.__doc__)


if __name__ == '__main__':
    main()
