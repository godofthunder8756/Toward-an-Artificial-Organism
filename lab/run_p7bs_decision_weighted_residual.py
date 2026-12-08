"""Train residual corrections through their effect on the two paid action scores."""

from pathlib import Path

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7br_error_frequency_value as preceding
from tools.engineering_run import run


factored, future, trial = preceding.factored, preceding.future, preceding.trial
OUT = Path('p7bs_decision_weighted_residual/development')
SOURCES = ('../docs/P7BS_DECISION_WEIGHTED_RESIDUAL_PROTOCOL.md', 'run_p7bs_decision_weighted_residual.py',
           'test_p7bs_decision_weighted_residual.py', *preceding.SOURCES)
HELD = range(7200, 7208)
PENALTY = 15.
ARMS = ('PROJECTED', 'UNWEIGHTED', 'MARGIN', 'COVARIANCE', 'PRODUCT', 'EVENT_RISK', 'DIRECT', 'FIXED')


def subset(data, rows):
    return {k: v[rows] for k, v in data.items()}


def crossfit(data):
    groups = data['offset']
    result = np.empty((len(groups), *data['components'].shape[2:-1], 5))
    if len(np.unique(groups)) < 2:
        raise ValueError('Correction fitting requires at least two independent offsets')
    for offset in np.unique(groups):
        held = groups == offset
        _, result[held] = factored.predict(subset(data, ~held), subset(data, held))
    return result


def influence(moments):
    movement = moments[..., 0].clip(-1., 1.)
    targets = movement.shape[-2] * movement.shape[-1]
    return (2. / targets) * movement * np.array([1., -1.])[None, :, None, None]


def standardize(inputs, center, scale):
    return np.column_stack(((inputs - center) / scale, np.ones(len(inputs))))


def fit_corrections(data):
    baseline = crossfit(data)
    truth = factored.statistics(data['components'])
    residual = truth[..., 1] - baseline[..., 1].clip(-1., 1.)
    multipliers = influence(baseline)
    target = (multipliers * residual).sum(axis=(1, 2, 3))
    x = factored.local_cues(data)
    center, scale = x.mean(0), x.std(0).clip(.05)
    design = standardize(x, center, scale)
    weights = multipliers.reshape(len(x), -1)
    power = max(1e-6, np.sqrt(np.square(weights).mean()))
    projected = (design[:, :, None] * (weights[:, None, :] / power)).reshape(len(x), -1)

    def fit(features, outcomes):
        return np.linalg.solve(features.T @ features + PENALTY * np.eye(features.shape[1]), features.T @ outcomes)

    return {'center': center, 'scale': scale,
            'PROJECTED': fit(projected, target / power).reshape(design.shape[1], -1),
            'UNWEIGHTED': fit(design, residual.reshape(len(x), -1)), 'MARGIN': fit(design, target)}


def predict(training, held, fit):
    values = preceding.predictions(training, held)
    _, moments = factored.predict(training, held)
    x = standardize(factored.local_cues(held), fit['center'], fit['scale'])
    for arm in ('PROJECTED', 'UNWEIGHTED'):
        altered = moments.copy()
        r = moments[..., 1].clip(-1., 1.)
        changed = (r + (x @ fit[arm]).reshape(r.shape)).clip(-1., 1.)
        altered[..., 1] = changed
        values[f'value_{arm}'] = factored.value(altered, covariance=True)
        values[f'residual_{arm}'] = changed
    symmetric = .5 * (x @ fit['MARGIN'])[:, None] * np.array([1., -1.])
    values['value_MARGIN'] = (values['value_COVARIANCE'] + symmetric).clip(-1., 1.)
    return values


def assess(data):
    actual = data['draws'].mean(1)
    margin = actual[:, 0] - actual[:, 1]
    nonzero = np.abs(margin) > future.TOLERANCE
    result = {}
    for arm in ARMS:
        forecast = data[f'value_{arm}']
        choice = forecast.argmax(1)
        gain = actual[np.arange(len(actual)), choice]
        result[arm] = {'mean_gain': float(gain.mean()), 'regret': float((actual.max(1) - gain).mean()),
                       'probes': int((choice == 0).sum()),
                       'sign_hits': int((choice[nonzero] == actual[nonzero].argmax(1)).sum()),
                       'margin_mse': float(np.square(forecast[:, 0] - forecast[:, 1] - margin).mean())}
    lead = result['PROJECTED']['mean_gain'] - max(result[a]['mean_gain'] for a in ARMS[1:])
    return {'offers': len(actual), 'nonzero': int(nonzero.sum()), 'margin': lead,
            'passes': len(actual) >= factored.MIN_OFFERS and lead >= factored.MARGIN, 'arms': result}


def job(spec, world_fit, body_fit, outcome, reference, directory=None):
    args, options, parts, carrier = foundation_for(spec, world_fit)
    if args[0] != reference['seed'] or (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    carrier = StationaryAssessment(carrier.controller, carrier.monitor, work, carrier.repair_model, 'DIRECT')
    loop = SharedWorldReliance(RouteConditionedProbe(carrier, fit, 0., outcome['scale']), reader, 'ASSESS')
    tape = read(reference['archive'])
    training = {k[len('DEV_MATCHED_'):]: v for k, v in tape.items() if k.startswith('DEV_MATCHED_')}
    correction = fit_corrections(training)
    archive = {f'fit_{k}': v for k, v in correction.items()}
    row = {'seed': args[0], 'result': {}}
    for law, shifted in trial.study.relay.LAWS:
        lives = trial.carrier.samples(args, shifted, HELD, *options, last_phase=17)
        data = trial.study.relay.live.early.concatenate(
            [sample | {'batch': np.full(len(sample['draws']), batch)}
             for batch, life in enumerate(lives) for sample in factored.collect(life, loop, parts, args[0], shifted)])
        data.update(predict(training, data, correction))
        row['result'][law] = assess(data)
        archive.update({f'{law}_{key}': array for key, array in data.items()})
        print(f'{args[0]} {law} {len(data["draws"])} offers', flush=True)
    if directory is not None:
        row['archive'] = trial.study.FILES.save_file(directory, args[0], 'decision_weighted_residual', archive)
    return row, archive


def report(rows):
    lines = ['# P7bs action-sensitive residual correction', '']
    for law, _ in trial.study.relay.LAWS:
        table = [r['result'][law] for r in rows]
        offers = sum(r['offers'] for r in table)
        lines += [f'## {law}', '', f'Held offers {offers}. PROJECTED passes in {sum(r["passes"] for r in table)}/{len(rows)} substrates.',
                  '', '| Arm | Selected gain | Regret | Margin MSE |',
                  '| --- | ---: | ---: | ---: |']
        for arm in ARMS:
            gain, regret, mse = (sum(r['offers'] * r['arms'][arm][k] for r in table) / offers
                                 for k in ('mean_gain', 'regret', 'margin_mse'))
            lines.append(f'| {arm} | {gain:+.6f} | {regret:.6f} | {mse:.6f} |')
        lines.append('')
    count = sum(all(row['result'][law]['passes'] for law, _ in trial.study.relay.LAWS) for row in rows)
    lines.append(f'{count} of {len(rows)} substrates pass both laws.')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7bs_decision_weighted_residual', OUT, SOURCES, preceding.inputs, job, report, trial.study.FILES.read_file, __doc__)
