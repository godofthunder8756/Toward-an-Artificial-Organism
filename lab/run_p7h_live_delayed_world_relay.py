"""Test a delayed external action alongside the established integrity and upkeep paths."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import live_delayed_world_relay as relay
import run_p7g_outcome_trained_source_upkeep as rung
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


source, prior, ledger, model, live = rung.source, rung.prior, rung.ledger, rung.model, rung.live
OUT = Path('p7h_live_delayed_world_relay/discovery')
SOURCES = ('../docs/P7H_LIVE_DELAYED_WORLD_RELAY_PROTOCOL.md', 'run_p7h_live_delayed_world_relay.py',
           'live_delayed_world_relay.py', str(rung.OUT / 'raw.json'), *rung.SOURCES)
LANES = ('RETAINED', 'PREWRITE', 'FRESH', 'ANALYTIC', 'FORCE_WORLD', 'CUT', 'RESCUE')
LAWS = (('MATCHED', False), ('SHIFTED', True))
EARLY = ('batch', 'component', 'target', 'mid_write', 'remeasured', 'decoded', 'installed', 'source_work', 'history_audit')
ADC = ('analog_written', 'digital_held', 'raw_adc', 'held_state')
BEHAVIOR = ('selected', 'choice', 'clear', 'payoff', 'integrity_alarm', 'spent_upkeep', 'repaired_body')
RELAY = ('relay_before', 'relay_after', 'relay_held', 'relay_adc', 'relay_when', 'relay_action', 'relay_source',
         'relay_reads', 'relay_tokens', 'relay_accounts', 'relay_level', 'relay_port', 'relay_target')
KEEP = (*rung.KEEP, 'forecast_read', 'raw_adc', 'digital_held', 'powered_analog', 'recurrent_work', 'delivered',
        'integrity_alarm', 'clear', 'when', *RELAY)


def prepared(bundle, policy, fitted):
    torch.set_num_threads(1)
    ((configuration, frozen), witness), original = bundle
    seed = frozen['seed']
    cfg, group, detectors, cutoff, lineage = ledger.references(configuration)
    if any(x['seed'] != seed for x in (witness, original, policy, fitted)) or any(
            x['lineage'] != lineage for x in (original, frozen, policy, fitted)):
        raise ValueError('The relay was given a foreign controller or upkeep policy')
    files = ledger.online.scheduled.live.live.continued
    reads = live.policy_fit(files.read_file(frozen['archive']))
    variance = model.estimate_prior_variance(model.lane(files.read_file(original['archive']), 'MATCHED', '00'))
    archive = files.read_file(fitted['archive'])
    weights = {name: {k.removeprefix(f'{name}_'): v for k, v in archive.items() if k.startswith(f'{name}_')}
               for name in ('OUTCOME', 'LABEL')}
    policies = rung.policies(weights)
    return (seed, cfg, group, detectors, cutoff, reads), lineage, variance, policy['threshold'], policies


def inputs():
    rows = json.loads((rung.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {row['seed']: row for row in rows}
    return [(bundle, policy, indexed[policy['seed']]) for bundle, policy in source.inputs()]


def collect(args, shifted, offsets, variance, threshold, policies, modes=LANES, acquisition=None):
    seed, *controller = args
    lanes = {name: [[], []] for name in modes}
    for offset in offsets:
        trial = (seed, offset, *controller, shifted)
        donor = prior.physical.batch(*trial, None)['current']
        for name in modes:
            decide = policies[name] if name in ('ANALYTIC', 'FORCE_WORLD') else policies['OUTCOME']
            for index, internal in enumerate((False, True)):
                restore = lanes['RETAINED'][index][-1]['forecast_read'] if name == 'RESCUE' else None
                acquire = acquisition.get(name) if acquisition is not None else None
                executed = relay.batch(*trial, variance, threshold, donor, internal, decide, name, restore, acquire)
                lanes[name][index].append(executed)
    return {k: [live.early.concatenate(slices) for slices in cases] for k, cases in lanes.items()}


def close(first, second, fields, atol):
    return all(np.allclose(first[k], second[k], rtol=0., atol=atol, equal_nan=True) for k in fields)


def check(lanes):
    for name, pair in lanes.items():
        if not np.array_equal(pair[0]['difference'], pair[1]['difference'], equal_nan=True):
            raise ValueError('The simulated causes did not have matching residuals')
        for i, tape in enumerate(pair):
            base = lanes['RETAINED'][i]
            shared = (*EARLY, 'relay_level', 'relay_port', 'relay_target', 'relay_when', 'relay_reads')
            if (not live.recurrent.same(base, tape, shared) or not np.all(tape['internal'] == i)
                    or not close(base, tape, ADC, 6e-6)
                    or not np.array_equal(base['recurrent_work'][:, [0, 2, 3]], tape['recurrent_work'][:, [0, 2, 3]])):
                raise ValueError(f'The {name} arm changed common causes, opportunity, or budget')
            if name in ('PREWRITE', 'FRESH'):
                amounts = ('risk', 'relay_before', 'relay_after', 'relay_held')
                if not live.recurrent.same(base, tape, BEHAVIOR) or not close(base, tape, amounts, 0.):
                    raise ValueError(f'{name} leaked a later manipulation into the older decisions or write')
            if name == 'RESCUE':
                amounts = ('risk', 'delivered', *source.OBSERVED, 'relay_before', 'relay_after', 'relay_held', 'relay_adc')
                exact = (*BEHAVIOR, 'relay_action', 'relay_tokens', 'relay_accounts')
                if not live.recurrent.same(base, tape, exact) or not close(base, tape, amounts, 2e-5):
                    raise ValueError('Restoring the ADC failed to recover behavior with the contact still cut')
            use = prior.eligible(tape)
            expected = use & (tape['relay_port'] != 0) if name == 'FRESH' else np.zeros_like(use)
            if not np.array_equal(tape['relay_source'][use] == 1, expected[use]):
                raise ValueError(f'{name} sampled a different channel from its declared one')
            if name == 'FRESH':
                closed = use & (tape['relay_port'] == 0)
                if not np.array_equal(tape['relay_action'][closed], base['relay_action'][closed]):
                    raise ValueError('The fresh arm failed to fall back to the matched retained state')


def assess(lanes):
    check(lanes)
    combined = {name: live.early.concatenate(pair) for name, pair in lanes.items()}
    base, cut = combined['RETAINED'], combined['CUT']
    use = prior.eligible(base)
    rates = {}
    for name, tape in combined.items():
        reward = tape['relay_accounts'].sum(1)
        rates[name] = {'world_total': int(reward.sum()), 'world': float(reward[use].mean()),
                       'old_payoff': float(tape['payoff'].sum(1).mean())}
        for j, label in enumerate(('external', 'internal')):
            rates[name][label] = float(reward[use & (tape['internal'] == j)].mean())
        for j, port in enumerate(relay.PANEL):
            rates[name][port] = float(reward[use & (tape['relay_port'] == j)].mean())
    retained = rates['RETAINED']
    update_gain = retained['external'] - rates['PREWRITE']['external']
    selective_gain = retained['internal'] - rates['FORCE_WORLD']['internal']
    selective_external = retained['external'] - rates['FORCE_WORLD']['external']
    dispatch = base['relay_action'][use] != cut['relay_action'][use]
    report = (base['risk'][use] < relay.power.GATE) != (cut['risk'][use] < relay.power.GATE)
    upkeep = base['spent_upkeep'][use] != cut['spent_upkeep'][use]
    old_query = base['selected'][use] != cut['selected'][use]
    world_flip, report_flip, upkeep_flip = (float(v.mean()) for v in (dispatch, report, upkeep))
    return {'arms': rates, 'opportunities': int(use.sum()), 'update_gain': update_gain,
            'selective_gain': selective_gain, 'selective_external': selective_external,
            'world_flip': world_flip, 'report_flip': report_flip, 'upkeep_flip': upkeep_flip,
            'old_query_flip': float(old_query.mean()), 'overlap': int(np.sum(dispatch & report & upkeep)),
            'update_gate': round(update_gain, 12) >= .02,
            'selective_gate': round(selective_gain, 12) >= .02 and round(selective_external, 12) >= -.02,
            'joint_gate': world_flip >= .03 and report_flip >= .01 and upkeep_flip >= .08}


def job(bundle, policy, fitted, directory=None):
    args, lineage, variance, threshold, policies = prepared(bundle, policy, fitted)
    seed = args[0]
    row = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in LAWS:
        lanes = collect(args, shifted, range(5170, 5174), variance, threshold, policies)
        row['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{i}_{f}': tape[f] for k, pair in lanes.items() for i, tape in enumerate(pair) for f in KEEP})
    if directory is not None:
        files = ledger.online.scheduled.live.live.continued
        row['archive'] = files.save_file(directory, seed, 'relay', arrays)
        print(f'{seed}: world relay, contact intervention and paired comparators complete', flush=True)
    return row, arrays


def report(rows):
    lines = ['# P7h delayed world relay', '', f'Audited {len(rows)} substrates.', '']
    fields = ('world', 'external', 'internal', *relay.PANEL, 'old_payoff')
    for law, _ in LAWS:
        results = [row['result'][law] for row in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                    ('update_gate', 'selective_gate', 'joint_gate')), '',
                  '| Arm | World | External | Internal | Closed | Quiet | Noisy | Older payoff | Tokens delivered |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k in LANES:
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in fields]
            cells.append(str(sum(r['arms'][k]['world_total'] for r in results)))
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('update_gain', 'selective_gain', 'selective_external', 'world_flip', 'report_flip', 'upkeep_flip', 'old_query_flip')),
                  f'Lives with all three changes {sum(r["overlap"] for r in results)} of {sum(r["opportunities"] for r in results)}.', '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    load = ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data) for data in inputs()]
        for future, item in zip(futures, saved['runs'], strict=True):
            actual, arrays = future.result()
            archived = load(item['archive'])
            if (actual != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                    or not all(np.array_equal(v, archived[k], equal_nan=True) for k, v in arrays.items())):
                raise ValueError('The timed relay or a paired intervention failed to replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed the actual relay, payoffs and the shared physical intervention')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7h_live_delayed_world_relay')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    destination = OUT / 'artifacts'
    destination.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(destination)) for data in inputs()]
        rows = [future.result()[0] for future in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
