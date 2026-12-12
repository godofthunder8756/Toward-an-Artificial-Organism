# Phase 10 v3 Prospective Protocol: Bottom-Up Audit-Proof Computational Constitutive Adaptive Autopoiesis (`AUTOPOIETIC_ACO_V3_PROTOCOL_v1`)

**Prospective Freeze Status:** Frozen and pushed to `origin/master` in **Commit 1** (`AUTOPOIETIC_ACO_V3_FREEZE_v1.json`) *strictly prior* to executing any confirmatory seed (`21100..21131`) or confirmatory audit battery. Zero previously frozen manifests (`64 / 64`) or legacy packages (`autopoietic_aco_v1`, `v1_1`, `v2`) are modified.

---

## 1. Scientific Objective & Strict Bottom-Up Mechanism Dependency Order

This study builds and prospectively tests **`autopoietic_aco_v3/`**, addressing every mechanism defect and ordering gap exposed by the independent Phase 10 validity audit (`P10-01`–`P10-10`) of `autopoietic_aco_v1_1` and `autopoietic_aco_v2`. Every required mechanism is constructed and verified in strict bottom-up causal order:

| Tier | Mechanism Layer | Governing Physics in `autopoietic_aco_v3/chemistry.py` | Audit Gates Verified |
| --- | --- | --- | --- |
| **Tier 0** | **Local Physical PDE & Continuum Foundation** | Pure 2D finite-volume PDE (`L_phys = 40.0`, `N = 40`, `dx = 1.0`, `dt = 0.06`, automatic CFL substepping), harmonic-face Neumann diffusion, **2nd-order van Leer TVD Strang advection** (exact conservation & positivity, ~10× lower numerical diffusion than 1st-order upwind), smooth resolution-independent ICs. ZERO `nn.Module`, `.backward()`, `torch.optim`, `Q0/Q1`, global coordinates in `step_v3`, `bath_open`, or legacy imports. Clean-room pure-NumPy reference solver (`reference_solver_numpy.py`, zero `torch`). | `P10-09`, `P10-10` |
| **Tier 1** | **Rigorous Topological Boundary & Unconfounded Reciprocal Closure ($B \leftrightarrow R$)** | 4-connected exterior BFS flood-fill + 8-connected membrane components (`topology.py`) verified against 1 positive + 3 negative controls (`12` disconnected patches, open arc, fragmented dust). Pure lateral Dirichlet walls (`T_AMBIENT = 0.42`, ZERO bulk `bath_open`, ZERO bulk catalyst scavenging `c_scav_k = 0.0`). Membrane diffusion restriction $D_T(M, H) = 0.72 \exp(-(9.5 + 24(H + H_{\text{nbr}}))M)$ is the sole protection against ambient oxidant. | `P10-01`, `P10-02` |
| **Tier 2** | **Constitutive Material Replacement & Origin Separation** | Passive lineage tracers (`C_init/C_new`, `M_init/M_new`, zero dynamic coupling) verifying `< 1%` initial `C` and `< 1%` initial `M` retention while continuous topological enclosure persists. Separate developmental-origin probes (`catalyst_only`, `incomplete_240deg_membrane`, `randomized_patches`, `uniform_seeded`) are reported separately from constitutive maintenance. | `P10-03` |
| **Tier 3** | **Homeostatic Size Regulation & Breach-Free Dynamic Enclosure** | Surface-to-volume waste-diffusion size homeostasis $w_{\text{homeo}} = (1 + 0.50 \max(W - 1.8, 0))^{-1}$ + balanced inner-rim clearing (`0.45 * C`) + `r_M = 3.55` + 10-iteration cohesive cortical coupling eliminating `v2`'s `8–12×` vesicle ballooning and mid-storm pinholes across **all `36` time-resolved checkpoints (`t = 50, 100, ..., 1800`)**. | `P10-01`, `P10-07` |
| **Tier 4** | **Adaptive Regulation Under Genuine Stress & Honest Reductions** | Outer-leaflet toxin contact $T_{\text{contact}} = \max(T, \text{blur}(T))$ (strictly zero supra-ambient surge effect at calm `T_AMBIENT = 0.42`) driving (a) rapid `V -> M` breach repair tested on **common-state cloned wounds** under both calm (`T = 0.42`) and acute lethal surge (`T = 2.40`) severities, (b) mass-matched & conserved `I12`/`I13` interventions, and (c) fair lethal-surge `P10-06` reductions (`spatial_H` vs `no_H`, mass-matched `homogeneous_H`, `scalar_leaky_stress_accumulator`, `fast_inducible`, `constitutive`, `threshold_hormesis`, plus `W->W` vs `W->E` directional control). Simpler regulatory reductions are retained honestly if they match `spatial_H`. | `P10-04`, `P10-05`, `P10-06` |
| **Tier 5** | **Precursor-Paid Motility & Held-Out Environmental Generalization** | Explicit stoichiometric `S -> W` expenditure for BOTH active propulsion (`MOTILITY_COST_K = 0.08`) AND cortical maintenance (`CORTEX_MAINT_K = 0.002`), compared against matched-speed `simpler_local_gradient_paid`, `zero_cost`, `5x_high_cost`, `unbiased_run_and_tumble_paid`, and `non_motile`. Single frozen organism tested across all 7 held-out families (`F1`–`F7` + explicit extreme starvation limit `F3c_260off`) with ZERO per-family retuning. | `P10-07`, `P10-08` |

