"""Locate breaks in P7bg's earned sensing and same-record renewal paths."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_paid_assessment_loop import enact_motor, learned, motor_offer, study
from live_shared_world_reliance import SharedWorldReliance, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bg_earned_consequences_and_linked_renewal as experiment


world, upkeep = experiment.world, experiment.upkeep
STAGES = ('source', 'paired', 'risk', 'read', 'action', 'earned', 'mediated', 'probe', 'feedback',
          'factual_probe', 'distinct_consumers', 'combined', 'linked')


def foundation_for(spec, outcome):
    args, lineage, options, parts = study.signed.prepare(*spec[:-8])
    acquired, timed, evaluation, reliance, measured, _, _, stationary = spec[-8:]
    if (args[0], lineage) != (outcome['seed'], outcome['lineage']):
        raise ValueError('The archived case belongs to a different physical lineage')
    _, _, repair, _, motor = parts
    inherited = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), inherited, repair, motor)
    sensor = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(sensor, 'risk', study.evaluator.HEADS), coefficients(sensor, 'risk', ('TAGGED',))['TAGGED'])
    fixed = coefficients(study.FILES.read_file(stationary['archive']), 'fit', ('DIRECT', 'MOTOR'))
    return args, options, parts, StationaryAssessment(controller, monitor, fixed['DIRECT'], fixed['MOTOR'], 'DIRECT')


def next_offer(life, frame):
    return learned.inspect_next(life, frame.after, frame.payment, frame.offer, frame.phase + 1)


def branch_details(current, following, index):
    payment = following.payment
    return {'world_action': int(current.payment['world_choice'][index]),
            'earned': int(current.payment['earned_token'][index]),
            'next_balance': int(following.offer['balance'][index]),
            'next_work': int(payment['choice'][index]),
            'next_spent': int(payment['spent'][index]),
            'next_address': int(payment['address'][index]) if payment['bought'][index] else None}


def forced_probe(life, loop, prefix, offer, use, booked, eligible):
    """Spend the earned unit on the existing probe, then restore ordinary control."""
    work = np.where(use, study.shared.RENEW, offer.payment['choice'])
    if np.any(use & (offer.offer['balance'] < 1)):
        raise ValueError('A forced probe lacked an earned unit')
    funded, paid, quote = motor_offer(life, offer.state, offer.offer, offer.phase, work)
    features = learned.motor.features(quote, 'TAGGED', offer.assessment, offer.offer)
    command = learned.motor.pulse_choice(study.predict(features, loop.foundation.repair_model))
    with world_read(offer.offer['earlier'], offer.payment['world_weight'], eligible) as world_trace:
        after, payment = enact_motor(life, loop.controller, offer.state, offer.phase, funded, paid, command, eligible)
    probe = replace(offer, after=after, payment=payment | world_trace)
    np.testing.assert_array_equal(probe.payment['bought'][use], True)
    np.testing.assert_array_equal(probe.payment['spent'][use], True)
    unchanged = ~use | offer.payment['bought']
    for key in ('choice', 'command', 'world_choice', 'earned_token', 'next_balance', 'address'):
        np.testing.assert_array_equal(probe.payment[key][unchanged], offer.payment[key][unchanged])
    changed = world.returned_record(life, loop, probe, use, eligible)
    ready, quote = next_offer(life, probe)
    sequel = loop.rollout(life, ready, quote, booked, eligible, range(probe.phase + 1, probe.phase + 4))
    outcome = renewal_stages(life, loop, [*prefix, probe, *sequel], len(prefix) + 1, booked, eligible, changed)
    linked = changed & (outcome['source'] == probe.phase) & outcome['returned']
    return outcome | {'assessment_return': changed, 'linked': linked, 'probe_lane': probe.payment['address']}


def for_row(data, index):
    return {key: values[index].tolist() for key, values in data.items()}


def inspect_case(life, loop, history, phase, booked, eligible, data, selected):
    i = phase - upkeep.PHASES[0]
    previous, current, following = history[i - 1:i + 2]
    valid, alternative, witness, _, _ = world.replace_witness(life, loop, previous, current, selected, eligible)
    np.testing.assert_array_equal(valid, selected)
    if not (study.changed_risk(current.assessment, alternative)[selected]).all():
        raise ValueError('A selected case lost the original assessment contrast')
    signal = np.where(selected[:, None, None], alternative, current.assessment)
    cue = current.offer | {'witness': np.where(selected, witness, current.offer['witness'])}
    variant = loop.step(life, current.state, current.offer, phase, booked, eligible, world=signal, world_cue=cue)
    fields = ('choice', 'purchase', 'world_options', 'world_raw', 'world_risk', 'command', 'actual', 'routed', 'in_bank')
    study.signed.check_same(current.payment, variant.payment, fields, 'The replay did not isolate the world decision')
    np.testing.assert_array_equal(variant.payment['world_choice'][selected], data['other_world'][selected])
    np.testing.assert_array_equal(current.payment['world_choice'][selected], data['actual_world'][selected])
    np.testing.assert_array_equal(variant.payment['earned_token'][selected], data['other_earned'][selected])
    np.testing.assert_array_equal(current.payment['earned_token'][selected], data['first_earned'][selected])
    ready, quote = next_offer(life, variant)
    later = loop.step(life, ready, quote, following.phase, booked, eligible)
    banks = following.offer['balance'], later.offer['balance']
    work = following.payment['choice'], later.payment['choice']
    crossed = (world.choice_at_balance(loop, later, banks[0], booked, eligible),
               world.choice_at_balance(loop, following, banks[1], booked, eligible))
    earned = selected & data['earned']
    np.testing.assert_array_equal(work[0][selected], data['follow_work'][selected])
    np.testing.assert_array_equal(work[1][earned], data['other_follow_work'][earned])
    mediated = world.bank_mediates(earned, *banks, *work, *crossed)
    probes = mediated & (following.payment['bought'] != later.payment['bought'])
    factual = world.returned_record(life, loop, following, probes & following.payment['bought'], eligible)
    alternate = world.returned_record(life, loop, later, probes & later.payment['bought'], eligible)
    for key, found in {'mediated': mediated, 'probe': probes, 'feedback': factual | alternate, 'factual_probe': factual}.items():
        np.testing.assert_array_equal(found[selected], data[key][selected])

    factual_link, _ = experiment.follow_link(life, loop, history, phase, factual, booked, eligible)
    np.testing.assert_array_equal(factual_link[selected], data['linked'][selected])
    with_first, with_second = mediated & (banks[0] > banks[1]), mediated & (banks[1] > banks[0])
    stronger = []
    for mask, prefix, offer, returned in ((with_first, history[:i + 1], following, factual),
                                           (with_second, [*history[:i], variant], later, alternate)):
        if mask.any():
            outcome = forced_probe(life, loop, prefix, offer, mask, booked, eligible)
            natural = mask & offer.payment['bought']
            np.testing.assert_array_equal(outcome['assessment_return'][natural], returned[natural])
            stronger.append((mask, outcome))
    ceiling = {int(j): for_row(outcome, j) for mask, outcome in stronger for j in np.flatnonzero(mask)}
    return [{'phase': phase, 'factual': branch_details(current, following, j), 'suppressed': branch_details(variant, later, j),
             'bank_mediated': bool(mediated[j]), 'factual_work_at_suppressed_bank': int(crossed[1][j]),
             'suppressed_work_at_factual_bank': int(crossed[0][j]), 'factual_return': bool(factual[j]),
             'suppressed_return': bool(alternate[j]), 'factual_linked': bool(factual_link[j]),
             'probe_at_existing_price': ceiling.get(j),
             'wiring': bool(data['wire'][j]), 'motor_error': bool(data['motor_error'][j]),
             'three_consumers': bool(data['distinct_consumers'][j]), 'row_in_batch': int(j)} for j in np.flatnonzero(selected)]


def choice_with_other_port(life, loop, receiver, donor, use, booked, eligible):
    port = life.pilot[:, :1]
    project, write = study.acquired.routed.project, study.acquired.routed.write
    old, alternate = [project(frame.state['state'], port).numpy() for frame in (receiver, donor)]
    wanted = np.where(use[:, None], alternate, old)
    state = write(receiver.state['state'], port, wanted)
    life.check_write(receiver.state['state'], state, port, wanted)
    offer = study.inspect(life, receiver.state | {'state': state}, receiver.phase, receiver.offer['elapsed'])
    offer.update({key: receiver.offer[key] for key in ('last_switch', 'last_probe')})
    np.testing.assert_array_equal(offer['balance'], receiver.offer['balance'])
    frame = replace(receiver, offer=offer, assessment=loop.assess(offer))
    return world.choice_at_balance(loop, frame, offer['balance'], booked, eligible)


def renewal_stages(life, loop, history, index, booked, eligible, use):
    """Replay the frozen upkeep interventions with the world readings held fixed."""
    physical = upkeep.replay_work
    ordinary_step = loop.step
    compared = []
    phase = history[index].phase

    def same_world(carrier, controller, frame, state, mask):
        with world_read(frame.offer['earlier'], frame.payment['world_weight'], mask):
            return physical(carrier, controller, frame, state, mask)

    def observed_step(*args, **kwargs):
        frame = ordinary_step(*args, **kwargs)
        if (frame.phase == phase and 'cue' in kwargs and 'pulse' in kwargs) or (compared and frame.phase > phase):
            compared.append(frame)
        return frame

    with patch.object(upkeep, 'replay_work', same_world), patch.object(loop, 'step', observed_step):
        result = upkeep.intervene(life, loop, history, index, booked, eligible)
    fields = ('funded', 'source', 'unpaired', 'estimate', 'wire', 'motor_error', 'probes', 'returned',
              'renewed_at', 'wire_action', 'alternative_work')
    stages = {key: result[key] for key in fields}
    switched = use & result['wire']
    if switched.any():
        for actual, alternative in zip(history[index + 1:index + 3], compared[1:], strict=True):
            timing = np.zeros_like(switched)
            for arm, frame, other in (('rollout', actual, alternative), ('wiring_only', alternative, actual)):
                payment = frame.payment
                address = np.where(payment['bought'], payment['address'], -1)
                values = np.column_stack((frame.offer['balance'], payment['choice'], address))
                stages[f'{arm}_round_{frame.phase}'] = np.where(switched[:, None], values, -1)
                earlier_probe = switched & payment['bought'] & ~other.payment['bought']
                returned = world.returned_record(life, loop, frame, earlier_probe, eligible)
                stages[f'{arm}_timing_return_{frame.phase}'] = returned
                timing |= returned
            if timing.any():
                first = choice_with_other_port(life, loop, actual, alternative, timing, booked, eligible)
                second = choice_with_other_port(life, loop, alternative, actual, timing, booked, eligible)
                stages[f'rollout_with_other_port_{actual.phase}'] = np.where(timing, first, -1)
                stages[f'wiring_only_with_other_port_{actual.phase}'] = np.where(timing, second, -1)
                stages[f'port_exchanges_work_{actual.phase}'] = timing & (first == alternative.payment['choice']) & (second == actual.payment['choice'])
    return stages


def replay(spec, outcome):
    args, options, parts, foundation = foundation_for(spec, outcome)
    tape = study.FILES.read_file(outcome['archive'])
    fits = coefficients(tape, 'fit', experiment.ARMS[:-1])
    counts = {arm: Counter() for arm in experiment.ARMS}
    cases = []
    for law, shifted in study.relay.LAWS:
        for booking in study.signed.parent.MODES:
            name = f'{law}_{booking}_'
            offsets = tape[name + 'offset']
            for arm in experiment.ARMS:
                bases = {p: f'{name}{arm}_{p}_' for p in experiment.DECISIONS}
                counts[arm].update({key: sum(int(tape[base + key].sum()) for base in bases.values()) for key in STAGES})
                chosen = {p: tape[b + 'earned'] | tape[b + 'distinct_consumers'] for p, b in bases.items()}
                picked = np.logical_or.reduce(list(chosen.values()))
                wanted = np.unique(offsets[picked]).tolist()
                starts = {offset: int(np.searchsorted(offsets, offset)) for offset in wanted}
                loop = SharedWorldReliance(foundation, fits.get(arm), experiment.MODES[arm])
                first_case = len(cases)
                for life in samples(args, shifted, wanted, *options, last_phase=21):
                    offset = int(life.initial.tape['offset'][0])
                    start = starts[offset]
                    starts[offset] += life.initial.size
                    batch = slice(start, starts[offset])
                    if not picked[batch].any():
                        continue
                    state, quote, booked, eligible = upkeep.intake(life, parts, foundation.controller, booking)
                    np.testing.assert_array_equal(eligible, tape[name + 'eligible'][batch])
                    history = loop.rollout(life, state, quote, booked, eligible, upkeep.PHASES)
                    for phase, base in bases.items():
                        selected = chosen[phase][batch]
                        if selected.any():
                            data = {k[len(base):]: v[batch] for k, v in tape.items() if k.startswith(base)}
                            for case in inspect_case(life, loop, history, phase, booked, eligible, data, selected):
                                row = start + case.pop('row_in_batch')
                                cases.append({'seed': args[0], 'law': law, 'booking': booking, 'arm': arm,
                                              'offset': offset, 'row': row, **case})
                expected = sum(int(use.sum()) for use in chosen.values())
                if len(cases) - first_case != expected:
                    raise ValueError('The archived cases did not all replay')
    return counts, cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, help='Replay one archived substrate for inspection')
    args = parser.parse_args()
    rows = {r['seed']: r for r in read_runs(experiment.OUT)}
    if args.seed is not None and args.seed not in rows:
        parser.error('seed absent from the P7bg archive')
    jobs = [(spec, rows[spec[1]['seed']]) for spec in world.inputs() if args.seed is None or spec[1]['seed'] == args.seed]
    with ProcessPoolExecutor(max_workers=min(4, len(jobs))) as pool:
        responses = [pool.submit(replay, *job) for job in jobs]
        totals = {arm: Counter() for arm in experiment.ARMS}
        cases = []
        for response in responses:
            counts, traced = response.result()
            for arm, counts_for_arm in counts.items():
                totals[arm].update(counts_for_arm)
            cases.extend(traced)
    print(json.dumps({'stages': totals, 'cases': cases}, indent=2))


if __name__ == '__main__':
    main()
