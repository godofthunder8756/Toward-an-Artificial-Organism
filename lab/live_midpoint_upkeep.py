"""Physically refresh one calibration coordinate between the inherited wear windows."""

from unittest.mock import patch

import numpy as np
import torch

import live_timed_upkeep as timed


contest, parent = timed.contest, timed.parent
PRICE = .003
BLEND = .60


def midpoint_manifest(seed, offset, precision, shifted):
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85761]))
    size = len(precision)
    first_cache = rng.permutation(np.arange(size) % 2).astype(bool)
    offered = rng.permutation(np.arange(size) % 2).astype(bool)
    low, high = (.13, .35) if shifted else (.10, .28)
    ref_noise = (rng.standard_normal(size) * np.where(precision, high, low)).astype(np.float32)
    cue_noise = rng.normal(0., .04, size).astype(np.float32)
    return first_cache, offered, ref_noise, cue_noise


def refresh(old, measured, first_loss):
    estimate = old / first_loss
    return ((1. - BLEND) * estimate + BLEND * measured).clamp(-.85, .85)


def read_scale(drops, component, written):
    """A rewrite resets exposure for exactly the updated calibration coordinate."""
    initial = timed.stages_decayed(drops, [2, 3, 5])
    positions = np.flatnonzero(written)
    address = component[positions]
    later = timed.stages_decayed(drops[1:], [2, 3])
    initial[positions, address] = later[positions, address]
    return initial


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, decide, donor=None, reverse=False,
          protect=None, write_sd=0., confirmation_sd=0.):
    streaming = parent.streaming
    n = streaming.CFG.n_envs
    panel = np.full(n, offset)
    stream = 33500 if shifted else 33400
    port, _, truth, _, _, _, _ = parent.dual.mechanisms(seed, panel, stream, shifted)
    component, precision, late_noise = contest.manifest(seed, offset, n, shifted)
    first, offered, ref_noise, cue_noise = midpoint_manifest(seed, offset, precision, shifted)
    first = ~first if reverse else first
    target_axis = component + 2
    drops = np.stack((np.where(first, target_axis, contest.CACHE), np.where(first, contest.CACHE, target_axis)))
    if decide is None:
        drops[:] = -1
    row = np.arange(n)
    acquired = truth[row, component].numpy() + ref_noise
    observed_pulse = np.where(offered, acquired, np.nan)
    axes = parent.witness_axes(seed, config[1])
    internal = axes[:, [2, 3, 5]]
    settings = np.random.default_rng(np.random.SeedSequence([seed, offset, 85641])).permutation(np.arange(n) % len(parent.SETTINGS))
    query = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, n)
    early = np.full((n, 3), np.nan, dtype=np.float32)
    before = np.full_like(early, np.nan)
    after = np.full_like(early, np.nan)
    held = np.full_like(early, np.nan)
    counts = np.zeros_like(drops)
    midpoint = {'prior': np.full(n, np.nan, dtype=np.float32), 'cue_read': np.full(n, np.nan, dtype=np.float32),
                'pulse': observed_pulse, 'component': component, 'precision': precision, 'setting': settings,
                'query': query, 'hint': port['hint'], 'reserve': np.zeros(n, bool), 'first_cache': first}
    written = np.zeros(n, dtype=bool)
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85763]))
    actuator_error = rng.normal(0., write_sd, n).astype(np.float32)
    confirm_error = rng.normal(0., confirmation_sd, n).astype(np.float32)
    confirmation = np.full(n, np.nan, dtype=np.float32)
    command = np.full(n, np.nan, dtype=np.float32)
    normal_trace, normal_wear, normal_risk = streaming.batch_trace, parent.memory.retained_wear, parent.risks

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Midpoint(base):
            def choose_early(self, state, ids):
                result = super().choose_early(state, ids)
                early[ids] = (result @ internal).numpy()
                midpoint['reserve'][ids] = (result @ axes[:, 4]).numpy() > .275
                return result

            def write_midpoint(self, state, ids):
                exposed = timed.stages_decayed(drops[:1, ids], [2, 3, 5]).astype(np.float32)
                physical = state @ internal
                before[ids] = physical.numpy()
                prior = physical[torch.arange(len(ids)), component[ids]]
                scale = torch.from_numpy(exposed[np.arange(len(ids)), component[ids]])
                midpoint['prior'][ids] = (prior / scale).numpy()
                midpoint['cue_read'][ids] = (physical[:, 2].numpy() + cue_noise[ids]) / exposed[:, 2]
                eligible = offered[ids] & (decide is not None)
                use = np.zeros(len(ids), dtype=bool)
                if eligible.any():
                    subset = ids[eligible]
                    comparison = decide({k: v[subset] for k, v in midpoint.items()})
                    use[eligible] = np.broadcast_to(comparison, (len(subset),)).astype(bool)
                written[ids] = use
                proposed = refresh(prior[use], torch.from_numpy(observed_pulse[ids[use]]), scale[use])
                command[ids] = midpoint['prior'][ids]
                command[ids[use]] = proposed.numpy()
                updated = (proposed + torch.from_numpy(actuator_error[ids[use]])).clamp(-.85, .85)
                delta = updated - prior[use]
                state = state.clone()
                state[use] += delta[:, None] * axes[:, target_axis[ids[use]]].T
                after[ids] = (state @ internal).numpy()
                held = after[ids, component[ids]]
                confirmation[ids] = (held + confirm_error[ids]) / np.where(use, 1., scale.numpy())
                return state

            def decide_late(self, state, ids, first_contacts, early_permission):
                projected = state @ internal
                held[ids] = projected.numpy()
                decay = read_scale(drops[:, ids], component[ids], written[ids])
                saved = projected[:, :2]
                calibrated = ((saved + torch.from_numpy(late_noise[ids])) /
                              torch.from_numpy(decay[:, :2].astype(np.float32))).clamp(-.85, .85)
                state = state + (calibrated - saved) @ internal[:, :2].T
                calls = 0

                def read(answers, q, faults, residual, group, signal, fit):
                    nonlocal calls
                    if calls == 0:
                        signal = signal / decay[:, 2]
                    calls += 1
                    return normal_risk(answers, q, faults, residual, group, signal, fit)

                with patch.object(parent, 'risks', read):
                    result = super().decide_late(state, ids, first_contacts, early_permission)
                if calls != 4:
                    raise ValueError('The carrier late-reading contract has changed')
                return result

            def observe(self, ids, slots, observations):
                steps = iter((step, ids[slots == trigger]) for step, trigger in enumerate(contest.TICKS)
                             if np.any(slots == trigger))

                def wear(state, contacts, frame, halted):
                    stage, rows = next(steps)
                    if halted or frame.shape != axes.shape or len(state) != len(rows):
                        raise ValueError('The carrier wear contract has changed')
                    if stage == 1:
                        state = self.write_midpoint(state, rows)
                        if protect is not None:
                            x = {k: v[rows] for k, v in midpoint.items()}
                            x |= {'offered': offered[rows], 'mid_write': written[rows], 'confirmation': confirmation[rows],
                                  'command': command[rows], 'fresh': midpoint['reserve'][rows] & port['open'][rows]}
                            cache = np.broadcast_to(protect(x), (len(rows),)).astype(bool)
                            drops[stage, rows] = np.where(cache, target_axis[rows], contest.CACHE)
                    counts[stage, rows] += 1
                    return contest.retained(state, contacts, frame, drops[stage, rows], normal_wear)

                with patch.object(parent.memory, 'retained_wear', wear):
                    result = super().observe(ids, slots, observations)
                if next(steps, None) is not None:
                    raise ValueError('A protected time window was skipped')
                return result

        with patch.object(streaming, 'Carrier', Midpoint):
            return normal_trace(*args, **kwargs)

    with patch.object(streaming, 'batch_trace', trace):
        tape = parent.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted,
                            'HEALTHY' if decide is None else 'LIVE', donor)
    pre_error = np.abs(before - early * timed.stages_decayed(drops[:1], [2, 3, 5])).max()
    post_error = np.abs(held - after * timed.stages_decayed(drops[1:], [2, 3, 5])).max()
    if (not np.all(counts == 1) or not np.isfinite(pre_error + post_error) or max(pre_error, post_error) > 1e-5
            or not np.array_equal(tape['remeasured'], midpoint['reserve'] & port['open']) or np.any(written & ~offered)):
        raise ValueError('Midpoint write or selective wear failed its physical audit')
    untreated = after - before
    untreated[written, component[written]] = 0.
    if np.abs(untreated).max() > 3e-6:
        raise ValueError('The midpoint write moved a non-target coordinate')
    pulse = np.nan_to_num(observed_pulse)
    expected = np.clip(np.clip((1. - BLEND) * midpoint['prior'] + BLEND * pulse, -.85, .85) + actuator_error, -.85, .85)
    if not np.allclose(after[written, component[written]], expected[written], atol=2e-6, rtol=0):
        raise ValueError('The physical rewrite does not match its acquired estimate')
    return tape | midpoint | {'batch': panel, 'offered': offered, 'mid_write': written, 'cal_early': early[:, :2],
                               'early_cue': early[:, 2], 'mid_before': before, 'mid_after': after, 'held_state': held,
                               'drop': drops[1], 'first_drop': drops[0], 'true': truth.numpy(),
                               'confirmation': confirmation, 'command': command,
                               'active_contacts': np.full(n, 6 if decide is None else 5)}
