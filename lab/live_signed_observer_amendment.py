"""Amend an actual observer write after reading back its physical outcome."""

from unittest.mock import patch

import numpy as np
import torch

import live_midpoint_upkeep as midpoint


parent, contest, timed = midpoint.parent, midpoint.contest, midpoint.timed
MAX_INCREMENT = .25
PRICE = .001


def realization(confirmed, increment, noise):
    return (confirmed + increment + noise).clamp(-.85, .85)


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, amend, donor=None):
    """Use the earlier carrier's physical windows with an additional local correction."""
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    panel = np.full(size, offset)
    stream = 33500 if shifted else 33400
    port, _, truth, _, _, _, _ = parent.dual.mechanisms(seed, panel, stream, shifted)
    component, precision, late_noise = contest.manifest(seed, offset, size, shifted)
    first, offered, ref_noise, cache_noise = midpoint.midpoint_manifest(seed, offset, precision, shifted)
    address = component + 2
    drops = np.stack((np.where(first, address, contest.CACHE), np.where(first, contest.CACHE, address)))
    healthy = amend is None
    if healthy:
        drops[:] = -1
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85763]))
    first_error = rng.normal(0., .085 if shifted else .06, size).astype(np.float32)
    read_error = rng.normal(0., .04 if shifted else .025, size).astype(np.float32)
    amend_error = rng.normal(0., .04 if shifted else .025, size).astype(np.float32)
    pulse = np.where(offered, truth[np.arange(size), component].numpy() + ref_noise, np.nan)
    axes = parent.witness_axes(seed, config[1])
    state_axes = axes[:, [2, 3, 5]]
    early, before, after, held = (np.full((size, 3), np.nan, dtype=np.float32) for _ in range(4))
    counts = np.zeros_like(drops)
    written = offered & ~np.full(size, healthy)
    reserve = np.zeros(size, dtype=bool)
    increment = np.zeros(size, dtype=np.float32)
    command, confirmation, old, first_realized = (np.full(size, np.nan, dtype=np.float32) for _ in range(4))
    cache_observed = np.full(size, np.nan, dtype=np.float32)
    trace_base, wear_base, risk_base = streaming.batch_trace, parent.memory.retained_wear, parent.risks

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Amendment(base):
            def choose_early(self, state, rows):
                result = super().choose_early(state, rows)
                early[rows] = (result @ state_axes).numpy()
                reserve[rows] = (result @ axes[:, 4]).numpy() > .275
                return result

            def handle_midpoint(self, state, rows):
                projected = state @ state_axes
                before[rows] = projected.numpy()
                decay = timed.stages_decayed(drops[:1, rows], [2, 3, 5]).astype(np.float32)
                index = np.arange(len(rows))
                old_raw = projected[index, component[rows]]
                scale = torch.from_numpy(decay[index, component[rows]])
                old[rows] = (old_raw / scale).numpy()
                cache_observed[rows] = (projected[:, 2].numpy() + cache_noise[rows]) / decay[:, 2]
                command[rows] = old[rows]
                use = written[rows]
                recipients = rows[use]
                plan = midpoint.refresh(old_raw[use], torch.from_numpy(pulse[recipients]), scale[use])
                command[recipients] = plan.numpy()
                initial = (plan + torch.from_numpy(first_error[recipients])).clamp(-.85, .85)
                new = state.clone()
                new[use] += (initial - old_raw[use])[:, None] * axes[:, address[recipients]].T
                actual = (new @ axes[:, 2:4])[index, component[rows]]
                first_realized[rows] = (actual / torch.from_numpy(np.where(use, 1., scale.numpy()))).numpy()
                confirmation[rows] = first_realized[rows] + read_error[rows]
                eligible = use & ~(reserve[rows] & port['open'][rows])
                act = np.zeros(len(rows), dtype=np.float32)
                if eligible.any():
                    choice = rows[eligible]
                    inputs = {'command': command[choice], 'confirmation': confirmation[choice], 'prior': old[choice],
                              'pulse': pulse[choice], 'offered': offered[choice], 'precision': precision[choice],
                              'first_cache': first[choice], 'reserve': reserve[choice]}
                    act[eligible] = np.broadcast_to(amend(inputs), (len(choice),))
                if not np.all(np.isfinite(act)) or np.any(np.abs(act) > MAX_INCREMENT + 1e-6):
                    raise ValueError('Signed correction exceeded its actuator range')
                increment[rows] = act
                change = act != 0.
                moved = rows[change]
                amended = realization(actual[change], torch.from_numpy(act[change]), torch.from_numpy(amend_error[moved]))
                new[change] += (amended - actual[change])[:, None] * axes[:, address[moved]].T
                after[rows] = (new @ state_axes).numpy()
                return new

            def decide_late(self, state, rows, first_contacts, early_permission):
                projected = state @ state_axes
                held[rows] = projected.numpy()
                retained = midpoint.read_scale(drops[:, rows], component[rows], written[rows])
                read = ((projected[:, :2] + torch.from_numpy(late_noise[rows])) /
                        torch.from_numpy(retained[:, :2].astype(np.float32))).clamp(-.85, .85)
                state = state + (read - projected[:, :2]) @ state_axes[:, :2].T
                calls = 0

                def compensate(answers, q, faults, residual, group, signal, params):
                    nonlocal calls
                    if calls == 0:
                        signal = signal / retained[:, 2]
                    calls += 1
                    return risk_base(answers, q, faults, residual, group, signal, params)

                with patch.object(parent, 'risks', compensate):
                    actual = super().decide_late(state, rows, first_contacts, early_permission)
                if calls != 4:
                    raise ValueError('The inherited late-risk call no longer matches')
                return actual

            def observe(self, ids, slots, observations):
                steps = iter((i, ids[slots == k]) for i, k in enumerate(contest.TICKS) if np.any(slots == k))

                def wear(state, contacts, frame, halted):
                    stage, rows = next(steps)
                    if halted or len(rows) != len(state) or axes.shape != frame.shape:
                        raise ValueError('Unexpected event in the physical wear window')
                    counts[stage, rows] += 1
                    if stage == 1:
                        state = self.handle_midpoint(state, rows)
                    return contest.retained(state, contacts, frame, drops[stage, rows], wear_base)

                with patch.object(parent.memory, 'retained_wear', wear):
                    result = super().observe(ids, slots, observations)
                if next(steps, None) is not None:
                    raise ValueError('An amendment wear window was skipped')
                return result

        with patch.object(streaming, 'Carrier', Amendment):
            return trace_base(*args, **kwargs)

    with patch.object(streaming, 'batch_trace', trace):
        tape = parent.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted,
                            'HEALTHY' if healthy else 'LIVE', donor)
    gap_early = np.max(np.abs(before - early * timed.stages_decayed(drops[:1], [2, 3, 5])))
    gap_late = np.max(np.abs(held - after * timed.stages_decayed(drops[1:], [2, 3, 5])))
    taken = increment != 0.
    r = np.arange(size)
    expected = np.clip(first_realized[taken] + increment[taken] + amend_error[taken], -.85, .85)
    if (not np.all(counts == 1) or not np.isfinite(gap_early + gap_late) or max(gap_early, gap_late) > 1e-5
            or np.any(taken & (~written | tape['remeasured'])) or not np.array_equal(tape['remeasured'], reserve & port['open'])
            or not np.allclose(after[r[taken], component[taken]], expected, rtol=0, atol=3e-6)):
        raise ValueError('The physical signed correction failed the registered audit')
    return tape | {'batch': panel, 'component': component, 'precision': precision, 'offered': offered,
                   'first_cache': first, 'reserve': reserve, 'prior': old, 'pulse': pulse, 'confirmation': confirmation,
                   'command': command, 'cue_read': cache_observed, 'mid_write': written, 'amendment': increment,
                   'mid_after': after, 'held_state': held, 'first_realized': first_realized, 'true': truth.numpy(),
                   'first_drop': drops[0], 'drop': drops[1], 'active_contacts': np.full(size, 6 if healthy else 5)}
