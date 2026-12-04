"""Test an independently accessible early carrier snapshot as a judgment witness."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import run_p6zd_judgment_reliability as later
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


memory, ledger = later.memory, later.ledger
OUT = Path('p6ze_early_judgment_witness/discovery')
SOURCES = ('../docs/P6ZE_EARLY_JUDGMENT_WITNESS_PROTOCOL.md', 'run_p6ze_early_judgment_witness.py',
           'test_p6ze_early_judgment_witness.py', str(later.OUT / 'raw.json'), *later.SOURCES)
MODES = ('LATE', 'CACHE', 'ACQUIRED', 'EARLY_FULL')
ARMS = (*MODES, 'SWAPPED')
WIDTH = 24


def capture(seed, offset, cfg, grouped, detectors, cutoff, shifted, donor):
    """Capture the state passed into the base carrier without changing its inputs."""
    streaming = memory.streaming
    base = streaming.Carrier
    early = np.full((streaming.CFG.n_envs, WIDTH), np.nan, dtype=np.float32)
    seen = np.zeros(len(early), dtype=np.int8)

    class Capture(base):
        def observe(self, ids, slots, samples):
            rows = ids[slots == 5]
            early[rows] = self.h[rows].detach().numpy()
            seen[rows] += 1
            return super().observe(ids, slots, samples)

    with patch.object(streaming, 'Carrier', Capture):
        actual, valid = memory.batch(seed, offset, cfg, grouped, detectors, cutoff, shifted, 'STAY', donor)
    if not valid or not np.all(seen == 1) or not np.isfinite(early).all():
        raise ValueError('The live early state was not sampled exactly once')
    return actual, early


@torch.no_grad()
def preview(tape, cfg):
    args, _, p, _, _, _ = cfg
    model = args[1]
    current = torch.from_numpy(tape['current'])
    error = torch.from_numpy(tape['raw'] - tape['calibration']) - current @ p
    new = current + error @ p.T
    answers = model(new, new.new_zeros((len(new), 2)))[0].sigmoid()
    return answers[np.arange(len(new)), tape['query']].numpy()


def concatenate(parts):
    return {key: np.concatenate([piece[key] for piece in parts]) for key in parts[0]}


def collect_training(seed, cfg, grouped, detectors, cutoff):
    traces, observations = [], []
    for offset in range(4800, 4812):
        healthy, okay = memory.batch(seed, offset, cfg, grouped, detectors, cutoff, False, 'HEALTHY')
        if not okay:
            raise ValueError('The healthy development comparator failed work validation')
        tape, early = capture(seed, offset, cfg, grouped, detectors, cutoff, False, healthy['current'])
        traces.append(tape)
        observations.append(early)
    stay = concatenate(traces)
    return stay, stay | {'answer': preview(stay, cfg)}, np.concatenate(observations)


def collect_evaluation(seed, stay, paid, healthy, cfg, grouped, detectors, cutoff, shifted):
    state = np.empty((len(stay['batch']), WIDTH), dtype=np.float32)
    for offset in np.unique(stay['batch']):
        rows = np.flatnonzero(stay['batch'] == offset)
        donor = healthy['current'][healthy['batch'] == offset]
        tape, state[rows] = capture(seed, int(offset), cfg, grouped, detectors, cutoff, shifted, donor)
        if not all(np.array_equal(tape[k], stay[k][rows]) for k in tape):
            raise ValueError('Audited early capture altered the original live outcomes')
    if not np.allclose(preview(stay, cfg), paid['answer'], rtol=0., atol=1e-6):
        raise ValueError('Frozen preview disagrees with actual paid answer')
    return state


def features(stay, paid, early):
    _, fault, group, errors = later.data(stay, paid, decoded=True)
    x = np.column_stack((early, stay['query'])).astype(np.float32)
    z = later.design(later.context(fault, group)).astype(np.float32)
    return torch.from_numpy(x), torch.from_numpy(z), torch.from_numpy(errors.astype(np.float32))


class Encoder(nn.Sequential):
    def __init__(self, width):
        super().__init__(nn.Linear(width, 16), nn.Tanh(), nn.Linear(16, 1))


class Witness(nn.Module):
    def __init__(self, mode, early, late):
        super().__init__()
        self.mode = mode
        self.encoder = Encoder(early.shape[1]) if mode in ('CACHE', 'ACQUIRED') else None
        width = early.shape[1] if mode == 'EARLY_FULL' else 1
        self.reader = nn.Linear(late.shape[1] + width, 2)
        for key, values in (('early', early), ('late', late)):
            self.register_buffer(f'{key}_mean', values.mean(0))
            self.register_buffer(f'{key}_std', values.std(0, unbiased=False).clamp_min(.025))

    def encode(self, x):
        z = (x - self.early_mean) / self.early_std
        return self.encoder(z)

    def read(self, features, code):
        z = (features - self.late_mean) / self.late_std
        return self.reader(torch.cat((z, code), dim=1))

    def code(self, early):
        if self.mode == 'LATE':
            return early.new_zeros((len(early), 1))
        if self.mode == 'EARLY_FULL':
            return (early - self.early_mean) / self.early_std
        return .55 * self.encode(early).tanh()


def train(seed, data, target):
    early, late, errors = data
    label = torch.from_numpy(target.astype(np.float32))[:, None]
    models = {}
    for mode in MODES:
        torch.manual_seed(seed + 85520)
        rng = torch.Generator().manual_seed(seed + 85521)
        model = Witness(mode, early, late)
        if mode == 'CACHE':
            optimizer = torch.optim.AdamW(model.encoder.parameters(), lr=.008, weight_decay=.002)
            for _ in range(200):
                optimizer.zero_grad()
                F.binary_cross_entropy_with_logits(model.encode(early), label).backward()
                optimizer.step()
            model.encoder.requires_grad_(False)
        with torch.no_grad():
            model.reader.bias.copy_(torch.logit(errors.mean(0).clamp(.001, .999)))
            model.reader.weight.zero_()
        optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=.008, weight_decay=.002)
        stored = model.code(early).detach() if mode != 'ACQUIRED' else None
        for _ in range(240):
            optimizer.zero_grad()
            if mode == 'ACQUIRED':
                code = model.encode(early)
                signal = .55 * code.tanh()
            else:
                signal = stored
            if mode in ('CACHE', 'ACQUIRED'):
                signal = signal + .04 * torch.randn(signal.shape, generator=rng)
            loss = F.binary_cross_entropy_with_logits(model.read(late, signal), errors)
            loss = loss + .005 * model.reader.weight.square().sum()
            if mode == 'ACQUIRED':
                loss = loss + .20 * F.binary_cross_entropy_with_logits(code, label)
            loss.backward()
            optimizer.step()
        models[mode] = model.eval()
    return models


def decision_metrics(risk, errors, batch):
    policy = np.column_stack([later.choose(risk, *s) for s in later.SITUATIONS])
    return_values = [later.utility(a, errors, *s).mean() for a, s in zip(policy.T, later.SITUATIONS, strict=True)]
    chosen = []
    for b in np.unique(batch):
        rows = np.flatnonzero(batch == b)
        chosen.extend(rows[np.argsort(risk[rows, 0], kind='stable')[:3 * len(rows) // 4]])
    summary = {'brier': float(np.square(risk - errors).mean()), 'error_75': float(errors[chosen, 0].mean()),
               'utility': np.asarray(return_values).reshape(2, 2).mean(axis=1).tolist()}
    return summary, policy


@torch.no_grad()
def evaluate(seed, stay, paid, state, models, shifted):
    early, late, errors = features(stay, paid, state)
    block = 2 * stay['query'] + stay['remeasured']
    partner = ledger.uncertainty.swap(seed, stay['batch'], block)
    if not np.array_equal(block[partner], block) or not np.array_equal(stay['batch'][partner], stay['batch']):
        raise ValueError('Early scalar changed its intended intervention strata')
    rng = torch.Generator().manual_seed(seed + 85525 + shifted)
    noise = .04 * torch.randn((len(early), 1), generator=rng)
    signals = {key: model.code(early) for key, model in models.items()}
    signals['SWAPPED'] = signals['ACQUIRED'][partner]
    summary, archive = {}, {'partner': partner, 'earlier_state': state, 'errors': errors.numpy()}
    for name, signal in signals.items():
        model = models['ACQUIRED'] if name == 'SWAPPED' else models[name]
        measured = signal + noise if name in ('CACHE', 'ACQUIRED', 'SWAPPED') else signal
        risk = model.read(late, measured).sigmoid().numpy()
        summary[name], policy = decision_metrics(risk, errors.numpy().astype(bool), stay['batch'])
        archive.update({f'{name}_signal': signal.numpy(), f'{name}_risk': risk, f'{name}_choice': policy})
    ac = summary['ACQUIRED']
    information = summary['LATE']['brier'] - ac['brier']
    cache = summary['CACHE']['brier'] - ac['brier']
    swap = summary['SWAPPED']['brier'] - ac['brier']
    rivals = [summary[k] for k in ('LATE', 'CACHE')]
    error_gain = min(r['error_75'] - ac['error_75'] for r in rivals)
    utility_gain = np.min(np.asarray([r['utility'] for r in rivals]) * -1. + ac['utility'], axis=0).tolist()
    return {'arms': summary, 'information_gain': information, 'cache_gain': cache, 'swap_harm': swap,
            'information_gate': bool(information >= .0005 and swap >= .0004), 'cache_gate': bool(cache >= .0005),
            'value_gate': bool(error_gain >= .002 and min(utility_gain) >= .001),
            'error_gain': error_gain, 'utility_gain': utility_gain,
            'swap_flip': float(np.mean(archive['ACQUIRED_choice'] != archive['SWAPPED_choice']))}, archive


def inputs():
    archive = later.inputs()
    sources = memory.source_rows()
    return [(source, held) for source, (_, held) in zip(sources, archive, strict=True)]


def job(row, directory=None):
    torch.set_num_threads(1)
    source, held = row
    seed = held['seed']
    cfg, grouped, detectors, cutoff, lineage = ledger.references(source)
    if seed != source[0]['seed'] or lineage != held['lineage']:
        raise ValueError('The witness lineage differs from its live carrier')
    stay, paid, early = collect_training(seed, cfg, grouped, detectors, cutoff)
    models = train(seed, features(stay, paid, early), stay['target'])
    output = {}
    files = ledger.online.scheduled.live.live.continued
    archive = {f'{key}_{k}': v.detach().numpy() for key, model in models.items() for k, v in model.state_dict().items()}
    for label, shifted in (('MATCHED', False), ('SHIFTED', True)):
        stay, paid, healthy = [files.read_file(held['traces'][f'{label}_{a}']) for a in ('STAY', 'PAID', 'HEALTHY')]
        state = collect_evaluation(seed, stay, paid, healthy, cfg, grouped, detectors, cutoff, shifted)
        output[label], fresh = evaluate(seed, stay, paid, state, models, shifted)
        archive.update({f'{label}_{k}': v for k, v in fresh.items()})
    result = {'seed': seed, 'lineage': lineage, 'result': output}
    if directory is not None:
        result['archive'] = files.save_file(directory, seed, 'early', archive)
        print(f'{seed}: early evidence {output["MATCHED"]["information_gate"]} / {output["SHIFTED"]["information_gate"]}', flush=True)
    return result, archive


def report(runs):
    lines = ['# P6ze early judgment witness', '', f'Audited {len(runs)} substrates.', '']
    for label in ('MATCHED', 'SHIFTED'):
        rows = [r['result'][label] for r in runs]
        lines.extend((f'## {label}', '', '| Reader | Brier | Error at fixed coverage | Utility |', '| --- | ---: | ---: | ---: |'))
        for k in ARMS:
            values = [r['arms'][k] for r in rows]
            lines.append(f'| {k} | {median(v["brier"] for v in values):.5f} | {median(v["error_75"] for v in values):.3%} '
                         f'| {median(np.mean(v["utility"]) for v in values):.5f} |')
        lines.append('')
        for k in ('information_gate', 'cache_gate', 'value_gate'):
            lines.append(f'{k} {sum(r[k] for r in rows)}/{len(rows)}.')
        for k in ('information_gain', 'cache_gain', 'swap_harm', 'error_gain', 'swap_flip'):
            lines.append(f'{k} {median(r[k] for r in rows):+.5f}.')
        lines.append(f'utility_gain ' + ' / '.join(f'{median(r["utility_gain"][i] for r in rows):+.5f}' for i in range(2)) + '.')
        lines.append('')
    return '\n'.join(lines)


def verify():
    raw = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (raw['sources'] | raw['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    read = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        for (value, arrays), expected in zip(pool.map(job, inputs()), raw['runs'], strict=True):
            saved = read(expected['archive'])
            if value != {k: v for k, v in expected.items() if k != 'archive'} or not all(
                    np.array_equal(v, saved[k]) for k, v in arrays.items()):
                raise ValueError('Exact replay of early states or learned witnesses differs')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(raw['runs']):
        raise ValueError('Report differs')
    print('Replayed live early states, witness training and fixed-evidence interventions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p6ze_early_judgment_witness')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    directory = OUT / 'artifacts'
    directory.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(job, row, str(directory)) for row in inputs()]
        runs = [future.result()[0] for future in jobs]
    raw = {'runs': runs, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(runs).encode())
    print(report(runs))


if __name__ == '__main__':
    main()
