"""Acquire a paid change to the circuit that renews a retained calibration."""

from pathlib import Path
from statistics import median

import numpy as np

import live_routed_signed_calibration as routed
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


signed = routed.signed
relay, chain, FILES = signed.relay, signed.chain, signed.FILES
OUT = Path('p7ao_acquired_probe_routing/discovery')
SOURCES = ('../docs/P7AO_ACQUIRED_PROBE_ROUTING_PROTOCOL.md', 'run_p7ao_acquired_probe_routing.py',
           'test_p7ao_acquired_probe_routing.py', 'live_routed_signed_calibration.py', *signed.SOURCES)
DEV, HELD = range(5800, 5806), range(5810, 5817)
KEEP, PROTECT, LEFT, RIGHT = range(4)
MODELS = ('SIGNED', 'MAGNITUDE', 'CURRENT')
ARMS = (*MODELS, 'KEEP', 'PROTECT', 'LEFT', 'RIGHT', 'DISCREPANCY')


class ProbeCarrier(routed.RoutedCalibration):
    def probe_lane(self, aged, phase, enabled):
        # The known reference source remains readable on a worn primary register.
        data_scale = aged['scale']
        source = aged | {'scale': np.maximum(data_scale, .02)}
        successor, payment = super().probe_lane(source, phase, enabled)
        return successor | {'scale': data_scale}, payment


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = signed.parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield ProbeCarrier(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior)


def port(life, state):
    return (routed.project(state['state'], life.pilot[:, :1]).numpy()[:, 0] > 0.).astype(np.int8)


def observations(life, state, phase):
    offer, independent = life.sense(state, phase)
    return offer | {'port': port(life, state)}, independent


def features(offer, model):
    common = (signed.features(offer, 'RAW'), offer['balance'], offer['port'], offer['ports'], offer['fee'])
    if model == 'CURRENT':
        return np.column_stack(common)
    record = offer['condition']
    delta = signed.affine(offer['content'], record) - offer['content']
    magnitude = (np.abs(record), np.abs(delta), np.abs(delta) * np.abs(offer['earlier'] - offer['content']))
    if model == 'MAGNITUDE':
        return np.column_stack((*common, *magnitude))
    return np.column_stack((*common, *magnitude, record, delta, delta * offer['content']))


def affordable(action, offer, booked):
    return np.where(booked & (offer['balance'] > 0), action, KEEP).astype(np.int8)


def select(scores, offer, booked):
    advantages = np.where(np.abs(scores) > 1e-6, scores, 0.)
    return affordable(np.column_stack((np.zeros(len(scores)), advantages)).argmax(1), offer, booked)


def decide(offer, booked, arm, fits):
    if arm in MODELS:
        return select(predict(features(offer, arm), fits[arm]), offer, booked)
    if arm == 'DISCREPANCY':
        discrepancy = np.abs(offer['content'] - offer['earlier'])
        address = discrepancy.argmax(1)
        difference = np.abs(discrepancy[:, 0] - discrepancy[:, 1])
        action = np.where((difference > .08) & (address != offer['port']), LEFT + address, KEEP)
    else:
        action = {'LEFT': LEFT, 'RIGHT': RIGHT, 'KEEP': KEEP, 'PROTECT': PROTECT}[arm]
    return affordable(action, offer, booked)


def start_life(life, original, booking, repair, ordinary, motor, context):
    start, booked = life.launch(original, booking, repair, ordinary, context)
    contact = life.pilot[:, :1]
    initial_code = .8 * (2 * port(life, start)[:, None] - 1)
    starting = routed.write(start['state'], contact, initial_code)
    life.check_write(start['state'], starting, contact, initial_code)
    start = start | {'state': starting}
    state, first = signed.round_step(life, start, 5, booked, 'AFFINE', {5: None}, repair, motor)
    signed.continuation.balance_check(start, state, [first])
    return life.age(state, 6), booked


