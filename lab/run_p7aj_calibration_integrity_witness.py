"""Test reliance on carried calibration using a physically separate write receipt."""

import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7ai_paid_calibration_retention as parent
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


cell, base, timing = parent.cell, parent.base, parent.timing
world, relay, chain, FILES = cell.world, parent.relay, parent.chain, parent.FILES
OUT = Path('p7aj_calibration_integrity_witness/discovery')
SOURCES = ('../docs/P7AJ_CALIBRATION_INTEGRITY_WITNESS_PROTOCOL.md', 'run_p7aj_calibration_integrity_witness.py',
           'test_p7aj_calibration_integrity_witness.py', str(parent.OUT / 'raw.json'), *parent.SOURCES)
MODELS = ('HISTORY', 'WITNESS')
ARMS = (*MODELS, 'INHERITED', 'FIXED', 'CUT', 'RESCUE')


def inputs():
    saved = json.loads((parent.OUT / 'raw.json').read_text(encoding='utf-8'))
    learned = {row['seed']: row for row in saved['runs']}
    return [(*bundle, learned[bundle[1]['seed']]) for bundle in parent.inputs()]


def checksum(values):
    return np.cos(2. * np.pi * values / .67 + .4)


class RecordedCalibration(cell.PersistentCalibration):
    def __init__(self, initial, axes, seed, offset, shifted, monitor, behavior):
        super().__init__(initial, axes, seed, offset, shifted, monitor, behavior)
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86921]))
        self.witness_noise = rng.normal(0., .05 if shifted else .03, (2, initial.size, 2))
        self.witness_wear = rng.random((2, initial.size, 2)) < (.13 if shifted else .08)

    def stamp(self, state, active):
        physical = state['state']
        existing = world.live.projection(physical, self.pilot).numpy()
        actual = world.live.projection(physical, self.pending).numpy()
        delivered = np.where(active[:, None], checksum(actual), existing)
        recorded = world.live.write(physical, self.pilot, delivered)
        if not np.allclose(world.live.projection(recorded, self.pending).numpy(), actual, rtol=0., atol=1e-9):
            raise ValueError('The calibration receipt altered the value it describes')
        return state | {'state': recorded}

    def launch(self, original, inherited, repair, ordinary, context):
        state, eligible, measure = super().launch(original, inherited, repair, ordinary, context)
        return self.stamp(state, eligible), eligible, measure

    def age(self, carrier, phase):
        state = super().age(carrier, phase)
        held = world.live.projection(state['state'], self.pilot).numpy()
        good = ~self.witness_wear[phase - parent.PHASES[0]]
        return state | {'state': world.live.write(state['state'], self.pilot, .90 * held * good)}

    def fund(self, aged, phase, decision, cut=None):
        state, paid = super().fund(aged, phase, decision, cut)
        active = paid['bought'] if cut is None else paid['bought'] & ~cut
        return self.stamp(state, active), paid

    def observe(self, aged, phase, remembered=None):
        offer = super().observe(aged, phase, remembered)
        pilot = world.live.projection(aged['state'], self.pilot).numpy() + self.witness_noise[phase - parent.PHASES[0]]
        return offer | {'witness': pilot}

    def meter(self, prepared, offer):
        phase = parent.PHASES[-1]
        prepared_state = self.quote(prepared, phase)[0]
        trial = world.base.cycle.Round(self.initial, prepared | {'state': prepared_state}, self.schedules[phase])
        damaged, _, _, _ = trial.monitor()
        actual = world.live.projection(damaged, self.initial.contacts[:, :2]).numpy() / prepared['scale']
        second_read = actual + self.verification_noise
        return np.abs(second_read - offer['content']) >= cell.parent.SEVERE


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = cell.parent.geometry(args)
    for trial in chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(trial.tape['offset'][0])
        yield RecordedCalibration(trial, axes, args[0], offset, shifted, monitor, behavior)


def inherited_policy(spec):
    tape = FILES.read_file(spec['archive'])
    names = ('center', 'scale', 'weights', 'mean')
    return {arm: {phase: {stage: {k: tape[f'fit_{arm}_{phase}_{stage}_{k}'] for k in names}
                          for stage in ('money', 'trust')} for phase in parent.PHASES} for arm in ('LIVE',)}


def features(offer, variant):
    common = parent.parent.input_vector(offer, offer['condition'])
    if variant == 'HISTORY':
        return common
    discrepancy = np.abs(offer['witness'] - checksum(offer['condition']))
    return np.column_stack((common, offer['witness'], discrepancy, discrepancy * offer['condition']))


