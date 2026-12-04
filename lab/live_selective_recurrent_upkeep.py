"""Run the recurrent observer with a row-local spend or retain decision."""

from unittest.mock import patch

import numpy as np
import torch

from live_recurrent_observer_upkeep import PRICE, command, memory, physical, posterior


def batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, schedule, donor):
    parent, contest, midpoint = physical.parent, physical.contest, physical.midpoint
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    component, precision, _ = contest.manifest(seed, offset, size, shifted)
    first_cache, offered, _, _ = midpoint.midpoint_manifest(seed, offset, precision, shifted)
    stream = 33500 if shifted else 33400
    port, _, truth, *_ = parent.dual.mechanisms(seed, np.full(size, offset), stream, shifted)
    axes = parent.witness_axes(seed, cfg[1])
    address = component + 2
    ledger_axis = axes[:, 4]
    drops = np.stack((np.where(first_cache, address, contest.CACHE), np.where(first_cache, contest.CACHE, address)))
    drop_again = drops[0]
    scale8 = midpoint.read_scale(drops, component, offered)[np.arange(size), component].astype(np.float32)
    scale9 = (scale8 * np.where(first_cache, physical.timed.STEP_DECAY, 1.)).astype(np.float32)
    slot8_ledger_noise = np.random.default_rng(np.random.SeedSequence([seed, offset, stream, 85361])).normal(
        0., memory.ADC_SD, size).astype(np.float32)
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85803]))
    ref_sd = np.where(precision, .24 if shifted else .18, .11 if shifted else .08)
    target = truth[np.arange(size), component].numpy() + rng.normal(0., ref_sd).astype(np.float32)
    actuator = rng.normal(0., .04 if shifted else .025, size).astype(np.float32)
    cal_sd = np.where(precision, .17 if shifted else .14, .035 if shifted else .025)
    cal_noise = rng.normal(0., cal_sd).astype(np.float32)
    ledger_noise = rng.normal(0., memory.ADC_SD, size).astype(np.float32)
    coin = np.random.default_rng(np.random.SeedSequence([seed, offset, 85815])).random(size)
    contacts = torch.zeros((size, axes.shape[0]), dtype=torch.bool)
    names = ('slot8_estimate', 'new_reference', 'issued', 'before_upkeep', 'after_upkeep', 'encoded_prediction',
             'actual_at_read', 'forecast_input', 'confirmation_input', 'revised_estimate', 'schedule_raw', 'schedule_ledger')
    audit = {k: np.full(size, np.nan, dtype=np.float32) for k in names}
    work = np.zeros((size, 4), dtype=np.int8)
    advanced = np.zeros(size, dtype=bool)
    base_trace, base_fuse, wear = streaming.batch_trace, memory.fuse, parent.memory.retained_wear

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class RecurrentUpkeep(base):
            def decide_late(self, state, rows, first_contacts, early_permission):
                sensed_ledger = (state @ ledger_axis).numpy() + slot8_ledger_noise[rows]
                symbol = memory.decode(sensed_ledger, memory.SYMBOL)
                eligible = offered[rows] & ~((symbol == 1) & port['open'][rows])
                chosen = rows[eligible]
                inputs = []

                def capture(carried, raw, scale, noise, variant):
                    fused = base_fuse(carried, raw, scale, noise, variant).clip(-.85, .85)
                    inputs.append((carried, raw, fused))
                    return fused

                with patch.object(memory, 'fuse', capture):
                    outgoing = super().decide_late(state, rows, first_contacts, early_permission)
                if len(inputs) != 1 or len(inputs[0][0]) != len(chosen) or np.any(work[chosen, 0]):
                    raise ValueError('The second upkeep action lost its own live sensing event')
                carried, raw, fused = inputs[0]
                estimate = fused.astype(np.float32)
                before = ((state @ axes[:, [2, 3]])[eligible, component[chosen]].numpy() / scale8[chosen])
                data = {'estimate': estimate, 'reference': target[chosen], 'raw': raw, 'carried': carried,
                        'scale': scale8[chosen], 'precision': precision[chosen], 'coin': coin[chosen]}
                selected = np.broadcast_to(schedule(data), (len(chosen),))
                if selected.dtype != np.bool_:
                    raise ValueError('The upkeep rule must choose whether to spend one actuator token')
                self.pending = chosen, symbol[eligible], estimate, before, selected
                contacts[chosen] = first_contacts[eligible].bool()
                audit['slot8_estimate'][chosen] = fused
                audit['schedule_raw'][chosen], audit['schedule_ledger'][chosen] = raw, carried
                return outgoing

            def observe(self, ids, slots, observations):
                latest = ids[slots == 9]
                readers = latest[work[latest, 0] == 1]
                retained, vectors = None, None
                if len(readers):
                    if np.any(advanced[readers]) or not torch.all(contacts[readers].sum(1) == 6):
                        raise ValueError('The third physical window did not inherit one installed contact map')
                    maintained = contest.retained(self.h[readers], contacts[readers], axes, drop_again[readers], wear)
                    vectors = axes[:, address[readers]].T
                    retained = torch.column_stack(((maintained * vectors).sum(1), maintained @ ledger_axis))
                    advanced[readers] = True
                    work[readers, 3] = 5
                self.pending = None
                result = super().observe(ids, slots, observations)
                if retained is not None:
                    state = self.h[readers]
                    self.h[readers] = (state + (retained[:, 0] - (state * vectors).sum(1))[:, None] * vectors
                                       + (retained[:, 1] - state @ ledger_axis)[:, None] * ledger_axis)
                if self.pending is not None:
                    chosen, symbol, estimate, before, selected = self.pending
                    self.pending = None
                    delta = np.where(selected, command(estimate, target[chosen]), 0.)
                    realized = before.copy()
                    realized[selected] = (before[selected] + delta[selected] + actuator[chosen[selected]]).clip(-.85, .85)
                    predicted = (estimate + delta).clip(-.85, .85)
                    state = self.h[chosen]
                    directions = axes[:, address[chosen]].T
                    payload = memory.SYMBOL * symbol + memory.GAIN * predicted
                    self.h[chosen] = (state + (torch.from_numpy(realized * scale8[chosen]) - (state * directions).sum(1))[:, None] * directions
                                      + (torch.from_numpy(payload.astype(np.float32)) - state @ ledger_axis)[:, None] * ledger_axis)
                    work[chosen, 0] = 1
                    work[chosen, 1] = selected
                    audit['new_reference'][chosen], audit['issued'][chosen] = target[chosen], delta
                    audit['before_upkeep'][chosen], audit['after_upkeep'][chosen] = before, realized
                    audit['encoded_prediction'][chosen] = payload
                return result

            def read(self, ids):
                chosen = ids[advanced[ids]]
                if len(chosen) == 0:
                    return super().read(ids)
                if np.any(work[chosen, 2]):
                    raise ValueError('The second recommendation read a physical ADC twice')
                frozen = self.h[chosen].clone()
                vectors = axes[:, address[chosen]].T
                raw = (frozen * vectors).sum(1).numpy()
                ledger_adc = (frozen @ ledger_axis).numpy() + ledger_noise[chosen]
                decoded = memory.decode(ledger_adc, memory.SYMBOL)
                forecast = (ledger_adc - memory.SYMBOL * decoded) / memory.GAIN
                measured = (raw + cal_noise[chosen]) / scale9[chosen]
                estimate = posterior(forecast, measured, scale9[chosen], precision[chosen], 'FULL')
                audit['actual_at_read'][chosen] = raw / scale9[chosen]
                audit['forecast_input'][chosen], audit['confirmation_input'][chosen] = forecast, measured
                audit['revised_estimate'][chosen] = estimate
                work[chosen, 2] = 2
                self.h[chosen] = frozen + (torch.from_numpy(estimate.astype(np.float32)) - torch.from_numpy(raw))[:, None] * vectors
                try:
                    return super().read(ids)
                finally:
                    self.h[chosen] = frozen

        with patch.object(streaming, 'Carrier', RecurrentUpkeep):
            return base_trace(*args, **kwargs)

    with patch.object(streaming, 'batch_trace', trace):
        tape = memory.batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, 'FULL', donor)
    valid = memory.correction.eligible(tape)
    used = work[:, 1] == 1
    expected = np.column_stack((valid, valid & used, 2 * valid, 5 * valid))
    if not np.array_equal(work, expected) or not np.array_equal(advanced, valid):
        raise ValueError(f'Mismatched recurrent upkeep work {work.sum(0)} versus {expected.sum(0)}')
    if not np.allclose(audit['slot8_estimate'][valid], tape['delivered'][valid], atol=3e-6, rtol=0.):
        raise ValueError('The second action did not use the original sensor event')
    error = np.max(np.abs(audit['actual_at_read'][valid] - audit['after_upkeep'][valid]), initial=0.)
    if not np.isfinite(error) or error > 5e-6:
        raise ValueError(f'The observed register failed to match its actual amendment across wear ({error:.8g})')
    skipped = valid & ~used
    if not np.array_equal(audit['after_upkeep'][skipped], audit['before_upkeep'][skipped]):
        raise ValueError('A skipped upkeep received a physical write or its noise')
    return tape | audit | {'recurrent_work': work, 'closing_scale': scale9, 'spent_upkeep': used}
