"""Learn to choose a paid repair route from measured need and actuator response."""

from copy import copy
from pathlib import Path
from statistics import median

import numpy as np

import run_p7ad_rebuild_to_earned_maintenance as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


base, relay, chain, FILES = parent.base, parent.relay, parent.chain, parent.FILES
timing, world = parent.parent, parent.parent.world
OUT = Path('p7ae_need_conditioned_repair_route/discovery')
SOURCES = ('../docs/P7AE_NEED_CONDITIONED_REPAIR_ROUTE_PROTOCOL.md', 'run_p7ae_need_conditioned_repair_route.py',
           'test_p7ae_need_conditioned_repair_route.py', str(parent.OUT / 'raw.json'), *parent.SOURCES)
MODELS = ('FULL', 'CURRENT', 'TASK', 'CHECK')
ARMS = ('BODY', 'WORLD', 'STRONG', 'NEED', *MODELS, 'CUT', 'RESCUE')
CONTEXTS = ('SCHEDULED', 'ACQUIRED')


class RouteLife(world.TimedLife):
    writer = None

    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86773]))
        size = (initial.size, 3, 2)
        target = initial.tape['targets'][:, None, :]
        self.verifier_reference = target + rng.normal(0., .21 if shifted else .13, size)
        self.verifier_adc = rng.normal(0., .035 if shifted else .020, size)

    def pending_read(self, carrier, phase):
        state, pending = super().pending_read(carrier, phase)
        if phase != world.WINDOW[0] or self.writer is None:
            return state, pending
        trial = world.base.cycle.Round(self.initial, state, self.schedules[phase])
        damaged, gap, _, _ = trial.monitor()
        earlier = self.preflight(state, phase)['content']
        observed = world.live.projection(damaged, self.initial.contacts[:, :2]).numpy() / state['scale'] + trial.current_noise
        offer = {'earlier': earlier, 'content': observed, 'gap': gap, 'history': pending,
                 'thresholds': trial.tape['thresholds'], 'priority': trial.tape['priority'], 'threat': trial.tape['threat'],
                 'ports': trial.port, 'fee': trial.fee}
        return state, self.writer(offer)


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = world.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield RouteLife(trial, axes, args[0], offset, shifted, monitor, behavior)


def features(offer, with_receipt):
    drift = (offer['earlier'] - offer['content']).clip(-1., 1.)
    margin = (offer['content'] - offer['thresholds']).clip(-2., 2.)
    urgency = np.abs(drift) / (.15 + np.abs(margin))
    head = np.column_stack((drift, np.abs(drift), margin, np.abs(margin), urgency, offer['gap'],
                            offer['ports'], offer['fee'], offer['priority'], offer['threat']))
    if not with_receipt:
        return head
    response = offer['history'].clip(-.6, 1.6)
    return np.column_stack((head, response, response[:, 1] - response[:, 0],
                            response * drift, response * np.abs(drift), response * urgency, response * offer['gap']))


def choose(name, offer, model):
    options = len(offer['gap'])
    if name in ('BODY', 'WORLD'):
        return np.full(options, int(name == 'WORLD'), dtype=np.int8)
    if name == 'STRONG':
        return offer['history'].argmax(1)
    if name == 'NEED':
        return np.abs(offer['content'] - offer['earlier']).argmax(1)
    inferred = predict(features(offer, name != 'CURRENT'), model[name]).ravel()
    return (inferred > 0.).astype(np.int8)


def run_route(life, state, plan, ordinary, repair, rule, fitted=None, cut=False, restore=None):
    capture = {}
    active = plan == timing.QUICK

    def instruction(offer):
        capture.update(offer)
        exposed = offer if restore is None else offer | {'history': restore}
        address = choose(rule, exposed, fitted)
        capture['proposed'] = address
        return np.eye(2, dtype=float)[address]

    staged = copy(life)
    staged.writer = instruction
    tape, ledger = timing.terminal(staged, state, plan, repair, ordinary, cut=active if cut else None)
    if not np.array_equal(tape['routed'][active, 0], capture['proposed'][active]):
        raise ValueError('The physical repair used a different route than the paid writer')
    measured = tape['recovered'] + life.verifier_adc
    verification = np.square(measured - life.verifier_reference).clip(0., 4.).mean(2)
    return tape | {'verification': verification}, ledger, capture


