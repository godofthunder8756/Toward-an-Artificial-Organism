# Phase 11B Prospective Protocol: `CG-1,2,4,5,6,7` Embodied Zero-Backprop Cognitive Autopoietic ACO (`COGNITIVE_AUTOPOIETIC_ACO_V1_PROTOCOL_v1`)

**Prospective Freeze Status:** Frozen and pushed to `origin/master` in **Commit 1** (`COGNITIVE_AUTOPOIETIC_ACO_V1_FREEZE_v1.json`) *strictly prior* to executing any confirmatory seed (`24100..24131`). Zero previously frozen manifests (`67 / 67`) or legacy packages are modified. Governance & Ethics: [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) (`2026-12-12` bounded local software-simulation unlock of `CG-4 / CG-6 / CG-7` measurement track), [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

---

## 1. Scientific Objective (Unifying the Two-World Schism: `CG-1, CG-2, CG-4, CG-5, CG-6, CG-7`)

Phases 1–9 demonstrated cognitive loops (`C1–C5`) inside disembodied PyTorch harnesses without autopoiesis, while Phase 10 `v3.1` (`CG-0`) certified computational constitutive adaptive autopoiesis (`32 / 32`, `4 / 4` gates) without cognition. Phase 11A (`CG-3`, [EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md](./EMBODIED_ECOLOGY_V1_PROTOCOL_v1.md)) established an admission-first embodied ecology **`E1`** solvable by an ideal `oracle` yet non-reducible to reactive, scalar, symbolic, or non-plastic rivals.

**Phase 11B (`cognitive_autopoietic_aco_v1/`)** removes the oracle completely and tests a **single strictly embodied, zero-backprop, zero-`nn.Module`, zero-oracle-label cognitive autopoietic protocell** inside `E1` plus targeted causal-dissociation and integration assays:

1. **`CG-1` & `CG-2` (Embodied Zero-Backprop Three-Factor Cue Plasticity):** Intracellular cue-valence fields `U_Ap, U_An` reside inside the living membrane (`D_C = 0.62 * exp(-10.5 * M)`), draw precursor maintenance (`S -> W`), and learn cue-to-viability associations online purely from local endogenous nourishment `S` vs local toxic/damage signals `T_contact, V`. Zero `.backward()`, zero supplied `vtgt`, zero external supervision.
2. **`CG-4` (Unsupervised Embodied Efference Copy & `I_eff` Counterfactual):** Intracellular forward-model gain `W_eff` starts near zero (`0.05`) and learns the physical bow-wave reafference coefficient (`reaff_alpha = 2.6`) online purely by minimizing velocity-correlated threat residual `(r_surp · v_prev) / (|v_prev|^2 + 1e-4)`. Verified by `no_efference` / `inv_efference` ablations AND a cloned-twin external-toxin counterfactual proving self-motion suppression (`>= 85%`) without blocking genuine external toxin waves.
3. **`CG-5` (Unsupervised Content-Bearing Second-Order Channel Precision & `I_meta` Intervention):** Under complete oxidative corruption of `corrupt_ch` (both scalar occupancy and gradient invert with zero backup copy), intracellular precision fields `Pi_1, Pi_2` continuously audit each channel's interoceptive prediction `w_int * qd_k` against actual physical viability `v_real(S, T_contact, V)` and reweight sensory fusion `(Pi_k^3)` unsupervised. Verified by `no_second_order` AND selective post-acquisition `meta_swap` (which swaps `Pi_1 <-> Pi_2` at `t >= t_fork` while preserving `U_Ap/U_An`).
4. **`CG-6` (Competing Allostatic Drive Arbitration, `E2a/E2b` 2x2 Double Dissociation):** Intracellular boundary-defense urgency `A_M` competes with metabolic foraging urgency `A_S` (`def_pri = clamp((A_M - 0.22)/(A_M + 0.55*A_S + 0.12), 0, 1)`). Tested on the exact same frozen organism in `E2a` (mild warning, no refuge) vs `E2b` (acute lethal storm wall + clean midline refuge) against both static extremes (`no_allostatic` and `always_defensive`).
5. **`CG-7` (Counterexample-Proof Live Operating-State Bidirectional MIP):** Directly replaces the retired linear surrogate `v0` with a **live operating-state 14-cut bidirectional Minimum Intervention Partition (`bidir_viab_mip` and `nonlinear_gated_bidir_traj_mip`)** across ALL 7 nontrivial bipartitions of the 4 physical subsystems (`S1`: Metabolic-Boundary, `S2`: Sensorimotor-Efference, `S3`: First-Order Cue Plasticity, `S4`: Second-Order Precision & Allostasis) starting from cloned operating state `t_cut = 220` (active mid-corridor locomotion immediately preceding oxidative channel corruption at `t = 250` and river fork entry) through `t = 1450`. Every bipartition `(A, B)` is scored by `min(D(A -> B), D(B -> A))` gated by nonlinear excess over best linear AR(1) fit (`linear_ar1_residual_ratio > 1e-3`), and explicitly verified to reject all 4 adversarial null counterexamples (`passive_linear_ode_c005`, `passive_linear_ode_c025`, `feedforward_nonlinear_chain`, `decoupled_modular_2x2` all `< 1e-3`).

---

## 2. Disjoint Seed Allocation & Pre-Registered 6-Gate Certification Rule

- **Engineering seeds (calibration only, pre-freeze):** `24000..24007` (`8` seeds, 1 per symmetry quadrant; audit seeds `24000..24001`; strictly disjoint from Phase 10 `<= 22131` and Phase 11A `<= 23131`).
- **Confirmatory seeds (frozen, untouched until AFTER Commit 1 push):** `24100..24131` (`32` fresh seeds, 4 per symmetry quadrant).
- **Confirmatory mechanistic & `CG-7` audit seeds:** `24100, 24101, 24102, 24103` (`N = 4`, covering all 4 `(safe_dir x safe_is_A)` quadrants, strictly disjoint from engineering).
- **Deterministic replay verification seeds:** `24100, 24105` across all 7 confirmatory modes (`14` full replays).
- **Per-trial viability gate (identical to Phase 11A):** `C_final >= 10.0`, `M_final >= 20.0`, `min_cp_encl_25 >= 0.45` across all `29 / 29` checkpoints, `final_encl_30 >= 0.55`, `final_T_in <= 0.06`, `M_init_frac < 0.01` (`> 99%` constitutive material replacement).

**`CERTIFIED_PHASE11B_COGNITIVE_AUTOPOIETIC_ACO_V1`** is emitted **if and only if ALL SIX pre-registered gates pass simultaneously**:

1. **`G1_full_cognitive_survival_and_learning`:** `full_cognitive` passes `>= 26 / 32` confirmatory seeds ($p < 10^{-4}$ vs `0.50`) AND achieves unsupervised convergence (`|median_W_eff - 2.6| <= 0.35`, `median_w_signed >= 0.70`, `median_Pi_good >= 0.85`, `median_Pi_bad <= 0.15`).
2. **`G2_all_6_ablations_collapse`:** EVERY ablation/intervention (`no_efference`, `inv_efference`, `no_second_order`, `meta_swap`, `no_local_plasticity`, `fixed_reflex`) passes `<= 4 / 32`.
3. **`G3_cg4_and_cg6_mechanistic_dissociations`:** `CG-4` reafference counterfactual passes `4 / 4` audit seeds AND `CG-6` `E2a/E2b` 2x2 allostatic double dissociation passes.
4. **`G4_cg7_operating_mip_and_null_rejection`:** `CG-7` live operating-state bidirectional MIP achieves `bidir_viab_mip >= 0.20`, `nonlinear_gated_bidir_traj_mip >= 0.05`, `linear_ar1_residual_ratio > 1e-3` on `4 / 4` audit seeds AND rejects `4 / 4` adversarial null counterexamples (`< 1e-3`).
5. **`G5_replay_exact_zero`:** `14 / 14` confirmatory replays match at `max_abs_diff == 0.00e+00`.
6. **`G6_numpy_parity_lt_1e_10`:** Clean-room pure-NumPy solver ([reference_solver_numpy.py](./cognitive_autopoietic_aco_v1/reference_solver_numpy.py), zero `torch` import) matches PyTorch at `max_abs_diff < 1e-10` across all 7 confirmatory modes over 500 dynamic steps past `t_fork` and channel corruption.

Otherwise the verdict MUST be recorded verbatim as **`NEGATIVE_OR_INCOMPLETE`** without relaxing thresholds or editing frozen code.

---

## 3. Standing Epistemic & Ethical Boundaries

`bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_hardware_fabricated = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`. Even a 6/6-gate certification establishes **functional embodied cognitive-autopoietic organization and counterexample-proof causal irreducibility in bounded finite-horizon PDE simulation**, NOT phenomenal consciousness (`C7`) or biological metabolism.
