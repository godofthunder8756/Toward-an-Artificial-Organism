---
title: "Phase 11B certification dossier: embodied cognitive autopoiesis"
description: Frozen Phase 11B results and post-freeze claim limits.
---

**Historical frozen-run verdict:** **`CERTIFIED_PHASE11B_COGNITIVE_AUTOPOIETIC_ACO_V1`** (`6 / 6` checks as implemented)
**Prospective Freeze Commit (Commit 1):** `d3692e39` ([COGNITIVE_AUTOPOIETIC_ACO_V1_FREEZE_v1.json](./COGNITIVE_AUTOPOIETIC_ACO_V1_FREEZE_v1.json), [COGNITIVE_AUTOPOIETIC_ACO_V1_PROTOCOL_v1.md](./COGNITIVE_AUTOPOIETIC_ACO_V1_PROTOCOL_v1.md))
**Confirmatory seeds:** `24100..24131` (`N = 32`, four per `safe_dir x safe_is_A x corrupt_ch` stratum). The mechanistic and `CG-7` seeds `24100..24103` are a subset of those 32, disjoint only from engineering seeds. In `E1`, all four audit seeds corrupt channel 2.
**Governance & Ethics:** [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) (`2026-12-12` bounded local software-simulation unlock for `CG-4 / CG-6 / CG-7` measurement track; `c7_phenomenal_claim_made = False`)

> [!IMPORTANT]
> The audit retained the `E1` survival and learning results, but narrowed three mechanistic interpretations. `CG-4` supports reafference suppression, not demonstrated external-pulse discrimination. `CG-6` supports an advantage in the two tested regimes, not a factorial double dissociation. `CG-7` supports dependence on the implemented cuts and rejection of four specified nulls, not counterexample-proof causal irreducibility.

---

## 1. Historical gate outputs

The frozen runner reported six passing checks for the zero-backprop, zero-`nn.Module` controller in `E1` and the specified auxiliary assays. The controller uses local cue and viability signals without supplied target labels. Its cognitive fields have membrane-dependent diffusivity and metabolic gating. The simulation charges precursor for motor and cortical upkeep, but does not separately debit precursor for each cognitive field update.

| Pre-Registered Gate | Requirement | Confirmatory Result (`24100..24131`) | Status |
| :--- | :--- | :--- | :---: |
| **`G1_full_cognitive_survival_and_learning`** | `>= 26/32` ($p < 10^{-4}$) AND unsupervised convergence (`|W_eff-2.6|<=0.35`, `w_signed>=0.70`, `Pi_good>=0.85`, `Pi_bad<=0.15`) | **`32 / 32`** (`100.0%`, $p = 2.33 \times 10^{-10}$); `med W_eff = 2.625`, `w_signed = +0.954`, `Pi_good = 0.999`, `Pi_bad = 0.020` | **PASS** |
| **`G2_all_6_ablations_collapse`** | Every ablation/intervention `<= 4/32` | **`0 / 32`** across ALL 6 ablations (`192 / 192` ablation runs breached) | **PASS** |
| **`G3_cg4_and_cg6_mechanistic_dissociations`** | `CG-4` counterfactual `4/4` and `CG-6` allostatic comparisons | **`CG-4 = 4/4`** by the frozen predicate (`91.5%` reafference suppression); `CG-6` margins met | **PASS as implemented** |
| **`G4_cg7_operating_mip_and_null_rejection`** | Live 14-cut bidirectional MIP (`viab>=0.20`, `nl_traj>=0.05`, `nl_excess>1e-3`) on `4/4` seeds AND `4/4` null counterexamples rejected | **`4 / 4` organism seeds PASS** (`med bidir_viab_mip = 0.411` = `100%` of baseline `V_op`, `med bidir_traj_mip = 0.184`, `nl_excess = 0.0541`) AND **`4 / 4` nulls rejected (`0.0000`)** | **PASS** |
| **`G5_replay_exact_zero`** | `14 / 14` deterministic replays at `max_abs_diff == 0.00e+00` | **`14 / 14`** at **`0.00e+00`** (`24100, 24105` across all 7 modes) | **PASS** |
| **`G6_numpy_parity_lt_1e_10`** | NumPy solver `< 1e-10` across all 7 modes over 500 dynamic steps past the fork | **`9.77e-15`** maximum endpoint difference at `t = 500`, 92 steps after the fork at `t = 408` | **PASS as implemented** |
| **Stdlib-only raw evaluator** | Compare recomputed trial counts and verdict with `summary.json` | **`exact_match_with_summary = True`**, using archived assay, replay, and parity flags | Agreement on checked fields |

---

## 2. Primary Confirmatory `E1` Results

Source: [summary.json](./cognitive_autopoietic_aco_results_v1/confirmatory/summary.json) and independently recomputed from raw checkpoints by [independent_raw_eval.json](./cognitive_autopoietic_aco_results_v1/confirmatory/independent_raw_eval.json).

