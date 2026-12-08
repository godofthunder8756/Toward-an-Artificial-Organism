"""Test whether displaced evidence can fund current evidence through an independent world reader."""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for
from live_dual_record_readers import AgedDualRecordWitness, CURRENT_AGE, DualRecordReaders, OLDER_AGE, OLDER_WITNESS, world_view
from live_record_port_maintenance import RecordPortMaintenance
from live_route_conditioned_probe import crossed_balance
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bt_record_port_maintenance as previous
from tools.engineering_run import run


reference, study = previous.reference, previous.study
OUT = Path('p7bu_dual_record_readers/discovery_paired')
SOURCES = ('../docs/P7BU_DUAL_RECORD_READERS_PROTOCOL.md', 'run_p7bu_dual_record_readers.py', 'live_dual_record_readers.py',
           'live_dual_record_witness.py', 'test_p7bu_dual_record_readers.py', str(previous.OUT / 'raw.json'), *previous.SOURCES)
ARMS = ('SPLIT', 'LATEST', 'DISCARD', 'MIRROR')
SCHEDULED, ACQUIRED = range(7290, 7296), range(7300, 7358)
TARGET = 44
COUNTS = ('older_read', 'forecast', 'world', 'earned', 'bank', 'probe', 'alternate_probe', 'older_probe', 'primary_work',
          'primary_motor', 'older_independent_probe', 'wire', 'late_wire', 'address', 'timing', 'older_address',
          'older_timing', 'strict_address', 'strict_timing')
PATHS = ('probe', 'older_probe', 'older_independent_probe', 'older_address', 'older_timing', 'strict_address', 'strict_timing')


def samples(args, shifted, offsets, variance, threshold, prior, monitor, behavior):
    axes = study.signed.parent.parent.parent.geometry(args)
    for initial in study.chain.study.sample(args, shifted, offsets, variance, threshold, prior):
        offset = int(initial.tape['offset'][0])
        yield AgedDualRecordWitness(initial, axes, args[0], offset, shifted, monitor, behavior, last_phase=22)


def erased_views(life, current, donor, keep, older):
    charge = life.read_displaced(current.state)
    latest = life.read_witness(current.state)
    addressed = torch.from_numpy(keep & ~older)[:, None]
    cut = life.write_displaced(current.state, np.where(keep & older, 0., charge))
    updated = life.write_witness(cut, np.where(keep & ~older, donor, latest))
    cut = updated | {'state': torch.where(addressed, updated['state'], current.state['state'])}
    restored = life.write_witness(life.write_displaced(cut, charge), latest)
    restored = restored | {'state': torch.where(addressed, restored['state'], current.state['state'])}
    read = reference.upkeep.recurrent.paired_observations()
    actual, removed, rescue = [read(life, state, current.phase, current.offer['elapsed'])
                               for state in (current.state, cut, restored)]
    fixed = tuple(k for k in actual if k not in ('witness', OLDER_WITNESS))
    study.signed.check_same(actual, current.offer, tuple(actual), 'The paired read changed the original offer')
    study.signed.check_same(removed, actual, fixed, 'Cutting a witness changed the receiving offer')
    study.signed.check_same(rescue, actual, tuple(actual), 'Witness restoration did not recover the original offer')
    return current.offer | removed, current.offer | rescue


def primary_consumers(life, loop, current, donor, booked, eligible, use):
    use = use & (np.abs(life.read_witness(current.state)) > 4e-6)
    older = np.zeros_like(use)
    removed, restored = erased_views(life, current, donor, use, older)
    assessment = loop.assess(removed)
    moved = use & study.changed_risk(current.assessment, assessment)
    if not moved.any():
        return moved, moved
    call = (life, current.state, current.offer, current.phase, booked, eligible)
    original = current.payment
    frozen = {'override_weights': original['world_weight']}
    restore = loop.step(*call, router=loop.assess(restored), cue=restored, motor=loop.assess(restored), **frozen).payment
    study.signed.check_same(original, restore, ('choice', 'command', 'world_choice', 'earned_token'),
                            'Restoring the primary reader did not recover the original choices')
    upkeep = loop.step(*call, router=assessment, cue=removed, pulse=original['command'], **frozen).payment
    motor = loop.step(*call, motor=assessment, **frozen).payment
    study.signed.check_same(original, motor, ('choice', 'spent', 'routed', 'input_adc'), 'The motor input changed physical work')
    study.signed.check_same(original, upkeep, ('command',), 'The isolated updater changed the motor request')
    changed_work = moved & study.shared.differs(original, upkeep, 'choice')
    errors = [np.abs(p['actual'] - p['target']) > .18 for p in (original, motor)]
    changed_motor = moved & study.shared.differs(original, motor, 'command') & (errors[0] != errors[1]).any(1)
    return changed_work, changed_motor


