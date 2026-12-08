"""Learn separately how a paid record changes a forecast and how its error changes."""

from pathlib import Path
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bn_future_noise_forks as future
from tools.engineering_run import run


trial = future.trial
OUT = Path('p7bq_factored_assessment_value/development')
SOURCES = ('../docs/P7BQ_FACTORED_ASSESSMENT_VALUE_PROTOCOL.md', 'run_p7bq_factored_assessment_value.py',
           'test_p7bq_factored_assessment_value.py', *future.SOURCES)
DEVELOP = range(7140, 7148)
HELD = range(7150, 7158)
ARMS = ('COVARIANCE', 'PRODUCT', 'DIRECT', 'FIXED')
MIN_OFFERS = 40
MARGIN = .001


def components(intact, suppressed, truth):
    movement = intact - suppressed
    residual = truth - suppressed
    gain = (np.square(residual) - np.square(truth - intact)).mean(axis=(1, 2))
    return movement, residual, gain


def collect(life, loop, parts, seed, shifted):
    observed = []

    def observe(model, quote, suppressed):
        movement, residual, gain = components(model.assess(quote), model.assess(suppressed), quote['errors'])
        observed.append(np.stack((movement, residual), axis=-1))
        return gain

    with patch.object(trial, 'information_gain', observe):
        batches = future.collect(life, loop, parts, seed, shifted)
    stride = 2 * (future.DRAWS + 1)
    if len(observed) != len(batches) * stride:
        raise ValueError('A recorded fork lost one of its two physical action branches')
    for i, batch in enumerate(batches):
        draws = np.stack(observed[i * stride:(i + 1) * stride], axis=1)
        n, _, lanes, targets, terms = draws.shape
        current, later = np.split(draws.reshape(n, -1, 2, lanes, targets, terms), [1], axis=1)
        rows = batch['batch_row']
        for actual, component in ((batch['native'], current[rows, 0]), (batch['draws'], later[rows])):
            d, r = np.moveaxis(component, -1, 0)
            np.testing.assert_allclose((2. * d * r - d**2).mean(axis=(-2, -1)), actual, rtol=0., atol=2e-15)
        batch['components'] = later[rows]
    return batches


def local_cues(data):
    return np.column_stack((data['raw_cues'], data['risk_contrast']))


def statistics(forks):
    d, r = np.moveaxis(forks, -1, 0)
    d_mean, r_mean = d.mean(1), r.mean(1)
    cov = (d * r).mean(1) - d_mean * r_mean
    return np.stack((d_mean, r_mean, (d**2).mean(1), (r**2).mean(1), cov), axis=-1)


def value(moments, *, covariance):
    d, r, d2, r2, cov = np.moveaxis(moments, -1, 0)
    d, r = d.clip(-1., 1.), r.clip(-1., 1.)
    d2, r2 = d2.clip(d**2, 1.), r2.clip(r**2, 1.)
    bound = np.sqrt((d2 - d**2) * (r2 - r**2))
    cross = cov.clip(-bound, bound) if covariance else 0.
    return (2. * (d * r + cross) - d2).mean(axis=(-2, -1)).clip(-1., 1.)


def predict(training, held):
    ridge = trial.study.chain.study.ridge
    x, new = local_cues(training), local_cues(held)
    gain = training['draws'].mean(1)
    moment = statistics(training['components'])
    predicted = trial.study.predict(new, ridge(x, moment.reshape(len(x), -1)))
    moment = predicted.reshape(len(new), *moment.shape[1:])
    values = {'COVARIANCE': value(moment, covariance=True), 'PRODUCT': value(moment, covariance=False),
              'DIRECT': trial.study.predict(new, ridge(x, gain)),
              'FIXED': np.broadcast_to(gain.mean(0), (len(new), 2))}
    return values, moment


def assess(data):
    actual = data['draws'].mean(1)
    nonzero = np.abs(actual[:, 0] - actual[:, 1]) > future.TOLERANCE
    results = {}
    for arm in ARMS:
        scores = data[f'value_{arm}']
        choice = scores.argmax(1)
        gain = actual[np.arange(len(choice)), choice]
        results[arm] = {'mean_gain': float(gain.mean()), 'regret': float((actual.max(1) - gain).mean()),
                        'sign_hits': int((choice[nonzero] == actual[nonzero].argmax(1)).sum()),
                        'probes': int((choice == 0).sum()), 'rmse': float(np.sqrt(np.square(scores - actual).mean()))}
    lead = results['COVARIANCE']['mean_gain'] - max(results[a]['mean_gain'] for a in ARMS[1:])
    return {'offers': len(actual), 'nonzero': int(nonzero.sum()), 'margin': lead,
            'passes': len(actual) >= MIN_OFFERS and lead >= MARGIN, 'arms': results}


def job(spec, world_fit, body_fit, outcome, directory=None):
    args, options, parts, base = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    loop = SharedWorldReliance(RouteConditionedProbe(base, fit, 0., outcome['scale']), reader, 'ASSESS')
    archive = {}
    row = {'seed': args[0], 'result': {}}
    for part, laws, offsets in (('DEV', trial.study.relay.LAWS[:1], DEVELOP), ('HELD', trial.study.relay.LAWS, HELD)):
        for law, shifted in laws:
            lives = trial.carrier.samples(args, shifted, offsets, *options, last_phase=17)
            data = trial.study.relay.live.early.concatenate(
                [sample | {'batch': np.full(len(sample['draws']), batch)}
                 for batch, life in enumerate(lives) for sample in collect(life, loop, parts, args[0], shifted)])
            if part == 'DEV':
                training = data
                row['development_offers'] = len(data['draws'])
            else:
                values, moment = predict(training, data)
                data.update({f'value_{arm}': val for arm, val in values.items()}, predicted_moments=moment)
                row['result'][law] = assess(data)
            archive.update({f'{part}_{law}_{key}': array for key, array in data.items()})
            print(f'{args[0]} {part} {law} {len(data["draws"])} offers', flush=True)
    if directory is not None:
        row['archive'] = trial.study.FILES.save_file(directory, args[0], 'factored_assessment_value', archive)
    return row, archive


def report(rows):
    lines = ['# P7bq factored assessment value', '', f'Development offers {sum(r["development_offers"] for r in rows)}.', '']
    for law, _ in trial.study.relay.LAWS:
        table = [r['result'][law] for r in rows]
        offers = sum(r['offers'] for r in table)
        ranked = sum(r['nonzero'] for r in table)
        lines += [f'## {law}', '', f'Held offers {offers}. COVARIANCE passes in {sum(r["passes"] for r in table)}/{len(rows)} substrates.',
                  '', '| Arm | Selected gain | Regret | Direction agreement |', '| --- | ---: | ---: | ---: |']
        for arm in ARMS:
            gain, regret = (sum(r['offers'] * r['arms'][arm][k] for r in table) / offers for k in ('mean_gain', 'regret'))
            hit = sum(r['arms'][arm]['sign_hits'] for r in table) / max(1, ranked)
            lines.append(f'| {arm} | {gain:+.6f} | {regret:.6f} | {hit:.1%} |')
        lines.append('')
    count = sum(all(row['result'][law]['passes'] for law, _ in trial.study.relay.LAWS) for row in rows)
    lines.append(f'{count} of {len(rows)} substrates pass both laws.')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7bq_factored_assessment_value', OUT, SOURCES, future.inputs, job, report, trial.study.FILES.read_file, __doc__)