---

## 2. Disjoint Seed Allocation & Pre-Registered Confirmatory Pass Criteria

- **Engineering seeds (calibration only, pre-freeze):** `21000..21007` (`8` seeds — `8 / 8 ENGINEERING_PASS`, strictly disjoint from all prior seeds `<= 20131`).
- **Confirmatory seeds (frozen, untouched until AFTER Commit 1 push):** `21100..21131` (`32` fresh seeds).
- **Deterministic replay audit seeds:** `21100, 21107, 21115, 21131` (`4 × 7 = 28` arm replays, requiring `max_abs_err = 0.00e+00` and exact `checks` match).

### All 10 Pre-Registered Per-Seed Confirmatory Criteria (Zero Post-Hoc Relaxation)

A confirmatory seed passes (`pass_all = True`) if and only if ALL 10 criteria hold simultaneously:
1. **`c01_alive`:** `C_tot >= 15.0` and `M_tot >= 15.0` at horizon `t = 1800`.
2. **`c02_continuous_36cp_topological_enclosure`:** Across **ALL `36 / 36` time-resolved checkpoints (`t = 50, 100, ..., 1800`)** at `tau = 0.25`: `enclosed_C_frac >= 0.65`, `exterior_C_frac <= 0.02`, `n_interior_px >= 9`, `largest_comp_frac >= 0.80`; AND at horizon `t = 1800` (`tau = 0.30`): `enclosed_C_frac >= 0.80`, `exterior_C_frac <= 0.01`, `n_interior_px >= 9`, `largest_comp_frac >= 0.80`.
3. **`c03_transmembrane_gradient`:** `T_in < 0.25 * max(T_out, 1e-6)` at horizon (with ZERO `bath_open` and ZERO `C`-scavenging).
4. **`c04_near_complete_material_replacement`:** `C_init_frac < 0.01` AND `M_init_frac < 0.01` (`> 99%` constitutive material replaced while continuously enclosed).
5. **`c05_precursor_paid_migration`:** `disp >= 7.0` AND `mot_S_paid > 1.0`.
6. **`c06_beats_no_membrane_synth`:** `no_membrane_synth` collapses (`C_tot < 1.0`).
7. **`c07_beats_permeable_membrane`:** `permeable_membrane` (`M` synthesized normally, `D_T` ignores `M`) collapses (`C_tot < 1.0`).
8. **`c08_beats_no_catalyst_regen`:** `no_catalyst_regen` collapses (`C_tot < 1.0` and `M_tot < 5.0`).
9. **`c09_beats_starvation`:** `starvation_control` collapses (`C_tot < 1.0` and `M_tot < 5.0`).
10. **`c10_beats_non_motile_and_unbiased_rw`:** BOTH `non_motile` and strictly unbiased `blind_random_walk` collapse (`C_tot < 1.0`).

### Confirmatory Certification Rule
- **`POSITIVE_PHASE10_V3_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED`** requires **`n_pass_all >= 26 / 32`** (exact one-sided binomial $p \le 2.68 \times 10^{-4}$ vs `0.50`), `exact_match_with_summary = True` from the zero-import raw evaluator (`independent_raw_eval.py`), `28 / 28` `0.00e+00` deterministic replays, and clean-room pure-NumPy solver agreement `< 1e-5` (expected `< 1e-10`) across all 5 calm closure arms + dynamic migrating storm arm.
- Otherwise the verdict MUST be recorded verbatim as **`NEGATIVE_OR_INCOMPLETE`** without relaxing thresholds or editing frozen code.

---

## 3. Standing Epistemic & Ethical Boundaries

- `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`
- `physical_biochemistry_synthesized = False` (computational PDE autopoiesis, NOT physical wet-lab protocells)
- `thermodynamic_closure_claimed = False` (exact stoichiometric mass conservation is NOT physical thermodynamic closure)
- `c7_phenomenal_claim_made = False` (constitutive autopoiesis, adaptive autonomy, cognitive complexity, and consciousness remain strictly distinct scientific claims)
- Deterministic same-implementation replay (`0.00e+00`) is explicitly distinguished from independent clean-room verification (`reference_solver_numpy.py`) and independent external replication.
- Layer 0–6 cognitive integration remains paused until all Phase 10 v3 confirmatory results and `P10-01`–`P10-10` audit findings are independently verified and reconciled.
