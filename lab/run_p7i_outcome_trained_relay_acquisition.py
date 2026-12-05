"""Learn to choose one delayed world observation from actual dispatch outcomes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np

import run_p7h_live_delayed_world_relay as relay
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


OUT = Path('p7i_outcome_trained_relay_acquisition/discovery')
SOURCES = ('../docs/P7I_OUTCOME_TRAINED_RELAY_ACQUISITION_PROTOCOL.md',
           'run_p7i_outcome_trained_relay_acquisition.py', *relay.SOURCES)
ENDPOINTS = ('RETAINED', 'FRESH')
LANES = (*ENDPOINTS, 'FIXED', 'PUBLIC', 'INTEGRITY', 'INVERTED')
KEEP = (*relay.RELAY, 'batch', 'internal', 'repaired_body', 'risk', 'integrity_alarm', 'spent_upkeep', 'payoff', 'selected')


def locations(level):
    return np.sign(level).astype(np.int8) + 1


def fit(lanes):
    base, fresh = (relay.live.early.concatenate(lanes[k]) for k in ENDPOINTS)
    use = relay.prior.eligible(base) & (base['relay_port'] > 0)
    benefit = (fresh['relay_accounts'] - base['relay_accounts']).sum(1)[use]
    port = base['relay_port'][use]
    level = locations(base['relay_level'][use])
    accept = base['risk'][use] < relay.relay.power.GATE
    fixed = np.asarray(benefit.mean())
    public = np.zeros((3, 3))
    integrity = np.zeros((3, 3, 2))

    def pooled(mask, prior, count):
        return (benefit[mask].sum() + count * prior) / (mask.sum() + count)

    for p in (1, 2):
        in_port = port == p
        port_mean = pooled(in_port, fixed, 16)
        for l in range(3):
            context = in_port & (level == l)
            public[p, l] = pooled(context, port_mean, 12)
            for bit in (0, 1):
                integrity[p, l, bit] = pooled(context & (accept == bit), public[p, l], 12)
    return {'fixed': fixed, 'public': public, 'integrity': integrity}


def policies(fitted):
    def fixed(level, port, accept):
        return np.full(port.shape, fitted['fixed'] > 0.)

    def public(level, port, accept):
        return fitted['public'][port, locations(level)] > 0.

    def integrity(level, port, accept):
        return fitted['integrity'][port, locations(level), accept.astype(np.int8)] > 0.

    return {'FIXED': fixed, 'PUBLIC': public, 'INTEGRITY': integrity,
            'INVERTED': lambda level, port, accept: integrity(level, port, ~accept)}


def check(lanes, acquire):
    trajectories = ('internal', 'relay_reads', 'relay_when', 'relay_level', 'relay_port', 'relay_target', *relay.BEHAVIOR)
    values = ('risk', 'relay_before', 'relay_after', 'relay_held', 'difference', 'forecast_read')
    downstream = ('relay_adc', 'relay_action', 'relay_tokens', 'relay_accounts')
    for i, (base, fresh) in enumerate(zip(lanes['RETAINED'], lanes['FRESH'], strict=True)):
        use = relay.prior.eligible(base)
        available = base['relay_port'][use] > 0
        for k, pair in lanes.items():
            tape = pair[i]
            if (not relay.live.recurrent.same(base, tape, trajectories) or not relay.close(base, tape, values, 0.)):
                raise ValueError(f'{k} changed physical state or behavior upstream of acquisition')
            sampled = tape['relay_source'][use] == 1
            if k in acquire:
                intended = acquire[k](base['relay_level'][use], base['relay_port'][use],
                                      base['risk'][use] < relay.relay.power.GATE)
                if not np.array_equal(sampled, available & intended):
                    raise ValueError(f'{k} did not acquire the observation its learned rule selected')
            elif not np.array_equal(sampled, available & (k == 'FRESH')):
                raise ValueError(f'{k} did not provide the declared forced observation')
            for field in downstream:
                first, second = base[field][use], fresh[field][use]
                mask = sampled[:, None] if first.ndim == 2 else sampled
                if not np.array_equal(tape[field][use], np.where(mask, second, first)):
                    raise ValueError(f'{k} failed the physical action/outcome replay for {field}')


def assess(lanes, acquire):
    check(lanes, acquire)
    tapes = {k: relay.live.early.concatenate(pair) for k, pair in lanes.items()}
    base = tapes['RETAINED']
    use = relay.prior.eligible(base)
    port = base['relay_port']
    opened = use & (port != 0)
    paid = {k: tape['relay_accounts'].sum(1) for k, tape in tapes.items()}
    arms = {}
    for k, tape in tapes.items():
        good = paid[k]
        arms[k] = {'total': int(good.sum()), 'all': float(good[use].mean()), 'open': float(good[opened].mean()),
                   'fresh_rate': float((tape['relay_source'][opened] == 1).mean()),
                   'older_payoff': float(tape['payoff'].sum(1).mean())}
        arms[k].update({label: float(good[use & (port == p)].mean()) for p, label in enumerate(relay.relay.PANEL)})
    best = max(arms[k]['open'] for k in (*ENDPOINTS, 'FIXED', 'PUBLIC'))
    gain = arms['INTEGRITY']['open'] - best
    integrity_gain = arms['INTEGRITY']['open'] - arms['INVERTED']['open']
    flip = float((tapes['INTEGRITY']['relay_source'][opened] != tapes['INVERTED']['relay_source'][opened]).mean())
    ceiling = np.maximum(paid['RETAINED'], paid['FRESH'])[opened].mean()
    return {'arms': arms, 'opportunities': int(use.sum()), 'open_opportunities': int(opened.sum()),
            'public_gain': arms['PUBLIC']['open'] - arms['FIXED']['open'], 'gain': gain,
            'integrity_gain': integrity_gain, 'flip': flip, 'ceiling': float(ceiling),
            'value_gate': round(gain, 12) >= .01, 'integrity_gate': flip >= .01 and round(integrity_gain, 12) >= .005}


def job(bundle, policy, fitted, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, policy, fitted)
    seed = args[0]
    development = relay.collect(args, False, range(5180, 5184), variance, threshold, correction, ENDPOINTS)
    check(development, {})
    tables = fit(development)
    acquire = policies(tables)
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {f'fit_{k}': v for k, v in tables.items()}
    for law, shifted in relay.LAWS:
        lanes = relay.collect(args, shifted, range(5190, 5194), variance, threshold, correction, LANES, acquire)
        row['result'][law] = assess(lanes, acquire)
        arrays.update({f'{law}_{k}_{i}_{f}': tape[f] for k, pair in lanes.items() for i, tape in enumerate(pair) for f in KEEP})
    arrays.update({f'DEV_{k}_{i}_{f}': tape[f] for k, pair in development.items() for i, tape in enumerate(pair) for f in KEEP})
    if directory is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(directory, seed, 'acquisition', arrays)
        print(f'{seed}: paired development and live source selection complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7i outcome-trained relay acquisition', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in ('value_gate', 'integrity_gate')), '',
                  '| Arm | All | Open | Closed | Quiet | Noisy | Fresh use when open | Tokens delivered |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            fields = ('all', 'open', *relay.relay.PANEL, 'fresh_rate')
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            cells.append(str(sum(r['arms'][k]['total'] for r in results)))
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('public_gain', 'gain', 'integrity_gain', 'flip', 'ceiling')),
                  f'Open opportunities {sum(r["open_opportunities"] for r in results)} of {sum(r["opportunities"] for r in results)}.', '']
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
                raise ValueError('The fit, live acquisition or forced outcome did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed the paired training, live choices and exact forced payoffs')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7i_outcome_trained_relay_acquisition')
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
