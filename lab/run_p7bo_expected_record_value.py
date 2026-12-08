"""Test whether learning from averaged futures transfers to a new substrate and offers."""

from pathlib import Path

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bn_future_noise_forks as future
from tools.engineering_run import run


trial = future.trial
OUT = Path('p7bo_expected_record_value/development')
SOURCES = ('../docs/P7BO_EXPECTED_RECORD_VALUE_PROTOCOL.md', 'run_p7bo_expected_record_value.py',
           'test_p7bo_expected_record_value.py', str(future.OUT / 'raw.json'), *future.SOURCES)
HELD = range(7130, 7136)
ARMS = ('EXPECTED', 'NATIVE', 'EXPECTED_RAW', 'NATIVE_RAW', 'FIXED')
MIN_OFFERS = 30
GAIN = .001


def inputs():
    reference = read_runs(future.OUT)
    return [(*spec, [r for r in reference if r['seed'] != spec[1]['seed']])
            for spec in future.inputs()]


def law_data(data, law):
    prefix = f'{law}_'
    return {key[len(prefix):]: value for key, value in data.items() if key.startswith(prefix)}


def cues(data):
    raw = data['raw_cues']
    return raw, np.column_stack((raw, data['risk_contrast']))


def model_choices(training, held):
    before_raw, before_assessed = cues(training)
    after_raw, after_assessed = cues(held)
    expected = training['draws'].mean(1)
    native = training['native']
    ridge = trial.study.chain.study.ridge
    actions = {}
    for arm, before, after, targets in (
            ('EXPECTED', before_assessed, after_assessed, expected),
            ('NATIVE', before_assessed, after_assessed, native),
            ('EXPECTED_RAW', before_raw, after_raw, expected),
            ('NATIVE_RAW', before_raw, after_raw, native)):
        actions[arm] = trial.study.predict(after, ridge(before, targets)).argmax(1)
    actions['FIXED'] = np.full(len(after_raw), expected.mean(0).argmax())
    return actions


def assess(data):
    actual = data['draws'].mean(1)
    rank = actual[:, 0] - actual[:, 1]
    nonzero = np.abs(rank) > future.TOLERANCE
    rows = np.arange(len(actual))
    results = {}
    for arm in ARMS:
        choice = data[f'choice_{arm}']
        gain = actual[rows, choice]
        results[arm] = {'mean_gain': float(gain.mean()), 'regret': float((actual.max(1) - gain).mean()),
                        'probe': int((choice == 0).sum()), 'sign_hits': int(((choice == 0) == (rank > 0))[nonzero].sum())}
    margin = results['EXPECTED']['mean_gain'] - max(results[a]['mean_gain'] for a in ARMS[1:])
    return {'offers': len(actual), 'nonzero': int(nonzero.sum()), 'margin': margin,
            'passes': len(actual) >= MIN_OFFERS and margin >= GAIN, 'arms': results}


def job(spec, world_fit, body_fit, outcome, reference, directory=None):
    args, options, parts, base = foundation_for(spec, world_fit)
    read = trial.study.FILES.read_file
    training = trial.study.relay.live.early.concatenate([law_data(read(r['archive']), 'MATCHED') for r in reference])
    if len(reference) != 7 or any(r['seed'] == args[0] for r in reference):
        raise ValueError('Development must exclude the evaluated substrate')
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    loop = SharedWorldReliance(RouteConditionedProbe(base, fit, 0., outcome['scale']), reader, 'ASSESS')
    row, archive = {'seed': args[0], 'dev_offers': len(training['draws']), 'result': {}}, {}
    for law, shifted in trial.study.relay.LAWS:
        lives = trial.carrier.samples(args, shifted, HELD, *options, last_phase=17)
        data = trial.study.relay.live.early.concatenate(
            [sample for life in lives for sample in future.collect(life, loop, parts, args[0], shifted)])
        data.update({f'choice_{arm}': x for arm, x in model_choices(training, data).items()})
        row['result'][law] = assess(data)
        archive.update({f'{law}_{k}': v for k, v in data.items()})
        print(f'{args[0]} {law} {len(data["draws"])} held offers', flush=True)
    if directory is not None:
        row['archive'] = trial.study.FILES.save_file(directory, args[0], 'expected_record_value', archive)
    return row, archive


def report(rows):
    lines = ['# P7bo expected record value across substrates', '']
    for law, _ in trial.study.relay.LAWS:
        table = [row['result'][law] for row in rows]
        offers, nonzero = sum(s['offers'] for s in table), sum(s['nonzero'] for s in table)
        lines += [f'## {law}', '', f'Held offers {offers}. EXPECTED passes on {sum(r["passes"] for r in table)}/{len(rows)} substrates.',
                  '', '| Arm | Mean gain | Mean regret | Direction agreement |',
                  '| --- | ---: | ---: | ---: |']
        for arm in ARMS:
            gain, regret = [sum(r['offers'] * r['arms'][arm][k] for r in table) / offers
                            for k in ('mean_gain', 'regret')]
            direction = sum(r['arms'][arm]['sign_hits'] for r in table) / max(1, nonzero)
            lines.append(f'| {arm} | {gain:+.6f} | {regret:.6f} | {direction:.1%} |')
        lines.append('')
    success = sum(all(r['passes'] for r in row['result'].values()) for row in rows)
    lines.append(f'{success} of {len(rows)} substrates pass under both laws.')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7bo_expected_record_value', OUT, SOURCES, inputs, job, report, trial.study.FILES.read_file, __doc__)
