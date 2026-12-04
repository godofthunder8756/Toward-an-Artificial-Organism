"""Route one shared physical contact inside the frozen live judgment carrier."""

from unittest.mock import patch

import numpy as np
import torch

import live_judgment_witness as parent


TICKS = (6, 8)
CACHE = 5
SENSOR = (2, 3)
DECAY = parent.memory.DECAY


def retained(state, contact_map, axes, drop, wear):
    """Preserve five directions while sending the sixth contact's power to a dummy."""
    out = torch.empty_like(state)
    for direction in np.unique(drop):
        use = drop == direction
        columns = [i for i in range(6) if i != direction] + [int(direction)]
        frame = axes[:, columns] if direction >= 0 else axes
        out[use] = wear(state[use], contact_map[use], frame, bool(direction >= 0))
    return out


def manifest(seed, offset, size, shifted):
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85711]))
    address = rng.integers(0, 2, size)
    precision = rng.permutation(np.arange(size) % 2)
    low, high = (.035, .17) if shifted else (.025, .14)
    scale = np.full((size, 2), low)
    scale[np.arange(size), address] = np.where(precision == 0, low, high)
    noise = rng.normal(size=(size, 2)) * scale
    return address, precision, noise.astype(np.float32)


def features(context, cache=True):
    x = np.column_stack((np.eye(2)[context['component']], np.eye(2)[context['precision']],
                         context['cal_early'], np.abs(context['cal_early']), context['reserve'],
                         context['hint'], context['query'], np.eye(len(parent.SETTINGS))[context['setting']]))
    if cache:
        x = np.column_stack((x, context['cue'], np.abs(context['cue'])))
    return x


def risk_index(context):
    """Proxy the extra variance if a stored sensor reference loses power."""
    reserves = context['reserve']
    p_fresh = reserves * (.20 + .60 / (1. + np.exp(-2 * context['hint'] / .7**2)))
    noise = np.where(context['precision'] == 1, .14, .025)
    return (1. - p_fresh) * noise**2


def batch(seed, offset, config, grouped, detectors, cutoff, rules, shifted, choose, donor=None):
    """Extend the frozen carrier at its existing write, wear and late read boundaries."""
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    panel = np.full(size, offset)
    stream = 33500 if shifted else 33400
    port, _, truth, _, _, _, _ = parent.dual.mechanisms(seed, panel, stream, shifted)
    component, precision, noise = manifest(seed, offset, size, shifted)
    original_axes = config[1]
    axes = parent.witness_axes(seed, original_axes)
    calibration = axes[:, 2:4]
    cache_axis, ledger_axis = axes[:, 5], axes[:, 4]
    query = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, size)
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85641]))
    setting = rng.permutation(np.arange(size) % len(parent.SETTINGS))
    actual_route = np.full(size, -2, dtype=np.int8)
    seen = np.zeros((size, 2), dtype=np.int8)
    observed = {'cal_early': np.full((size, 2), np.nan, dtype=np.float32),
                'cal_held': np.full((size, 2), np.nan, dtype=np.float32),
                'cue': np.full(size, np.nan, dtype=np.float32), 'cache_read': np.full(size, np.nan, dtype=np.float32)}
    base_trace = streaming.batch_trace
    physical_wear = parent.memory.retained_wear
    read_risk = parent.risks

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Competition(base):
            def choose_early(self, state, rows):
                written = super().choose_early(state, rows)
                cal = (written @ calibration).numpy()
                cue = (written @ cache_axis).numpy()
                reserve = (written @ ledger_axis).numpy() > .275
                observed['cal_early'][rows], observed['cue'][rows] = cal, cue
                evidence = {'cue': cue, 'cal_early': cal, 'query': query[rows], 'setting': setting[rows],
                            'reserve': reserve, 'hint': port['hint'][rows],
                            'component': component[rows], 'precision': precision[rows]}
                if choose is None:
                    actual_route[rows] = -1
                else:
                    protect_cache = np.broadcast_to(choose(evidence, rows), (len(rows),)).astype(bool)
                    actual_route[rows] = np.where(protect_cache, SENSOR[0] + component[rows], CACHE)
                return written

            def decide_late(self, state, rows, first, early_permission):
                stored = state @ calibration
                observed['cal_held'][rows] = stored.numpy()
                lost = actual_route[rows, None] == np.asarray(SENSOR)
                scale = torch.from_numpy(np.where(lost, DECAY, 1.).astype(np.float32))
                read = ((stored + torch.from_numpy(noise[rows])) / scale).clamp(-.85, .85)
                state = state + (read - stored) @ calibration.T
                in_late = 0

                def compensated(answers, q, faults, residual, group, signal, fit):
                    nonlocal in_late
                    if in_late == 0:
                        signal = signal / np.where(actual_route[rows] == CACHE, DECAY, 1.)
                        observed['cache_read'][rows] = signal
                    in_late += 1
                    return read_risk(answers, q, faults, residual, group, signal, fit)

                with patch.object(parent, 'risks', compensated):
                    out = super().decide_late(state, rows, first, early_permission)
                if in_late != 4:
                    raise ValueError('The live reader hook no longer matches the inherited carrier')
                return out

            def observe(self, ids, slots, observations):
                schedule = [(k, ids[slots == k]) for k in TICKS if np.any(slots == k)]
                waiting = iter(schedule)

                def wear(state, contacts, directions, halted):
                    slot, rows = next(waiting)
                    drop = actual_route[rows]
                    if (drop == -2).any() or len(rows) != len(state) or halted or directions.shape != axes.shape:
                        raise ValueError('A live wear call moved outside its routed slot')
                    seen[rows, TICKS.index(slot)] += 1
                    return retained(state, contacts, directions, drop, physical_wear)

                with patch.object(parent.memory, 'retained_wear', wear):
                    result = super().observe(ids, slots, observations)
                if next(waiting, None) is not None:
                    raise ValueError('The carrier skipped a scheduled wear route')
                return result

        with patch.object(streaming, 'Carrier', Competition):
            return base_trace(*args, **kwargs)

    with patch.object(streaming, 'batch_trace', trace):
        tape = parent.batch(seed, offset, config, grouped, detectors, cutoff, rules, shifted,
                            'HEALTHY' if choose is None else 'LIVE', donor)
    if not np.all(seen == 1) or not all(np.isfinite(v).all() for v in observed.values()):
        raise ValueError('A mandatory maintenance event or read was missing')
    drop = actual_route[:, None] == np.asarray(SENSOR)
    expected = observed['cal_early'] * np.where(drop, DECAY, 1.)
    actual_cue = observed['cue'] * np.where(actual_route == CACHE, DECAY, 1.)
    error = max(np.abs(observed['cal_held'] - expected).max(), np.abs(tape['held'] - actual_cue).max())
    if error > 1e-5 or not np.allclose(observed['cue'], tape['written'], rtol=0, atol=1e-6):
        raise ValueError(f'Competitive protection failed its directional decay audit ({error:.4g})')
    return tape | observed | {'component': component, 'precision': precision, 'hint': port['hint'],
                              'reserve': tape['reserved'], 'drop': actual_route, 'truth': truth.numpy(),
                              'active_contacts': np.full(size, 6 if choose is None else 5)}
