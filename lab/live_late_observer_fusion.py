"""Interpret the unchanged terminal register measurement through a forward observer."""

from unittest.mock import patch

import numpy as np

import run_p6zr_signed_observer_self_correction as correction


physical, model = correction.physical, correction.model
AMENDMENT_NOISE = .025


def estimate(inputs, increment, observed_read, read_scale, variances, mode):
    command, confirmation = inputs['command'], inputs['confirmation']
    if mode == 'RAW':
        return observed_read
    if mode == 'TARGET':
        return model.estimate_offset(inputs, variances)
    if mode == 'DIRECT':
        first, variance = confirmation, model.CONFIRMATION**2
    else:
        sensor = command if mode == 'REPLACED' else confirmation
        first, variance = model.estimated_state(command, sensor, np.ones(len(command), bool), observed=mode != 'PLANNED')
    forecast = (first + increment).clip(-.85, .85)
    if mode == 'FORECAST':
        return forecast
    process = variance + (increment != 0.) * AMENDMENT_NOISE**2
    measurement = (np.where(inputs['precision'], .14, .025) / read_scale)**2
    gain = process / (process + measurement)
    return forecast + gain * (observed_read - forecast)


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, variances, mode, donor):
    parent, contest, midpoint = physical.parent, physical.contest, physical.midpoint
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    component, precision, noise = contest.manifest(seed, offset, size, shifted)
    first_cache, offered, _, _ = midpoint.midpoint_manifest(seed, offset, precision, shifted)
    panel = np.full(size, offset)
    port, *_ = parent.dual.mechanisms(seed, panel, 33500 if shifted else 33400, shifted)
    axes = parent.witness_axes(seed, config[1])
    address = component + 2
    drops = np.stack((np.where(first_cache, address, contest.CACHE), np.where(first_cache, contest.CACHE, address)))
    attenuation = midpoint.read_scale(drops, component, offered)[np.arange(size), component].astype(np.float32)
    pending = np.empty(0, dtype=int)
    memory = {key: np.zeros(size, dtype=dtype) for key, dtype in (
        ('command', np.float32), ('confirmation', np.float32), ('prior', np.float32), ('pulse', np.float32),
        ('offered', bool), ('precision', bool), ('first_cache', bool), ('reserve', bool))}
    increments = np.zeros(size, dtype=np.float32)
    stored = np.zeros(size, dtype=bool)
    visited = np.zeros(size, dtype=bool)
    adc = np.full(size, np.nan, dtype=np.float32)
    delivered = adc.copy()
    base_trace, base_manifest = streaming.batch_trace, contest.manifest

    def manifest(s, off, count, shift):
        if (s, off, count, shift) != (seed, offset, size, shifted):
            return base_manifest(s, off, count, shift)
        return component, precision, noise

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Forward(base):
            def handle_midpoint(self, state, ids):
                nonlocal pending
                reserve = (state @ axes[:, 4]).numpy() > .275
                pending = ids[offered[ids] & ~(reserve & port['open'][ids])]
                result = super().handle_midpoint(state, ids)
                pending = np.empty(0, dtype=int)
                return result

            def decide_late(self, state, ids, first_contacts, early_permission):
                use = stored[ids]
                chosen = ids[use]
                if np.any(visited[chosen]):
                    raise ValueError('A terminal read was delivered twice')
                column = component[chosen]
                projection = (state @ axes[:, [2, 3, 5]])[use, column].numpy()
                scale = attenuation[chosen]
                raw = (projection + noise[chosen, column]) / scale
                retained = {key: values[chosen] for key, values in memory.items()}
                fused = estimate(retained, increments[chosen], raw, scale, variances, mode).clip(-.85, .85)
                adc[chosen] = raw
                delivered[chosen] = fused
                visited[chosen] = True
                if mode != 'RAW':
                    # The frozen carrier uses (projection + residual) / scale at this interface.
                    noise[chosen, column] = scale * fused - projection
                return super().decide_late(state, ids, first_contacts, early_permission)

        with patch.object(streaming, 'Carrier', Forward):
            return base_trace(*args, **kwargs)

    def amend(data):
        if len(pending) != len(data['prior']) or not np.array_equal(precision[pending], data['precision']):
            raise ValueError('The forward observer lost correspondence with the actual write')
        delta = correction.proposed(data, variances, 'SELF_MODEL')[0]
        for key, values in memory.items():
            values[pending] = data[key]
        increments[pending] = delta
        stored[pending] = True
        return delta

    with patch.object(streaming, 'batch_trace', trace), patch.object(contest, 'manifest', manifest):
        tape = physical.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, amend, donor)
    cal = tape['calibration'][np.flatnonzero(visited), component[visited]]
    if (not np.array_equal(visited, correction.eligible(tape)) or not np.array_equal(visited, stored)
            or not np.array_equal(increments, tape['amendment'])
            or not np.allclose(cal, delivered[visited], atol=3e-6, rtol=0.)):
        raise ValueError('The late observer did not preserve the physical write and read delivery')
    return tape | {'raw_adc': adc, 'delivered': delivered, 'read_scale': attenuation}
