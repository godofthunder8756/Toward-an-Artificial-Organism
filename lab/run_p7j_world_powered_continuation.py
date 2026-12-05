"""Feed a live world outlet's earned charge into the next physical persistence period."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch
from torch.nn.functional import normalize

import run_p7h_live_delayed_world_relay as relay
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


OUT = Path('p7j_world_powered_continuation/discovery')
SOURCES = ('../docs/P7J_WORLD_POWERED_CONTINUATION_PROTOCOL.md', 'run_p7j_world_powered_continuation.py', *relay.SOURCES)
LANES = ('LOOP', 'PREWRITE', 'RESTORED', 'YOKED', 'DRAINED')
KEEP = ('base_state', 'final_state', 'received', 'spent', 'battery', 'projection', 'readback', 'final_action',
        'final_accounts', 'final_threshold', 'world', 'earlier_action', 'earlier_accounts', 'earlier_report',
        'earlier_upkeep', 'internal', 'row', 'offset')


def contact(args):
    seed, cfg, *_ = args
    power = relay.relay.power
    axes = power.physical.parent.witness_axes(seed, cfg[1])
    rotation = torch.column_stack((axes, *power.split_axes(axes, seed)))
    generator = torch.Generator().manual_seed(seed + 85939)
    direction = torch.randn(axes.shape[0], generator=generator)
    return normalize(direction - rotation @ (rotation.T @ direction), dim=0)


class Battery:
    def __init__(self, charge):
        self.balance = charge.copy()
        self.spent = np.zeros_like(charge)

    def energize(self):
        powered = self.balance > 0
        self.balance[powered] -= 1
        self.spent[powered] += 1
        return powered


class Continuation:
    def __init__(self, world, threshold, noise):
        self.world, self.threshold, self.noise = world, threshold, noise
        self.accounts = np.zeros((len(world), 2), dtype=np.int8)
        self.time = 0

    def tick(self, state, axis, attenuation):
        self.time += 1
        current = state @ axis
        state += ((attenuation - 1.) * current)[:, None] * axis
        return (state @ axis).numpy()

    def read(self, stored, gain):
        if self.time != 2:
            raise ValueError('The continued consumer did not wait for both wear windows')
        self.time += 1
        return (stored + self.noise) / gain

    def dispatch(self, command):
        if self.time != 3:
            raise ValueError('The continued relay ran twice or without its read')
        self.time += 1
        matches = command == (self.world > self.threshold)
        self.accounts[np.flatnonzero(matches), command[matches]] += 1


@torch.no_grad()
def advance(tape, use, charge, axis, threshold, noise, offset):
    original = tape['live_state'][use]
    state = torch.from_numpy(original.copy())
    battery = Battery(charge)
    environment = Continuation(tape['relay_target'][use], threshold, noise)
    paid = battery.energize()
    step = relay.relay.STEP
    attenuation = np.where(paid, np.float32(1.), np.float32(step))
    before = (state @ axis).numpy()
    projection = [before]
    projection.extend(environment.tick(state, axis, torch.from_numpy(attenuation)) for _ in range(2))
    compensated = environment.read(projection[2], np.float32(step**2) * attenuation**2)
    command = (compensated > threshold).astype(np.int8)
    environment.dispatch(command)
    if (not np.array_equal(battery.spent, charge) or np.any(battery.balance)
            or not np.allclose(before / step**2, tape['relay_held'][use], rtol=0., atol=5e-6)
            or not np.allclose(projection[1], before * attenuation, rtol=0., atol=5e-6)
            or not np.allclose(projection[2], before * attenuation**2, rtol=0., atol=5e-6)
            or not np.allclose(state - torch.from_numpy(original),
                               (torch.from_numpy(projection[2] - before)[:, None] * axis), rtol=0., atol=5e-6)):
        raise ValueError('The spend failed to protect only the actual maintained coordinate')
    return {'base_state': original, 'final_state': state.numpy(), 'received': charge, 'spent': battery.spent,
            'battery': battery.balance, 'projection': np.column_stack(projection), 'readback': compensated,
            'final_action': command, 'final_accounts': environment.accounts, 'final_threshold': threshold,
            'world': environment.world, 'earlier_action': tape['relay_action'][use],
            'earlier_accounts': tape['relay_accounts'][use], 'earlier_report': tape['risk'][use] < relay.relay.power.GATE,
            'earlier_upkeep': tape['spent_upkeep'][use], 'internal': tape['internal'][use],
            'row': np.flatnonzero(use), 'offset': np.full(use.sum(), offset)}


def collect(args, shifted, offsets, variance, threshold, correction):
    seed = args[0]
    axis = contact(args)
    lanes = {k: [] for k in LANES}
    for off in offsets:
        episodes = relay.collect(args, shifted, (off,), variance, threshold, correction, ('RETAINED', 'PREWRITE'))
        for i, (retained, prewrite) in enumerate(zip(*episodes.values(), strict=True)):
            use = relay.prior.eligible(retained)
            if (not relay.live.recurrent.same(retained, prewrite, (*relay.BEHAVIOR, 'live_state', 'relay_reads', 'relay_target'))
                    or not relay.close(retained, prewrite, ('risk', 'relay_held'), 0.)):
                raise ValueError('The first read substitution changed upstream state or report')
            size = len(use)
            rng = np.random.default_rng(np.random.SeedSequence([seed, off, 86017]))
            cutoff = rng.uniform(-.45, .45, size).astype(np.float32)[use]
            noise = (rng.standard_normal(size).astype(np.float32) * (.17 if shifted else .12) * relay.relay.STEP**2)[use]
            own = retained['relay_accounts'][use].sum(1, dtype=np.int8)
            alternate = prewrite['relay_accounts'][use].sum(1, dtype=np.int8)
            yoke = np.random.default_rng(np.random.SeedSequence([seed, off, 86029, i]))
            order = yoke.permutation(len(own))
            reassigned = np.empty_like(own)
            reassigned[order] = own[np.roll(order, 1)]
            paired = {'LOOP': (retained, own), 'PREWRITE': (prewrite, alternate), 'RESTORED': (prewrite, own),
                      'YOKED': (retained, reassigned), 'DRAINED': (retained, np.zeros_like(own))}
            for k, (tape, charge) in paired.items():
                lanes[k].append(advance(tape, use, charge, axis, cutoff, noise, off))
    return {k: relay.live.early.concatenate(tapes) for k, tapes in lanes.items()}


def assess(lanes):
    own, pre, rescued, yoked, drained = (lanes[k] for k in LANES)
    stable = ('row', 'offset', 'internal', 'base_state', 'earlier_report', 'earlier_upkeep', 'final_threshold', 'world')
    forward = ('received', 'spent', 'battery', 'projection', 'readback', 'final_state', 'final_action', 'final_accounts')
    if (not all(relay.live.recurrent.same(own, tape, stable) for tape in lanes.values())
            or not relay.live.recurrent.same(own, rescued, forward)
            or not relay.live.recurrent.same(pre, rescued, ('earlier_action', 'earlier_accounts'))
            or not all(np.array_equal(t['earlier_accounts'].sum(1), t['received']) for t in (own, pre))
            or drained['received'].any()):
        raise ValueError('The charge intervention or its rescue changed an independent path')
    for offset in np.unique(own['offset']):
        for internal in (False, True):
            use = (own['offset'] == offset) & (own['internal'] == internal)
            if own['received'][use].sum() != yoked['received'][use].sum():
                raise ValueError('The yoked arm changed its total available charge')

    arms = {}
    for k, tape in lanes.items():
        final = tape['final_accounts'].sum(1)
        arms[k] = {'first': float(tape['earlier_accounts'].sum(1).mean()), 'second': float(final.mean()),
                   'external': float(final[~tape['internal']].mean()), 'internal': float(final[tape['internal']].mean()),
                   'spend': float(tape['spent'].mean()), 'read_mse': float(np.square(tape['readback'] - tape['world']).mean()),
                   'paid': int(final.sum())}
    first_flip = (own['earlier_action'] != pre['earlier_action'])
    spend_flip = (own['spent'] != pre['spent'])
    final_flip = (own['final_action'] != pre['final_action'])
    if np.any(spend_flip & ~first_flip) or np.any(final_flip & ~spend_flip):
        raise ValueError('An action effect bypassed the actual energy edge')
    moved, acted = float(spend_flip.mean()), float(final_flip.mean())
    gain = arms['LOOP']['second'] - arms['DRAINED']['second']
    return {'arms': arms, 'opportunities': len(first_flip), 'dispatch_flip': float(first_flip.mean()),
            'spend_flip': moved, 'final_flip': acted, 'value_gain': gain,
            'yoke_gain': arms['LOOP']['second'] - arms['YOKED']['second'],
            'path_gate': moved >= .02 and acted >= .005, 'value_gate': round(gain, 12) >= .01}


def job(bundle, policy, fitted, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, policy, fitted)
    seed = args[0]
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in relay.LAWS:
        lanes = collect(args, shifted, range(5200, 5204), variance, threshold, correction)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{f}': tape[f] for k, tape in lanes.items() for f in KEEP})
    if directory is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(directory, seed, 'continuation', arrays)
        print(f'{seed}: world-funded recurrent maintenance and held queries complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7j world-powered continuation', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in ('path_gate', 'value_gate')), '',
                  '| Arm | First | Second | External | Internal | Spent power | Read MSE | Second tokens |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('first', 'second', 'external', 'internal', 'spend', 'read_mse')
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            cells.append(str(sum(r['arms'][k]['paid'] for r in results)))
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('dispatch_flip', 'spend_flip', 'final_flip', 'value_gain', 'yoke_gain')),
                  f'Opportunities {sum(r["opportunities"] for r in results)}.', '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    load = relay.ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data) for data in relay.inputs()]
        for future, item in zip(futures, saved['runs'], strict=True):
            actual, arrays = future.result()
            archived = load(item['archive'])
            if (actual != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                    or not all(np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items())):
                raise ValueError('The returned energy, physical maintenance or actual continuation did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed the world-paid protection, charge rescue and all second-world actions')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7j_world_powered_continuation')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    destination = OUT / 'artifacts'
    destination.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(destination)) for data in relay.inputs()]
        rows = [future.result()[0] for future in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