def purchase(life, aged, phase, choice, repair, motor, *, cut=None, recovered_port=None, motor_record=None):
    actor = choice >= LEFT
    requested = np.where(actor, choice - LEFT, 0).astype(np.int8)
    funded, spent = life.reconfigure(aged, requested, actor)
    if not np.array_equal(spent['spent'], actor):
        raise ValueError('An attempted port reconfiguration lacked earned power')
    spent = spent | {'choice': choice, 'spent': choice != KEEP,
                     'purchase': np.where(choice == PROTECT, signed.cell.PROTECT, spent['purchase'])}
    if cut is not None:
        main, sink = life.pilot[:, :1], life.pilot[:, 1:]
        live_value = routed.project(funded['state'], main).numpy()
        held = routed.project(aged['state'], main).numpy()
        alternate = np.where(cut[:, None], held, live_value)
        inactive = routed.project(funded['state'], sink).numpy()
        shadow = np.where(cut[:, None], live_value, inactive)
        state = routed.write(routed.write(funded['state'], main, alternate), sink, shadow)
        life.check_write(aged['state'], state, main, alternate)
        life.check_write(aged['state'], state, sink, shadow)
        # The disconnected sink receives a pulse. Only the active wiring state is persistent.
        state = routed.write(state, sink, inactive)
        if recovered_port is not None:
            state = routed.write(state, main, recovered_port)
            life.check_write(aged['state'], state, main, recovered_port)
        funded = funded | {'state': state}
    fresh, reference = life.sense(funded, phase)
    if motor_record is not None:
        fresh = fresh | {'condition': motor_record}
    corrected = signed.affine(fresh['content'], fresh['condition'])
    state, trace = signed.motor_step(life, funded, phase, spent, fresh, corrected, reference, repair, motor)
    return state, trace | {'port_after': port(life, state), 'voltage': routed.project(state['state'], life.pilot[:, :1]).numpy()}


def follow(life, state, phase, booked, repair, motor, *, probe):
    aged = life.age(state, phase)
    if probe:
        funded, pay = life.probe_lane(aged, phase, booked)
    else:
        choice = np.full(len(booked), signed.cell.SAVE, dtype=np.int8)
        funded, pay = life.calibrate(aged, phase, choice, 'AFFINE')
    fresh, reference = life.sense(funded, phase)
    corrected = signed.affine(fresh['content'], fresh['condition'])
    return signed.motor_step(life, funded, phase, pay, fresh, corrected, reference, repair, motor)


def trajectory(life, aged, booked, choice, repair, motor, **intervention):
    state, first = purchase(life, aged, 6, choice, repair, motor, **intervention)
    state, probe = follow(life, state, 7, booked, repair, motor, probe=True)
    state, late = follow(life, state, 8, booked, repair, motor, probe=False)
    records = first, probe, late
    signed.continuation.balance_check(aged, state, records)
    return records


def value(records):
    return sum(signed.base.DISCOUNT**i * r['verification'] for i, r in enumerate(records))


def alternatives(life, aged, offer, booked, repair, motor):
    return np.column_stack([value(trajectory(life, aged, booked, affordable(choice, offer, booked), repair, motor))
                            for choice in (KEEP, PROTECT, LEFT, RIGHT)])


def train(lives, original, booking, repair, ordinary, motor):
    tapes = []
    for life in lives:
        aged, booked = start_life(life, original, booking, repair, ordinary, motor, 'SCHEDULED')
        offer, _ = observations(life, aged, 6)
        raw = alternatives(life, aged, offer, booked, repair, motor)
        tapes.append(offer | {'losses': raw, 'active': booked & (offer['balance'] > 0)})
    data = relay.live.early.concatenate(tapes)
    loss, use = data['losses'], data['active']
    benefit = loss[:, :1] - loss[:, 1:]
    fits = {model: chain.study.ridge(features(data, model)[use], benefit[use]) for model in MODELS}
    archive = {f'dev_{k}': v for k, v in data.items()}
    archive.update({f'fit_{model}_{k}': v for model, fit in fits.items() for k, v in fit.items()})
    return fits, archive


