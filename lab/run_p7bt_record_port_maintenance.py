"""Test a live maintenance rule comparing where a record came from and where the port leads."""

from pathlib import Path
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for
from live_record_port_maintenance import RecordPortMaintenance
from live_route_conditioned_probe import crossed_balance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bn_future_noise_forks as trained
from tools.engineering_run import run


reference = trained.trial
study = reference.study
OUT = Path('p7bt_record_port_maintenance/discovery')
SOURCES = ('../docs/P7BT_RECORD_PORT_MAINTENANCE_PROTOCOL.md', 'run_p7bt_record_port_maintenance.py',
           'live_record_port_maintenance.py', 'test_p7bt_record_port_maintenance.py',
           str(reference.OUT / 'raw.json'), *reference.SOURCES)
ARMS = ('ADDRESS', 'HISTORY', 'RENEW', 'POOLED')
SCHEDULED, ACQUIRED = range(7220, 7226), range(7230, 7288)
TARGET = 44


def job(spec, world_fit, body_fit, outcome, directory=None):
    args, options, parts, inherited = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    body = StationaryAssessment(inherited.controller, inherited.monitor, work, inherited.repair_model, 'DIRECT')
    modes = {arm: arm for arm in ARMS}
    archive = {}
    row = {'seed': args[0], 'lineage': world_fit['lineage'], 'result': {}}

    def policy(base, mode, _, scale):
        return RecordPortMaintenance(base, fit, scale, mode)

    with (patch.object(reference, 'ARMS', ARMS),
          patch.object(reference, 'RouteConditionedProbe', policy),
          patch.object(reference.carrier.world, 'choice_at_balance', crossed_balance)):
        for law, shifted in study.relay.LAWS:
            row['result'][law] = {}
            for context in study.signed.parent.MODES:
                natural = context == 'ACQUIRED'
                lives = reference.carrier.samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=22)

                def score(life):
                    data = reference.evaluate(life, context, parts, body, reader, modes, outcome['scale'], 0.)
                    return data, data['eligible']

                batches = reference.previous.learned.plan.sampling.sample_until(lives, score, TARGET if natural else np.inf)
                data = study.relay.live.early.concatenate(list(batches))
                row['result'][law][context] = reference.assess(data) | {'offsets': len(np.unique(data['offset']))}
                archive.update({f'{law}_{context}_{k}': v for k, v in data.items()})
                print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} eligible lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'record_port_maintenance', archive)
    return row, archive


def report(rows):
    lines = ['# P7bt matching a paid record to the subsequent port', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            cells = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '']
            lines += ['| Arm | First returned probe | First returned probe from protection | Later wiring | Second address | Earlier probe | Strict address | Strict earlier |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                counts = [sum(c[arm][k] for c in cells) for k in
                          ('original_probe', 'protection_probe', 'late_wire', 'address_either', 'timing_either',
                           'strict_address_either', 'strict_timing_either')]
                lines.append(f'| {arm} | ' + ' | '.join(str(x) for x in counts) + ' |')
            lines.append('')
    lines.append('Full intervention counts and substrate gates are recorded in raw.json.')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7bt_record_port_maintenance', OUT, SOURCES, trained.inputs, job, report, study.FILES.read_file, __doc__)
