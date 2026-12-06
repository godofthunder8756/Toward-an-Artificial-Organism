"""Test separate action consumers of a calibration renewed through learned wiring."""

from pathlib import Path
from statistics import median

import numpy as np

import live_calibrated_world_consumer as world
import run_p7ap_recursive_probe_routing as recurring
from tools.engineering_run import run


acquired, signed = recurring.acquired, recurring.signed
relay, chain, FILES = recurring.relay, recurring.chain, recurring.FILES
OUT = Path('p7aq_shared_world_calibration/discovery')
SOURCES = ('../docs/P7AQ_SHARED_WORLD_CALIBRATION_PROTOCOL.md', 'run_p7aq_shared_world_calibration.py',
           'test_p7aq_shared_world_calibration.py', 'live_calibrated_world_consumer.py', *recurring.SOURCES)
HELD = range(5840, 5847)
PHASES = (6, 7, 8, 9)
KEEP, PROTECT, RENEW, LEFT, RIGHT = range(5)
ARMS = ('SIGNED', 'MAGNITUDE', 'CURRENT', 'KEEP', 'DISCREPANCY', 'UNDECODED', 'SEPARATE')


def divested_port(life, before, after, mask):
    main, dummy = life.pilot[:, :1], life.pilot[:, 1:]
    old = acquired.routed.project(before, main).numpy()
    new = acquired.routed.project(after, main).numpy()
    idle = acquired.routed.project(after, dummy).numpy()
    held, pulse = np.where(mask[:, None], old, new), np.where(mask[:, None], new, idle)
    redirected = acquired.routed.write(acquired.routed.write(after, main, held), dummy, pulse)
    life.check_write(before, redirected, dummy, pulse)
    result = acquired.routed.write(redirected, dummy, idle)
    life.check_write(before, result, main, held)
    return result


def fund(life, state, phase, choice, *, cut=None):
    bank = state['balance']
    if not np.isin(choice, (KEEP, PROTECT, RENEW, LEFT, RIGHT)).all() or np.any((choice != KEEP) & (bank <= 0)):
        raise ValueError('Maintenance choice lacks a valid operation or earned power')
    renewing, wiring = choice == RENEW, choice >= LEFT
    if np.any(renewing):
        measured, probe = life.probe_lane(state, phase, renewing)
    else:
        measured = state
        probe = {'bought': renewing, 'address': acquired.port(life, state), 'adc': np.zeros((len(bank), 4, 2)),
                 'path': np.zeros((len(bank), 2), dtype=bool)}
    address = np.where(wiring, choice - LEFT, 0).astype(np.int8)
    funded = life.reconfigure(measured, address, wiring)[0] if np.any(wiring) else measured
    if cut is not None and np.any(cut & wiring):
        redirected = divested_port(life, state['state'], funded['state'], cut & wiring)
        funded = funded | {'state': redirected}
    carried = life.read_store(funded)
    paid = probe | {'in_bank': bank, 'spent': choice != KEEP, 'choice': choice,
                    'purchase': np.where(wiring, acquired.routed.REWIRE, choice),
                    'delivered': carried[:, :2], 'full_write': carried}
    return funded, paid


def retain_fresh(received, own, path):
    return np.where(np.tile(path, (1, 2)), own, received)


def step(life, state, phase, choice, repair, motor, *, arm='SIGNED', cut=None, motor_record=None, world_record=None):
    funded, paid = fund(life, state, phase, choice, cut=cut)
    if motor_record is not None or world_record is not None:
        own = life.sense(funded, phase)[0]['condition']
        if motor_record is not None:
            motor_record = retain_fresh(motor_record, own, paid['path'])
        if world_record is not None:
            world_record = retain_fresh(world_record, own, paid['path'])
    final, trace = world.world_step(life, funded, phase, paid, repair, motor, world_record=world_record, motor_record=motor_record,
                                    calibrated=arm != 'UNDECODED', separate=arm == 'SEPARATE')
    signed.continuation.balance_check(state, final, [trace])
    return final, trace | {'port': acquired.port(life, final)}


def choose(offer, phase, booked, arm, fit):
    if phase in (7, 9):
        return acquired.affordable(RENEW, offer, booked)
    mode = 'SIGNED' if arm in ('UNDECODED', 'SEPARATE') else arm
    selection = acquired.decide(offer, booked, mode, fit)
    return selection + (selection >= acquired.LEFT)


