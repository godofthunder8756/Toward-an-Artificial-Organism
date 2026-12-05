"""Diagnose paired body or world changes and apply a real targeted write."""

from unittest.mock import patch

import numpy as np
import torch
from torch.nn.functional import normalize

import live_powered_forecast_conjunction as power


memory, physical, STEP = power.memory, power.physical, power.STEP


def predicted_shift(evidence):
    return evidence['difference'] - (evidence['world_prediction'] - evidence['body_prediction'])


def analytic(evidence):
    displacement = predicted_shift(evidence)
    innovation = evidence['body_adc'] - evidence['body_prediction']
    return np.abs(innovation + displacement) < np.abs(innovation)


def batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, threshold, donor, internal, decide):
    parent = physical.parent
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    component, _, _ = physical.contest.manifest(seed, offset, size, shifted)
    stream = 33500 if shifted else 33400
    _, _, truth, *_ = parent.dual.mechanisms(seed, np.full(size, offset), stream, shifted)
    world = truth[np.arange(size), component].numpy()
    axes = parent.witness_axes(seed, cfg[1])
    digital, spare = power.split_axes(axes, seed)
    rotation = torch.column_stack((axes, digital, spare))
    rng_t = torch.Generator().manual_seed(seed + 85939)
    direction = torch.randn(axes.shape[0], generator=rng_t)
    shared_world = normalize(direction - rotation @ (rotation.T @ direction), dim=0)
    address = component + 2
    ledger_axis = axes[:, 4]
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85945]))
    displacement = (rng.integers(0, 2, size).astype(np.float32) * 2. - 1.) * (.27 if shifted else .20)
    adc_sd = (.04, .055, .032, .04, .035) if shifted else (.025, .030, .020, .025, .020)
    difference_noise, body_noise, body_forecast_noise, world_forecast_noise, actuator_noise = (
        rng.normal(0., sd, size).astype(np.float32) for sd in adc_sd)
    external_ref = None
    pending = None
    saved = np.zeros(size, dtype=bool)
    exposed = np.zeros(size, dtype=bool)
    written_external = np.full(size, np.nan, dtype=np.float32)
    did_repair = np.zeros(size, dtype=bool)
    work = np.zeros((size, 2), dtype=np.int8)
    fields = ('difference', 'body_adc', 'body_prediction', 'world_prediction', 'before_shock', 'after_shock',
              'world_target', 'before_external', 'after_external', 'after_body', 'issued_delta')
    tape = {k: np.full(size, np.nan, dtype=np.float32) for k in fields}
    base_trace = streaming.batch_trace

    def schedule(data):
        nonlocal external_ref
        if external_ref is not None:
            raise ValueError('The external coordinate was offered two reference samples in one event')
        external_ref = data['reference']
        return -np.abs(data['reference'] - data['estimate']) <= threshold

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class WorldAndBody(base):
            def decide_late(self, state, ids, first, permission):
                nonlocal pending, external_ref
                result = super().decide_late(state, ids, first, permission)
                used = self.pending[0]
                if external_ref is None or len(external_ref) != len(used) or pending is not None:
                    raise ValueError('The maintained external reference was not sampled on its own trial')
                pending = (used, external_ref)
                external_ref = None
                return result

            def observe(self, ids, slots, observations):
                nonlocal pending
                rows = ids[(slots == 9) & saved[ids]]
                worn = (self.h[rows] @ shared_world) * STEP
                result = super().observe(ids, slots, observations)
                state = self.h[rows]
                self.h[rows] = state + (worn - state @ shared_world)[:, None] * shared_world
                exposed[rows] = True
                if pending is not None:
                    chosen, reference = pending
                    pending = None
                    state = self.h[chosen]
                    self.h[chosen] = state + (torch.from_numpy(reference) - state @ shared_world)[:, None] * shared_world
                    written_external[chosen], saved[chosen] = reference, True
                return result

            def read(self, ids):
                result = super().read(ids)
                chosen = ids[exposed[ids]]
                if not len(chosen):
                    return result
                if np.any(work[chosen]):
                    raise ValueError('The added corrective opportunity fired twice')
                state = self.h[chosen]
                body_axis = axes[:, address[chosen]].T
                before = (state * body_axis).sum(1).numpy() / STEP
                initial_world = (state @ shared_world).numpy() / STEP
                shift = displacement[chosen]
                struck = before - shift if internal else before
                now_world = world[chosen] if internal else world[chosen] + shift
                state = state + torch.from_numpy((struck - before) * STEP)[:, None] * body_axis
                actual = (state * body_axis).sum(1).numpy() / STEP
                ledger_signal = (state @ ledger_axis).numpy() + body_forecast_noise[chosen]
                symbol = memory.decode(ledger_signal, memory.SYMBOL)
                difference = world[chosen] - before + shift + difference_noise[chosen]
                if not np.allclose(difference, now_world - actual + difference_noise[chosen], rtol=0., atol=4e-6):
                    raise ValueError('The two physical sources failed to match their common sensor observation')
                evidence = {'difference': difference,
                            'body_adc': actual + body_noise[chosen] / STEP,
                            'body_prediction': (ledger_signal - memory.SYMBOL * symbol) / memory.GAIN,
                            'world_prediction': ((state @ shared_world).numpy() + world_forecast_noise[chosen]) / STEP}
                attempt = np.broadcast_to(decide(evidence), (len(chosen),)).copy()
                if attempt.dtype != np.bool_:
                    raise ValueError('The observer did not select one paid target for upkeep')
                command = (.70 * predicted_shift(evidence)).clip(-.30, .30).astype(np.float32)
                paid = torch.from_numpy((command + actuator_noise[chosen]) * STEP)
                directions = torch.where(torch.from_numpy(attempt[:, None]), body_axis, shared_world[None, :])
                self.h[chosen] = state + paid[:, None] * directions
                output = self.h[chosen]
                after_body = (output * body_axis).sum(1).numpy() / STEP
                after_world = (output @ shared_world).numpy() / STEP
                if (not np.allclose(actual, struck, rtol=0., atol=4e-6)
                        or not np.allclose(after_body, struck + attempt * (command + actuator_noise[chosen]), rtol=0., atol=5e-6)
                        or not np.allclose(after_world, initial_world + ~attempt * (command + actuator_noise[chosen]), rtol=0., atol=5e-6)):
                    raise ValueError('A simulated disturbance or paid action did not reach its physical coordinate')
                for k, v in evidence.items():
                    tape[k][chosen] = v
                tape['before_shock'][chosen], tape['after_shock'][chosen], tape['world_target'][chosen] = before, actual, now_world
                tape['before_external'][chosen], tape['after_external'][chosen] = initial_world, after_world
                tape['after_body'][chosen], tape['issued_delta'][chosen] = after_body, command
                did_repair[chosen], work[chosen] = attempt, [4, 1]
                return result

        with patch.object(streaming, 'Carrier', WorldAndBody):
            return base_trace(*args, **kwargs)

    with patch.object(streaming, 'batch_trace', trace):
        outcome = power.batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, schedule, donor, 'POWERED')
    use = memory.correction.eligible(outcome)
    if (external_ref is not None or pending is not None or not np.array_equal(exposed, use)
            or not np.array_equal(work, np.column_stack((4 * use, use)))
            or not np.allclose(tape['before_shock'][use], outcome['actual_at_read'][use], rtol=0., atol=5e-6)
            or not np.allclose(tape['before_external'][use], written_external[use], rtol=0., atol=5e-6)):
        raise ValueError('The source-specific upkeep was not dispatched at its registered opportunity')
    return outcome | tape | {'repaired_body': did_repair, 'internal': np.full(size, internal), 'source_work': work}