def substitute(record, offer, active):
    changed = record.copy()
    for bank in (1, 2):
        for address in (0, 1):
            peers = active & (offer['balance'] == bank) & (offer['port'] == address)
            changed[peers] = np.roll(record[peers], 1, axis=0)
    return changed


def intervention(life, aged, offer, booked, full, fits, repair, motor):
    first, probe, _ = full
    active = booked & (offer['balance'] > 0)
    exchanged = offer | {'condition': substitute(offer['condition'], offer, active)}
    chosen = decide(exchanged, booked, 'SIGNED', fits)
    other = trajectory(life, aged, booked, chosen, repair, motor)
    # At a fixed chosen expenditure, cut the actual port write and leave the calibration alone.
    actual = first['choice'] >= LEFT
    cut = trajectory(life, aged, booked, first['choice'], repair, motor, cut=actual)
    restored = trajectory(life, aged, booked, first['choice'], repair, motor, cut=actual, recovered_port=first['voltage'])
    immediate = ('in_bank', 'spent', 'purchase', 'command', 'corrected', 'raw', 'routed', 'actions',
                 'registered', 'earned_token', 'next_balance')
    signed.check_same(cut[0], first, immediate, 'Port diversion changed immediate repair, work or payment')
    signed.check_same(cut[1], probe, ('in_bank', 'spent', 'bought', 'raw', 'routed'),
                      'Port diversion changed the following probe price, availability or raw observation')
    for phase, a, b in zip((6, 7, 8), restored, full, strict=True):
        signed.check_same(a, b, ('purchase', 'command', 'registered', 'earned_token', 'next_balance', 'full_write'),
                          f'Reinstating only the port failed to restore the live trajectory in round {phase}')
    same_paid = (chosen >= LEFT) & actual
    altered_purchase = active & (chosen != first['choice'])
    changed_probe = probe['bought'] & (probe['address'] != cut[1]['address'])
    altered_record = (np.abs(probe['full_write'] - cut[1]['full_write']) > 1e-6).any(1)
    changed_motor = probe['command'] != cut[1]['command']
    changed_world = (probe['actions'] != cut[1]['actions']).reshape(len(active), -1).any(1)
    terminal_change = (full[-1]['registered'] != cut[-1]['registered']).any(1)
    if np.any((changed_probe | altered_record | changed_motor | terminal_change) & ~actual):
        raise ValueError('Port diversion reached a life that did not buy a reconfiguration')
    if np.any(changed_probe & ~altered_record):
        raise ValueError('The changed probe lane failed to change the carried calibration')
    return {'active': active, 'other_choice': chosen, 'purchase_change': altered_purchase,
            'same_price_destination': same_paid & altered_purchase,
            'switch_after_exchange': other[1]['bought'] & probe['bought'] & (other[1]['address'] != probe['address']),
            'rewired': actual, 'changed_probe': changed_probe, 'changed_motor': changed_motor,
            'changed_world': changed_world, 'terminal_change': terminal_change, 'isolated_register': altered_record,
            'other_error': other[-1]['registered'], 'cut_error': cut[-1]['registered'],
            'cut_address': cut[1]['address'], 'cut_calibration': cut[1]['full_write']}


def execute(life, original, booking, repair, ordinary, motor, fits, context):
    aged, booked = start_life(life, original, booking, repair, ordinary, motor, context)
    offer, _ = observations(life, aged, 6)
    arms = {name: trajectory(life, aged, booked, decide(offer, booked, name, fits), repair, motor) for name in ARMS}
    audit = intervention(life, aged, offer, booked, arms['SIGNED'], fits, repair, motor)
    losses = alternatives(life, aged, offer, booked, repair, motor)
    audit |= {'booked': booked, 'losses': losses, 'starting_port': offer['port']}
    audit.update({name: predict(features(offer, name), fits[name]) for name in MODELS})
    keys = ('verification', 'registered', 'command', 'earned_token', 'in_bank')
    records = {name: {k: np.stack([r[k] for r in steps], axis=1) for k in keys} |
                     {'choice': steps[0]['choice'], 'address': steps[1]['address'], 'bought': steps[1]['bought'],
                      'adc': steps[1]['adc'], 'calibration': steps[1]['full_write']} for name, steps in arms.items()}
    return records | {'input': audit}


