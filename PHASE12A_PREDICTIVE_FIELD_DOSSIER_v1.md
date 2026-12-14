---
title: "Phase 12A (CG-10) Confirmatory Dossier: Embodied General-Purpose Predictive Field v1"
description: Verbatim confirmatory record and mechanistic root-cause diagnosis for the prospectively frozen Phase 12A predictive-field study (5/7 gates; NEGATIVE_OR_INCOMPLETE on strictly unseen compound held-out ecologies F4 and F5).
---

> [!IMPORTANT]
> **Verbatim Protocol Verdict: `NEGATIVE_OR_INCOMPLETE` (`5 / 7` pre-registered gates passed).**
> Under strict two-commit prospective SHA-256 chronology (Commit 1 `cbe4f604`, [PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json](./PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json), `9` hashed files), the frozen 19-field zero-backprop organism ([embodied_predictive_field_v1/](./embodied_predictive_field_v1/)) passed `G1`, `G2`, `G3`, `G6`, and `G7` with `48 / 48` (`100%`, $p = 3.55 \times 10^{-15}$) confirmatory survival and an exact triple mechanistic dissociation across `F1`, `F2`, and `F3`, while **failing `G4` (`4 / 16`) and `G5` (`0 / 16`)** on the first-ever zero-shot execution of strictly held-out unseen compound ecologies `F4` and `F5` (`oracle = 15/16` and `16/16`). Frozen code, protocol, freeze manifest, and confirmatory outputs remain completely unmodified.

## 1. Provenance, Prospective Chronology, and Standing Governance Locks

* Commit 1 prospective freeze: `cbe4f604` (`PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json`, `9` SHA-256 entries, committed and pushed strictly prior to running any confirmatory seed `26100..26131` or executing held-out families `F4` and `F5`).
* Pre-freeze engineering calibration (`26000..26007`, `216` trials strictly restricted to `F1`, `F2`, and `F3`): `CERTIFIED_PHASE12A_EMBODIED_PREDICTIVE_FIELD_V1` (`F1: fc=8/8, orc=8/8`; `F2: fc=8/8, orc=7/8`; `F3: fc=8/8, orc=8/8`; `all_9_modes_distinct = True`; `9/9` replays `0.00e+00`, `sha = True`; `500`-step every-step NumPy parity `2.53e-13`).
* Untouched confirmatory execution (`26100..26131`, `624` trials across `F1` through `F5`): verified all `9` SHA-256 hashes at launch; raw records archived in [embodied_predictive_field_results_v1/confirmatory/](./embodied_predictive_field_results_v1/confirmatory/).
* Standing governance locks (`PRECAUTIONARY_ETHICS_CHARTER_v3.md`): `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_hardware_fabricated = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`.

## 2. Pre-Registered 7-Gate Confirmatory Summary

Independent recomputation by the zero-import stdlib evaluator ([independent_raw_eval.py](./embodied_predictive_field_v1/independent_raw_eval.py)) directly from `raw_trials.json`, `replay_verification.json`, and `numpy_reference_parity.json` matched `summary.json` with `exact_match_with_summary = True` and `grid_complete = True` (`624 / 624` trials, every expected checkpoint present).

