"""Compare next-offer assessment value from renewing or protecting the same record."""

from concurrent.futures import ProcessPoolExecutor
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for, next_offer
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bk_route_conditioned_renewal as trial
from tools.provenance import record


DEVELOP = range(7070, 7078)
SCREEN = range(7080, 7083)
PHASES = range(10, 17)
RIVAL = ('PROBE', 'PROTECT')


def protection_gain(life, loop, frame, booked, eligible, use):
    protect = trial.previous.work_branch(life, loop, frame, trial.study.joint.PROTECT, booked, eligible)
    with patch.object(life, 'protection', 'DUMMY'):
        dummy = trial.previous.work_branch(life, loop, frame, trial.study.joint.PROTECT, booked, eligible)
    names = ('choice', 'purchase', 'spent', 'in_bank', 'command', 'routed', 'earned_token', 'next_balance', 'input_adc')
    trial.study.signed.check_same(protect.payment, dummy.payment, names, 'Diverting protection changed physical work')
    np.testing.assert_array_equal(protect.payment['witness_protected'][use], True)
    np.testing.assert_array_equal(dummy.payment['witness_protected'][use], False)
    state, quote = next_offer(life, protect)
    alternative, _ = next_offer(life, dummy)
    (_, removed), paired = trial.upkeep.paired_read(life, (state, alternative), protect.phase + 1, quote['elapsed'])
    return trial.information_gain(loop, quote, removed), paired


def collect(lives, parts, loop, *, development):
    batches = []
    for life in lives:
        context = trial.previous.learned.development_context(life) if development else 'SCHEDULED'
        state, quote, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, context)
        if not eligible.any():
            continue
        life.eligible, life.protection = eligible, 'WITNESS'
        for frame in loop.rollout(life, state, quote, booked, eligible, PHASES):
            affordable = eligible & (frame.offer['balance'] > 0)
            if not affordable.any():
                continue
            probe = trial.previous.work_branch(life, loop, frame, trial.study.joint.RENEW, booked, eligible)
            np.testing.assert_array_equal(probe.payment['spent'][affordable], 1)
            renewal, renewal_pair = trial.purchase_gain(life, loop, probe, eligible)
            protection, protection_pair = protection_gain(life, loop, frame, booked, eligible, affordable)
            paired = affordable & renewal_pair & protection_pair
            x = allocator_features(frame.offer, frame.assessment, frame.phase, 'DIRECT')
            batches.append({'features': x[paired], 'values': np.column_stack((renewal, protection))[paired],
                            'switched': frame.offer['last_switch'][paired]})
    return trial.study.relay.live.early.concatenate(batches)


def score(data, fit, mean):
    gain = data['values']
    learned = trial.study.predict(data['features'], fit)
    output = {}
    for group, rows in (('ALL', np.ones(len(gain), bool)), ('AFTER_SWITCH', data['switched'])):
        values, estimates = gain[rows], learned[rows]
        order = values[:, 0] - values[:, 1]
        nonzero = np.abs(order) > 1e-6
        metrics = {'offers': len(order), 'preferred_probe': int((order > 1e-6).sum()),
                   'preferred_protection': int((order < -1e-6).sum()),
                   'both_help': int((values > 1e-6).all(1).sum()), 'sum_values': values.sum(0).tolist()}
        for name, prediction in (('LEARNED', estimates), ('MEAN', np.broadcast_to(mean, values.shape))):
            choices = prediction.argmax(1)
            selected = values[np.arange(len(values)), choices]
            metrics[name] = {'sum_gain': float(selected.sum()),
                             'sum_regret': float((values.max(1) - selected).sum()),
                             'sign_hits': int((((prediction[:, 0] - prediction[:, 1]) > 0.) == (order > 0.))[nonzero].sum()),
                             'error': np.square(prediction - values).sum(0).tolist()}
        output[group] = metrics
    return output


def job(spec, world_fit, body_fit, outcome):
    args, options, parts, base = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    frozen = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    model = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    pooled = RouteConditionedProbe(frozen, model, 0., outcome['scale'])
    loop = SharedWorldReliance(pooled, reader, 'ASSESS')
    development = collect(trial.carrier.samples(args, False, DEVELOP, *options, last_phase=17),
                          parts, loop, development=True)
    x, values = development['features'], development['values']
    fit = trial.study.chain.study.ridge(x, values)
    result = {'seed': args[0], 'development': len(values), 'outputs': RIVAL, 'result': {}}
    for law, shifted in trial.study.relay.LAWS:
        samples = trial.carrier.samples(args, shifted, SCREEN, *options, last_phase=17)
        result['result'][law] = score(collect(samples, parts, loop, development=False), fit, values.mean(0))
    return result


def main():
    provenance = record('run_p7bl_probe_protection_preflight')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the preflight design before collecting data')
    outcomes = {r['seed']: r for r in read_runs(trial.OUT)}
    with ProcessPoolExecutor(max_workers=8) as pool:
        work = [pool.submit(job, *spec, outcomes[spec[1]['seed']]) for spec in trial.inputs()]
        print(json.dumps({'runs': [task.result() for task in work], 'provenance': provenance}, indent=2))


if __name__ == '__main__':
    main()