COUNTS = ('purchase_change', 'same_price_destination', 'switch_after_exchange', 'rewired', 'changed_probe',
          'changed_motor', 'changed_world', 'terminal_change', 'isolated_register')


def assess(data):
    audit = data['input']
    booked, active = audit['booked'], audit['active']
    n, funded = int(booked.sum()), int(active.sum())
    ledger = {}
    for arm in ARMS:
        tape = data[arm]
        fields = {'verify': tape['verification'][booked], 'terminal': tape['registered'][booked, -1],
                  'spent_port': tape['choice'][booked] >= LEFT, 'bought_probe': tape['bought'][booked]}
        ledger[arm] = {k: float(v.mean()) if v.size else 0. for k, v in fields.items()}
    pair = audit['losses'][active]
    advantage = pair[:, :1] - pair[:, LEFT:RIGHT + 1]
    error = {name: float(np.square(audit[name][active, 1:] - advantage).mean()) if funded else 0. for name in MODELS}
    forecast = min(error[name] for name in ('MAGNITUDE', 'CURRENT')) - error['SIGNED']
    counts = {k: int(audit[k].sum()) for k in COUNTS}
    gain = {k: min(row[k] for name, row in ledger.items() if name != 'SIGNED') - ledger['SIGNED'][k]
            for k in ('verify', 'terminal')}
    best = float(pair.mean(0).min()) if funded else 0.
    headroom = best - float(pair.min(1).mean()) if funded else 0.
    realized = best - float(pair[np.arange(funded), data['SIGNED']['choice'][active]].mean()) if funded else 0.
    return {'arms': ledger, 'booked': n, 'funded': funded, 'forecast': forecast,
            'headroom': headroom, 'realized': realized, **counts, **gain,
            'predicts': funded >= 25 and forecast >= .00005,
            'uses': funded >= 25 and counts['purchase_change'] >= .10 * funded and counts['switch_after_exchange'] >= .02 * funded,
            'reconfigures': counts['rewired'] >= 20 and counts['changed_probe'] >= .10 * counts['rewired']
                            and counts['changed_motor'] >= 2 and counts['terminal_change'] >= 1,
            'sustained': n >= 35 and gain['verify'] >= .003 and gain['terminal'] >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, directory=None):
    args, lineage, options, shared = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                     booking_spec, previous, calibration, policy, aged)
    seed = args[0]
    fits, arrays = train(samples(args, False, DEV, *options), *shared)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            batches = [execute(life, *shared, fits, context) for life in samples(args, shifted, HELD, *options)]
            merged = {k: relay.live.early.concatenate([b[k] for b in batches]) for k in batches[0]}
            row['result'][law][context] = assess(merged)
            arrays.update({f'{law}_{context}_{name}_{k}': v for name, item in merged.items() for k, v in item.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'acquired_probe_routing', arrays)
        print(f'{seed}: learned paid adjustments of the next physical probe audited', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ao learned paid routing of the next calibration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            trials = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', *(f'{k} {sum(r[k] for r in trials)}/{len(trials)}.'
                      for k in ('predicts', 'uses', 'reconfigures', 'sustained')), '',
                      '| Policy | Verification loss | Final error | Port expense | Probe expense |',
                      '| --- | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                vals = [median(r['arms'][arm][k] for r in trials) for k in ('verify', 'terminal', 'spent_port', 'bought_probe')]
                lines.append(f'| {arm} | ' + ' | '.join(f'{v:.6f}' for v in vals) + ' |')
            lines += ['', *(f'{k} {sum(r[k] for r in trials)}.' for k in ('booked', 'funded', *COUNTS)), '',
                      *(f'{k} {median(r[k] for r in trials):+.6f}.'
                        for k in ('forecast', 'headroom', 'realized', 'verify', 'terminal')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ao_acquired_probe_routing', OUT, SOURCES, signed.continuation.counterfactual.inputs, job, report, FILES.read_file, __doc__)