def value(arm, trace):
    if arm == 'TASK':
        outcomes = trace['earned_token'] + .15 * trace['utility']
    elif arm == 'CHECK':
        outcomes = -trace['check']
    else:
        outcomes = -trace['verification']
    return outcomes @ (base.DISCOUNT ** np.arange(outcomes.shape[1]))


def learn(episodes, original, inherited, repair, ordinary):
    rows = []
    for life in episodes:
        initial, choose_action = timing.first_states(life, original, repair, ordinary)
        state, plan = parent.select(life, initial, choose_action, repair, inherited, 'QUICK')
        body, _, left = run_route(life, state, plan, choose_action, repair, 'BODY')
        external, _, right = run_route(life, state, plan, choose_action, repair, 'WORLD')
        fields = tuple(key for key in left if key != 'proposed')
        if not base.same(left, right, fields):
            raise ValueError('The two supervised outcomes were exposed to different pre-route inputs')
        rows.append({key: left[key] for key in fields} | {'booked': plan == timing.QUICK} |
                    {name: value(name, external) - value(name, body) for name in MODELS})
    archive = relay.live.early.concatenate(rows)
    paid = archive['booked']
    models = {name: chain.study.ridge(features(archive, name != 'CURRENT')[paid], archive[name][paid, None]) for name in MODELS}
    return models, archive


def execute(life, original, inherited, repair, ordinary, fitted, mode):
    initial, choose_action = timing.first_states(life, original, repair, ordinary)
    state, plan = parent.select(life, initial, choose_action, repair, inherited, 'QUICK' if mode == 'SCHEDULED' else 'CHECK')
    active = plan == timing.QUICK
    output = {name: run_route(life, state, plan, choose_action, repair, name, fitted) for name in ARMS[:-2]}
    output['CUT'] = run_route(life, state, plan, choose_action, repair, 'FULL', fitted, cut=True)
    output['RESCUE'] = run_route(life, state, plan, choose_action, repair, 'FULL', fitted, cut=True, restore=output['FULL'][2]['history'])
    intact, ledger, offer = output['FULL']
    for name, (trace, book, inputs) in output.items():
        common = ('bank_at_booking', 'plan', 'units', 'probe_measured', 'probe_adc')
        stable = tuple(key for key in offer if key not in ('history', 'proposed'))
        if (not base.same(ledger, book, common) or not base.same(offer, inputs, stable)
                or not np.allclose(intact['pre_data'][:, 0], trace['pre_data'][:, 0], rtol=0., atol=1e-8)):
            raise ValueError(f'{name} changed the actual purchase, initial evidence or price')
    rescued, _, _ = output['RESCUE']
    if not base.same(intact, rescued, ('routed', 'actual', 'registered', 'actions', 'utility', 'earned_token', 'next_balance')):
        raise ValueError('Restoring the missing receipt failed to recover the physical route and continuation')
    for name, (trace, _, _) in output.items():
        use_world = trace['routed'][:, 0] == 1
        for field in ('routed', 'actual', 'registered', 'actions', 'utility', 'earned_token', 'next_balance'):
            body, world_trace = output['BODY'][0][field], output['WORLD'][0][field]
            selector = use_world.reshape((-1,) + (1,) * (body.ndim - 1))
            expected = np.where(selector, world_trace, body)
            if not np.allclose(trace[field][active], expected[active], rtol=0., atol=1e-8):
                raise ValueError(f'{name} did not reproduce {field} through its actual paired route')
    retained = ('actual', 'registered', 'verification', 'routed', 'earned_token', 'actions', 'utility', 'next_balance')
    return {name: {key: v for key, v in rows.items() if key in retained} | {'booked': active}
            for name, (rows, _, _) in output.items()} | {'input': offer, 'cut_input': output['CUT'][2]}


