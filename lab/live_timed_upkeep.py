"""Reallocate a contested physical direction at two causally distinct windows."""

from unittest.mock import patch

import numpy as np
import torch

import live_competing_upkeep as contest


parent = contest.parent
STEP_DECAY = float(parent.prior.DECAY) ** 4


def stages_decayed(drops, axes):
    return STEP_DECAY ** np.sum(drops[:, :, None] == np.asarray(axes), axis=0)


def before_second(early, current, prior_cache, fresh):
    return early | {'now_cal': current[:, :2], 'now_cue': current[:, 2],
                    'prior_cache': prior_cache, 'fresh': fresh}


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, decisions, donor=None):
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    panel = np.full(size, offset)
    stream = 33500 if shifted else 33400
    port, _, true, _, _, _, _ = parent.dual.mechanisms(seed, panel, stream, shifted)
    component, precision, noise = contest.manifest(seed, offset, size, shifted)
    axes = parent.witness_axes(seed, config[1])
    calibration = axes[:, 2:4]
    query = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, size)
    settings = np.random.default_rng(np.random.SeedSequence([seed, offset, 85641])).permutation(np.arange(size) % len(parent.SETTINGS))
    early = {'cal_early': np.full((size, 2), np.nan, dtype=np.float32), 'cue': np.full(size, np.nan, dtype=np.float32),
             'reserve': np.zeros(size, bool), 'query': query, 'setting': settings, 'hint': port['hint'],
             'component': component, 'precision': precision}
    mid = np.full((size, 3), np.nan, dtype=np.float32)
    held = np.full((size, 3), np.nan, dtype=np.float32)
    drops = np.full((2, size), -2, dtype=np.int8)
    counts = np.zeros_like(drops)
    brain_trace, normal_wear, normal_risk = streaming.batch_trace, parent.memory.retained_wear, parent.risks

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Timed(base):
            def choose_early(self, state, rows):
                written = super().choose_early(state, rows)
                values = (written @ axes[:, [2, 3, 4, 5]]).numpy()
                early['cal_early'][rows] = values[:, :2]
                early['reserve'][rows] = values[:, 2] > .275
                early['cue'][rows] = values[:, 3]
                return written

            def choose_route(self, step, state, rows):
                x = {k: v[rows] for k, v in early.items()}
                if step == 1:
                    mid[rows] = (state @ axes[:, [2, 3, 5]]).numpy()
                    x = before_second(x, mid[rows], drops[0, rows] != contest.CACHE, x['reserve'] & port['open'][rows])
                if decisions is None:
                    return np.full(len(rows), -1, dtype=np.int8)
                keep = np.broadcast_to(decisions[step](x), (len(rows),)).astype(bool)
                return np.where(keep, contest.SENSOR[0] + component[rows], contest.CACHE)

            def decide_late(self, state, rows, first, early_permission):
                held[rows] = (state @ axes[:, [2, 3, 5]]).numpy()
                decay = stages_decayed(drops[:, rows], [2, 3, 5])
                value = torch.from_numpy(held[rows, :2])
                y = ((value + torch.from_numpy(noise[rows])) / torch.from_numpy(decay[:, :2].astype(np.float32))).clamp(-.85, .85)
                state = state + (y - value) @ calibration.T
                calls = 0

                def read(answers, q, faults, residual, group, signal, fit):
                    nonlocal calls
                    if calls == 0:
                        signal = signal / decay[:, 2]
                    calls += 1
                    return normal_risk(answers, q, faults, residual, group, signal, fit)

                with patch.object(parent, 'risks', read):
                    output = super().decide_late(state, rows, first, early_permission)
                if calls != 4:
                    raise ValueError('The inherited late reader hook no longer matches')
                return output

            def observe(self, ids, slots, observations):
                pending = iter((step, ids[slots == k]) for step, k in enumerate(contest.TICKS) if np.any(slots == k))

                def wear(state, contacts, frame, halted):
                    step, rows = next(pending)
                    if halted or len(rows) != len(state) or frame.shape != axes.shape:
                        raise ValueError('A physical route occurred outside the expected stage')
                    drop = self.choose_route(step, state, rows)
                    drops[step, rows] = drop
                    counts[step, rows] += 1
                    return contest.retained(state, contacts, frame, drop, normal_wear)

                with patch.object(parent.memory, 'retained_wear', wear):
                    result = super().observe(ids, slots, observations)
                if next(pending, None) is not None:
                    raise ValueError('An intended physical route did not run')
                return result

        with patch.object(streaming, 'Carrier', Timed):
            return brain_trace(*args, **kwargs)

    with patch.object(streaming, 'batch_trace', trace):
        tape = parent.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted,
                            'HEALTHY' if decisions is None else 'LIVE', donor)
    truth_before = np.column_stack((early['cal_early'], early['cue']))
    expected_mid = truth_before * stages_decayed(drops[:1], [2, 3, 5])
    expected_held = truth_before * stages_decayed(drops, [2, 3, 5])
    error = max(np.abs(mid - expected_mid).max(), np.abs(held - expected_held).max())
    if (not np.all(counts == 1) or not np.isfinite(error) or error > 1e-5
            or not np.array_equal(early['reserve'] & port['open'], tape['remeasured'])):
        raise ValueError('Timed protection failed the physical or prospective timing audit')
    observed = before_second(early, mid, drops[0] != contest.CACHE, tape['remeasured'])
    cache_read = tape['read'] / stages_decayed(drops, [5])[:, 0]
    return tape | observed | {'drop': drops[1], 'first_drop': drops[0], 'held_state': held, 'truth': true.numpy(),
                              'cal_held': held[:, :2], 'cache_read': cache_read,
                              'active_contacts': np.full(size, 6 if decisions is None else 5)}
