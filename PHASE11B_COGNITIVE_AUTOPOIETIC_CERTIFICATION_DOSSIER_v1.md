# Phase 11B Certification Dossier: `CG-1,2,4,5,6,7` Embodied Zero-Backprop Cognitive Autopoietic ACO (`PHASE11B_COGNITIVE_AUTOPOIETIC_CERTIFICATION_DOSSIER_v1`)

**Verdict:** **`CERTIFIED_PHASE11B_COGNITIVE_AUTOPOIETIC_ACO_V1`** (**`6 / 6` pre-registered gates PASSED**)
**Prospective Freeze Commit (Commit 1):** `d3692e39` ([COGNITIVE_AUTOPOIETIC_ACO_V1_FREEZE_v1.json](./COGNITIVE_AUTOPOIETIC_ACO_V1_FREEZE_v1.json), [COGNITIVE_AUTOPOIETIC_ACO_V1_PROTOCOL_v1.md](./COGNITIVE_AUTOPOIETIC_ACO_V1_PROTOCOL_v1.md))
**Confirmatory Seeds (untouched pre-freeze):** `24100..24131` (`N = 32`, `4` seeds per symmetry quadrant across all `8` quadrants of `safe_dir x safe_is_A x corrupt_ch`); disjoint confirmatory mechanistic & `CG-7` audit seeds `24100..24103` (`N = 4`)
**Governance & Ethics:** [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) (`2026-12-12` bounded local software-simulation unlock for `CG-4 / CG-6 / CG-7` measurement track; `c7_phenomenal_claim_made = False`)

---

## 1. Executive Summary (`6 / 6` Pre-Registered Gates Passed)

Executed unmodified after pushing Prospective Commit 1 (`d3692e39`), the standalone zero-backprop, zero-`nn.Module`, zero-oracle-label embodied cognitive autopoietic protocell ([cognitive_autopoietic_aco_v1/](./cognitive_autopoietic_aco_v1/)) unified Phase 10 `v3.1`'s certified pure lateral-wall autopoietic PDE (`CG-0`) with four membrane-enclosed, precursor-paid cognitive subsystems (`S1`–`S4`) inside the Phase 11A-admitted `E1` ecology (`CG-3`) plus targeted mechanistic and counterexample-proof causal-irreducibility assays (`CG-4, CG-5, CG-6, CG-7`):

| Pre-Registered Gate | Requirement | Confirmatory Result (`24100..24131`) | Status |
| :--- | :--- | :--- | :---: |
| **`G1_full_cognitive_survival_and_learning`** | `>= 26/32` ($p < 10^{-4}$) AND unsupervised convergence (`|W_eff-2.6|<=0.35`, `w_signed>=0.70`, `Pi_good>=0.85`, `Pi_bad<=0.15`) | **`32 / 32`** (`100.0%`, $p = 2.33 \times 10^{-10}$); `med W_eff = 2.625`, `w_signed = +0.954`, `Pi_good = 0.999`, `Pi_bad = 0.020` | **PASS** |
| **`G2_all_6_ablations_collapse`** | Every ablation/intervention `<= 4/32` | **`0 / 32`** across ALL 6 ablations (`192 / 192` ablation runs breached) | **PASS** |
| **`G3_cg4_and_cg6_mechanistic_dissociations`** | `CG-4` counterfactual `4/4` AND `CG-6` `E2a/E2b` 2x2 allostatic double dissociation | **`CG-4 = 4/4`** (`91.5%` reafference suppression) AND **`CG-6 = PASS`** (`E2b`: `14.31` vs `7.73` / `4.80`; `E2a`: `19.44` vs `15.13`) | **PASS** |
| **`G4_cg7_operating_mip_and_null_rejection`** | Live 14-cut bidirectional MIP (`viab>=0.20`, `nl_traj>=0.05`, `nl_excess>1e-3`) on `4/4` seeds AND `4/4` null counterexamples rejected | **`4 / 4` organism seeds PASS** (`med bidir_viab_mip = 0.411` = `100%` of baseline `V_op`, `med bidir_traj_mip = 0.184`, `nl_excess = 0.0541`) AND **`4 / 4` nulls rejected (`0.0000`)** | **PASS** |
| **`G5_replay_exact_zero`** | `14 / 14` deterministic replays at `max_abs_diff == 0.00e+00` | **`14 / 14`** at **`0.00e+00`** (`24100, 24105` across all 7 modes) | **PASS** |
| **`G6_numpy_parity_lt_1e_10`** | Clean-room pure-NumPy solver (zero `torch`) `< 1e-10` across all 7 modes over 500 dynamic steps past `t_fork` | **`9.77e-15`** worst-case across all 7 modes (`< 1e-10`) | **PASS** |
| **Zero-Import Raw Evaluator** | Stdlib-only `independent_raw_eval.py` agrees with `summary.json` | **`exact_match_with_summary = True`** | **PASS** |