def assess(arms):
    active = arms['FULL']['booked']
    bookings = int(active.sum())
    metrics = {}
    for name in ARMS:
        tape = arms[name]
        metrics[name] = {key: float(v.mean()) if bookings else 0. for key, v in {
            'verify': tape['verification'][active], 'error': tape['registered'][active, -1],
            'earned': tape['earned_token'][active], 'payoff': tape['utility'][active],
            'world': tape['routed'][active, 0],
        }.items()}
    own, cut = (arms[name] for name in ('FULL', 'CUT'))
    route = int((own['routed'][active, 0] != cut['routed'][active, 0]).sum())
    error = int((own['registered'][active, -1] != cut['registered'][active, -1]).any(1).sum())
    payoff = int((own['actions'][active] != cut['actions'][active]).any((1, 2)).sum())
    earnings = int((own['next_balance'][active, -2] != cut['next_balance'][active, -2]).sum())
    choices = ('BODY', 'WORLD', 'STRONG', 'NEED', 'CURRENT')
    verify_gain = min(metrics[key]['verify'] for key in choices) - metrics['FULL']['verify']
    error_gain = min(metrics[key]['error'] for key in choices) - metrics['FULL']['error']
    reference = np.stack([arms[k]['verification'][active].mean(1) for k in ('BODY', 'WORLD')], axis=1)
    ceiling = min(metrics[key]['verify'] for key in choices) - reference.min(1).mean() if bookings else 0.
    return {'metrics': metrics, 'booked': bookings, 'route': route, 'late_error': error, 'answers': payoff, 'banks': earnings,
            'verify_gain': verify_gain, 'error_gain': error_gain, 'ceiling': ceiling,
            'receipt_use': bookings >= 25 and route >= .10 * bookings and error >= .02 * bookings,
            'continuity': bookings >= 25 and verify_gain >= .006 and error_gain >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(p['lineage'] != lineage or p['seed'] != seed for p in (witness, behavior_spec, repair_spec, earlier, recent)):
        raise ValueError('The paid router received a controller from a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = timing.parent.inherited_fit(earlier)
    latest = parent.fit_as_inherited(recent)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', incumbent)

    parameters = (variance, threshold, prior, monitor, behavior)
    fitted, training = learn(samples(args, False, range(5590, 5596), *parameters), initial['LEARNED'], latest, repair, ordinary)
    arrays = {f'train_{key}': v for key, v in training.items()}
    arrays.update({f'fit_{arm}_{key}': v for arm, fit in fitted.items() for key, v in fit.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in CONTEXTS:
            lives = samples(args, shifted, range(5600, 5606), *parameters)
            records = [execute(life, initial['LEARNED'], latest, repair, ordinary, fitted, mode) for life in lives]
            combined = {name: relay.live.early.concatenate([record[name] for record in records]) for name in records[0]}
            row['result'][law][mode] = assess(combined)
            arrays.update({f'{law}_{mode}_{arm}_{key}': v for arm, data in combined.items() for key, v in data.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'need_conditioned_route', arrays)
        print(f'{seed}: equal-price routing, independent continuity measurement and physical receipt rescue complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7ae need-conditioned repair routing', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in CONTEXTS:
            data = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{gate} {sum(row[gate] for row in data)}/{len(data)}.' for gate in ('receipt_use', 'continuity')), '',
                      '| Rule | Verification loss | Final register error | Earned units | Net payoff | World route |',
                      '| --- | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                fields = ('verify', 'error', 'earned', 'payoff', 'world')
                values = [f'{median(row["metrics"][arm][key] for row in data):.6f}' for key in fields]
                lines.append(f'| {arm} | ' + ' | '.join(values) + ' |')
            lines += ['', *(f'{key} {sum(row[key] for row in data)}.' for key in ('booked', 'route', 'late_error', 'answers', 'banks')),
                      '', *(f'{key} {median(row[key] for row in data):+.6f}.' for key in ('verify_gain', 'error_gain', 'ceiling')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7ae_need_conditioned_repair_route', OUT, SOURCES, parent.inputs, job, report, FILES.read_file, __doc__)