| Gate | Pre-Registered Criterion | Confirmatory Measurement | Status |
| :--- | :--- | :--- | :---: |
| `G1` | Calibration families `F1`, `F2`, `F3` (`26100..26115`): `full_predictive` and `oracle` `>= 13/16` each, unsupervised `Pi`/`w`/`W_eff` convergence, `cog_S_paid >= 10.0`, `M_new_share >= 0.99` | `full_predictive`: `16/16`, `16/16`, `16/16` (`48/48`, $p = 3.55 \times 10^{-15}$); `oracle`: `16/16`, `14/16`, `16/16`; `cog_S_paid = 36.8, 43.2, 55.3`; `min M_new_share = 0.99814` | **PASS** |
| `G2` | Triple mechanistic dissociation on `F1`, `F2`, `F3` (`<= 2/16` on required family, `>= 12/16` on the other two) | `no_second_order_pi`: `0/16, 16/16, 16/16`; `linear_only_field`: `16/16, 0/16, 16/16`; `hebbian_no_pred_error`: `16/16, 16/16, 0/16` | **PASS** |
| `G3` | Pairwise distinctness across all `9` modes (`0` duplicates on `F1`–`F3`) and `<= 2/16` across all `4` baseline rivals | `all_9_modes_distinct = True` (`0` duplicate pairs); `no_efference`, `plasticity_only_frozen`, `symbolic_4bit_with_eff`, `fixed_reflex` all `0/16` across `F1`, `F2`, `F3` (`0/192` trials) | **PASS** |
| `G4` | Strictly unseen `F4_heldout_xor_corrupt` (`26116..26131`): `full_predictive` and `oracle` `>= 12/16`, `Pi_good >= 0.85`, `Pi_bad <= 0.15`, `linear_only` and `no_so_pi <= 3/16`, `frozen <= 2/16` | `oracle = 15/16`, `frozen = 0/16`, but **`full_predictive = 4/16`**, `linear_only_field = 6/16`, and **`no_second_order_pi = 16/16`** | **FAIL** |
| `G5` | Strictly unseen `F5_heldout_double_shift` (`26116..26131`): `full_predictive` and `oracle` `>= 12/16`, `Pi_good >= 0.85`, `Pi_bad <= 0.15`, `hebbian` and `no_so_pi <= 3/16`, `frozen <= 2/16` | `oracle = 16/16`, `frozen = 0/16`, `hebbian = 0/16`, but **`full_predictive = 0/16`** (`Pi = (0.038, 0.925)`, `w_fk = -0.633`) and `no_second_order_pi = 4/16` | **FAIL** |
| `G6` | Full-array deterministic replay (`18` confirmatory trials across all `5` families): `0.00e+00` on scalars, checkpoints, and exact SHA-256 of all `10` final state tensors | `18/18` replays at `0.00e+00`, `all_state_tensors_sha256_exact = True` | **PASS** |
| `G7` | Clean-room pure-NumPy solver (`reference_solver_numpy.py`, zero `torch`): `< 1e-10` on every tensor at every step across `500` post-fork steps (`t = 417..916`, seed `26100`) across all `9` modes | Worst diff across all `9` modes and `500` post-fork steps: **`3.11e-14`** (`full_predictive = 7.99e-15`, `oracle = 3.50e-15`, `symbolic_4bit_with_eff = 3.11e-14`) | **PASS** |

## 3. Complete Confirmatory Results Across All 5 Ecologies (`624` Trials)

### 3.1 Calibration Ecologies (`F1`, `F2`, `F3`, Untouched Seeds `26100..26115`, `432` Trials)

| Mode | `F1` Pass (`n/16`) | `F2` Pass (`n/16`) | `F3` Pass (`n/16`) | `F1` Med `C / M / cp25 / w_fk / Pi` | `F2` Med `C / M / cp25 / w_fk` | `F3` Med `C / M / cp25 / w_fk` |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| `full_predictive` | **16/16** | **16/16** | **16/16** | `17.7 / 34.8 / 0.629 / +0.762 / (0.988, 0.021)` | `33.0 / 44.7 / 0.732 / +0.487` | `30.6 / 45.2 / 0.736 / +0.584` |
| `oracle` | **16/16** | **14/16** | **16/16** | `13.4 / 26.9 / 0.569 / 0.000 / (0.113, 0.113)` | `29.1 / 43.3 / 0.719 / 0.000` | `14.9 / 30.0 / 0.614 / 0.000` |
| `no_second_order_pi` | **0/16** | **16/16** | **16/16** | `5.8 / 16.5 / 0.520 / +0.542 / (0.450, 0.376)` | `33.0 / 44.7 / 0.732 / +0.487` | `30.6 / 45.2 / 0.736 / +0.584` |
| `linear_only_field` | **16/16** | **0/16** | **16/16** | `17.4 / 34.7 / 0.630 / +0.762 / (0.987, 0.021)` | `39.2 / 48.2 / 0.000 / 0.000` | `30.7 / 45.0 / 0.731 / +0.574` |
| `hebbian_no_pred_error` | **16/16** | **16/16** | **0/16** | `19.4 / 36.3 / 0.674 / +0.457 / (0.880, 0.128)` | `30.7 / 44.5 / 0.733 / +0.506` | `36.6 / 49.2 / 0.000 / -0.078` |
| `no_efference` | 0/16 | 0/16 | 0/16 | `2.1 / 8.6 / 0.000 / +1.025 / (0.464, 0.066)` | `6.8 / 14.7 / 0.000 / +0.523` | `8.3 / 15.3 / 0.000 / +0.627` |
| `plasticity_only_frozen` | 0/16 | 0/16 | 0/16 | `5.6 / 12.1 / 0.000 / 0.000 / (0.044, 0.044)` | `10.5 / 16.9 / 0.000 / 0.000` | `7.5 / 14.1 / 0.000 / 0.000` |
| `symbolic_4bit_with_eff` | 0/16 | 0/16 | 0/16 | `83.1 / 73.6 / 0.000 / 0.000 / (0.044, 0.044)` | `38.8 / 49.0 / 0.000 / 0.000` | `55.8 / 60.1 / 0.000 / 0.000` |
| `fixed_reflex` | 0/16 | 0/16 | 0/16 | `5.5 / 12.0 / 0.000 / 0.000 / (0.044, 0.044)` | `10.4 / 16.8 / 0.000 / 0.000` | `7.4 / 14.1 / 0.000 / 0.000` |

