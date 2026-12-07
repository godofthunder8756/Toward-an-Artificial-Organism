"""Replicate the P7aw reliability loop after acquired bookings with adequate paid offers."""

from itertools import groupby
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
import run_p7aw_recursive_reliability_routing as study
from tools.engineering_run import run


OUT = Path('p7ax_acquired_reliability_replication/discovery')
SOURCES = ('../docs/P7AX_ACQUIRED_RELIABILITY_REPLICATION_PROTOCOL.md', 'run_p7ax_acquired_reliability_replication.py',
           'test_p7ax_acquired_reliability_replication.py', 'audit_p7aw_earnings_continuation.py',
           str(study.OUT / 'raw.json'), *study.SOURCES)
HELD = range(5980, 6036)
TARGET = 48
CONTEXT = 'ACQUIRED'
PRINCIPAL = ('funded', 'risk', 'switch', 'probe', 'endogenous_probe', 'return', 'endogenous_return', 'motor', 'joint', 'error')
inspect = study.inspect


def inputs():
    archived = {row['seed']: row for row in read_runs(study.OUT)}
    return [(*spec, archived[spec[1]['seed']]) for spec in study.inputs()]


def intake_data(life, prepared):
    earlier, age, booked, bought, _ = prepared
    quote = study.inspect(life, life.age(earlier, study.DECIDE), study.DECIDE, age)
    funded = booked & bought & (quote['balance'] > 0)
    return quote, funded


def sensitivity(offer, booked, funded, monitor, fits, levels):
    factual_risk = study.compare_risks(offer, monitor)
    baseline = study.select(offer, booked, 'ASSESS', fits, factual_risk) >= study.shared.LEFT
    intersects = np.zeros(len(funded), dtype=bool)
    largest = np.zeros(len(funded))
    for level in levels:
        witness = np.where(funded, level, offer['witness'])
        risk = study.compare_risks(offer | {'witness': witness}, monitor)
        choice = study.select(offer, booked, 'ASSESS', fits, risk)
        intersects |= (choice >= study.shared.LEFT) != baseline
        largest = np.maximum(largest, np.abs(risk - factual_risk).max(axis=(1, 2)))
    return {'range_switch': funded & intersects, 'range_risk': funded & (largest >= .025), 'range_delta': largest}


def sample_until(lives, stage, target=TARGET):
    """Finish each offset and stop on the pre-intervention opportunity count alone."""
    funded = 0
    for offset, group in groupby(lives, key=lambda life: int(life.initial.tape['offset'][0])):
        for life in group:
            data, eligible = stage(life)
            funded += int(eligible.sum())
            yield data | {'offset': np.full(len(eligible), offset, dtype=np.int32)}
        if funded >= target:
            break


def paired_gap_read():
    """Pair the derived checksum gap in mathematically identical witness-only states."""
    controls = {}

    def read(life, state, phase, elapsed):
        offer = inspect(life, state, phase, elapsed)
        if phase not in controls:
            controls[phase] = state, offer['gap']
            return offer
        original, gap = controls[phase]
        amplified = np.abs(offer['gap'] - gap) > study.signed.PAIR_TOLERANCE
        if not amplified.any():
            return offer
        delta = (state['state'] - original['state']).numpy()
        witness = life.witness[:, 0].numpy()
        outside = delta - (delta * witness).sum(1, keepdims=True) * witness
        physical = np.abs(original['state'].numpy()).max(1, keepdims=True)
        atol = 64 * np.finfo(delta.dtype).eps * np.maximum(1., physical)
        if np.any(np.abs(outside) > atol) or not np.array_equal(state['scale'], original['scale']):
            raise ValueError('A changed checksum gap came from a substantive non-witness state change')
        bound = (2 * np.pi / .91) * atol / np.abs(state['scale'])
        if np.any(np.abs(offer['gap'] - gap) > bound + study.signed.PAIR_TOLERANCE):
            raise ValueError('A changed checksum gap exceeded the roundoff bound of the worn register')
        return offer | {'gap': np.where(amplified, gap, offer['gap'])}

    return read


