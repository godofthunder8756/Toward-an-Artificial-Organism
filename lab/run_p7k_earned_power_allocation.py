"""Learn to spend one earned power token on one of two actual recurrent contacts."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p7j_world_powered_continuation as loop
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


relay = loop.relay
OUT = Path('p7k_earned_power_allocation/discovery')
SOURCES = ('../docs/P7K_EARNED_POWER_ALLOCATION_PROTOCOL.md', 'run_p7k_earned_power_allocation.py', *loop.SOURCES)
ENDPOINTS = ('BODY', 'WORLD')
LANES = (*ENDPOINTS, 'FIXED', 'THREAT', 'PRIORITY', 'PUBLIC', 'SELF', 'INVERTED')
OUTCOMES = ('selected', 'protected', 'held', 'final_state', 'adc', 'decisions', 'earned', 'weighted')
CONTEXT = ('row', 'offset', 'internal', 'charge', 'threat', 'priority', 'accept', 'prior_upkeep', 'initial_state',
           'initial_projection', 'targets', 'thresholds', 'noise')


def cartridge(episode, args, offset, shifted, world_axis):
    seed, cfg, *_ = args
    use = relay.prior.eligible(episode)
    rows = np.flatnonzero(use)
    axes = relay.relay.power.physical.parent.witness_axes(seed, cfg[1])
    body_axis = axes[:, episode['component'][rows] + 2].T
    contacts = torch.stack((body_axis, world_axis.expand_as(body_axis)), dim=1)
    h = episode['live_state'][rows]
    projection = torch.einsum('nd,nkd->nk', torch.from_numpy(h), contacts).numpy()
    step = relay.relay.STEP
    scale = np.array([step, step**2], dtype=np.float32)
    measured = np.column_stack((episode['after_body'][rows], episode['relay_held'][rows]))
    if not np.allclose(projection / scale, measured, rtol=0., atol=5e-6):
        raise ValueError('The continuation did not inherit the corrected body and world values')
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86053]))
    size = len(use)
    threat, priority = rng.integers(0, 2, (2, size), dtype=np.int8)[:, rows]
    cutoff = rng.uniform(-.45, .45, (size, 2)).astype(np.float32)[rows]
    noise = rng.standard_normal((size, 2)).astype(np.float32)[rows] * (.17 if shifted else .12)
    targets = np.column_stack((episode['before_shock'][rows], episode['relay_target'][rows]))
    recorded = {'row': rows, 'offset': np.full(len(rows), offset), 'internal': episode['internal'][rows],
                'charge': episode['relay_accounts'][rows].sum(1, dtype=np.int8), 'threat': threat, 'priority': priority,
                'accept': episode['risk'][rows] < relay.relay.power.GATE, 'prior_upkeep': episode['spent_upkeep'][rows],
                'initial_state': h, 'initial_projection': projection, 'targets': targets, 'thresholds': cutoff, 'noise': noise}
    return recorded, contacts, scale


@torch.no_grad()
def operate(tape, contacts, scale, choose):
    wanted = choose(tape['threat'].copy(), tape['priority'].copy(), tape['accept'].copy())
    if wanted.shape != tape['charge'].shape or not np.all((wanted == 0) | (wanted == 1)):
        raise ValueError('The allocator must select a single powered contact')
    battery = loop.Battery(tape['charge'])
    granted = battery.energize()
    selected = np.where(granted, wanted, -1).astype(np.int8)
    bank = np.arange(2)
    protected = selected[:, None] == bank
    windows = 1 + (tape['threat'][:, None] == bank)
    attenuation = np.where(protected, 1., relay.relay.STEP**windows).astype(np.float32)
    base = torch.from_numpy(tape['initial_state'])
    projection = tape['initial_projection']
    adjustment = torch.from_numpy(projection * (attenuation - 1.))
    final = base + torch.einsum('nk,nkd->nd', adjustment, contacts)
    held = torch.einsum('nd,nkd->nk', final, contacts).numpy()
    adc = (held / scale + tape['noise']) / attenuation
    actions = adc > tape['thresholds']
    earned = actions == (tape['targets'] > tape['thresholds'])
    score = (earned * (1 + (tape['priority'][:, None] == bank))).sum(1)
    if (not np.array_equal(protected.sum(1), tape['charge']) or battery.balance.any()
            or not np.allclose(held, projection * attenuation, atol=5e-6, rtol=0.)):
        raise ValueError('The earned token did not fund exactly the selected physical direction')
    return tape | {'selected': selected, 'protected': protected, 'held': held, 'final_state': final.numpy(), 'adc': adc,
                   'decisions': actions, 'earned': earned, 'weighted': score}


def fitted(lanes):
    body, world = (lanes[k] for k in ENDPOINTS)
    funded = body['charge'] == 1
    gain = (body['weighted'] - world['weighted'])[funded]
    threat, priority, accept = (body[k][funded] for k in ('threat', 'priority', 'accept'))
    fixed = np.asarray(gain.mean())
    public = np.empty((2, 2))
    own = np.empty((2, 2, 2))
    for t in range(2):
        for p in range(2):
            group = (threat == t) & (priority == p)
            public[t, p] = (gain[group].sum() + 16 * fixed) / (group.sum() + 16)
            for bit in range(2):
                exposed = group & (accept == bit)
                own[t, p, bit] = (gain[exposed].sum() + 16 * public[t, p]) / (exposed.sum() + 16)
    return {'fixed': fixed, 'public': public, 'own': own}


def policies(weights=None):
    endpoints = {'BODY': lambda t, p, a: np.zeros_like(t), 'WORLD': lambda t, p, a: np.ones_like(t)}
    if weights is None:
        return endpoints

    def own(t, p, a):
        return weights['own'][t, p, a.astype(np.int8)] <= 0.

    return endpoints | {'FIXED': lambda t, p, a: np.full_like(t, weights['fixed'] <= 0.),
                        'THREAT': lambda t, p, a: t, 'PRIORITY': lambda t, p, a: p,
                        'PUBLIC': lambda t, p, a: weights['public'][t, p] <= 0., 'SELF': own,
                        'INVERTED': lambda t, p, a: own(t, p, ~a)}


def collect(args, shifted, offsets, variance, threshold, correction, routes):
    world_axis = loop.contact(args)
    lanes = {k: [] for k in routes}
    for offset in offsets:
        episodes = relay.collect(args, shifted, (offset,), variance, threshold, correction, ('RETAINED',))
        for episode in episodes['RETAINED']:
            trial, contacts, scale = cartridge(episode, args, offset, shifted, world_axis)
            for k, choose in routes.items():
                lanes[k].append(operate(trial, contacts, scale, choose))
    tapes = {k: relay.live.early.concatenate(parts) for k, parts in lanes.items()}
    body, world = (tapes[k] for k in ENDPOINTS)
    for k, tape in tapes.items():
        powered_world = tape['selected'] == 1
        if not relay.live.recurrent.same(body, tape, CONTEXT):
            raise ValueError(f'{k} changed the carrier or received power before allocation')
        for field in OUTCOMES:
            mask = powered_world[:, None] if body[field].ndim == 2 else powered_world
            expectation = np.where(mask, world[field], body[field])
            if not np.array_equal(tape[field], expectation):
                raise ValueError(f'{k} did not reproduce the forced outcome of its physical contact for {field}')
    return tapes


def assess(lanes):
    funded = lanes['BODY']['charge'] == 1
    arms = {}
    for k, tape in lanes.items():
        body, world = tape['earned'][funded].mean(0)
        arms[k] = {'weighted': float(tape['weighted'][funded].mean()), 'body': float(body), 'world': float(world),
                   'protect_body': float((tape['selected'][funded] == 0).mean()), 'reward': int(tape['weighted'].sum())}
    static = max(arms[k]['weighted'] for k in ('BODY', 'WORLD', 'FIXED', 'THREAT', 'PRIORITY'))
    own = arms['SELF']['weighted']
    gain = own - max(static, arms['PUBLIC']['weighted'])
    useful = own - arms['INVERTED']['weighted']
    flip = (lanes['SELF']['selected'][funded] != lanes['INVERTED']['selected'][funded]).mean()
    ceiling = np.maximum(lanes['BODY']['weighted'][funded], lanes['WORLD']['weighted'][funded]).mean()
    return {'arms': arms, 'funded': int(funded.sum()), 'opportunities': len(funded), 'value_gain': gain,
            'public_gain': arms['PUBLIC']['weighted'] - static, 'integrity_gain': useful, 'flip': float(flip),
            'ceiling': float(ceiling), 'value_gate': round(gain, 12) >= .02,
            'integrity_gate': flip >= .01 and round(useful, 12) >= .01}


def job(bundle, policy, inherited, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, policy, inherited)
    seed = args[0]
    dev = collect(args, False, range(5210, 5214), variance, threshold, correction, policies())
    weights = fitted(dev)
    routes = policies(weights)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'fit_{k}': v for k, v in weights.items()}
    arrays.update({f'DEV_{k}_{f}': tape[f] for k, tape in dev.items() for f in (*CONTEXT, *OUTCOMES)})
    for law, shifted in relay.LAWS:
        lanes = collect(args, shifted, range(5220, 5224), variance, threshold, correction, routes)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{f}': tape[f] for k, tape in lanes.items() for f in (*CONTEXT, *OUTCOMES)})
    if directory is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(directory, seed, 'allocation', arrays)
        print(f'{seed}: world-funded contact allocation and paired forced outcomes complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7k earned power allocation', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in ('value_gate', 'integrity_gate')), '',
                  '| Arm | Weighted funded | Body | World | Body protection | Total weighted tokens |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('weighted', 'body', 'world', 'protect_body')
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            cells.append(str(sum(r['arms'][k]['reward'] for r in results)))
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('value_gain', 'public_gain', 'integrity_gain', 'flip', 'ceiling')),
                  f'Funded opportunities {sum(r["funded"] for r in results)} of {sum(r["opportunities"] for r in results)}.', '']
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
                raise ValueError('Learned protection, physical state or a downstream reward failed to replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed learned power allocation and both actual specialist outcomes')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7k_earned_power_allocation')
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
