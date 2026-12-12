"""Main Runner for Phase 10 Independent Audit Remediation (`autopoietic_aco_v2`).

Seeds (strictly disjoint from all prior phases <= 19607):
  - Engineering:  20000..20007 (8 seeds)
  - Confirmatory: 20100..20131 (32 fresh untouched seeds — NEVER run until after Commit 1 freeze push!)
  - Audit Replay: 20100, 20107, 20115, 20131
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

from autopoietic_aco_v2 import audits
from autopoietic_aco_v2 import chemistry as chem
from autopoietic_aco_v2 import independent_raw_eval
from autopoietic_aco_v2 import reference_solver_numpy as np_ref
from autopoietic_aco_v2 import topology as topo

FORAGE_STEPS: int = 1800
DRIFT_DIST: float = 14.5
DRIFT_HORIZON: int = 1450
RW_TUMBLE_PERIOD: int = 100
RW_SPEED: float = 0.16
AUDIT_SEEDS: tuple[int, ...] = (20100, 20107, 20115, 20131)

STANDING_GOVERNANCE = {
    "bounded_finite_horizon": True,
    "open_ended_goal_preservation": False,
    "physical_biochemistry_synthesized": False,
    "thermodynamic_closure_claimed": False,
    "c7_phenomenal_claim_made": False,
}


def _gen_world_schedule(seed: int) -> dict:
    """Deterministically generate bounded-dish trajectory, noise, and unbiased run-and-tumble headings."""
    gen = torch.Generator(device="cpu").manual_seed(seed)
    # Pick start & drift direction so entire 12.0-unit trajectory stays >= 8.0 units away from outer dish walls!
    theta_food = float(torch.rand((), generator=gen, dtype=torch.float64).item() * 2.0 * math.pi)
    ux, uy = math.cos(theta_food), math.sin(theta_food)
    mid_x = 20.0 + 1.5 * (2.0 * float(torch.rand((), generator=gen, dtype=torch.float64).item()) - 1.0)
    mid_y = 20.0 + 1.5 * (2.0 * float(torch.rand((), generator=gen, dtype=torch.float64).item()) - 1.0)
    x0 = mid_x - 0.5 * DRIFT_DIST * ux
    y0 = mid_y - 0.5 * DRIFT_DIST * uy
    n_frames = FORAGE_STEPS // 25 + 1
    noise_S = 0.012 * torch.randn((n_frames, chem.GRID_N_DEFAULT, chem.GRID_N_DEFAULT), generator=gen, dtype=torch.float64)

    # Strictly independent unbiased run-and-tumble headings (ZERO coupling to theta_food!)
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
        st, fl = chem.step_v2(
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
        if record_checkpoints and t in (600, 1200, 1800):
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
                "exterior_C_frac_tau25": round(float(ff25["exterior_C_frac"]), 4),
                "n_interior_px_tau25": int(ff25["n_interior_px"]),
                "largest_comp_frac_tau25": round(float(ff25["largest_comp_frac"]), 4),
                "enclosed_C_frac_tau30": round(float(ff30["enclosed_C_frac"]), 4),
                "n_interior_px_tau30": int(ff30["n_interior_px"]),
                "largest_comp_frac_tau30": round(float(ff30["largest_comp_frac"]), 4),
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
        "n_interior_px": int(ff["n_interior_px"]),
        "n_mem_components": int(ff["n_mem_components"]),
        "largest_comp_frac": round(float(ff["largest_comp_frac"]), 4),
        "T_in": round(float(ff["T_in"]), 4),
        "T_out": round(float(ff["T_out"]), 4),
    }
    if record_checkpoints:
        out["checkpoints"] = checkpoints
        out["tau_sweep"] = {
            k: {"enclosed_C_frac": round(float(v["enclosed_C_frac"]), 4), "n_interior_px": int(v["n_interior_px"])}
            for k, v in topo.threshold_sensitivity_sweep(C, M, st["T"]).items()
        }
    return out


def run_single_seed(seed: int) -> dict:
    """Run all 7 core constitutive-closure & motility arms for one seed."""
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
    all_cp_enclosed = all(
        cp["enclosed_C_frac_tau25"] >= 0.70
        and cp["exterior_C_frac_tau25"] <= 0.05
        and cp["n_interior_px_tau25"] >= 9
        and cp["largest_comp_frac_tau25"] >= 0.80
        for cp in cps
    ) and (af["enclosed_C_frac"] >= 0.85 and af["n_interior_px"] >= 9 and af["largest_comp_frac"] >= 0.80)
    checks = {
        "c01_alive": (af["C_tot"] >= 15.0) and (af["M_tot"] >= 15.0),
        "c02_rigorous_topological_enclosure": all_cp_enclosed,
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


def summarize(records: list[dict], suite_name: str) -> dict:
    n = len(records)
    n_pass = sum(1 for r in records if r["pass_all"])
    ckeys = list(records[0]["checks"].keys())
    ccounts = {c: sum(1 for r in records if r["checks"][c]) for c in ckeys}
    akeys = list(records[0]["arms"].keys())
    med_C = {a: round(statistics.median(r["arms"][a]["C_tot"] for r in records), 4) for a in akeys}
    med_M = {a: round(statistics.median(r["arms"][a]["M_tot"] for r in records), 4) for a in akeys}
    verdict = (
        "POSITIVE_PHASE10_V2_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED"
        if (suite_name == "confirmatory" and n == 32 and n_pass >= 26)
        else ("ENGINEERING_PASS" if (suite_name == "engineering" and n_pass >= max(1, int(0.75 * n))) else "NEGATIVE_OR_INCOMPLETE")
    )
    return {
        "suite": suite_name,
        "n_seeds": n,
        "n_pass_all": n_pass,
        "pass_rate": round(n_pass / max(1, n), 4),
        "p_value_vs_half": _binom_ge(n_pass, n, 0.5),
        "verdict": verdict,
        "check_counts": ccounts,
        "median_C_tot": med_C,
        "median_M_tot": med_M,
        "median_full_disp": round(statistics.median(r["arms"]["intact_full"]["disp"] for r in records), 4),
        "median_full_encl": round(statistics.median(r["arms"]["intact_full"]["enclosed_C_frac"] for r in records), 4),
        "median_full_C_init_frac": round(statistics.median(r["arms"]["intact_full"]["C_init_frac"] for r in records), 6),
        "median_full_M_init_frac": round(statistics.median(r["arms"]["intact_full"]["M_init_frac"] for r in records), 6),
        "median_full_mot_S_paid": round(statistics.median(r["arms"]["intact_full"]["mot_S_paid"] for r in records), 4),
        "median_full_T_in": round(statistics.median(r["arms"]["intact_full"]["T_in"] for r in records), 4),
        "median_full_T_out": round(statistics.median(r["arms"]["intact_full"]["T_out"] for r in records), 4),
        "environment": {"python": sys.version.split()[0], "platform": platform.platform(), "torch": torch.__version__},
        "precautionary_governance": dict(STANDING_GOVERNANCE),
        **STANDING_GOVERNANCE,
    }


def _max_nested_diff(a, b) -> float:
    if isinstance(a, dict) and isinstance(b, dict):
        return max((_max_nested_diff(a[k], b[k]) for k in a if k != "elapsed_s"), default=0.0)
    if isinstance(a, list) and isinstance(b, list):
        return max((_max_nested_diff(x, y) for x, y in zip(a, b)), default=0.0)
    if isinstance(a, bool):
        return 0.0 if a == b else 1.0
    if isinstance(a, (int, float)):
        return abs(float(a) - float(b))
    return 0.0


def run_audit_replay(jsonl_path: Path, out_path: Path, audit_seeds: tuple[int, ...] = AUDIT_SEEDS) -> dict:
    rec_map = {}
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rec_map[int(r["seed"])] = r
    details = []
    max_err = 0.0
    for s in audit_seeds:
        fresh = _worker(s)
        orig = rec_map[s]
        err = _max_nested_diff(fresh, orig)
        max_err = max(max_err, err)
        details.append({"seed": s, "max_abs_err": err, "pass_all_match": fresh["pass_all"] == orig["pass_all"]})
    per_seed = len(rec_map[audit_seeds[0]]["arms"])
    audit = {
        "source_jsonl": jsonl_path.name,
        "reproduction_type": "deterministic_same_implementation_reproduction",
        "n_audit_seeds": len(audit_seeds),
        "n_audits": len(audit_seeds) * per_seed,
        "n_replays": sum(1 for d in details if d["max_abs_err"] == 0.0) * per_seed,
        "max_abs_err": max_err,
        "all_passed": (max_err == 0.0) and all(d["pass_all_match"] for d in details),
        "details": details,
        "precautionary_governance": dict(STANDING_GOVERNANCE),
        **STANDING_GOVERNANCE,
    }
    out_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return audit


def run_full_audit_battery(out_dir: Path, seeds: tuple[int, ...]) -> dict:
    """Execute all dedicated remediation sub-experiments P10-01 through P10-10."""
    os.environ["OMP_NUM_THREADS"] = "1"
    torch.set_num_threads(1)
    t0 = time.perf_counter()
    res = {
        "p10_01_topology_controls": topo.run_synthetic_topology_controls(),
        "p10_02_factorial": audits.run_p10_02_factorial(),
        "p10_03_lineage_and_origins": audits.run_p10_03_lineage_and_origins(),
        "p10_04_common_state_wound": audits.run_p10_04_common_state_wound(seeds),
        "p10_05_mass_matched_interventions": audits.run_p10_05_mass_matched_interventions(seeds),
        "p10_06_memory_reductions": audits.run_p10_06_memory_reductions(),
        "p10_07_motility_reductions": audits.run_p10_07_motility_reductions(),
        "p10_08_env_generalization": audits.run_p10_08_env_generalization(seeds),
        "p10_09_numerical_validity": audits.run_p10_09_numerical_validity(),
        "p10_10_numpy_reference_solver": np_ref.run_reference_suite(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        **STANDING_GOVERNANCE,
    }
    (out_dir / "audit_battery.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 10 Remediation Suite (`autopoietic_aco_v2`).")
    parser.add_argument("--suite", choices=("engineering", "confirmatory", "audit_battery"), required=True)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--out-dir", type=str, required=True)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.suite == "audit_battery":
        res = run_full_audit_battery(out_dir, (20100, 20101, 20102, 20103))
        print("AUDIT_BATTERY_COMPLETE in", res["elapsed_s"], "s")
        return

    seeds = list(range(20000, 20008)) if args.suite == "engineering" else list(range(20100, 20132))
    t0 = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        records = list(ex.map(_worker, seeds))
    records.sort(key=lambda r: r["seed"])

    jsonl_path = out_dir / "results.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")

    summary = summarize(records, args.suite)
    summary["total_wall_s"] = round(time.perf_counter() - t0, 2)
    summ_path = out_dir / "summary.json"
    summ_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))

    if args.audit and args.suite == "confirmatory":
        audit = run_audit_replay(jsonl_path, out_dir / "audit_replay.json")
        print("AUDIT_REPLAY:", json.dumps(audit, indent=2))
        raw_eval = independent_raw_eval.evaluate_raw_jsonl(jsonl_path, summ_path)
        (out_dir / "independent_raw_eval.json").write_text(json.dumps(raw_eval, indent=2), encoding="utf-8")
        print("INDEPENDENT_RAW_EVAL:", json.dumps(raw_eval, indent=2))


if __name__ == "__main__":
    main()
