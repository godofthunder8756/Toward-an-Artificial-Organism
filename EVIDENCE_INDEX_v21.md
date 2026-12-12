# Evidence Index v21 (`2026-12-12` — Phase 10 v3 Prospectively Frozen Bottom-Up Audit-Proof Computational Constitutive Adaptive Autopoiesis)

> **Additive Provenance Rule:** All historical indices (`EVIDENCE_INDEX_v3..v20`) and all `65 / 65` SHA-256 freeze manifests remain untouched (`0` mismatches). `EVIDENCE_INDEX_v21` extends `v20` with the prospectively frozen **`autopoietic_aco_v3`** campaign (Commit 1 **`663feecc`** pushed *prior* to confirmatory execution -> untouched 32-seed confirmatory `21100..21131` + complete `P10-01`–`P10-10` audit battery + clean-room pure-NumPy solver verification).

---

## 1. Phase 10 v3 Prospective Campaign Artifacts (Two-Commit Chronology)

| Artifact | Commit | Role & Exact Outcome |
| --- | --- | --- |
| [AUTOPOIETIC_ACO_V3_PROTOCOL_v1.md](./AUTOPOIETIC_ACO_V3_PROTOCOL_v1.md) | `663feecc` (Commit 1) | Pre-registered 6-tier bottom-up protocol (`21000..21007` eng, `21100..21131` conf, `>= 26/32` bar, 36 time-resolved checkpoints every 50 steps) |
| [AUTOPOIETIC_ACO_V3_FREEZE_v1.json](./AUTOPOIETIC_ACO_V3_FREEZE_v1.json) | `663feecc` (Commit 1) | Prospective freeze manifest (`10` complete standalone transitive SHA-256 hashes + Python/PyTorch/NumPy/OS environment; `confirmatory_executed = false`) |
| [autopoietic_aco_v3/](./autopoietic_aco_v3/) | `663feecc` (Commit 1) | Standalone 2nd-order van Leer TVD finite-volume chemistry, BFS flood-fill topology, clean-room pure-NumPy reference solver (zero `torch`), zero-import raw evaluator, `P10-01`–`P10-10` audits, `6/6` pytest invariants |
| [autopoietic_aco_results_v3/engineering/](./autopoietic_aco_results_v3/engineering/) | `663feecc` (Commit 1) | Pre-freeze calibration (`21000..21007`): `8 / 8 ENGINEERING_PASS`, `288/288` checkpoints sealed (`med_max_ext = 0.000126`), raw eval `exact_match = True` |
| [autopoietic_aco_results_v3/confirmatory/summary.json](./autopoietic_aco_results_v3/confirmatory/summary.json) | Commit 2 | **Untouched 32-seed confirmatory (`21100..21131`):** `30 / 32 PASS` (`93.75%`, $p = 1.23 \times 10^{-7}$ vs `0.50`; `summary.json` suite verdict `POSITIVE_PHASE10_V3_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED`, **superseded on the 4-gate protocol by Gate 4 `NEGATIVE_OR_INCOMPLETE`**); `32/32` on 8/10 criteria (all 6 ablations `= 0.0000`, `99.9841%` material replacement); `30/32` continuously enclosed across all `36/36` checkpoints (`med_min_cp_e25 = 0.7772`, `med_max_cp_ext25 = 0.000067`, `med_encl = 0.8668`, `med_T_in = 0.0100`) |
| [autopoietic_aco_results_v3/confirmatory/audit_replay.json](./autopoietic_aco_results_v3/confirmatory/audit_replay.json) | Commit 2 | `28 / 28` deterministic same-implementation replays (`max_abs_err = 0.00e+00`, `checks_exact_match = True`) |
| [autopoietic_aco_results_v3/confirmatory/independent_raw_eval.json](./autopoietic_aco_results_v3/confirmatory/independent_raw_eval.json) | Commit 2 | Zero-import standalone recomputation from `results.jsonl`: `exact_match_with_summary = True`, `mismatches = []` |
| [autopoietic_aco_results_v3/confirmatory/audit_battery.json](./autopoietic_aco_results_v3/confirmatory/audit_battery.json) | Commit 2 | Complete `P10-01`–`P10-10` audit results (stochastic sub-assays `P10-03/04/07/08` run on frozen default seeds `21000..21003`) + clean-room pure-NumPy cross-verification (all 5 calm arms `<= 4.9e-7` / `<= 4.44e-16` raw; dynamic 600-step arm failed Gate 4 `agrees_within_1e_5 = False`, `max_abs_diff = 0.009113` due to frozen 1-line pre-vs-post consolidation `h_loc` order bug between `chemistry.py` & `reference_solver_numpy.py`, mandating 4-gate verdict `NEGATIVE_OR_INCOMPLETE`) |
| [PHASE10_V3_AUDIT_RECONCILIATION_v1.md](./PHASE10_V3_AUDIT_RECONCILIATION_v1.md) | Commit 2 | Formal `RETAINED / NARROWED / REFUTED` claim reconciliation for `P10-01`–`P10-10` |
| [C7_PHILOSOPHICAL_BRIDGE_DOSSIER_v8.md](./C7_PHILOSOPHICAL_BRIDGE_DOSSIER_v8.md) | Commit 2 | Updated non-empirical boundary dossier (`c7_phenomenal_claim_made = False`) |

