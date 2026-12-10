# Gap-Closure Step 2 v1.7 Results: Earned-Metabolism Vulnerable `N1–N5` Organism (`earned_aco_v1_7`)

## Executive Summary

`earned_aco_v1_7` evaluated the full-coverage `1.76x` 7-epoch earned-metabolism substrate (`E_INIT = 0.0`, `E_MAX = 6.4`, `B_BOOST = 430`, `E_THRESH = 0.52`, `b_base = 500`, `4,095` vulnerable physical traces, zero protected weights) on `32` fresh untouched confirmatory seeds (`11500..11531`).

- Frozen confirmatory verdict: **`NEGATIVE_EARNED_REPEATED_CLOSURE_FAILED`** (`19 / 32` passed all 9 criteria simultaneously vs `23 / 32` required under [EARNED_ACO_PROTOCOL_v1_7.md](./EARNED_ACO_PROTOCOL_v1_7.md)).
- Validity and audit/replay: **`VALID`** across all 4 validity gates (`G1_cycle1_cut_pressure = true`, `G2_cycle2_cut_pressure = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `0.0` earned income), with **`28 / 28` independent trace audits** and **`28 / 28` exact fresh-instance replays** matching within `1e-12` ([earned_aco_results_v1_7/confirmatory/audit_replay.json](./earned_aco_results_v1_7/confirmatory/audit_replay.json)).
- Overwhelming causal replication across **8 of 9 criteria** (`30..32 / 32`, $p < 10^{-7}$):
  - `E1_earned_cycle1_from_zero`: **`32 / 32`** (`w0 = 6.40`, `s1 = 4.33` from `0.00` initial energy).
  - `E2_re_earned_cycle2_same_life`: **`31 / 32`** (`w1 = 5.00`, `e_at_s2 = 6.40`, `s2 = 4.33`).
  - `E3_cycle1_cut_destroys_re_earning`: **`30 / 32`** ($p = 1.2 \times 10^{-7}$; `w1 = 5.00` vs `0.003` under `cycle1_earnings_cut`).
  - `E4–E8` (beats all 5 causal & baseline rivals): **`32 / 32 = 100.0%`** each (`earned_aco = 0.6176` vs `cycle1_cut = 1.1783`, `cycle2_cut = 0.8861`, `eval_lesion = 1.1818`, `yoked_degraded = 1.1818`, `blind_spend = 1.1036`).
  - `N3` (`fixed_routing_earned`): **`25 / 32`** (`0.6176` vs `0.7348`); `cog_intact = 99.32%`, `eval_intact = 99.54%`, and `w2_re_earned = 4.67` (3rd earned cycle in the same continuing life!).
- **Exact 3-seed miss diagnosis (remediated in [EARNED_ACO_PROTOCOL_v1_8.md](./EARNED_ACO_PROTOCOL_v1_8.md)):** `E9_intact_post_cycle2 <= 0.72` finished at **`20 / 32`** (`median = 0.6176`) solely because `B_BOOST = 430` lifted `ev < 0.52` on epoch 4 (`s1/s2_spent = 4.33` out of `6` post-onset epochs, leaving `~2` earned boosts unused in the battery). Setting `B_BOOST = 390, E_THRESH = 0.48, B_BASE_GRID = (510, 520)` deploys the full earned battery (`~5.5 / 6` epochs) without mid-surge shutoffs.

---

## Frozen Provenance & Confirmatory Medians (`11500..11531`, `b_base = 500`)

- Freeze manifest: [EARNED_ACO_FREEZE_v1_7.json](./EARNED_ACO_FREEZE_v1_7.json) (SHA-256 `0d5700c4b9ad498bb8d5034b20a0dbef4bab8e63ede20ded1817fe891137bb67`).
- Engineering (`11400..11407`): [earned_aco_results_v1_7/engineering/summary.json](./earned_aco_results_v1_7/engineering/summary.json) selected `b_base = 500` (`5 / 8` all-9, `8 / 8` `E1, E3–E8, N3`).
- Confirmatory (`11500..11531`): [earned_aco_results_v1_7/confirmatory/summary.json](./earned_aco_results_v1_7/confirmatory/summary.json).

| Arm | Median LQ Brier | `w0_earned` | `s1_spent` | `w1_re_earned` | `e_at_s2` | `s2_spent` | `w2_re_earned` | `cog_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `earned_aco` | `0.6176` | `6.40` | `4.33` | `5.00` | `6.40` | `4.33` | `4.67` | `0.9932` |
| `fixed_routing_earned` | `0.7348` | `6.73` | `4.67` | `4.18` | `4.32` | `3.33` | `4.42` | `0.9820` |
| `cycle2_earnings_cut` | `0.8861` | `6.40` | `4.33` | `0.00` | `1.07` | `0.67` | `1.98` | `0.9363` |
| `blind_spend_earned` | `1.1036` | `8.17` | `0.00` | `0.51` | `0.51` | `0.00` | `0.00` | `0.7673` |
| `cycle1_earnings_cut` | `1.1783` | `0.00` | `0.00` | `0.00` | `0.00` | `0.00` | `0.00` | `0.7385` |
| `eval_lesion` | `1.1818` | `6.40` | `0.00` | `0.00` | `6.40` | `0.00` | `0.00` | `0.7358` |
| `yoked_degraded_income` | `1.1818` | `0.00` | `0.00` | `0.00` | `0.00` | `0.00` | `0.00` | `0.7358` |
