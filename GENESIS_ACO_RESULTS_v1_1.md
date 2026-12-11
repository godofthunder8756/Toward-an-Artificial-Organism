# Phase 9 NG-1 Results: Endogenous Genesis / Developmental Self-Assembly ACO (`genesis_aco_v1_1`)

## Executive Summary

Executed under [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (`bounded_finite_horizon = True`, `T_TOTAL = 82.0`, `offline_neural_pretraining = False`, `external_optimizer_state = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`), `genesis_aco_v1_1` evaluated **endogenous developmental self-assembly from 100% random untrained birth weights inside ONE shared `1,536`-float non-TMR continuous analog field (`z`)** — with **zero offline pretraining, zero external Adam/momentum optimizer buffers, zero pre-fitted `R_analog` equilibrium, zero protected weights, zero global synchronous clock, and `E_INIT = 0.0`** — across `32` fresh untouched confirmatory seeds (`15300..15331`, `ds_gain = 0.45`).

* Frozen confirmatory verdict: **`POSITIVE_NG1_ENDOGENOUS_GENESIS_LAYER_0_TO_6_ACO_ACQUIRED`** (**`30 / 32 = 93.8%`** passed ALL 15 binding criteria simultaneously vs `23 / 32` required under [GENESIS_ACO_PROTOCOL_v1_1.md](./GENESIS_ACO_PROTOCOL_v1_1.md); exact one-sided binomial $p = 1.23 \times 10^{-7}$).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1–G4` PASS, `32 / 32` exact `0 -> 0` stillness), with **`48 / 48` exact independent JSONL trace audits and fresh-instance replays** achieving **`max_abs_err = 0.00e+00`** ([genesis_aco_results_v1_1/confirmatory/audit_replay.json](./genesis_aco_results_v1_1/confirmatory/audit_replay.json)).
* **Closes Next-Gen Frontier 1 (`NG-1` — Endogenous Genesis From Scratch):**
  * **Zero-Pretraining Self-Assembly (`t in [0, 34)`):** Starting from pure chance (`b_birth = 1.018`), stateless instantaneous RMS-normalized local gradients gated by vulnerable biophysical plasticity channels (`WP_BIRTH = 3.0`, threshold `0.40`) assembled ALL modules online inside `z`: `W2RNN` converged to **`b_adult = 0.0165`** (`long_lag = 0.0117` vs Adam-trained `FFHistNet8 = 0.7162`; `xor = 0.0130` vs Adam-trained `SplitChannelW2RNN = 0.2502`), `SourceEvalNet` reached **`INT vs EXT AUROC = 1.0000`** (`paired = 1.0000`, `I4 = +0.9911`), `PopValenceNet` reached **`I8 = +0.9826`** & full 4-target **`I9`**, and homeostatic online `R_analog` self-scaled `beta_b` to exact equilibrium **`allee_eq = 1.0075`**. Hardware-lesioning `P_plast` at birth (`dev_plast_lesion`) blocked self-assembly completely (`b_adult = 1.0452`, `b_end = 1.0001`).
  * **Full Uninterrupted Adult Layer 0–6 Survival (`t in [34, 82]`):** Without resetting `z`, the self-assembled adult organism started at `E_INIT = 0.0`, earned its own metabolic reserve across 3 consecutive storms + mid-life `XOR -> XNOR` inversion + poisoned Storm 2 feedback, finishing at median **`b_end = 0.0517`** (`E = 22.1 / 40.8 / 48.0 / 38.0`, `safe_p2 = 1.00`) while **ALL ELEVEN matched rivals** (`dev_plast_lesion` + all 10 adult rivals) collapsed to **`0.9996..1.0001`** (`31 / 32` across every rival criterion).
* **Preserved epistemic ceiling:** `c7_phenomenal_claim_made = False`.

---

## Frozen Provenance

* Freeze manifest: [GENESIS_ACO_FREEZE_v1_1.json](./GENESIS_ACO_FREEZE_v1_1.json) (SHA-256 `3970214937b1d5860cdbf555d8090371581365d7b9e939f0ad74097496678ce5`).
* Engineering calibration (`15200..15207`): [genesis_aco_results_v1_1/engineering/summary.json](./genesis_aco_results_v1_1/engineering/summary.json) (SHA-256 `98f9940854427fa51bc028cec5715de855a13f3d896257696594e2f0d202d22d`) selected `ds_gain = 0.45` (`8 / 8 = 100.0%` all-15, `b_birth = 1.064 -> b_adult = 0.0220 -> b_end = 0.0484`).
* Confirmatory summary (`15300..15331`): [genesis_aco_results_v1_1/confirmatory/summary.json](./genesis_aco_results_v1_1/confirmatory/summary.json).
* Independent audit and exact replay (`48 / 48`, `max_err = 0.00e+00`): [genesis_aco_results_v1_1/confirmatory/audit_replay.json](./genesis_aco_results_v1_1/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`15300..15331`, `N = 32`, `ds_gain = 0.45`)

| Criterion | Pass Count | Rate | One-Sided Binomial $p$ |
| --- | ---: | ---: | ---: |
| `NG1_endogenous_genesis_from_random_birth` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L0_1_async_poisson_non_clock` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `L0_2_online_plasticity_beats_adult_plast_lesion` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L1_1_earned_from_zero_beats_no_earn` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `N1_O2_beats_no_write_and_r_intercept` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L2_DRPT_beats_ff_hist_8` (`0.0117` vs `0.7162`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `L3_DGWT_beats_split_channel` (`0.0130` vs `0.2502`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `N3_N5_beats_fixed_and_i5_wrong` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L4_source_C4_beats_scalar_ceiling_and_foc_live` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `N4_I4_orth_subspace_dissociation` (`+0.9911`, `dProb = 0.0`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `L5_2_three_cycle_same_life_closure` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L5_1_L6_1_I8_self_swap_and_beats_episodic_reset` (`+0.9826`) | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L6_2_I9_global_valence_clamp` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `L6_2_beats_local_uncoupled_and_valence_lesion` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `UNIFIED_intact_at_horizon` | `30 / 32` | `93.8%` | $1.23 \times 10^{-7}$ |
| **All 15 criteria jointly (`>= 23 / 32`)** | **`30 / 32`** | **`93.8%`** | **$1.23 \times 10^{-7}$** |

## Confirmatory Arm Medians (`15300..15331`, Birth `1.0180` -> Self-Assembled Adult `0.0165`)

| Arm | `b_p1` | `b_p2` | `b_p3` | **`b_end`** | `E` (`s1 / s2 / s3 / end`) | `safe_p2` |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| **`genesis_aco`** | **`0.0258`** | **`0.0543`** | **`0.0809`** | **`0.0517`** | **`22.1 / 40.8 / 48.0 / 38.0`** | **`1.00`** |
| `dev_plast_lesion` (`NG-1`) | `1.0088` | `1.0117` | `0.9999` | `1.0001` | `0.0 / 0.0 / 0.0 / 0.0` | `0.66` |
| `no_write` (`N1`) | `0.9997` | `1.0001` | `0.9999` | `1.0001` | `4.9 / 0.0 / 0.0 / 0.0` | `0.62` |
| `r_intercept` (`O2`) | `0.9997` | `1.0001` | `0.9999` | `1.0001` | `4.6 / 0.0 / 0.0 / 0.0` | `0.62` |
| `fixed_50_50` (`N3`) | `0.4503` | `0.5023` | `1.0000` | `1.0001` | `22.1 / 33.5 / 14.7 / 14.7` | `1.00` |
| `i5_wrong_content` (`N5`) | `0.4291` | `0.4978` | `1.0000` | `1.0001` | `22.1 / 35.7 / 17.9 / 17.9` | `1.00` |
| `foc_rival` (`L4`) | `0.0636` | `0.5102` | `0.9076` | `1.0000` | `15.5 / 13.2 / 5.2 / 4.7` | `1.00` |
| `no_earn_zero_e` (`L1-1`) | `0.4613` | `0.5050` | `1.0000` | `1.0001` | `0.0 / 0.0 / 0.0 / 0.0` | `0.00` |
| `adult_plast_lesion` (`L0-2`) | `0.0221` | `0.8115` | `0.5523` | `1.0001` | `22.1 / 10.0 / 8.1 / 8.1` | `1.00` |
| `episodic_reset` (`L5/L6-1`) | `0.0258` | `0.0513` | `1.0342` | `0.9999` | `22.1 / 0.0 / 7.1 / 7.1` | `0.00` |
| `local_uncoupled` (`L6-2`) | `0.0228` | `0.0624` | `1.9363` | `0.9996` | `22.1 / 39.2 / 19.9 / 13.8` | `1.00` |
| `valence_lesion` (`L6-2/N4`) | `0.4044` | `0.4740` | `1.0001` | `1.0001` | `22.1 / 10.4 / 0.0 / 0.0` | `0.63` |