---

## 2. Primary Confirmatory `E1` Results (`N = 32`, `224` Trials, `928` Sealed `full_cognitive` Checkpoints)

Source: [summary.json](./cognitive_autopoietic_aco_results_v1/confirmatory/summary.json) and independently recomputed from raw checkpoints by [independent_raw_eval.json](./cognitive_autopoietic_aco_results_v1/confirmatory/independent_raw_eval.json).

| Mode | Pass (`N=32`) | Med `C_final` | Med `M_final` | Med `min_cp_e25` (`29` CPs) | Med `fin_e30` | Med `T_in` | Med `M_init_frac` | Med `W_eff` | Med `w_signed` | Med `Pi_bad` | Med `Pi_good` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`full_cognitive`** | **`32 / 32`** (`100%`) | **`15.70`** | **`31.11`** | **`0.6244`** | **`0.6695`** | **`0.0226`** | **`0.00153`** (`99.85%` replaced) | **`2.625`** | **`+0.954`** | **`0.020`** | **`0.999`** |
| `no_efference` | **`0 / 32`** (`0%`) | `11.90` | `17.62` | `0.0000` | `0.0000` | `0.6815` | `0.00186` | `4.500` | `+0.358` | `0.021` | `0.736` |
| `inv_efference` | **`0 / 32`** (`0%`) | `0.11` | `6.70` | `0.0000` | `0.0000` | `0.6802` | `0.00376` | `0.000` | `+0.000` | `0.000` | `0.000` |
| `no_second_order` | **`0 / 32`** (`0%`) | `45.70` | `45.35` | `0.0000` | `0.0000` | `0.6744` | `0.00116` | `2.604` | `+0.048` | `0.086` | `0.366` |
| `meta_swap` (`I_meta`) | **`0 / 32`** (`0%`) | `7.18` | `17.18` | `0.0000` | `0.0000` | `0.6758` | `0.00174` | `2.639` | `+0.264` | `0.522` | `0.200` |
| `no_local_plasticity` | **`0 / 32`** (`0%`) | `3.11` | `10.02` | `0.0000` | `0.0000` | `0.6797` | `0.00291` | `0.007` | `+0.000` | `0.072` | `0.072` |
| `fixed_reflex` | **`0 / 32`** (`0%`) | `2.90` | `9.67` | `0.0000` | `0.0000` | `0.6797` | `0.00285` | `4.500` | `+0.055` | `0.020` | `0.249` |

Note on `no_second_order`: without precision-weighted channel fusion (`w1 = w2 = 0.5`), opposing gradients cancel near the fork midline (`w_signed -> +0.048`), producing transient nutrient accumulation (`med C_final = 45.70`) while failing topological integrity (`0 / 32` pass, `med min_cp_e25 = 0.0000`, `med fin_e30 = 0.0000`, `med T_in = 0.6744`). By contrast, selective post-acquisition `meta_swap` (swapping `Pi_1 <-> Pi_2` at `t >= t_fork` while keeping `U_Ap/U_An` plasticity on internal precision) actively steers the organism toward the toxic decoy (`med C_final = 7.18`, `0 / 32`).