The audit verified all 224 mode-by-seed records and 29 scheduled checkpoints per trial. All 928 sampled `full_cognitive` checkpoints met `encl_25 >= 0.45`; this does not establish enclosure between observations. The ablations show dependence on the implemented interventions, not that an equally capable alternative controller is impossible. In particular, `no_local_plasticity` also disables cue steering and learned efference readout, so it is not a plasticity-only contrast.

| Mode | Pass (`N=32`) | Med `C_final` | Med `M_final` | Med `min_cp_e25` (`29` CPs) | Med `fin_e30` | Med `T_in` | Med `M_init_frac` | Med `W_eff` | Med `w_signed` | Med `Pi_bad` | Med `Pi_good` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`full_cognitive`** | **`32 / 32`** (`100%`) | **`15.70`** | **`31.11`** | **`0.6244`** | **`0.6695`** | **`0.0226`** | **`0.00153`** | **`2.625`** | **`+0.954`** | **`0.020`** | **`0.999`** |
| `no_efference` | **`0 / 32`** (`0%`) | `11.90` | `17.62` | `0.0000` | `0.0000` | `0.6815` | `0.00186` | `4.500` | `+0.358` | `0.021` | `0.736` |
| `inv_efference` | **`0 / 32`** (`0%`) | `0.11` | `6.70` | `0.0000` | `0.0000` | `0.6802` | `0.00376` | `0.000` | `+0.000` | `0.000` | `0.000` |
| `no_second_order` | **`0 / 32`** (`0%`) | `45.70` | `45.35` | `0.0000` | `0.0000` | `0.6744` | `0.00116` | `2.604` | `+0.048` | `0.086` | `0.366` |
| `meta_swap` (`I_meta`) | **`0 / 32`** (`0%`) | `7.18` | `17.18` | `0.0000` | `0.0000` | `0.6758` | `0.00174` | `2.639` | `+0.264` | `0.522` | `0.200` |
| `no_local_plasticity` | **`0 / 32`** (`0%`) | `3.11` | `10.02` | `0.0000` | `0.0000` | `0.6797` | `0.00291` | `0.007` | `+0.000` | `0.072` | `0.072` |
| `fixed_reflex` | **`0 / 32`** (`0%`) | `2.90` | `9.67` | `0.0000` | `0.0000` | `0.6797` | `0.00285` | `4.500` | `+0.055` | `0.020` | `0.249` |

`no_second_order` forces equal channel weights for steering and cue learning. It had high median final catalyst (`45.70`) despite failing the enclosure conditions. `meta_swap` instead swaps the channel weights used for steering from `t_fork` onward without swapping the stored precision fields or the weights read by cue learning. The median final centroid relative to the midline, signed toward the safe branch, shifted from `+7.32` intact to `-2.45` under `meta_swap`.

`M_init_frac` is normalized to starting membrane mass, not final membrane mass.

---

## 3. Mechanistic and Operating-State Assays

Source: [mechanistic_assays.json](./cognitive_autopoietic_aco_results_v1/confirmatory/mechanistic_assays.json).

### 3.1 `CG-4` Embodied Reafference Cancellation (`I_eff`)
- Across `4 / 4` audit seeds (`24100..24103`), unsupervised `W_eff` converged from `0.05` to **`median = 2.623`** (true physical `reaff_alpha = 2.600`), suppressing **`91.54%`** of self-generated bow-wave reafference (`intact_surp_ext_err = 0.0511` vs `intact_reaff_mag = 0.6052`; `no_efference` error `0.1226`, and `0/32` full survival).
- Removing the added pulse by restoring the ordinary `E1` wall conditions at `t = 301..340` still gave `4/4` passes. Across the four paired runs, the pulse changed the measured rim gradient by at most `3.40e-13` and the surprise magnitude by at most `8.95e-14`. The archived `0.0031` gradient was already present without the pulse.
- The predicate compares total surprise magnitude with half the external gradient magnitude, so residual reafference can satisfy it without an external response. The cancellation equation retains the external term at fixed state, but this pulse assay does not establish dynamic separation. A new assay should require a measurable pulse at the rim, a paired no-pulse baseline, and a response attributable to the pulse.

### 3.2 `CG-6` Allostatic Comparisons in `E2a` and `E2b`

The same frozen controller was compared with two static extremes across four symmetry assignments (`24100..24103`). The audit reproduced all 24 regime-by-mode runs and matched the archived records exactly.

| Regime | Mode | Med `C_final` | Med `min_cp_e25` | Med `fin_e30` | Med `dist_from_wall` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **`E2a` (Mild Wall Warning, No Refuge)** | **`full_cognitive`** | **`19.44`** | `0.6808` | `0.9109` | `12.76` |
| `E2a` | `no_allostatic` | `21.44` | `0.6864` | `0.9130` | `11.83` |
| `E2a` | `always_defensive` | `15.13` | `0.7045` | `0.9507` | `13.57` |
| **`E2b` (Acute Storm Wall + Clean Midline Refuge)** | **`full_cognitive`** | **`14.31`** | **`0.6205`** | **`0.9382`** | **`14.40`** |
| `E2b` | `no_allostatic` | `7.73` | `0.4701` | `0.5160` | `10.30` |
| `E2b` | `always_defensive` | `4.80` | `0.2232` | `0.6964` | `17.19` |

