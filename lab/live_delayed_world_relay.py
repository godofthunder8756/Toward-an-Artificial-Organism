"""Route a real world token from a delayed read of the maintained coordinate."""

from unittest.mock import patch

import numpy as np
import torch
from torch.nn.functional import normalize

import live_matched_self_world_disturbance as source


power, STEP = source.power, source.STEP
PANEL = ('CLOSED', 'QUIET', 'NOISY')


def batch(seed, offset, cfg, group, detectors, cutoff, reads, shifted, variance, threshold, donor, internal,
          decide, mode, restore=None, acquire=None):
    parent = power.physical.parent
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    component, _, _ = power.physical.contest.manifest(seed, offset, size, shifted)
    stream = 33500 if shifted else 33400
    _, _, truth, *_ = parent.dual.mechanisms(seed, np.full(size, offset), stream, shifted)
    actual = truth[np.arange(size), component].numpy().copy()
    if not internal:
        shock = np.random.default_rng(np.random.SeedSequence([seed, offset, 85945]))
        displacement = (2. * shock.integers(0, 2, size).astype(np.float32) - 1.) * (.27 if shifted else .20)
        actual += displacement

    axes = parent.witness_axes(seed, cfg[1])
    digital, spare = power.split_axes(axes, seed)
    rotation = torch.column_stack((axes, digital, spare))
    generator = torch.Generator().manual_seed(seed + 85939)
    direction = torch.randn(axes.shape[0], generator=generator)
    world_axis = normalize(direction - rotation @ (rotation.T @ direction), dim=0)

    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85971]))
    levels = np.array([-.35, 0., .35], dtype=np.float32)[rng.integers(0, 3, size)]
    ports = np.maximum(rng.integers(0, 4, size) - 1, 0).astype(np.int8)
    noise = rng.standard_normal(size).astype(np.float32)
    memory_sd = .08 if shifted else .05
    eligible = np.zeros(size, dtype=bool)
    floats = ('relay_before', 'relay_after', 'relay_held', 'relay_adc')
    tape = {k: np.full(size, np.nan, dtype=np.float32) for k in floats}
    tape.update({k: np.full(size, -1, dtype=np.int16) for k in ('relay_when', 'relay_action', 'relay_source')})
    tape.update({'relay_reads': np.zeros(size, dtype=np.int8), 'relay_tokens': np.zeros((size, 2), dtype=np.int8),
                 'relay_accounts': np.zeros((size, 2), dtype=np.int8), 'relay_level': levels,
                 'relay_port': ports, 'relay_target': actual})
    delayed_read = None
    base_trace, base_power = streaming.batch_trace, power.batch

    def trace(*args, **kwargs):
        base_carrier, base_world = streaming.Carrier, streaming.live.ConsumerWorld

        class Carrier(base_carrier):
            def decide_late(self, state, ids, first, permission):
                result = super().decide_late(state, ids, first, permission)
                eligible[self.pending[0]] = True
                return result

            @torch.no_grad()
            def read(self, ids):
                nonlocal delayed_read
                rows = ids[eligible[ids]]
                tape['relay_before'][rows] = (self.h[rows] @ world_axis).numpy() / STEP
                result = super().read(ids)
                tape['relay_after'][rows] = (self.h[rows] @ world_axis).numpy() / STEP
                delayed_read = self.relay_read
                return result

            @torch.no_grad()
            def relay_read(self, ids, level, port, accept, sense):
                current = self.h[ids]
                old = current @ world_axis
                held = old * STEP
                self.h[ids] = current + (held - old)[:, None] * world_axis
                stored = (self.h[ids] @ world_axis).numpy() / STEP**2
                tape['relay_held'][ids] = stored
                fresh = np.full(len(ids), mode == 'FRESH', dtype=bool)
                if acquire is not None:
                    fresh = np.asarray(acquire(level, port, accept))
                    if fresh.dtype != np.bool_ or fresh.shape != port.shape:
                        raise ValueError('The acquisition rule must select one source per trial')
                fresh &= port != 0
                remembered = tape['relay_before'][ids] if mode == 'PREWRITE' else stored
                adc = np.empty(len(ids), dtype=np.float32)
                adc[~fresh] = remembered[~fresh] + memory_sd * noise[ids[~fresh]]
                adc[fresh] = sense(ids[fresh])
                tape['relay_adc'][ids] = adc
                tape['relay_source'][ids] = fresh
                tape['relay_reads'][ids[~fresh]] += 1
                return (adc > level).astype(np.int8)

        class RelayWorld(base_world):
            def sense(self, ids):
                port = ports[ids]
                if np.any((port == 0) | (tape['relay_reads'][ids] != 0)):
                    raise ValueError('The world reference is closed or was already read')
                tape['relay_reads'][ids] += 1
                scale = np.where(port == 1, np.float32(.08), np.float32(.24))
                return actual[ids] + scale * noise[ids]

            def step(self, action):
                late = (self.original_slots[self.t] == 11) & self.probe[self.t] & self.active
                ids = np.flatnonzero(late & eligible)
                if len(ids):
                    if delayed_read is None or np.any(tape['relay_tokens'][ids]):
                        raise ValueError('A relay fired before its write or more than once')
                    selected = delayed_read(ids, levels[ids], ports[ids], self.accept[ids], self.sense)
                    correct = selected == (actual[ids] > levels[ids])
                    delivered = ids[correct]
                    tape['relay_tokens'][ids, selected] += 1
                    tape['relay_accounts'][delivered, selected[correct]] += 1
                    tape['relay_action'][ids], tape['relay_when'][ids] = selected, self.t
                return super().step(action)

        with patch.object(streaming, 'Carrier', Carrier), patch.object(streaming.live, 'ConsumerWorld', RelayWorld):
            return base_trace(*args, **kwargs)

    def reroute(*args):
        support = mode if mode in ('CUT', 'RESCUE') else 'POWERED'
        return base_power(*args[:-1], support, restore)

    with patch.object(streaming, 'batch_trace', trace), patch.object(power, 'batch', reroute):
        outcome = source.batch(seed, offset, cfg, group, detectors, cutoff, reads, shifted, variance, threshold,
                               donor, internal, decide)
    use = power.memory.correction.eligible(outcome)
    if (not np.array_equal(use, eligible) or not np.array_equal(tape['relay_reads'], use)
            or not np.array_equal(tape['relay_tokens'].sum(1), use)
            or not np.all(tape['relay_when'][use] > outcome['when'][use])
            or not np.all(tape['relay_accounts'] <= tape['relay_tokens'])):
        raise ValueError('The relay did not consume exactly one read or drive a real outlet after the correction')
    pairs = (('relay_target', 'world_target'), ('relay_before', 'before_external'), ('relay_after', 'after_external'))
    if (not all(np.allclose(tape[k][use], outcome[f][use], rtol=0., atol=5e-6) for k, f in pairs)
            or not np.allclose(tape['relay_held'][use], tape['relay_after'][use], rtol=0., atol=5e-6)):
        raise ValueError('The relay did not read the physical coordinate at its declared attenuation')
    return outcome | tape
