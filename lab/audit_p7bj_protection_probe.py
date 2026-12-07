"""Replay each first sensing return that reverses under both physical cuts."""

import argparse
from dataclasses import replace
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import branch_details, for_row, foundation_for, next_offer, renewal_stages
from live_shared_world_reliance import SharedWorldReliance, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bj_paid_witness_protection as trial


study, world = trial.study, trial.world


def compare(life, loop, current, later, booked, eligible, mask, witness):
    held = life.write_witness(current.state, np.where(mask, witness, life.read_witness(current.state)))
    (_, cut), valid = trial.upkeep.paired_read(life, (current.state, held), current.phase, current.offer['elapsed'])
    np.testing.assert_array_equal(valid[mask], True)
    estimate = np.where(mask[:, None, None], loop.assess(cut), current.assessment)
    cue = current.offer | {'witness': np.where(mask, cut['witness'], current.offer['witness'])}
    variant = loop.step(life, current.state, current.offer, current.phase, booked, eligible, world=estimate, world_cue=cue)
    study.signed.check_same(current.payment, variant.payment, ('choice', 'command', 'actual', 'world_raw', 'world_options'),
                            'Changing the world reader changed the physical work')
    ready, quote = next_offer(life, variant)
    spending = loop.step(life, ready, quote, current.phase + 1, booked, eligible)
    crossed = (world.choice_at_balance(loop, later, spending.offer['balance'], booked, eligible),
               world.choice_at_balance(loop, spending, later.offer['balance'], booked, eligible))
    _, returned, _ = trial.earned_probe(life, loop, current, variant, later, booked, eligible, mask)
    np.testing.assert_array_equal(returned[mask], True)
    return {j: branch_details(variant, spending, j) | {'charge': float(witness[j]),
                'assessment_delta': float(np.abs(estimate[j] - current.assessment[j]).max()),
                'original_work_at_exchanged_balance': int(crossed[0][j]),
                'other_work_at_exchanged_balance': int(crossed[1][j])} for j in np.flatnonzero(mask)}


def replay(life, loop, parts, context, arm, phase, mask, delayed):
    state, offer, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, context)
    donor = trial.cut_intake(life, loop.controller, parts, context, booked, eligible)
    source = np.where(eligible, 9, -1)
    protected = np.zeros_like(eligible)
    unprotected = life.read_witness(state)
    life.eligible = eligible
    life.protection = arm
    phases = range(trial.upkeep.PHASES[0], trial.upkeep.PHASES.stop + int(delayed))
    history = loop.rollout(life, state, offer, booked, eligible, phases)
    index = phase - trial.upkeep.PHASES[0]
    for frame in history[:index]:
        donor, source, remains = trial.source_after(life, loop, frame, donor, source, protected, eligible)
        unprotected = trial.without_protection(life, loop, frame, unprotected, protected, remains, eligible)
        protected = remains
    gates = trial.feedback(life, loop, history, index, booked, eligible, donor, source, protected, unprotected)
    np.testing.assert_array_equal(gates['original_probe' if delayed else 'protection_probe'][mask], True)
    current, following = history[index:index + 2]
    if delayed:
        return later_returns(life, loop, history, index, mask, booked, eligible)
    no_record = compare(life, loop, current, following, booked, eligible, mask, donor)
    no_protection = compare(life, loop, current, following, booked, eligible, mask, unprotected)
    return {int(j): {'source': int(source[j]), 'protected_at': [f.phase for f in history[:index]
                     if f.phase >= source[j] and f.payment['witness_protected'][j]],
                     'original_charge': float(life.read_witness(current.state)[j]),
                     'original': branch_details(current, following, j), 'no_record': no_record[j],
                     'no_protection': no_protection[j], 'paths': for_row(gates, j)} for j in np.flatnonzero(mask)}


def later_returns(life, loop, history, index, mask, booked, eligible):
    probe = history[index + 1].phase
    report = {int(j): {'first_probe': probe, 'offers': []} for j in np.flatnonzero(mask)}
    for after in (index + 2, index + 3):
        current = history[after]
        branch = []
        ordinary = loop.step

        def capture(*args, **kwargs):
            frame = ordinary(*args, **kwargs)
            if (frame.phase == current.phase and 'cue' in kwargs and 'pulse' in kwargs) or (branch and frame.phase > current.phase):
                branch.append(frame)
            return frame

        with patch.object(loop, 'step', capture):
            observed = renewal_stages(life, loop, history, after, booked, eligible, mask)
        original = mask & (observed['source'] == probe)
        renewed = original & observed['returned']
        timed, alternate = trial.previous.directions(observed, original, current.phase - 2)
        rescue = {}
        capacity = {}
        wiring = original & observed['wire']
        if wiring.any():
            for recorded, rewired in zip(history[after + 1:after + 3], branch[1:], strict=True):
                counter = world.choice_at_balance(loop, rewired, recorded.offer['balance'], booked, eligible)
                rescue[f'wired_with_recorded_balance_{rewired.phase}'] = counter
                funded = wiring & (recorded.offer['balance'] > 0)
                if funded.any():
                    capacity[rewired.phase] = probe_room(life, loop, recorded, rewired, funded, booked, eligible)
        for j, case in report.items():
            case['offers'].append({'phase': current.phase, 'balance': int(current.offer['balance'][j]),
                                   'work': int(current.payment['choice'][j]), 'source': int(observed['source'][j]),
                                   'original_source': bool(original[j]), 'assessment': bool(observed['estimate'][j] & original[j]),
                                   'wiring': bool(observed['wire'][j] & original[j]), 'address_return': bool(renewed[j]),
                                   'earlier_original': bool(timed[j]), 'earlier_wiring_only': bool(alternate[j]),
                                   'continuations': for_row({k: v for k, v in observed.items()
                                               if k.startswith(('rollout_round_', 'wiring_only_round_'))}, j),
                                   'balance_rescue': for_row(rescue, j) if wiring[j] else {},
                                   'equalized_probe_capacity': {p: for_row(v, j) for p, v in capacity.items()
                                                                if wiring[j] and v['funded'][j]}})
    return report


