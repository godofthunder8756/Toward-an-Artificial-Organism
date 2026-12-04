"""Transfer the recovered early judgment signal to a live, paid carrier direction."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_judgment_witness as live
import run_p6zg_judgment_reference as reference
from tools.provenance import record
from trackc_swap.monitor_forecast import SEEDS, sha


coherent, memory, ledger = live.coherent, live.memory, live.ledger
OUT = Path('p6zh_live_coherent_witness/discovery')
SOURCES = ('../docs/P6ZH_LIVE_COHERENT_WITNESS_PROTOCOL.md', 'run_p6zh_live_coherent_witness.py',
           'test_p6zh_live_coherent_witness.py', 'live_judgment_witness.py', str(reference.OUT / 'raw.json'), *reference.SOURCES)


def execute(seed, cfg, grouped, detectors, threshold, rules, shifted):
    lanes = {a: [] for a in live.LANES}
    for offset in range(4840, 4844):
        healthy = None
        for key in lanes:
            tape = live.batch(seed, offset, cfg, grouped, detectors, threshold, rules, shifted, key, healthy)
            lanes[key].append(tape)
            if key == 'HEALTHY':
                healthy = tape['current']
    return {k: live.early.concatenate(pieces) for k, pieces in lanes.items()}


def validate(arms):
    stay, paid, active = (arms[k] for k in ('STAY', 'PAID', 'LIVE'))
    fixed = ('batch', 'query', 'setting', 'target', 'lesion', 'upkeep', 'decoded', 'reserved', 'remeasured',
             'first', 'installed', 'work', 'history_audit')
    for name in ('PAID', 'LIVE', 'HALT', 'LATE'):
        tape = arms[name]
        if not memory.recurrent.same(stay, tape, fixed):
            raise ValueError(f'Pre-repair discrete state changed in lane {name}')
        for k in ('current', 'calibration', 'raw', 'answers', 'fault_probability', 'written'):
            if not np.allclose(stay[k], tape[k], rtol=0., atol=5e-6):
                raise ValueError(f'Pre-repair evidence {k} changed in lane {name}')
        if not np.array_equal(stay['answers'] > .5, tape['answers'] > .5):
            raise ValueError(f'First-order decision changed in lane {name}')
    if stay['spent'].any() or not paid['spent'].all():
        raise ValueError('Live branches did not force their declared intervention')
    halt_hidden_error = 0.
    for name in ('LIVE', 'HALT', 'LATE'):
        lane = arms[name]
        for k in ('answer', 'choice', 'risk', 'clear', 'payoff', 'live_state'):
            branch = ledger.choose(stay[k], paid[k], lane['spent'])
            if name == 'HALT' and k == 'live_state':
                halt_hidden_error = float(np.abs(branch - lane[k]).max())
                okay = halt_hidden_error <= 1e-5
            elif k in ('answer', 'risk', 'live_state'):
                okay = np.allclose(branch, lane[k], rtol=0., atol=5e-6)
            else:
                okay = np.array_equal(branch, lane[k])
            if not okay:
                raise ValueError(f'Actual physical route {name} failed downstream outcome check for {k}')
    if not np.array_equal(active['selected'], active['latch_action']):
        raise ValueError('The ideal latch changed a live active choice')
    return halt_hidden_error


def assess(arms):
    halt_hidden_error = validate(arms)
    active, late, halt = (arms[k] for k in ('LIVE', 'LATE', 'HALT'))
    errors = (active['answers'] > .5) != active['target'][:, None]
    costs, safe = live.SETTINGS[active['setting']].T
    reward = np.column_stack((~errors[:, 0], (~errors[:, 1]) - costs, safe))
    row = np.arange(len(errors))
    choices = {k: arms[k]['selected'] for k in ('LIVE', 'LATE', 'HALT', 'STAY', 'PAID')}
    choices.update({'LATCH': active['latch_action'], 'INVERTED': active['inverted_action']})
    risks = {'LIVE': active['risk_live'], 'LATE': late['risk_late'], 'HALT': halt['risk_live'],
             'LATCH': active['risk_latch'], 'INVERTED': active['risk_inverted']}
    summaries = {k: {'utility': float(reward[row, pick].mean()), 'repair': float(np.mean(pick == 1)),
                     'defer': float(np.mean(pick == 2))} for k, pick in choices.items()}
    for k, risk in risks.items():
        summaries[k]['brier'] = float(np.square(risk - errors).mean())
    for k in ('LIVE', 'LATE', 'HALT', 'STAY', 'PAID'):
        summaries[k]['world_payoff'] = float(arms[k]['payoff'].sum(axis=1).mean())
    retained = float(np.abs(active['held'] - active['written']).max())
    halt_residual = float(np.abs(halt['held'] - memory.DECAY * halt['written']).max())
    if retained > .00001 or halt_residual > .00001:
        raise ValueError('The physical cache power cut violates its calibrated decay law')
    qc = choices['LIVE'] != choices['LATE']
    upkeep = (choices['LIVE'] == 1) != (choices['LATE'] == 1)
    gain = summaries['LIVE']['utility'] - summaries['LATE']['utility']
    brier = summaries['LATE']['brier'] - summaries['LIVE']['brier']
    data = {'arms': summaries, 'active_max_error': retained, 'halt_max_error': halt_residual,
            'halt_hidden_error': halt_hidden_error,
            'utility_gain': gain, 'brier_gain': brier, 'use_gate': bool(qc.mean() >= .01 and upkeep.mean() >= .004),
            'value_gate': bool(gain >= .001 and brier >= .002), 'choice_change': float(qc.mean()), 'repair_change': float(upkeep.mean()),
            'halt_choice_change': float(np.mean(choices['LIVE'] != choices['HALT'])),
            'inversion_choice_change': float(np.mean(choices['LIVE'] != choices['INVERTED']))}
    return data, {f'{a}_{k}': v for a, tape in arms.items() if a != 'HEALTHY' for k, v in tape.items()}


def inputs():
    captures = json.loads((coherent.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    if tuple(r['seed'] for r in captures) != SEEDS:
        raise ValueError('Missing frozen judgment fits')
    return list(zip(memory.source_rows(), captures, strict=True))


def job(row, directory=None):
    torch.set_num_threads(1)
    source, old = row
    seed = old['seed']
    cfg, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != source[0]['seed'] or lineage != old['lineage']:
        raise ValueError('Archived coherent reader lineage differs')
    files = ledger.online.scheduled.live.live.continued
    rules = live.policy_fit(files.read_file(old['archive']))
    summary, traces = {}, {}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        arms = execute(seed, cfg, grouped, detectors, cutoff, rules, shifted)
        summary[label], record = assess(arms)
        traces.update({f'{label}_{k}': v for k, v in record.items()})
    out = {'seed': seed, 'lineage': lineage, 'result': summary}
    if directory is not None:
        out['archive'] = files.save_file(directory, seed, 'live_witness', traces)
        print(f'{seed}: live regulation {summary["MATCHED"]["use_gate"]} / {summary["SHIFTED"]["use_gate"]}', flush=True)
    return out, traces


def report(rows):
    lines = ['# P6zh live coherent witness', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        trials = [r['result'][label] for r in rows]
        use = sum(r['use_gate'] for r in trials)
        val = sum(r['value_gate'] for r in trials)
        lines += [f'## {label}', '', f'Regulating use {use}/{len(trials)}. Live value {val}/{len(trials)}.', '',
                  '| Lane | Brier | Utility | Repair | Defer | Original world payoff |', '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in ('LIVE', 'LATE', 'HALT', 'LATCH', 'INVERTED', 'STAY', 'PAID'):
            values = [r['arms'][k] for r in trials]
            columns = [f'{median(v[m] for v in values):.5f}' if m in values[0] else '—'
                       for m in ('brier', 'utility', 'repair', 'defer', 'world_payoff')]
            lines.append(f'| {k} | ' + ' | '.join(columns) + ' |')
        lines.append('')
        for k in ('utility_gain', 'brier_gain', 'choice_change', 'repair_change', 'halt_choice_change', 'inversion_choice_change'):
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
            saved = read(expected['archive'])
            if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, saved[k]) for k, v in tape.items()):
                raise ValueError('The streaming repair intervention does not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed paid witness retention, equal-evidence interventions and actual live actions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zh_live_coherent_witness')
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
