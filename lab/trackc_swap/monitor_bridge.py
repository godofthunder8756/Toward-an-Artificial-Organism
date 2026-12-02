"""P5m: trace the frozen acquired own-memory monitor under persistent wear.

No learning. The main condition preserves base recurrent history across
repair; a separate diagnostic resets it once. Hidden audit labels are never
part of the stored consumer features or base observations.
"""
from dataclasses import asdict, dataclass
import hashlib
import io
import json
from pathlib import Path
import subprocess

import numpy as np
import torch

from .env import A_REP0, A_REP1, WorldConfig
from .repair import B_REP, OK, WORN, RepairWorld, record_summary_r
from .repair_cause import make_runner, site_directions
from .selfmon import KIND_CONFLICT, KIND_NONE, KIND_SAME, SPLIT_P
from .train import TrainConfig

SNAPSHOT = "d1df09a"
MANIFEST = Path("bridge_inputs/p0d/historical_provenance.json")
CONDITIONS = ("MIXED_CARRY", "EQUAL_CARRY", "MIXED_BASE_RESET")
FEATURES = ("integrity_coordinate", "confidence", "abstain_probability", "unclear",
            "time", "active_index", "since_repair", "repair_count")
LABELS = ("candidate_error", "clear", "wear", "susceptibility", "damaged", "conflict",
          "target_bit", "candidate_bit", "body_energy")
READOUTS = ("abstain_d_minus_r", "clip_fraction_d", "clip_fraction_r", "correct_d",
            "correct_r", "eligible", "abstain_d", "abstain_r")


@dataclass(frozen=True)
class Config:
    n_envs: int = 128
    batches: int = 16
    calibration_episodes: int = 3
    calibration_tag: int = 74000
    trace_tag: int = 75000
    max_steps: int = 250
    rollout: int = 50
    horizon: int = 500
    body_wear: float = .001
    pay: float = .04


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def checkpoint_blob(seed, manifest=None, reader=None):
    """Verify immutable historical bytes before deserializing anything."""
    manifest = json.loads(MANIFEST.read_text()) if manifest is None else manifest
    name = f"p0d_acquire/train_confirm/weights/seed{seed}_SELF_7200.pt"
    expected = manifest["checkpoints_sha256"].get(name)
    if expected is None:
        raise ValueError(f"Checkpoint absent from historical manifest: {name}")
    data = (subprocess.check_output(["git", "show", SNAPSHOT + ":" + name])
            if reader is None else reader(name))
    actual = sha_bytes(data)
    if actual != expected:
        raise ValueError(f"Historical checkpoint hash mismatch: {name}")
    return data, {"path": name, "sha256": actual, "snapshot": SNAPSHOT}


def load_checkpoint(seed):
    data, meta = checkpoint_blob(seed)
    return torch.load(io.BytesIO(data), map_location="cpu", weights_only=True), meta


def state_digest(agent):
    h = hashlib.sha256()
    for name, value in agent.state_dict().items():
        h.update(name.encode()); h.update(value.detach().cpu().numpy().tobytes())
    return h.hexdigest()


class BridgeWorld(RepairWorld):
    """Original repair/task mechanics; wear changes only after a probe."""
    def __init__(self, n_envs, cfg, seed_seq, q_lo=.75, pay=.04, equal=False):
        self.equal = bool(equal)
        self.rng_bridge = np.random.default_rng(np.random.SeedSequence(seed_seq.entropy, spawn_key=(740,)))
        super().__init__(n_envs, cfg, seed_seq, q_lo, pay)

    def reset(self):
        obs = super().reset()
        self.hz[:] = 1.0  # original stepwise wear cannot fire
        self.susceptibility = self.rng_bridge.integers(0, 2, self.n)
        self.hazard_u = self.rng_bridge.random((self.cfg.horizon + 1, self.n))
        self.rates = np.full(self.n, .16) if self.equal else np.where(self.susceptibility == 0, .02, .3)
        self.age_opportunities = np.zeros(self.n, dtype=np.int64)
        self.wear_transitions = np.zeros(self.n, dtype=np.int64)
        return obs

    def step(self, action):
        old_t = self.t
        pr = self.probe[min(old_t, self.cfg.horizon)] & self.active
        out = super().step(action)
        self.age_opportunities += pr
        wear = pr & (self.mstate == OK) & (self.hazard_u[old_t] < self.rates)
        self.wear_transitions += wear
        self.mstate = np.where(wear, WORN, self.mstate)
        self.phi = self.mstate.copy()
        self.b_env = np.where(self.mstate == WORN, B_REP[1], B_REP[0])
        return out


