"""Check the next sensing opportunity using the balances each branch earned."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import choice_with_other_port, foundation_for, renewal_stages
from live_route_conditioned_probe import RouteConditionedProbe, crossed_balance
from live_shared_world_reliance import SharedWorldReliance, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bk_route_conditioned_renewal as trial


def ledgers(frame, row):
    return {'balance': int(frame.offer['balance'][row]), 'port': int(frame.offer['port'][row]),
            'after_switch': bool(frame.offer['last_switch'][row]), 'choice': int(frame.payment['choice'][row]),
            'spent': int(frame.payment['spent'][row]), 'earned': int(frame.payment['earned_token'][row]),
            'bought': bool(frame.payment['bought'][row])}


def capacity(life, loop, frames, booked, eligible, use):
    affordable = [use & (f.offer['balance'] > 0) for f in frames]
    probes = [trial.previous.work_branch(life, loop, f, trial.study.joint.RENEW, booked, eligible)
              for f in frames]
    values = []
    for probe, can_buy in zip(probes, affordable, strict=True):
        np.testing.assert_array_equal(probe.payment['bought'][use], can_buy[use])
        np.testing.assert_array_equal(probe.payment['spent'][can_buy], 1)
        values.append(trial.purchase_gain(life, loop, probe, eligible))
    first, second = (f.payment for f in probes)
    different = affordable[0] & affordable[1] & (first['address'] != second['address'])
    returned = different
    if different.any():
        replay_work = trial.upkeep.replay_work

        def same_world(carrier, controller, frame, state, mask):
            with world_read(frame.offer['earlier'], frame.payment['world_weight'], mask):
                return replay_work(carrier, controller, frame, state, mask)

        with patch.object(trial.upkeep, 'replay_work', same_world):
            returned = trial.upkeep.confirmed_return(life, loop, *probes, different, eligible)
    branches = []
    for f, other, probe, (gain, paired) in zip(frames, reversed(frames), probes, values, strict=True):
        crossed = crossed_balance(loop, f, other.offer['balance'], booked, eligible)
        cue = f.offer | {'last_switch': np.where(use, other.offer['last_switch'], f.offer['last_switch'])}
        changed_gate = replace(f, offer=cue)
        marker = crossed_balance(loop, changed_gate, cue['balance'], booked, eligible)
        port = choice_with_other_port(life, loop, f, other, use, booked, eligible)
        both = choice_with_other_port(life, loop, changed_gate, other, use, booked, eligible)
        stored = life.read_witness(f.state)
        candidate = np.where(use, life.read_witness(other.state), stored)
        state = life.write_witness(f.state, candidate)
        (_, altered), matched = trial.upkeep.paired_read(life, (f.state, state), f.phase, f.offer['elapsed'])
        witness = f.offer | {'witness': np.where(use & matched, altered['witness'], f.offer['witness'])}
        exchanged = replace(f, offer=witness, assessment=loop.assess(witness))
        record = crossed_balance(loop, exchanged, witness['balance'], booked, eligible)
        prior_probe = np.where(use, other.offer['last_probe'], f.offer['last_probe'])
        flag = crossed_balance(loop, replace(f, offer=f.offer | {'last_probe': prior_probe}),
                               f.offer['balance'], booked, eligible)
        combined = crossed_balance(loop, replace(exchanged, offer=witness | {'last_probe': prior_probe}),
                                   witness['balance'], booked, eligible)
        branches.append({j: ledgers(f, j) | {'choice_with_other_balance': int(crossed[j]),
                           'choice_with_other_port': int(port[j]), 'choice_with_other_switch_flag': int(marker[j]),
                           'choice_with_other_port_and_flag': int(both[j]),
                           'choice_with_other_record': int(record[j]) if matched[j] else None,
                           'choice_with_other_probe_flag': int(flag[j]),
                           'choice_with_other_record_and_probe_flag': int(combined[j]) if matched[j] else None,
                           'probe_address': int(probe.payment['address'][j]) if probe.payment['bought'][j] else None,
                           'paired_brier_gain': float(gain[j]) if paired[j] else None}
                         for j in np.flatnonzero(use)})
    return {int(j): {'phase': frames[0].phase, 'ordinary': branches[0][j], 'wiring_only': branches[1][j],
                     'both_funded': bool(affordable[0][j] & affordable[1][j]), 'distinct_addresses': bool(different[j]),
                     'same_port_rescue': bool(returned[j])} for j in np.flatnonzero(use)}


def second_offer(life, loop, history, index, first_probe, booked, eligible, use):
    current = history[index]
    step = loop.step
    wiring_only = []

    def capture(*args, **kwargs):
        frame = step(*args, **kwargs)
        if (frame.phase == current.phase and 'cue' in kwargs and 'pulse' in kwargs) or (
                wiring_only and frame.phase > current.phase):
            wiring_only.append(frame)
        return frame

    with patch.object(loop, 'step', capture):
        result = renewal_stages(life, loop, history, index, booked, eligible, use)
    same = use & (result['source'] == first_probe)
    switch = same & result['wire']
    future = {j: [] for j in np.flatnonzero(switch)}
    if switch.any():
        for first, second in zip(history[index + 1:index + 3], wiring_only[1:], strict=True):
            for j, finding in capacity(life, loop, (first, second), booked, eligible, switch).items():
                future[j].append(finding)
    return {j: {'phase': current.phase, 'ordinary': ledgers(current, j), 'source': int(result['source'][j]),
                'same_source_assessment': bool(same[j] & result['estimate'][j]), 'wire': bool(switch[j]),
                'wiring_only': ledgers(wiring_only[0], j) if switch[j] else None,
                'capacity': future.get(j, [])} for j in np.flatnonzero(use)}


def replay(life, loop, parts, context, fields, chosen):
    state, quote, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, context)
    life.eligible, life.protection = eligible, 'WITNESS'
    history = loop.rollout(life, state, quote, booked, eligible, trial.PHASES)
    donor = trial.carrier.cut_intake(life, loop.controller, parts, context, booked, eligible)
    source, protected = np.where(eligible, 9, -1), np.zeros_like(eligible)
    unprotected = life.read_witness(state)
    for index, frame in enumerate(history[:7]):
        use = chosen.get(frame.phase)
        if use is not None and use.any():
            measured = trial.carrier.feedback(life, loop, history, index, booked, eligible,
                                               donor, source, protected, unprotected)
            archived = fields[frame.phase]
            for key in ('original_probe', 'protection_probe', 'renewed_wiring', 'address_return', 'timing_return'):
                np.testing.assert_array_equal(measured[key][use], archived[key][use])
            probe = history[index + 1]
            offers = [second_offer(life, loop, history, index + after, probe.phase, booked, eligible, use)
                      for after in (2, 3)]
            for j in np.flatnonzero(use):
                result = [o[j] for o in offers]
                np.testing.assert_array_equal([r['wire'] for r in result],
                                              [archived[k][j] for k in ('renewed_wiring', 'late_wire')])
                yield int(j), frame.phase, {'world': ledgers(frame, j), 'first_probe_round': probe.phase,
                                           'first_probe': ledgers(probe, j), 'protection_dependent': bool(measured['protection_probe'][j]),
                                           'wiring_offers': result}
        if index < 6:
            donor, source, remains = trial.carrier.source_after(life, loop, frame, donor, source, protected, eligible)
            unprotected = trial.carrier.without_protection(life, loop, frame, unprotected, protected, remains, eligible)
            protected = remains


def job(spec, world_fit, body_fit, outcome):
    args, options, parts, base = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = trial.study.FILES.read_file
    tape = read(outcome['archive'])
    models = coefficients(tape, 'fit', ('ROUTED', 'POOLED'))
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    base = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    cases = []
    with patch.object(trial.carrier.world, 'choice_at_balance', crossed_balance):
        for law, shifted in trial.study.relay.LAWS:
            for context in trial.study.signed.parent.MODES:
                prefix = f'{law}_{context}_'
                offsets = tape[prefix + 'offset']
                for arm in trial.ARMS:
                    keys = ('original_probe', 'protection_probe', 'renewed_wiring', 'late_wire', 'address_return', 'timing_return')
                    fields = {p: {k: tape[f'{prefix}{arm}_{p}_{k}'] for k in keys} for p in trial.DECISIONS}
                    selected = np.logical_or.reduce([v['original_probe'] for v in fields.values()])
                    if not selected.any():
                        continue
                    wanted = np.unique(offsets[selected]).tolist()
                    starts = {n: int(np.searchsorted(offsets, n)) for n in wanted}
                    body = RouteConditionedProbe(base, models.get(arm), outcome['mean_gain'] if arm == 'MEAN' else 0.,
                                                 outcome['scale'])
                    loop = SharedWorldReliance(body, reader, 'ASSESS')
                    before = len(cases)
                    for life in trial.carrier.samples(args, shifted, wanted, *options, last_phase=22):
                        offset = int(life.initial.tape['offset'][0])
                        start = starts[offset]
                        starts[offset] += life.initial.size
                        batch = slice(start, starts[offset])
                        if not selected[batch].any():
                            continue
                        archived = {p: {k: v[batch] for k, v in d.items()} for p, d in fields.items()}
                        chosen = {p: d['original_probe'] for p, d in archived.items()}
                        for j, phase, result in replay(life, loop, parts, context, archived, chosen):
                            cases.append({'seed': args[0], 'law': law, 'booking': context, 'arm': arm, 'offset': offset,
                                          'row': start + j, 'world_round': phase, **result})
                    if len(cases) - before != sum(int(d['original_probe'].sum()) for d in fields.values()):
                        raise ValueError('The archived first returns did not all replay')
    return cases


def main():
    outcomes = {r['seed']: r for r in read_runs(trial.OUT)}
    specs = [spec for spec in trial.inputs() if any(c[a]['original_probe']
             for law in outcomes[spec[1]['seed']]['result'].values() for c in law.values() for a in trial.ARMS)]
    with ProcessPoolExecutor(max_workers=min(4, len(specs))) as pool:
        work = [pool.submit(job, *spec, outcomes[spec[1]['seed']]) for spec in specs]
        print(json.dumps([case for task in work for case in task.result()], indent=2))


if __name__ == '__main__':
    main()