def snapshot(life, previous, repair, ordinary, original, risk, motor, controller, mode):
    initial, booked, _ = life.launch(original, previous, repair, ordinary, mode)
    state, _, _ = parent.round_step(life, initial, 5, risk, motor, controller, repair, 'LIVE')
    aged = life.age(state, 6)
    now = life.observe(aged, 6)
    choice = parent.money_values(now, risk, 'LIVE', controller['LIVE'][6]['money']).argmax(1)
    prepared, bill = life.fund(aged, 6, choice)
    live = life.observe(prepared, 6)
    eligible = booked & (choice != parent.REFRESH)
    return prepared, bill, live, eligible


def estimate(offer, variant, fits):
    return predict(features(offer, variant), fits[variant]).clip(0., 1.)


def learn_estimate(lives, previous, repair, ordinary, original, old_risk, motor, controller):
    rows = []
    for life in lives:
        state, _, offer, use = snapshot(life, previous, repair, ordinary, original, old_risk, motor, controller, 'SCHEDULED')
        rows.append(offer | {'label': life.meter(state, offer), 'use': use})
    data = relay.live.early.concatenate(rows)
    use = data['use']
    fits = {name: chain.study.ridge(features(data, name)[use], data['label'][use].astype(float)) for name in MODELS}
    return fits, data


def reliance_vector(offer, risk, variant):
    return np.column_stack((features(offer, variant), risk))


def learn_reliance(lives, previous, repair, ordinary, original, old_risk, motor, controller, estimated):
    cases = {arm: [] for arm in MODELS}
    for life in lives:
        state, bill, offer, use = snapshot(life, previous, repair, ordinary, original, old_risk, motor, controller, 'SCHEDULED')
        for arm in MODELS:
            prediction = estimate(offer, arm, estimated)
            rows = [life.act_prepared(state, 6, bill, offer, np.full(len(use), k), prediction, repair, motor)[1]
                    for k in (parent.PRIMARY, parent.WEIGHTED)]
            cases[arm].append({'x': reliance_vector(offer, prediction, arm)[use],
                               'gain': (rows[0]['verification'] - rows[1]['verification'])[use, None]})
    data = {name: relay.live.early.concatenate(rows) for name, rows in cases.items()}
    return {name: chain.study.ridge(arm['x'], arm['gain']) for name, arm in data.items()}, data


def execute(life, previous, repair, ordinary, original, old_risk, motor, controller, estimated, acts, mode):
    state, receipt, offer, eligible = snapshot(life, previous, repair, ordinary, original, old_risk, motor, controller, mode)
    raw = world.live.projection(state['state'], life.pilot).numpy()
    donor = raw.copy()
    donor[eligible] = np.roll(donor[eligible], 1, axis=0)
    interrupted = state | {'state': world.live.write(state['state'], life.pilot, donor)}
    exposed = life.observe(interrupted, 6)
    if not base.same(offer, exposed, tuple(k for k in offer if k != 'witness')):
        raise ValueError('The calibration receipt swap changed the underlying calibration, primary data, or power')
    episode = {}
    for name in ARMS:
        physical = interrupted if name in ('CUT', 'RESCUE') else state
        current = exposed if name == 'CUT' else offer
        if name == 'INHERITED':
            confidence = parent.parent.risk(offer, offer['condition'], old_risk)
            chosen = parent.choose_trust(offer, receipt['purchase'], old_risk, 'LIVE', controller['LIVE'][6]['trust'])
        else:
            arm = 'HISTORY' if name == 'HISTORY' else 'WITNESS'
            confidence = estimate(current, arm, estimated)
            decision = predict(reliance_vector(current, confidence, arm), acts[arm]).ravel() > 0.
            chosen = np.full(len(eligible), parent.WEIGHTED) if name == 'FIXED' else decision.astype(np.int8)
        _, episode[name] = life.act_prepared(physical, 6, receipt, current, chosen, confidence, repair, motor)
    live, cut, rescue = (episode[name] for name in ('WITNESS', 'CUT', 'RESCUE'))
    if not base.same(live, rescue, ('routed', 'command', 'actual', 'registered', 'reliance', 'purchase', 'next_balance')):
        raise ValueError('Receipt-input rescue failed to recover the learned action')
    if not base.same(live, cut, ('in_bank', 'spent', 'purchase', 'pilots', 'evidence')):
        raise ValueError('Changing the calibration witness changed a previously paid operation')
    affected = live['command'] != cut['command']
    pattern = (live['registered'] != cut['registered']).any(1)
    if np.any((affected | pattern) & ~eligible):
        raise ValueError('The changed calibration witness produced an outcome outside its targeted cohort')
    kept = ('verification', 'registered', 'earned_token', 'reliance', 'command', 'risk')
    assessments = {'use': eligible, 'label': life.meter(state, offer), 'affected': affected, 'pattern': pattern,
                   'witness': offer['witness'], 'cut_witness': exposed['witness'], 'condition': offer['condition']}
    return {name: {key: trace[key] for key in kept} for name, trace in episode.items()} | {'input': assessments}


