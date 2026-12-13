---
title: "Phase 11A admission dossier: embodied cognitive ecology (CG-3)"
description: Frozen E1 admission results and post-freeze audit limits.
---

**Historical frozen-run verdict:** **`ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1`** (`4 / 4` checks as implemented)
**Prospective Freeze Commit (Commit 1):** `a09840ed` ([EMBODIED_ECOLOGY_V1_FREEZE_v1.json](./EMBODIED_ECOLOGY_V1_FREEZE_v1.json), [EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md](./EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md))
**Confirmatory seeds:** `23100..23131` (`N = 32`, four per `safe_dir x safe_is_A x corrupt_ch` stratum)
**Governance:** [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)

---

## 1. Historical gate outputs

The frozen runner reported four passing checks for the simulated `E1` ecology. The audit reproduced the `32/32` oracle and `0/32` per-arm rival counts from all 160 raw trials. These results establish solvability and failure of the tested implementations, not failure of every simpler controller.

| Pre-Registered Gate | Requirement | Confirmatory Result | Status |
| :--- | :--- | :--- | :--- |
| **`G1_oracle_solvability`** | `oracle >= 26/32` AND one-sided binomial $p < 10^{-4}$ | **`32 / 32`** (`100.0%`, $p = 2.33 \times 10^{-10}$) | **PASS** |
| **`G2_rival_non_reducibility`** | Every non-cognitive rival `<= 4/32` | **`0 / 32`** across ALL 4 rivals (`fixed_reflex`, `scalar_only`, `symbolic_4bit`, `no_local_plasticity`) | **PASS** |
| **`G3_replay_exact`** | Deterministic replay `max_abs_diff == 0.00e+00` | **`10 / 10`** replays at **`0.00e+00`** (`23100, 23105`) | **PASS** |
| **`G4_numpy_parity`** | NumPy solver `< 1e-10` across all 5 modes over 500 dynamic steps past the fork | **`6.22e-15`** maximum endpoint difference at `t = 500`, 95 steps after the fork at `t = 405` | **PASS as implemented** |
| **Stdlib-only raw evaluator** | Compare recomputed trial counts and verdict with `summary.json` | **`exact_match_with_summary = True`**, using archived replay and parity flags | Agreement on checked fields |

---

## 2. Confirmatory Per-Mode Telemetry (`N = 32`, `160` Trials, `928` Sealed Oracle Checkpoints)

Source: [summary.json](./embodied_ecology_results_v1/confirmatory/summary.json) and independently recomputed from raw checkpoint arrays by [independent_raw_eval.json](./embodied_ecology_results_v1/confirmatory/independent_raw_eval.json).

| Mode | Pass (`N=32`) | Median `C_final` | Median `M_final` | Median `min_cp_encl_25` (`29` CPs) | Median `final_encl_30` | Median `final_T_in` | Median `M_init_frac` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`oracle`** | **`32 / 32`** (`100%`) | **`15.19`** | **`30.74`** | **`0.6301`** | **`0.7564`** | **`0.0242`** | **`0.00187`** |
| `fixed_reflex` | **`0 / 32`** (`0%`) | `3.53` | `10.25` | `0.0000` | `0.0000` | `0.6796` | `0.00285` |
| `scalar_only` | **`0 / 32`** (`0%`) | `3.73` | `10.59` | `0.0000` | `0.0000` | `0.6796` | `0.00291` |
| `symbolic_4bit` | **`0 / 32`** (`0%`) | `7.99` | `15.39` | `0.0000` | `0.0000` | `0.6760` | `0.00322` |
| `no_local_plasticity` | **`0 / 32`** (`0%`) | `3.73` | `10.59` | `0.0000` | `0.0000` | `0.6796` | `0.00291` |

All `928` sampled oracle checkpoints satisfied `encl_25 >= 0.45`. That does not observe enclosure between checkpoints. Each of the `128` rival trials recorded at least one checkpoint with zero enclosure. `M_init_frac` measures the fraction of **starting** membrane mass remaining, not the fraction of final membrane made from newly synthesized material.

---

## 3. Verification Artifacts & Claim Ceiling

- **Frozen code & tests:** `embodied_ecology_v1/` (`7 / 7` pytest pass; zero `torch` import in `reference_solver_numpy.py`; zero package/`torch`/`numpy` import in `independent_raw_eval.py`; zero `bath_open` / `c_scav` / `nn.Module` / `.backward()`).
- **Raw artifacts:** `embodied_ecology_results_v1/confirmatory/{raw_trials.json, summary.json, replay_verification.json, numpy_reference_parity.json, independent_raw_eval.json}`.
- The audit reran all 10 registered replay cases with zero difference on the selected trial summary fields. The replay does not compare all state arrays.
- A post-freeze parity check compared every state field at every step from `t = 406` through `905` for seed `23100`, across all five modes. The largest PyTorch/NumPy difference was `1.28e-14`, below `1e-10`. Both solvers used the same environment schedule. This supplements, but does not change, the archived endpoint check.
- `scalar_only` and `no_local_plasticity` have identical archived records, including all checkpoints, for all 32 matched seeds after removing the mode label. Both turn off cue steering and efference cancellation and use the same allostatic drive. The four arm names do not represent four distinct behavioral controls.
- The oracle receives the corrupt-channel identity and reads only an uncorrupted cue gradient. Every rival zeros its cue weight. Phase 11A therefore does not isolate the effect of corruption or test recovery from it. Scalar cue-occupancy inversion is implemented and exercised in Phase 11B, not in the Phase 11A admission arms.
- The archived evaluator does not enforce the full trial or verification grid. An in-memory audit retained only one trial per rival and supplied passing replay/parity flags with no supporting rows. The evaluator still reported the positive verdict and exact summary agreement. The unmodified archive independently passed an exact mode-by-seed and checkpoint-grid check.
- Phase 11A makes no claim that a non-oracle controller can solve `E1`; Phase 11B tests that separately. It makes no claim about phenomenal consciousness (`c7_phenomenal_claim_made = False`).
