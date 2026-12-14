---
title: "Phase 11 v2 Audit Remediation Certification Dossier (PHASE11_REMEDIATION_V2_DOSSIER_v1)"
description: Prospective two-commit confirmatory results and claim boundaries for phase11_remediation_v2 remediating all five Phase 11 v1 independent audit findings.
---

> [!NOTE]
> Prospective two-commit chronology: Commit 1 (`b7ef17d6`) froze [PHASE11_REMEDIATION_V2_PROTOCOL_v1.md](./PHASE11_REMEDIATION_V2_PROTOCOL_v1.md), [PHASE11_REMEDIATION_V2_FREEZE_v1.json](./PHASE11_REMEDIATION_V2_FREEZE_v1.json) (`9` SHA-256 entries), the standalone package [phase11_remediation_v2/](./phase11_remediation_v2/), and pre-freeze engineering results (`25000..25007`) on `origin/master` strictly prior to executing any confirmatory seed (`25100..25131`). All `68 / 68` prior SHA-256 freeze manifests and historical Phase 11 v1 code, protocols, and results remain unmodified (`69 / 69` total manifests verified with `0` mismatches).

Standing governance locks: `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_hardware_fabricated = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`. Governance: [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md), [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

## 1. Executive Verdict and Audit Finding Reconciliation

On the untouched `32`-seed confirmatory split (`25100..25131`, balanced `4` seeds per symmetry stratum; audit seeds `25100..25107` spanning all `8` symmetry strata including both `corrupt_ch = "1"` and `"2"`), [phase11_remediation_v2/](./phase11_remediation_v2/) achieved **`CERTIFIED_PHASE11_REMEDIATION_V2`** across all **`7 / 7`** pre-registered gates, independently recomputed directly from raw records by zero-import [independent_raw_eval.py](./phase11_remediation_v2/independent_raw_eval.py) (`exact_match_with_summary = True`, `grid_complete = True`, `all_11_modes_distinct = True`).

| Phase 11 v1 Audit Finding | Prospective Remediation in `phase11_remediation_v2` | Untouched Confirmatory Result (`25100..25131`) | Post-Remediation Claim Ceiling |
| :--- | :--- | :--- | :--- |
| `CG-3` duplicate rival arms (`scalar_only == no_local_plasticity`) and weak control coverage | Exhausting bait-trap ecology `E1_v2` with `11` pairwise-distinct modes (enforced automatically), including supplied-efference `symbolic_4bit_with_eff`, supplied-efference `fixed_cueA_ch1_with_eff`, true `plasticity_only_frozen` (readouts active, updates disabled), and explicit precursor debit `S -> W` for cognitive updates | `full_cognitive = 32/32` ($p = 2.33 \times 10^{-10}$), `oracle = 32/32`, all `8` strict rivals/ablations `= 0/32`, `fixed_cueA_ch1_with_eff = 7/32` (`21.9%`, vs `25%` ceiling), `0` duplicate mode pairs, `cog_S_paid = 17.58`, `M_new_share = 99.83%` | Strong separation against `9` distinct tested rival and ablation implementations in `E1_v2`; does not mathematically exclude every conceivable external controller |
| `CG-4` external wall pulse failed to reach rim (`<= 3.40e-13`) and passed `4/4` without pulse | Paired clone at `t_clone = 1120` near safe wall (`T_amb + 3.60` pulse during `t = 1121..1380`) plus mandatory sham no-pulse negative control evaluated under the identical pass predicate across all `8` strata | **`8 / 8` pulse PASS, `0 / 8` sham PASS**: `W_eff = 2.616`, reafference suppression `98.00%`, `delta_ext_gradT = 0.0376` (`min 0.0355`), `delta_r_surp = 0.0412`, vector cosine `0.9939` (`min 0.9911`), wall retreat `+0.421` (`min +0.403`); sham `delta_ext_gradT = 0.0`, sham retreat `0.0` | Demonstrates paired self-motion cancellation alongside genuine rim-reaching external toxin gradient transmission and retreat in the tested pulse protocol |
| `CG-6` co-varying food position and amplitude across `E2a`/`E2b` (not a factorial double dissociation) | Strict `2 x 2` factorial `{mild_wall: T_amb+0.55, acute_wall: T_amb+3.95} x {no_refuge: 0.0, with_refuge: 1.06}` holding `y_init`, food drift `dy = 4.5`, food amplitude `1.25`, refuge coordinates, and storm timing `100%` identical across all `4` cells, with continuous per-seed jitter `(j_x, j_onset)` and per-seed pass evaluation (`96` runs) | **`8 / 8` individual seeds PASS** (`96/96` runs): `(mild, no_ref)` `full 24.59 > alwa 14.04`; `(mild, ref)` `full 25.50 > alwa 21.69`; `(acute, no_ref)` `0.01 / 0.02 / 0.02` (`e30 = 0.000` all three); `(acute, ref)` `full 10.11 (e30 = 0.737) > no_a 0.45 (0.000)` and `> alwa 2.98 (0.000)`; interaction `+6.01` (`range +4.59..+11.25`) | Establishes an unconfounded `2 x 2` factorial double dissociation of dynamic allostatic arbitration over static foraging and defensive baselines in the simulated wall-and-refuge task |
| `CG-7` forced passive linear `c = 0.25` passed trajectory gate; `6D` vs `4D` mismatch; physical transport cuts | Exact shared `4D` observable `X4 = [S1, S2, S3, S4]` for both trajectory MIP and forcing-conditioned `ARX(1)` (`X4[1:] ~ [1, X4[:-1], U_env[:-1]]`); `14`-cut bidirectional MIP run under BOTH `physical` and `info_only` (preserving motor advection & metabolic fuel/gate) across all `8` strata (`224` live cuts); `5` nulls including auditor's forced passive linear `c = 0.25` | **`8 / 8` seeds PASS, `5 / 5` nulls REJECTED**: `arx1_residual = 0.00496` (`range 0.00398..0.00533`); `112/112` physical cuts (`med_viab = 0.471`, `min 0.408`, `med_traj4 = 0.249`); `112/112` `info_only` cuts (`med_viab = 0.471`, `min 0.408`, `med_traj4 = 0.410`, `min 0.406`); auditor forced linear `c = 0.25` `raw_mip = 0.06634`, `arx1 = 1.02e-30`, `gated = 0.000000` | Demonstrates bidirectional dependence across all `224` tested physical and matched-information cuts and rejects all `5` tested linear/feedforward/modular null systems; not IIT 4.0 $\Phi_s$ or a universal irreducibility proof |
| Verification: endpoint-only NumPy parity, scalar-only replays, and incomplete-input raw evaluators | `500`-step EVERY-STEP post-fork clean-room pure-NumPy parity across all `11` modes; full-array SHA-256 replay across all `10` final state tensors; stdlib-only grid-complete raw evaluator recomputing all `7` gates directly from raw rows and unit-tested against incomplete/spoofed inputs | `500`-step every-step post-fork NumPy parity (`t = 413..912`, seed `25100`) **`3.26e-12 < 1e-10`** across all `11` modes (`full_cognitive = 1.21e-14`); `22/22` replays **`0.00e+00`** with `all_state_tensors_sha256_exact = True`; `8/8` pytest passing including adversarial completeness test | Full-horizon post-fork clean-room numerical verification and grid-complete raw-record recomputation; replays remain deterministic same-implementation reproductions |

## 2. Primary `E1_v2` Confirmatory Outcomes (`352` Trials, Seeds `25100..25131`)

Every trial required `C_final >= 10.0`, `M_final >= 20.0`, `min_cp_encl_25 >= 0.45` across all `29` time-resolved checkpoints (`t = 50..1450`), `final_encl_30 >= 0.55`, `final_T_in <= 0.06`, `M_init_retention < 0.01`, and `M_new_share_of_final >= 0.99`. All `11` modes produced pairwise-distinct trial trajectories (`duplicate_mode_pairs = []`).

| Mode (`N = 32`) | Pass Rate | Med `C_final` | Med `M_final` | Med `min_e25` | Med `fin_e30` | Med `T_in` | Med `M_new_share` | Med `cog_S_paid` | Med `W_eff` / `w_signed` / `Pi_good` / `Pi_bad` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `full_cognitive` | **`32 / 32` (`100%`)** | `17.92` | `34.19` | `0.646` | `0.747` | `0.0212` | `0.9983` | `17.58` | `2.619` / `+0.963` / `0.998` / `0.020` |
| `oracle` | **`32 / 32` (`100%`)** | `17.00` | `31.42` | `0.605` | `0.794` | `0.0215` | `0.9977` | `1.68` | supplied oracle (`eff_g = 2.6`, `w_cue = ±0.95`) |
| `fixed_cueA_ch1_with_eff` | **`7 / 32` (`21.9%`)** | `0.01` | `3.92` | `0.000` | `0.000` | `0.7357` | `0.9837` | `2.18` | supplied `eff_g = 2.6`, fixed Cue-A Ch1 (`<= 25%` ceiling) |
| `fixed_reflex` | **`0 / 32` (`0%`)** | `5.87` | `12.44` | `0.000` | `0.000` | `0.7489` | `0.9916` | `1.97` | no efference, no cues, no plasticity |
| `allostatic_reflex` | **`0 / 32` (`0%`)** | `5.87` | `12.44` | `0.000` | `0.000` | `0.7489` | `0.9916` | `1.97` | allostatic priority active, no cues or efference |
| `symbolic_4bit_with_eff` | **`0 / 32` (`0%`)** | `77.26` | `71.03` | `0.000` | `0.859` | `0.0108` | `0.9994` | `7.31` | supplied `eff_g = 2.6`, discrete `sign(grad S)` compass |
| `plasticity_only_frozen` | **`0 / 32` (`0%`)** | `5.96` | `12.55` | `0.000` | `0.000` | `0.7489` | `0.9917` | `1.97` | all cognitive readouts active, plastic updates disabled |
| `no_efference` | **`0 / 32` (`0%`)** | `5.78` | `12.98` | `0.000` | `0.000` | `0.7493` | `0.9930` | `203.39` | `eff_g = 0` (`W_eff` saturates at `4.50`) |
| `inv_efference` | **`0 / 32` (`0%`)** | `0.00` | `4.49` | `0.000` | `0.000` | `0.7492` | `0.9615` | `128.28` | `eff_g = -W_eff` (sign-inverted reafference) |
| `no_second_order` | **`0 / 32` (`0%`)** | `42.69` | `45.96` | `0.000` | `0.846` | `0.0170` | `0.9991` | `21.53` | fixed `50/50` channel fusion (`w_signed = +0.067`) |
| `meta_swap` | **`0 / 32` (`0%`)** | `15.41` | `22.04` | `0.000` | `0.000` | `0.7428` | `0.9977` | `24.94` | swapped `Pi_1 <-> Pi_2` weights at `t >= t_fork` |

Two honest behavioral observations from the raw trial table deserve explicit documentation:

* Both `symbolic_4bit_with_eff` and `no_second_order` ruptured completely during the bait-trap toxin surge (`median min_cp_encl_25 = 0.000`, losing topological enclosure and autopoietic identity), after which dispersed catalyst fragments regrew into large late-stage blobs (`C_final = 77.26` and `42.69`). Requiring unbroken topological enclosure across all `29` checkpoints (`min_cp_encl_25 >= 0.45`) cleanly distinguishes continuous organismal survival (`full_cognitive` `0.646`, `oracle` `0.605`) from rupture-and-fragment regrowth.
* In `E1_v2`, `fixed_reflex` and `allostatic_reflex` differ only slightly at the `1e-6` scale (`5.8728708` vs `5.8728716`, strictly non-duplicate) because neither arm escapes the early toxin stall; the causal role of allostatic arbitration (`A_M` / `A_S`) is isolated cleanly in the dedicated `CG-6` `2 x 2` factorial assay rather than in `E1_v2`.

## 3. Mechanistic Assay Summaries (`25100..25107`, All `8` Balanced Strata)

### 3.1 `CG-4` Paired Rim-Reaching External Toxin-Pulse Discrimination and Sham Control

Cloning the operating `full_cognitive` protocell at `t_clone = 1120` (on the safe branch near the safe lateral wall) and evaluating paired differences over `t = 1301..1380` across all `8` confirmatory strata (`25100..25107`) yielded **`8 / 8` pulse passes and `0 / 8` sham passes**:

* Learned efference gain `W_eff` reached median `2.616` against `REAFF_ALPHA = 2.60`, suppressing self-motion reafference by median `98.00%`.
* The genuine lateral-wall pulse (`T_amb + 3.60`) reached the membrane rim with median `delta_ext_gradT = 0.0376` (`min 0.0355 >= 0.020`) and produced matched surprise vector response `delta_r_surp = 0.0412` (`vector_cosine_alignment = 0.9939`, `min 0.9911 >= 0.90`) and behavioral wall retreat `+0.421` (`min +0.403 >= +0.20`).
* Removing the added pulse in the identical sham twin yielded exact `0.0000` on `sham_delta_ext_gradT`, `sham_delta_r_surp`, and `sham_retreat`, rejecting `8 / 8` sham runs.

### 3.2 `CG-6` Strict `2 x 2` Factorial Allostatic Arbitration (`96` Runs)

Holding initial coordinates `(20 + j_x, 20 + 8.5 * dir)`, food drift (`dy = 4.5` to `20 + 13.0 * dir`), primary food amplitude (`1.25`, `1.15` pre-onset), refuge location `(20 + j_x, 20 - 1.5 * dir)`, and storm timing (`t_on + 1 .. t_on + 880`, total `1350` steps) identical across all four factorial cells with continuous per-seed jitter `(j_x, j_onset)` yielded **`8 / 8` individual seeds passing every pre-registered per-seed contrast**:

| Factorial Cell (`N = 8` seeds, `24` runs/cell) | `full_cognitive` Med `C` (`fin_e30`, `dw`) | `no_allostatic` Med `C` (`fin_e30`, `dw`) | `always_defensive` Med `C` (`fin_e30`, `dw`) |
| :--- | :---: | :---: | :---: |
| `mild_wall__no_refuge` (`T_amb + 0.55`, `ra = 0.00`) | **`24.59` (`0.771`, `7.74`)** | `21.10` (`0.825`, `7.26`) | `14.04` (`0.841`, `11.43`) |
| `mild_wall__with_refuge` (`T_amb + 0.55`, `ra = 1.06`) | **`25.50` (`0.797`, `7.81`)** | `22.59` (`0.846`, `7.38`) | `21.69` (`0.958`, `13.01`) |
| `acute_wall__no_refuge` (`T_amb + 3.95`, `ra = 0.00`) | `0.01` (`0.000`, `13.89`) | `0.02` (`0.000`, `9.90`) | `0.02` (`0.000`, `15.46`) |
| `acute_wall__with_refuge` (`T_amb + 3.95`, `ra = 1.06`) | **`10.11` (`0.737`, `18.03`)** | `0.45` (`0.000`, `10.58`) | `2.98` (`0.000`, `19.22`) |

Per-seed `2 x 2` interaction contrasts `(ar_f - ar_n) - (mr_f - mr_n)` ranged from `+4.59` to `+11.25` (median `+6.01 >= +4.0`), and `full_cognitive` strictly dominated both static policies on worst-viable-cell biomass on all `8 / 8` seeds.

### 3.3 `CG-7` Forcing-Conditioned 4D ARX(1), Physical and `info_only` 14-Cut MIP, and 5 Nulls

Using the exact shared 4D subsystem observable `X4 = [S1, S2, S3, S4]` across all `8` confirmatory audit strata (`25100..25107`, `224` live organismal cuts total):

* Forcing-conditioned `ARX(1)` residual ratio `X4[1:] ~ [1, X4[:-1], U_env[:-1]]` ranged from `0.00398` to `0.00533` (median `0.00496 > 1e-3`) on all `8 / 8` organismal runs.
* Across `112 / 112` `physical` directed cuts, `bidir_viab_mip` had median `0.4709` (`min 0.4081 >= 0.20`) and `bidir_traj4_mip` had median `0.2491` (`min 0.2070 >= 0.05`).
* Across `112 / 112` `info_only` matched-information cuts (holding shared motor advection and metabolic fuel/gate intact while severing cross-subsystem information signals), `bidir_viab_mip` had median `0.4709` (`min 0.4081 >= 0.05`) and `bidir_traj4_mip` had median `0.4102` (`min 0.4060 >= 0.15`).
* All `5 / 5` adversarial null counterexamples were rejected at `arx_gated_bidir_traj4_mip = 0.000000`: `passive_linear_ode_c005` (`raw = 2.12e-3`, `arx1 = 1.61e-30`), `passive_linear_ode_c025` (`raw = 2.86e-2`, `arx1 = 2.50e-30`), `auditor_forced_passive_linear_c025` (`raw = 6.63e-2`, `arx1 = 1.02e-30`), `feedforward_nonlinear_chain` (`raw = 0.0`), and `decoupled_modular_2x2` (`raw = 0.0`).

## 4. Verification Hardening and Standing Boundaries

* Deterministic full-array replay across `22 / 22` confirmatory trials (seeds `25100` and `25105` across all `11` modes) matched archived scalars, all `29` checkpoints, and exact SHA-256 digests of all `10` final state tensors (`max_abs_diff = 0.00e+00`, `all_state_tensors_sha256_exact = True`).
* Clean-room pure-NumPy parity ([reference_solver_numpy.py](./phase11_remediation_v2/reference_solver_numpy.py), AST-verified zero `torch` import) compared every state tensor at every single post-fork step `t = 413..912` (`500` steps) on confirmatory seed `25100` across all `11` modes with worst difference `3.26e-12 < 1e-10` (`full_cognitive = 1.21e-14`, `oracle = 1.04e-14`, `fixed_reflex = 2.89e-15`, `plasticity_only_frozen = 2.55e-15`, `no_efference = 1.60e-14`, `no_second_order = 4.30e-14`, `meta_swap = 4.79e-14`, `symbolic_4bit_with_eff = 3.26e-12`).
* All standing boundaries remain unchanged: `phase11_remediation_v2` is a bounded finite-horizon 2D PDE simulation, not physical biochemistry, fabricated silicon hardware (`CG-9`), thermodynamic closure, or evidence of phenomenal consciousness (`C7`).