def base_state_for_step(h, repairs, reset_seen, enabled):
    """A diagnostic reset occurs once, before the call after repair."""
    do = (repairs >= 1) & ~reset_seen if enabled else np.zeros(len(repairs), dtype=bool)
    return torch.where(torch.from_numpy(do)[:, None], torch.zeros_like(h), h), reset_seen | do, do


def candidate_error(logits, target):
    said = (logits[:, A_REP1] > logits[:, A_REP0]).astype(np.int64)
    return (said != np.asarray(target)).astype(np.float64), said


def calibration(seed, sd, cfg):
    wc = WorldConfig(horizon=cfg.horizon, wear=cfg.body_wear)
    tc = TrainConfig(n_envs=cfg.n_envs, rollout=cfg.rollout)
    r = make_runner(seed, wc, tc, cfg.pay, sd, cfg.calibration_tag)
    r.agent.rec, r.agent.rec_on = {}, True
    before = state_digest(r.agent)
    lg = r.run_pass(cfg.calibration_episodes, base_on=False, split_p=SPLIT_P, mode="rec_b")
    dirs = site_directions(r.agent.rec, seed)
    probe = dirs["probe"]
    records = r.agent.rec.get("probe", [])
    rec = {k: np.concatenate([x[k] for x in records]) for k in records[0]} if records else None
    counts = {}
    for name, code in (("none", KIND_NONE), ("conflict", KIND_CONFLICT), ("same", KIND_SAME)):
        mask = (~rec["unclear"].astype(bool) & (rec["kind"] == code)) if rec is not None else np.zeros(0, bool)
        if rec is not None:
            mask &= ~rec["damaged"].astype(bool) if code == KIND_NONE else rec["damaged"].astype(bool)
        counts[name] = int(mask.sum())
    meta = {"fit_ok": bool(probe.get("ok")), "clear_group_counts": counts,
            "record": record_summary_r(lg), "weights_unchanged": state_digest(r.agent) == before}
    arrays = {k: np.asarray(probe[k]) for k in ("D", "d", "r", "mu")} if probe.get("ok") else {}
    return arrays, meta


def _readout(agent, h, d, rand, targets):
    """Readout-only pushes: no perturbed hidden state is carried forward."""
    hd, hr = h + torch.as_tensor(d, dtype=h.dtype), h + torch.as_tensor(rand, dtype=h.dtype)
    clip_d = ((hd < -1) | (hd > 1)).float().mean(1).numpy()
    clip_r = ((hr < -1) | (hr > 1)).float().mean(1).numpy()
    ld, lr = agent.pi(hd.clamp(-1, 1)), agent.pi(hr.clamp(-1, 1))
    pd, pr = torch.softmax(ld, -1).numpy(), torch.softmax(lr, -1).numpy()
    ad, ar = 1 - pd[:, A_REP0] - pd[:, A_REP1], 1 - pr[:, A_REP0] - pr[:, A_REP1]
    ed, _ = candidate_error(ld.numpy(), targets); er, _ = candidate_error(lr.numpy(), targets)
    return np.stack([ad - ar, clip_d, clip_r, 1 - ed, 1 - er, np.ones(len(h)), ad, ar], axis=1)


