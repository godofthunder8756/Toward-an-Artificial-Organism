"""Unified 4-Gate Runner for Phase 10 v3.1 (`autopoietic_aco_v3_1`, CG-0 Clean Baseline).

Seeds (strictly disjoint from all prior phases <= 21131):
  - Engineering:  22000..22007 (8 seeds)
  - Confirmatory: 22100..22131 (32 fresh untouched seeds — NEVER run until after Commit 1 freeze push!)
  - Audit Replay: 22100, 22107, 22115, 22131
  - Audit Battery Stochastic Seeds: 22100, 22101, 22102, 22103 (strictly inside confirmatory block, ZERO overlap with engineering!)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import platform
import statistics
import sys
import time
from pathlib import Path

import torch

from autopoietic_aco_v3_1 import audits
from autopoietic_aco_v3_1 import chemistry as chem
from autopoietic_aco_v3_1 import independent_raw_eval
from autopoietic_aco_v3_1 import topology as topo

FORAGE_STEPS: int = 1800
CHECKPOINT_EVERY: int = 50
DRIFT_DIST: float = 14.5
DRIFT_HORIZON: int = 1450
RW_TUMBLE_PERIOD: int = 100
RW_SPEED: float = 0.16
AUDIT_SEEDS: tuple[int, ...] = (22100, 22107, 22115, 22131)
CONFIRMATORY_AUDIT_BATTERY_SEEDS: tuple[int, ...] = (22100, 22101, 22102, 22103)

STANDING_GOVERNANCE = {
    "bounded_finite_horizon": True,
    "open_ended_goal_preservation": False,
    "physical_biochemistry_synthesized": False,
    "thermodynamic_closure_claimed": False,
    "c7_phenomenal_claim_made": False,
}


def _gen_world_schedule(seed: int) -> dict:
    gen = torch.Generator(device="cpu").manual_seed(seed)
    theta_food = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 2.0 * math.pi)
    ux, uy = math.cos(theta_food), math.sin(theta_food)
    mid_x = 20.0 + 1.5 * (2.0 * float(torch.rand((), generator=gen, dtype=torch.float64).item()) - 1.0)
    mid_y = 20.0 + 1.5 * (2.0 * float(torch.rand((), generator=gen, dtype=torch.float64).item()) - 1.0)
    x0 = mid_x - 0.5 * DRIFT_DIST * ux
    y0 = mid_y - 0.5 * DRIFT_DIST * uy
    n_frames = FORAGE_STEPS // 25 + 1
    noise_S = 0.012 * torch.randn((n_frames, chem.GRID_N_DEFAULT, chem.GRID_N_DEFAULT), generator=gen, dtype=torch.float64)

    rw_gen = torch.Generator(device="cpu").manual_seed(seed + 1_000_000)
    n_tumbles = (FORAGE_STEPS + RW_TUMBLE_PERIOD - 1) // RW_TUMBLE_PERIOD
    rw_angles = torch.rand((n_tumbles,), generator=rw_gen, dtype=torch.float64) * (2.0 * math.pi)
    rw_vels = [(RW_SPEED * math.cos(float(a)), RW_SPEED * math.sin(float(a))) for a in rw_angles]

    return {
        "x0": x0,
        "y0": y0,
        "theta_food": theta_food,
        "rw_vels": rw_vels,
        "noise_S": noise_S,
    }


def _run_forage_arm(
    world: dict,
    *,
    rw_schedule: list[tuple[float, float]] | None = None,
    record_checkpoints: bool = False,
    **step_kwargs,
) -> dict:
    x0, y0 = world["x0"], world["y0"]
    ux, uy = math.cos(world["theta_food"]), math.sin(world["theta_food"])
    st = chem.make_initial_state(x0, y0)
    c0 = float(st["C_init"].sum().item())
    m0 = float(st["M_init"].sum().item())
    k_rim = chem.make_neighborhood_kernel("gaussian", 1.0)
    k_disk = chem.make_disk_kernel(2.2, 1.0)

    mot_paid_tot = 0.0
    checkpoints = []
    for t in range(1, FORAGE_STEPS + 1):
        frac = min(1.0, (t - 1) / float(DRIFT_HORIZON))
        fx = x0 + DRIFT_DIST * frac * ux
        fy = y0 + DRIFT_DIST * frac * uy
        if 250 <= t < 550:
            tw = chem.T_AMBIENT + 0.55
        elif 950 <= t < 1400:
            tw = chem.T_AMBIENT + 1.85
        else:
            tw = chem.T_AMBIENT
        f_idx = (t - 1) // 25
        rw_v = rw_schedule[(t - 1) // RW_TUMBLE_PERIOD] if rw_schedule is not None else None
        st, fl = chem.step_v3(
            st,
            food_pos=(fx, fy),
            t_walls=(tw, tw, tw, tw),
            env_noise_S=world["noise_S"][f_idx],
            random_walk_vel=rw_v,
            k_rim=k_rim,
            k_disk=k_disk,
            **step_kwargs,
        )
        mot_paid_tot += fl["mot_S_paid"]
        if record_checkpoints and (t % CHECKPOINT_EVERY == 0):
            C = st["C_init"] + st["C_new"]
            M = st["M_init"] + st["M_new"]
            ff25 = topo.flood_fill_enclosure(C, M, st["T"], tau=0.25)
            ff30 = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
            checkpoints.append({
                "step": t,
                "C_tot": round(float(C.sum().item()), 4),
                "M_tot": round(float(M.sum().item()), 4),
                "C_init_frac": round(float(st["C_init"].sum().item()) / c0, 6),
                "M_init_frac": round(float(st["M_init"].sum().item()) / m0, 6),
                "enclosed_C_frac_tau25": round(float(ff25["enclosed_C_frac"]), 4),
                "exterior_C_frac_tau25": round(float(ff25["exterior_C_frac"]), 6),
                "n_interior_px_tau25": int(ff25["n_interior_px"]),
                "largest_comp_frac_tau25": round(float(ff25["largest_comp_frac"]), 4),
                "enclosed_C_frac_tau30": round(float(ff30["enclosed_C_frac"]), 4),
                "exterior_C_frac_tau30": round(float(ff30["exterior_C_frac"]), 6),
            })

    C = st["C_init"] + st["C_new"]
    M = st["M_init"] + st["M_new"]
    c_tot = float(C.sum().item())
    m_tot = float(M.sum().item())
    ff = topo.flood_fill_enclosure(C, M, st["T"], tau=0.30)
    cx, cy = chem.centroid_phys(C)
    disp = math.hypot(cx - x0, cy - y0) if c_tot >= 1e-4 else 0.0
    out = {
        "C_tot": round(c_tot, 4),
        "M_tot": round(m_tot, 4),
        "C_init_frac": round(float(st["C_init"].sum().item()) / c0, 6),
        "M_init_frac": round(float(st["M_init"].sum().item()) / m0, 6),
        "disp": round(disp, 4),
        "mot_S_paid": round(mot_paid_tot, 4),
        "enclosed_C_frac": round(float(ff["enclosed_C_frac"]), 4),
        "exterior_C_frac": round(float(ff["exterior_C_frac"]), 6),
        "n_interior_px": int(ff["n_interior_px"]),
        "n_mem_components": int(ff["n_mem_components"]),
        "largest_comp_frac": round(float(ff["largest_comp_frac"]), 4),
        "T_in": round(float(ff["T_in"]), 4),
        "T_out": round(float(ff["T_out"]), 4),
    }
    if record_checkpoints:
        out["checkpoints"] = checkpoints
        out["tau_sweep"] = {
            k: {
                "enclosed_C_frac": round(float(v["enclosed_C_frac"]), 4),
                "exterior_C_frac": round(float(v["exterior_C_frac"]), 6),
                "n_interior_px": int(v["n_interior_px"]),
            }
            for k, v in topo.threshold_sensitivity_sweep(C, M, st["T"]).items()
        }
    return out


def run_single_seed(seed: int) -> dict:
    torch.manual_seed(seed)
    t0 = time.perf_counter()
    world = _gen_world_schedule(seed)

    arms = {
        "intact_full": _run_forage_arm(world, record_checkpoints=True),
        "no_membrane_synth": _run_forage_arm(world, enable_membrane_synth=False),
        "permeable_membrane": _run_forage_arm(world, membrane_blocks_T=False),
        "no_catalyst_regen": _run_forage_arm(world, enable_catalyst_regen=False),
        "starvation_control": _run_forage_arm(world, food_strength=0.0),
        "non_motile": _run_forage_arm(world, enable_chemotaxis=False),
        "blind_random_walk": _run_forage_arm(world, enable_chemotaxis=False, rw_schedule=world["rw_vels"]),
    }

    af = arms["intact_full"]
    cps = af["checkpoints"]
    all_cp_ok = (
        len(cps) == 36
        and all(
            cp["enclosed_C_frac_tau25"] >= 0.65
            and cp["exterior_C_frac_tau25"] <= 0.02
            and cp["n_interior_px_tau25"] >= 9
            and cp["largest_comp_frac_tau25"] >= 0.80
            for cp in cps
        )
        and af["enclosed_C_frac"] >= 0.80
        and af["exterior_C_frac"] <= 0.01
        and af["n_interior_px"] >= 9
        and af["largest_comp_frac"] >= 0.80
    )
    checks = {
        "c01_alive": (af["C_tot"] >= 15.0) and (af["M_tot"] >= 15.0),
        "c02_continuous_36cp_topological_enclosure": all_cp_ok,
        "c03_transmembrane_gradient": af["T_in"] < 0.25 * max(af["T_out"], 1e-6),
        "c04_near_complete_material_replacement": (af["C_init_frac"] < 0.01) and (af["M_init_frac"] < 0.01),
        "c05_precursor_paid_migration": (af["disp"] >= 7.0) and (af["mot_S_paid"] > 1.0),
        "c06_beats_no_membrane_synth": arms["no_membrane_synth"]["C_tot"] < 1.0,
        "c07_beats_permeable_membrane": arms["permeable_membrane"]["C_tot"] < 1.0,
        "c08_beats_no_catalyst_regen": (arms["no_catalyst_regen"]["C_tot"] < 1.0) and (arms["no_catalyst_regen"]["M_tot"] < 5.0),
        "c09_beats_starvation": (arms["starvation_control"]["C_tot"] < 1.0) and (arms["starvation_control"]["M_tot"] < 5.0),
        "c10_beats_non_motile_and_unbiased_rw": (
            arms["non_motile"]["C_tot"] < 1.0 and arms["blind_random_walk"]["C_tot"] < 1.0
        ),
    }
    return {
        "seed": seed,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "pass_all": all(checks.values()),
        "checks": checks,
        "arms": arms,
        **STANDING_GOVERNANCE,
    }


def _worker(seed: int) -> dict:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    return run_single_seed(seed)


def _binom_ge(k: int, n: int, p0: float = 0.5) -> float:
    return sum(math.comb(n, i) * (p0**i) * ((1.0 - p0) ** (n - i)) for i in range(k, n + 1))


def summarize(
    records: list[dict],
    suite_name: str,
    *,
    replay_ok: bool | None = None,
    numpy_ref_ok: bool | None = None,
) -> dict:
    n = len(records)
    n_pass = sum(1 for r in records if r["pass_all"])
    ckeys = list(records[0]["checks"].keys())
    ccounts = {c: sum(1 for r in records if r["checks"][c]) for c in ckeys}
    akeys = list(records[0]["arms"].keys())
    med_C = {a: round(statistics.median(r["arms"][a]["C_tot"] for r in records), 4) for a in akeys}
    med_M = {a: round(statistics.median(r["arms"][a]["M_tot"] for r in records), 4) for a in akeys}

    gates = {
        "gate1_confirmatory_ge_26_of_32": (suite_name == "confirmatory" and n == 32 and n_pass >= 26),
        "gate3_replays_28_of_28_exact": bool(replay_ok) if replay_ok is not None else False,
        "gate4_numpy_ref_lt_1e_10_all_6_arms": bool(numpy_ref_ok) if numpy_ref_ok is not None else False,
    }
    if suite_name == "confirmatory":
        verdict = (
            "POSITIVE_PHASE10_V3_1_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED"
            if all(gates.values())
            else "NEGATIVE_OR_INCOMPLETE"
        )
    else:
        verdict = "ENGINEERING_PASS" if (n_pass >= max(1, int(0.75 * n))) else "NEGATIVE_OR_INCOMPLETE"

    return {
        "suite": suite_name,
        "n_seeds": n,
        "n_pass_all": n_pass,
        "pass_rate": round(n_pass / n, 4),
        "binomial_p_vs_50pct": _binom_ge(n_pass, n, 0.5),
        "gates": gates,
        "verdict": verdict,
        "criterion_pass_counts": ccounts,
        "median_C": med_C,
        "median_M": med_M,
        "median_enclosed_C_frac": round(statistics.median(r["arms"]["intact_full"]["enclosed_C_frac"] for r in records), 4),
        "median_min_checkpoint_encl_tau25": round(
            statistics.median(min(cp["enclosed_C_frac_tau25"] for cp in r["arms"]["intact_full"]["checkpoints"]) for r in records), 4
        ),
        "median_max_checkpoint_ext_tau25": round(
            statistics.median(max(cp["exterior_C_frac_tau25"] for cp in r["arms"]["intact_full"]["checkpoints"]) for r in records), 6
        ),
        "median_T_in": round(statistics.median(r["arms"]["intact_full"]["T_in"] for r in records), 4),
        "median_T_out": round(statistics.median(r["arms"]["intact_full"]["T_out"] for r in records), 4),
        "median_disp": round(statistics.median(r["arms"]["intact_full"]["disp"] for r in records), 4),
        "median_mot_S_paid": round(statistics.median(r["arms"]["intact_full"]["mot_S_paid"] for r in records), 4),
        "median_C_init_retained_frac": round(statistics.median(r["arms"]["intact_full"]["C_init_frac"] for r in records), 6),
        "median_M_init_retained_frac": round(statistics.median(r["arms"]["intact_full"]["M_init_frac"] for r in records), 6),
        "runtime_environment": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "platform": platform.platform(),
        },
        "governance_flags": dict(STANDING_GOVERNANCE),
    }


def _max_diff(a: object, b: object) -> float:
    if isinstance(a, dict) and isinstance(b, dict):
        return max((_max_diff(a[k], b[k]) for k in a if k in b), default=0.0)
    if isinstance(a, list) and isinstance(b, list):
        return max((_max_diff(x, y) for x, y in zip(a, b)), default=0.0) if len(a) == len(b) else float("inf")
    if isinstance(a, bool) or isinstance(b, bool):
        return 0.0 if a == b else 1.0
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b))
    return 0.0


def run_replay_audit(records: list[dict], audit_seeds: tuple[int, ...] = AUDIT_SEEDS) -> dict:
    by_seed = {r["seed"]: r for r in records}
    max_err = 0.0
    entries = []
    n_arms_tot = 0
    for s in audit_seeds:
        orig = by_seed[s]
        fresh = _worker(s)
        err = _max_diff(orig["arms"], fresh["arms"])
        max_err = max(max_err, err)
        n_arms = len(orig["arms"])
        n_arms_tot += n_arms
        entries.append({
            "seed": s,
            "n_arms": n_arms,
            "max_abs_err": err,
            "checks_exact_match": orig["checks"] == fresh["checks"],
            "pass_all_match": orig["pass_all"] == fresh["pass_all"],
        })
    all_ok = all(e["max_abs_err"] == 0.0 and e["checks_exact_match"] for e in entries)
    return {
        "replay_type": "deterministic_same_implementation_reproduction",
        "n_replays": n_arms_tot if all_ok else 0,
        "n_audits": n_arms_tot,
        "max_abs_err": max_err,
        "all_passed": all_ok,
        "entries": entries,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run autopoietic_aco_v3_1 engineering or full 4-gate confirmatory suite.")
    parser.add_argument("--suite", choices=["engineering", "confirmatory"], required=True)
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    torch.set_num_threads(1)

    seeds = list(range(22000, 22008)) if args.suite == "engineering" else list(range(22100, 22132))
    out_dir = args.out_dir or Path(f"autopoietic_aco_results_v3_1/{args.suite}")
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        records = list(ex.map(_worker, seeds))
    records.sort(key=lambda r: r["seed"])
    (out_dir / "results.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    replay_ok = None
    numpy_ref_ok = None
    if args.suite == "confirmatory":
        replay = run_replay_audit(records, AUDIT_SEEDS)
        (out_dir / "audit_replay.json").write_text(json.dumps(replay, indent=2) + "\n", encoding="utf-8")
        replay_ok = bool(replay["all_passed"]) and replay["max_abs_err"] == 0.0 and replay["n_replays"] == 28
        print(f"  replay: {replay['n_replays']}/{replay['n_audits']} exact={replay['all_passed']} max_err={replay['max_abs_err']:.2e}")

        ta = time.perf_counter()
        bat = audits.run_all_audit_experiments(CONFIRMATORY_AUDIT_BATTERY_SEEDS)
        bat["elapsed_s"] = round(time.perf_counter() - ta, 2)
        bat["governance_flags"] = dict(STANDING_GOVERNANCE)
        (out_dir / "audit_battery.json").write_text(json.dumps(bat, indent=2) + "\n", encoding="utf-8")
        ref = bat["p10_10_reference_solver"]
        numpy_ref_ok = bool(ref["agrees_within_1e_10"]) and float(ref["max_abs_diff"]) < 1e-10
        print(f"  audit_battery ({bat['elapsed_s']}s): NumPy max_abs_diff={ref['max_abs_diff']:.3e}, agrees_lt_1e_10={numpy_ref_ok}")

    summ = summarize(records, args.suite, replay_ok=replay_ok, numpy_ref_ok=numpy_ref_ok)
    summ["wall_elapsed_s"] = round(time.perf_counter() - t0, 2)
    (out_dir / "summary.json").write_text(json.dumps(summ, indent=2) + "\n", encoding="utf-8")
    print(f"[{args.suite}] {summ['n_pass_all']}/{summ['n_seeds']} PASS | verdict={summ['verdict']} | wall={summ['wall_elapsed_s']}s")
    print("  criterion_pass_counts:", summ["criterion_pass_counts"])
    print("  median_C:", summ["median_C"])

    raw_ev = independent_raw_eval.evaluate_raw_directory(out_dir)
    (out_dir / "independent_raw_eval.json").write_text(json.dumps(raw_ev, indent=2) + "\n", encoding="utf-8")
    print(f"  independent_raw_eval exact_match={raw_ev['exact_match_with_summary']} gates={raw_ev['recomputed_gates']}")
    if not raw_ev["exact_match_with_summary"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
