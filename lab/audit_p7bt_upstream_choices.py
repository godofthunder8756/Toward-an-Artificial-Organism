"""Trace where preservation and renewal first change a continuing paid life."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import foundation_for
from audit_p7bk_earned_second_probe import ledgers, replay as paid_return
from live_record_port_maintenance import RecordPortMaintenance
from live_route_conditioned_probe import crossed_balance
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bt_record_port_maintenance as study


trial = study.reference
PATHS = ('original_probe', 'protection_probe', 'renewed_wiring', 'late_wire',
         'address_either', 'timing_either', 'strict_address_either', 'strict_timing_either')
REPLAY_PATHS = ('original_probe', 'protection_probe', 'renewed_wiring', 'late_wire', 'address_return', 'timing_return')


def trajectory(life, parts, context, body, reader, model, scale):
    state, quote, booked, eligible = trial.upkeep.intake(life, parts, body.controller, context)
    life.eligible, life.protection = eligible, 'WITNESS'
    result, loops = {}, {}
    for arm in study.ARMS:
        policy = RecordPortMaintenance(body, model, scale, arm)
        loop = SharedWorldReliance(policy, reader, 'ASSESS')
        loops[arm] = loop
        result[arm] = loop.rollout(life, state, quote, booked, eligible, trial.PHASES)
    return booked, eligible, loops, result


def frame_data(frame, row):
    trace = ledgers(frame, row)
    return trace | {'phase': frame.phase, 'witness': float(frame.offer['witness'][row]),
                    'protected': bool(frame.payment['witness_protected'][row]),
                    'world_action': int(frame.payment['world_choice'][row]),
                    'next_balance': int(frame.payment['next_balance'][row])}


def summarize(history, earlier, index, row):
    change = None
    traces = [frame_data(frame, row) for frame in history[:index + 6]]
    for original, current in zip(earlier, history, strict=True):
        if any(original.payment[k][row] != current.payment[k][row] for k in ('choice', 'world_choice')):
            change = {'pooled': frame_data(original, row), 'other': frame_data(current, row)}
            break
    return {'prefix': traces, 'first_difference': change}


def world_exchange(life, loop, frame, other, booked, eligible, row):
    use = np.arange(len(eligible)) == row
    saved = life.read_witness(frame.state)
    donor = life.read_witness(other.state)
    changed = life.write_witness(frame.state, np.where(use, donor, saved))
    (_, alternate), paired = trial.upkeep.paired_read(life, (frame.state, changed), frame.phase, frame.offer['elapsed'])
    np.testing.assert_array_equal(paired[use], True)
    risk = np.where(use[:, None, None], loop.assess(alternate), frame.assessment)
    cue = frame.offer | {'witness': np.where(use, alternate['witness'], frame.offer['witness'])}
    assisted = loop.step(life, frame.state, frame.offer, frame.phase, booked, eligible, world=risk, world_cue=cue)
    fixed = ('choice', 'command', 'actual', 'routed', 'in_bank', 'spent', 'world_raw', 'world_options')
    trial.study.signed.check_same(frame.payment, assisted.payment, fixed, 'The world exchange changed physical work')
    return {'donor_charge': float(donor[row]), 'assess_delta': float(np.abs(risk[row] - frame.assessment[row]).max()),
            'original_action': int(frame.payment['world_choice'][row]),
            'original_earned': int(frame.payment['earned_token'][row]),
            'received_action': int(assisted.payment['world_choice'][row]),
            'received_earned': int(assisted.payment['earned_token'][row])}


def job(spec, world_fit, body_fit, outcome, comparison, historical, exchange, causal):
    args, options, parts, base = foundation_for(spec, world_fit)
    read = trial.study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    body = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    tape = read(comparison['archive'])
    evidence = []
    arms = ('POOLED',) if historical else study.ARMS
    for law, shifted in trial.study.relay.LAWS:
        for context in trial.study.signed.parent.MODES:
            prefix = f'{law}_{context}_'
            offsets = tape[prefix + 'offset']
            stages = {phase: {arm: {k: tape[f'{prefix}{arm}_{phase}_{k}'] for k in PATHS} for arm in arms}
                      for phase in trial.DECISIONS}
            selected = np.logical_or.reduce([r['original_probe'] for m in stages.values() for r in m.values()])
            wanted = np.unique(offsets[selected]).tolist()
            starts = {o: int(np.searchsorted(offsets, o)) for o in wanted}
            for life in trial.carrier.samples(args, shifted, wanted, *options, last_phase=22):
                offset = int(life.initial.tape['offset'][0])
                start = starts[offset]
                starts[offset] += life.initial.size
                batch = slice(start, starts[offset])
                if not selected[batch].any():
                    continue
                booked, eligible, loops, history = trajectory(life, parts, context, body, reader, fit, outcome['scale'])
                np.testing.assert_array_equal(eligible, tape[prefix + 'eligible'][batch])
                for phase, values in stages.items():
                    use = np.logical_or.reduce([r['original_probe'][batch] for r in values.values()])
                    index = phase - trial.PHASES[0]
                    replayed = {}
                    if causal:
                        for arm, flags in values.items():
                            original = flags['original_probe'][batch]
                            if original.any():
                                archived = {k: tape[f'{prefix}{arm}_{phase}_{k}'][batch] for k in REPLAY_PATHS}
                                with patch.object(trial.carrier.world, 'choice_at_balance', crossed_balance):
                                    replayed[arm] = {j: result for j, _, result in paid_return(
                                        life, loops[arm], parts, context, {phase: archived}, {phase: original})}
                    for j in np.flatnonzero(use):
                        found = {arm: {key: bool(val[start + j]) for key, val in paths.items()} for arm, paths in values.items()}
                        for arm, flags in found.items():
                            if flags['original_probe']:
                                np.testing.assert_array_equal(history[arm][index + 1].payment['bought'][j], True)
                        detail = {arm: summarize(history[arm], history['POOLED'], index, j) for arm in study.ARMS}
                        row = {'seed': args[0], 'law': law, 'booking': context, 'offset': offset,
                               'row': int(start + j), 'world_round': phase, 'archive_flags': found, 'trajectories': detail}
                        if exchange:
                            native = history['POOLED'][index]
                            row['exchanges'] = {
                                arm: {
                                    'pooled_with_other': world_exchange(life, loops['POOLED'], native, frames[index], booked, eligible, j),
                                    'other_with_pooled': world_exchange(life, loops[arm], frames[index], native, booked, eligible, j)}
                                for arm, frames in history.items() if arm != 'POOLED'
                            }
                        if causal:
                            row['causal_replay'] = {arm: cases[j] for arm, cases in replayed.items() if j in cases}
                        evidence.append(row)
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historical', action='store_true', help='Use the original P7bk cohort for development diagnostics')
    parser.add_argument('--world-swap', action='store_true', help='Reciprocally exchange the stored record in the world reader')
    parser.add_argument('--causal', action='store_true', help='Repeat the return gates and test later sensing capacity')
    parser.add_argument('--seed', type=int, help='Inspect one substrate')
    args = parser.parse_args()
    results = {r['seed']: r for r in read_runs(trial.OUT if args.historical else study.OUT)}
    records = [(spec, results[spec[1]['seed']]) for spec in study.trained.inputs()
               if args.seed in (None, spec[1]['seed'])]
    if not records:
        parser.error('seed absent from the archive')
    with ProcessPoolExecutor(max_workers=min(4, len(records))) as pool:
        work = [pool.submit(job, *spec, comparison, args.historical, args.world_swap, args.causal) for spec, comparison in records]
        found = [record for task in work for record in task.result()]
    print(json.dumps(found, indent=2))


if __name__ == '__main__':
    main()
