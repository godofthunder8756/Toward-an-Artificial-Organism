"""Per-seed runner, parallel CLI, and independent exact-replay auditor for `autopoietic_aco_v1_1`."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import statistics
import time
from pathlib import Path

import torch

from autopoietic_aco_v1_1.chemistry import (
    GRID_N,
    circular_centroid,
    clone_state,
    make_initial_state,
    shell_metrics,
    step_pde,
    torus_distance,
    wound_membrane,
)

FORAGE_STEPS: int = 1500
DRIFT_DIST: float = 13.0
DRIFT_HORIZON: int = 1250
RW_TUMBLE_PERIOD: int = 100
RW_SPEED: float = 0.16
AUDIT_SEEDS: tuple[int, ...] = (19300, 19307, 19315, 19331)

STANDING_GOVERNANCE = {
    "bounded_finite_horizon": True,
    "open_ended_goal_preservation": False,
    "physical_biochemistry_synthesized": False,
    "c7_phenomenal_claim_made": False,
}


def _gen_world_schedule(seed: int) -> dict:
    """Deterministically generate seed-specific spatial torus geometry, noise, and unbiased run-and-tumble headings."""
    gen = torch.Generator(device="cpu")
    gen.manual_seed(seed)
    x0 = float(torch.rand((), generator=gen, dtype=torch.float64).item() * GRID_N)
    y0 = float(torch.rand((), generator=gen, dtype=torch.float64).item() * GRID_N)
    theta_food = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 2.0 * math.pi)
    wound_angle = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 360.0)
    w1_back = 4.2 + 0.4 * float(torch.rand((), generator=gen, dtype=torch.float64).item())
    w2_back = 2.2 + 0.4 * float(torch.rand((), generator=gen, dtype=torch.float64).item())
    n_frames = FORAGE_STEPS // 25 + 1
    noise_S = 0.014 * torch.randn((n_frames, GRID_N, GRID_N), generator=gen, dtype=torch.float64)
    noise_T = 0.012 * torch.randn((n_frames, GRID_N, GRID_N), generator=gen, dtype=torch.float64)

    # Strictly independent unbiased run-and-tumble headings (ZERO coupling to theta_food!)
    rw_gen = torch.Generator(device="cpu")
    rw_gen.manual_seed(seed + 1_000_000)
    n_tumbles = (FORAGE_STEPS + RW_TUMBLE_PERIOD - 1) // RW_TUMBLE_PERIOD
    rw_angles = torch.rand((n_tumbles,), generator=rw_gen, dtype=torch.float64) * (2.0 * math.pi)
    rw_vels = [(RW_SPEED * math.cos(float(a)), RW_SPEED * math.sin(float(a))) for a in rw_angles]

    return {
        "x0": x0,
        "y0": y0,
        "theta_food": theta_food,
        "wound_angle": wound_angle,
        "rw_vels": rw_vels,
        "w1_back": w1_back,
        "w2_back": w2_back,
        "noise_S": noise_S,
        "noise_T": noise_T,
    }


def _run_forage_arm(
    world: dict,
    *,
    snapshot_t: int | None = None,
    rw_schedule: list[tuple[float, float]] | None = None,
    **step_kwargs,
) -> dict:
    x0, y0 = world["x0"], world["y0"]
    ux, uy = math.cos(world["theta_food"]), math.sin(world["theta_food"])
    st = make_initial_state(x0, y0)
    snap = None
    for t in range(FORAGE_STEPS):
        frac = min(1.0, t / float(DRIFT_HORIZON))
        fx = (x0 + DRIFT_DIST * frac * ux) % GRID_N
        fy = (y0 + DRIFT_DIST * frac * uy) % GRID_N
        if 200 <= t < 430:
            tx = (fx - world["w1_back"] * ux) % GRID_N
            ty = (fy - world["w1_back"] * uy) % GRID_N
            ts = 0.85
        elif 820 <= t < 1180:
            tx = (fx - world["w2_back"] * ux) % GRID_N
            ty = (fy - world["w2_back"] * uy) % GRID_N
            ts = 2.65
        else:
            tx, ty, ts = None, None, 0.0
        f_idx = t // 25
        rw_vel = rw_schedule[t // RW_TUMBLE_PERIOD] if rw_schedule is not None else None
        st = step_pde(
            st,
            food_pos=(fx, fy),
            tox_pos=(tx, ty) if tx is not None else None,
            tox_strength=ts,
            env_noise_S=world["noise_S"][f_idx],
            env_noise_T=world["noise_T"][f_idx],
            random_walk_vel=rw_vel,
            **step_kwargs,
        )
        if snapshot_t is not None and t == snapshot_t:
            snap = clone_state(st)
    sm = shell_metrics(st["C"], st["M"], st["T"])
    disp = torus_distance(x0, y0, sm["cx"], sm["cy"]) if sm["C_tot"] >= 1e-4 else 0.0
    sm["disp"] = disp
    sm["H_tot"] = float(st["H"].sum().item())
    sm["V_tot"] = float(st["V"].sum().item())
    if snapshot_t is not None:
        return sm, snap
    return sm


def _run_wound_subexp(world: dict) -> dict:
    x0, y0 = world["x0"], world["y0"]
    ang = world["wound_angle"]
    rad = math.radians(ang)
    tx = (x0 + 4.4 * math.cos(rad)) % GRID_N
    ty = (y0 + 4.4 * math.sin(rad)) % GRID_N
    res = {}
    for label, en_v in (("intact_V", True), ("no_V", False)):
        st = make_initial_state(x0, y0)
        for t in range(250):
            st = step_pde(
                st,
                food_pos=(x0, y0),
                env_noise_S=world["noise_S"][t // 25],
                env_noise_T=world["noise_T"][t // 25],
                enable_valence_repair=en_v,
            )
        sm_pre = shell_metrics(st["C"], st["M"], st["T"])
        st = wound_membrane(st, angle_deg=ang, arc_deg=155.0)
        sm_cut = shell_metrics(st["C"], st["M"], st["T"])
        v_peak = 0.0
        for tw in range(550):
            ts = 1.05 if tw < 185 else 0.0
            f_idx = (250 + tw) // 25
            st = step_pde(
                st,
                food_pos=(x0, y0),
                tox_pos=(tx, ty) if ts > 0.0 else None,
                tox_strength=ts,
                env_noise_S=world["noise_S"][f_idx],
                env_noise_T=world["noise_T"][f_idx],
                enable_valence_repair=en_v,
            )
            v_peak = max(v_peak, float(st["V"].max().item()))
        sm_post = shell_metrics(st["C"], st["M"], st["T"])
        res[label] = {
            "pre_comp": sm_pre["ring_comp"],
            "cut_comp": sm_cut["ring_comp"],
            "post_comp": sm_post["ring_comp"],
            "post_C": sm_post["C_tot"],
            "post_M": sm_post["M_tot"],
            "post_rc": sm_post["ring_contrast"],
            "v_peak": v_peak,
        }
    return res


def _run_interventions_i12_i13(world: dict, donor_snap: dict, naive_snap: dict) -> dict:
    x0, y0 = world["x0"], world["y0"]
    ux, uy = math.cos(world["theta_food"]), math.sin(world["theta_food"])

    # I12: Direct internal stress V injection in calm unwounded cell (identical external calm fields)
    st_calm = make_initial_state(x0, y0)
    for t in range(250):
        st_calm = step_pde(
            st_calm,
            food_pos=(x0, y0),
            env_noise_S=world["noise_S"][t // 25],
            env_noise_T=world["noise_T"][t // 25],
        )
    st_sham = clone_state(st_calm)
    st_inj = clone_state(st_calm)
    st_inj["V"] = st_inj["V"] + 0.70 * (st_inj["C"] > 0.30).to(torch.float64)
    for t in range(120):
        f_idx = (250 + t) // 25
        st_sham = step_pde(st_sham, food_pos=(x0, y0), env_noise_S=world["noise_S"][f_idx], env_noise_T=world["noise_T"][f_idx])
        st_inj = step_pde(st_inj, food_pos=(x0, y0), env_noise_S=world["noise_S"][f_idx], env_noise_T=world["noise_T"][f_idx])
    M_sham = float(st_sham["M"].sum().item())
    M_inj = float(st_inj["M"].sum().item())

    # I13: Canonical Pre-Wave-1 Memory-Transplant Rescue at t=199 -> 820 with consolidate_h=False
    cx_d, cy_d = circular_centroid(donor_snap["C"])
    cx_r, cy_r = circular_centroid(naive_snap["C"])
    dx_s = int(round((cx_r - cx_d + GRID_N / 2.0) % GRID_N - GRID_N / 2.0))
    dy_s = int(round((cy_r - cy_d + GRID_N / 2.0) % GRID_N - GRID_N / 2.0))
    H_aligned = torch.roll(torch.roll(donor_snap["H"], shifts=dy_s, dims=0), shifts=dx_s, dims=1)
    H_aligned = H_aligned * ((naive_snap["C"] + naive_snap["M"]) > 0.05).to(torch.float64)

    st_naive = clone_state(naive_snap)
    st_trans = clone_state(naive_snap)
    st_trans["H"] = H_aligned.clone()
    for t in range(200, 820):
        frac = min(1.0, t / float(DRIFT_HORIZON))
        fx = (x0 + DRIFT_DIST * frac * ux) % GRID_N
        fy = (y0 + DRIFT_DIST * frac * uy) % GRID_N
        if 200 <= t < 430:
            tx = (fx - world["w1_back"] * ux) % GRID_N
            ty = (fy - world["w1_back"] * uy) % GRID_N
            ts = 0.85
        else:
            tx, ty, ts = None, None, 0.0
        f_idx = t // 25
        st_naive = step_pde(
            st_naive,
            food_pos=(fx, fy),
            tox_pos=(tx, ty) if tx is not None else None,
            tox_strength=ts,
            env_noise_S=world["noise_S"][f_idx],
            env_noise_T=world["noise_T"][f_idx],
            consolidate_h=False,
        )
        st_trans = step_pde(
            st_trans,
            food_pos=(fx, fy),
            tox_pos=(tx, ty) if tx is not None else None,
            tox_strength=ts,
            env_noise_S=world["noise_S"][f_idx],
            env_noise_T=world["noise_T"][f_idx],
            consolidate_h=False,
        )
    C_naive = float(st_naive["C"].sum().item())
    C_trans = float(st_trans["C"].sum().item())
    return {
        "i12_M_sham": M_sham,
        "i12_M_inj": M_inj,
        "i12_dM": M_inj - M_sham,
        "i13_H_donor": float(H_aligned.sum().item()),
        "i13_C_naive": C_naive,
        "i13_C_trans": C_trans,
        "i13_dC": C_trans - C_naive,
    }


def run_single_seed(seed: int) -> dict:
    """Run all 8 arms + wound healing + I12 + I13 for one seed with strict RNG isolation."""
    torch.manual_seed(seed)
    t0 = time.perf_counter()
    world = _gen_world_schedule(seed)

    af_metrics, donor_snap = _run_forage_arm(world, snapshot_t=819)
    no_h_metrics, naive_snap = _run_forage_arm(world, snapshot_t=199, enable_memory_h=False)
    arms = {
        "adaptive_full": af_metrics,
        "no_membrane_synth": _run_forage_arm(world, enable_membrane_synth=False),
        "no_catalyst_regen": _run_forage_arm(world, enable_catalyst_regen=False),
        "starvation_control": _run_forage_arm(world, food_strength=0.0),
        "non_motile_passive": _run_forage_arm(world, enable_chemotaxis=False),
        "blind_random_walk": _run_forage_arm(world, enable_chemotaxis=False, rw_schedule=world["rw_vels"]),
        "no_valence_v": _run_forage_arm(world, enable_valence_repair=False),
        "no_memory_h": no_h_metrics,
    }
    wound = _run_wound_subexp(world)
    interv = _run_interventions_i12_i13(world, donor_snap, naive_snap)

    af = arms["adaptive_full"]
    checks = {
        "c01_alive": (af["C_tot"] >= 15.0) and (af["M_tot"] >= 20.0),
        "c02_topological_closure": (af["ring_comp"] >= 0.90) and (af["ring_contrast"] >= 2.0),
        "c03_confinement_and_gradient": (af["confinement"] >= 50.0) and (af["T_in"] < 0.25 * max(af["T_out"], 1e-6)),
        "c04_adaptive_migration": af["disp"] >= 8.0,
        "c05_beats_no_membrane": arms["no_membrane_synth"]["C_tot"] < 1.0,
        "c06_beats_no_catalyst": (arms["no_catalyst_regen"]["C_tot"] < 1.0) and (arms["no_catalyst_regen"]["M_tot"] < 5.0),
        "c07_beats_starvation": (arms["starvation_control"]["C_tot"] < 1.0) and (arms["starvation_control"]["M_tot"] < 5.0),
        "c08_beats_non_motile_and_random": (
            arms["non_motile_passive"]["C_tot"] < 1.0 and arms["blind_random_walk"]["C_tot"] < 1.0
        ),
        "c09_beats_no_valence": arms["no_valence_v"]["C_tot"] < 1.0,
        "c10_beats_no_memory_h": (af["C_tot"] - arms["no_memory_h"]["C_tot"]) >= 12.0,
        "c11_wound_healing_v_gated": (
            wound["intact_V"]["cut_comp"] <= 0.75
            and wound["intact_V"]["post_comp"] >= 0.90
            and wound["intact_V"]["post_C"] >= 20.0
            and (wound["intact_V"]["post_C"] - wound["no_V"]["post_C"]) >= 10.0
            and (wound["intact_V"]["post_comp"] - wound["no_V"]["post_comp"]) >= 0.25
        ),
        "c12_interventions_i12_i13": (interv["i12_dM"] >= 0.80) and (interv["i13_dC"] >= 2.0),
    }
    pass_all = all(checks.values())
    return {
        "seed": seed,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "pass_all": pass_all,
        "checks": checks,
        "arms": arms,
        "wound": wound,
        "interventions": interv,
        **STANDING_GOVERNANCE,
    }


def _worker_run(seed: int) -> dict:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    return run_single_seed(seed)


def _binomial_p_ge(k: int, n: int, p0: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p0**i) * ((1.0 - p0) ** (n - i)) for i in range(k, n + 1))


def summarize(records: list[dict], suite_name: str) -> dict:
    n = len(records)
    n_pass = sum(1 for r in records if r["pass_all"])
    check_names = list(records[0]["checks"].keys())
    check_rates = {c: sum(1 for r in records if r["checks"][c]) for c in check_names}
    arm_names = list(records[0]["arms"].keys())
    med_C = {a: round(statistics.median(r["arms"][a]["C_tot"] for r in records), 4) for a in arm_names}
    med_M = {a: round(statistics.median(r["arms"][a]["M_tot"] for r in records), 4) for a in arm_names}
    verdict = (
        "POSITIVE_PHASE10_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_ACQUIRED"
        if (suite_name == "confirmatory" and n == 32 and n_pass >= 26)
        else ("ENGINEERING_PASS" if (suite_name == "engineering" and n_pass >= max(1, int(0.75 * n))) else "NEGATIVE_OR_INCOMPLETE")
    )
    return {
        "suite": suite_name,
        "n_seeds": n,
        "n_pass_all": n_pass,
        "pass_rate": round(n_pass / max(1, n), 4),
        "p_value_vs_half": _binomial_p_ge(n_pass, n, 0.5),
        "verdict": verdict,
        "check_counts": check_rates,
        "median_C_tot": med_C,
        "median_M_tot": med_M,
        "median_full_disp": round(statistics.median(r["arms"]["adaptive_full"]["disp"] for r in records), 4),
        "median_full_ring_comp": round(statistics.median(r["arms"]["adaptive_full"]["ring_comp"] for r in records), 4),
        "median_full_ring_contrast": round(statistics.median(r["arms"]["adaptive_full"]["ring_contrast"] for r in records), 4),
        "median_full_confinement": round(statistics.median(r["arms"]["adaptive_full"]["confinement"] for r in records), 2),
        "median_wound_intact_C": round(statistics.median(r["wound"]["intact_V"]["post_C"] for r in records), 4),
        "median_wound_noV_C": round(statistics.median(r["wound"]["no_V"]["post_C"] for r in records), 4),
        "median_wound_intact_comp": round(statistics.median(r["wound"]["intact_V"]["post_comp"] for r in records), 4),
        "median_wound_noV_comp": round(statistics.median(r["wound"]["no_V"]["post_comp"] for r in records), 4),
        "median_i12_dM": round(statistics.median(r["interventions"]["i12_dM"] for r in records), 4),
        "median_i13_dC": round(statistics.median(r["interventions"]["i13_dC"] for r in records), 4),
        "precautionary_governance": dict(STANDING_GOVERNANCE),
        **STANDING_GOVERNANCE,
    }


def _max_nested_abs_diff(a, b) -> float:
    if isinstance(a, dict) and isinstance(b, dict):
        return max((_max_nested_abs_diff(a[k], b[k]) for k in a if k != "elapsed_s"), default=0.0)
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return abs(float(a) - float(b))
    if isinstance(a, bool):
        return 0.0 if a == b else 1.0
    return 0.0


def run_audit_replay(jsonl_path: Path, out_path: Path, audit_seeds: tuple[int, ...] = AUDIT_SEEDS) -> dict:
    """Independently replay audit_seeds from fresh state and verify 0.00e+00 match against recorded JSONL."""
    recorded = {}
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            recorded[int(rec["seed"])] = rec

    details = []
    max_err = 0.0
    for s in audit_seeds:
        fresh = _worker_run(s)
        orig = recorded[s]
        err = _max_nested_abs_diff(fresh, orig)
        max_err = max(max_err, err)
        details.append({"seed": s, "max_abs_err": err, "pass_all_match": fresh["pass_all"] == orig["pass_all"]})
    per_seed_checks = len(recorded[audit_seeds[0]]["arms"]) + 4
    n_checks = len(audit_seeds) * per_seed_checks
    n_exact = sum(1 for d in details if d["max_abs_err"] == 0.0) * per_seed_checks
    audit = {
        "source_jsonl": str(jsonl_path.name),
        "n_audit_seeds": len(audit_seeds),
        "n_audits": n_checks,
        "n_replays": n_exact,
        "max_abs_err": max_err,
        "all_passed": (max_err == 0.0) and all(d["pass_all_match"] for d in details),
        "details": details,
        "precautionary_governance": dict(STANDING_GOVERNANCE),
        **STANDING_GOVERNANCE,
    }
    out_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 10 autopoietic_aco_v1_1 suite.")
    parser.add_argument("--suite", choices=("engineering", "confirmatory"), required=True)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--out-dir", type=str, required=True)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = list(range(19200, 19208)) if args.suite == "engineering" else list(range(19300, 19332))

    t0 = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        records = list(ex.map(_worker_run, seeds))
    records.sort(key=lambda r: r["seed"])

    jsonl_path = out_dir / "results.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")

    summary = summarize(records, args.suite)
    summary["total_wall_s"] = round(time.perf_counter() - t0, 2)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))

    if args.audit and args.suite == "confirmatory":
        audit = run_audit_replay(jsonl_path, out_dir / "audit_replay.json")
        print("AUDIT_REPLAY:", json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
