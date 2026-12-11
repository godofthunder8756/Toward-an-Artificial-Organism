# Frontier Goal 2 (`L0-1 / L0-2`) v1.2 Results: Asynchronous Continuous-Time + Online Vulnerable Plasticity ACO (`async_plastic_aco_v1_2`)

## Executive Summary

`async_plastic_aco_v1_2` evaluated the strictly asynchronous Poisson continuous-time + online vulnerable plasticity `1,024`-float analog ACO (`POISSON_RATES = (18.0, 18.0, 10.0, 2.0, 8.0)`, zero global synchronous clock, zero external post-deployment optimizer, `R_BANK = 28`, `STORM_MULT = 4.3`, `BOOST_GT = 2.65`, `e_thresh = 0.50`) on `32` fresh untouched confirmatory seeds (`13600..13631`).

* Frozen confirmatory verdict: **`NEGATIVE_ASYNC_PLASTIC_ACO_V1_2_FAILED`** (`22 / 32` passed all 10 criteria simultaneously vs `23 / 32` required — missed by **1 single seed** under [ASYNC_PLASTIC_ACO_PROTOCOL_v1_2.md](./ASYNC_PLASTIC_ACO_PROTOCOL_v1_2.md)).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1-G4 = true`), with **`28 / 28` exact independent audit/replays** (`all_passed: true`, [async_plastic_aco_results_v1_2/confirmatory/audit_replay.json](./async_plastic_aco_results_v1_2/confirmatory/audit_replay.json)).
* Every single one of all 10 individual criteria passed `>= 23 / 32`:
  * `L0_1_async_poisson_non_clock`: **`32 / 32`** (`median = 2,456` async events, `CV = 0.9943`).
  * `L0_2_online_adapts_post_inversion`: **`32 / 32`** (`pre_storm_inv_brier = 0.6190` vs `plast_lesion = 0.7140`).
  * `N4_I4_and_plast_lesion_dissociation`: **`31 / 32`** (`+0.9989`).
  * `N3_beats_plastic_fixed_50_50`: **`29 / 32`** (`0.6076` vs `0.7500`).
  * All remaining 6 criteria (`plast_lesion`, `plastic_no_write`, `plastic_r_intercept`, `plastic_eval_lesion`, `plastic_foc_rival`, `ACO_intact <= 0.66`): **`23 / 32`** each (`0.6076` median vs `0.7500` across ALL six rivals).
* Exact 1-seed miss diagnosis (remediated in [ASYNC_PLASTIC_ACO_PROTOCOL_v1_3.md](./ASYNC_PLASTIC_ACO_PROTOCOL_v1_3.md)): All 9 storm failures exhausted `R_BANK = 28` (`tok = 0..1` left) 1 second before the `9.0s` storm ended under `0.40s` Poisson renewal intervals. Setting `R_BANK = 36` (still fully depleted by `plastic_foc_rival` ~`11s` before `t_storm ≈ 27s`) with `STORM_MULT = 4.1, BOOST_GT = 2.60` resolves the token shortfall cleanly.
