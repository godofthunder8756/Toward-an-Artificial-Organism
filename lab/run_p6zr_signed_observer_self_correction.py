"""Use the confirmed physical state to amend the observer's own calibration."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_signed_observer_amendment as physical
import run_p6zq_physical_postwrite_model as model
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


feedback, ledger, live = model.feedback, model.ledger, model.live
OUT = Path('p6zr_signed_observer_self_correction/discovery')
SOURCES = ('../docs/P6ZR_SIGNED_OBSERVER_SELF_CORRECTION_PROTOCOL.md', 'run_p6zr_signed_observer_self_correction.py',
           'test_p6zr_signed_observer_self_correction.py', 'live_signed_observer_amendment.py', str(model.OUT / 'raw.json'),
           *model.SOURCES)
SOURCES_USED = ('SELF_MODEL', 'DIRECT', 'PLANNED')
LANES = (*SOURCES_USED, 'NONE', 'REFLECTED')
COMPARE = ('DIRECT', 'PLANNED', 'NONE')
KEEP = ('batch', 'target', 'answers', 'query', 'setting', 'selected', 'payoff', 'component', 'precision', 'offered',
        'mid_write', 'amendment', 'command', 'confirmation', 'mid_after', 'prior', 'pulse', 'true', 'calibration',
        'fault_probability', 'lesion', 'remeasured', 'first_cache', 'reserve', 'held_state', 'first_drop', 'drop',
        'cue_read', 'first_realized', 'active_contacts')


def proposed(data, variances, method):
    theta = model.estimate_offset(data, variances)
    command = data['command']
    real = data['confirmation']
    if method == 'PLANNED':
        inferred = command
    elif method == 'DIRECT':
        inferred = real
    else:
        sensor = 2. * command - real if method == 'REFLECTED' else real
        inferred, _ = model.estimated_state(command, sensor, np.ones(len(command), bool))
    discrepancy = theta - inferred
    increment = discrepancy.clip(-physical.MAX_INCREMENT, physical.MAX_INCREMENT)
    return increment, discrepancy**2 - (discrepancy - increment)**2


def candidate(variances, method, threshold):
    def action(data):
        delta, benefit = proposed(data, variances, method)
        return np.where(benefit >= threshold, delta, 0.)

    return action


def plans(variances, thresholds=None):
    def skip(data):
        return 0.

    modes = {'NONE': skip}
    if thresholds is None:
        return modes | {f'ALL_{k}': candidate(variances, k, -np.inf) for k in SOURCES_USED}
    trained = {k: candidate(variances, k, thresholds[k]) for k in SOURCES_USED}
    trained['REFLECTED'] = candidate(variances, 'REFLECTED', thresholds['SELF_MODEL'])
    forced = {f'ALL_{k}': candidate(variances, k, -np.inf) for k in (*SOURCES_USED, 'REFLECTED')}
    return modes | trained | forced


def collect(seed, cfg, grouped, detectors, cutoff, reads, shifted, offsets, policies):
    lanes = {key: [] for key in policies}
    for off in offsets:
        args = (seed, off, cfg, grouped, detectors, cutoff, reads, shifted)
        healthy = physical.batch(*args, None)
        for k, action in policies.items():
            lanes[k].append(physical.batch(*args, action, healthy['current']))
    return {k: live.early.concatenate(group) for k, group in lanes.items()}


def score(tape):
    utility, fault, joint = feedback.parent.values(tape)
    cost = physical.PRICE * (tape['amendment'] != 0.)
    return utility - cost, fault, joint - cost


def eligible(tape):
    return tape['mid_write'] & ~tape['remeasured']


def train(dev, variances):
    base = dev['NONE']
    use = eligible(base)
    sample = feedback.timed.subset(base, use)
    outcome = score(base)[2]
    threshold = {}
    for k in SOURCES_USED:
        _, value = proposed(sample, variances, k)
        difference = (score(dev[f'ALL_{k}'])[2] - outcome)[use]
        threshold[k] = -feedback.before.choose_threshold(-value, difference)
    return threshold


def check(lanes):
    base = lanes['NONE']
    common = ('batch', 'query', 'target', 'setting', 'precision', 'component', 'offered', 'mid_write', 'work',
              'active_contacts', 'reserve', 'remeasured', 'first_drop', 'drop', 'confirmation', 'command',
              'first_realized', 'history_audit', 'installed', 'lesion', 'prior')
    for key, tape in lanes.items():
        if not live.recurrent.same(base, tape, common) or not np.all(tape['active_contacts'] == 5):
            raise ValueError(f'An amendment arm changed common pre-intervention observations: {key}')
        if key not in (*SOURCES_USED, 'REFLECTED'):
            continue
        result = tape['amendment'] != 0.
        pair = lanes[f'ALL_{key}']
        for field in ('selected', 'spent', 'payoff', 'choice', 'clear'):
            if not np.array_equal(tape[field], ledger.choose(base[field], pair[field], result)):
                raise ValueError(f'Mixed signed amendment failed to reproduce {field} in {key}')
        for field in ('answers', 'calibration', 'mid_after', 'held_state', 'risk_live', 'fault_probability'):
            if not np.allclose(tape[field], ledger.choose(base[field], pair[field], result), atol=1e-5, rtol=0):
                raise ValueError(f'Mixed signed amendment failed to reproduce {field} in {key}')


def assess(lanes):
    check(lanes)
    out = {}
    for key, tape in lanes.items():
        utility, fault, joint = score(tape)
        indices = np.flatnonzero(eligible(tape))
        col = tape['component'][indices]
        error = tape['calibration'][indices, col] - tape['true'][indices, col]
        out[key] = {'joint': float(joint.mean()), 'query': float(utility.mean()), 'fault_brier': float(fault.mean()),
                    'eligible_mse': float(np.square(error).mean()), 'amend_rate': float(np.mean(tape['amendment'] != 0.)),
                    'world_payoff': float(tape['payoff'].sum(1).mean())}
    self = out['SELF_MODEL']
    gain = min(self['joint'] - out[k]['joint'] for k in COMPARE)
    harm = max(max(out[k]['query'] - self['query'], self['fault_brier'] - out[k]['fault_brier']) for k in COMPARE)
    mse_gain = min(1. - self['eligible_mse'] / out[k]['eligible_mse'] for k in ('PLANNED', 'NONE'))
    a, b = (lanes[k] for k in ('SELF_MODEL', 'REFLECTED'))
    rows = np.flatnonzero(eligible(a))
    col = a['component'][rows]
    change = np.abs(a['amendment'][rows] - b['amendment'][rows]) >= .01
    final_change = np.abs(a['calibration'][rows, col] - b['calibration'][rows, col]) >= .01
    possible = np.column_stack([score(lanes[k])[2] for k in ('NONE', *(f'ALL_{k}' for k in SOURCES_USED))])
    ceiling = possible.max(axis=1).mean()
    return {'arms': out, 'gain': gain, 'mse_gain': mse_gain, 'value_gate': bool(gain >= .001 and harm <= .002),
            'calibration_gate': bool(mse_gain >= .15), 'signed_changes': float(np.mean(change)),
            'final_changes': float(np.mean(final_change)), 'reflect_loss': self['joint'] - out['REFLECTED']['joint'],
            'oracle_room': float(ceiling - max(out[k]['joint'] for k in COMPARE))}


def inputs():
    rows = model.inputs()
    return list(zip(feedback.before.inputs(), rows, strict=True))


def job(bundle, directory=None):
    torch.set_num_threads(1)
    ((source, old), witness), prior = bundle
    seed = old['seed']
    cfg, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != witness['seed'] or seed != prior['seed'] or lineage != old['lineage'] or lineage != prior['lineage']:
        raise ValueError('Amendment calibration does not match the inherited readers')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(old['archive']))
    values = files.read_file(prior['archive'])
    variance = model.estimate_prior_variance(model.lane(values, 'MATCHED', '00'))
    dev = collect(seed, cfg, grouped, detectors, cutoff, reads, False, range(4940, 4946), plans(variance))
    check(dev)
    thresholds = train(dev, variance)
    audit = {'prior_variance': variance}
    outcomes = {}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        lanes = collect(seed, cfg, grouped, detectors, cutoff, reads, shifted, range(4950, 4954), plans(variance, thresholds))
        outcomes[label] = assess(lanes)
        audit.update({f'{label}_{k}_{name}': tape[name] for k, tape in lanes.items() for name in KEEP})
    row = {'seed': seed, 'lineage': lineage, 'thresholds': thresholds, 'result': outcomes}
    if directory is not None:
        row['archive'] = files.save_file(directory, seed, 'amended', audit)
        print(f'{seed}: signed calibration {outcomes["MATCHED"]["calibration_gate"]} / {outcomes["SHIFTED"]["calibration_gate"]}', flush=True)
    return row, audit


def report(rows):
    lines = ['# P6zr signed observer self-correction', '', f'Audited {len(rows)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        data = [r['result'][label] for r in rows]
        lines += [f'## {label}', '', *(f'{k} {sum(r[k] for r in data)}/{len(data)}.' for k in ('calibration_gate', 'value_gate')),
                  '', '| Lane | Joint | Query utility | Fault Brier | Eligible calibration MSE | Amendment rate |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            arms = [r['arms'][k] for r in data]
            metrics = ('joint', 'query', 'fault_brier', 'eligible_mse', 'amend_rate')
            lines.append(f'| {k} | ' + ' | '.join(f'{median(r[m] for r in arms):.5f}' for m in metrics) + ' |')
        lines.append('')
        for k in ('gain', 'mse_gain', 'signed_changes', 'final_changes', 'reflect_loss', 'oracle_room'):
            lines.append(f'{k} {median(r[k] for r in data):+.5f}.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (result, trace), expected in zip(pool.map(job, inputs()), raw['runs'], strict=True):
            archive = read(expected['archive'])
            if result != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, archive[k], equal_nan=True) for k, v in trace.items()):
                raise ValueError('Signed self-correction or downstream actions changed on replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed signed physical self-correction and the actual responses to it')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6zr_signed_observer_self_correction')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    folder = OUT / 'artifacts'
    folder.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, args, str(folder)) for args in inputs()]
        rows = [future.result()[0] for future in jobs]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
