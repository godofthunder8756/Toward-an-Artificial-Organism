"""Put the forward estimate in the carrier's paid ledger and recover it after wear."""

from unittest.mock import patch

import numpy as np
import torch

import live_late_observer_fusion as fusion


correction, model, physical = fusion.correction, fusion.model, fusion.physical
SYMBOL, GAIN, ADC_SD = .90, .25, .04


def decode(observation, spacing):
    return np.rint(observation / spacing).clip(-1, 1).astype(np.int8)


def forecast(data, increment, variance, mode):
    if mode == 'REFERENCE':
        return model.estimate_offset(data, variance)
    command = data['command']
    confirmation = command if mode == 'REPLACED' else data['confirmation']
    state, _ = model.estimated_state(command, confirmation, np.ones(len(command), bool), observed=mode != 'PLANNED')
    return (state + increment).clip(-.85, .85)


def fuse(carried, observed, scale, precision, mode):
    if mode == 'RAW':
        return observed
    if mode == 'FORECAST':
        return carried
    _, variance = model.estimated_state(0., 0., np.ones(len(carried), bool), observed=mode != 'PLANNED')
    prior_var = variance + fusion.AMENDMENT_NOISE**2 + (ADC_SD / GAIN)**2
    read_var = (np.where(precision, .14, .025) / scale)**2
    gain = prior_var / (prior_var + read_var)
    return carried + gain * (observed - carried)


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, variances, mode, donor):
    parent, contest, midpoint = physical.parent, physical.contest, physical.midpoint
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    component, precision, noise = contest.manifest(seed, offset, size, shifted)
    first_cache, offered, _, _ = midpoint.midpoint_manifest(seed, offset, precision, shifted)
    stream = 33500 if shifted else 33400
    port, *_ = parent.dual.mechanisms(seed, np.full(size, offset), stream, shifted)
    axis = parent.witness_axes(seed, config[1])
    address = component + 2
    drops = np.stack((np.where(first_cache, address, contest.CACHE), np.where(first_cache, contest.CACHE, address)))
    scale = midpoint.read_scale(drops, component, offered)[np.arange(size), component].astype(np.float32)
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, stream, 85361]))
    adc_noise = rng.normal(0., ADC_SD, size).astype(np.float32)
    pending = np.empty(0, dtype=int)
    payload = np.empty(0, dtype=np.float32)
    encoded = np.full(size, np.nan, dtype=np.float32)
    held, decoded_read, raw_adc, delivered = (encoded.copy() for _ in range(4))
    base_trace, base_manifest = streaming.batch_trace, contest.manifest

    def manifest(s, off, count, shift):
        if (s, off, count, shift) != (seed, offset, size, shifted):
            return base_manifest(s, off, count, shift)
        return component, precision, noise

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class PaidForecast(base):
            def handle_midpoint(self, state, rows):
                nonlocal pending, payload
                record = (state @ axis[:, 4]).numpy()
                symbol = decode(record, .55)
                mask = offered[rows] & ~((symbol == 1) & port['open'][rows])
                pending = rows[mask]
                updated = super().handle_midpoint(state, rows)
                remapped = SYMBOL * symbol.astype(np.float32)
                if len(payload) != len(pending):
                    raise ValueError('The forecast did not originate from the actual midpoint write')
                remapped[mask] += GAIN * payload
                encoded[rows] = remapped
                pending = np.empty(0, dtype=int)
                payload = np.empty(0, dtype=np.float32)
                actual = updated @ axis[:, 4]
                return updated + (torch.from_numpy(remapped) - actual)[:, None] * axis[:, 4]

            def decide_late(self, state, rows, first_contacts, early_permission):
                contents = (state @ axis[:, 4]).numpy()
                measurement = contents + adc_noise[rows]
                action = decode(measurement, SYMBOL)
                use = offered[rows] & ~((action == 1) & port['open'][rows])
                chosen = rows[use]
                carried = (measurement[use] - SYMBOL * action[use]) / GAIN
                column = component[chosen]
                actual = (state @ axis[:, [2, 3, 5]])[use, column].numpy()
                read = (actual + noise[chosen, column]) / scale[chosen]
                estimate = fuse(carried, read, scale[chosen], precision[chosen], mode).clip(-.85, .85)
                held[rows] = contents
                decoded_read[chosen] = carried
                raw_adc[chosen], delivered[chosen] = read, estimate
                if mode != 'RAW':
                    noise[chosen, column] = scale[chosen] * estimate - actual
                decoded = False

                def digital(signal, reading_noise, halted):
                    nonlocal decoded
                    if (decoded or halted or len(signal) != len(rows)
                            or not np.allclose(signal + reading_noise, measurement, atol=3e-6, rtol=0.)):
                        raise ValueError('The ledger forecast and digital decoding used different ADC observations')
                    decoded = True
                    return decode(signal + reading_noise, SYMBOL) + 1

                with patch.object(parent.memory, 'decode', digital):
                    outcome = super().decide_late(state, rows, first_contacts, early_permission)
                if not decoded:
                    raise ValueError('The live decision skipped the original ledger read')
                return outcome

        with patch.object(streaming, 'Carrier', PaidForecast):
            return base_trace(*args, **kwargs)

    def amend(data):
        nonlocal payload
        if len(pending) != len(data['prior']) or not np.array_equal(precision[pending], data['precision']):
            raise ValueError('The encoded forecast did not match the actual write rows')
        delta = correction.proposed(data, variances, 'SELF_MODEL')[0]
        payload = forecast(data, delta, variances, mode).astype(np.float32)
        return delta

    with patch.object(streaming, 'batch_trace', trace), patch.object(contest, 'manifest', manifest):
        tape = physical.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, amend, donor)
    valid = correction.eligible(tape)
    cal = tape['calibration'][np.flatnonzero(valid), component[valid]]
    if (not np.array_equal(valid, np.isfinite(delivered)) or not np.allclose(cal, delivered[valid], atol=3e-6, rtol=0.)
            or not np.allclose(encoded, held, atol=4e-6, rtol=0.)
            or not np.array_equal(tape['decoded'], tape['upkeep'])):
        raise ValueError('Forecast transmission, terminal ADC, or discrete action audit failed')
    return tape | {'written_ledger': encoded, 'held_ledger': held, 'forecast_read': decoded_read, 'raw_adc': raw_adc,
                   'delivered': delivered, 'read_scale': scale}
