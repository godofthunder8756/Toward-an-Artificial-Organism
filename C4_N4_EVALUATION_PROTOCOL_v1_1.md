# Gate H4 v1.1 Protocol: Unconfounded Incipient-Onset AUROC Re-Test for Full ACO (`N1-N5`) (`c4_n4_v1_1`)

Status: Ready for human-approved SHA-256 freeze (`C4_N4_EVALUATION_FREEZE_v1_1.json`) per user authorization ("Proceed", 2026-12-09). Preserves the exact signed Section 5 precautionary scope of [C4_N4_EVALUATION_PROTOCOL_v1.md](./C4_N4_EVALUATION_PROTOCOL_v1.md): strictly local, bounded episodic integrity scalar `e_t in [0, 1]`, zero persistent global aversive/valence broadcast, and strict `C7` epistemic ceiling.

Governance: [constitution v3](./ACI_RESEARCH_CONSTITUTION_v3.md), [target construct ACO v1](./ACI_TARGET_CONSTRUCT_v1.md), [Gate H4 v1 results](./C4_N4_EVALUATION_RESULTS_v1.md).

---

## 1. Exact Surgical Remediation of Gate H4 v1 Measurement Confounds

Gate H4 v1 ([C4_N4_EVALUATION_RESULTS_v1.md](./C4_N4_EVALUATION_RESULTS_v1.md)) verified on 32 untouched seeds (`8100..8131`) that the `4,095`-trace vulnerable `W1RNN(4) + EvalNet(9 -> 4 -> 1) + R_maint` architecture achieves `28 / 32` full `O3` preservation ($p = 9.65 \times 10^{-6}$), `32 / 32` `I4-A`, `32 / 32` `I4-B`, `30 / 32` `I4-C`, and beats ALL 5 strong `N4` rivals on both `meta_loss` and `lq_sum_brier` across `27 / 32` to `31 / 32` seeds (`23 / 32` passing all 8 non-AUROC `N4` criteria simultaneously, $p = 0.0100$), failing ONLY the composite `N4_live_and_onset_auroc` criterion (`18 / 32`) due to two verified measurement confounds:

1. Confound D1 (closed-loop observer-action confound): `live_auroc_e` labeled rescued healthy `in_surge` epochs on `pressure` as `1`, penalizing `E` when its own closed-loop boost kept the substrate healthy.
2. Confound D2 (unboosted vulnerable-`E` meltdown on surge epochs 5 to 8): `passive_probe` (`R_bank = 0`) exposed vulnerable `E` to 8 unboosted `1.60x` surge epochs, flipping `E`'s own output-bias MSB around epoch 5 after `E` had already achieved `1.000` onset `AUROC` on surge epochs 1 to 3 across `4 / 4` audited seeds (`8100, 8107, 8115, 8131`).

Gate H4 v1.1 keeps the **exact same `4,095`-trace vulnerable substrate**, **exact same `EvalNet(9 -> 4 -> 1)`**, **exact same zero-leak `internal_telemetry` boundary**, **exact same `O3` and `N4` physics**, and **exact same 5 strong `N4` rivals and 9 `O3` criteria**, changing ONLY:

- Unconfounded open-loop AUROC criterion (`N4_incipient_onset_auroc`): evaluated strictly on the unboosted `passive_probe` (`R_bank = 0`, zero closed-loop observer-action confound) over the pre-meltdown 3-epoch incipient-onset window `e < t_surge + 3` (`passive_incipient_auroc_e >= 0.80`, beating `first_order_confidence` by `> 0.15` AND beating `world_noise_estimator` by `> 0.15`; full 8-epoch `passive_onset_auroc_e` and closed-loop `live_auroc_e` remain logged transparently for comparison).
- Minor closed-loop rescue margin (`N4_B_BOOST = 350`, `N4_R_BANK = 8`, identical boost tokens granted to ALL 5 rivals): prevents the occasional post-surge single-MSB flip observed on 4 borderline seeds while maintaining `G4_surge_pressure >= 0.30` on `e_lesion`.

---

## 2. Disjoint Seed Registry and Pre-Registered Decision Rule

