"""Learn and actuate competitive protection for the live witness and observer."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_competing_upkeep as competition
import run_p6zi_selective_witness_upkeep as previous
from run_p6w_contextual_witness_correction import predict
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


live, ledger = competition.parent, competition.parent.ledger
OUT = Path('p6zj_competing_witness_upkeep/discovery')
SOURCES = ('../docs/P6ZJ_COMPETING_WITNESS_UPKEEP_PROTOCOL.md', 'run_p6zj_competing_witness_upkeep.py',
           'test_p6zj_competing_witness_upkeep.py', 'live_competing_upkeep.py', str(previous.OUT / 'raw.json'),
           *previous.SOURCES)
CONTROLS = ('BLIND', 'RISK', 'WITNESS', 'CALIBRATION')
LANES = ('WITNESS', 'CALIBRATION', 'FULL', 'BLIND', 'RISK', 'CROSSED')
LAMBDA = .25
TRACE = ('batch', 'selected', 'drop', 'upkeep', 'decoded', 'setting', 'query', 'target', 'lesion', 'reserve',
         'cue', 'cache_read', 'cal_early', 'cal_held', 'component', 'precision', 'hint', 'truth', 'answers',
         'fault_probability', 'calibration', 'risk_live', 'payoff', 'remeasured', 'active_contacts')


def outcomes(tape):
    good = (tape['answers'] > .5) == tape['target'][:, None]
    price, safe = live.SETTINGS[tape['setting']].T
    scores = np.column_stack((good[:, 0], good[:, 1] - price, safe))
    pay = scores[np.arange(len(scores)), tape['selected']]
    fault_loss = np.square(tape['fault_probability'] - (tape['lesion'] != 0))
    return pay, fault_loss, pay - LAMBDA * fault_loss


def choose_threshold(index, gain):
    order = np.argsort(index, kind='stable')
    a, g = index[order], gain[order]
    endpoints = np.r_[np.flatnonzero(np.diff(a)), len(a) - 1]
    scores = np.r_[0., g.cumsum()[endpoints]]
    candidates = np.r_[np.nextafter(a[0], -np.inf), a[endpoints]]
    return float(candidates[scores.argmax()])


def fit(matched):
    witness, sensor = (matched[k] for k in ('WITNESS', 'CALIBRATION'))
    gain = outcomes(witness)[2] - outcomes(sensor)[2]
    fitted = {k: live.prior.fit(competition.features(witness, cache=use), gain[:, None])
              for k, use in (('FULL', True), ('BLIND', False))}
    return fitted, choose_threshold(competition.risk_index(witness), gain)


def policies(fitted=None, threshold=None):
    def always(which):
        return lambda context, rows: which

    rules = {'WITNESS': always(True), 'CALIBRATION': always(False)}
    if fitted is None:
        return rules

    def full(context, rows):
        return predict(competition.features(context), fitted['FULL']).ravel() >= 0.

    def crossed(context, rows):
        cue = context['cue']
        replaced = np.copysign(np.maximum(.55 - np.abs(cue), 0.), cue)
        return full(context | {'cue': replaced}, rows)

    def blind(context, rows):
        return predict(competition.features(context, cache=False), fitted['BLIND']).ravel() >= 0.

    def risk(context, rows):
        return competition.risk_index(context) <= threshold

    return rules | {'FULL': full, 'BLIND': blind, 'RISK': risk, 'CROSSED': crossed}


def collect(seed, config, grouped, detectors, threshold, reads, shifted, offsets, rules):
    lanes = {k: [] for k in rules}
    for off in offsets:
        healthy = competition.batch(seed, off, config, grouped, detectors, threshold, reads, shifted, None)
        for key, rule in rules.items():
            tape = competition.batch(seed, off, config, grouped, detectors, threshold, reads, shifted,
                                     rule, donor=healthy['current'])
            lanes[key].append(tape)
    return {k: live.early.concatenate(v) for k, v in lanes.items()}


def check_lanes(lanes):
    witness, sensor = (lanes[k] for k in ('WITNESS', 'CALIBRATION'))
    fixed = ('batch', 'query', 'target', 'setting', 'component', 'precision', 'upkeep', 'reserved', 'remeasured',
             'active_contacts', 'installed', 'lesion', 'work', 'history_audit')
    for k, trial in lanes.items():
        for name in fixed:
            if not np.array_equal(trial[name], witness[name]):
                raise ValueError(f'Competition changed pre-route field {name} in {k}')
        if not np.all(trial['active_contacts'] == 5):
            raise ValueError('A competitive route used a different active budget')
        active = trial['drop'] != competition.CACHE
        if not np.array_equal(trial['drop'], np.where(active, trial['component'] + 2, competition.CACHE)):
            raise ValueError('The route powered an axis outside its local choice')
        for name in ('selected', 'spent', 'choice', 'clear', 'payoff'):
            expected = ledger.choose(sensor[name], witness[name], active)
            if not np.array_equal(expected, trial[name]):
                raise ValueError(f'Live mixed path did not reproduce branch field {name} in {k}')
        for name in ('calibration', 'current', 'raw', 'answers', 'risk_live', 'fault_probability'):
            expected = ledger.choose(sensor[name], witness[name], active)
            if not np.allclose(expected, trial[name], rtol=0, atol=1e-5):
                raise ValueError(f'Live mixed path did not reproduce branch field {name} in {k}')
        if np.any((trial['answers'] > .5) != (ledger.choose(sensor['answers'], witness['answers'], active) > .5)):
            raise ValueError('A live mixed path changed the branch first-order binary answer')


def summarize(lanes):
    check_lanes(lanes)
    report = {}
    for key, tape in lanes.items():
        pay, fault, objective = outcomes(tape)
        not_fresh = ~tape['remeasured']
        square = np.square(tape['calibration'] - tape['truth'])[np.arange(len(pay)), tape['component']]
        query_error = (tape['answers'] > .5) != tape['target'][:, None]
        report[key] = {'utility': float(pay.mean()), 'joint': float(objective.mean()), 'fault_brier': float(fault.mean()),
                       'query_brier': float(np.square(tape['risk_live'] - query_error).mean()),
                       'calibration_error': float(square[not_fresh].mean()), 'legacy_payoff': float(tape['payoff'].sum(1).mean()),
                       'cache_rate': float(np.mean(tape['drop'] != competition.CACHE)), 'repair_rate': float(tape['spent'].mean())}
    both = np.column_stack((outcomes(lanes['WITNESS'])[2], outcomes(lanes['CALIBRATION'])[2]))
    oracle = float(both.max(axis=1).mean())
    if any(v['joint'] > oracle + 2e-6 for v in report.values()):
        raise ValueError('An allocator exceeded its exact paired-outcome bound')
    a = report['FULL']
    gain = min(a['joint'] - report[k]['joint'] for k in CONTROLS)
    q_harm = max(report[k]['utility'] - a['utility'] for k in CONTROLS)
    fault_harm = max(a['fault_brier'] - report[k]['fault_brier'] for k in CONTROLS)
    flip = float(np.mean(lanes['FULL']['drop'] != lanes['CROSSED']['drop']))
    loss = a['joint'] - report['CROSSED']['joint']
    return {'arms': report, 'gain': gain, 'oracle_room': oracle - max(report[k]['joint'] for k in CONTROLS),
            'flips': flip, 'cross_loss': loss, 'gate': bool(gain >= .0015 and max(q_harm, fault_harm) <= .002),
            'causal_gate': bool(flip >= .05 and loss >= .0005)}


def inputs():
    rows = json.loads((previous.previous.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in rows) != previous.SEEDS:
        raise ValueError('Frozen live witness archive incomplete')
    return list(zip(previous.previous.inputs(), rows, strict=True))


def job(bundle, directory=None):
    torch.set_num_threads(1)
    (source, old), witness = bundle
    seed = old['seed']
    config, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != source[0]['seed'] or witness['seed'] != seed or lineage != old['lineage'] or lineage != witness['lineage']:
        raise ValueError('Upkeep lineage does not match its frozen judgment reader')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(old['archive']))
    dev = collect(seed, config, grouped, detectors, cutoff, reads, False, range(4860, 4866), policies())
    check_lanes(dev)
    trained, threshold = fit(dev)
    summaries, arrays = {}, {f'{key}_{k}': v for key, plan in trained.items() for k, v in plan.items()}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        found = collect(seed, config, grouped, detectors, cutoff, reads, shifted, range(4870, 4874), policies(trained, threshold))
        summaries[label] = summarize(found)
        arrays.update({f'{label}_{key}_{k}': tape[k] for key, tape in found.items() for k in TRACE})
    result = {'seed': seed, 'lineage': lineage, 'threshold': threshold, 'result': summaries}
    if directory is not None:
        result['archive'] = files.save_file(directory, seed, 'competition', arrays)
        print(f'{seed}: competitive value {summaries["MATCHED"]["gate"]} / {summaries["SHIFTED"]["gate"]}', flush=True)
    return result, arrays


def report(rows):
    lines = ['# P6zj competing witness upkeep', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        trials = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', f'Joint gate {sum(t["gate"] for t in trials)}/{len(trials)}. '
                  f'Causal value {sum(t["causal_gate"] for t in trials)}/{len(trials)}.', '',
                  '| Lane | Joint | Query utility | Query Brier | Fault Brier | Calibration MSE | Cache powered |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            values = [r['arms'][k] for r in trials]
            lines.append(f'| {k} | ' + ' | '.join(f'{median(v[m] for v in values):.5f}'
                                                     for m in ('joint', 'utility', 'query_brier', 'fault_brier',
                                                               'calibration_error', 'cache_rate')) + ' |')
        lines.append('')
        for k in ('gain', 'oracle_room', 'flips', 'cross_loss'):
            lines.append(f'{k} {median(r[k] for r in trials):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (value, tape), expected in zip(pool.map(job, inputs()), raw['runs'], strict=True):
            archive = read(expected['archive'])
            if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, archive[k]) for k, v in tape.items()):
                raise ValueError('Live competitive routes or trained marginal benefits changed on replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed competitive power, both sensor pathways and the matched allocation bound')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zj_competing_witness_upkeep')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, row, str(directory)) for row in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
