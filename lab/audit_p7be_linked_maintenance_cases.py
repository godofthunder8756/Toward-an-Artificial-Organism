"""Replay linked and independently joint returns in the stationary-policy assay."""

import json

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_stationary_paid_assessment import StationaryAssessment
import run_p7be_stationary_spending_and_repair as experiment


study, learned = experiment.study, experiment.learned


def follow_case(life, loop, history, i, recorded, selected, booked, eligible):
    phase = i + experiment.PHASES[0]
    current = history[i]
    replay = experiment.intervene(life, loop, history, i, booked, eligible)
    for key in ('source', 'renewed_at', 'joint', 'wire_action', 'alternative_work', 'pulse', 'alternative_pulse'):
        np.testing.assert_array_equal(replay[key][selected], recorded[key][selected])
    first, last = history[i - 2] if i >= 2 else None, history[i - 1]
    donor, _ = experiment.older_record(life, loop, first, last, current, selected, eligible)
    written = life.write_witness(current.state, donor)
    (_, quote), stable = experiment.paired_read(life, (current.state, written), phase, current.offer['elapsed'])
    assert stable[selected].all()
    signal = np.where(selected[:, None, None], loop.assess(quote), current.assessment)
    cues = current.offer | {'witness': np.where(selected, quote['witness'], current.offer['witness'])}
    branch = loop.step(life, current.state, current.offer, phase, booked, eligible, router=signal, cue=cues,
                       pulse=current.payment['command'])
    result = []
    for next_read in history[i + 1:i + 3]:
        prepared, offer = learned.inspect_next(life, branch.after, branch.payment, branch.offer, next_read.phase)
        branch = loop.step(life, prepared, offer, next_read.phase, booked, eligible)
        a, b = next_read.payment, branch.payment
        use = selected & (replay['renewed_at'] == next_read.phase)
        if not use.any():
            continue
        proof = experiment.confirmed_return(life, loop, next_read, branch, use, eligible)
        assert proof[use].all()
        for k in np.flatnonzero(use):
            result.append((k, {'source': int(replay['source'][k]), 'decision': phase, 'probe': next_read.phase,
                               'joint': bool(replay['joint'][k]),
                               'assessment_change': float(np.abs(current.assessment[k] - signal[k]).max()),
                               'work': [int(replay[f][k]) for f in ('wire_action', 'alternative_work')],
                               'motor_pulse': [float(replay[f][k]) for f in ('pulse', 'alternative_pulse')],
                               'probe_bank': [int(p['in_bank'][k]) for p in (a, b)],
                               'probe_lane': [int(p['address'][k]) for p in (a, b)]}))
    return result


def replay(spec, row):
    args, _, options, parts = study.signed.prepare(*spec[:-7])
    acquired, timed, evaluation, reliance, measured, _, _ = spec[-7:]
    _, _, repair, _, motor = parts
    inherited_motor = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquired),
                                  study.reliance.inherited_heads(evaluation), inherited_motor, repair, motor)
    memory = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(memory, 'risk', study.evaluator.HEADS), coefficients(memory, 'risk', ('TAGGED',))['TAGGED'])
    archived = study.FILES.read_file(row['archive'])
    fits = coefficients(archived, 'fit', (*experiment.ARMS, 'MOTOR'))
    cases = []
    for law, shifted in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            prefix = f'{law}_{context}_'
            offsets = archived[prefix + 'offset']
            for arm in experiment.ARMS:
                loop = StationaryAssessment(controller, monitor, fits[arm], fits['MOTOR'], arm)
                base = prefix + arm + '_'
                involved = archived[base + 'linked'] | np.logical_or.reduce([archived[f'{base}{p}_joint'] for p in experiment.DECISIONS])
                selected_offsets = np.unique(offsets[involved]).tolist()
                cursor = {k: int(np.searchsorted(offsets, k)) for k in selected_offsets}
                for life in samples(args, shifted, selected_offsets, *options, last_phase=21):
                    k = int(life.initial.tape['offset'][0])
                    start = cursor[k]
                    cursor[k] += life.initial.size
                    batch = slice(start, cursor[k])
                    picked = involved[batch]
                    if not picked.any():
                        continue
                    state, quote, booked, eligible = experiment.intake(life, parts, controller, context)
                    history = loop.rollout(life, state, quote, booked, eligible, experiment.PHASES)
                    events = {int(j): [] for j in np.flatnonzero(picked)}
                    for phase in experiment.DECISIONS:
                        name = f'{base}{phase}_'
                        use = picked & archived[name + 'returned'][batch]
                        if use.any():
                            tape = {field[len(name):]: v[batch] for field, v in archived.items() if field.startswith(name)}
                            for i, proof in follow_case(life, loop, history, phase - experiment.PHASES[0], tape, use, booked, eligible):
                                events[i].append(proof)
                    for j, evidence in events.items():
                        linked = bool(archived[base + 'linked'][start+j])
                        if linked and not any(a['probe'] == b['source'] and a['probe'] < b['decision'] for a in evidence for b in evidence):
                            raise ValueError('The claimed link did not restore the return through the same paid record')
                        cases.append({'seed': args[0], 'law': law, 'booking': context, 'arm': arm, 'offset': k,
                                      'row': start+j, 'linked': linked, 'returns': evidence})
    return cases


def main():
    rows = {r['seed']: r for r in read_runs(experiment.OUT)}
    cases = []
    for spec in experiment.inputs():
        row = rows[spec[1]['seed']]
        if any(cell[arm]['linked'] or cell[arm]['joint'] for law in row['result'].values() for cell in law.values()
               for arm in experiment.ARMS):
            cases.extend(replay(spec, row))
    print(json.dumps(cases, indent=2))


if __name__ == '__main__':
    main()
