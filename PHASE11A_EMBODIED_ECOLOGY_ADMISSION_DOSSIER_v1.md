# Phase 11A Admission Dossier: `CG-3` Embodied Cognitive Ecology (`PHASE11A_EMBODIED_ECOLOGY_ADMISSION_DOSSIER_v1`)

**Verdict:** **`ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1`** (**`4 / 4` pre-registered gates PASSED**)
**Prospective Freeze Commit (Commit 1):** `a09840ed` ([EMBODIED_ECOLOGY_V1_FREEZE_v1.json](./EMBODIED_ECOLOGY_V1_FREEZE_v1.json), [EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md](./EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md))
**Confirmatory Seeds (untouched pre-freeze):** `23100..23131` (`N = 32`, `4` seeds per symmetry quadrant across all `8` quadrants of `safe_dir x safe_is_A x corrupt_ch`)
**Governance:** [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)

---

## 1. Executive Summary (`4 / 4` Gates Passed)

Executed unmodified after pushing Prospective Commit 1 (`a09840ed`), the Phase 11A (`CG-3`) admission-first embodied ecology **`E1`** (Symmetrized Forking Safe-vs-Toxic-Decoy River with active reafferent bow-wave shear and complete oxidative receptor channel corruption on top of `autopoietic_aco_v3_1`'s pure lateral-wall autopoietic PDE) passed all four pre-registered admission gates:

| Pre-Registered Gate | Requirement | Confirmatory Result | Status |
| :--- | :--- | :--- | :--- |
| **`G1_oracle_solvability`** | `oracle >= 26/32` AND one-sided binomial $p < 10^{-4}$ | **`32 / 32`** (`100.0%`, $p = 2.33 \times 10^{-10}$) | **PASS** |
| **`G2_rival_non_reducibility`** | Every non-cognitive rival `<= 4/32` | **`0 / 32`** across ALL 4 rivals (`fixed_reflex`, `scalar_only`, `symbolic_4bit`, `no_local_plasticity`) | **PASS** |
| **`G3_replay_exact`** | Deterministic replay `max_abs_diff == 0.00e+00` | **`10 / 10`** replays at **`0.00e+00`** (`23100, 23105`) | **PASS** |
| **`G4_numpy_parity`** | Clean-room pure-NumPy solver `< 1e-10` across all 5 modes (500 steps past `t_fork`) | **`6.22e-15`** worst-case across all 5 modes (`< 1e-10`) | **PASS** |
| **Zero-Import Raw Evaluator** | Stdlib-only `independent_raw_eval.py` agrees with `summary.json` | **`exact_match_with_summary = True`** | **PASS** |

---

## 2. Confirmatory Per-Mode Telemetry (`N = 32`, `160` Trials, `928` Sealed Oracle Checkpoints)

Source: [summary.json](./embodied_ecology_results_v1/confirmatory/summary.json) and independently recomputed from raw checkpoint arrays by [independent_raw_eval.json](./embodied_ecology_results_v1/confirmatory/independent_raw_eval.json).

| Mode | Pass (`N=32`) | Median `C_final` | Median `M_final` | Median `min_cp_encl_25` (`29` CPs) | Median `final_encl_30` | Median `final_T_in` | Median `M_init_frac` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`oracle`** | **`32 / 32`** (`100%`) | **`15.19`** | **`30.74`** | **`0.6301`** | **`0.7564`** | **`0.0242`** | **`0.00187`** (`99.81%` replaced) |
| `fixed_reflex` | **`0 / 32`** (`0%`) | `3.53` | `10.25` | `0.0000` | `0.0000` | `0.6796` | `0.00285` |
| `scalar_only` | **`0 / 32`** (`0%`) | `3.73` | `10.59` | `0.0000` | `0.0000` | `0.6796` | `0.00291` |
| `symbolic_4bit` | **`0 / 32`** (`0%`) | `7.99` | `15.39` | `0.0000` | `0.0000` | `0.6760` | `0.00322` |
| `no_local_plasticity` | **`0 / 32`** (`0%`) | `3.73` | `10.59` | `0.0000` | `0.0000` | `0.6796` | `0.00291` |

Every single `oracle` trial maintained continuous topological enclosure across all `29 / 29` 50-step checkpoints (`928 / 928` checkpoints sealed, `median min_cp_encl_25 = 0.6301`, `median final_T_in = 0.0242` vs ambient/storm exterior, `99.81%` constitutive membrane material replacement). Every single non-cognitive rival (`128 / 128` rival trials) suffered topological breach (`median min_cp_encl_25 = 0.0000`, `median final_T_in = 0.676–0.680`).

---

## 3. Verification Artifacts & Claim Ceiling

- **Frozen code & tests:** `embodied_ecology_v1/` (`7 / 7` pytest pass; zero `torch` import in `reference_solver_numpy.py`; zero package/`torch`/`numpy` import in `independent_raw_eval.py`; zero `bath_open` / `c_scav` / `nn.Module` / `.backward()`).
- **Raw artifacts:** `embodied_ecology_results_v1/confirmatory/{raw_trials.json, summary.json, replay_verification.json, numpy_reference_parity.json, independent_raw_eval.json}`.
- **Claim ceiling (`CG-3` only):** Phase 11A establishes exclusively that the pure lateral-wall embodied ecology **`E1`** is simultaneously solvable (`32/32` by an ideal upper-bound reference) and non-reducible to reactive, scalar, discrete-symbolic, or non-plastic rivals (`0/32` across all four). It makes **zero** claim that an organism can solve `E1` without an oracle (tested separately in Phase 11B, `cognitive_autopoietic_aco_v1`) and **zero** claim regarding phenomenal consciousness (`c7_phenomenal_claim_made = False`).