Across all `48 / 48` passing `full_predictive` calibration trials, constitutive material turnover and metabolic accounting held tightly:

* `F1_bait_trap_corrupt`: `min M_new_share = 0.99814`, `max M_init_retention = 0.00145`, median `final_T_in = 0.0222`, median `final_W_eff = 2.591`, median `cog_S_paid = 36.8`.
* `F2_context_xor`: `min M_new_share = 0.99958`, `max M_init_retention = 0.00047`, median `final_T_in = 0.0152`, median `final_W_eff = 2.593`, median `cog_S_paid = 43.2`.
* `F3_midlife_reversal`: `min M_new_share = 0.99924`, `max M_init_retention = 0.00086`, median `final_T_in = 0.0173`, median `final_W_eff = 2.597`, median `cog_S_paid = 55.3`.

### 3.2 Strictly Held-Out Unseen Compound Ecologies (`F4`, `F5`, Seeds `26116..26131`, `192` Trials)

| Mode | `F4` Pass (`n/16`) | `F4` Med `C / M / cp25 / w_fk / Pi` | `F5` Pass (`n/16`) | `F5` Med `C / M / cp25 / w_fk / Pi` |
| :--- | :---: | :--- | :---: | :--- |
| `oracle` | **15/16** | `28.8 / 43.1 / 0.736 / 0.000 / (0.082, 0.082)` | **16/16** | `12.2 / 27.7 / 0.544 / 0.000 / (0.087, 0.087)` |
| `full_predictive` | **4/16** | `36.3 / 43.0 / 0.000 / +0.319 / (0.993, 0.021)` | **0/16** | `3.2 / 14.2 / 0.299 / -0.633 / (0.038, 0.925)` |
| `no_second_order_pi` | **16/16** | `13.2 / 27.4 / 0.592 / +0.622 / (0.944, 0.056)` | **4/16** | `15.8 / 24.4 / 0.000 / +0.455 / (0.839, 0.136)` |
| `hebbian_no_pred_error` | 7/16 | `16.2 / 31.7 / 0.437 / +0.471 / (0.485, 0.520)` | 0/16 | `5.2 / 16.6 / 0.360 / -0.741 / (0.104, 0.896)` |
| `linear_only_field` | 6/16 | `33.5 / 38.4 / 0.223 / 0.000 / (0.051, 0.948)` | 0/16 | `3.4 / 14.3 / 0.289 / -0.665 / (0.046, 0.917)` |
| `plasticity_only_frozen` | 0/16 | `10.0 / 16.5 / 0.000 / 0.000 / (0.038, 0.038)` | 0/16 | `6.4 / 13.1 / 0.000 / 0.000 / (0.039, 0.039)` |

## 4. Mechanistic Discovery: Coupled First-Order / Second-Order Credit-Assignment Lock-In

Both `F4` and `F5` are fully solvable inside the frozen pure lateral-wall physics (`oracle = 15/16` on `F4`, `16/16` on `F5`). Their failure under `full_predictive` reveals a unified structural defect in monolithic precision-fused predictive coding rather than an implementation error.

In `embodied_predictive_field_v1/organism.py`, a single shared 6D opponent weight field `W = W_p - W_n` both learns from the precision-fused input `phi_f = w_1 * phi_1 + w_2 * phi_2` (where `w_c = Pi_c^3 / (Pi_1^3 + Pi_2^3)`) and simultaneously computes per-channel squared prediction errors `e_c^2 = (v_real - W^T phi_c)^2` that drive `dPi_1, dPi_2`. Under compound perturbations, this feedback loop creates a self-confirming credit-assignment paradox:

