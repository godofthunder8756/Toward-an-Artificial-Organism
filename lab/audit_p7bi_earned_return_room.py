"""Follow all affordable probe opportunities in the archived reserve screen."""

from concurrent.futures import ProcessPoolExecutor
import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from audit_p7bg_earned_trace import for_row, foundation_for, next_offer, renewal_stages
from live_continuing_addressed_reliability import samples
from live_shared_world_reliance import SharedWorldReliance, WEIGHTS, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7bi_earned_reserve_preflight as experiment


previous = experiment.previous
world, upkeep, study = previous.world, previous.upkeep, previous.study


def inspect_offer(life, loop, history, frame, booked, eligible, selected, earned, probes):
    branches = []
    for weight in WEIGHTS:
        viewed = np.broadcast_to(weight, frame.offer['earlier'].shape)
        current = loop.step(life, frame.state, frame.offer, frame.phase, booked, eligible, override_weights=viewed)
        study.signed.check_same(frame.payment, current.payment, ('choice', 'command', 'purchase', 'world_raw', 'world_options'),
                                'The supplied world reading changed current maintenance')
        ready, quote = next_offer(life, current)
        branches.append((current, loop.step(life, ready, quote, frame.phase + 1, booked, eligible)))
    results = []
    for index, (current, probe) in enumerate(branches):
        chosen = selected & earned[:, index] & probes[:, index]
        got = current.payment['earned_token'].astype(bool)
        np.testing.assert_array_equal(got[selected], earned[selected, index])
        if not chosen.any():
            continue
        np.testing.assert_array_equal(probe.payment['bought'][chosen], True)
        matched = np.zeros_like(chosen)
        for other, (world_alt, cheaper) in enumerate(branches):
            compare = chosen & ~earned[:, other] & ~cheaper.payment['bought']
            if not compare.any():
                continue
            bank, alternative = [r.offer['balance'] for r in (probe, cheaper)]
            first, second = [r.payment['choice'] for r in (probe, cheaper)]
            rescue = world.choice_at_balance(loop, cheaper, bank, booked, eligible)
            exchange = world.choice_at_balance(loop, probe, alternative, booked, eligible)
            matched |= world.bank_mediates(compare, bank, alternative, first, second, rescue, exchange)
        record = world.returned_record(life, loop, probe, matched, eligible)
        received = dict.fromkeys(('wire', 'motor_error', 'address', 'observed', 'alternate'), record)
        if record.any():
            ready, quote = next_offer(life, probe)
            future = loop.rollout(life, ready, quote, booked, eligible, range(frame.phase + 2, frame.phase + 5))
            prefix = history[:frame.phase - upkeep.PHASES[0]]
            received = previous.received(life, loop, [*prefix, current, probe, *future], frame.phase, record, booked, eligible)
        inherited = chosen & (frame.payment['world_weight'] == current.payment['world_weight']).all(1)
        native = inherited & received['address']
        detail = {}
        if native.any():
            stages = renewal_stages(life, loop, [*prefix, current, probe, *future],
                                    frame.phase + 2 - upkeep.PHASES[0], booked, eligible, native)
            detail = {j: for_row(stages, j) for j in np.flatnonzero(native)}
        results.extend({'row': int(j), 'reading': index, 'inherited_reading': bool(inherited[j]),
                        'earlier_paid_rounds': [item.phase for item in history if item.phase < frame.phase and item.payment['bought'][j]],
                        'world_action': int(current.payment['world_choice'][j]), 'first_address': int(probe.payment['address'][j]),
                        'bank_mediated': bool(matched[j]), 'assessment_return': bool(record[j]),
                        'inherited_renewal': detail.get(j), **{key: bool(v[j]) for key, v in received.items()}}
                       for j in np.flatnonzero(chosen))
    return results