def rollout(life, initial, booked, fit, arm, repair, motor):
    traces, states = [], []
    for phase in PHASES:
        states.append(initial)
        offer, _ = acquired.observations(life, initial, phase)
        choice = choose(offer, phase, booked, arm, fit)
        final, trace = step(life, initial, phase, choice, repair, motor, arm=arm)
        traces.append(trace)
        if phase != PHASES[-1]:
            initial = life.age(final, phase + 1)
    return traces, states


def measured_alternative(life, initial, first, probe, repair, motor):
    paid_wire = first['choice'] >= LEFT
    early, cut = step(life, initial, 6, first['choice'], repair, motor, cut=paid_wire)
    signed.check_same(cut, first, ('choice', 'command', 'world_raw', 'world_choice', 'earned_token', 'next_balance'),
                      'Diverting the first wire altered an initial consumer or its earned units')
    alternative, read = step(life, life.age(early, 7), 7, probe['choice'], repair, motor)
    signed.check_same(read, probe, ('raw', 'bought', 'in_bank', 'routed'), 'The alternate probe lacked the same price or starting content')
    reached = paid_wire & probe['bought'] & (read['address'] != probe['address'])
    alternate_offer, _ = acquired.observations(life, life.age(alternative, 8), 8)
    return alternate_offer['condition'], reached


def differs(a, b, key):
    difference = a[key] != b[key]
    return difference if difference.ndim == 1 else difference.reshape(len(difference), -1).any(1)


def isolate(life, booked, traces, states, repair, motor, selector):
    first, probe, actual, later = traces
    alternate, reached = measured_alternative(life, states[0], first, probe, repair, motor)
    factual, _ = acquired.observations(life, states[2], 8)
    record = recurring.share_renewed_record(factual['condition'], alternate, reached)
    action = selector(factual | {'condition': record}, 8, booked)
    routed, allocation = step(life, states[2], 8, action, repair, motor)
    routed = life.age(routed, 9)
    offer, _ = acquired.observations(life, routed, 9)
    _, routed_probe = step(life, routed, 9, selector(offer, 9, booked), repair, motor)

    _, motor_only = step(life, states[2], 8, actual['choice'], repair, motor, motor_record=record)
    signed.check_same(motor_only, actual, ('choice', 'purchase', 'spent', 'port', 'raw', 'routed'),
                      'A calibration supplied only to the motor changed the purchased operation or its raw input')
    next_world, world_only = step(life, states[2], 8, actual['choice'], repair, motor, world_record=record)
    paired = ('choice', 'purchase', 'world_options', 'world_raw', 'world_risk', 'command', 'actual', 'port')
    signed.check_same(world_only, actual, paired, 'A calibration supplied only to the world consumer changed another consumer')
    next_world = life.age(next_world, 9)
    offer, _ = acquired.observations(life, next_world, 9)
    _, world_tail = step(life, next_world, 9, selector(offer, 9, booked), repair, motor)
    restored_offer = offer | {'balance': states[3]['balance']}
    restored_choice = selector(restored_offer, 9, booked)
    _, restored = step(life, states[2], 8, actual['choice'], repair, motor, world_record=factual['condition'])
    signed.check_same(restored, actual, (*paired, 'world_choice', 'actions', 'registered', 'earned_token', 'next_balance'),
                      'Restoring the world calibration failed to restore the intact trajectory')
    allocation_change = differs(actual, allocation, 'choice')
    motor_change = differs(actual, motor_only, 'command')
    world_change = differs(actual, world_only, 'world_choice')
    external_change = differs(actual, world_only, 'actions')
    payment = differs(actual, world_only, 'earned_token')
    probe_redirect = later['bought'] & routed_probe['bought'] & differs(later, routed_probe, 'address')
    later_bank = differs(later, world_tail, 'in_bank')
    next_work = differs(later, world_tail, 'choice')
    bank_rescue = next_work & later_bank & (restored_choice == later['choice'])
    world_data = differs(later, world_tail, 'registered')
    checks = (allocation_change, motor_change, world_change, external_change, payment, probe_redirect, later_bank, next_work, world_data)
    if any(np.any(change & ~reached) for change in checks):
        raise ValueError('An isolated intervention escaped the physically reached group')
    return {'reached': reached, 'allocation': allocation_change, 'motor': motor_change,
            'world_choice': world_change, 'world_action': external_change, 'earned': payment, 'redirect': probe_redirect,
            'later_bank': later_bank, 'next_work': next_work, 'bank_rescue': bank_rescue,
            'world_terminal': world_data, 'joint': allocation_change & external_change,
            'all_three': allocation_change & motor_change & external_change, 'world_choice_alt': world_only['world_choice'],
            'alternate_record': record, 'routing_choice_alt': action, 'world_earnings_alt': world_only['earned_token']}