def assess(data):
    audit = data['input']
    use = audit['use']
    n = int(use.sum())
    summary = {}
    for name in ARMS:
        v = data[name]
        fields = {'error': v['registered'], 'check': v['verification'], 'earn': v['earned_token'],
                  'primary': v['reliance'] == parent.PRIMARY, 'brier': np.square(v['risk'] - audit['label'])}
        summary[name] = {key: float(val[use].mean()) if n else 0. for key, val in fields.items()}
    winner = summary['WITNESS']
    brier = summary['HISTORY']['brier'] - winner['brier']
    verify = min(summary[k]['check'] for k in ('HISTORY', 'INHERITED', 'FIXED')) - winner['check']
    error = min(summary[k]['error'] for k in ('HISTORY', 'INHERITED', 'FIXED')) - winner['error']
    moved, changed = int(audit['affected'].sum()), int(audit['pattern'].sum())
    return {'arms': summary, 'opportunity': n, 'repaired': moved, 'errors': changed, 'brier': brier, 'loss': verify, 'error': error,
            'information': n >= 25 and brier >= .005,
            'causal': n >= 25 and moved >= .10 * n and changed >= .02 * n,
            'useful': n >= 25 and verify >= .003 and error >= .01}


def job(bundle, upstream, inherited, witness, behavior_spec, repair_spec, earlier, recent, previous, reliability, policy, directory=None):
    args, lineage, variance, threshold, prior = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(x['seed'] != seed or x['lineage'] != lineage for x in (witness, behavior_spec, repair_spec, earlier, recent, previous, reliability, policy)):
        raise ValueError('The witness addressed calibration from a different carrier')
    monitor, _ = chain.closure.weights_of(witness)
    behavior = chain.weights_of(behavior_spec)
    repair, initial = base.history.parent.models(repair_spec)
    incumbent = timing.parent.inherited_fit(earlier)
    previous_booking = cell.bookings.fit_as_inherited(recent)
    motor = parent.parent.parent.archive_motor(previous)
    old_risk = parent.inherited_risk(reliability)
    controller = inherited_policy(policy)

    def ordinary(life, state, phase):
        return base.decide(life.quote(state, phase)[1], phase, 'CHECK', incumbent)

    params = (variance, threshold, prior, monitor, behavior)
    shared = (previous_booking, repair, ordinary, initial['LEARNED'], old_risk, motor, controller)
    estimated, prediction = learn_estimate(samples(args, False, range(5700, 5705), *params), *shared)
    acts, use = learn_reliance(samples(args, False, range(5710, 5715), *params), *shared, estimated)
    arrays = {f'forecast_dev_{k}': v for k, v in prediction.items()}
    arrays.update({f'{arm}_action_dev_{k}': v for arm, fields in use.items() for k, v in fields.items()})
    arrays.update({f'{stage}_fit_{arm}_{key}': v for stage, models in (('action', acts), ('forecast', estimated))
                   for arm, parameters in models.items() for key, v in parameters.items()})
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    for law, shifted in relay.LAWS:
        row['result'][law] = {}
        for mode in parent.MODES:
            lives = samples(args, shifted, range(5720, 5726), *params)
            trials = [execute(life, *shared, estimated, acts, mode) for life in lives]
            data = {name: relay.live.early.concatenate([r[name] for r in trials]) for name in trials[0]}
            row['result'][law][mode] = assess(data)
            arrays.update({f'{law}_{mode}_{arm}_{k}': v for arm, trace in data.items() for k, v in trace.items()})
    if directory is not None:
        row['archive'] = FILES.save_file(directory, seed, 'calibration_receipt', arrays)
        print(f'{seed}: retained reliability witness, fixed spending and selectively recovered repairs complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7aj calibration integrity witness', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for mode in parent.MODES:
            data = [row['result'][law][mode] for row in rows]
            lines += [f'## {law} {mode}', '', *(f'{k} {sum(row[k] for row in data)}/{len(data)}.' for k in ('information', 'causal', 'useful')), '',
                      '| Policy | Primary-read Brier | Verification loss | Final error | Earned units | Primary reliance |',
                      '| --- | ---: | ---: | ---: | ---: | ---: |']
            for name in ARMS:
                values = [f'{median(row["arms"][name][key] for row in data):.6f}' for key in ('brier', 'check', 'error', 'earn', 'primary')]
                lines.append(f'| {name} | ' + ' | '.join(values) + ' |')
            lines += ['', *(f'{key} {sum(row[key] for row in data)}.' for key in ('opportunity', 'repaired', 'errors')), '',
                      *(f'{key} {median(r[key] for r in data):+.6f}.' for key in ('brier', 'loss', 'error')), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7aj_calibration_integrity_witness', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
