"""Replay each first sensing return that reverses under both physical cuts."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import branch_details, for_row, foundation_for, next_offer
from live_shared_world_reliance import SharedWorldReliance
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


def replay(life, loop, parts, context, phase, mask):
    state, offer, booked, eligible = trial.upkeep.intake(life, parts, loop.controller, context)
    donor = trial.cut_intake(life, loop.controller, parts, context, booked, eligible)
    source = np.where(eligible, 9, -1)
    protected = np.zeros_like(eligible)
    unprotected = life.read_witness(state)
    life.eligible = eligible
    life.protection = 'WITNESS'
    history = loop.rollout(life, state, offer, booked, eligible, trial.upkeep.PHASES)
    index = phase - trial.upkeep.PHASES[0]
    for frame in history[:index]:
        donor, source, remains = trial.source_after(life, loop, frame, donor, source, protected, eligible)
        unprotected = trial.without_protection(life, loop, frame, unprotected, protected, remains, eligible)
        protected = remains
    gates = trial.feedback(life, loop, history, index, booked, eligible, donor, source, protected, unprotected)
    np.testing.assert_array_equal(gates['protection_probe'][mask], True)
    current, following = history[index:index + 2]
    no_record = compare(life, loop, current, following, booked, eligible, mask, donor)
    no_protection = compare(life, loop, current, following, booked, eligible, mask, unprotected)
    return {int(j): {'source': int(source[j]), 'protected_at': [f.phase for f in history[:index]
                     if f.phase >= source[j] and f.payment['witness_protected'][j]],
                     'original_charge': float(life.read_witness(current.state)[j]),
                     'original': branch_details(current, following, j), 'no_record': no_record[j],
                     'no_protection': no_protection[j], 'paths': for_row(gates, j)} for j in np.flatnonzero(mask)}


def cases(spec, world_fit, body_fit, archive):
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
            for phase in trial.previous.previous.DECISIONS:
                chosen = archive[f'{prefix}WITNESS_{phase}_protection_probe']
                wanted = np.unique(offsets[chosen]).tolist()
                starts = {k: int(np.searchsorted(offsets, k)) for k in wanted}
                for life in trial.samples(args, shifted, wanted, *options, last_phase=21):
                    offset = int(life.initial.tape['offset'][0])
                    first = starts[offset]
                    starts[offset] += life.initial.size
                    selected = chosen[first:starts[offset]]
                    if selected.any():
                        for j, trace in replay(life, loop, parts, context, phase, selected).items():
                            evidence.append({'seed': args[0], 'law': law, 'booking': context, 'phase': phase,
                                             'offset': offset, 'row': first + j, **trace})
    return evidence


def main():
    rows = {r['seed']: r for r in read_runs(trial.OUT)}
    evidence = []
    for spec, world_fit, body_fit in trial.reserve.inputs():
        row = rows[world_fit['seed']]
        expected = sum(c['WITNESS']['all']['protection_probe'] for law in row['result'].values() for c in law.values())
        if expected:
            found = cases(spec, world_fit, body_fit, study.FILES.read_file(row['archive']))
            if len(found) != expected:
                raise ValueError('The protection-mediated returns did not all replay')
            evidence.extend(found)
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    main()
