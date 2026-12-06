"""Predict the carrier's own corrective movement before choosing contact and sign."""

from copy import copy
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7ae_need_conditioned_repair_route as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


base, timing, world = parent.base, parent.timing, parent.world
relay, chain, FILES = parent.relay, parent.chain, parent.FILES
OUT = Path('p7af_expected_repair_effect/discovery')
SOURCES = ('../docs/P7AF_EXPECTED_REPAIR_EFFECT_PROTOCOL.md', 'run_p7af_expected_repair_effect.py',
           'test_p7af_expected_repair_effect.py', *parent.SOURCES)
AMPLITUDE = .18
CONTACTS = np.array([0, 0, 1, 1], dtype=np.int8)
COMMANDS = AMPLITUDE * np.array([-1., 1., -1., 1.])
MODELS = ('MOTOR', 'CURRENT')
ARMS = (*MODELS, 'DIRECT', 'NEED', 'INHERITED', 'CUT', 'RESCUE')


class MotorLife(parent.RouteLife):
    motor = None

    def step(self, carrier, phase, action, repair, **kwargs):
        if phase != world.WINDOW[0] or self.motor is None:
            return super().step(carrier, phase, action, repair, **kwargs)
        active, selected = self.motor()
        normal = world.base.evidence.parent.commands

        def command(data, mode, fitted):
            return np.where(active, COMMANDS[selected], normal(data, mode, fitted))

        with patch.object(world.base.evidence.parent, 'commands', command):
            return super().step(carrier, phase, action, repair, **kwargs)


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = world.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield MotorLife(trial, axes, args[0], offset, shifted, monitor, behavior)


def select_expected(offer, movement):
    needed = (offer['earlier'] - offer['content'])[:, CONTACTS]
    improvement = np.square(needed) - np.square(needed - movement)
    return improvement.argmax(1)


def motor_features(offer, model):
    current = np.column_stack((offer['earlier'], offer['content'], offer['gap']))
    if model == 'CURRENT':
        return current
    receipt = offer['history']
    return np.column_stack((current, receipt, receipt[:, 1] - receipt[:, 0]))


def forecast(offer, model, fitted):
    gain = predict(motor_features(offer, model), fitted[model]).clip(0., 1.4)
    offset = predict(motor_features(offer, 'CURRENT'), fitted['OFFSET']).clip(-.15, .15)
    return offset[:, CONTACTS] + gain[:, CONTACTS] * COMMANDS


def model_choice(rule, offer, fits):
    receipt = offer['history'][:, CONTACTS].clip(0., 1.4)
    if rule == 'NEED':
        delta = offer['earlier'] - offer['content']
        address = np.abs(delta).argmax(1)
        return 2 * address + (delta[np.arange(len(address)), address] > 0.)
    if rule == 'DIRECT':
        return select_expected(offer, receipt * COMMANDS)
    expected = forecast(offer, rule, fits)
    return select_expected(offer, expected)


def physical_lane(life, state, plan, ordinary, repair, rule, fits=None, *, cut=False, restored=None):
    if rule == 'INHERITED':
        return parent.run_route(life, state, plan, ordinary, repair, 'STRONG')
    active = plan == timing.QUICK
    selection = {}
    staged = copy(life)

    def signed_command():
        return active, selection['action']

    staged.motor = signed_command

    def route(name, offer, model):
        if isinstance(rule, (int, np.integer)):
            action = np.full(len(active), rule, dtype=np.int8)
        else:
            action = model_choice(rule, offer, fits)
        selection['action'] = action
        return CONTACTS[action]

    with patch.object(parent, 'choose', route):
        record, ledger, inputs = parent.run_route(staged, state, plan, ordinary, repair, 'FULL', cut=cut, restore=restored)
    actual = record['command'][active, 0]
    if not np.array_equal(actual, COMMANDS[selection['action'][active]]):
        raise ValueError('The selected command sign missed its actual paid repair')
    return record, ledger, inputs | {'motor_action': selection['action']}


