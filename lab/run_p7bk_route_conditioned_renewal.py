"""Learn when a probe at a changed physical route can improve evaluation."""

from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

from audit_p7aw_earnings_continuation import coefficients
from audit_p7bg_earned_trace import foundation_for, next_offer, renewal_stages
from live_route_conditioned_probe import RENEWAL_SCORE, RouteConditionedProbe, crossed_balance
from live_shared_world_reliance import SharedWorldReliance
from live_stationary_paid_assessment import StationaryAssessment, allocator_features
import run_p7bj_paid_witness_protection as carrier
from tools.engineering_run import run


study, previous, upkeep = carrier.study, carrier.previous, carrier.upkeep
OUT = Path('p7bk_route_conditioned_renewal/discovery')
SOURCES = ('../docs/P7BK_ROUTE_CONDITIONED_RENEWAL_PROTOCOL.md', 'run_p7bk_route_conditioned_renewal.py',
           'live_route_conditioned_probe.py', 'test_p7bk_route_conditioned_renewal.py', str(carrier.OUT / 'raw.json'), *carrier.SOURCES)
DEVELOP, SCHEDULED, ACQUIRED = range(6970, 6982), range(7000, 7006), range(7010, 7068)
TARGET = 44
ARMS = ('ROUTED', 'POOLED', 'MEAN', 'FROZEN')
PHASES = range(10, 22)
DECISIONS = previous.previous.DECISIONS
ADDED = ('late_wire', 'late_address', 'late_timing', 'address_either', 'timing_either',
         'strict_address_either', 'strict_timing_either', 'support_address_either', 'support_timing_either')
COUNTS = carrier.COUNTS + ADDED
PATHS = ('original_probe', 'late_wire', 'address_either', 'timing_either', 'strict_address_either',
         'strict_timing_either', 'support_address_either', 'support_timing_either')
METRICS = ('utility', 'earned_token', 'spent', 'witness_protected', 'loss', 'post_route_brier')


def information_gain(loop, quote, suppressed):
    truth = quote['errors']
    intact, removed = [np.square(loop.assess(q) - truth).mean(axis=(1, 2)) for q in (quote, suppressed)]
    return removed - intact


def purchase_gain(life, loop, probe, eligible):
    state, quote = next_offer(life, probe)
    _, without, paired = previous.without_paid_record(life, loop, probe, state, quote, eligible)
    return np.where(paired, information_gain(loop, quote, without), 0.), paired


def train(lives, parts, inherited):
    batches = []
    for life in lives:
        context = previous.learned.development_context(life)
        ready, quote, booked, eligible = upkeep.intake(life, parts, inherited.controller, context)
        if not eligible.any():
            continue
        life.protection, life.eligible = 'WITNESS', eligible
        for frame in inherited.rollout(life, ready, quote, booked, eligible, range(10, 17)):
            affordable = eligible & (frame.offer['balance'] > 0)
            if not affordable.any():
                continue
            branch = previous.work_branch(life, inherited, frame, study.joint.RENEW, booked, eligible)
            value, paired = purchase_gain(life, inherited, branch, eligible)
            use = affordable & paired
            x = allocator_features(frame.offer, frame.assessment, frame.phase, 'DIRECT')
            base = study.predict(x, inherited.foundation.allocator)
            options = np.column_stack((np.zeros(len(x)), np.delete(base, RENEWAL_SCORE, axis=1)))
            margin = options.max(1) - base[:, RENEWAL_SCORE]
            batches.append({'x': x[use], 'rewired': frame.offer['last_switch'][use], 'margin': margin[use], 'gain': value[use]})
    data = study.relay.live.early.concatenate(batches)
    routed = data['rewired']
    if not routed.any() or routed.all():
        raise ValueError('The development tape needs both switched and unchanged funded offers')
    x, gain = data['x'], data['gain'][:, None]
    scale = np.clip(median(np.abs(data['margin'][routed])) / max(1e-6, np.abs(gain[routed]).mean()), 1., 8.)
    ridge = study.chain.study.ridge
    models = {'ROUTED': ridge(x[routed], gain[routed]), 'POOLED': ridge(x, gain)}
    target_mean = float(study.predict(x[routed], models['ROUTED']).mean())
    return models, data, float(scale), target_mean


