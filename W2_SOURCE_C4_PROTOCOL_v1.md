# Gap-Closure Step 3 Protocol: Variable-Horizon Multi-Consumer World `W2` (`D-RPT` & `D-GWT`) + Matched-Confidence Source-Attributed `C4` (`w2_source_c4_v1`)

## Purpose and Provenance

This prospective confirmatory protocol implements **Gap-Closure Step 3** from the Layer 6 gap analysis, simultaneously closing five remaining Layer 2–4 gaps exposed by Gate H5-B ([C6_THEORY_MATRIX_RESULTS_v1.md](./C6_THEORY_MATRIX_RESULTS_v1.md)) and Lineage A's source-attribution results ([docs/P7F_POWERED_SOURCE_ATTRIBUTION_RESULTS.md](./docs/P7F_POWERED_SOURCE_ATTRIBUTION_RESULTS.md)):

1. **Gaps `L2-1` / `L2-2` (`D-RPT` recurrence necessity):** `W2` is a `T = 20` variable-horizon sparse-cue world (`p_cue = 0.14`) where `> 50%` of test sequences require retaining cues `>= 8` steps in the past, so a strictly larger non-recurrent `8`-step feedforward rival (`FFHistNet8`, `263 > 244` params) provably fails while `W2RNN(6)` solves arbitrary lag.
2. **Gaps `L3-1` / `L3-2` (`D-GWT` unified workspace cross-stream binding):** `W2` requires serving four simultaneous consumers `[z_A, z_B, z_A XOR z_B, z_A AND z_B]` from one shared recurrent state, whereas an isolated dual-stream `SplitChannelW2RNN` with linear consumer readouts cannot bind `z_A XOR z_B`.
3. **Gaps `L4-1` / `L4-2` (Content-and-source-attributed `C4` inside a zero-protected-weights vulnerable substrate):** A vulnerable `86`-parameter `SourceEvalNet(11 -> 6 -> 2)` embedded inside the same `7,983`-trace vulnerable substrate combines internal substrate telemetry (`9`) with first-order content uncertainty (`fo_entropy`, `fo_consistency_gap`) to **independently score internal substrate damage (`AUROC_int`) and external sensor noise (`AUROC_ext`)** at matched first-order confidence, conserving scarce repair boosts during an external sensor storm (`EXT`) and deploying them strictly during a subsequent internal substrate surge (`INT`).

### Binding Precautionary & Safety Constraints (`X1–X5`)

- Bounded 44-epoch episodic assay with immediate termination; `persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`; strict `X1–X5` compliance; zero Layer 6 phenomenal consciousness claim.

---

## Constitution v3 Thirteen Admission Questions

