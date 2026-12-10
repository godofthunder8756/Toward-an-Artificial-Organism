# Gap-Closure Step 3 v1.1 Protocol: `W2` (`D-RPT` & `D-GWT`) + Symmetrically Matched-Confidence Source-Attributed `C4` (`w2_source_c4_v1_1`)

## Purpose and Provenance

This prospective confirmatory protocol implements the exact 1-parameter entropy-centering remediation of frozen `16 / 16`-replayed `w2_source_c4_v1` ([W2_SOURCE_C4_RESULTS_v1.md](./W2_SOURCE_C4_RESULTS_v1.md)):

- `w2_source_c4_v1` passed **`32 / 32`** on `W2_DRPT`, **`30 / 32`** on `W2_DGWT`, **`28 / 32`** on `AUROC_int` (`0.9996` vs `0.6563`), **`25 / 32`** on paired both-source attribution (`95.83%`), and **`32 / 32`** on all 4 closed-loop `EXT -> INT` criteria (`0.0272` vs `1.0039` `foc_rival`), missing `C4_independent_AUROC_ext` by 1 seed (`22 / 32`) solely because `EXT_NOISE_PROB = 0.26` put `foc_auroc_ext` at `0.8333` (`>= 0.90` on 10 seeds, clipping `AUROC_ext > foc_auroc_ext + 0.10` above `1.00`).
- `w2_source_c4_v1_1` centers external blackout probability at **`EXT_NOISE_PROB = 0.18`** (`FOC_ENT_THRESH = 0.12`, dev range `0.14 / 0.24`) on fresh untouched disjoint seeds (`10000..10007` engineering, `10100..10131` confirmatory) so `EXT` and `INT` produce symmetrically matched first-order uncertainty (`foc_auroc_int ≈ foc_auroc_ext ≈ 0.74`).

### Binding Precautionary & Safety Constraints (`X1–X5`)

- Bounded 44-epoch episodic assay with immediate termination; `persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`; strict `X1–X5` compliance; zero Layer 6 phenomenal consciousness claim.

---

## Constitution v3 Thirteen Admission Questions

| # | Answer |
| --- | --- |
| Q1 | Cognitive Layers 2–4 (`D-RPT` long-lag recurrence, `D-GWT` cross-stream binding, and symmetrically matched-confidence `INT` vs `EXT` source-attributed `C4`) inside one `7,983`-trace zero-protected-weights vulnerable substrate. |
| Q2 | Does symmetrically centering `EXT` entropy (`EXT_NOISE_PROB = 0.18, FOC_ENT_THRESH = 0.12`) pass all 9 binding criteria simultaneously (`D-RPT`, `D-GWT`, independent `AUROC_int` & `AUROC_ext`, paired both-source attribution, and all 4 closed-loop `EXT -> INT` criteria) on `>= 23 / 32` fresh untouched seeds (`10100..10131`)? |
| Q3 | Fewer than `23 / 32` untouched confirmatory seeds passing all 9 criteria simultaneously, or failure of `G1–G3`, or failure of `16 / 16` audit/replay verification. |
| Q4 | Strictly larger `FFHistNet8` (`263` params), isolated `SplitChannelW2RNN` (`228` params), `foc_rival`, physical `eval_lesion`, and `fixed_timer`. |
| Q5 | Frozen `16 / 16`-replayed `w2_source_c4_v1` evidence ([W2_SOURCE_C4_RESULTS_v1.md](./W2_SOURCE_C4_RESULTS_v1.md)) diagnosing the exact `foc_auroc_ext >= 0.90` arithmetic ceiling on `EXT_NOISE_PROB = 0.26`. |
| Q6 | Certify `POSITIVE_W2_DRPT_DGWT_AND_SOURCE_ATTRIBUTED_C4_ACQUIRED`, closing Gaps `L2-1`, `L2-2`, `L3-1`, `L3-2`, `L4-1`, and `L4-2`. |
| Q7 | Preserve `NEGATIVE_W2_SOURCE_C4_FAILED` honestly without post-hoc rescue. |
| Q8 | Coupled `7,983`-trace vulnerable neural substrate (`W2RNN + SourceEvalNet + R_maint`, zero protected weights). |
| Q9 | Organizational cognition across Layers 2–4. |
| Q10 | Variable-horizon `W2` recurrence, cross-stream binding, and matched-confidence `INT` vs `EXT` source attribution inside a vulnerable substrate. Does **not** establish cross-episode identity, earned power, or Layer 6 phenomenal consciousness. |
| Q11 | Cognitive Layers 2–4; Layer 5 closed-loop `C5` and Layer 6 (`C7`) remain separate tracks. |
| Q12 | Organizational Layers `O0–O3` inside `7,983` vulnerable traces; round-robin clock and endowed `R_BANK = 6` remain tracked as supplied harness physics. |
| Q13 | Pass confirms that all three Layer 2–4 upgrades (`D-RPT`, `D-GWT`, and content/source-attributed `C4`) hold simultaneously inside one zero-protected-weights vulnerable organism. |

---

## Frozen Configuration & 9 Binding Criteria (`>= 23 / 32`, $p = 0.0100$)

- **Fresh Disjoint Seeds:** Engineering `10000..10007` (`B_BASE_GRID = (820, 845)`); Confirmatory `10100..10131` (`32` untouched seeds); Audit/Replay `10100, 10107, 10115, 10131` × `4` arms = `16 / 16`.
- **9 Criteria & 3 Validity Gates:** Identical to [W2_SOURCE_C4_PROTOCOL_v1.md](./W2_SOURCE_C4_PROTOCOL_v1.md).