def one_offer_later(life, loop, history, index, original, booked, eligible):
    found = dict.fromkeys(('late_wire', 'late_address', 'late_timing', 'late_motor'), original)
    if not original.any():
        return found
    phase = history[index].phase
    observed = renewal_stages(life, loop, history, index + 3, booked, eligible, original)
    same = original & (observed['source'] == phase + 1)
    observed_time, _ = previous.directions(observed, same, phase + 1)
    return {'late_wire': same & observed['wire'], 'late_address': same & observed['returned'],
            'late_timing': observed_time, 'late_motor': same & observed['motor_error']}


def evaluate(life, context, parts, base, reader, models, scale, typical):
    state, quote, booked, eligible = upkeep.intake(life, parts, base.controller, context)
    initial = carrier.cut_intake(life, base.controller, parts, context, booked, eligible) if eligible.any() else life.read_witness(state)
    out = {'eligible': eligible, 'booked': booked}
    life.eligible, life.protection = eligible, 'WITNESS'
    for arm in ARMS:
        body = RouteConditionedProbe(base, models.get(arm), typical if arm == 'MEAN' else 0., scale)
        loop = SharedWorldReliance(body, reader, 'ASSESS')
        history = loop.rollout(life, state, quote, booked, eligible, PHASES)
        donor, origin, support = initial, np.where(eligible, 9, -1), np.zeros_like(eligible)
        unprotected = life.read_witness(state)
        for i, frame in enumerate(history[:7]):
            if i:
                measured = carrier.feedback(life, loop, history, i, booked, eligible, donor, origin, support, unprotected)
                delayed = one_offer_later(life, loop, history, i, measured['original_probe'], booked, eligible)
                full = measured['three_consumers'] & delayed['late_motor']
                measured.update(delayed, address_either=measured['address_return'] | delayed['late_address'],
                                timing_either=measured['timing_return'] | delayed['late_timing'],
                                strict_address_either=measured['strict_address'] | (full & delayed['late_address']),
                                strict_timing_either=measured['strict_timing'] | (full & delayed['late_timing']),
                                support_address_either=measured['protection_probe'] & (measured['address_return'] | delayed['late_address']),
                                support_timing_either=measured['protection_probe'] & (measured['timing_return'] | delayed['late_timing']))
                out.update({f'{arm}_{frame.phase}_{k}': v for k, v in measured.items()})
            if eligible.any() and i < 6:
                donor, origin, remains = carrier.source_after(life, loop, frame, donor, origin, support, eligible)
                unprotected = carrier.without_protection(life, loop, frame, unprotected, support, remains, eligible)
                support = remains
        for key in ('utility', 'earned_token', 'spent', 'witness_protected'):
            out[f'{arm}_{key}'] = sum(frame.payment[key].astype(float) for frame in history[:-1])
        out[f'{arm}_loss'] = study.acquired.value(tuple(frame.payment for frame in history[:-1]))
        windows = [eligible & frame.offer['last_switch'] & (frame.offer['balance'] > 0) for frame in history[:-1]]
        paid = [use & frame.payment['bought'] for use, frame in zip(windows, history[:-1], strict=True)]
        values = [np.where(mask, purchase_gain(life, loop, frame, eligible)[0], 0.) if mask.any() else np.zeros(len(eligible))
                  for frame, mask in zip(history[:-1], paid, strict=True)]
        out[f'{arm}_post_route'] = sum(use.astype(int) for use in windows)
        out[f'{arm}_post_route_probe'] = sum(use.astype(int) for use in paid)
        out[f'{arm}_post_route_brier'] = sum(values)
    return out