def event(life, loop, history, index, booked, eligible, donor, source):
    current, later = history[index:index + 2]
    actual = current.payment
    view, older = world_view(current.offer, eligible, loop.rule)
    old_source = current.phase - current.offer[OLDER_AGE]
    origin = np.where(older, old_source, source)
    valid = eligible & (origin >= 9) & (origin < current.phase)
    charge = np.where(older, life.read_displaced(current.state), life.read_witness(current.state))
    valid &= np.abs(charge) > 4e-6
    result = dict.fromkeys(COUNTS, np.zeros_like(eligible))
    result.update(older_read=older, source=origin, current_age=current.state[CURRENT_AGE], displaced_age=current.offer[OLDER_AGE])
    if not valid.any():
        return result
    removed, restored = erased_views(life, current, donor, valid, older)
    alone, _ = world_view(removed, eligible, loop.rule)
    assessor = loop.assess(view)
    variant = loop.assess(alone)
    changed = valid & study.changed_risk(assessor, variant)
    result['forecast'] = changed
    if not changed.any():
        return result

    call = (life, current.state, current.offer, current.phase, booked, eligible)
    rescue, _ = world_view(restored, eligible, loop.rule)
    restored_choice = loop.step(*call, world=loop.assess(rescue), world_cue=rescue).payment
    study.signed.check_same(actual, restored_choice, ('choice', 'command', 'world_choice', 'earned_token'),
                            'The original world reading did not recover the decision')
    other = loop.step(*call, world=variant, world_cue=alone)
    fields = ('choice', 'command', 'world_raw', 'world_options', 'in_bank', 'actual', 'routed',
              'witness_protected', 'displaced_protected')
    study.signed.check_same(actual, other.payment, fields, 'The isolated world cue changed current work')
    action = changed & study.shared.differs(actual, other.payment, 'world_choice')
    action &= study.shared.differs(actual, other.payment, 'actions')
    earned = action & study.shared.differs(actual, other.payment, 'earned_token')
    result.update(world=action, earned=earned)
    if not action.any():
        return result
    upkeep, motor = primary_consumers(life, loop, current, donor, booked, eligible, action & (source >= 9))
    result.update(primary_work=upkeep, primary_motor=motor)
    if not earned.any():
        return result

    bank, original, alternate = reference.carrier.earned_probe(life, loop, current, other, later, booked, eligible, earned)
    now = reference.previous.received(life, loop, history, current.phase, original, booked, eligible)
    late = reference.one_offer_later(life, loop, history, index, original, booked, eligible)
    address, timing = now['address'] | late['late_address'], now['observed'] | late['late_timing']
    population = original & older
    strict = population & upkeep & motor
    return result | {'bank': bank, 'probe': original, 'alternate_probe': alternate, 'older_probe': population,
                     'older_independent_probe': population & upkeep, 'wire': now['wire'], 'late_wire': late['late_wire'],
                     'address': address, 'timing': timing, 'older_address': population & address, 'older_timing': population & timing,
                     'strict_address': strict & ((now['motor_error'] & now['address']) | (late['late_motor'] & late['late_address'])),
                     'strict_timing': strict & ((now['motor_error'] & now['observed']) | (late['late_motor'] & late['late_timing']))}