---

## 2. Program-Wide Reconciled Status Summary (Phases 1–10 v3)

| Phase / Study | Reconciled Claim Ceiling | Reference Dossier |
| --- | --- | --- |
| **Phases 1–7 (`H1–H5`, L1–L5, Non-TMR, Async+Plastic, Bounded L6)** | Preserved verbatim (`65/65` SHA-256 freezes, `0` mismatches) | [EVIDENCE_INDEX_v15.md](./EVIDENCE_INDEX_v15.md) |
| **Phase 8 (`unified_aco_v1_2`) & Phase 9 (`NG-1`–`NG-4`)** | Reconciled (`NARROWED` / `REFUTED` / `INVALID ASSAY` on `Phi_MIP^do` & uncoupled energy; NG-4 monograph `NOT SUBMISSION-READY`) | [PHASE8_9_INDEPENDENT_AUDIT_RECONCILIATION_v1.md](./PHASE8_9_INDEPENDENT_AUDIT_RECONCILIATION_v1.md) |
| **Phase 10 Legacy (`v1_1`) & First Remediation (`v2`)** | Legacy `v1_1` `bath_open` & angular metrics `INVALID ASSAY`; `v2` (`25/32` `NEGATIVE_OR_INCOMPLETE`) established pure lateral-bath closure & material replacement | [PHASE10_INDEPENDENT_AUDIT_RECONCILIATION_v1.md](./PHASE10_INDEPENDENT_AUDIT_RECONCILIATION_v1.md) |
| **Phase 10 v3 (`autopoietic_aco_v3`, Prospective Commit `663feecc`)** | **4-Gate Protocol Verdict: `NEGATIVE_OR_INCOMPLETE`** (Gates 1–3 passed: `30 / 32` confirmatory, `exact_match = True`, `28 / 28` replays; Gate 4 failed at `0.009113` due to frozen 1-line `h_loc` pre-vs-post consolidation mismatch in `reference_solver_numpy.py`, while all 5 calm closure arms matched `<= 4.9e-7`). Substantively **`NARROWED`**: unconfounded lateral-bath closure (`32/32`), `99.984%` material replacement (`32/32`), `36`-checkpoint continuous enclosure (`30/32`), acute wound-bolus survival (`4/4` & `3/4` vs `0/4` lesion), localized `I12`, and `5/7` complete held-out families (`7/10` regimes, `28/40` trials; `F3b/F3c/F7b` `0/4`) retained; noise-soup genesis & natural `P10-06` spatial-memory exclusivity **`REFUTED`**; `P10-07` `tau=0.30` breach & `21000..21003` audit-seed reuse disclosed | [PHASE10_V3_AUDIT_RECONCILIATION_v1.md](./PHASE10_V3_AUDIT_RECONCILIATION_v1.md) |

---

## 3. Repository Verification Totals

- **SHA-256 Freeze Manifests:** `65 / 65` (`0` mismatches) + `102 / 102` Phase 8–10 transitive closure hashes (`0` mismatches) + `10 / 10` standalone `autopoietic_aco_v3` transitive hashes (`0` mismatches).
- **Deterministic Same-Implementation Replays:** `348 / 348` archived (`0.00e+00`) + `7 / 7` live `--execute-replays` (`0.00e+00`, including `autopoietic_aco_v3` seed `21100` with elementwise comparison of all 36 `checkpoints`).
- **Pytest Invariant Suite:** `44 / 44` passing across all certified Phase 7–10 v3 packages.
- **Standing Honesty Flags (`PASS`):** `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`.