def intake_world_effect(life, loop, parts, context, history, phase, use, booked, eligible):
    original, booking, _, ordinary, _ = parts
    dispatch = study.shared.step
    write = life.update_witness

    def retain(carrier, payment, path):
        np.testing.assert_array_equal(payment['bought'][use], True)
        return write(carrier, payment | {'bought': payment['bought'] & ~use}, path)

    def stop_write(carrier, incoming, round_id, work, *args, **kwargs):
        if round_id != 9:
            return dispatch(carrier, incoming, round_id, work, *args, **kwargs)
        with patch.object(life, 'update_witness', retain):
            return dispatch(carrier, incoming, round_id, work, *args, **kwargs)

    with patch.object(study.shared, 'step', stop_write):
        after, _, _, bought, _ = loop.controller.before_decision(life, original, booking, ordinary, context)
    np.testing.assert_array_equal(bought[use], True)
    cut = life.age(after, upkeep.PHASES[0])
    index = phase - upkeep.PHASES[0]
    fields = ('choice', 'bought', 'command', 'world_choice', 'earned_token', 'next_balance', 'raw', 'input_adc')
    for frame in history[:index]:
        shadow = np.where(use, life.read_witness(cut), life.read_witness(frame.state))
        held = life.write_witness(frame.state, shadow)
        with world_read(frame.offer['earlier'], frame.payment['world_weight'], eligible):
            after, payment = upkeep.replay_work(life, loop.controller, frame, held, eligible)
        study.signed.check_same(frame.payment, payment, fields, 'Holding the intake witness changed fixed work')
        cut = life.age(after, frame.phase + 1)

    current = history[index]
    stored = life.read_witness(current.state)
    held = life.write_witness(current.state, np.where(use, life.read_witness(cut), stored))
    saved = life.write_witness(held, stored)
    (_, alternate, recovered), paired = upkeep.paired_read(life, (current.state, held, saved), phase, current.offer['elapsed'])
    np.testing.assert_array_equal(paired[use], True)

    def response(offer):
        estimate = np.where(use[:, None, None], loop.assess(offer), current.assessment)
        cue = current.offer | {'witness': np.where(use, offer['witness'], current.offer['witness'])}
        changed = loop.step(life, current.state, current.offer, phase, booked, eligible, world=estimate, world_cue=cue)
        return estimate, changed.payment

    estimate, changed = response(alternate)
    _, restore = response(recovered)
    study.signed.check_same(current.payment, restore, ('choice', 'earned_token', 'world_choice', 'world_weight'),
                            'Restoring the intake witness did not recover the world decision')
    study.signed.check_same(current.payment, changed, ('choice', 'command', 'world_options', 'world_raw'),
                            'The world-only intervention changed maintenance')
    detail = {'source': np.full(len(use), 9), 'witness_without_record': alternate['witness'],
              'assessment_delta': np.abs(estimate - current.assessment).max(axis=(1, 2)),
              'world_choice_without_record': changed['world_choice'], 'earned_without_record': changed['earned_token']}
    charge = life.read_witness(history[0].state)
    for label, value in (('initial_amplitude', charge), ('opposite_tag', -charge)):
        substitute = life.write_witness(current.state, np.where(use, value, stored))
        (_, view), paired = upkeep.paired_read(life, (current.state, substitute), phase, current.offer['elapsed'])
        np.testing.assert_array_equal(paired[use], True)
        risk, outcome = response(view)
        fields = ('choice', 'command', 'world_options', 'world_raw', 'actual')
        study.signed.check_same(current.payment, outcome, fields, 'The amplitude contrast changed another consumer')
        detail.update({f'{label}_assessment_delta': np.abs(risk - current.assessment).max(axis=(1, 2)),
                       f'{label}_world_choice': outcome['world_choice'], f'{label}_earnings': outcome['earned_token'],
                       f'{label}_weights': outcome['world_weight']})
    return detail


def replay(spec, source, allocator, summary):
    args, options, parts, base = foundation_for(spec, source)
    if (allocator['lineage'], summary['lineage']) != (source['lineage'], source['lineage']):
        raise ValueError('The development archive, world reader and allocator must share their physical lineage')
    fitting = coefficients(study.FILES.read_file(allocator['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    world_fit = coefficients(study.FILES.read_file(source['archive']), 'fit', ('LONG',))['LONG']
    body = StationaryAssessment(base.controller, base.monitor, fitting, base.repair_model, 'DIRECT')
    loop = SharedWorldReliance(body, world_fit, 'ASSESS')
    tape = study.FILES.read_file(summary['archive'])
    cases = []
    for law, shifted in study.relay.LAWS:
        earnings, probes = [tape[f'{law}_{key}'] for key in ('earned', 'extra_probe')]
        wanted = ~earnings.all(1) & (earnings & probes).any(1)
        offset_in_tape = 0
        checked = 0
        for life in samples(args, shifted, experiment.SCREEN, *options, last_phase=19):
            context = previous.learned.development_context(life)
            start, quote, booked, eligible = upkeep.intake(life, parts, loop.controller, context)
            if not eligible.any():
                continue
            history = loop.rollout(life, start, quote, booked, eligible, range(10, 15))
            positions = np.flatnonzero(eligible)
            for frame in history[::2]:
                rows = slice(offset_in_tape, offset_in_tape + len(positions))
                first = offset_in_tape
                offset_in_tape = rows.stop
                if not wanted[rows].any():
                    continue
                selected = np.zeros_like(eligible)
                selected[positions] = wanted[rows]
                paid, open_probe = [np.zeros((len(eligible), len(WEIGHTS)), dtype=bool) for _ in range(2)]
                paid[positions], open_probe[positions] = earnings[rows], probes[rows]
                mapped = dict(zip(positions.tolist(), range(first, rows.stop), strict=True))
                results = inspect_offer(life, loop, history, frame, booked, eligible, selected, paid, open_probe)
                checked += len({item['row'] for item in results})
                intake_cases = [item for item in results if item['inherited_renewal'] and not item['earlier_paid_rounds']]
                if intake_cases:
                    use = np.zeros_like(eligible)
                    use[[item['row'] for item in intake_cases]] = True
                    effect = intake_world_effect(life, loop, parts, context, history, frame.phase, use, booked, eligible)
                    for item in intake_cases:
                        item['intake_world_effect'] = for_row(effect, item['row'])
                for item in results:
                    row = mapped[item['row']]
                    cases.append(item | {'seed': args[0], 'law': law, 'booking': context, 'phase': frame.phase,
                                         'offset': int(life.initial.tape['offset'][0]), 'row': row})
        if offset_in_tape != len(wanted) or checked != int(wanted.sum()):
            raise ValueError('The original reserve screen opportunities did not all replay')
    return cases


def main():
    rows = {r['seed']: r for r in read_runs(experiment.OUT)}
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(replay, *spec, rows[spec[1]['seed']]) for spec in experiment.inputs()]
        cases = [case for job in jobs for case in job.result()]
    print(json.dumps(cases, indent=2))


if __name__ == '__main__':
    main()