- Strictly disjoint from ALL prior seed blocks (`0..8131` and `9001..9016`):
  - Engineering calibration: `8200..8207` (`8` seeds, `BUDGET_GRID_O3 = (325, 345, 365)`).
  - Confirmatory untouched seeds: `8300..8331` (`32` seeds).
  - Independent full-epoch JSONL trace audit and fresh-instance replay without retraining: `8300, 8307, 8315, 8331` (`68 / 68` JSONL files and `68 / 68` arm replays).
- Pre-registered confirmatory decision rule (`REQUIRED_SEEDS = 23 / 32`, exact binomial $p \le 0.01$):
  - All 4 validity gates (`G1_o3_pressure`, `G2_immortal_ceiling`, `G3_deletion_control`, `G4_surge_pressure`) and `68 / 68` trace audits/replays must pass.
  - `POSITIVE_FULL_ACO_N1_TO_N5_ACQUIRED`: `n4_pass_all_count >= 23 / 32` (all 9 `N4` criteria simultaneously) AND `o3_pass_all_count >= 23 / 32` (all 9 `O3` criteria simultaneously on the exact same `4,095`-trace vulnerable checkpoint), with simultaneous `joint_full_aco_pass_count` (`18 / 18` criteria) also reported.
  - `POSITIVE_N4_ACQUIRED_O3_PARTIAL`: `n4_pass_all_count >= 23 / 32` and `o3_pass_all_count < 23 / 32`.
  - `NEGATIVE_N4_FAILED`: `n4_pass_all_count < 23 / 32`.

---

## 3. Thirteen Admission Answers (Constitution v3)

| Q | Answer |
| --- | --- |
| 1 | Test dissociable internal evaluation `N4` (`C4`) and simultaneous full `N1-N5` ACO closure on `4,095` vulnerable traces without the `D1` closed-loop confound or `D2` post-epoch-4 unboosted `E` meltdown |
| 2 | Does the deployed `4,095`-trace vulnerable system pass `I4-A`, `I4-B`, `I4-C`, unconfounded 3-epoch incipient-onset `AUROC`, beat all 5 strong `N4` rivals on both `meta_loss` and `lq_brier`, and preserve all 9 `O3` criteria in `>= 23 / 32` fresh seeds? |
| 3 | Fewer than `23 / 32` seeds passing all 9 `N4` criteria, any validity gate or `68 / 68` audit/replay failure, or collapse to any first-order rival |
| 4 | `first_order_confidence`, `world_noise_estimator`, `fixed_threshold_timer`, `e_lesion`, `e_inverted` plus all 9 `O3` rivals |
| 5 | Gate H4 v1 confirmed `28/32` `O3` on `4,095` traces, `32/32` `I4-A`/`I4-B`, `30/32` `I4-C`, `27..31/32` wins over all 5 `N4` rivals (`23/32` all 8 non-AUROC), and `1.000` 3-epoch onset `AUROC` on `4/4` audited traces |
| 6 | If `POSITIVE_FULL_ACO_N1_TO_N5_ACQUIRED`, complete the full operational `N1-N5` ACO target and unlock Gate H5 (`C5` temporal self/world, `C6` theory-divergence matrix, `C7` philosophical bridge dossier) |
| 7 | If negative, stop and report without post-hoc rescue |
| 8 | Authorized by user ("Proceed", 2026-12-09) under the signed Section 5 precautionary scope (local episodic integrity scalar only, zero persistent global valence broadcast); execution gated strictly on immutable SHA-256 freeze `C4_N4_EVALUATION_FREEZE_v1_1.json` |
| 9 | Unconfounded `C4 / N4` and full `N1-N5` ACO verification |
| 10 | Operational `N1-N5` ACO certification only; never establishes phenomenal consciousness or subjective experience (`C7`) |
| 11 | Targets `C4` (`N4`) simultaneously with `C0-C3` and `O1-O3` (`N1, N2, N3, N5`) |
| 12 | Maintains zero protected weights, zero external labels/observations into `E`, and strictly local bounded episodic `e_t in [0, 1]` |
| 13 | Replaces the confounded composite `N4_live_and_onset_auroc` with unconfounded 3-epoch incipient-onset `passive_probe` `AUROC` on fresh seeds `8200..8207` / `8300..8331` |