1. **World-contingency reversal aliased as clean-channel failure (`F5_heldout_double_shift`, `16 / 16` seeds):**
   During Stage 1 (`t = 1..400`), `full_predictive` learns `W[mod] = +pol1` and drives `Pi[clean] -> 0.985`, `Pi[ch_a] -> 0.020`. When Stage 2 (`t = 401..502`) reverses the true contingency so `pol1` yields famine (`v_real = -1.0`) while `ch_a` remains sign-inverted (`q_k^c = -0.75 * q_k - 0.65 * q_{k+1}`), the obsolete weight `W[mod] = +pol1` predicts `+0.76` on the clean channel (`e_clean^2 ~ 3.1`) and `-0.57` on the corrupted channel (`e_corrupt^2 ~ 0.18`). Consequently, `dPi` immediately attributes the world reversal to a sensor fault on the clean channel, inverting trust onto the corrupted channel. Once `phi_f` follows the inverted corrupted channel, `v_hat` matches `v_real = -1.0`, eliminating the surprise error and suppressing weight reversal in `16 / 16` seeds (`fork_target_w_signed < 0` in `16/16`, `final_Pi_bad > 0.80` in `16/16`, median `w_fk = -0.633`, median `Pi = (0.038, 0.925)`). Disabling precision feedback into `phi_f` (`no_second_order_pi`) confirms the causal mechanism: it still inverted `W` to the correct sign (`median w_fk = +0.455`, `Pi = (0.839, 0.136)`).

2. **Mid-learning nonlinear XOR aliasing under early precision lock-in (`F4_heldout_xor_corrupt`, `12 / 16` failures):**
   When corruption activates at `t = 450` halfway through the 8 balanced `(q1, q2)` XOR episodes, `W` has not yet balanced all 4 XOR corners. Cubed precision weighting (`Pi^3`) locks onto the corrupted channel in `7 / 16` seeds (`final_Pi_bad > 0.85`, `0 / 7` passing), and even in `5 / 9` seeds where final `Pi_good > 0.85`, transient corrupted-channel weighting during `t = 450..650` injected aliased linear weights (`[-0.28, -0.38, +0.28, ..., +0.35]`) and diluted `w_fk` to `+0.25..+0.36`. Confirming the same feedback cause, `no_second_order_pi` (which keeps `w1_p = w2_p = 0.5` during learning) avoided premature lock-in and passed **`16 / 16`** on `F4` (`median w_fk = +0.622`, `Pi = (0.944, 0.056)`).

## 5. Claim Reconciliation, Ceilings, and Architectural Path for `Phase 12A v2`

| Claim / Sub-Question | Disposition | Supporting Evidence & Standing Ceiling |
| :--- | :---: | :--- |
| Multi-ecology general-purpose 6D zero-backprop predictive field across `F1`, `F2`, `F3` (`48/48`) | **RETAINED (BOUNDED)** | `16/16` each on `F1`, `F2`, `F3` ($p = 3.55 \times 10^{-15}$), `cog_S_paid = 36.8..55.3`, `M_new_share >= 99.81%`, `18/18` `0.00e+00` full-array replays, `3.11e-14` every-step NumPy parity. Bounded to finite-horizon 2D PDE simulation and tested controls. |
| Triple mechanistic dissociation of `Pi` (`F1`), bilinear heterodimers (`F2`), and prediction-error coding (`F3`) | **RETAINED** | Exact `0/16` vs `16/16` triple dissociation on untouched `26100..26115` with `0` duplicate modes across `9` arms and `0/16` on all `4` baseline rivals. |
| Zero-shot compound out-of-distribution generalization of a monolithic precision-fused field (`CG-10` on `F4`, `F5`) | **REFUTED FOR `v1` (`NEGATIVE_OR_INCOMPLETE`)** | `full_predictive` scored `4/16` on `F4` (`G4 = False`) and `0/16` on `F5` (`G5 = False`) against `oracle` `15/16` and `16/16` due to coupled first-/second-order credit-assignment lock-in. `CG-10` remains **OPEN / PARTIAL**. |

To resolve `CG-10` without data leakage in a future additive `embodied_predictive_field_v2` study:

* Replace the single shared precision-fused weight field `W` with decoupled per-channel local predictive fields `W^{(1)}, W^{(2)}` (each learning independently on its own sensory channel `phi_1`, `phi_2`), plus volatility-gated precision relaxation when both channels experience simultaneous surprise. Under independent per-channel fitting, clean channels achieve zero irreducible residual variance on deterministic world contingencies (even after reversal), whereas distractor-mixed corrupted channels retain strictly higher irreducible residual variance, breaking self-confirming precision lock-in.
* Because `F4` and `F5` have now been observed in confirmatory execution, a valid prospective `Phase 12A v2` freeze must treat `F1` through `F5` as known families and introduce two brand-new, strictly unseen compound held-out ecologies (`F6`, `F7`) first executed only after Commit 1 freeze push.
