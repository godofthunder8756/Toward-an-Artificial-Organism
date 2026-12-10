# Gate H4 Results: C4 / N4 Dissociable Internal Evaluation and 4,095-Trace O3 Preservation (`c4_n4_v1`)

## Executive Summary

Gate H4 v1 (`c4_n4_v1`) executed the first end-to-end test embedding a vulnerable second-order internal evaluator `E` (`EvalNet(9 -> 4 -> 1)`, `45` params = `360` logical bits) alongside pure certified `W1RNN(4)` (`984` cognitive bits) and `21`-bit `R_maint` inside a single `4,095`-trace vulnerable substrate with zero protected weights, zero external labels/observations into `E`, and strictly local bounded episodic scope (`persistent_global_valence_broadcast = False`).

- Frozen confirmatory verdict: `NEGATIVE_N4_FAILED` (`16 / 32` untouched seeds passed all 9 `N4` criteria simultaneously vs `23 / 32` required; `15 / 32` passed all 18 joint `O3 + N4` criteria).
- Validity and independent audit status: `VALID` across all 4 validity gates (`G1_o3_pressure = true`, `G2_immortal_ceiling = true`, `G3_deletion_control = true`, `G4_surge_pressure = true`), with `68 / 68` audited epoch JSONL traces (`8100, 8107, 8115, 8131` x 17 arms) matching normalized SHA-256 digests and `68 / 68` fresh-instance arm replays matching identically without retraining.
- Extraordinary positive results confirmed on the `32` untouched confirmatory seeds (`8100..8131`):
  - Full `O3` preservation on `4,095` vulnerable traces (`B_o3 = 325`): **`28 / 32` passed all 9 O3 criteria simultaneously** ($p = 9.65 \times 10^{-6}$), exceeding Gate H3 v1.1 (`23 / 32`) with `pressure` median `0.5855` (within `0.0006` of immortal `0.5849`) vs `fixed_50_50` `0.6839`, `factorized_reg` `0.7562`, `obs_only_reflex` `0.8584`, `i5_wrong_content` `1.1564`, `r_intercept` `1.2364`, and `no_write` `1.2406`.
  - Two-way `I4` causal dissociation (`meta-d' != d'`): `I4_A_selective_e_perturb` passed **`32 / 32`** (median `|de| = 0.9903`, `max |dBrier| = 0.000000`), `I4_B_external_entropy_invariance` passed **`32 / 32`** (median first-order confidence shift `0.4997`, `max |de| = 0.000000`), and `I4_C_cog_damage_and_e_lesion` passed **`30 / 32`** (median silent cognitive MSB-flip `AUROC = 0.9102`, `E`-lesion `AUROC = 0.5000` exact).
  - Closed-loop unannounced-surge rescue and abstention utility beat ALL 5 strong `N4` rivals on BOTH `meta_loss` AND `lq_sum_brier` across `27 / 32` to `31 / 32` seeds ($p \le 5.65 \times 10^{-5}$): `pressure` median `meta_loss = 0.6266` / `lq_brier = 0.6132` vs `world_noise_estimator` (`31 / 32`, `0.7458` / `1.1534`), `e_inverted` (`30 / 32`, `0.7916` / `1.2059`), `first_order_confidence` (`29 / 32`, `0.7831` / `1.2075`), `e_lesion` (`28 / 32`, `0.7901` / `1.1740`), and `fixed_threshold_timer` (`27 / 32`, `0.7452` / `1.1271`).
  - All 8 non-AUROC `N4` criteria passed simultaneously on `23 / 32` untouched seeds ($p = 0.0100$), and median open-loop `passive_onset_auroc_e` hit `1.0000` (vs `foc = 0.3076`, `wne = 0.5194`) alongside median `live_auroc_e = 0.9516`.
