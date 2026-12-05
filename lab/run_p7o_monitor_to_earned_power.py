"""Trace a transient interruption of register monitoring into later earned power."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch

import run_p7n_factored_confidence as policy
from tools.provenance import record
from trackc_swap.monitor_forecast import sha


study, closure, relay, live = policy.study, policy.closure, policy.relay, policy.live
cycle = closure.recurrence
OUT = Path('p7o_monitor_to_earned_power/discovery')
SOURCES = ('../docs/P7O_MONITOR_TO_EARNED_POWER_PROTOCOL.md', 'run_p7o_monitor_to_earned_power.py',
           str(policy.OUT / 'raw.json'), *policy.SOURCES)
ARMS = ('INTACT', 'CUT', 'WITNESS_RESCUE', 'SWAP', 'CHARGE_RESCUE')
CUT = ('CUT', 'WITNESS_RESCUE', 'CHARGE_RESCUE')
STABLE = ('content', 'gain', 'thresholds', 'port', 'fee', 'threat', 'priority', 'damaged')
KEEP = (*live.OUTCOMES, *STABLE, 'choice', 'adc', 'risk', 'gap', 'earned_power', 'arrived_power', 'input_state',
        'held_check', 'check_work', 'service', 'next_state', 'gain_after', 'actual_next_power', 'renewed_projection')


def decide(trial, state, gap, monitor, weights, swap):
    data = cycle.inputs(trial, gap)
    data['content'] = live.projection(state, trial.contacts[:, :2]).numpy() / trial.scale + trial.current_noise
    risk = study.reliability(gap, monitor)
    if swap:
        risk = risk[:, ::-1]
    x = policy.features(data, risk)
    flat = x.reshape(-1, x.shape[-1])
    prior = np.full(len(flat), .5)
    probability = np.stack([policy.logistic.predict(flat, prior, fit).reshape(-1, 2) for fit in weights], axis=2)
    scores = policy.compose(data, probability)
    choice = np.where(data['feasible'], scores, -np.inf).argmax(1)
    power, check = np.array(live.ACTIONS)[choice].T
    branch = trial.branch(state, power, check)
    return data, risk, choice, branch


def transition(trial, branch, schedule, restore, scale):
    if restore:
        held = torch.from_numpy(branch['held'])
        serviced = live.write(held, trial.contacts[:, 2:4], trial.written)
        projection = live.projection(serviced, trial.contacts).numpy()
        if (not np.allclose(projection[:, 2:4], trial.written, rtol=0., atol=1e-9)
                or not np.allclose(projection[:, :2], branch['final_projection'], rtol=0., atol=1e-9)):
            raise ValueError('Service changed the live data or failed to close the transient check interruption')
        branch = branch | {'held': serviced.numpy()}
    return cycle.renew(trial, branch, 'LOOP', schedule.receipt, scale)


def run(initial, seed, offset, shifted, monitor, weights):
    schedules = [cycle.Schedule(initial, seed, offset, shifted, phase) for phase in range(cycle.ROUNDS)]
    histories = {k: [] for k in ARMS}
    next_states = {}
    for phase, schedule in enumerate(schedules):
        physical = {}
        for k in ARMS:
            continuation = next_states.get(k)
            actual_income = initial.tape['charge'] if continuation is None else continuation['paid']
            if phase == 2 and k == 'CHARGE_RESCUE':
                continuation = continuation | {'paid': histories['INTACT'][1]['actual_next_power']}
            trial = initial if phase == 0 else cycle.Round(initial, continuation, schedule)
            interrupted = phase == 1 and k in CUT
            state, discrepancy, held_checks, powered = trial.monitor(cut=interrupted)
            physical[k] = (trial, state, discrepancy)
            used = physical['INTACT'][2] if phase == 1 and k == 'WITNESS_RESCUE' else discrepancy
            data, risk, choice, branch = decide(trial, state, used, monitor, weights, phase == 1 and k == 'SWAP')
            resumed = transition(trial, branch, schedule, phase == 1, initial.scale)
            input_state = initial.encoded if continuation is None else continuation['state']
            row = branch | data | {'risk': risk, 'choice': choice, 'gain': np.broadcast_to(trial.scale, risk.shape),
                                   'earned_power': actual_income, 'arrived_power': trial.tape['charge'],
                                   'input_state': input_state.numpy(), 'held_check': held_checks,
                                   'check_work': np.broadcast_to(powered, (trial.size, 4)),
                                   'service': np.full(trial.size, 2 if phase == 1 else 0), 'next_state': resumed['state'].numpy(),
                                   'gain_after': resumed['scale'], 'actual_next_power': resumed['paid'],
                                   'renewed_projection': resumed['renewed_projection']}
            if not np.array_equal(row['actual_next_power'], row['earned'][:, 1]):
                raise ValueError('The returned battery charge did not come from the executed world output')
            histories[k].append(row)
            next_states[k] = resumed

        audit(phase, histories, physical)
    return {k: {f: np.stack([r[f] for r in seq], axis=1) for f in KEEP} for k, seq in histories.items()}


def audit(phase, histories, physical):
    equal = relay.live.recurrent.same
    intact = histories['INTACT'][phase]
    for k in ARMS:
        row = histories[k][phase]
        if not equal(intact, row, ('thresholds', 'port', 'fee', 'threat', 'priority', 'service')):
            raise ValueError(f'{k} was given a different demand or service work')
        if phase and not np.array_equal(row['earned_power'], histories[k][phase - 1]['actual_next_power']):
            raise ValueError(f'{k} violated the previous earned resource accounting')
        if (k != 'CHARGE_RESCUE' or phase != 2) and not np.array_equal(row['arrived_power'], row['earned_power']):
            raise ValueError('An ordinary arm received an extraneous battery charge')
        if phase == 0 and not equal(intact, row, ('choice', *live.OUTCOMES)):
            raise ValueError('An intervention affected the pre-intervention round')
    rescued = histories['WITNESS_RESCUE'][phase]
    if (not equal(intact, rescued, ('choice', 'arrived_power', 'actual_next_power', *live.OUTCOMES))
            or not relay.close(intact, rescued, ('next_state', 'risk', 'adc'), 1e-8)):
        raise ValueError('Rescuing the witness failed to recover downstream action, payoff and state')
    cut, charge = (histories[k][phase] for k in ('CUT', 'CHARGE_RESCUE'))
    if phase <= 1 and not equal(cut, charge, ('choice', 'next_state', 'actual_next_power', *live.OUTCOMES)):
        raise ValueError('Charge rescue reached into the previous decision')
    if phase == 1:
        if not equal(intact, histories['SWAP'][phase], (*STABLE, 'check_work', 'input_state', 'gap', 'arrived_power')):
            raise ValueError('The address intervention changed a first-order input')
        armed, first_state, _ = physical['INTACT']
        first, feasible = armed.forced(first_state)
        for k in CUT:
            trial, state, _ = physical[k]
            alternatives, possible = trial.forced(state)
            if (not np.array_equal(intact['check_work'], ~histories[k][phase]['check_work'])
                    or not relay.close(intact, histories[k][phase], ('content', 'damaged'), 1e-8)
                    or not np.array_equal(feasible, possible) or not relay.close(first, alternatives, live.FIRST_ORDER, 1e-8)
                    or not equal(first, alternatives, live.OUTCOMES)):
                raise ValueError('The check contact transfer changed first-order potential outcomes or work')
    if phase == 2:
        if (not equal(cut, charge, (*STABLE, 'input_state', 'earned_power', 'gap', 'risk', 'check_work'))
                or not equal(intact, charge, ('arrived_power',))):
            raise ValueError('The charge intervention changed another antecedent or received the wrong payment')


def assess(lanes):
    intact = lanes['INTACT']
    arms = {}
    for k, tape in lanes.items():
        arms[k] = {'middle_net': float(tape['utility'][:, 1].mean()), 'last_net': float(tape['utility'][:, 2].mean()),
                   'middle_world': float(tape['earned'][:, 1, 1].mean()), 'last_world': float(tape['earned'][:, 2, 1].mean()),
                   'last_power': float(tape['arrived_power'][:, 2].mean())}
    funded = intact['arrived_power'][:, 1] != 0

    def compare(k):
        other = lanes[k]
        return {'protect': float((intact['protected'][funded, 1] != other['protected'][funded, 1]).any(1).mean()),
                'fresh': float((intact['checked'][:, 1] != other['checked'][:, 1]).any(1).mean()),
                'world': float(np.mean(intact['actions'][:, 1, 1] != other['actions'][:, 1, 1])),
                'gain': arms['INTACT']['middle_net'] - arms[k]['middle_net']}

    cut, swap = compare('CUT'), compare('SWAP')
    first, rescued = lanes['CUT'], lanes['CHARGE_RESCUE']
    charge = float(np.mean(intact['arrived_power'][:, 2] != first['arrived_power'][:, 2]))
    next_protection = float((first['protected'][:, 2] != rescued['protected'][:, 2]).any(1).mean())
    next_action = float((first['actions'][:, 2] != rescued['actions'][:, 2]).any(1).mean())
    return {'arms': arms, 'cut': cut, 'swap': swap, 'charge_change': charge, 'redirected_protection': next_protection,
            'redirected_action': next_action, 'redirected_gain': arms['CHARGE_RESCUE']['last_net'] - arms['CUT']['last_net'],
            'opportunities': len(funded), 'co_use_gate': min(cut['protect'], cut['fresh']) >= .02 and round(cut['gain'], 12) >= .01,
            'feedback_gate': min(cut['world'], charge, next_protection) >= .01 and next_action >= .005,
            'address_gate': min(swap['protect'], swap['fresh']) >= .02 and swap['world'] >= .01 and round(swap['gain'], 12) >= .01}


def inputs():
    rows = json.loads((policy.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    indexed = {row['seed']: row for row in rows}
    return [(*data, indexed[data[1]['seed']]) for data in closure.inputs()]


def weights_of(fitted):
    prefix = 'MODEL_RISK_'
    files = relay.ledger.online.scheduled.live.live.continued
    values = files.read_file(fitted['archive'])
    return [{name.removeprefix(f'{prefix}{i}_'): value for name, value in values.items() if name.startswith(f'{prefix}{i}_')}
            for i in range(len(policy.ROLES))]


def job(bundle, upstream, inherited, witness, fitted, directory=None):
    args, lineage, variance, threshold, correction = relay.prepared(bundle, upstream, inherited)
    seed = args[0]
    if any(item['seed'] != seed or item['lineage'] != lineage for item in (witness, fitted)):
        raise ValueError('The selected monitor and decision models must come from this carrier')
    monitor, _ = closure.weights_of(witness)
    weights = weights_of(fitted)
    result = {'seed': seed, 'lineage': lineage, 'result': {}}
    arrays = {}
    for law, shifted in relay.LAWS:
        tapes = [run(trial, seed, int(trial.tape['offset'][0]), shifted, monitor, weights)
                 for trial in study.sample(args, shifted, range(5280, 5286), variance, threshold, correction)]
        lanes = {k: relay.live.early.concatenate([item[k] for item in tapes]) for k in ARMS}
        result['result'][law] = assess(lanes)
        arrays.update({f'{law}_{k}_{f}': val for k, tape in lanes.items() for f, val in tape.items()})
    if directory is not None:
        files = relay.ledger.online.scheduled.live.live.continued
        result['archive'] = files.save_file(directory, seed, 'feedback', arrays)
        print(f'{seed}: transient check, actual power transfer and later causal effects complete', flush=True)
    return result, arrays


def report(rows):
    lines = ['# P7o monitor to earned power', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in relay.LAWS:
        results = [r['result'][law] for r in rows]
        lines += [f'## {law}', '', *(f'{k} {sum(r[k] for r in results)}/{len(rows)}.' for k in
                                     ('co_use_gate', 'feedback_gate', 'address_gate')), '',
                  '| Arm | Round 2 net | Round 3 net | Round 2 world | Round 3 world | Round 3 charge |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |']
        for k in ARMS:
            cells = [f'{median(r["arms"][k][f] for r in results):.6f}' for f in
                     ('middle_net', 'last_net', 'middle_world', 'last_world', 'last_power')]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', '| Intervention | Protection switches | Fresh switches | World switches | Intact net advantage |',
                  '| --- | ---: | ---: | ---: | ---: |']
        for k in ('cut', 'swap'):
            cells = [f'{median(r[k][f] for r in results):.6f}' for f in ('protect', 'fresh', 'world', 'gain')]
            lines.append(f'| {k} | ' + ' | '.join(cells) + ' |')
        lines += ['', *(f'{k} {median(r[k] for r in results):+.6f}.' for k in
                        ('charge_change', 'redirected_protection', 'redirected_action', 'redirected_gain')),
                  f'Opportunities {sum(r["opportunities"] for r in results)}.', '']
    return '\n'.join(lines)


def verify():
    saved = json.loads((OUT / 'raw.json').read_text(encoding='utf-8'))
    if any(sha(p) != h for p, h in (saved['sources'] | saved['provenance']['modules_sha256']).items()):
        raise ValueError('Source hash mismatch')
    load = relay.ledger.online.scheduled.live.live.continued.read_file
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data) for data in inputs()]
        for future, item in zip(futures, saved['runs'], strict=True):
            row, arrays = future.result()
            archived = load(item['archive'])
            if (row != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                    or not all(np.array_equal(archived[k], v, equal_nan=True) for k, v in arrays.items())):
                raise ValueError('A physical cut, its recovery or the later earned power did not replay')
    if (OUT / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
        raise ValueError('Report differs')
    print('Replayed a transient witness cut, charge-only rescue and later physical allocation')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        verify()
        return
    provenance = record('run_p7o_monitor_to_earned_power')
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    target = OUT / 'artifacts'
    target.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(target)) for data in inputs()]
        rows = [result.result()[0] for result in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in SOURCES}}
    (OUT / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    (OUT / 'REPORT.md').write_bytes(report(rows).encode())
    print(report(rows))


if __name__ == '__main__':
    main()
