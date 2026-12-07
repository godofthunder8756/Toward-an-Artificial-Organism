"""Test whether separating earnings from reserve value predicts useful world choices."""

from dataclasses import replace
from pathlib import Path
from statistics import median

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for, next_offer
from live_continuing_addressed_reliability import samples
from live_shared_world_reliance import SharedWorldReliance, WEIGHTS, characteristics
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bh_record_consequence_credit as previous
from tools.engineering_run import run


study, learned, upkeep = previous.study, previous.learned, previous.upkeep
OUT = Path('p7bi_earned_reserve_preflight/development')
SOURCES = ('../docs/P7BI_EARNED_RESERVE_PREFLIGHT.md', 'run_p7bi_earned_reserve_preflight.py',
           'test_p7bi_earned_reserve_preflight.py', str(previous.OUT / 'raw.json'), *previous.SOURCES)
DEVELOP, SCREEN = range(6880, 6888), range(6890, 6894)
CAPACITY = study.signed.world.base.CAPACITY
DISCOUNT = previous.DISCOUNT
ARMS = ('FACTORED', 'DIRECT', 'IMMEDIATE', 'INHERITED')
METRICS = ('regret', 'utility', 'loss', 'earned', 'mediated_work', 'probe', 'useful_probe')


def inputs():
    fitted = {r['seed']: r for r in read_runs(previous.OUT)}
    return [(spec, row, fitted[row['seed']]) for spec, row in previous.inputs()]


def next_balances(payment):
    retained = payment['in_bank'].astype(int) - payment['spent']
    if np.any(retained < 0) or not np.isin(payment['earned_token'], (0, 1)).all():
        raise ValueError('The candidate violated the one-unit budget rules')
    higher = np.minimum(retained + 1, CAPACITY)
    expected = np.where(payment['earned_token'], higher, retained)
    np.testing.assert_array_equal(payment['next_balance'], expected)
    return retained, higher


def after_reserve(life, loop, branch, balance, booked, eligible):
    successor = replace(branch, after=branch.after | {'balance': balance})
    ready, quote = next_offer(life, successor)
    begin = branch.phase + 1
    frames = loop.rollout(life, ready, quote, booked, eligible, range(begin, begin + 3))
    np.testing.assert_array_equal(frames[0].payment['in_bank'], balance)
    result = study.acquired.value(tuple(frame.payment for frame in frames))
    return quote, result, frames[0].payment['choice'], frames[0].payment['bought']


def world_outcomes(life, loop, frame, booked, eligible):
    cols = []
    for blend in WEIGHTS:
        weights = np.broadcast_to(blend, frame.offer['earlier'].shape)
        candidate = loop.step(life, frame.state, frame.offer, frame.phase, booked, eligible, override_weights=weights)
        fixed = ('choice', 'command', 'purchase', 'world_options', 'world_raw', 'world_risk', 'in_bank')
        study.signed.check_same(frame.payment, candidate.payment, fixed, 'A world reading changed contemporaneous upkeep')
        lower, higher = next_balances(candidate.payment)
        low, high = [after_reserve(life, loop, candidate, bank, booked, eligible) for bank in (lower, higher)]
        study.signed.check_same(low[0], high[0], tuple(k for k in low[0] if k != 'balance'),
                                'An isolated reserve change altered another observation')
        paid = candidate.payment['earned_token'].astype(bool)
        natural_loss = np.where(paid, high[1], low[1])
        natural_probe = np.where(paid, high[3], low[3])
        changed_probe = (higher > lower) & ~low[3] & high[3]
        receipt = ((candidate.payment['world_weight'] == frame.payment['world_weight']).all(1))
        cols.append((candidate.payment['utility'], paid, low[1], high[1], natural_loss, natural_probe,
                     low[2] != high[2], changed_probe, receipt))
    names = ('utility', 'earned', 'low_loss', 'high_loss', 'natural_loss', 'natural_probe',
             'different_work', 'extra_probe', 'inherited')
    data = {name: np.column_stack(items) for name, items in zip(names, zip(*cols, strict=True), strict=True)}
    np.testing.assert_array_equal(data['inherited'][eligible].sum(1), 1)
    return data


