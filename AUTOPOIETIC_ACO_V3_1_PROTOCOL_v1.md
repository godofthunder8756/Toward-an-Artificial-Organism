# Phase 10 v3.1 Prospective Protocol: `CG-0` Clean 4/4-Gate Certified Autopoiesis Baseline (`AUTOPOIETIC_ACO_V3_1_PROTOCOL_v1`)

**Prospective Freeze Status:** Frozen and pushed to `origin/master` in **Commit 1** (`AUTOPOIETIC_ACO_V3_1_FREEZE_v1.json`) *strictly prior* to executing any confirmatory seed (`22100..22131`) or confirmatory audit experiment. Zero previously frozen manifests (`65 / 65`) or legacy packages (`v1`, `v1_1`, `v2`, `v3`) are modified. Governance: [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md), [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

---

## 1. Exact Scope of `v3.1` Remediation Over `v3` (`CG-0`)

`autopoietic_aco_v3_1/` keeps the exact validated 6-tier pure lateral-bath PDE physics of `autopoietic_aco_v3` (`2nd`-order van Leer TVD Strang advection, waste-diffusion size homeostasis, outer-leaflet $T_{\text{contact}}$, ZERO `bath_open`, ZERO bulk `C`-scavenging, passive material-lineage tracers, and precursor-paid propulsion + cortical maintenance) while cleanly fixing the four audit loose ends identified in [PHASE10_V3_AUDIT_RECONCILIATION_v1.md](./PHASE10_V3_AUDIT_RECONCILIATION_v1.md):

1. **Clean-Room Pure-NumPy Alignment (`P10-10` Gate 4):** Aligned `h_loc` in [reference_solver_numpy.py](./autopoietic_aco_v3_1/reference_solver_numpy.py) to use explicit start-of-reaction-substep `H_pre` (matching `chemistry.py` `H_eff`), and tightened Gate 4 to require **`max_abs_diff < 1e-10`** across ALL 6 unrounded `float64` arms (all 5 calm constitutive-closure arms PLUS the 600-step dynamic migrating storm arm).
2. **Runner- & Raw-Evaluator-Enforced 4-Gate Certification:** Both [runner.py](./autopoietic_aco_v3_1/runner.py) and zero-import [independent_raw_eval.py](./autopoietic_aco_v3_1/independent_raw_eval.py) enforce the exact 4-way conjunction before writing `summary.json["verdict"]`, eliminating any possibility of split verdicts between `summary.json` and `audit_battery.json`.
3. **Strictly Disjoint Confirmatory Audit Seeds (`N = 4`):** All stochastic audit sub-assays (`P10-03` `randomized_patches`, `P10-04` common-state wounds, `P10-07` motility comparison across varied angles, and `P10-08` environmental generalization) run strictly on confirmatory seeds **`22100..22103`** (`N = 4`, ZERO overlap with engineering `22000..22007`).
4. **Transparent Threshold & Priming Reporting:** `P10-07` reports BOTH `tau = 0.25` and `tau = 0.30` plus checkpoint breach counts across all `28` 50-step checkpoints (`t = 50..1400`); `P10-08` explicitly includes BOTH **`F7b_primed_W1_then_severe_W2_surge`** (with Wave-1 priming) AND **`F7c_unprimed_severe_W2_surge`**.

---

## 2. Disjoint Seed Allocation & Pre-Registered 4-Gate Certification Rule

- **Engineering seeds (calibration only, pre-freeze):** `22000..22007` (`8` seeds, disjoint from all prior seeds `<= 21131`).
- **Confirmatory seeds (frozen, untouched until AFTER Commit 1 push):** `22100..22131` (`32` fresh seeds).
- **Deterministic replay audit seeds:** `22100, 22107, 22115, 22131` (`28` arm replays, `max_abs_err = 0.00e+00`).
- **Confirmatory audit-battery stochastic seeds:** `22100, 22101, 22102, 22103` (`N = 4`).

All 10 per-seed confirmatory criteria (`c01_alive` through `c10_beats_non_motile_and_unbiased_rw`, including `c02_continuous_36cp_topological_enclosure` across ALL `36 / 36` time-resolved checkpoints every 50 steps `t = 50..1800`) are unchanged from `v3`.

**`POSITIVE_PHASE10_V3_1_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED`** is emitted **if and only if ALL FOUR gates pass simultaneously**:
1. **`gate1_confirmatory_ge_26_of_32`:** `n_pass_all >= 26 / 32` ($p \le 2.68 \times 10^{-4}$ vs `0.50`).
2. **`gate2_raw_eval_exact_match`:** Zero-import `independent_raw_eval.py` reports `exact_match_with_summary = True` and `mismatches = []`.
3. **`gate3_replays_28_of_28_exact`:** `audit_replay.json` passes `28 / 28` deterministic same-implementation replays at `max_abs_err = 0.00e+00`.
4. **`gate4_numpy_ref_lt_1e_10_all_6_arms`:** Clean-room pure-NumPy solver matches PyTorch at **`max_abs_diff < 1e-10`** across all 5 calm constitutive-closure arms AND the 600-step dynamic migrating storm arm.

Otherwise the verdict MUST be recorded verbatim as **`NEGATIVE_OR_INCOMPLETE`** without relaxing thresholds or editing frozen code.

---

## 3. Standing Epistemic & Ethical Boundaries

- `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`
- `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`
- All honest reductions (`P10-03` noise-soup genesis, `P10-06` scalar/inducible defense equivalence) and physical limits remain preserved verbatim.