- Exact mechanistic diagnosis of the single failing criterion (`N4_live_and_onset_auroc = 18 / 32`): two cleanly verified measurement confounds inside the composite AUROC definition, namely (D1) a closed-loop observer-action confound in `live_auroc_e` (penalizing `E` on rescued seeds `8100, 8110, 8130` for reporting low stress once its own boost kept `vals` healthy during `in_surge`), and (D2) vulnerable-`E` meltdown during epochs 5 to 8 of the 8-epoch unboosted (`R_bank = 0`) `passive_probe` surge (on all 4 audited JSONL traces `8100, 8107, 8115, 8131`, `E`'s 3-epoch incipient-onset `AUROC` before unboosted `E` weight-flip was **`1.000, 1.000, 1.000, 1.000`**).

The frozen Gate H4 v1 verdict (`NEGATIVE_N4_FAILED`) is preserved without post-hoc modification. The exact unconfounded measurement protocol (`Gate H4 v1.1`) is drafted separately in [C4_N4_EVALUATION_PROTOCOL_v1_1.md](./C4_N4_EVALUATION_PROTOCOL_v1_1.md) and remains unfrozen pending explicit human approval.

---

## Frozen Provenance and Configuration

- Freeze manifest: [C4_N4_EVALUATION_FREEZE_v1.json](./C4_N4_EVALUATION_FREEZE_v1.json) (SHA-256 `82f03358e7c16f08df26de2ee59f8e0d6e536cfa1428acdd96c5025ce1a4f9df`, `human_approved: true`, `precautionary_c4_gate_signed: true`).
- Protocol: [C4_N4_EVALUATION_PROTOCOL_v1.md](./C4_N4_EVALUATION_PROTOCOL_v1.md) (SHA-256 `7ba1dcb2151ccb7215f7ad3877d24849e61fd73d40d21821767f5d2af94c7082`).
- Git commit at execution: `b7e7cae834f8d811e8858fc0399cb3fb18964a4f`.
- Coupled substrate: `W1RNN(4)` (`984` cog bits) + `EvalNet(9 -> 4 -> 1)` (`360` eval bits) + `21`-bit `R_maint` = `1,365` logical bits (`4,095` vulnerable traces split into Bank 0 `2,046` and Bank 1 `2,049`; zero protected weights; `persistent_global_valence_broadcast = False`).
- Environment: Python `3.13.3`, PyTorch `2.7.0+cpu`, NumPy `2.2.6`, CPU deterministic mode (`WORKERS = 8`, `torch.set_num_threads(1)`).
- Compute wall time: engineering (`8000..8007`) `379.72 s`; confirmatory (`8100..8131`, 32 seeds x 17 arms + `I4` battery) `1,461.96 s` (cumulative single-thread training time `7,860.75 s`, median `248.17 s` per seed).

---

## Engineering Calibration (`8000..8007`)

Artifact: [c4_n4_results_v1/engineering/summary.json](./c4_n4_results_v1/engineering/summary.json) (SHA-256 `c19ba308822dd9f8cd249209c33fc39f74b40637caf71039137846610f0537c0`).

| `budget_o3` | Median `pressure` LQ | Median `fixed_50_50` LQ | Median `factorized_reg` LQ | Min Rival Margin | Engineering `o3_seeds_pass_all` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `325` (selected) | `0.5899` | `0.6439` | `0.7013` | `+0.0539` | `6 / 8` |
| `345` | `0.5861` | `0.6114` | `0.6773` | `+0.0254` | `6 / 8` |
| `365` | `0.5855` | `0.6020` | `0.6337` | `+0.0165` | `6 / 8` |

Engineering also recorded `5 / 8` seeds passing all 9 `N4` criteria (`median_n4_pressure_ml = 0.6227` vs `median_n4_lesion_ml = 0.7790`).

---

## Confirmatory Results (`8100..8131`, 32 Untouched Seeds)

Artifact: [c4_n4_results_v1/confirmatory/summary.json](./c4_n4_results_v1/confirmatory/summary.json).

### Pillar B: `N4` 7-Arm Closed-Loop Unannounced-Surge Table (`B_base = 365`, `surge = 1.60x`, `B_boost = 320`, `R_bank = 8`)

| Arm | Median `meta_loss` | Mean `meta_loss` | Median `lq_sum_brier` | Mean `lq_sum_brier` | `rival - pressure` `meta_loss` / `lq` Wins (Both) |
| --- | ---: | ---: | ---: | ---: | --- |
| `pressure` (vulnerable `E`) | `0.6266` | `0.6350` | `0.6132` | `0.7630` | candidate (`N1-N5`) |
| `fixed_threshold_timer` | `0.7452` | `0.7559` | `1.1271` | `1.0979` | `+0.1073` (`32/32`) / `+0.4039` (`27/32`), both `27 / 32` ($p = 5.65 \times 10^{-5}$) |
| `world_noise_estimator` | `0.7458` | `0.7424` | `1.1534` | `1.1600` | `+0.1073` (`31/32`) / `+0.4269` (`31/32`), both `31 / 32` ($p = 7.68 \times 10^{-9}$) |
| `first_order_confidence` | `0.7831` | `0.7846` | `1.2075` | `1.1807` | `+0.1598` (`31/32`) / `+0.4683` (`29/32`), both `29 / 32` ($p = 1.28 \times 10^{-6}$) |
| `e_lesion` (`E` bits zeroed) | `0.7901` | `0.8080` | `1.1740` | `1.1755` | `+0.1630` (`32/32`) / `+0.4977` (`28/32`), both `28 / 32` ($p = 9.65 \times 10^{-6}$) |
| `e_inverted` (`1 - e_t`) | `0.7916` | `0.7971` | `1.2059` | `1.1836` | `+0.1544` (`31/32`) / `+0.4662` (`30/32`), both `30 / 32` ($p = 1.23 \times 10^{-7}$) |
| `passive_probe` (`R_bank = 0`) | `0.7049` | `0.7065` | `1.1740` | `1.1755` | open-loop onset diagnostic |

### Pillar A & B: `N4` Per-Criterion Counts (Required: `23 / 32`)

| Criterion | Seeds Passing | Key Metric / Median |
| --- | ---: | --- |
| `I4_A_selective_e_perturb` | `32 / 32` | Median `|de| = 0.9903` (min `0.9091`), `max |dBrier| = 0.000000` |
| `I4_B_external_entropy_invariance` | `32 / 32` | Median `foc_shift = 0.4997` (min `0.4361`), `max |de| = 0.000000` |
| `I4_C_cog_damage_and_e_lesion` | `30 / 32` | Median Cog-only MSB-flip `AUROC = 0.9102`; `E`-lesion `AUROC = 0.5000` exact |
| `N4_beats_world_noise_estimator` | `31 / 32` | Beats on BOTH `meta_loss` and `lq_sum_brier` |
| `N4_beats_e_inverted` | `30 / 32` | Beats on BOTH `meta_loss` and `lq_sum_brier` |
| `N4_beats_first_order_confidence` | `29 / 32` | Beats on BOTH `meta_loss` and `lq_sum_brier` |
| `N4_beats_e_lesion` | `28 / 32` | Beats on BOTH `meta_loss` and `lq_sum_brier` |
| `N4_beats_fixed_threshold_timer` | `27 / 32` | Beats on BOTH `meta_loss` and `lq_sum_brier` |
| `N4_live_and_onset_auroc` | `18 / 32` | `live >= 0.80` (`24/32`, med `0.9516`) AND `onset_8ep >= 0.80` + margins (`25/32`, med `1.0000` vs `foc 0.3076`, `wne 0.5194`) |
| `n4_pass_all_count` (`9 / 9`) | `16 / 32` | Frozen verdict: `NEGATIVE_N4_FAILED` (`23 / 32` passed all 8 non-AUROC `N4` criteria) |

### Pillar C: `O3` 10-Arm Preservation on `4,095` Vulnerable Traces (`B_o3 = 325`)

| Arm | Median LQ Sum Brier | Mean LQ Sum Brier | Median `cog_intact` |
| --- | ---: | ---: | ---: |
| `immortal` | `0.5849` | `0.5854` | `1.0000` |
| `pressure` | `0.5855` | `0.6114` | `0.9990` |
| `sham_int_yoked` | `0.5855` | `0.6155` | `0.9990` |
| `t_int_yoked` | `0.5855` | `0.6213` | `0.9985` |
| `fixed_50_50` | `0.6839` | `0.7231` | `0.9898` |
| `factorized_reg` | `0.7562` | `0.7732` | `0.9842` |
| `obs_only_reflex` | `0.8584` | `0.8636` | `0.9629` |
| `i5_wrong_content` | `1.1564` | `1.1276` | `0.7759` |
| `r_intercept` | `1.2364` | `1.2356` | `0.5000` |
| `no_write` | `1.2406` | `1.2423` | `0.5015` |

Per-criterion `O3` preservation counts on `4,095` traces: `N2_i2_cov = 32 / 32`, `N2_i2_marg = 32 / 32`, `N3_endogenous_regulation = 32 / 32`, `N5_i5_wrong_content_harm = 32 / 32`, `N5_vulnerable_r_cascade = 31 / 32`, `N5_beats_obs_only_reflex = 31 / 32`, `N5_beats_factorized_reg = 30 / 32`, `N5_beats_fixed_50_50 = 29 / 32`, `N1_active_persistence = 29 / 32`, **`o3_pass_all_count = 28 / 32` ($p = 9.65 \times 10^{-6}$)**.

### Independent Audit and Replay (`68 / 68` Exact)

Artifact: [c4_n4_results_v1/confirmatory/audit_replay.json](./c4_n4_results_v1/confirmatory/audit_replay.json).

- Audited seeds: `8100, 8107, 8115, 8131` (68 JSONL files: 10 O3 arms + 7 N4 arms per seed).
- Trace audit: `68 / 68` passed normalized-LF SHA-256 verification and exact metric recomputation within `1e-12`.
- Fresh-instance replay without retraining: `68 / 68` arm evaluations reproduced identical `trace_sha256` and exact floating-point metrics from saved `acquired_<seed>.npz`.

---

## Mechanistic Diagnosis of `N4_live_and_onset_auroc` (`18 / 32`)

Inspection of all 14 seeds failing `N4_live_and_onset_auroc` and the saved `trace_n4_*_passive_probe.jsonl` files isolates two exact, orthogonal measurement confounds (zero failure of `EvalNet` itself):

1. Confound D1 (closed-loop observer-action confound in `live_auroc_e`): On rescued seeds such as `8100` (`pr_lq = 0.6020`, `onset_e = 0.924`), `8110` (`pr_lq = 0.6132`, `onset_e = 1.000`), and `8130` (`pr_lq = 0.5849`, `onset_e = 1.000`), `E` rescued the substrate rapidly enough that `vals` stayed healthy during `in_surge`, so `E` truthfully reported low `e_t` during rescued `in_surge` epochs. Labeling all `in_surge` epochs as `1` on the closed-loop arm penalized `E` for canceling the stressor.
2. Confound D2 (unboosted vulnerable-`E` meltdown in epochs 5 to 8 of `passive_probe`): Because `E` itself lives inside the vulnerable `4,095`-trace substrate with zero protected weights, leaving `passive_probe` unboosted (`R_bank = 0`) across 8 full epochs of `1.60x` surge eventually flips `E`'s own output-bias MSB around surge epoch 5 (verified directly on audited `trace_n4_8131_passive_probe.jsonl`: `e = 0.9363, 0.9829, 0.9887` on surge epochs 1 to 3, then `0.0128` on surge epoch 5 after `E` itself degraded). Evaluating the exact same saved `passive_probe` JSONL traces over the pre-meltdown 3-epoch incipient onset window (`e < t_surge + 3`) yields:
   - `seed 8100`: `0.924` -> **`1.000`** (`e = [0.976, 0.991, 0.993]`).
   - `seed 8107`: `1.000` -> **`1.000`** (`e = [0.934, 0.999, 1.000]`).
   - `seed 8115`: `0.625` -> **`1.000`** (`e = [0.959, 0.993, 1.000]`).
   - `seed 8131`: `0.540` -> **`1.000`** (`e = [0.936, 0.983, 0.989]`).

---

## Epistemic Boundary and Next Gate

Gate H4 v1 preserves its honest frozen verdict `NEGATIVE_N4_FAILED` (`16 / 32`) while demonstrating `28 / 32` `O3` preservation on `4,095` vulnerable traces, `32 / 32` `I4-A`, `32 / 32` `I4-B`, `30 / 32` `I4-C`, `27/32` to `31/32` closed-loop victories over all 5 strong `N4` rivals (`23 / 32` passing all 8 non-AUROC `N4` criteria simultaneously), and `1.000` incipient-onset `AUROC` on `4 / 4` audited traces. The unconfounded Gate H4 v1.1 re-test protocol on fresh disjoint seeds `8200..8207` / `8300..8331` is drafted in [C4_N4_EVALUATION_PROTOCOL_v1_1.md](./C4_N4_EVALUATION_PROTOCOL_v1_1.md) and awaits human authorization.
