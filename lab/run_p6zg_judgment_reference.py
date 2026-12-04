"""Test whether checking a current sensor reference improves trust and upkeep choices."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6zf_coherent_judgment_risk as coherent
from run_p6w_contextual_witness_correction import predict as predict_value
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


earlier = coherent.early
later, memory, ledger = earlier.later, earlier.memory, earlier.ledger
OUT = Path('p6zg_judgment_reference/audit')
SOURCES = ('../docs/P6ZG_JUDGMENT_REFERENCE_PROTOCOL.md', 'run_p6zg_judgment_reference.py',
           'test_p6zg_judgment_reference.py', str(coherent.OUT / 'raw.json'), *coherent.SOURCES)
PRICE = .002
POLICIES = ('VALUE', 'CONFIDENCE', 'YOKE', 'NONE', 'ALL', 'ORACLE', 'SWAP')


def evidence(seed, stay, paid, stream, shifted, decoded):
    _, fault, group, errors = later.data(stay, paid, decoded)
    port, _, truth, pulse, _, _, _ = memory.dual.mechanisms(seed, stay['batch'], stream, shifted)
    supplied = stay['remeasured']
    if not np.array_equal(stay['calibration'][supplied], pulse.numpy()[supplied]):
        raise ValueError('Reference pulses do not reproduce recorded physical observations')
    if ('bias' in stay and not np.array_equal(stay['bias'], truth.numpy())) or np.any(supplied & ~port['open']):
        raise ValueError('The physical reference stream differs from the archived intervention')
    available = port['open'] & ~supplied
    pre = np.column_stack((later.context(fault, group), port['open'], stay['calibration']))
    correction = pulse.numpy() - stay['calibration']
    answers = np.column_stack((stay['answer'] > .5, paid['answer'] > .5))
    return {'pre': pre, 'correction': correction, 'available': available, 'answers': answers, 'batch': stay['batch'],
            'query': stay['query'], 'prior': stay['answer'], 'target': stay['target'], 'errors': errors}


def post_features(pre, error):
    return np.column_stack((pre, error, np.abs(error)))


def readers(data, use):
    pre, prior, target = (data[k] for k in ('pre', 'prior', 'target'))
    active = use & data['available']
    post = post_features(pre[active], data['correction'][active])
    no = coherent.fit(pre[use], prior[use], target[use], np.ones(use.sum()))
    yes = coherent.fit(post, prior[active], target[active], np.ones(active.sum()))
    return no, yes


def risks(data, use, models, correction=None):
    no, yes = models
    pre, prior, ans = (data[k][use] for k in ('pre', 'prior', 'answers'))
    given = data['correction'] if correction is None else correction
    before = coherent.risks(coherent.predict(pre, prior, no), ans)
    after = coherent.risks(coherent.predict(post_features(pre, given[use]), prior, yes), ans)
    return before, after


def act(risk, truth):
    actions = np.column_stack([later.choose(risk, *settings) for settings in later.SITUATIONS])
    returns = np.column_stack([later.utility(a, truth, *s) for a, s in zip(actions.T, later.SITUATIONS, strict=True)])
    return actions, returns


def train(data):
    offered = data['available']
    score = np.zeros(len(offered))
    for held in np.unique(data['batch']):
        development = data['batch'] != held
        check = ~development & offered
        no, yes = risks(data, check, readers(data, development))
        errors = data['errors'][check]
        score[check] = (act(yes, errors)[1] - act(no, errors)[1]).mean(axis=1) - PRICE
    value_fit = ledger.prior.fit(data['pre'][offered], score[offered, None])
    return readers(data, np.ones(len(offered), dtype=bool)), value_fit


def assignments(available, batch, scores):
    arms = {k: np.zeros_like(available) for k in scores}
    for b in np.unique(batch):
        rows = np.flatnonzero((batch == b) & available)
        for k, score in scores.items():
            best = np.argsort(-score[rows], kind='stable')[:len(rows) // 4]
            arms[k][rows[best]] = True
    return arms


def check_scores(data, models, value_fit, seed):
    eligible = data['available']
    n = len(eligible)
    actual = np.flatnonzero(eligible)
    swap = ledger.uncertainty.swap(seed, data['batch'][actual], data['query'][actual])
    changed = data['correction'].copy()
    changed[actual] = changed[actual[swap]]
    if not np.array_equal(data['batch'][actual], data['batch'][actual[swap]]) or not np.array_equal(
            data['query'][actual], data['query'][actual[swap]]):
        raise ValueError('Reference swap changes the declared strata')
    base, full = risks(data, np.ones(n, dtype=bool), models)
    _, swapped = risks(data, np.ones(n, dtype=bool), models, correction=changed)
    choices, pay = act(base, data['errors'])
    checked_choices, checked_returns = act(full, data['errors'])
    swapped_choices, swapped_returns = act(swapped, data['errors'])
    scalar = predict_value(data['pre'], value_fit).ravel()
    offered = (checked_returns - pay).mean(axis=1) - PRICE
    random = np.random.default_rng(seed + 85605).random(n)
    scores = {'VALUE': scalar, 'CONFIDENCE': base[:, 0], 'YOKE': random, 'ORACLE': offered}
    repair, selected, metrics = {}, {}, {}
    selected.update(assignments(eligible, data['batch'], scores))
    selected.update({'NONE': np.zeros(n, dtype=bool), 'ALL': eligible, 'SWAP': selected['VALUE']})
    for key, mask in selected.items():
        candidate = swapped_choices if key == 'SWAP' else checked_choices
        rewards = swapped_returns if key == 'SWAP' else checked_returns
        repair[key] = np.where(mask[:, None], candidate, choices)
        utility = np.where(mask[:, None], rewards - PRICE, pay)
        metrics[key] = {'utility': float(utility.mean()), 'checks': float(mask.mean()),
                        'repair': float(np.mean(repair[key] == 1)), 'defer': float(np.mean(repair[key] == 2))}
    gain = min(metrics['VALUE']['utility'] - metrics[k]['utility'] for k in ('CONFIDENCE', 'YOKE', 'NONE'))
    picked = selected['VALUE']
    flip = float(np.mean(repair['VALUE'][picked] != repair['SWAP'][picked])) if picked.any() else 0.
    sense_gain = np.square(base[eligible] - data['errors'][eligible]) - np.square(full[eligible] - data['errors'][eligible])
    result = {'arms': metrics, 'gain': gain, 'eligible_brier_gain': float(sense_gain.mean()),
              'switch_on_swap': flip, 'gate': bool(gain >= .001 and flip >= .05)}
    traces = {'base_risk': base, 'checked_risk': full, 'swapped_risk': swapped, 'eligible': eligible, 'errors': data['errors']}
    traces.update({f'{k}_choice': v for k, v in repair.items()})
    traces.update({f'{k}_paid': v for k, v in selected.items()})
    return result, traces


def job(pair, directory=None):
    torch.set_num_threads(1)
    dev, held = pair
    seed = held['seed']
    if seed != dev['seed'] or held['lineage'] != dev['lineage']:
        raise ValueError('Development and evaluation do not share reader lineage')
    files = ledger.online.scheduled.live.live.continued
    tapes = [files.read_file(dev['traces'][f'MATCHED_{k}']) for k in ('STAY', 'PAID')]
    data = evidence(seed, *tapes, 32400, False, decoded=False)
    models, fit = train(data)
    summary = {}
    archive = {f'VALUE_{k}': v for k, v in fit.items()}
    archive.update({f'{name}_{k}': v for name, model in zip(('BEFORE', 'AFTER'), models, strict=True) for k, v in model.items()})
    for law, shifted in (('MATCHED', False), ('SHIFTED', True)):
        tapes = [files.read_file(held['traces'][f'{law}_{k}']) for k in ('STAY', 'PAID')]
        data = evidence(seed, *tapes, 33500 if shifted else 33400, shifted, decoded=True)
        summary[law], traces = check_scores(data, models, fit, seed)
        archive.update({f'{law}_{k}': v for k, v in traces.items()})
    result = {'seed': seed, 'lineage': held['lineage'], 'result': summary}
    if directory is not None:
        result['archive'] = files.save_file(directory, seed, 'reference', archive)
    return result, archive


def report(rows):
    lines = ['# P6zg judgment reference', '', f'Audited {len(rows)} substrates.', '']
    for law in ('MATCHED', 'SHIFTED'):
        trials = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', f'Full gate {sum(t["gate"] for t in trials)}/{len(trials)}.', '',
                  '| Policy | Utility | Checks | Repair | Defer |', '| --- | ---: | ---: | ---: | ---: |']
        for k in POLICIES:
            values = [r['arms'][k] for r in trials]
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v[m] for v in values):.5f}'
                                                     for m in ('utility', 'checks', 'repair', 'defer')) + ' |')
        lines.append('')
        for k in ('gain', 'eligible_brier_gain', 'switch_on_swap'):
            lines.append(f'{k} {median(r[k] for r in trials):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    for pair, expected in zip(later.inputs(), raw['runs'], strict=True):
        result, trace = job(pair)
        saved = read(expected['archive'])
        if result != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in trace.items()):
            raise ValueError('Replayed reference values or choices differ')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed physical references, held-fold check estimates and matched-budget choices')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zg_judgment_reference')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, row, str(directory)) for row in later.inputs()]
        runs = [future.result()[0] for future in jobs]
    raw = {'runs': runs, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(runs).encode())
    print(report(runs))


if __name__ == '__main__':
    main()