def evaluate(life, context, parts, body, reader):
    state, quote, booked, eligible = reference.upkeep.intake(life, parts, body.controller, context)
    initial = reference.carrier.cut_intake(life, body.controller, parts, context, booked, eligible) if eligible.any() else life.read_witness(state)
    life.eligible, life.protection = eligible, 'WITNESS'
    out = {'eligible': eligible, 'booked': booked}
    for arm in ARMS:
        life.retain_displaced = arm != 'DISCARD'
        loop = DualRecordReaders(body, reader, arm)
        if arm == 'DISCARD':
            blank = life.write_displaced(state, np.zeros(len(eligible))) | {OLDER_AGE: np.zeros(len(eligible), dtype=int)}
            reading = quote | study.inspect(life, blank, reference.PHASES[0], quote['elapsed'])
        else:
            blank, reading = state, quote
        history = loop.rollout(life, blank, reading, booked, eligible, reference.PHASES)
        donor, origin = initial, np.where(eligible, 9, -1)
        no_support = np.zeros_like(eligible)
        for i, frame in enumerate(history[:7]):
            if i:
                out.update({f'{arm}_{frame.phase}_{k}': v for k, v in event(
                    life, loop, history, i, booked, eligible, donor, origin).items()})
            if eligible.any() and i < 6:
                donor, origin, _ = reference.carrier.source_after(life, loop, frame, donor, origin, no_support, eligible)
        for name in ('earned_token', 'spent', 'utility'):
            out[f'{arm}_{name}'] = sum(f.payment[name].astype(float) for f in history[:-1])
    return out


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    score = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        stages = {k: np.stack([data[f'{arm}_{p}_{k}'] for p in reference.DECISIONS]) & use for k in COUNTS}
        counts = {k: int(v.sum()) for k, v in stages.items()}
        lives = {k: int(stages[k].any(0).sum()) for k in PATHS}
        totals = {k: float(data[f'{arm}_{k}'][use].sum()) for k in ('earned_token', 'spent', 'utility')}
        score[arm] = counts | totals | {'lives': lives, 'passes': {k: n >= 35 and v > 0 for k, v in lives.items()}}
    return score


def job(spec, world_fit, body_fit, outcome, directory=None):
    args, options, parts, inherited = foundation_for(spec, world_fit)
    if (outcome['lineage'], body_fit['lineage']) != (world_fit['lineage'], world_fit['lineage']):
        raise ValueError('The archived fits have different physical lineages')
    read = study.FILES.read_file
    work = coefficients(read(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(read(world_fit['archive']), 'fit', ('LONG',))['LONG']
    fit = coefficients(read(outcome['archive']), 'fit', ('POOLED',))['POOLED']
    base = StationaryAssessment(inherited.controller, inherited.monitor, work, inherited.repair_model, 'DIRECT')
    body = RecordPortMaintenance(base, fit, outcome['scale'], 'HISTORY')
    archive = {}
    row = {'seed': args[0], 'lineage': world_fit['lineage'], 'result': {}}
    with patch.object(reference.carrier.world, 'choice_at_balance', crossed_balance):
        for law, shifted in study.relay.LAWS:
            row['result'][law] = {}
            for context in study.signed.parent.MODES:
                natural = context == 'ACQUIRED'

                def score(life):
                    data = evaluate(life, context, parts, body, reader)
                    return data, data['eligible']

                lives = samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options)
                batches = reference.previous.learned.plan.sampling.sample_until(lives, score, TARGET if natural else np.inf)
                data = study.relay.live.early.concatenate(list(batches))
                row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
                archive.update({f'{law}_{context}_{k}': v for k, v in data.items()})
                print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} eligible lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'dual_record_readers', archive)
    return row, archive


def report(rows):
    lines = ['# P7bu separate uses of displaced and current paid evidence', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            cells = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '',
                      '| Arm | Older reads | World earnings changes | First paid returns | From older evidence | Independent upkeep and older funded return | Older address | Older timing |',
                      '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
            for arm in ARMS:
                counts = [sum(c[arm][k] for c in cells) for k in
                          ('older_read', 'earned', 'probe', 'older_probe', 'older_independent_probe', 'older_address', 'older_timing')]
                lines.append(f'| {arm} | ' + ' | '.join(str(x) for x in counts) + ' |')
            lines.append('')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    run('run_p7bu_dual_record_readers', OUT, SOURCES, previous.trained.inputs, job, report, study.FILES.read_file, __doc__)
