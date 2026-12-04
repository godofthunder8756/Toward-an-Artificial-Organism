"""Recalibrate a coherent judgment after actual differences in physical power."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p6zl_observable_upkeep_headroom as archive
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


timed, ledger = archive.timed, archive.ledger
live, physical = timed.live, timed.timed
coherent = live.coherent
OUT = Path('p6zm_power_aware_judgment/audit')
SOURCES = ('../docs/P6ZM_POWER_AWARE_JUDGMENT_PROTOCOL.md', 'run_p6zm_power_aware_judgment.py',
           'test_p6zm_power_aware_judgment.py', str(archive.OUT / 'raw.json'), *archive.SOURCES)
READERS = ('INPUT', 'SHRINK', 'AWARE')
CONTROLS = ('FROZEN', 'INPUT', 'SHRINK')
VIEWS = ('FORCED', 'LIVE_ROUTE')


def power(tape):
    drops = np.stack((tape['first_drop'], tape['drop']))
    attenuation = physical.stages_decayed(drops, (2, 3, 5))
    cal = attenuation[np.arange(len(attenuation)), tape['component']]
    known = np.where(tape['precision'] == 1, .14, .025)
    sigma = np.where(tape['fresh'], .035, known / cal)
    return np.column_stack((attenuation[:, 2], cal, sigma))


def features(tape, mode, variance, exposure=None):
    x = tape['answers']
    cue = tape['cache_read']
    fault = tape['fault_probability']
    if exposure is None:
        exposure = power(tape)
    cue_factor, cal_factor, sigma = exposure.T
    if mode == 'SHRINK':
        excess = .04**2 * (1. / cue_factor**2 - 1.)
        cue = cue * variance / (variance + excess)
    base = np.column_stack((x, np.abs(x - .5), cue, np.abs(cue), fault, tape['query'], tape['fresh'],
                            tape['precision'], np.eye(len(live.SETTINGS))[tape['setting']]))
    if mode == 'AWARE':
        base = np.column_stack((base, cue_factor, cal_factor, sigma, cue * cue_factor,
                                np.abs(cue) * cue_factor, fault * sigma))
    return base


def decisions(tape, score):
    answers = tape['answers'] > .5
    errors = answers != tape['target'][:, None]
    cost, safe = live.SETTINGS[tape['setting']].T
    option_value = np.column_stack((~errors[:, 0], (~errors[:, 1]) - cost, safe))
    choice = live.decision(score, tape['setting'])
    brier = np.square(score - errors)
    return choice, option_value[np.arange(len(choice)), choice], brier


def fit(tape):
    variance = max(float(np.var(tape['cue'])), .05**2)
    target = tape['target']
    prior = tape['answers'][:, 0]
    models = {k: coherent.fit(features(tape, k, variance), prior, target, np.ones(len(target))) for k in READERS}
    return models, variance


def held_predictions(seed, fitted, test):
    risk = {k: np.full_like(test['answers'], np.nan, dtype=float) for k in (*READERS, 'SWAPPED')}
    risk['FROZEN'] = test['risk_live']
    strata = 4 * test['query'] + 2 * test['fresh'] + test['precision']
    peer = ledger.uncertainty.swap(seed, test['batch'], strata)
    if not np.array_equal(test['batch'][peer], test['batch']) or not np.array_equal(strata[peer], strata):
        raise ValueError('The power history intervention crossed a cue stratum')
    values = power(test)
    for b in np.unique(test['batch']):
        use = test['batch'] == b
        models, variance = fitted[b]
        held = timed.subset(test, use)
        answer = held['answers'][:, 0]
        first_order = held['answers'] > .5
        for k, model in models.items():
            probabilities = coherent.predict(features(held, k, variance), answer, model)
            risk[k][use] = coherent.risks(probabilities, first_order)
        preserved = features(held, 'AWARE', variance, exposure=values[peer[use]])
        risk['SWAPPED'][use] = coherent.risks(coherent.predict(preserved, answer, models['AWARE']), first_order)
    if not all(np.isfinite(x).all() for x in risk.values()):
        raise ValueError('An outcome missed its held physical posterior')
    return risk, peer


def summary(seed, fitted, test):
    risks, peer = held_predictions(seed, fitted, test)
    conflicts = (test['answers'][:, 0] > .5) != (test['answers'][:, 1] > .5)
    metrics, tape = {}, {'peer': peer}
    for key, values in risks.items():
        chosen, utility, loss = decisions(test, values)
        metrics[key] = {'brier': float(loss.mean()), 'conflict_brier': float(loss[conflicts].mean()) if conflicts.any() else None,
                        'utility': float(utility.mean()), 'repair': float((chosen == 1).mean()),
                        'defer': float((chosen == 2).mean())}
        tape.update({f'{key}_risk': values, f'{key}_chosen': chosen})
    core = metrics['AWARE']
    gain = min(metrics[k]['brier'] - core['brier'] for k in CONTROLS)
    value = min(core['utility'] - metrics[k]['utility'] for k in CONTROLS)
    harmed = metrics['SWAPPED']['brier'] - core['brier']
    flip = float(np.mean(tape['AWARE_chosen'] != tape['SWAPPED_chosen']))
    return {'arms': metrics, 'gain': gain, 'utility_gain': value, 'swap_harm': harmed, 'swap_flip': flip,
            'gate': bool(gain >= .0008 and value >= .001), 'causal_gate': bool(harmed >= .0004 and flip >= .02)}, tape


def physical_views(files, law):
    paths = [archive.get(files, law, k) for k in timed.FORCED]
    return {'FORCED': live.early.concatenate(paths), 'LIVE_ROUTE': archive.get(files, law, 'LEARNED')}


def job(row, directory=None):
    torch.set_num_threads(1)
    files = ledger.online.scheduled.live.live.continued
    saved = files.read_file(row['archive'])
    matched = physical_views(saved, 'MATCHED')
    shifted = physical_views(saved, 'SHIFTED')
    training = matched['FORCED']
    batches = training['batch']
    fitted = {b: fit(timed.subset(training, batches != b)) for b in np.unique(batches)}
    output, trace = {}, {}
    for label, laws in (('MATCHED', matched), ('SHIFTED', shifted)):
        output[label] = {}
        for view, values in laws.items():
            output[label][view], data = summary(row['seed'], fitted, values)
            trace.update({f'{label}_{view}_{k}': v for k, v in data.items()})
    result = {'seed': row['seed'], 'lineage': row['lineage'], 'result': output}
    if directory is not None:
        result['archive'] = files.save_file(directory, row['seed'], 'aware', trace)
    return result, trace


def report(rows):
    def column(results, key):
        values = [r[key] for r in results if r[key] is not None]
        return f'{median(values):.5f}' if values else 'unavailable'

    lines = ['# P6zm power-aware judgment', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        for view in VIEWS:
            outcomes = [r['result'][label][view] for r in rows]
            lines += [f'## {label} / {view}', '', f'Joint gate {sum(r["gate"] for r in outcomes)}/{len(rows)}. '
                      f'Causal value {sum(r["causal_gate"] for r in outcomes)}/{len(rows)}.', '',
                      '| Reader | Brier | Conflict Brier | Utility |', '| --- | ---: | ---: | ---: |']
            for key in ('AWARE', *CONTROLS, 'SWAPPED'):
                m = [r['arms'][key] for r in outcomes]
                cols = [column(m, name) for name in ('brier', 'conflict_brier', 'utility')]
                lines.append(f'| {key} | ' + ' | '.join(cols) + ' |')
            lines.append('')
            for k in ('gain', 'utility_gain', 'swap_harm', 'swap_flip'):
                lines.append(f'{k} {median(r[k] for r in outcomes):+.5f}.')
            lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    for case, original in zip(archive.source_rows(), raw['runs'], strict=True):
        value, tape = job(case)
        saved = read(original['archive'])
        if value != {k: v for k, v in original.items() if k != 'archive'} or not all(
                np.array_equal(v, saved[k]) for k, v in tape.items()):
            raise ValueError('The physically aware held predictions did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed physically aware posteriors and isolated power-history interventions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zm_power_aware_judgment')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    rows = [job(case, directory)[0] for case in archive.source_rows()]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