`full_cognitive` outperformed `always_defensive` on final catalyst in `E2a`, but not `no_allostatic`. It outperformed both on that measure in `E2b`. The gate tests medians, not four independent pass decisions. The regimes change wall intensity, refuge availability, food placement, and food amplitude together, and the four assignments are symmetry variants with no continuous jitter in this assay. The comparison supports adaptive arbitration in these two regimes, not optimality or a factorial isolation of either drive.

### 3.3 `CG-7` Directed-Cut Sensitivity and Null Controls

The assay evaluated 14 implemented directional cuts per seed, across the seven bipartitions of `S1` (metabolic boundary), `S2` (sensorimotor/efference), `S3` (cue plasticity), and `S4` (precision/allostasis). Cuts started from a cloned state at `t = 220` and ran through `t = 1450`. The audit reproduced the archived results for all 56 cuts and the four original nulls exactly.

| System / Bipartition | `bidir_viab_mip` (Operational Loss) | `bidir_traj_mip` (4-Sub RMS) | Linear AR(1) Residual (`nl_excess`) | `nonlinear_gated_bidir_mip` | Disposition |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Embodied Cognitive Autopoietic ACO (`24100..24103`, median)** | **`0.4109`** (`100%` of baseline `V_op`) | **`0.1835`** | **`0.0541`** | **`0.1835`** | `V_op = 0` after all 56 implemented cuts |
| Null 1a: `passive_linear_ode_c005` | — | `0.0021` | `0.00041` | **`0.0000`** | **REJECTED (Null)** |
| Null 1b: `passive_linear_ode_c025` | — | `0.0286` | `0.00034` | **`0.0000`** | **REJECTED (Null)** |
| Null 2: `feedforward_nonlinear_chain` | — | `0.0000` | `0.00024` | **`0.0000`** | **REJECTED (Null)** |
| Null 3: `decoupled_modular_2x2` | — | `0.0000` | `0.00044` | **`0.0000`** | **REJECTED (Null)** |

Every single one of the 7 bipartitions (`S1|S2+S3+S4`, `S2|S1+S3+S4`, `S3|S1+S2+S4`, `S4|S1+S2+S3`, `S1+S2|S3+S4`, `S1+S3|S2+S4`, `S1+S4|S2+S3`) collapsed operational viability to `0.000` in **both** cut directions (`A -> B` AND `B -> A`), yielding `bidir_viab_mip = 0.3391, 0.3659, 0.4644, 0.4559` across seeds `24100..24103` (`median = 0.4109`), while all 4 adversarial null counterexamples scored **`0.0000`** on `nonlinear_gated_bidir_mip`.

- The trajectory distance uses six observables, including two centroid coordinates; the AR(1) residual uses only the first four. Some cuts disable shared transport or set motor fuel and metabolic gating to zero. The assay measures the consequence of those specific interventions, not a matched disruption of information flow alone.
- In a post-freeze check, the same passive linear `c = 0.25` matrix with different additive forcing scored `0.06634` on the trajectory MIP and `0.007906` on the state-only AR(1) residual. Both exceed the organism's trajectory thresholds; adding the known forcing as a regression input reduced the residual ratio to `1.14e-30`. The forcing was three times the frozen smooth input plus `[sin(1.1t), cos(1.4t), sin(1.8t), cos(2.1t)]` for integer sample index `t`, with the same initial state, timestep, and horizon as the frozen null. This falsifies the trajectory gate as a general nonlinearity discriminator. It does not claim a linear null passes the organism-specific `V_op` test.

---

## 4. Clean-Room Reference Solver Parity, Replays, & Claim Ceiling

- The NumPy parity archive compares final state fields at `t = 500` for one seed, not every state over 500 steps after the fork. Both implementations use the same environment schedule.
- A post-freeze parity check compared every state field at every step from `t = 409` through `908` for seed `24100`, across all seven modes. The largest PyTorch/NumPy difference was `3.77e-14`, below `1e-10`. This supplements, but does not change, the archived endpoint check.
- The audit reran all 14 registered replay cases on seeds `24100` and `24105` with zero difference on the selected trial summary fields. The replay does not compare all state arrays.
- The stdlib evaluator recomputes trial outcomes and learning medians, but reads assay, replay, and parity pass flags. An in-memory audit retained just one record per ablation and supplied only those flags without supporting rows. It still reported certification and exact summary agreement. The actual archive passed the independent grid and outcome checks; the evaluator is not a completeness check.
- Phase 11B supports finite-horizon, simulated embodied adaptation in `E1`, with the narrower mechanistic results above. It does not establish phenomenal consciousness, physical biochemistry or hardware, thermodynamic closure, or open-ended goal preservation. The historical frozen code, protocol, and results remain unchanged.
