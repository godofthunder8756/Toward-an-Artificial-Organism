"""Check whether the two P7be mechanism cases survive a learned world reader."""

import json
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients, read_runs
from live_continuing_addressed_reliability import samples
from live_shared_world_reliance import SharedWorldReliance, world_read
from live_stationary_paid_assessment import StationaryAssessment
import run_p7be_stationary_spending_and_repair as upkeep
import run_p7bf_shared_estimate_world_earnings as world


study = upkeep.study
CASES = (('SCHEDULED', 6544, 416), ('ACQUIRED', 6555, 513))


def transfer(life, parts, foundation, heads, mode, looked_up, selected):
    state, offer, booked, eligible = upkeep.intake(life, parts, foundation.controller, mode)
    if not eligible[selected]:
        raise ValueError('The archived case did not reproduce its earned offer')
    normal = upkeep.replay_work

    def physical_replay(carrier, controller, frame, held, use):
        with world_read(frame.offer['earlier'], frame.payment['world_weight'], use):
            return normal(carrier, controller, frame, held, use)

    result = {}
    for arm in world.ARMS:
        loop = SharedWorldReliance(foundation, heads.get(arm), arm)
        history = loop.rollout(life, state, offer, booked, eligible, upkeep.PHASES)
        with patch.object(upkeep, 'replay_work', physical_replay):
            stages = [upkeep.intervene(life, loop, history, p - upkeep.PHASES[0], booked, eligible) for p in upkeep.DECISIONS]
        linked = bool(upkeep.chain_links(stages)['linked'][selected])
        returns = [{'decision': p, 'probe': int(s['renewed_at'][selected]), 'joint': bool(s['joint'][selected])}
                   for p, s in zip(upkeep.DECISIONS, stages, strict=True) if s['returned'][selected]]
        if arm == 'FIXED':
            original_link, original_returns = looked_up
            if (linked, returns) != (original_link, original_returns):
                raise ValueError('The fixed world reader failed to reproduce the archived upkeep loop')
        external = []
        for phase in world.DECISIONS:
            i = phase - upkeep.PHASES[0]
            stats = world.trace(life, loop, *history[i - 1:i + 2], booked, eligible)
            if stats['action'][selected]:
                external.append({'phase': phase, 'changed_earnings': bool(stats['earned'][selected]),
                                 'paid_return': bool(stats['feedback'][selected])})
        result[arm] = {'linked': linked, 'maintenance_returns': returns, 'external_effects': external}
    return result


def main():
    spec = next(r for r in upkeep.inputs() if r[1]['seed'] == 6306)
    args, _, options, parts = study.signed.prepare(*spec[:-7])
    acquisition, timed, evaluation, reliance, measured, _, _ = spec[-7:]
    _, _, repair, _, motor = parts
    previous = coefficients(study.FILES.read_file(reliance['archive']), 'fit', ('ASSESS',))['ASSESS']
    controller = study.Controller(study.previous.prior_heads(timed), study.previous.recurring.fitted(acquisition),
                                  study.reliance.inherited_heads(evaluation), previous, repair, motor)
    measurement = study.FILES.read_file(measured['archive'])
    monitor = (coefficients(measurement, 'risk', study.evaluator.HEADS),
               coefficients(measurement, 'risk', ('TAGGED',))['TAGGED'])
    original = next(r for r in read_runs(upkeep.OUT) if r['seed'] == args[0])
    archive = study.FILES.read_file(original['archive'])
    fits = coefficients(archive, 'fit', ('DIRECT', 'MOTOR'))
    foundation = StationaryAssessment(controller, monitor, fits['DIRECT'], fits['MOTOR'], 'DIRECT')
    trained = next(r for r in read_runs(world.OUT) if r['seed'] == args[0])
    heads = coefficients(study.FILES.read_file(trained['archive']), 'fit', ('ASSESS', 'DIRECT'))
    result = []
    for mode, offset, row in CASES:
        prefix = f'MATCHED_{mode}_'
        pos = int(np.searchsorted(archive[prefix + 'offset'], offset))
        direct = prefix + 'DIRECT_'
        original_returns = [{'decision': p, 'probe': int(archive[f'{direct}{p}_renewed_at'][row]),
                             'joint': bool(archive[f'{direct}{p}_joint'][row])}
                            for p in upkeep.DECISIONS if archive[f'{direct}{p}_returned'][row]]
        expected = (bool(archive[direct + 'linked'][row]), original_returns)
        for life in samples(args, False, [offset], *options, last_phase=21):
            end = pos + life.initial.size
            if pos <= row < end:
                evidence = transfer(life, parts, foundation, heads, mode, expected, row - pos)
                result.append({'seed': args[0], 'booking': mode, 'offset': offset, 'controllers': evidence})
            pos = end
    if len(result) != len(CASES):
        raise ValueError('An archived transfer case was absent')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