def probe_room(life, loop, recorded, rewired, funded, booked, eligible):
    """Check the physical return with two imposed probes at equal balance."""
    bank = np.where(funded, recorded.offer['balance'], rewired.offer['balance'])
    equalized = replace(rewired, state=rewired.state | {'balance': bank}, offer=rewired.offer | {'balance': bank})
    first, second = [trial.previous.work_branch(life, loop, frame, study.joint.RENEW, booked, eligible)
                     for frame in (recorded, equalized)]
    address = first.payment['address'], second.payment['address']
    distinct = funded & first.payment['bought'] & second.payment['bought'] & (address[0] != address[1])
    replay = trial.upkeep.replay_work

    def same_world(carrier, controller, frame, state, mask):
        with world_read(frame.offer['earlier'], frame.payment['world_weight'], mask):
            return replay(carrier, controller, frame, state, mask)

    with patch.object(trial.upkeep, 'replay_work', same_world):
        returned = trial.upkeep.confirmed_return(life, loop, first, second, distinct, eligible) if distinct.any() else distinct
    gains, matches = [], []
    for probe in (first, second):
        state, quote = next_offer(life, probe)
        _, suppressed, paired = trial.previous.without_paid_record(life, loop, probe, state, quote, eligible)
        intact, cut = [np.square(loop.assess(q) - quote['errors']).mean(axis=(1, 2)) for q in (quote, suppressed)]
        gains.append(np.where(paired, cut - intact, 0.))
        matches.append(paired)
    return {'funded': funded, 'balance': bank, 'addresses': np.column_stack(address), 'restorable_assessment': returned,
            'brier_gain': np.column_stack(gains), 'brier_paired': np.column_stack(matches)}


def cases(spec, world_fit, body_fit, archive, delayed):
    args, options, parts, base = foundation_for(spec, world_fit)
    work = coefficients(study.FILES.read_file(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(study.FILES.read_file(world_fit['archive']), 'fit', ('LONG',))['LONG']
    body = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    loop = SharedWorldReliance(body, reader, 'ASSESS')
    evidence = []
    for law, shifted in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            prefix = f'{law}_{context}_'
            offsets = archive[prefix + 'offset']
            for arm in trial.ARMS if delayed else ('WITNESS',):
                key = 'original_probe' if delayed else 'protection_probe'
                for phase in trial.previous.previous.DECISIONS:
                    chosen = archive[f'{prefix}{arm}_{phase}_{key}']
                    wanted = np.unique(offsets[chosen]).tolist()
                    starts = {k: int(np.searchsorted(offsets, k)) for k in wanted}
                    for life in trial.samples(args, shifted, wanted, *options, last_phase=21 + int(delayed)):
                        offset = int(life.initial.tape['offset'][0])
                        first = starts[offset]
                        starts[offset] += life.initial.size
                        selected = chosen[first:starts[offset]]
                        if selected.any():
                            details = replay(life, loop, parts, context, arm, phase, selected, delayed)
                            for j, trace in details.items():
                                evidence.append({'seed': args[0], 'law': law, 'booking': context, 'arm': arm,
                                                 'phase': phase, 'offset': offset, 'row': first + j, **trace})
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delayed', action='store_true', help='Test a later wiring opportunity after every factual first probe')
    args = parser.parse_args()
    rows = {r['seed']: r for r in read_runs(trial.OUT)}
    evidence = []
    for spec, world_fit, body_fit in trial.reserve.inputs():
        row = rows[world_fit['seed']]
        arms = trial.ARMS if args.delayed else ('WITNESS',)
        key = 'original_probe' if args.delayed else 'protection_probe'
        expected = sum(c[arm]['all'][key] for law in row['result'].values() for c in law.values() for arm in arms)
        if expected:
            found = cases(spec, world_fit, body_fit, study.FILES.read_file(row['archive']), args.delayed)
            if len(found) != expected:
                raise ValueError('The protection-mediated returns did not all replay')
            evidence.extend(found)
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    main()
