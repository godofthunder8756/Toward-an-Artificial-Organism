"""Follow renewed signed information into a second change of the probe circuit."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7ao_acquired_probe_routing as acquired
from tools.engineering_run import run


signed = acquired.signed
relay, chain, FILES = acquired.relay, acquired.chain, acquired.FILES
OUT = Path('p7ap_recursive_probe_routing/discovery')
SOURCES = ('../docs/P7AP_RECURSIVE_PROBE_ROUTING_PROTOCOL.md', 'run_p7ap_recursive_probe_routing.py',
           'test_p7ap_recursive_probe_routing.py', str(acquired.OUT / 'raw.json'), *acquired.SOURCES)
HELD = range(5830, 5837)
ARMS = acquired.ARMS


class ExtendedProbe(acquired.ProbeCarrier):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 88359]))
        cycle = signed.world.base.cycle
        self.schedules.append(cycle.Schedule(initial, seed, offset, shifted, 9))
        current, checksum, movement = (.035, .065, .030) if shifted else (.020, .040, .018)
        extension = (('pre_current', current), ('pre_check', checksum), ('post_adc', current), ('map_noise', .04),
                     ('write_noise', movement), ('aux_noise', checksum), ('actuation', movement),
                     ('receipt_noise', .09 if shifted else .06), ('voltage_noise', .055 if shifted else .04),
                     ('calibration_read', .025 if shifted else .015), ('pilot_noise', current),
                     ('independent_noise', .05 if shifted else .035), ('store_noise', .018 if shifted else .012))
        for name, sigma in extension:
            former = getattr(self, name)
            setattr(self, name, np.concatenate((former, rng.normal(0., sigma, (1, *former.shape[1:])))))
        for name, rate in (('address_lost', .34 if shifted else .26), ('calibration_failure', .30 if shifted else .20)):
            former = getattr(self, name)
            setattr(self, name, np.concatenate((former, rng.random((1, *former.shape[1:])) < rate)))
        flipped = rng.random((1, initial.size)) < (.31 if shifted else .23)
        self.reversed = np.concatenate((self.reversed, self.reversed[-1] ^ flipped))
        shape = (initial.size, 1, 2)
        verification = initial.tape['targets'][:, None, :] + rng.normal(0., .21 if shifted else .13, shape)
        self.verifier_reference = np.concatenate((self.verifier_reference, verification), axis=1)
        self.verifier_adc = np.concatenate((self.verifier_adc, rng.normal(0., current, shape)), axis=1)
        replaced = rng.random((1, initial.size, 2)) < (.33 if shifted else .18)
        bias = rng.normal(0., .22 if shifted else .18, replaced.shape).clip(-.50, .50)
        gain = 1. + rng.normal(0., .24 if shifted else .21, replaced.shape).clip(-.37, .48)
        self.bias = np.concatenate((self.bias, np.where(replaced, bias, self.bias[-1])))
        self.gain = np.concatenate((self.gain, np.where(replaced, gain, self.gain[-1])))


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = signed.parent.parent.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        yield ExtendedProbe(trial, axes, args[0], int(trial.tape['offset'][0]), shifted, monitor, behavior)


def inputs():
    rows = json.loads((acquired.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {row['seed']: row for row in rows}
    return [(*item, by_seed[item[1]['seed']]) for item in signed.continuation.counterfactual.inputs()]


def fitted(previous):
    tape = FILES.read_file(previous['archive'])
    return {name: {key: tape[f'fit_{name}_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
            for name in acquired.MODELS}


def apply_pair(life, state, phase, choice, booked, repair, motor, **intervention):
    here, selected = acquired.purchase(life, state, phase, choice, repair, motor, **intervention)
    there, measured = acquired.follow(life, here, phase + 1, booked, repair, motor, probe=True)
    signed.continuation.balance_check(state, there, (selected, measured))
    return there, (selected, measured)


def rollout(life, initial, booked, arm, fits, repair, motor):
    first, _ = acquired.observations(life, initial, 6)
    action = acquired.decide(first, booked, arm, fits)
    second, earlier = apply_pair(life, initial, 6, action, booked, repair, motor)
    second = life.age(second, 8)
    offer, _ = acquired.observations(life, second, 8)
    next_action = acquired.decide(offer, booked, arm, fits)
    _, later = apply_pair(life, second, 8, next_action, booked, repair, motor)
    return (*earlier, *later), second, offer


def share_renewed_record(original, intervention, reached):
    return np.where(reached[:, None], intervention, original)


def through_port(life, aged, booked, repair, motor, fits, factual, second, second_offer):
    first, probe, next_route, next_probe = factual
    paid_first = first['choice'] >= acquired.LEFT
    altered, (cut_route, cut_probe) = apply_pair(life, aged, 6, first['choice'], booked, repair, motor, cut=paid_first)
    signed.check_same(cut_route, first, ('command', 'raw', 'routed', 'actions', 'earned_token', 'next_balance'),
                      'First routing diversion changed the current repair or payment')
    signed.check_same(cut_probe, probe, ('raw', 'in_bank', 'routed', 'bought'), 'Initial diversion changed second opportunity or price')
    reached = paid_first & probe['bought'] & (cut_probe['address'] != probe['address'])
    if np.any(reached & ~(np.abs(probe['full_write'] - cut_probe['full_write']) > 1e-6).any(1)):
        raise ValueError('The first live rerouting failed to alter the measured record')
    offered, _ = acquired.observations(life, life.age(altered, 8), 8)
    substitute = share_renewed_record(second_offer['condition'], offered['condition'], reached)

    # Only the new calibration from the alternate probe crosses into this factual state.
    action = acquired.decide(second_offer | {'condition': substitute}, booked, 'SIGNED', fits)
    _, (changed_route, changed_probe) = apply_pair(life, second, 8, action, booked, repair, motor)
    _, (rescued_route, rescued_probe) = apply_pair(life, second, 8,
                                                  acquired.decide(second_offer, booked, 'SIGNED', fits), booked, repair, motor)
    for observed, expected in ((rescued_route, next_route), (rescued_probe, next_probe)):
        signed.check_same(observed, expected, ('purchase', 'command', 'registered', 'full_write', 'next_balance'),
                          'Restoring the allocator measurement failed to recover the live continuation')

    # Route and expense are now paired. Give the very same alternate record only to the motor.
    fixed_state, motor_only = acquired.purchase(life, second, 8, next_route['choice'], repair, motor, motor_record=substitute)
    signed.continuation.balance_check(second, fixed_state, [motor_only])
    signed.check_same(motor_only, next_route, ('choice', 'port_after', 'spent', 'raw', 'routed'),
                      'The signed motor-input intervention also changed the port purchase or incoming measurements')
    next_change = action != next_route['choice']
    motor_shift = motor_only['command'] != next_route['command']
    redirected = changed_probe['bought'] & next_probe['bought'] & (changed_probe['address'] != next_probe['address'])
    error = (changed_probe['registered'] != next_probe['registered']).any(1)
    if np.any((next_change | motor_shift | redirected | error) & ~reached):
        raise ValueError('A projected consequence escaped the first-sampled physical lane')
    if np.any(redirected & ~next_change):
        raise ValueError('An unchanged second allocation switched the next probe')
    paired_work = (action >= acquired.LEFT) & (next_route['choice'] >= acquired.LEFT)
    return {'paid_first': paid_first, 'first_path': reached, 'next_change': next_change,
            'same_price': paired_work & next_change, 'redirected': redirected, 'motor_shift': motor_shift,
            'both_uses': next_change & motor_shift, 'final_error': error, 'routed_error': error & redirected,
            'alternate_record': substitute, 'altered_choice': changed_route['choice'], 'altered_probe': changed_probe['address'],
            'altered_error': changed_probe['registered'], 'motor_alternate': motor_only['command']}


def execute(life, original, booking, repair, ordinary, motor, fits, context):
    initial, booked = acquired.start_life(life, original, booking, repair, ordinary, motor, context)
    arms = {}
    for arm in ARMS:
        records, second, offer = rollout(life, initial, booked, arm, fits, repair, motor)
        if arm == 'SIGNED':
            audit = through_port(life, initial, booked, repair, motor, fits, records, second, offer)
        keys = ('verification', 'registered', 'command', 'purchase', 'earned_token', 'in_bank', 'full_write')
        arms[arm] = {key: np.stack([r[key] for r in records], axis=1) for key in keys} | {
            'choice': np.stack((records[0]['choice'], records[2]['choice']), axis=1),
            'address': np.stack((records[1]['address'], records[3]['address']), axis=1),
            'bought': np.stack((records[1]['bought'], records[3]['bought']), axis=1)}
    return arms | {'input': audit | {'booked': booked}}


COUNTS = ('paid_first', 'first_path', 'next_change', 'same_price', 'redirected', 'motor_shift', 'both_uses', 'final_error', 'routed_error')


def assess(data):
    audit = data['input']
    booked = audit['booked']
    n = int(booked.sum())
    counts = {key: int(audit[key].sum()) for key in COUNTS}
    ledger = {}
    for arm in ARMS:
        traces = data[arm]
        fields = {'verify': traces['verification'][booked], 'final': traces['registered'][booked, -1],
                  'second_write': traces['choice'][booked, 1] >= acquired.LEFT,
                  'second_probe': traces['bought'][booked, 1]}
        ledger[arm] = {key: float(v.mean()) if v.size else 0. for key, v in fields.items()}
    gain = {k: min(row[k] for arm, row in ledger.items() if arm != 'SIGNED') - ledger['SIGNED'][k] for k in ('verify', 'final')}
    first = counts['first_path']
    return {'booked': n, 'arms': ledger, **counts, **gain,
            'recurs': counts['paid_first'] >= 20 and first >= 10 and counts['next_change'] >= .10 * first
                      and counts['redirected'] >= 2 and counts['routed_error'] >= 1,
            'two_consumers': first >= 10 and counts['both_uses'] >= 2 and counts['both_uses'] >= .10 * first,
            'sustained': n >= 35 and gain['verify'] >= .003 and gain['final'] >= .01}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, previous,
        calibration, policy, aged, learned, directory=None):
    args, lineage, options, shared = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec, earlier,
                                                     booking_spec, previous, calibration, policy, aged)
    if learned['seed'] != args[0] or learned['lineage'] != lineage:
        raise ValueError('The reused allocator came from a different carrier')
    seed = args[0]
    fits = fitted(learned)
    row, arrays = {'seed': seed, 'lineage': lineage, 'result': {}}, {}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for context in signed.parent.MODES:
            batches = [execute(life, *shared, fits, context) for life in samples(args, shifted, HELD, *options)]
            merged = {k: relay.live.early.concatenate([b[k] for b in batches]) for k in batches[0]}
            row['result'][law][context] = assess(merged)
            arrays.update({f'{law}_{context}_{name}_{k}': v for name, item in merged.items() for k, v in item.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'recursive_probe_routing', arrays)
        print(f'{seed}: followed the first learned port through a second acquired configuration', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ap renewed calibration and the second port configuration', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            trials = [row['result'][law][context] for row in rows]
            lines += [f'## {law} {context}', '', *(f'{k} {sum(r[k] for r in trials)}/{len(trials)}.'
                      for k in ('recurs', 'two_consumers', 'sustained')), '',
                      '| Policy | Verification loss | Final error | Second port expense | Second probe expense |',
                      '| --- | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                vals = [median(r['arms'][arm][k] for r in trials) for k in ('verify', 'final', 'second_write', 'second_probe')]
                lines.append(f'| {arm} | ' + ' | '.join(f'{v:.6f}' for v in vals) + ' |')
            lines += ['', *(f'{k} {sum(r[k] for r in trials)}.' for k in ('booked', *COUNTS)), '',
                      *(f'{k} {median(r[k] for r in trials):+.6f}.' for k in ('verify', 'final')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ap_recursive_probe_routing', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