def evaluate(life, original, booking, ordinary, controller, monitor, fits, levels):
    prepared = controller.before_decision(life, original, booking, ordinary, CONTEXT)
    quote, funded = intake_data(life, prepared)
    # The same prepared state supplied both to the stopping count and to the inherited assessor.
    with (patch.object(controller, 'before_decision', return_value=prepared),
          patch.object(study, 'inspect', paired_gap_read())):
        trace = study.execute(life, original, booking, ordinary, controller, monitor, fits, CONTEXT)
    np.testing.assert_array_equal(trace['funded'], funded)
    changed = sensitivity(quote, prepared[2], funded, monitor, fits, levels)
    return trace | changed | {'paid_reference': prepared[2] & prepared[3]}, funded


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration_spec, policy, aged, learned, timed, evaluation, reliance_record, registered, directory=None):
    args, lineage, options, parts = study.signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                         earlier, booking_spec, prior_study, calibration_spec, policy, aged)
    seed = args[0]
    parents = (learned, timed, evaluation, reliance_record, registered)
    if any(row['seed'] != seed or row['lineage'] != lineage for row in parents):
        raise ValueError('The replication inherited coefficients from a different carrier')
    original, booking, repair, ordinary, motor = parts
    archive = study.FILES.read_file(registered['archive'])
    monitor = coefficients(archive, 'monitor', study.evaluator.HEADS)
    fits = coefficients(archive, 'value', study.MODELS)
    previous = study.FILES.read_file(reliance_record['archive'])
    old_motor = coefficients(previous, 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(learned),
                                  study.reliance.inherited_heads(evaluation), old_motor, repair, motor)
    recent = archive['calibrate_booked'] & (archive['calibrate_elapsed'] == 1)
    levels = np.quantile(archive['calibrate_witness'][recent], [.05, .25, .50, .75, .95])
    row, arrays = {'seed': seed, 'lineage': lineage, 'result': {}}, {'development_levels': levels}
    for law, shifted in study.relay.LAWS:
        lives = study.samples(args, shifted, HELD, *options)

        def stage(life):
            return evaluate(life, original, booking, ordinary, controller, monitor, fits, levels)

        data = study.relay.live.early.concatenate(list(sample_until(lives, stage)))
        base = study.assess(data)
        base.update(episodes=len(np.unique(data['offset'])), trials=len(data['funded']), target=base['funded'] >= TARGET,
                    paid_reference=int(data['paid_reference'].sum()), range_switch=int(data['range_switch'].sum()),
                    range_risk=int(data['range_risk'].sum()))
        row['result'][law] = base
        arrays.update({f'{law}_{key}': value for key, value in data.items()})
        print(f'{seed} {law}: {base["funded"]} funded acquired offers from {base["episodes"]} offsets', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, seed, 'acquired_reliability_replication', arrays)
    return row, arrays


def report(rows):
    lines = ['# P7ax acquired replication of reliability routing', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        cells = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{key} {sum(c[key] for c in cells)}/{len(cells)}.'
                   for key in ('target', 'evaluates', 'redirects', 'closes', 'specialists', 'useful')), '']
        fields = ('episodes', 'trials', 'booked', 'paid_reference', *PRINCIPAL, 'range_risk', 'range_switch')
        lines += [*(f'{key} {sum(c[key] for c in cells)}.' for key in fields), '',
                  'Funded offers by seed ' + ', '.join(str(c['funded']) for c in cells) + '.', '',
                  f'Median signed-risk Brier gain {median(c["gain_risk"] for c in cells):+.6f}.',
                  f'Median verification gain {median(c["gain"] for c in cells):+.6f}.', '']
        for metric in ('loss', 'final'):
            lines += [*(f'{metric} {arm} {median(c[metric][arm] for c in cells):.6f}.' for arm in study.ARMS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ax_acquired_reliability_replication', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