def collect(lives, parts, loop):
    tapes = []
    for life in lives:
        context = learned.development_context(life)
        state, quote, booked, eligible = upkeep.intake(life, parts, loop.controller, context)
        if not eligible.any():
            continue
        history = loop.rollout(life, state, quote, booked, eligible, range(10, 15))
        for frame in history[::2]:
            values = world_outcomes(life, loop, frame, booked, eligible)
            signal = characteristics(frame.offer, frame.assessment, 'ASSESS')
            lower = frame.payment['in_bank'].astype(int) - frame.payment['spent']
            features = np.column_stack((signal, lower, frame.offer['last_probe'], frame.offer['last_switch']))
            tapes.append({'features': features[eligible], **{k: v[eligible] for k, v in values.items()}})
    return study.relay.live.early.concatenate(tapes)


def factored_value(utility, earnings, low_loss, extra_value):
    return utility - DISCOUNT * (low_loss - earnings.clip(0., 1.) * extra_value)


def fit(data):
    targets = {k: data[k] for k in ('utility', 'earned', 'low_loss')}
    targets['extra_value'] = data['low_loss'] - data['high_loss']
    targets['direct'] = data['utility'] - DISCOUNT * data['natural_loss']
    return {key: study.chain.study.ridge(data['features'], outcome.astype(float)) for key, outcome in targets.items()}


def assess(data, fitted):
    predicted = {key: study.predict(data['features'], fit) for key, fit in fitted.items()}
    structured = factored_value(*(predicted[k] for k in ('utility', 'earned', 'low_loss', 'extra_value')))
    choices = dict(zip(ARMS, (x.argmax(1) for x in (structured, predicted['direct'], predicted['utility'], data['inherited'])), strict=True))
    actual = data['utility'] - DISCOUNT * data['natural_loss']
    alternative = data['earned'].any(1) & ~data['earned'].all(1)
    mediated = data['earned'] & data['different_work']
    beneficial = data['earned'] & data['extra_probe'] & (data['low_loss'] - data['high_loss'] > 1e-6)
    result = {'offers': len(actual), 'earnings_room': int(alternative.sum()),
              'work_room': int((alternative & mediated.any(1)).sum()),
              'probe_room': int((alternative & (data['earned'] & data['extra_probe']).any(1)).sum()),
              'useful_probe_room': int((alternative & beneficial.any(1)).sum())}
    rows = np.arange(len(actual))
    for arm, indices in choices.items():
        selected = (rows, indices)
        metrics = {'regret': actual.max(1) - actual[selected], 'utility': data['utility'][selected],
                   'loss': data['natural_loss'][selected], 'earned': data['earned'][selected],
                   'mediated_work': alternative & mediated[selected], 'probe': data['natural_probe'][selected],
                   'useful_probe': alternative & beneficial[selected]}
        result[arm] = {key: float(value.mean()) for key, value in metrics.items()}
    return result


def job(spec, source, allocator, directory=None):
    args, options, parts, base = foundation_for(spec, source)
    if allocator['lineage'] != source['lineage']:
        raise ValueError('The allocator and world reader came from different carriers')
    work = coefficients(study.FILES.read_file(allocator['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(study.FILES.read_file(source['archive']), 'fit', ('LONG',))['LONG']
    body = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    loop = SharedWorldReliance(body, reader, 'ASSESS')
    data = collect(samples(args, False, DEVELOP, *options, last_phase=17), parts, loop)
    fitted = fit(data)
    archive = {f'dev_{k}': v for k, v in data.items()}
    archive.update({f'fit_{key}_{k}': v for key, model in fitted.items() for k, v in model.items()})
    row = {'seed': args[0], 'lineage': source['lineage'], 'result': {}}
    for law, shifted in study.relay.LAWS:
        screen = collect(samples(args, shifted, SCREEN, *options, last_phase=17), parts, loop)
        row['result'][law] = assess(screen, fitted)
        archive.update({f'{law}_{k}': v for k, v in screen.items()})
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'earned_reserve_preflight', archive)
        print(f'{args[0]} development screen complete', flush=True)
    return row, archive


def report(rows):
    lines = ['# P7bi paired earned-reserve preflight', '', f'Screened {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        values = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{key} {sum(c[key] for c in values)}.'
                  for key in ('offers', 'earnings_room', 'work_room', 'probe_room', 'useful_probe_room')), '',
                  '| Reader | Regret | Utility | Verification loss | Earned | Mediated work | Probe | Useful earned probe |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for arm in ARMS:
            stats = ' | '.join(f'{median(c[arm][key] for c in values):.6f}' for key in METRICS)
            lines.append(f'| {arm} | {stats} |')
        lines.append('')
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bi_earned_reserve_preflight', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