TRACE = ('verification', 'registered', 'choice', 'command', 'in_bank', 'earned_token', 'port', 'address', 'bought',
         'full_write', 'adc', 'world_raw', 'world_read', 'world_choice', 'actions', 'utility')
COUNTS = ('reached', 'allocation', 'motor', 'world_choice', 'world_action', 'earned', 'redirect',
          'later_bank', 'next_work', 'bank_rescue', 'world_terminal', 'joint', 'all_three')


def archive(traces):
    return {key: np.stack([trace[key] for trace in traces], axis=1) for key in TRACE}


def execute(life, original, booking, repair, ordinary, motor, fit, context):
    initial, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, context)
    arms = {}

    def selector(offer, phase, active):
        return choose(offer, phase, active, 'SIGNED', fit)

    for arm in ARMS:
        traces, states = rollout(life, initial, booked, fit, arm, repair, motor)
        arms[arm] = archive(traces)
        if arm == 'SIGNED':
            audit = isolate(life, booked, traces, states, repair, motor, selector)
    return arms | {'input': audit | {'booked': booked}}


def measure(data, arms):
    booked = data['input']['booked']
    result = {}
    for name in arms:
        a = data[name]
        fields = {'verify': a['verification'][booked], 'final': a['registered'][booked, -1],
                  'earnings': a['earned_token'][booked], 'utility': a['utility'][booked],
                  'wiring': a['choice'][booked] >= LEFT, 'probe': a['bought'][booked]}
        result[name] = {key: float(v.mean()) if v.size else 0. for key, v in fields.items()}
    return int(booked.sum()), result


def assess(data):
    n, ledger = measure(data, ARMS)
    counts = {k: int(data['input'][k].sum()) for k in COUNTS}
    reached = counts['reached']
    dif = {k: min(row[k] for name, row in ledger.items() if name != 'SIGNED') - ledger['SIGNED'][k]
           for k in ('verify', 'final')}
    return {'booked': n, 'arms': ledger, **counts, **dif,
            'world_use': reached >= 20 and counts['world_action'] >= 2 and counts['world_action'] >= .02 * reached,
            'joint_use': reached >= 20 and counts['allocation'] >= .10 * reached and counts['joint'] >= 2,
            'feedback': reached >= 20 and counts['earned'] >= 1 and counts['later_bank'] >= 1,
            'sustained': n >= 35 and dif['verify'] >= .003 and dif['final'] >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, learned, directory=None):
    args, lineage, options, shared = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                     booking_spec, previous, calibration, policy, aged)
    seed = args[0]
    if learned['seed'] != seed or learned['lineage'] != lineage:
        raise ValueError('The earlier port allocator came from another carrier')
    fit = recurring.fitted(learned)
    row, arrays = {'seed': seed, 'lineage': lineage, 'result': {}}, {}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            runs = [execute(life, *shared, fit, context) for life in recurring.samples(args, shifted, HELD, *options)]
            joined = {k: relay.live.early.concatenate([a[k] for a in runs]) for k in runs[0]}
            row['result'][law][context] = assess(joined)
            arrays.update({f'{law}_{context}_{name}_{k}': v for name, entries in joined.items() for k, v in entries.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'shared_world_calibration', arrays)
        print(f'{seed}: tested the same renewed calibration at three independent consumers', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7aq shared renewed calibration and world action', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            trials = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(r[key] for r in trials)}/{len(rows)}.'
                      for key in ('world_use', 'joint_use', 'feedback', 'sustained')), '',
                      '| Policy | Verification loss | Final error | Earned | Utility | Wiring rate | Probe rate |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                vals = [median(r['arms'][arm][k] for r in trials) for k in ('verify', 'final', 'earnings', 'utility', 'wiring', 'probe')]
                lines.append(f'| {arm} | ' + ' | '.join(f'{v:.6f}' for v in vals) + ' |')
            lines += ['', *(f'{k} {sum(r[k] for r in trials)}.' for k in ('booked', *COUNTS)), '',
                      *(f'{k} {median(r[k] for r in trials):+.6f}.' for k in ('verify', 'final')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7aq_shared_world_calibration', OUT, SOURCES, recurring.inputs, job, report, FILES.read_file, __doc__)