def forced(life, state, plan, ordinary, repair):
    lanes = [physical_lane(life, state, plan, ordinary, repair, i) for i in range(len(COMMANDS))]
    offer = {key: value for key, value in lanes[0][2].items() if key not in ('proposed', 'motor_action')}
    # Each target is an actual post-command voltage with independent read noise, relative to the pre-command observation.
    targets = np.column_stack([trace['actual'][:, 0, address] + life.verifier_adc[:, 0, address] - offer['content'][:, address]
                               for address, (trace, _, _) in zip(CONTACTS, lanes, strict=True)])
    for _, ledger, other in lanes:
        if not base.same(offer, other, tuple(offer)) or not base.same(lanes[0][1], ledger, ('probe_adc', 'units', 'bank_at_booking')):
            raise ValueError('A motor counterfactual changed starting evidence, probe or work')
    return lanes, offer, targets


def learn(lives, original, inherited, repair, ordinary):
    rows = []
    for life in lives:
        initial, choose = timing.first_states(life, original, repair, ordinary)
        state, plan = parent.parent.select(life, initial, choose, repair, inherited, 'QUICK')
        _, obs, targets = forced(life, state, plan, choose, repair)
        rows.append(obs | {'movement': targets, 'booked': plan == timing.QUICK})
    data = relay.live.early.concatenate(rows)
    paid = data['booked']
    signed = data['movement'][paid].reshape(-1, 2, 2)
    slope = (signed[:, :, 1] - signed[:, :, 0]) / (2. * AMPLITUDE)
    fits = {name: chain.study.ridge(motor_features(data, name)[paid], slope) for name in MODELS}
    fits['OFFSET'] = chain.study.ridge(motor_features(data, 'CURRENT')[paid], signed.mean(2))
    return fits, data


def execute(life, original, inherited, repair, ordinary, fitted, mode):
    initial, choose = timing.first_states(life, original, repair, ordinary)
    state, plan = parent.parent.select(life, initial, choose, repair, inherited, 'QUICK' if mode == 'SCHEDULED' else 'CHECK')
    active = plan == timing.QUICK
    paired, offer, targets = forced(life, state, plan, choose, repair)
    outcomes = {name: physical_lane(life, state, plan, choose, repair, name, fitted) for name in ARMS[:-2]}
    outcomes['CUT'] = physical_lane(life, state, plan, choose, repair, 'MOTOR', fitted, cut=True)
    outcomes['RESCUE'] = physical_lane(life, state, plan, choose, repair, 'MOTOR', fitted, cut=True, restored=offer['history'])
    own, ledger, _ = outcomes['MOTOR']
    if not base.same(own, outcomes['RESCUE'][0], ('command', 'routed', 'actual', 'registered', 'actions', 'earned_token', 'next_balance')):
        raise ValueError('The motor readout-only rescue failed after the original recorded pulse')
    checked = ('command', 'routed', 'actual', 'registered', 'actions', 'earned_token', 'next_balance')
    for name, (trace, bill, observed) in outcomes.items():
        if not base.same(ledger, bill, ('bank_at_booking', 'units', 'probe_adc', 'probe_measured')):
            raise ValueError('The live motor comparison changed the same paid probe or availability')
        if not base.same(offer, observed, tuple(key for key in offer if key != 'history')):
            raise ValueError('A receipt or signed command intervention changed the incoming first-order evidence')
        if name != 'INHERITED':
            select = observed['motor_action']
            for key in checked:
                candidates = np.stack([result[0][key] for result in paired], axis=1)
                expected = candidates[np.arange(len(active)), select]
                if not np.allclose(trace[key][active], expected[active], rtol=0., atol=1e-8):
                    raise ValueError(f'{name} did not act on the physically matched signed branch for {key}')
    predicted = {key: forecast(offer, key, fitted) for key in MODELS}
    predicted['DIRECT'] = offer['history'][:, CONTACTS].clip(0., 1.4) * COMMANDS
    fields = ('loss', 'verification', 'actual', 'registered', 'routed', 'command', 'earned_token', 'actions')
    return {name: {k: trace[k] for k in fields} for name, (trace, _, _) in outcomes.items()} | {
        'forecast': {**predicted, 'targets': targets, 'booked': active, 'live_history': offer['history'], 'cut_history': outcomes['CUT'][2]['history']},
    }


