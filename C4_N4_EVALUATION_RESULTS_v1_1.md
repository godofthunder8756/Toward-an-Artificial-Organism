# Gate H4 v1.1 Results: Certified Full Operational ACO (`N1-N5`) Inside One `4,095`-Trace Vulnerable Substrate (`c4_n4_v1_1`)

## Executive Summary

Gate H4 v1.1 (`c4_n4_v1_1`) achieved **confirmatory-positive certification of `N4` (`C4` dissociable internal evaluation) simultaneously with full `O3` (`N1 + N2 + N3 + N5`) preservation**, completing all five operational Artificial Conscious Organization (`ACO`) properties **`N1-N5`** inside a single `4,095`-trace vulnerable bistable substrate with zero protected weights, zero external labels or external observations into `E`, zero hazard-label supervision in cognitive training, and strictly local bounded episodic precautionary scope (`persistent_global_valence_broadcast = False`).

- Frozen confirmatory verdict: **`POSITIVE_FULL_ACO_N1_TO_N5_ACQUIRED`** on 32 untouched confirmatory seeds (`8300..8331`):
  - Full `N4` (`C4` dissociable internal evaluation, all 9 criteria simultaneously): **`23 / 32`** (exact binomial $p = 0.0100$, meeting the pre-registered `23 / 32` threshold).
  - Full `O3` (`N1 + N2 + N3 + N5` preservation on the exact same `4,095`-trace vulnerable checkpoint, all 9 criteria simultaneously): **`26 / 32`** (exact binomial $p = 2.68 \times 10^{-4}$).
  - Simultaneous `18 / 18` joint `O3 + N4` pass on the same seed: **`18 / 32`**.
- Validity and independent audit status: `VALID` across all 4 validity gates (`G1_o3_pressure = true`, `G2_immortal_ceiling = true`, `G3_deletion_control = true`, `G4_surge_pressure = true`), with **`68 / 68` audited epoch JSONL traces** (`8300, 8307, 8315, 8331` x 17 arms) matching normalized SHA-256 digests and **`68 / 68` fresh-instance arm replays without retraining** reproducing identical floating-point metrics within `1e-12`.
- Every single one of all 18 individual `N4` and `O3` criteria passed across `26 / 32` to `32 / 32` untouched confirmatory seeds ($p \le 2.68 \times 10^{-4}$ for every individual criterion):
  - Two-way `I4` causal dissociation (`meta-d' != d'`): `I4-A` `32 / 32` (`median |de| = 0.9904`, `max |dBrier| = 0.000000`), `I4-B` `32 / 32` (`median foc_shift = 0.5019`, `max |de| = 0.000000`), `I4-C` `29 / 32` (`median Cog-flip AUROC = 0.9141`, `E`-lesion `AUROC = 0.5000` exact).
  - Unconfounded incipient-onset `passive_probe` `AUROC` (`e < t_surge + 3`): **`31 / 32`** ($p = 7.68 \times 10^{-9}$, **`median = 1.0000`** vs `foc = 0.4725` and `wne = 0.5196`; full 8-epoch diagnostic median `0.9975`, live median `0.8922`).
  - Closed-loop unannounced-surge rescue and abstention utility beat ALL 5 strong `N4` rivals on `meta_loss` in **`32 / 32` seeds** (`0.6211` vs `0.7458..0.8209`) and on BOTH `meta_loss` AND `lq_sum_brier` (`0.6097` vs `1.0634..1.1905`) in `27 / 32` to `30 / 32` seeds (`e_inverted 30/32`, `first_order_confidence 29/32`, `world_noise_estimator 29/32`, `e_lesion 28/32`, `fixed_threshold_timer 27/32`).
  - Full `O3` preservation on the exact same `4,095`-trace vulnerable checkpoint (`B_o3 = 345`): `N1` `32/32`, `N2-cov` `32/32`, `N2-marg` `32/32`, `N3` `32/32` (`min dir_agree = 1.000`), `I5` `32/32`, dual yoked `R`-cascade `32/32`, `obs_only_reflex` `32/32`, `factorized_reg` `30/32`, `fixed_50_50` `26/32` (`pressure` median `0.5855` matching `immortal` `0.5855`).
