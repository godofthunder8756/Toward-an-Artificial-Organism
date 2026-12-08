"""Use separate bounded predictions of future errors and withheld-record forecasts."""

from pathlib import Path

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p5zs_internal_witness as logistic
import run_p7bq_factored_assessment_value as factored
from tools.engineering_run import run


trial, future = factored.trial, factored.future
OUT = Path('p7br_error_frequency_value/development')
SOURCES = ('../docs/P7BR_ERROR_FREQUENCY_PROTOCOL.md', 'run_p7br_error_frequency_value.py',
           'test_p7br_error_frequency_value.py', str(factored.OUT / 'raw.json'), *factored.SOURCES)
HELD = range(7170, 7178)
ARMS = ('EVENT_RISK', 'EVENT_PRODUCT', 'COVARIANCE', 'PRODUCT', 'DIRECT', 'FIXED')


def separate_targets(data):
    residual = data['components'][..., 1]
    event = residual > 0.
    withheld = event - residual
    if not ((withheld > 0.) & (withheld < 1.)).all():
        raise ValueError('The event cannot be recovered uniquely from this residual')
    return event, withheld


def predictions(training, held):
    values, moments = factored.predict(training, held)
    x, new = factored.local_cues(training), factored.local_cues(held)
    outcomes, absence = separate_targets(training)
    mean_event = outcomes.mean(1)
    mean_absence = absence.mean(1)
    shape = mean_event.shape[1:]
    fits = [logistic.fit_logistic(x, y) for y in mean_event.reshape(len(x), -1).T]
    event = np.column_stack([logistic.predict(new, fit) for fit in fits]).reshape(len(new), *shape)
    ridge = trial.study.chain.study.ridge(x, mean_absence.reshape(len(x), -1))
    withheld = trial.study.predict(new, ridge).reshape(event.shape).clip(.01, .99)
    altered = moments.copy()
    altered[..., 1] = event - withheld
    values.update(EVENT_RISK=factored.value(altered, covariance=True),
                  EVENT_PRODUCT=factored.value(altered, covariance=False))
    return {f'value_{name}': score for name, score in values.items()} | {
        'event': event, 'withheld': withheld, 'original_residual': moments[..., 1],
        'event_constant': np.broadcast_to(mean_event.mean(0), event.shape)}


def assess(data):
    actual = data['draws'].mean(1)
    event, withheld = separate_targets(data)
    nonzero = np.abs(actual[:, 0] - actual[:, 1]) > future.TOLERANCE
    result = {}
    for name in ARMS:
        choice = data[f'value_{name}'].argmax(1)
        gain = actual[np.arange(len(choice)), choice]
        result[name] = {'mean_gain': float(gain.mean()), 'regret': float((actual.max(1) - gain).mean()),
                        'probes': int((choice == 0).sum()), 'sign_hits': int((choice[nonzero] == actual[nonzero].argmax(1)).sum())}
    residual = (event - withheld).mean(1)
    errors = {'frequency_brier': float(np.square(data['event'][:, None] - event).mean()),
              'constant_frequency_brier': float(np.square(data['event_constant'][:, None] - event).mean()),
              'residual_mse': float(np.square(data['event'] - data['withheld'] - residual).mean()),
              'original_residual_mse': float(np.square(data['original_residual'] - residual).mean())}
    lead = result['EVENT_RISK']['mean_gain'] - max(result[a]['mean_gain'] for a in ARMS[1:])
    return {'offers': len(actual), 'nonzero': int(nonzero.sum()), 'margin': lead,
            'passes': len(actual) >= factored.MIN_OFFERS and lead >= factored.MARGIN, 'arms': result, 'errors': errors}


def inputs():
    training = {r['seed']: r for r in read_runs(factored.OUT)}
    return [(*spec, training[spec[1]['seed']]) for spec in future.inputs()]


def job(spec, world_fit, body_fit, outcome, reference, directory=None):
    args, options, parts, base = foundation_for(spec, world_fit)
    read = trial.study.FILES.read_file
    if args[0] != reference['seed'] or (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    loop = SharedWorldReliance(RouteConditionedProbe(base, fit, 0., outcome['scale']), reader, 'ASSESS')
    tape = read(reference['archive'])
    training = {k[len('DEV_MATCHED_'):]: v for k, v in tape.items() if k.startswith('DEV_MATCHED_')}
    archive = {}
    row = {'seed': args[0], 'result': {}}
    for law, shifted in trial.study.relay.LAWS:
        lives = trial.carrier.samples(args, shifted, HELD, *options, last_phase=17)
        data = trial.study.relay.live.early.concatenate(
            [sample | {'batch': np.full(len(sample['draws']), batch)}
             for batch, life in enumerate(lives) for sample in factored.collect(life, loop, parts, args[0], shifted)])
        data.update(predictions(training, data))
        row['result'][law] = assess(data)
        archive.update({f'{law}_{key}': array for key, array in data.items()})
        print(f'{args[0]} {law} {len(data["draws"])} offers', flush=True)
    if directory is not None:
        row['archive'] = trial.study.FILES.save_file(directory, args[0], 'error_frequency_value', archive)
    return row, archive


def report(rows):
    lines = ['# P7br error frequency versus withheld-record forecast', '']
    for law, _ in trial.study.relay.LAWS:
        table = [r['result'][law] for r in rows]
        offers = sum(r['offers'] for r in table)
        lines += [f'## {law}', '', f'Held offers {offers}. EVENT_RISK passes in {sum(r["passes"] for r in table)}/{len(rows)} substrates.',
                  '', '| Arm | Selected gain | Regret |', '| --- | ---: | ---: |']
        for arm in ARMS:
            gain, regret = (sum(r['offers'] * r['arms'][arm][k] for r in table) / offers for k in ('mean_gain', 'regret'))
            lines.append(f'| {arm} | {gain:+.6f} | {regret:.6f} |')
        lines.append('')
        for key in table[0]['errors']:
            error = sum(r['offers'] * r['errors'][key] for r in table) / offers
            lines.append(f'{key} = {error:.6f}')
        lines.append('')
    count = sum(all(row['result'][law]['passes'] for law, _ in trial.study.relay.LAWS) for row in rows)
    lines.append(f'{count} of {len(rows)} substrates pass both laws.')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7br_error_frequency_value', OUT, SOURCES, inputs, job, report, trial.study.FILES.read_file, __doc__)