def assess(data):
    use = data['eligible']
    n = int(use.sum())
    row = {'eligible': n, 'booked': int(data['booked'].sum())}
    for arm in ARMS:
        events = {k: np.stack([data[f'{arm}_{p}_{k}'] for p in DECISIONS]) & use for k in COUNTS}
        paths = {k: int(events[k].any(0).sum()) for k in PATHS}
        counts = {k: int(v.sum()) for k, v in events.items()}
        counts.update({k: int(data[f'{arm}_{k}'][use].sum()) for k in ('post_route', 'post_route_probe')})
        averages = {k: float(data[f'{arm}_{k}'][use].mean()) if n else 0. for k in METRICS}
        row[arm] = counts | averages | {'lives': paths, 'passes': {k: n >= 35 and v > 0 for k, v in paths.items()}}
    return row


def inputs():
    return carrier.reserve.inputs()


def job(spec, world_fit, body_fit, directory=None):
    args, options, parts, base = foundation_for(spec, world_fit)
    if body_fit['lineage'] != world_fit['lineage']:
        raise ValueError('The allocator and reader have different physical lineages')
    work = coefficients(study.FILES.read_file(body_fit['archive']), 'fit', ('IMMEDIATE',))['IMMEDIATE']
    reader = coefficients(study.FILES.read_file(world_fit['archive']), 'fit', ('LONG',))['LONG']
    body = StationaryAssessment(base.controller, base.monitor, work, base.repair_model, 'DIRECT')
    original = SharedWorldReliance(body, reader, 'ASSESS')
    models, training, scale, typical = train(carrier.samples(args, False, DEVELOP, *options, last_phase=17), parts, original)
    archive = {f'dev_{k}': v for k, v in training.items()}
    archive.update({f'fit_{arm}_{key}': v for arm, model in models.items() for key, v in model.items()})
    row = {'seed': args[0], 'lineage': world_fit['lineage'], 'scale': scale, 'mean_gain': typical, 'result': {}}
    with patch.object(carrier.world, 'choice_at_balance', crossed_balance):
        for law, shifted in study.relay.LAWS:
            row['result'][law] = {}
            for context in study.signed.parent.MODES:
                natural = context == 'ACQUIRED'
                lives = carrier.samples(args, shifted, ACQUIRED if natural else SCHEDULED, *options, last_phase=22)

                def score(life):
                    data = evaluate(life, context, parts, body, reader, models, scale, typical)
                    return data, data['eligible']

                parts_sampled = list(previous.learned.plan.sampling.sample_until(lives, score, TARGET if natural else np.inf))
                data = study.relay.live.early.concatenate(parts_sampled)
                row['result'][law][context] = assess(data) | {'offsets': len(np.unique(data['offset']))}
                archive.update({f'{law}_{context}_{k}': v for k, v in data.items()})
                print(f'{args[0]} {law} {context}: {row["result"][law][context]["eligible"]} eligible lives', flush=True)
    if directory is not None:
        row['archive'] = study.FILES.save_file(directory, args[0], 'route_conditioned_renewal', archive)
    return row, archive


def report(rows):
    lines = ['# P7bk information credit after a physical route change', '', f'Audited {len(rows)} substrates.', '']
    for law, _ in study.relay.LAWS:
        for context in study.signed.parent.MODES:
            cells = [r['result'][law][context] for r in rows]
            lines += [f'## {law} {context}', '', f'Eligible lives {sum(c["eligible"] for c in cells)}.', '']
            for arm in ARMS:
                scores = [c[arm] for c in cells]
                lines += [f'### {arm}', '', *(f'{k} {sum(c[k] for c in scores)}.'
                          for k in (*COUNTS, 'post_route', 'post_route_probe')), '',
                          *(f'{k} on {sum(c["passes"][k] for c in scores)}/{len(scores)} substrates.' for k in PATHS), '',
                          *(f'{k} {median(c[k] for c in scores):.6f}.' for k in METRICS), '']
    return '\n'.join(lines)


if __name__ == '__main__':
    run('run_p7bk_route_conditioned_renewal', OUT, SOURCES, inputs, job, report, study.FILES.read_file, __doc__)
