"""Streaming two-channel upkeep with a replaceable late integrity reader."""

from unittest.mock import patch

import numpy as np
import torch

import run_p6t_live_two_channel_upkeep as online

dual, calibration, recurrent, paired = online.dual, online.calibration, online.recurrent, online.paired
prior, streaming = online.prior, online.streaming


def run(seed, offset, config, stream, shifted, reader, correction, donors=None):
    """Execute one batch. The reader sees only residuals and the actuator group."""
    args, axes, p, policy, _, _ = config
    inputs, model, basis, _, _, _ = args
    state, direction, _, stats, params = inputs
    phys = model.carrier
    n = streaming.CFG.n_envs
    groups = np.full(n, offset)
    port, initial, truth, future, lesion, predict_noise, local_noise = dual.mechanisms(seed, groups, stream, shifted)
    event = paired.previous.events_for(seed, groups, stream + 1)
    permits = paired.previous.reserve.tape_permissions(seed, {"batch": groups})
    q = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, n)
    g = axes[:, 2:]
    late_axes = basis.T @ axes
    late_g = late_axes[:, 2:]
    healthy = donors is None
    t = {"work": np.zeros((n, 4), dtype=np.int16), "seen": np.zeros((n, 2), dtype=np.int8),
         "action": np.full(n, -1, dtype=np.int8), "remeasured": np.zeros(n, bool),
         "late_spent": np.zeros(n, bool), "alarm": np.zeros(n, bool), "opened": port["open"],
         "bias": truth.numpy(), "query": q, "fault": np.zeros(n, dtype=np.int8) if healthy else event["type"],
         "score": np.full(n, np.nan), "answer": np.full(n, np.nan)}
    t.update({k: np.full((n, d), np.nan, np.float32) for k, d in
              (("first", 24), ("map", 24), ("raw", 2), ("calibration", 2), ("current", 24), ("residual", 2))})
    base = streaming.Carrier

    class Carrier(base):
        @torch.no_grad()
        def observe(self, ids, slots, observations):
            retained = ids[(slots == 5) | (slots == 6)]
            for step in (4, 5, 6, 8):
                j = ids[slots == step]
                if not len(j):
                    continue
                h = self.h[j]
                early = permits[j, 0]
                if step == 4:
                    first = paired.contacts.contacts(phys.logits(phys.first, h, early, torch.zeros_like(early)), early)
                    t["first"][j] = first.numpy()
                    h = paired.previous.acquired.wear(h, first, 4)
                else:
                    first = torch.from_numpy(t["first"][j])
                    if step == 5:
                        h = dual.remove(h, g) + initial[j] @ g.T
                    payload = recurrent.payload(first) if step == 5 else first
                    h = calibration.route_wear(h, payload, axes, 4)
                t["work"][j, 0] += first.sum(1).numpy().astype(np.int16) * 4
                if step == 5:
                    old = h @ g
                    expected = old + predict_noise[j]
                    present = torch.ones_like(lesion[j]) if healthy else ~lesion[j]
                    observed = old * present + local_noise[j]
                    e = np.column_stack([dual.timing.covariates(expected[:, k].numpy(), observed[:, k].numpy()) for k in range(2)])
                    pick = online.choose("HEALTHY" if healthy else "LEARNED", e, port["hint"][j], policy)
                    h = dual.remove(h, g) + online.reinstate(observed, expected, pick) @ g.T
                    t["action"][j] = pick
                    t["work"][j, 2] += 3
                    t["work"][j, 3] += pick < 2
                    t["seen"][j, 0] += 1
                if step == 8:
                    available = permits[j, 1] & ~first.bool()
                    installed = paired.contacts.contacts(phys.logits(phys.second, dual.remove(h, g), available, early),
                                                         available)
                    stored = calibration.route_wear(h @ basis, recurrent.payload(installed), late_axes, 16)
                    cal = stored @ late_g
                    nominal = dual.remove(stored, late_g)
                    reserved = t["action"][j] == 2
                    received = reserved & port["open"][j]
                    cal[received] = future[j[received]]
                    raw = nominal @ p + truth[j] + torch.from_numpy(event["witness_noise"][j])
                    current = recurrent.fault(nominal, event, j, donors)
                    residual = raw - cal - current @ p
                    latch = 2 * t["action"][j] + received
                    evidence, alarm = reader(residual.abs().numpy(), latch)
                    if correction == "LOCAL":
                        spend = alarm
                    elif correction == "ALWAYS":
                        spend = np.ones(len(j), dtype=bool)
                    else:
                        spend = np.zeros(len(j), dtype=bool)
                    repaired = current + (residual * torch.from_numpy(spend)[:, None]) @ p.T
                    answer = model(repaired, repaired.new_zeros((len(j), 2)))[0].sigmoid()
                    t["answer"][j] = answer[torch.arange(len(j)), q[j]].numpy()
                    t["score"][j], t["alarm"][j], t["late_spent"][j] = evidence, alarm, spend
                    t["remeasured"][j], t["calibration"][j], t["current"][j] = received, cal.numpy(), current.numpy()
                    t["raw"][j], t["map"][j], t["residual"][j] = raw.numpy(), installed.numpy(), residual.abs().numpy()
                    t["seen"][j, 1] += 1
                    t["work"][j, 1] += installed.sum(1).numpy().astype(np.int16) * 16
                    t["work"][j, 2] += 3
                    t["work"][j, 3] += reserved
                    h = repaired @ basis.T
                self.h[j] = h
            stocked = self.h[retained].clone()
            self.h[retained] = dual.remove(stocked, g)
            super().observe(ids, slots, observations)
            self.h[retained] = online.scheduled.live.live.dual.retain_pair(stocked, self.h[retained], axes)

    with (patch.object(streaming, "Carrier", Carrier), patch.object(streaming, "make_runner", prior.independent_runner),
          patch.object(streaming.live, "ConsumerWorld", prior.RowLocalWorld),
          patch.object(torch, "multinomial", prior.categorical)):
        trace, valid = streaming.batch_trace(seed, state, direction, phys.controller, stats, params, "CARRY", offset)
    valid_resource = (np.all(t["work"] == [96, 96, 6, 1]) and np.all(t["seen"] == 1)
                      and np.all(np.isfinite(t["answer"])) and not t["first"][~permits[:, 0].numpy()].any()
                      and not t["map"][(~permits[:, 1].numpy()) | t["first"].astype(bool)].any())
    target = trace["history_audit"][np.arange(n), np.asarray(paired.QUERIES)[q], 3].astype(bool)
    return trace | t | {"target": target}, bool(valid[0] and valid_resource)
