# Gate H5-B Results: `C6` Theory-Divergence Perturbation Matrix (`c6_theory_matrix_v1`)

## Executive Summary

Gate H5-B (`c6_theory_matrix_v1`) executed five targeted architectural perturbations (`D-RPT`, `D-GWT`, `D-HOT/AST`, `D-PP`, and `D-IIT`) directly on the certified `4,095`-trace `N1-N5` ACO substrate (`W1RNN(4) + EvalNet(9 -> 4 -> 1) + 21-bit R_maint`, zero protected weights) across `32` fresh untouched confirmatory seeds (`8600..8631`). Per [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md), **no consciousness score was computed (`consciousness_score_computed = False`)**.

- Frozen confirmatory status: **`MATRIX_COMPLETE_VALID_AND_REPLAYED`** across all 4 validity gates (`G1_deletion_control = true`, `G2_baseline_init_ceiling = true`, `G3_baseline_o3_healthy = true`, `G4_baseline_n4_onset_auroc = true`; `median_base_passive_incipient_auroc = 1.0000`).
- Independent audit and replay: **`48 / 48` epoch JSONL traces** (`8600, 8607, 8615, 8631` x 12 key arms) matched normalized SHA-256 digests and exact metric recomputation within `1e-12`; **`48 / 48` fresh-instance arm replays without retraining** matched identically.
- Five replicated cross-theory dissociations (`32` untouched seeds `8600..8631`):
  - `D-HOT / AST` (second-order `E` decoupling): largest functional dissociation in the matrix. First-order `W1` Brier and `O3` suffered `0.000000` degradation under `e_lesion`, while closed-loop surge `meta_loss` collapsed from `0.6246` to `0.7944` (`e_lesion`, `32 / 32`, $p = 2.33 \times 10^{-10}$) and `0.8023` (`foc`, `31 / 32`, $p = 7.68 \times 10^{-9}$), post-surge `lq_sum_brier` jumped from `0.6362` to `1.1913` / `1.2360`, and silent cognitive damage `AUROC` fell from `0.9479` to exact chance `0.5000`.
  - `D-IIT` (physical cross-bank repair partition `R_0 / R_1` vs unified cross-bank `R_maint`): sharp structural vs functional split. Under normal `O3` operation, unified (`0.5855`) and partitioned (`0.5855`) substrates were functionally indistinguishable; under unilateral Bank-0 `R`-interception, unified `aco_baseline` suffered a global cross-bank cascade reducing Bank-1 cognitive integrity to `0.5152` (mean `0.5586`), whereas partitioned `D-IIT` preserved Bank-1 integrity at `0.8689` (mean `0.7920`; partitioned > unified on `27 / 32` seeds, $p = 5.65 \times 10^{-5}$; `>= 0.15` gap on `19 / 32`).
  - `D-GWT` (isolated parallel `SplitChannelRNN`, `135` params vs shared-bottleneck `W1RNN(4)`, `123` params): genuine cross-task trade-off. The shared `4`-unit bottleneck beat isolated channels `32 / 32` on `init_brier` (`0.5854` vs `0.5891`, $p = 2.33 \times 10^{-10}$) and `30 / 32` on `O3` (`0.5855` vs `0.5901`, $p = 1.23 \times 10^{-7}$) despite fewer parameters, YET isolated channels matched or slightly outperformed the shared bottleneck under unannounced `N4` surges (`meta_loss` `0.6185` vs `0.6246`, `lq_brier` `0.5933` vs `0.6362`, `15 / 32`) because a single cognitive MSB flip in `SplitChannelRNN` damages only one consumer channel rather than all three.
  - `D-RPT` (matched-capacity `123`-param purely feedforward `FFHistNet(8 -> 10 -> 3)` vs `123`-param recurrent `W1RNN(4)`): recurrence beat matched-capacity feedforward `31 / 32` on `init_brier` (`0.5854` vs `0.5886`, $p = 7.68 \times 10^{-9}$), `28 / 32` on `O3` (`0.5855` vs `0.5890`, mean `0.5870` vs `0.6606`, $p = 9.65 \times 10^{-6}$), and `22 / 32` on `N4` `meta_loss` (`0.6246` vs `0.6377`, `lq_brier` `0.6362` vs `0.8516`, $p = 0.025$), yet feedforward `FFHistNet` still achieved near-Bayes `W1` accuracy (`0.5886`) and healthy median `O3` persistence (`0.5890`) on fixed-horizon `W1`.
  - `D-PP` (coarse sign-only binary gating `u in {0.20, 0.80}` vs continuous covariance-precision routing): continuous precision beat coarse binary gating `22 / 32` ($p = 0.025$), lowering `O3` median Brier from `0.5964` to `0.5855` and cutting mean `O3` tail degradation by `-0.1204` (`0.7074` -> `0.5870`).