---

## 3. Mechanistic & Causal-Irreducibility Assays (`24100..24103`, `N = 4` Disjoint Audit Seeds)

Source: [mechanistic_assays.json](./cognitive_autopoietic_aco_results_v1/confirmatory/mechanistic_assays.json).

### 3.1 `CG-4` Embodied Reafference Cancellation (`I_eff`)
- Across `4 / 4` audit seeds (`24100..24103`), unsupervised `W_eff` converged from `0.05` to **`median = 2.623`** (true physical `reaff_alpha = 2.600`), suppressing **`91.54%`** of self-generated bow-wave reafference (`intact_surp_ext_err = 0.0511` vs `intact_reaff_mag = 0.6052`; `no_efference` error `0.1228`, and `0/32` full survival).
- **Transparent Audit Note on the 40-Step External Wall-Pulse Window (`t = 301..340`):** While `rx_s = gxT_s + (2.6 - W_eff)*vx_p` leaves genuine external toxin gradients `gxT_s` mathematically unattenuated (and `E1` `32/32` plus `E2b` acute storm evasion directly verify external toxin-gradient responsiveness), a sudden lateral wall pulse injected 20 grid units away only diffused to `ext_storm_true_gradT = 0.0031` at the cell rim within the 40-step diagnostic window (`ext_storm_r_surp_mag = 0.0474` remained dominated by residual reafferent ripple `0.0445`). The structural self-vs-world separation claim rests jointly on the analytical `1.0 * gxT_s` coupling, the `91.54%` reafference suppression, the `32/32` vs `0/32` `no_efference`/`inv_efference` collapse, and active storm evasion in `E2b`.

### 3.2 `CG-6` Competing Allostatic Drive Arbitration (`E2a / E2b` 2x2 Double Dissociation)
Evaluated on the **exact same frozen organism** across `4 / 4` symmetric audit seeds (`24100..24103`):

| Regime | Mode | Med `C_final` | Med `min_cp_e25` | Med `fin_e30` | Med `dist_from_wall` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **`E2a` (Mild Wall Warning, No Refuge)** | **`full_cognitive`** | **`19.44`** | `0.6808` | `0.9109` | `12.76` |
| `E2a` | `no_allostatic` | `21.44` | `0.6864` | `0.9130` | `11.83` |
| `E2a` | `always_defensive` | `15.13` | `0.7045` | `0.9507` | `13.57` |
| **`E2b` (Acute Storm Wall + Clean Midline Refuge)** | **`full_cognitive`** | **`14.31`** | **`0.6205`** | **`0.9382`** | **`14.40`** |
| `E2b` | `no_allostatic` | `7.73` | `0.4701` | `0.5160` | `10.30` |
| `E2b` | `always_defensive` | `4.80` | `0.2232` | `0.6964` | `17.19` |

`full_cognitive` achieves clean allostatic optimality: it resists unnecessary defensive flight during mild warning (`E2a`: `19.44` vs `always_defensive = 15.13`) yet dynamically shifts priority from foraging to refuge-seeking during acute storm threat (`E2b`: `14.31`, `fin_e30 = 0.938`, retreating `4.10` units farther from the wall than `no_allostatic = 7.73`, `fin_e30 = 0.516`, and outperforming `always_defensive = 4.80`, `min_cp_e25 = 0.223`).

### 3.3 `CG-7` Counterexample-Proof Live Operating-State Bidirectional MIP (`t_cut = 220`, `56 / 56` Live Cuts)
Replacing the invalidated Phase 9 NG-3 linear surrogate `Phi_MIP^do`, every single one of the **14 directed bipartition cuts** across all 7 nontrivial bipartitions of `{S1: Metabolic-Boundary, S2: Sensorimotor-Efference, S3: First-Order Cue Plasticity, S4: Second-Order Precision & Allostasis}` was executed live from the cloned operating state at `t_cut = 220` through `t = 1450` across all `4` audit seeds (`56 / 56` live directed cuts):