def trace_batch(seed, sd, dirs, cfg, condition, batch):
    if condition not in CONDITIONS:
        raise ValueError(condition)
    wc = WorldConfig(horizon=cfg.horizon, wear=cfg.body_wear)
    tc = TrainConfig(n_envs=cfg.n_envs, rollout=cfg.rollout)
    tag = cfg.trace_tag + batch
    r = make_runner(seed, wc, tc, cfg.pay, sd, tag)
    r.world = BridgeWorld(cfg.n_envs, wc, np.random.SeedSequence([seed, tag, 31]),
                          pay=cfg.pay, equal=condition == "EQUAL_CARRY")
    w = r.world
    r.agent.wref = w
    r.agent.rec_on, r.agent.rec = False, None
    r.obs = torch.from_numpy(w.reset()); r.h = r.agent.init_state(cfg.n_envs)
    w.force = ("every", 6)
    r.base_on, r.mode = True, None
    n = cfg.n_envs
    features = np.full((n, 9, len(FEATURES)), np.nan, np.float64)
    labels = np.full((n, 9, len(LABELS)), np.nan, np.float64)
    pushes = np.full((n, 9, len(READOUTS)), np.nan, np.float64)
    counters = np.zeros(n, dtype=np.int64)
    reset_seen = np.zeros(n, dtype=bool)
    reset_counts = np.zeros(n, dtype=np.int64)
    target_repairs = np.full(n, -1, dtype=np.int64)
    target_resets = np.full(n, -1, dtype=np.int64)
    requested, applied = 0, 0
    initial_class = w.susceptibility.copy()
    before = state_digest(r.agent)
    orig_step, orig_events = r.agent.step, r._events

    def events(nat, prb):
        nonlocal requested, applied
        over, donor, conf = orig_events(nat, prb)
        requested += int((nat | prb).sum()); applied += int(over.sum())
        return over, donor, conf

    def step(obs, h, over=None, donor=None, mask=None):
        nonlocal reset_seen
        h, reset_seen, did_reset = base_state_for_step(h, w.n_repairs, reset_seen,
                                                     condition == "MIXED_BASE_RESET")
        reset_counts[:] += did_reset
        logits, value, hn = orig_step(obs, h, over, donor, mask)
        pr = w.probe[min(w.t, wc.horizon)] & w.active
        ids = np.flatnonzero(pr & (counters < 9))
        if len(ids):
            ix = counters[ids]
            hh, ll = hn[ids], logits[ids]
            probs = torch.softmax(ll, -1).numpy()
            raw = ll.numpy(); targets = w.target[w.t, ids]
            error, said = candidate_error(raw, targets)
            features[ids, ix] = np.stack([
                hh.numpy() @ dirs["D"], np.abs(raw[:, A_REP1] - raw[:, A_REP0]),
                1 - probs[:, A_REP0] - probs[:, A_REP1], w.unclear[ids],
                np.full(len(ids), w.t / wc.horizon), ix + 1, w.since_rep[ids], w.n_repairs[ids]], axis=1)
            labels[ids, ix] = np.stack([error, ~w.unclear[ids], w.mstate[ids], w.susceptibility[ids],
                                      w.damaged[ids], w.conflict[ids], targets, said, w.E[ids]], axis=1)
            elig = ~w.unclear[ids] & ~w.damaged[ids]
            pushes[ids, ix] = 0.
            if elig.any():
                pushes[ids[elig], ix[elig]] = _readout(r.agent, hh[elig], dirs["d"], dirs["r"], targets[elig])
            at_target = ix == 8
            target_repairs[ids[at_target]] = w.n_repairs[ids[at_target]].astype(np.int64)
            target_resets[ids[at_target]] = reset_counts[ids[at_target]]
        counters[:] += pr
        return logits, value, hn

    r._events, r.agent.step = events, step
    try:
        for _ in range(cfg.max_steps // cfg.rollout):
            r.rollout(None, learn=False)
            if (counters >= 9).all():
                break
    finally:
        r._events = orig_events
        del r.agent.step
    checks = {"all_nine_probes": bool((counters >= 9).all()),
              "finite_traces": bool(np.isfinite(features).all() and np.isfinite(labels).all() and np.isfinite(pushes).all()),
              "class_unchanged": bool(np.array_equal(initial_class, w.susceptibility)),
              "one_repair_in_history": bool(np.all(features[:, :6, 7] == 0) and np.all(features[:, 6:, 7] == 1)),
              "one_repair_at_target": bool(np.all(target_repairs == 1)),
              "one_reset_if_diagnostic": bool(np.all(target_resets == (1 if condition == "MIXED_BASE_RESET" else 0))),
              "weights_unchanged": state_digest(r.agent) == before}
    meta = {"batch": batch, "condition": condition, "steps": w.t, "checks": checks,
            "donor_requested": requested, "donor_applied": applied,
            "age_opportunities": w.age_opportunities.tolist(), "wear_transitions": w.wear_transitions.tolist(),
            "target_repairs": target_repairs.tolist(), "target_base_resets": target_resets.tolist(),
            "final_repairs": w.n_repairs.tolist(), "final_base_resets": reset_counts.tolist(),
            "repairs_after_recorded_target": (w.n_repairs - target_repairs).astype(np.int64).tolist()}
    return {"features": features, "audit_labels": labels, "readout_pushes": pushes,
            "ids": np.stack([np.full(n, batch), np.arange(n)], axis=1)}, meta


def _mean(values):
    return float(np.mean(values)) if len(values) else None


def summarize_trace(arrays):
    f, y, p = arrays["features"], arrays["audit_labels"], arrays["readout_pushes"]
    clear = y[:, :, 1] == 1
    none = clear & ~y[:, :, 4].astype(bool)
    conflict = clear & y[:, :, 4].astype(bool) & y[:, :, 5].astype(bool)
    eligible = p[:, :, 5] == 1
    target_clear = clear[:, 8]
    error_count = int((target_clear & (y[:, 8, 0] == 1)).sum())
    target_by_class = {}
    for cls in (0, 1):
        group = target_clear & (y[:, 8, 3] == cls)
        target_by_class[str(cls)] = {"n": int(group.sum()), "error_rate": _mean(y[:, 8, 0][group])}
    none_abs, conf_abs = _mean(f[:, :, 2][none]), _mean(f[:, :, 2][conflict])
    none_d, conf_d = _mean(f[:, :, 0][none]), _mean(f[:, :, 0][conflict])
    return {"lives": int(len(f)), "clear_none_n": int(none.sum()), "clear_conflict_n": int(conflict.sum()),
            "clear_none_candidate_accuracy": _mean(1 - y[:, :, 0][none]),
            "abstain_conflict_minus_none": None if none_abs is None or conf_abs is None else conf_abs - none_abs,
            "d_conflict_minus_none": None if none_d is None or conf_d is None else conf_d - none_d,
            "clear_target_n": int(target_clear.sum()), "clear_target_errors": error_count,
            "clear_target_nonerrors": int(target_clear.sum()) - error_count,
            "clear_target_error_rate": _mean(y[:, 8, 0][target_clear]),
            "clear_target_by_class": target_by_class,
            "readout_eligible_n": int(eligible.sum()),
            "readout_d_vs_r": _mean(p[:, :, 0][eligible]) if eligible.any() else 0.,
            "readout_clip_d": _mean(p[:, :, 1][eligible]) if eligible.any() else 0.,
            "readout_clip_r": _mean(p[:, :, 2][eligible]) if eligible.any() else 0.,
            "readout_abstain_delta_d": _mean((p[:, :, 6] - f[:, :, 2])[eligible]),
            "readout_abstain_delta_r": _mean((p[:, :, 7] - f[:, :, 2])[eligible]),
            "readout_accuracy_delta_d": _mean((p[:, :, 3] - (1 - y[:, :, 0]))[eligible]),
            "readout_accuracy_delta_r": _mean((p[:, :, 4] - (1 - y[:, :, 0]))[eligible]),
            "readout_accuracy_d_minus_r": _mean((p[:, :, 3] - p[:, :, 4])[eligible]) if eligible.any() else 0.}


def run_seed(seed, cfg, out_dir):
    torch.set_num_threads(1)
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    sd, checkpoint = load_checkpoint(seed)
    dirs, cal = calibration(seed, sd, cfg)
    result = {"seed": seed, "config": asdict(cfg), "checkpoint": checkpoint,
              "calibration": cal, "conditions": {}, "artifacts": {}}
    if not cal["fit_ok"]:
        return result
    dir_path = out_dir / f"seed{seed}_directions.npz"
    np.savez(dir_path, **dirs)
    result["artifacts"][str(dir_path)] = sha_bytes(dir_path.read_bytes())
    for condition in CONDITIONS:
        parts, metadata = [], []
        for batch in range(cfg.batches):
            part, meta = trace_batch(seed, sd, dirs, cfg, condition, batch)
            parts.append(part); metadata.append(meta)
            if (batch + 1) % 4 == 0:
                print(f"Progress seed {seed} {condition} batches {batch + 1}/{cfg.batches}", flush=True)
        arrays = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        path = out_dir / f"seed{seed}_{condition}.npz"
        np.savez(path, **arrays)
        result["artifacts"][str(path)] = sha_bytes(path.read_bytes())
        requested = sum(m["donor_requested"] for m in metadata)
        applied = sum(m["donor_applied"] for m in metadata)
        result["conditions"][condition] = {"summary": summarize_trace(arrays), "batches": metadata,
                                          "all_checks": all(all(m["checks"].values()) for m in metadata),
                                          "donor_success": applied / requested if requested else 1.,
                                          "donor_requested": requested, "donor_applied": applied}
    return result