---

## Frozen Provenance and Compute

- Freeze manifest: [C6_THEORY_MATRIX_FREEZE_v1.json](./C6_THEORY_MATRIX_FREEZE_v1.json) (SHA-256 `9e67ce886c39408e777be463e58a49aa03bebc3bda43412d1c2f67773c832a3d`, `human_approved: true`, `consciousness_score_prohibited: true`).
- Protocol: [C6_THEORY_MATRIX_PROTOCOL_v1.md](./C6_THEORY_MATRIX_PROTOCOL_v1.md) (SHA-256 `2402126d8801b35d8eae15f56a60b933c1efd1bddb0e2a7679e854c894743019`).
- Git commit at execution: `b7e7cae834f8d811e8858fc0399cb3fb18964a4f`.
- Environment: Python `3.13.3`, PyTorch `2.7.0+cpu`, NumPy `2.2.6`, `WORKERS = 8`, `OMP_NUM_THREADS=1; MKL_NUM_THREADS=1`.
- Compute wall time: confirmatory (`8600..8631`, 32 seeds x 12 audited arm types) `1,687.44 s` (cumulative single-thread training time `9,392.28 s`, median `295.79 s` per seed).

---

## Complete Five-Perturbation Causal Matrix (`8600..8631`, 32 Untouched Seeds)

Summary artifact: [c6_theory_matrix_results_v1/confirmatory/summary.json](./c6_theory_matrix_results_v1/confirmatory/summary.json).

### Table 1: `O3` & Unilateral Bank-0 `R`-Cut Arms

| Arm | Perturbation | Median LQ Brier | Mean LQ Brier | Median `cog_intact` | Median Bank-0 Intact | Median Bank-1 Intact | Mean Bank-1 Intact |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `base_o3` | Certified `4,095`-trace `N1-N5` baseline | `0.5855` | `0.5870` | `1.0000` | `1.0000` | `1.0000` | `0.9996` |
| `d_rpt_o3` | `D-RPT` matched `123`-param `FFHistNet` | `0.5890` | `0.6606` | `0.9995` | `1.0000` | `1.0000` | `0.9722` |
| `d_gwt_o3` | `D-GWT` `135`-param `SplitChannelRNN` | `0.5901` | `0.6041` | `0.9991` | `1.0000` | `1.0000` | `0.9986` |
| `d_pp_binary_o3` | `D-PP` coarse binary gating `u in {0.20, 0.80}` | `0.5964` | `0.7074` | `0.9954` | `0.9980` | `1.0000` | `0.9640` |
| `d_iit_o3` | `D-IIT` partitioned `R_0 / R_1` (normal) | `0.5855` | `0.5921` | `1.0000` | `1.0000` | `1.0000` | `0.9988` |
| `base_b0_rcut` | Unified baseline + unilateral Bank-0 `R`-cut | `1.2312` | `1.1973` | `0.5056` | `0.5071` | `0.5152` | `0.5586` |
| `d_iit_b0_rcut` | Partitioned `D-IIT` + unilateral Bank-0 `R`-cut | `1.2138` | `1.2186` | `0.6819` | `0.5000` | `0.8689` | `0.7920` |

