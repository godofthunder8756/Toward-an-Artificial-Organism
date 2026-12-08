"""Locate limits of local upkeep decisions with simulator-only diagnostic inputs."""

from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for
from live_route_conditioned_probe import RouteConditionedProbe
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bo_expected_record_value as learned
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


future, trial = learned.future, learned.trial
SOURCES = ('../docs/P7BP_STATE_OBSERVABILITY_PROTOCOL.md', 'run_p7bp_state_observability_audit.py',
           'test_p7bp_state_observability_audit.py', str(learned.OUT / 'raw.json'), *learned.SOURCES)
ARMS = ('LOCAL', 'BEFORE_PAYMENT', 'AFTER_PAYMENT', 'FIXED')


def match_rows(stored, cursor, key, rows, features):
    picked = []
    for j in rows:
        if cursor >= len(stored['offset']):
            break
        position = tuple(stored[k][cursor] for k in ('offset', 'phase', 'batch_row'))
        if position == (*key, j) and np.array_equal(features[j], stored['raw_cues'][cursor]):
            picked.append(j)
            cursor += 1
    return np.asarray(picked, dtype=int), cursor


def match_batches(lives, loop, parts, tape, seed, shifted):
    cursor, packets = 0, []
    for batch, life in enumerate(lives):
        state, quote, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, 'SCHEDULED')
        life.eligible, life.protection = eligible, 'WITNESS'
        offset = int(life.initial.tape['offset'][0])
        for frame in loop.rollout(life, state, quote, booked, eligible, future.PHASES):
            if frame.phase < future.MIN_PHASE:
                continue
            available = eligible & frame.offer['last_switch'] & (frame.offer['balance'] > 0)
            if not available.any():
                continue
            features = allocator_features(frame.offer, frame.assessment, frame.phase, 'DIRECT')
            rows, end = match_rows(tape, cursor, (offset, frame.phase), np.flatnonzero(available), features)
            if not len(rows):
                continue
            use = np.zeros_like(available)
            use[rows] = True
            branches = future.treatment(life, loop, frame, booked, eligible, use)
            observed, paired = future.measure(life, loop, branches)
            np.testing.assert_array_equal(paired[rows], True)
            np.testing.assert_array_equal(observed[rows], tape['native'][cursor:end])
            here = frame.phase - 5
            unstable = future.lane_regimes(life, seed, offset, shifted, frame.phase)
            port = frame.offer['port']
            lanes = np.column_stack((port, 1 - port))
            row_idx = np.arange(len(port))[:, None]
            old = life.read_witness(frame.state)
            before = np.column_stack((old, np.abs(old), unstable[row_idx, lanes], life.bias[here][row_idx, lanes],
                                      life.gain[here][row_idx, lanes], life.read_store(frame.state)))
            new, suppressed, protected, diverted = [life.read_witness(carrier) for intact, control, _ in branches
                                                    for carrier in (intact.after, control)]
            after = np.column_stack((new, suppressed, protected, diverted,
                                     np.abs(new) - np.abs(suppressed), np.abs(new - suppressed)))
            packets.append({'batch': np.full(len(rows), batch), 'before': before[rows], 'after': after[rows]})
            cursor = end
    if cursor != len(tape['offset']):
        raise ValueError(f'Only recovered {cursor} of {len(tape["offset"])} original experimental offers')
    return tape | trial.study.relay.live.early.concatenate(packets)


def recover(spec, world_fit, body_fit, outcome, indexed):
    args, options, parts, base = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    loop = SharedWorldReliance(RouteConditionedProbe(base, fit, 0., outcome['scale']), reader, 'ASSESS')
    keys = ('raw_cues', 'risk_contrast', 'draws', 'native', 'offset', 'phase', 'batch_row')
    data = {}
    for name, offsets, row in indexed:
        archive = read(row['archive'])
        for law, shifted in trial.study.relay.LAWS:
            if name == 'TRAIN' and shifted:
                continue
            tape = {k: archive[f'{law}_{k}'] for k in keys}
            lives = trial.carrier.samples(args, shifted, offsets, *options, last_phase=17)
            data[f'{name}_{law}'] = match_batches(lives, loop, parts, tape, args[0], shifted)
    return data


def select(training, held):
    expected = training['draws'].mean(1)

    def views(data):
        local = np.column_stack((data['raw_cues'], data['risk_contrast']))
        before = np.column_stack((local, data['before']))
        return local, before, np.column_stack((before, data['after']))

    ridge = trial.study.chain.study.ridge
    result = {arm: trial.study.predict(test, ridge(train, expected)).argmax(1)
              for arm, train, test in zip(ARMS[:-1], views(training), views(held), strict=True)}
    result['FIXED'] = np.full(len(held['draws']), expected.mean(0).argmax())
    return result


def assess(data, actions):
    value = data['draws'].mean(1)
    measures = {}
    for arm, choice in actions.items():
        gain = value[np.arange(len(value)), choice]
        measures[arm] = {'gain': float(gain.mean()), 'regret': float((value.max(1) - gain).mean()),
                         'probe': int((choice == 0).sum())}
    return {'offers': len(value), 'arms': measures}


def inputs():
    fitted = {r['seed']: r for r in read_runs(future.OUT)}
    held = {r['seed']: r for r in read_runs(learned.OUT)}
    return [(*spec, (('TRAIN', future.OFFSETS, fitted[spec[1]['seed']]), ('HELD', learned.HELD, held[spec[1]['seed']])))
            for spec in future.inputs()]


def main():
    origin = record('run_p7bp_state_observability_audit')
    if not origin['tracked_tree_clean']:
        raise SystemExit('Commit the audit design before collecting data')
    hashes = {path: sha(path) for path in SOURCES}
    specs = inputs()
    with ProcessPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(recover, *item) for item in specs]
        tapes = {item[1]['seed']: result.result() for item, result in zip(specs, futures, strict=True)}
    rows = []
    for seed, tape in tapes.items():
        training = trial.study.relay.live.early.concatenate([d['TRAIN_MATCHED'] for k, d in tapes.items() if k != seed])
        result = {}
        for law, _ in trial.study.relay.LAWS:
            held = tape[f'HELD_{law}']
            result[law] = assess(held, select(training, held))
        rows.append({'seed': seed, 'result': result})
    print(json.dumps({'runs': rows, 'provenance': origin, 'sources': hashes}, indent=2))


if __name__ == '__main__':
    main()