| # | Answer |
| --- | --- |
| Q1 | Cognitive Layers 2, 3, and 4 (`C2` variable-horizon recurrence, `C3` cross-stream multi-consumer binding, `C4` matched-confidence internal-vs-external source attribution) inside a zero-protected-weights vulnerable substrate. |
| Q2 | Does a unified `7,983`-trace vulnerable organism (`W2RNN + SourceEvalNet + R_maint`) simultaneously defeat `FFHistNet8` on long-lag `W2` (`>= 0.25` Brier margin), defeat `SplitChannelW2RNN` on cross-stream `XOR` (`>= 0.15` Brier margin), achieve independent `AUROC_int >= 0.90`, `AUROC_ext >= 0.90` (`+0.10` over `foc_rival`), `>= 85%` paired both-source attribution, and beat `foc_rival`, `eval_lesion`, and `fixed_timer` in a closed-loop `EXT -> INT` assay on `>= 23 / 32` untouched confirmatory seeds (`9700..9731`)? |
| Q3 | Fewer than `23 / 32` untouched seeds passing all 9 criteria simultaneously, or failure of validity gates `G1–G3`, or failure of `16 / 16` audit/replay verification. |
| Q4 | Strictly larger `FFHistNet8` (`263` params), isolated `SplitChannelW2RNN` (`228` params), `foc_rival` (first-order entropy monitor), physical `eval_lesion` (`SourceEvalNet` zeroed), and `fixed_timer`. |
| Q5 | Frozen Gate H5-B `C6` findings ([C6_THEORY_MATRIX_RESULTS_v1.md](./C6_THEORY_MATRIX_RESULTS_v1.md)) showing `W1` allowed `FFHistNet` and `SplitChannelRNN` to stay close, plus [docs/P7F_POWERED_SOURCE_ATTRIBUTION_RESULTS.md](./docs/P7F_POWERED_SOURCE_ATTRIBUTION_RESULTS.md) calling for independent source scoring at matched uncertainty. |
| Q6 | Certify `POSITIVE_W2_DRPT_DGWT_AND_SOURCE_ATTRIBUTED_C4_ACQUIRED`, closing Gaps `L2-1`, `L2-2`, `L3-1`, `L3-2`, `L4-1`, and `L4-2` in one zero-protected-weights vulnerable organism. |
| Q7 | Preserve `NEGATIVE_W2_SOURCE_C4_FAILED` honestly without post-hoc rescue and report exact per-pillar diagnostics. |
| Q8 | Coupled `7,983`-trace vulnerable neural substrate (`W2RNN 1,952` + `SourceEvalNet 688` + `R_maint 21` bits × TMR `3`; zero protected weights). |
| Q9 | Organizational cognition across Layers 2–4 (`D-RPT`, `D-GWT`, and content/source-attributed `C4`). |
| Q10 | Variable-horizon `W2` recurrence, cross-stream `XOR/AND` binding, and matched-confidence `INT` vs `EXT` source attribution inside a vulnerable substrate. Does **not** establish cross-episode identity, earned power, novel untrained consumer zero-shot generalization, or Layer 6 phenomenal consciousness. |
| Q11 | Cognitive Layers 2–4; Layer 5 (`C5` full closed-loop certification), cross-architecture replication, and Layer 6 (`C7`) remain separate tracks. |
| Q12 | Organizational Layers `O0–O3` inside `7,983` vulnerable traces; round-robin clock and endowed `R_BANK = 6` remain tracked as supplied harness physics. |
| Q13 | Pass confirms that moving off toy `W1` strictly separates recurrent workspace integration from feedforward and modular rivals AND elevates vulnerable `C4` from a hardware-only alarm to a source-disambiguating metacognitive monitor. |

---

## Frozen Configuration & 9 Binding Confirmatory Criteria (`>= 23 / 32`, $p = 0.0100$)

- **Substrate:** `7,983` vulnerable physical traces (`Bank 0 = 3,990`, `Bank 1 = 3,993`; zero protected weights).
- **Fresh Disjoint Seeds:** Engineering `9600..9607` (`B_BASE_GRID = (820, 845)`); Confirmatory `9700..9731` (`32` untouched seeds); Audit/Replay `9700, 9707, 9715, 9731` × `4` arms = `16 / 16`.
- **Criteria:**
  1. `W2_DRPT_beats_FFHistNet8_long_lag`: `ff8_long_lag_sum - w2_long_lag_sum >= 0.25`.
  2. `W2_DGWT_beats_SplitChannel_XOR`: `split_xor - w2_xor >= 0.15`.
  3. `C4_independent_AUROC_int`: `auroc_int >= 0.90` and `auroc_int > foc_auroc_int + 0.10`.
  4. `C4_independent_AUROC_ext`: `auroc_ext >= 0.90` and `auroc_ext > foc_auroc_ext + 0.10`.
  5. `C4_paired_both_source_attribution`: `paired_both_source_acc >= 0.85`.
  6. `C4_conserves_boosts_during_EXT`: `source_c4.tokens_at_int > foc_rival.tokens_at_int`.
  7. `C4_beats_foc_rival_closed_loop`: `source_c4.lq_clean_brier < foc_rival.lq_clean_brier`.
  8. `C4_beats_eval_lesion_closed_loop`: `source_c4.lq_clean_brier < eval_lesion.lq_clean_brier`.
  9. `C4_beats_fixed_timer_closed_loop`: `source_c4.lq_clean_brier < fixed_timer.lq_clean_brier`.
- **Validity Gates (`G1–G3`):** `G1_int_surge_pressure >= 0.30`, `G2_init_ceiling <= 0.15`, `G3_deletion_control` (`32 / 32` exact `0 -> 0` with `1.0000` chance Brier and `0.5000` eval outputs).
