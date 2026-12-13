---
title: "Phase 11 v2 Prospective Remediation Protocol (PHASE11_REMEDIATION_V2_PROTOCOL_v1)"
description: Prospective two-commit-frozen protocol remediating all five Phase 11 v1 independent audit findings across CG-1 through CG-7 and verification coverage.
---

**Prospective Freeze Status:** Frozen and pushed to `origin/master` in **Commit 1** (`PHASE11_REMEDIATION_V2_FREEZE_v1.json`) *strictly prior* to executing any confirmatory seed (`25100..25131`). All `68 / 68` prior SHA-256 freeze manifests and historical Phase 11 v1 packages/results remain preserved untouched. Governance: [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md), [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

---

## 1. Exact Scope of Phase 11 v2 Remediation Over Phase 11 v1

An independent post-freeze audit of Phase 11A (`embodied_ecology_v1`) and Phase 11B (`cognitive_autopoietic_aco_v1`) confirmed the `32 / 32` vs `0 / 32` primary `E1` outcomes and `3.77e-14` full post-fork NumPy parity while identifying five concrete methodological defects that narrowed stronger mechanistic claims. **`phase11_remediation_v2/`** closes all five defects prospectively from first principles:

1. **Non-Redundant Stronger Rivals, Plasticity-Only Ablation, & Explicit Cognitive Precursor Debit (`CG-1`, `CG-2`, `CG-3`):**
   - Replaces `E1` with the **Exhausting Lethal Bait-Trap Ecology (`E1_v2`)** (`d_pos` continuous `20 - 5.5*dir -> 20 - 15.5*dir`, bright decoy `1.90` for `t_fork .. t_fork + 420` then exhausting to `0.0` as `T_wall = T_amb + 3.10` erupts, brief safe-branch dip `0.90` during `t_fork .. t_fork + 220`).
   - Tests **11 strictly pairwise-distinct modes** (enforced automatically by `independent_raw_eval.py` — any identical pair fails the gate!): `full_cognitive`, `oracle`, `fixed_reflex`, `allostatic_reflex`, `symbolic_4bit_with_eff` (stronger discrete compass *gifted supplied ideal efference* `eff_g = 2.6`), `fixed_cueA_ch1_with_eff` (stronger hardcoded Cue-A Ch1 heuristic *gifted supplied ideal efference*, exact `25%` ceiling across 8 balanced strata), `plasticity_only_frozen` (true plasticity-only ablation keeping ALL cue/efference/precision/allostatic readouts ACTIVE while disabling ONLY plastic updates), `no_efference`, `inv_efference`, `no_second_order`, and `meta_swap`.
   - Explicitly debits local precursor (`S -> W`) proportional to actual cognitive/allostatic update magnitudes (`COG_UPDATE_COST_K = 0.015`, scaling updates by available `S`), and reports BOTH `M_init_retention = M_init / M_init(0)` AND `M_new_share_of_final = M_new / (M_init + M_new)`.
2. **Paired Rim-Reaching External Toxin-Pulse Discrimination + Mandatory Sham Negative Control (`CG-4`):**
   - Across ALL `8` balanced confirmatory audit strata (`25100..25107`, covering BOTH `corrupt_ch = "1"` and `"2"`), clones the operating organism at `t_clone = 1120` (on the safe branch near the safe wall) into: Twin A (no-pulse baseline), Twin B (genuine lateral-wall pulse `T_amb + 3.60` during `t = 1121..1380`), and Twin A_sham (identical to Twin A, pulse removed).
   - Over `t = 1301..1380`, requires `|W_eff - 2.6| <= 0.35`, `reaff_suppression_frac >= 0.85`, genuine rim arrival `delta_ext_gradT >= 0.020`, matched surprise response `delta_r_surp >= 0.020`, `surp_to_gradT_ratio in [0.80, 1.35]`, `vector_cosine_alignment >= 0.90`, and behavioral evasion `retreat_away_from_wall >= 0.20` — AND requires the exact same predicate on Twin A_sham to fail **`0 / 8`**.
3. **Strict `2 x 2` Factorial Allostatic Arbitration with Per-Seed Continuous Jitter (`CG-6`):**
   - Uses purely local diffusive cytoplasmic broadcast (`cortex_couple`) of `A_M` and `A_S` with normalized disk readout (`k_disk / k_disk.sum()`) so the organism coherently arbitrates priority without single-rim advection shear.
   - Holds initial position `(20 + j_x, 20 + 8.5*dir)`, food drift trajectory (`dy = 4.5` to `20 + 13.0*dir`), rich primary food amplitude (`1.25`, `1.15` pre-onset), modest refuge location `(20 + j_x, 20 - 1.5*dir)`, and storm window (`t_on + 1 .. t_on + 880`, total `1350` steps) **100% identical** across all four factorial cells `{mild_wall: T_amb + 0.55, acute_wall: T_amb + 3.95} x {no_refuge: 0.0, with_refuge: 1.06}`, with deterministic continuous per-seed jitter `(j_x, j_onset)` across all `8` balanced audit strata (`96` runs).
   - Evaluates **per-seed** outcomes (requiring `>= 7 / 8` individual confirmatory seeds and `4 / 4` engineering audit seeds to pass): under `mild_wall`, `full_cognitive` beats `always_defensive` by `> +2.0` (`no_refuge`) and `> +1.0` (`with_refuge`); under `(acute_wall, no_refuge)`, all three modes fail (`fin_e30 < 0.35`, proving refuge necessity); under `(acute_wall, with_refuge)`, `full_cognitive` beats `no_allostatic` (`C > +5.0`, `fin_e30 > +0.30`) and `always_defensive` (`C > +3.0`, `fin_e30 > +0.10`) with 2x2 interaction contrast `>= +4.0` and strict worst-viable-cell dominance (`min(mild_no_ref, acute_with_ref) > max(worst_no_allo, worst_always_def) + 3.0`).
4. **Forcing-Conditioned 4D ARX(1) Gate + Physical & Matched-Information 14-Cut Bidirectional MIP + 5 Null Counterexamples (`CG-7`):**
   - Uses the exact same 4D subsystem observable vector `X4 = [S1, S2, S3, S4]` for both `bidir_traj4_mip` and forcing-conditioned `ARX(1)` residual (`X4[1:] ~ [1, X4[:-1], U_env[:-1]]`).
   - Evaluates BOTH `physical` 14-cut bidirectional MIP AND `info_only` matched-information 14-cut bidirectional MIP (keeping physical motor advection & metabolic fuel/gate 100% intact, severing only cross-subsystem information signals!) across all `8` balanced audit strata (`224` live organismal cuts).
   - Evaluates **5 adversarial null counterexamples**, explicitly including the Phase 11 v1 auditor's forced passive linear `c = 0.25` counterexample (`3 * U_smooth + [sin(1.1t), cos(1.4t), sin(1.8t), cos(2.1t)]`), requiring `arx_gated_bidir_traj4_mip < 1e-3` on `5 / 5` nulls.
5. **Hardened Verification Coverage:**
   - **500-step every-step post-fork NumPy parity:** Clean-room pure-NumPy solver (`reference_solver_numpy.py`, zero `torch`) compared against PyTorch on **every state tensor at every single step** `t = t_fork + 1 .. t_fork + 500` across all `11` modes (`< 1e-10`).
   - **Full-array deterministic replay:** Exact `0.00e+00` on all scalars, all `29` checkpoints, AND exact SHA-256 match across all `10` final state tensors on confirmatory seeds `25100, 25105` (`22 / 22` replays).
   - **Grid-complete stdlib-only raw evaluator:** Recomputes all 7 gates directly from raw rows without trusting top-level pass booleans, and rejects incomplete, duplicate, or flag-spoofed inputs.

---

## 2. Disjoint Seeds & Pre-Registered 7-Gate Certification Rule

- **Engineering seeds (pre-freeze):** `25000..25007` (`8` seeds; audit seeds `25000..25003`; strictly disjoint from all prior seeds `<= 24131`).
- **Confirmatory seeds (untouched until AFTER Commit 1 freeze push):** `25100..25131` (`32` fresh seeds, `4` per symmetry stratum; audit seeds `25100..25107` covering ALL `8` symmetry strata including both `corrupt_ch = "1"` and `"2"`).

**`CERTIFIED_PHASE11_REMEDIATION_V2`** is emitted **if and only if ALL SEVEN pre-registered gates (`G1`–`G7`) pass simultaneously** as independently recomputed from raw records by [independent_raw_eval.py](./phase11_remediation_v2/independent_raw_eval.py):
- `G1_primary_survival_learning_and_precursor`
- `G2_distinct_rivals_and_ablations`
- `G3_cg4_paired_pulse_and_sham_rejection`
- `G4_cg6_strict_2x2_factorial_per_seed`
- `G5_cg7_arx1_physical_info_and_5_nulls`
- `G6_full_array_replay_exact`
- `G7_numpy_500_post_fork_every_step`

Otherwise the verdict MUST be recorded verbatim as **`NEGATIVE_OR_INCOMPLETE`** without modifying frozen code or thresholds.

---

## 3. Standing Epistemic & Governance Locks

`bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_hardware_fabricated = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`. Certification of `phase11_remediation_v2` establishes finite-horizon simulated embodied adaptation, paired external-pulse transmission, 2x2 factorial allostatic arbitration, and forcing-conditioned physical & matched-information cut dependence against the tested controls and five null systems — NOT phenomenal consciousness (`C7`), physical biochemistry/hardware (`CG-9`), or proof that no simpler controller can ever exist.
