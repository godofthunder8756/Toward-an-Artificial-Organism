"""Score the information heads on the same inherited post-switch offers."""

from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bk_route_conditioned_renewal as trial


def probe_offers(life, context, parts, frozen, alternatives, models, typical):
    state, quote, booked, eligible = trial.upkeep.intake(life, parts, frozen.controller, context)
    life.eligible, life.protection = eligible, 'WITNESS'
    history = frozen.rollout(life, state, quote, booked, eligible, trial.PHASES)
    windows = np.zeros(len(eligible), int)
    paid = np.zeros(len(eligible), int)
    rows = []
    for frame in history[:-1]:
        use = eligible & frame.offer['last_switch'] & (frame.offer['balance'] > 0)
        windows += use
        paid += use & frame.payment['bought']
        if not use.any():
            continue
        probe = trial.previous.work_branch(life, frozen, frame, trial.study.joint.RENEW, booked, eligible)
        observed, paired = trial.purchase_gain(life, frozen, probe, eligible)
        chosen = use & paired
        x = allocator_features(frame.offer, frame.assessment, frame.phase, 'DIRECT')[chosen]
        predictions = {k: trial.study.predict(x, v)[:, 0] for k, v in models.items()}
        predictions['MEAN'] = np.full(len(x), typical)
        decisions = {arm: alternate.choose(frame.offer, frame.assessment, frame.phase, booked, eligible)[chosen] == trial.study.joint.RENEW
                     for arm, alternate in alternatives.items()}
        rows.append({'gain': observed[chosen], **{f'{arm}_forecast': p for arm, p in predictions.items()},
                     **{f'{arm}_buy': selected for arm, selected in decisions.items()}})
    return rows, windows, paid


def describe(rows):
    actual = rows['gain']
    result = {'paired': len(actual), 'positive': int((actual > 1e-6).sum()), 'negative': int((actual < -1e-6).sum()),
              'sum_gain': float(actual.sum())}
    for arm in trial.ARMS:
        bought = rows[f'{arm}_buy']
        record = {'purchases': int(bought.sum()), 'purchases_positive': int((bought & (actual > 1e-6)).sum()),
                  'purchases_negative': int((bought & (actual < -1e-6)).sum()), 'purchases_gain': float(actual[bought].sum())}
        if arm != 'FROZEN':
            forecast = rows[f'{arm}_forecast']
            record.update(squared_error=float(np.square(forecast - actual).sum()),
                          nonzero_sign_hits=int(((forecast > 0.) == (actual > 0.))[np.abs(actual) > 1e-6].sum()))
        result[arm] = record
    return result


def job(spec, source, allocator, outcome):
    args, options, parts, base = foundation_for(spec, source)
    if (outcome['lineage'], allocator['lineage']) != (source['lineage'], source['lineage']):
        raise ValueError('The fitted information heads and archived offers have different physical lineages')
    read = trial.study.FILES.read_file
    fitted = read(outcome['archive'])
    models = coefficients(fitted, 'fit', ('ROUTED', 'POOLED'))
    work = coefficients(read(allocator['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(source['archive']), 'fit', ('LONG',))['LONG']
    body = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    typical = outcome['mean_gain']
    alternatives = {arm: RouteConditionedProbe(body, models.get(arm), typical if arm == 'MEAN' else 0., outcome['scale'])
                    for arm in trial.ARMS}
    frozen = SharedWorldReliance(alternatives['FROZEN'], reader, 'ASSESS')
    result = {'seed': args[0], 'result': {}}
    for law, shifted in trial.study.relay.LAWS:
        for context in trial.study.signed.parent.MODES:
            prefix = f'{law}_{context}_'
            offsets = np.unique(fitted[prefix + 'offset']).tolist()
            rows, available, paid = [], [], []
            for life in trial.carrier.samples(args, shifted, offsets, *options, last_phase=22):
                observed, windows, bought = probe_offers(life, context, parts, frozen, alternatives, models, typical)
                rows.extend(observed)
                available.append(windows)
                paid.append(bought)
            np.testing.assert_array_equal(np.concatenate(available), fitted[prefix + 'FROZEN_post_route'])
            np.testing.assert_array_equal(np.concatenate(paid), fitted[prefix + 'FROZEN_post_route_probe'])
            if rows:
                result['result'][f'{law}_{context}'] = describe(trial.study.relay.live.early.concatenate(rows))
    return result


def main():
    outcomes = {row['seed']: row for row in read_runs(trial.OUT)}
    with ProcessPoolExecutor(max_workers=4) as pool:
        work = [pool.submit(job, *spec, outcomes[spec[1]['seed']]) for spec in trial.inputs()]
        print(json.dumps([task.result() for task in work], indent=2))


if __name__ == '__main__':
    main()