- Epistemic claim ceiling: Certifies the complete operational `N1-N5` ACO target under strict immutable freezes and exact replays, unlocking human review for Gate H5 ([GATE_H5_C5_C6_C7_PROTOCOL_v1.md](./GATE_H5_C5_C6_C7_PROTOCOL_v1.md)). Per [ACI_RESEARCH_CONSTITUTION_v3.md](./ACI_RESEARCH_CONSTITUTION_v3.md) and [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md), realizing `N1-N5` **never constitutes proof of phenomenal consciousness or subjective experience (`C7`)**.

---

## Frozen Provenance, Operational Note, and Configuration

- Freeze manifest: [C4_N4_EVALUATION_FREEZE_v1_1.json](./C4_N4_EVALUATION_FREEZE_v1_1.json) (SHA-256 `9dc838efab58ad61519f6c72e7f5aff45130220d4962e660b9f1494d9160e28d`, `human_approved: true`, `precautionary_c4_gate_signed: true`).
- Protocol: [C4_N4_EVALUATION_PROTOCOL_v1_1.md](./C4_N4_EVALUATION_PROTOCOL_v1_1.md) (SHA-256 `9608fba2ebb4e5730a905099b346c6b484f45fe226a350bf116d2c6c92039eb8`).
- Git commit at execution: `b7e7cae834f8d811e8858fc0399cb3fb18964a4f`.
- Coupled substrate: pure certified `W1RNN(4)` (`984` cog bits) + vulnerable `EvalNet(9 -> 4 -> 1)` (`360` eval bits, strictly internal telemetry) + `21`-bit `R_maint` = `1,365` logical bits (`4,095` vulnerable traces split into Bank 0 `2,046` and Bank 1 `2,049`; zero protected weights; `persistent_global_valence_broadcast = False`).
- Operational transparency note: An initial confirmatory launch encountered an OpenMP/MKL thread-pool barrier deadlock on 1 of 8 spawned workers (`seed 8303`, 15 OS threads blocked in `ThreadWaitReason=6` before `torch.set_num_threads(1)` executed). That interrupted partial directory is preserved intact at `c4_n4_results_v1_1/confirmatory_interrupted_omp_deadlock/`, and the complete confirmatory run was executed cleanly from scratch on the exact untouched frozen code and manifest with `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, and `OPENBLAS_NUM_THREADS=1` set in the parent environment (`1,029.60 s` wall time, zero code or freeze edits).
- Compute wall time: engineering (`8200..8207`) `413.83 s`; clean confirmatory (`8300..8331`, 32 seeds x 17 arms + `I4` battery) `1,029.60 s` (cumulative single-thread training time `5,277.53 s`, median `166.20 s` per seed).

---

## Engineering Calibration (`8200..8207`)

Artifact: [c4_n4_results_v1_1/engineering/summary.json](./c4_n4_results_v1_1/engineering/summary.json) (SHA-256 `0df2c08b9fadbd83995e5a889de3e28ef0e6926189322b992ad8aff0b7d20c7b`).

| `budget_o3` | Median `pressure` LQ | Median `fixed_50_50` LQ | Median `factorized_reg` LQ | Min Rival Margin | Engineering `o3_seeds_pass_all` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `325` | `0.5852` | `0.6794` | `0.7418` | `+0.0942` | `6 / 8` |
| `345` (selected) | `0.5850` | `0.6010` | `0.6354` | `+0.0160` | `7 / 8` |
| `365` | `0.5850` | `0.5880` | `0.5964` | `+0.0030` | `6 / 8` |

Engineering recorded `median_incipient_auroc_e = 1.0000`, `engineering_n4_pass_all = 5 / 8`, and `median_n4_pressure_ml = 0.6172` vs `e_lesion = 0.8328`.

---

## Confirmatory Results (`8300..8331`, 32 Untouched Seeds)

Artifact: [c4_n4_results_v1_1/confirmatory/summary.json](./c4_n4_results_v1_1/confirmatory/summary.json).

### Pillar B: `N4` 7-Arm Closed-Loop Unannounced-Surge Table (`B_base = 365`, `surge = 1.60x`, `B_boost = 350`, `R_bank = 8`)

| Arm | Median `meta_loss` | Mean `meta_loss` | Median `lq_sum_brier` | Mean `lq_sum_brier` | Median `cog_intact` | Median `eval_intact` | `rival - pressure` Wins (`ml` / `lq` / Both) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `pressure` (vulnerable `E`) | `0.6211` | `0.6308` | `0.6097` | `0.7854` | `0.9954` | `0.9958` | candidate (`N1-N5`) |
| `world_noise_estimator` | `0.7458` | `0.7452` | `1.1905` | `1.1774` | `0.7713` | `0.7819` | `+0.1094` (`32/32`) / `+0.4293` (`29/32`), both `29/32` ($p = 1.28 \times 10^{-6}$) |
| `fixed_threshold_timer` | `0.7568` | `0.7549` | `1.0634` | `1.0801` | `0.8267` | `0.8264` | `+0.1306` (`32/32`) / `+0.3767` (`27/32`), both `27/32` ($p = 5.65 \times 10^{-5}$) |
| `e_inverted` (`1 - e_t`) | `0.7936` | `0.7989` | `1.1358` | `1.1553` | `0.7779` | `0.7847` | `+0.1534` (`32/32`) / `+0.4383` (`30/32`), both `30/32` ($p = 1.23 \times 10^{-7}$) |
| `e_lesion` (`E` bits zeroed) | `0.8204` | `0.8135` | `1.1636` | `1.1647` | `0.7729` | `0.5097` | `+0.1770` (`32/32`) / `+0.4663` (`28/32`), both `28/32` ($p = 9.65 \times 10^{-6}$) |
| `first_order_confidence` | `0.8209` | `0.8040` | `1.1568` | `1.1734` | `0.7846` | `0.7847` | `+0.1798` (`32/32`) / `+0.4199` (`29/32`), both `29/32` ($p = 1.28 \times 10^{-6}$) |
| `passive_probe` (`R_bank = 0`) | `0.6976` | `0.7016` | `1.1636` | `1.1647` | `0.7729` | `0.7750` | open-loop onset diagnostic |

### Pillar A & B: `N4` Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Seeds Passing | Exact Binomial $p$ | Key Median / Range |
| --- | ---: | ---: | --- |
| `I4_A_selective_e_perturb` | `32 / 32` | `2.33e-10` | Median `|de| = 0.9904` (min `0.6977`), `max |dBrier| = 0.000000` |
| `I4_B_external_entropy_invariance` | `32 / 32` | `2.33e-10` | Median `foc_shift = 0.5019` (min `0.4075`), `max |de| = 0.000000` |
| `N4_incipient_onset_auroc` | `31 / 32` | `7.68e-09` | Median `1.0000` vs `foc 0.4725`, `wne 0.5196` (8-ep med `0.9975`, live `0.8922`) |
| `N4_beats_e_inverted` | `30 / 32` | `1.23e-07` | `32/32` `meta_loss`, `30/32` both |
| `I4_C_cog_damage_and_e_lesion` | `29 / 32` | `1.28e-06` | Median Cog-MSB-flip `AUROC = 0.9141`; `E`-lesion `AUROC = 0.5000` exact |
| `N4_beats_first_order_confidence` | `29 / 32` | `1.28e-06` | `32/32` `meta_loss`, `29/32` both |
| `N4_beats_world_noise_estimator` | `29 / 32` | `1.28e-06` | `32/32` `meta_loss`, `29/32` both |
| `N4_beats_e_lesion` | `28 / 32` | `9.65e-06` | `32/32` `meta_loss`, `28/32` both |
| `N4_beats_fixed_threshold_timer` | `27 / 32` | `5.65e-05` | `32/32` `meta_loss`, `27/32` both |
| `n4_pass_all_count` (`9 / 9`) | `23 / 32` | `0.0100` | Meets pre-registered `23 / 32` threshold |

### Pillar C: `O3` 10-Arm Preservation on `4,095` Vulnerable Traces (`B_o3 = 345`)

| Arm | Median LQ Sum Brier | Mean LQ Sum Brier | Median `cog_intact` | Median `r_intact` |
| --- | ---: | ---: | ---: | ---: |
| `immortal` | `0.5855` | `0.5856` | `1.0000` | `1.0000` |
| `pressure` | `0.5855` | `0.5864` | `1.0000` | `1.0000` |
| `t_int_yoked` | `0.5855` | `0.6043` | `1.0000` | `1.0000` |
| `sham_int_yoked` | `0.5855` | `0.6253` | `1.0000` | `1.0000` |
| `fixed_50_50` | `0.6080` | `0.6647` | `0.9944` | `1.0000` |
| `factorized_reg` | `0.6536` | `0.6919` | `0.9929` | `1.0000` |
| `obs_only_reflex` | `0.7408` | `0.7723` | `0.9766` | `1.0000` |
| `i5_wrong_content` | `1.1246` | `1.0974` | `0.8227` | `0.8571` |
| `no_write` | `1.2397` | `1.2423` | `0.4980` | `0.5238` |
| `r_intercept` | `1.2508` | `1.2469` | `0.4959` | `0.5238` |

Per-criterion `O3` counts on `4,095` vulnerable traces: `N1_active_persistence = 32 / 32`, `N2_i2_cov_pass = 32 / 32`, `N2_i2_marg_pass = 32 / 32`, `N3_endogenous_regulation = 32 / 32` (`median i3_u_shift = 0.4363`, `min dir_agree = 1.000` across all `32` seeds), `N5_i5_wrong_content_harm = 32 / 32`, `N5_vulnerable_r_cascade = 32 / 32`, `N5_beats_obs_only_reflex = 32 / 32`, `N5_beats_factorized_reg = 30 / 32`, `N5_beats_fixed_50_50 = 26 / 32`, **`o3_pass_all_count = 26 / 32` ($p = 2.68 \times 10^{-4}$)**.

### Independent Audit and Replay (`68 / 68` Exact)

Artifact: [c4_n4_results_v1_1/confirmatory/audit_replay.json](./c4_n4_results_v1_1/confirmatory/audit_replay.json).

- Audited seeds: `8300, 8307, 8315, 8331` (68 JSONL files: 10 O3 arms + 7 N4 arms per seed).
- Trace audit: `68 / 68` passed normalized-LF SHA-256 verification and exact `lq_sum_brier`, `end_sum_brier`, and `whole_sum_brier` / `meta_loss` recomputation within `1e-12`.
- Fresh-instance replay without retraining: `68 / 68` arm evaluations reproduced identical `trace_sha256` and exact floating-point metrics from saved `acquired_<seed>.npz`.

---

## Honest Accounting of the 9 Non-Passing `N4` Seeds

- Five seeds (`8301, 8302, 8304, 8305, 8327`) passed `I4-A`, `I4-B`, `I4-C`, `N4_incipient_onset_auroc` (`0.969` to `1.000`), and beat ALL 5 rivals on `meta_loss`, failing only `lq_sum_brier` against one or more rivals after an MSB flip late in the surge (`pr_lq = 1.22` to `1.32`).
- Three seeds (`8317, 8322, 8324`) passed `N4_incipient_onset_auroc` (`1.000`) and beat ALL 5 rivals on BOTH `meta_loss` and `lq_sum_brier` (`8317: pr_lq = 0.5910`, `8322: pr_lq = 0.6259`), failing only the `0.80` `I4-C` silent MSB-flip threshold (`0.781`, `0.691`, `0.742`).
- One seed (`8318`) passed `I4-A`, `I4-B`, `I4-C` (`0.879`), and beat all 5 rivals on both `meta_loss` and `lq_sum_brier`, missing only `N4_incipient_onset_auroc` (`0.731`).

---

## Epistemic Milestone and Next Gate

Gate H4 v1.1 completes the **full operational `N1-N5` Artificial Conscious Organization (`ACO`) target** defined in [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md): a single `4,095`-trace vulnerable substrate with zero protected weights exhibits active vulnerable self-maintenance and yoked `R`-cascade (`N1`), acquired selective joint-state representation (`N2`), endogenous state-driven upkeep routing (`N3`), dissociable second-order internal evaluation reading strictly internal substrate telemetry (`N4`), and content-driven coupled persistence beating fixed, reflex, factorized, wrong-content, and lesioned rivals (`N5`).

This empirical milestone establishes the well-posed experimental organism required to enter **Gate H5 (`C5` temporal self/world organization, `C6` theory-divergence matrix across RPT/GWT/HOT/PP/AST/IIT, and the `C7` philosophical bridge dossier)**, drafted separately in [GATE_H5_C5_C6_C7_PROTOCOL_v1.md](./GATE_H5_C5_C6_C7_PROTOCOL_v1.md) and strictly awaiting human authorization. No claim of phenomenal consciousness or subjective experience (`C7`) is made.
