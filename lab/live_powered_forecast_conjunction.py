"""Reroute a physical forecast contact in the live recurrent upkeep circuit."""

from unittest.mock import patch

import numpy as np
import torch

import live_selective_recurrent_upkeep as upkeep


memory, physical = upkeep.memory, upkeep.physical
STEP = physical.timed.STEP_DECAY
GATE = .2


def split_axes(axes, seed):
    rng = torch.Generator().manual_seed(seed + 85903)
    extra = torch.randn((axes.shape[0], 2), generator=rng)
    orthogonal = extra - axes @ (axes.T @ extra)
    basis, _ = torch.linalg.qr(orthogonal)
    return basis[:, 0], basis[:, 1]


def forecast_fusion(carried, measured, scale, precision, attenuation):
    _, sequential = memory.model.estimated_state(0., 0., np.ones(len(carried), bool))
    prior_var = sequential + memory.fusion.AMENDMENT_NOISE**2 + (memory.ADC_SD / (memory.GAIN * attenuation))**2
    read_var = (np.where(precision, .14, .025) / scale)**2
    return carried + prior_var / (prior_var + read_var) * (measured - carried)


def integrity_residual(forecast, measurement, scale, precision):
    nominal_read = np.where(precision, .14, .025) / scale
    nominal_expected = (memory.ADC_SD / memory.GAIN)**2 + .025**2
    return np.abs(measurement - forecast) / np.sqrt(nominal_expected + nominal_read**2)


def integrity_decision(evidence):
    return evidence['standardized_residual'] > 1.65


def batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, schedule, donor, mode, rescue=None):
    parent, contest, midpoint = physical.parent, physical.contest, physical.midpoint
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    component, precision, noise = contest.manifest(seed, offset, size, shifted)
    first_cache, offered, _, _ = midpoint.midpoint_manifest(seed, offset, precision, shifted)
    stream = 33500 if shifted else 33400
    port, *_ = parent.dual.mechanisms(seed, np.full(size, offset), stream, shifted)
    axes = parent.witness_axes(seed, cfg[1])
    analog = axes[:, 4]
    digital, dummy = split_axes(axes, seed)
    frame = axes.clone()
    cut = mode in ('CUT', 'RESCUE', 'CUT_RAW')
    if cut:
        frame[:, 4] = dummy
    attenuation = STEP if cut else 1.
    address = component + 2
    drops = np.stack((np.where(first_cache, address, contest.CACHE), np.where(first_cache, contest.CACHE, address)))
    scale = midpoint.read_scale(drops, component, offered)[np.arange(size), component].astype(np.float32)
    adc = np.random.default_rng(np.random.SeedSequence([seed, offset, stream, 85361])).normal(
        0., memory.ADC_SD, size).astype(np.float32)
    audit = {k: np.full(size, np.nan, dtype=np.float32) for k in (
        'analog_written', 'analog_held', 'digital_written', 'digital_held', 'sensor', 'forecast_read', 'raw_adc', 'delivered',
        'integrity_residual')}
    audit['legacy_risk_before'] = np.full(size, np.nan)
    slot9_alarm = np.zeros(size, dtype=bool)
    reached = np.zeros(size, dtype=bool)
    worn = np.zeros(size, dtype=np.int8)
    pending_write = np.empty(0, dtype=int)
    pending_power = None
    payload = np.empty(0, dtype=np.float32)
    initial_trace = streaming.batch_trace
    forecast_base = None
    base_manifest, base_retained = contest.manifest, contest.retained
    base_posterior = upkeep.posterior

    def manifest(s, off, count, shift):
        if (s, off, count, shift) != (seed, offset, size, shifted):
            return base_manifest(s, off, count, shift)
        return component, precision, noise

    def retained(state, contacts, original, drops, wear):
        nonlocal pending_power
        if pending_power is None:
            return base_retained(state, contacts, original, drops, wear)
        rows = pending_power
        pending_power = None
        if len(state) != len(rows) or np.any(worn[rows]) or not torch.equal(original, axes):
            raise ValueError('The forecast contact transfer left the intended physical window')
        held = base_retained(state, contacts, frame, drops, wear)
        a = held @ analog
        d = held @ digital
        audit['analog_held'][rows], audit['digital_held'][rows] = a.numpy(), d.numpy()
        worn[rows] += 1
        # Sum the compensated digital and surviving analog signals before the same ADC.
        return held - d[:, None] * digital + (d / STEP)[:, None] * analog

    def forecast_trace(*args, **kwargs):
        base = streaming.Carrier

        class PoweredForecast(base):
            def handle_midpoint(self, state, rows):
                nonlocal pending_write, pending_power, payload
                symbols = memory.decode((state @ analog).numpy(), .55)
                mask = offered[rows] & ~((symbols == 1) & port['open'][rows])
                pending_write = rows[mask]
                update = super().handle_midpoint(state, rows)
                if len(pending_write) != len(payload) or pending_power is not None:
                    raise ValueError('The analog forecast did not originate from this midpoint write')
                signal = np.zeros(len(rows), dtype=np.float32)
                signal[mask] = memory.GAIN * payload
                symbol = memory.SYMBOL * symbols.astype(np.float32)
                audit['analog_written'][rows], audit['digital_written'][rows] = signal, symbol
                pending_write = np.empty(0, dtype=int)
                payload = np.empty(0, dtype=np.float32)
                pending_power = rows
                return (update + (torch.from_numpy(signal) - update @ analog)[:, None] * analog
                        + (torch.from_numpy(symbol) - update @ digital)[:, None] * digital
                        - (update @ dummy)[:, None] * dummy)

            def decide_late(self, state, rows, first_contacts, early_permission):
                contents = (state @ analog).numpy()
                measurement = contents + adc[rows]
                symbols = memory.decode(measurement, memory.SYMBOL)
                keep = offered[rows] & ~((symbols == 1) & port['open'][rows])
                chosen = rows[keep]
                column = component[chosen]
                measured = (measurement[keep] - memory.SYMBOL * symbols[keep]) / (memory.GAIN * attenuation)
                carried = measured if rescue is None else rescue[chosen]
                actual = (state @ axes[:, [2, 3, 5]])[keep, column].numpy()
                read = (actual + noise[chosen, column]) / scale[chosen]
                estimate = memory.fuse(carried, read, scale[chosen], precision[chosen], 'FULL').clip(-.85, .85)
                audit['sensor'][chosen], audit['forecast_read'][chosen] = measured, carried
                audit['raw_adc'][chosen], audit['delivered'][chosen] = read, estimate
                noise[chosen, column] = scale[chosen] * estimate - actual
                decoded = False

                def decode(signal, disturbance, halted):
                    nonlocal decoded
                    if decoded or halted or not np.allclose(signal + disturbance, measurement, atol=6e-6, rtol=0.):
                        raise ValueError('The digital and analog forecasts did not share the original ADC')
                    decoded = True
                    return memory.decode(signal + disturbance, memory.SYMBOL) + 1

                with patch.object(parent.memory, 'decode', decode):
                    output = super().decide_late(state, rows, first_contacts, early_permission)
                if not decoded:
                    raise ValueError('The actual ledger digit was not dispatched')
                return output

        with patch.object(streaming, 'Carrier', PoweredForecast):
            return forecast_base(*args, **kwargs)

    def amend(data):
        nonlocal payload
        if len(pending_write) != len(data['prior']) or not np.array_equal(precision[pending_write], data['precision']):
            raise ValueError('The forecast was encoded on the wrong physical write')
        delta = memory.correction.proposed(data, variance, 'SELF_MODEL')[0]
        payload = memory.forecast(data, delta, variance, 'FULL').astype(np.float32)
        return delta

    def integrity_trace(*args, **kwargs):
        original = streaming.Carrier

        class IntegrityGate(original):
            def read(self, ids):
                seen = []

                def record(forecast, measured, scale, precision, mode):
                    seen.append({'forecast': forecast, 'measurement': measured, 'scale': scale, 'precision': precision,
                                 'standardized_residual': integrity_residual(forecast, measured, scale, precision)})
                    return base_posterior(forecast, measured, scale, precision, mode)

                with patch.object(upkeep, 'posterior', record):
                    repair, risk, shadow, shadow_risk = super().read(ids)
                relevant = np.isfinite(audit['forecast_read'][ids])
                chosen = ids[relevant]
                if len(chosen) == 0:
                    if seen:
                        raise ValueError('A report had an integrity reading beyond its causal path')
                    return repair, risk, shadow, shadow_risk
                if len(seen) != 1 or len(seen[0]['forecast']) != len(chosen) or np.any(reached[chosen]):
                    raise ValueError('The live integrity specialist missed the existing readback')
                alarm = integrity_decision(seen[0])
                if alarm.shape != (len(chosen),) or alarm.dtype != np.bool_:
                    raise ValueError('The integrity specialist did not return one decision per physical read')
                audit['integrity_residual'][chosen] = seen[0]['standardized_residual']
                audit['legacy_risk_before'][chosen] = risk[relevant]
                slot9_alarm[chosen], reached[chosen] = alarm, True
                if mode != 'UNGATED':
                    risk = risk.copy()
                    active = np.flatnonzero(relevant)[alarm]
                    risk[active] = np.maximum(risk[active], GATE)
                return repair, risk, shadow, shadow_risk

        with patch.object(streaming, 'Carrier', IntegrityGate):
            return initial_trace(*args, **kwargs)

    def forecast_batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, old_mode, donor):
        nonlocal forecast_base
        forecast_base = streaming.batch_trace
        with (patch.object(streaming, 'batch_trace', forecast_trace), patch.object(contest, 'manifest', manifest),
              patch.object(contest, 'retained', retained)):
            original = physical.batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, amend, donor)
        return original | {'delivered': audit['delivered']}

    def fuse(carried, measured, scale, precision, old_mode):
        if mode in ('POWERED_RAW', 'CUT_RAW'):
            return measured
        known_scale = attenuation if rescue is None else 1.
        return forecast_fusion(carried, measured, scale, precision, known_scale)

    with (patch.object(streaming, 'batch_trace', integrity_trace), patch.object(memory, 'batch', forecast_batch),
          patch.object(memory, 'fuse', fuse)):
        outcome = upkeep.batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, schedule, donor)
    eligible = memory.correction.eligible(outcome)
    if (pending_power is not None or not np.all(worn == 1) or not np.array_equal(reached, eligible)
            or not np.array_equal(outcome['decoded'], outcome['upkeep'])
            or not np.allclose(audit['analog_held'], attenuation * audit['analog_written'], atol=6e-6, rtol=0.)
            or not np.allclose(audit['digital_held'], STEP * audit['digital_written'], atol=6e-6, rtol=0.)):
        raise ValueError('Paid forecast isolation or live report dispatch failed its physical audit')
    return outcome | audit | {'integrity_alarm': slot9_alarm, 'powered_analog': np.full(size, not cut), 'read_scale': scale}
