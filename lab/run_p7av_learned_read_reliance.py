"""Acquire a reliance decision from the measured returns of alternative repair inputs."""

import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import run_p7au_supported_error_forecast as evaluator
from run_p6w_contextual_witness_correction import predict
from tools.engineering_run import run


previous = evaluator.previous
joint, signed, shared = evaluator.joint, evaluator.signed, evaluator.shared
relay, chain, FILES = evaluator.relay, evaluator.chain, evaluator.FILES
OUT = Path('p7av_learned_read_reliance/discovery')
SOURCES = ('../docs/P7AV_LEARNED_READ_RELIANCE_PROTOCOL.md', 'run_p7av_learned_read_reliance.py',
           'test_p7av_learned_read_reliance.py', str(evaluator.OUT / 'raw.json'), *evaluator.SOURCES)
DEV, HELD = range(5940, 5945), range(5950, 5957)
MODELS = ('ASSESS', 'DIRECT', 'SIGNED')
ARMS = (*MODELS, 'SUPPLIED', 'FIXED', 'AFFINE')
PHASE = evaluator.PHASE
WEIGHTS = np.array(((0., 0.), (.5, .5), (1., 1.), (0., 1.), (1., 0.)))


def inputs():
    rows = json.loads((evaluator.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    by_seed = {row['seed']: row for row in rows}
    return [(*spec, by_seed[spec[1]['seed']]) for spec in previous.inputs()]


def inherited_heads(item):
    tape = FILES.read_file(item['archive'])
    return {arm: {key: tape[f'fit_{arm}_{key}'] for key in ('center', 'scale', 'weights', 'mean')}
            for arm in evaluator.HEADS}


def features(offer, model, posterior):
    base = previous.features(offer, 'SIGNED')
    if model == 'SIGNED':
        return base
    direct = (base, evaluator.additions(offer, 'DIRECT'), evaluator.additions(offer, 'SUPPORTED'))
    if model == 'DIRECT':
        return np.column_stack(direct)
    first, earlier = posterior[:, :, 0], posterior[:, :, 1]
    return np.column_stack((*direct, first, earlier, evaluator.reliance(posterior)))


def motor_step(life, state, action, weight, repair, motor):
    funded, payment = shared.fund(life, state, PHASE, action)
    inherited = signed.motor_step

    def select(carrier, funded_state, phase, paid, offer, reading, reference, *models):
        blend = np.where(paid['path'], 0., weight)
        mixed = (1. - blend) * reading + blend * offer['earlier']
        return inherited(carrier, funded_state, phase, paid, offer, mixed, reference, *models)

    with patch.object(signed, 'motor_step', select):
        final, trace = shared.world.world_step(life, funded, PHASE, payment, repair, motor)
    signed.continuation.balance_check(state, final, [trace])
    return final, trace


def branch(life, state, booked, action, weight, prior, clock, repair, motor):
    final, actual = motor_step(life, state, action, weight, repair, motor)
    next_phase = PHASE + 1
    later = life.age(final, next_phase)
    offer, _ = previous.acquired.observations(life, later, next_phase)
    job = joint.choose(offer, next_phase, booked, 'SIGNED', prior, clock)
    _, outcome = shared.step(life, later, next_phase, job, repair, motor)
    return {'loss': previous.acquired.value((actual, outcome)), 'error': outcome['registered'],
            'command': actual['command'], 'world': actual['world_choice'], 'earn': actual['earned_token'],
            'bank': outcome['in_bank'], 'next_job': outcome['choice'], 'next_bought': outcome['bought']}


def trials(life, original, booking, repair, ordinary, motor, prior, clock, context):
    state, booked, elapsed = evaluator.prior_state(life, original, booking, repair, ordinary, motor, prior, clock, context)
    offer = evaluator.inspect(life, state, elapsed)
    action = joint.choose(offer, PHASE, booked, 'SIGNED', prior, clock)
    return state, booked, offer, action


def bench(life, state, booked, action, prior, clock, repair, motor):
    options = [branch(life, state, booked, action, weight, prior, clock, repair, motor) for weight in WEIGHTS]
    return {key: np.stack([result[key] for result in options], axis=1) for key in options[0]}


def train(samples, original, booking, repair, ordinary, motor, prior, clock, monitor):
    rows = []
    for life in samples:
        state, booked, offer, action = trials(life, original, booking, repair, ordinary, motor, prior, clock, 'SCHEDULED')
        menu = bench(life, state, booked, action, prior, clock, repair, motor)
        rows.append(offer | {'booked': booked, 'losses': menu['loss']})
    records = relay.live.early.concatenate(rows)
    use = records['booked'] & (records['elapsed'] < 4)
    posterior = evaluator.risk(records, 'SUPPORTED', monitor)
    returns = records['losses'][:, :1] - records['losses'][:, 1:]
    fits = {arm: chain.study.ridge(features(records, arm, posterior)[use], returns[use]) for arm in MODELS}
    fixed = int(np.argmin(records['losses'][use].mean(0)))
    archives = {f'dev_{key}': value for key, value in records.items()}
    archives.update({f'fit_{arm}_{key}': value for arm, fit in fits.items() for key, value in fit.items()})
    return fits, fixed, archives


def choose(values, eligible):
    relative = np.column_stack((np.zeros(len(values)), values))
    return np.where(eligible, relative.argmax(1), 0)


def read_menu(menu, selected):
    rows = np.arange(len(selected))
    return {key: value[rows, selected] for key, value in menu.items()}


def execute(life, original, booking, repair, ordinary, motor, prior, clock, monitor, fits, fixed, context):
    state, booked, offer, job = trials(life, original, booking, repair, ordinary, motor, prior, clock, context)
    eligible = booked & (offer['elapsed'] < 4)
    posture = evaluator.support(offer)[0] > .95
    posterior = evaluator.risk(offer, 'SUPPORTED', monitor)
    scores = {arm: predict(features(offer, arm, posterior), fits[arm]) for arm in MODELS}
    menu = bench(life, state, booked, job, prior, clock, repair, motor)
    selected = {arm: choose(value, eligible) for arm, value in scores.items()}
    selected.update(FIXED=np.where(eligible, fixed, 0), AFFINE=np.zeros(len(booked), dtype=int))
    result = {arm: read_menu(menu, index) for arm, index in selected.items()}
    result['SUPPLIED'] = branch(life, state, booked, job, evaluator.reliance(posterior), prior, clock, repair, motor)
    exact = branch(life, state, booked, job, WEIGHTS[selected['ASSESS']], prior, clock, repair, motor)
    signed.check_same(exact, result['ASSESS'], tuple(exact), 'Row-wise fitted decisions did not enact their chosen alternatives')

    donor = evaluator.exchange(offer, eligible & posture, np.arange(len(booked)))
    altered = predict(features(offer, 'ASSESS', posterior[donor]), fits['ASSESS'])
    substituted = choose(altered, eligible)
    alternate = read_menu(menu, substituted)
    used = substituted != selected['ASSESS']
    if np.any(used & ~(eligible & posture)):
        raise ValueError('Exchanging estimated error changed unpaired use')
    fixed_inputs = ('content', 'condition', 'corrected', 'balance', 'witness')
    signed.check_same(evaluator.inspect(life, state, offer['elapsed']), offer, fixed_inputs,
                      'Counterfactual outcomes mutated the intact offer')
    intact = result['ASSESS']
    changed_world = shared.differs(alternate, intact, 'world')
    changed_bank = alternate['bank'] != intact['bank']
    changed_upkeep = alternate['next_bought'] != intact['next_bought']
    candidate = changed_bank & changed_upkeep & (alternate['earn'] != intact['earn'])
    bank_rescue = np.zeros_like(candidate)
    if candidate.any():
        after, _ = motor_step(life, state, job, WEIGHTS[substituted], repair, motor)
        next_phase = PHASE + 1
        new_offer, _ = previous.acquired.observations(life, life.age(after, next_phase), next_phase)
        original_bank = np.where(candidate, intact['bank'], new_offer['balance'])
        rescued = joint.choose(new_offer | {'balance': original_bank}, next_phase, booked, 'SIGNED', prior, clock)
        bank_rescue = candidate & (rescued == intact['next_job'])
    return {'booked': booked, 'eligible': eligible, 'supported': eligible & posture, 'posterior': posterior,
            'score_ASSESS': scores['ASSESS'], 'score_DIRECT': scores['DIRECT'], 'score_SIGNED': scores['SIGNED'],
            'actual': menu['loss'], 'swapped': substituted, 'selected': selected['ASSESS'],
            'use': used, 'error': shared.differs(alternate, intact, 'error'), 'world': changed_world,
            'bank': changed_bank, 'next_purchase': changed_upkeep, 'bank_rescue': bank_rescue,
            **{f'loss_{arm}': values['loss'] for arm, values in result.items()},
            **{f'error_{arm}': values['error'] for arm, values in result.items()}}


def assess(data):
    mask, reached = data['eligible'], data['supported']
    n, active = int(mask.sum()), int(reached.sum())
    loss = {arm: float(data[f'loss_{arm}'][mask].mean()) if n else 0. for arm in ARMS}
    final = {arm: float(data[f'error_{arm}'][mask].mean()) if n else 0. for arm in ARMS}
    action_loss = data['actual'][mask]
    benefits = action_loss[:, :1] - action_loss[:, 1:]
    mse = {arm: float(np.square(data[f'score_{arm}'][mask] - benefits).mean()) if n else 0. for arm in MODELS}
    counts = {key: int((reached & data[key]).sum()) for key in ('use', 'world', 'bank', 'next_purchase', 'bank_rescue', 'error')}
    gain = min(v for arm, v in loss.items() if arm != 'ASSESS') - loss['ASSESS']
    forecast = min(mse['SIGNED'], mse['DIRECT']) - mse['ASSESS']
    room = loss['FIXED'] - float(action_loss.min(1).mean()) if n else 0.
    return {'eligible': n, 'supported': active, 'loss': loss, 'final': final, 'mse': mse, **counts,
            'gain': gain, 'forecast': forecast, 'room': room,
            'predicts': n >= 25 and forecast >= .00005,
            'causal': active >= 25 and counts['use'] >= .05 * active and counts['error'] >= 1,
            'feedback': active >= 25 and counts['bank_rescue'] >= 2,
            'useful': n >= 25 and gain >= .001 and final['ASSESS'] <= min(final.values())}


def job(bundle, upstream, inherited, witness, behavior, repair_spec, earlier, booking_spec, prior_study,
        calibration, policy, aged, learned, timed, evaluation, directory=None):
    args, lineage, options, inputs_ = signed.prepare(bundle, upstream, inherited, witness, behavior, repair_spec,
                                                     earlier, booking_spec, prior_study, calibration, policy, aged)
    seed = args[0]
    if any(row['seed'] != seed or row['lineage'] != lineage for row in (learned, timed, evaluation)):
        raise ValueError('Reliance learnt from a different carrier')
    prior, clock = previous.prior_heads(timed), previous.recurring.fitted(learned)
    monitor = inherited_heads(evaluation)
    fits, fixed, archive = train(evaluator.samples(args, False, DEV, *options), *inputs_, prior, clock, monitor)
    record = {'seed': seed, 'lineage': lineage, 'fixed': fixed, 'result': {}}
    for law, shifted in relay.LAWS:
        record['result'][law] = {}
        for context in signed.parent.MODES:
            values = [execute(life, *inputs_, prior, clock, monitor, fits, fixed, context)
                      for life in evaluator.samples(args, shifted, HELD, *options)]
            tape = relay.live.early.concatenate(values)
            record['result'][law][context] = assess(tape)
            archive.update({f'{law}_{context}_{key}': value for key, value in tape.items()})
    if directory is not None:
        record['archive'] = FILES.save_file(directory, seed, 'learned_read_reliance', archive)
        print(f'{seed}: estimated error, acquired reliance and subsequent upkeep evaluated', flush=True)
    return record, archive


def report(rows):
    lines = ['# P7av acquisition of live reliance on the corrected reading', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        for context in signed.parent.MODES:
            cells = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', *(f'{key} {sum(r[key] for r in cells)}/{len(cells)}.'
                       for key in ('predicts', 'causal', 'feedback', 'useful')), '']
            counts = ('eligible', 'supported', 'use', 'world', 'bank', 'next_purchase', 'bank_rescue', 'error')
            lines += [*(f'{key} {sum(r[key] for r in cells)}.' for key in counts), '',
                      *(f'{key} {median(r[key] for r in cells):+.6f}.' for key in ('forecast', 'gain', 'room')), '']
            for metric, allowed in (('loss', ARMS), ('final', ARMS), ('mse', MODELS)):
                lines += [*(f'{metric} {arm} {median(r[metric][arm] for r in cells):.6f}.' for arm in allowed), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7av_learned_read_reliance', OUT, SOURCES, inputs, job, report, FILES.read_file, __doc__)
