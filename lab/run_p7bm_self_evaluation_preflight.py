"""Measure whether counterfactual self-evaluation improves paid maintenance selection."""

from concurrent.futures import ProcessPoolExecutor
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bl_probe_protection_preflight as screen
from tools.provenance import record


trial = screen.trial
DEVELOP = range(7090, 7098)
SCREEN = range(7100, 7104)


def assessment_features(offer, assessment, assess):
    port = offer['port']
    lane = np.column_stack((port, 1 - port))
    rows = np.arange(len(lane))[:, None]
    absent = assess(offer | {'witness': np.zeros_like(offer['witness'])})
    intact = assessment[rows, lane].reshape(len(port), 4)
    contrast = (assessment - absent)[rows, lane].reshape(len(port), 4)
    return intact, contrast


def collect(args, shifted, offsets, options, parts, loop, *, development):
    def features(offer, assessment, phase, arm):
        raw = allocator_features(offer, assessment, phase, arm)
        intact, contrast = assessment_features(offer, assessment, loop.assess)
        return np.column_stack((raw, intact, contrast))

    lives = trial.carrier.samples(args, shifted, offsets, *options, last_phase=17)
    with patch.object(screen, 'allocator_features', features):
        return screen.collect(lives, parts, loop, development=development)


def received_features(data):
    joined = data['features']
    raw, intact, contrast = joined[:, :-8], joined[:, -8:-4], joined[:, -4:]
    return {'RAW': raw, 'READ': np.column_stack((raw, intact)), 'CONTRAST': np.column_stack((raw, contrast))}


def evaluate(data, fits, mean):
    arms = {arm: screen.score(data | {'features': x}, fits[arm], mean)
            for arm, x in received_features(data).items()}
    result = {}
    for group, raw in arms['RAW'].items():
        metrics = {k: v for k, v in raw.items() if k != 'LEARNED'}
        result[group] = metrics | {arm: value[group]['LEARNED'] for arm, value in arms.items()}
    return result


def job(spec, world_fit, body_fit, outcome):
    args, options, parts, base = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    frozen = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    model = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    loop = SharedWorldReliance(RouteConditionedProbe(frozen, model, 0., outcome['scale']), reader, 'ASSESS')
    development = collect(args, False, DEVELOP, options, parts, loop, development=True)
    values = development['values']
    ridge = trial.study.chain.study.ridge
    fits = {arm: ridge(x, values) for arm, x in received_features(development).items()}
    mean = values.mean(0)
    result = {'seed': args[0], 'development': len(values), 'result': {}}
    for law, shifted in trial.study.relay.LAWS:
        testing = collect(args, shifted, SCREEN, options, parts, loop, development=False)
        result['result'][law] = evaluate(testing, fits, mean)
    return result


def main():
    provenance = record('run_p7bm_self_evaluation_preflight')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the preflight design before collecting data')
    outcomes = {r['seed']: r for r in read_runs(trial.OUT)}
    with ProcessPoolExecutor(max_workers=8) as pool:
        work = [pool.submit(job, *spec, outcomes[spec[1]['seed']]) for spec in trial.inputs()]
        print(json.dumps({'runs': [task.result() for task in work], 'provenance': provenance}, indent=2))


if __name__ == '__main__':
    main()