def assess(arms):
    forecast = arms['forecast']
    active = forecast['booked']
    n = int(active.sum())
    forecast_error = {key: float(np.square(forecast[key][active] - forecast['targets'][active]).mean()) if n else 0.
                      for key in ('MOTOR', 'CURRENT', 'DIRECT')}
    rates = {}
    for name in ARMS:
        trace = arms[name]
        rates[name] = {key: float(values.mean()) if n else 0. for key, values in {
            'restore': trace['loss'][active, 0], 'verify': trace['verification'][active],
            'error': trace['registered'][active, -1], 'paid': trace['earned_token'][active],
        }.items()}
    a, b = arms['MOTOR'], arms['CUT']
    signs = a['command'][active, 0] != b['command'][active, 0]
    routes = a['routed'][active, 0] != b['routed'][active, 0]
    errors = (a['registered'][active, -1] != b['registered'][active, -1]).any(1)
    answers = (a['actions'][active] != b['actions'][active]).any((1, 2))
    motion_count, error_count = int((signs | routes).sum()), int(errors.sum())
    physical_gain = min(rates[key]['restore'] for key in ('CURRENT', 'DIRECT', 'NEED')) - rates['MOTOR']['restore']
    continuation = min(rates[key]['error'] for key in ('CURRENT', 'DIRECT', 'NEED', 'INHERITED')) - rates['MOTOR']['error']
    forecast_gain = forecast_error['CURRENT'] - forecast_error['MOTOR']
    return {'mse': forecast_error, 'rates': rates, 'booked': n, 'motion': motion_count, 'routes': int(routes.sum()),
            'signs': int(signs.sum()), 'errors': error_count, 'answers': int(answers.sum()),
            'forecast_gain': forecast_gain, 'physical_gain': physical_gain, 'continuation': continuation,
            'information': n >= 25 and forecast_gain >= .0004,
            'causal': n >= 25 and motion_count >= .10 * n and error_count >= .02 * n,
            'restoration': n >= 25 and physical_gain >= .001, 'useful': n >= 25 and continuation >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec, earlier, recent)):
        raise ValueError('The motor models used a different carrier lineage')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = timing.parent.inherited_fit(earlier)
    latest = parent.parent.fit_as_inherited(recent)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', incumbent)

    params = (variance, threshold, prior, monitor, behavior)
    fitted, development = learn(samples(args, False, range(5610, 5616), *params), initial['LEARNED'], latest, repair, ordinary)
    arrays = {f'dev_{key}': value for key, value in development.items()}
    arrays.update({f'fit_{rule}_{key}': value for rule, model in fitted.items() for key, value in model.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in parent.CONTEXTS:
            episodes = samples(args, shifted, range(5620, 5626), *params)
            records = [execute(life, initial['LEARNED'], latest, repair, ordinary, fitted, mode) for life in episodes]
            data = {key: relay.live.early.concatenate([record[key] for record in records]) for key in records[0]}
            row['result'][law][mode] = assess(data)
            arrays.update({f'{law}_{mode}_{rule}_{key}': v for rule, trace in data.items() for key, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'motor_effect', arrays)
        print(f'{seed}: own motor prediction, matched signed correction and readout rescue complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7af expected repair effect', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in parent.CONTEXTS:
            data = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{key} {sum(row[key] for row in data)}/{len(data)}.'
                                                for key in ('information', 'causal', 'restoration', 'useful')), '',
                      '| Rule | Forecast MSE | Physical reconstruction loss | Verification loss | Final register error | Earned units |',
                      '| --- | ---: | ---: | ---: | ---: | ---: |']
            for name in ARMS:
                forecast = f'{median(r["mse"][name] for r in data):.6f}' if name in data[0]['mse'] else '—'
                values = [f'{median(r["rates"][name][key] for r in data):.6f}' for key in ('restore', 'verify', 'error', 'paid')]
                lines.append(f'| {name} | ' + ' | '.join([forecast, *values]) + ' |')
            lines += ['', *(f'{key} {sum(row[key] for row in data)}.' for key in ('booked', 'motion', 'routes', 'signs', 'errors', 'answers')),
                      '', *(f'{key} {median(row[key] for row in data):+.6f}.' for key in ('forecast_gain', 'physical_gain', 'continuation')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7af_expected_repair_effect', OUT, SOURCES, parent.parent.inputs, job, report, FILES.read_file, __doc__)