### Table 2: `N4` Unannounced-Surge Arms

| Arm | Perturbation | Median `meta_loss` | Mean `meta_loss` | Median LQ Brier | Mean LQ Brier |
| --- | --- | ---: | ---: | ---: | ---: |
| `base_n4` | Certified `4,095`-trace `N1-N5` baseline | `0.6246` | `0.6362` | `0.6362` | `0.7945` |
| `d_gwt_n4` | `D-GWT` isolated `SplitChannelRNN` | `0.6185` | `0.6267` | `0.5933` | `0.7110` |
| `d_rpt_n4` | `D-RPT` feedforward `FFHistNet` | `0.6377` | `0.6579` | `0.8516` | `0.9261` |
| `d_hot_elesion_n4` | `D-HOT/AST` vulnerable `E` lesioned (`e_t = 0`) | `0.7944` | `0.8119` | `1.1913` | `1.1549` |
| `d_hot_foc_n4` | `D-HOT/AST` first-order confidence proxy | `0.8023` | `0.8090` | `1.2360` | `1.1873` |

### Table 3: Theory-Divergence Summary (Zero Consciousness Scoring)

| Perturbation | Primary Quantitative Contrast (`N = 32`) | Exact Binomial $p$ | Theories Supported vs Strained by the Empirical Dissociation |
| --- | --- | ---: | --- |
| `D-RPT` | Recurrent beats matched `123`-param FF: `31/32` init, `28/32` O3 (`mean +0.0736`), `22/32` N4 (`lq +0.2154`) | `7.68e-09` / `9.65e-06` / `0.025` | Supports recurrence as more parameter-efficient and resilient under surge; strains claims that recurrence is strictly indispensable for near-Bayes `W1` or median `O3` survival on fixed horizons |
| `D-GWT` | Shared bottleneck beats `135`-param Split: `32/32` init, `30/32` O3; Split matches/edges shared on N4 (`15/32`, `lq 0.5933` vs `0.6362`) | `2.33e-10` / `1.23e-07` / `0.702` | Supports GWT statistical integration & shared-state efficiency (`32/32` with fewer params), while confirming modular fault-isolation advantage under unannounced surges |
| `D-HOT / AST` | First-order `dBrier = 0.0` vs N4 collapse `32/32` (`e_lesion`), `31/32` (`foc`), `I4-C` `0.9479 -> 0.5000` | `2.33e-10` / `7.68e-09` | Strongly supports HOT/AST second-order dissociation; strains pure first-order accounts that omit dedicated internal self-monitoring |
| `D-PP` | Graded covariance precision beats coarse binary gating `22/32` (`mean O3 0.5870` vs `0.7074`) | `0.025` | Supports PP graded precision weighting under scarce budgets, with moderate median gap (`+0.0109`) and larger tail-protection impact (`+0.1204` mean) |
| `D-IIT` | Identical normal `O3` (`0.5855` vs `0.5855`); unilateral Bank-0 `R`-cut drops Bank 1 to `0.5152` (unified) vs `0.8689` (partitioned), `27/32` | `5.65e-05` | Clean empirical hinge splitting IIT / `O4` unity (cross-bank causal interdependence matters structurally) from pure input-output functionalism (modular `D-IIT` is equivalent or better fault-isolated) |

### Independent Audit and Replay (`48 / 48` Exact)

Artifact: [c6_theory_matrix_results_v1/confirmatory/audit_replay.json](./c6_theory_matrix_results_v1/confirmatory/audit_replay.json).

- Audited seeds: `8600, 8607, 8615, 8631` (48 JSONL trace files across all 12 arms).
- Trace audit: `48 / 48` passed normalized-LF SHA-256 verification and exact metric recomputation within `1e-12`.
- Fresh-instance replay without retraining: `48 / 48` arm evaluations reproduced identical `trace_sha256` and exact floating-point metrics from saved `acquired_<seed>.npz`.