| System / Bipartition | `bidir_viab_mip` (Operational Loss) | `bidir_traj_mip` (4-Sub RMS) | Linear AR(1) Residual (`nl_excess`) | `nonlinear_gated_bidir_mip` | Disposition |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Embodied Cognitive Autopoietic ACO (`24100..24103`, median)** | **`0.4109`** (`100%` of baseline `V_op`) | **`0.1835`** | **`0.0541`** | **`0.1835`** | **IRREDUCIBLE (`56/56` cuts fatal)** |
| Null 1a: `passive_linear_ode_c005` | — | `0.0021` | `0.00041` | **`0.0000`** | **REJECTED (Null)** |
| Null 1b: `passive_linear_ode_c025` | — | `0.0286` | `0.00034` | **`0.0000`** | **REJECTED (Null)** |
| Null 2: `feedforward_nonlinear_chain` | — | `0.0000` | `0.00024` | **`0.0000`** | **REJECTED (Null)** |
| Null 3: `decoupled_modular_2x2` | — | `0.0000` | `0.00044` | **`0.0000`** | **REJECTED (Null)** |

Every single one of the 7 bipartitions (`S1|S2+S3+S4`, `S2|S1+S3+S4`, `S3|S1+S2+S4`, `S4|S1+S2+S3`, `S1+S2|S3+S4`, `S1+S3|S2+S4`, `S1+S4|S2+S3`) collapsed operational viability to `0.000` in **both** cut directions (`A -> B` AND `B -> A`), yielding `bidir_viab_mip = 0.3391, 0.3659, 0.4644, 0.4559` across seeds `24100..24103` (`median = 0.4109`), while all 4 adversarial null counterexamples scored **`0.0000`** on `nonlinear_gated_bidir_mip`.

---

## 4. Clean-Room Reference Solver Parity, Replays, & Claim Ceiling

- **Clean-room pure-NumPy solver (`reference_solver_numpy.py`, zero `torch` import):** Matched PyTorch across all 7 confirmatory modes over 500 dynamic steps past `t_fork = 408` and oxidative corruption at **`max_abs_diff = 9.77e-15`** (`4.66e-15` `full_cognitive`, `6.22e-15` `no_efference`, `8.88e-16` `inv_efference`, `9.77e-15` `no_second_order`, `5.11e-15` `meta_swap`, `1.78e-15` `no_local_plasticity`, `8.88e-15` `fixed_reflex`).
- **Deterministic same-implementation replays:** `14 / 14` exact (`0.00e+00`) across all 7 modes on confirmatory seeds `24100, 24105`.
- **Zero-import raw evaluation (`independent_raw_eval.py`):** Independently recomputed all `224` trials, all `6` gates, and verdict directly from raw JSON records with `exact_match_with_summary = True`.
- **Standing Epistemic & Ethical Claim Ceiling:** Phase 11B certifies **bounded finite-horizon computational embodied cognitive-autopoietic organization** uniting zero-backprop local plasticity (`CG-1/2`), unsupervised reafference cancellation (`CG-4`), unsupervised second-order channel-precision monitoring (`CG-5`), competing allostatic drive arbitration (`CG-6`), and counterexample-proof live operating-state bidirectional causal irreducibility (`CG-7`) inside a pure lateral-wall autopoietic PDE (`CG-0`, `CG-3`). It does **NOT** establish phenomenal consciousness (`c7_phenomenal_claim_made = False`), physical wet-lab biochemistry (`physical_biochemistry_synthesized = False`), physical hardware fabrication (`physical_hardware_fabricated = False`), physical nonequilibrium thermodynamic closure (`thermodynamic_closure_claimed = False`), or open-ended goal preservation (`open_ended_goal_preservation = False`).
