---
title: "Phase 12A Prospective Protocol (PHASE12A_PREDICTIVE_FIELD_PROTOCOL_v1)"
description: Prospective two-commit-frozen protocol for CG-10 testing a general-purpose embodied predictive field across five ecology families including two strictly held-out unseen families.
---

> [!NOTE]
> Prospective freeze status: frozen and pushed to `origin/master` in **Commit 1** (`PHASE12A_PREDICTIVE_FIELD_FREEZE_v1.json`, `9` SHA-256 entries) strictly prior to executing any confirmatory seed (`26100..26131`) or executing held-out families `F4` and `F5`. All `69 / 69` prior SHA-256 freeze manifests remain preserved untouched. Governance: [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md), [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

## 1. Scientific Target (`CG-10`)

Phase 11 v2 ([PHASE11_REMEDIATION_V2_DOSSIER_v1.md](./PHASE11_REMEDIATION_V2_DOSSIER_v1.md)) certified an audit-hardened cognitive autopoietic protocell on `E1_v2`, but used hardcoded single-cue (`U_Ap, U_An`) fields tailored to one fixed linear ecology. **Phase 12A (`CG-10`, [embodied_predictive_field_v1/](./embodied_predictive_field_v1/))** replaces hardcoded cue slots with a **general-purpose, permutation-symmetric 6D local biochemical predictive field** embedded inside the pure lateral-wall autopoietic PDE (`D_C = 0.62 * exp(-10.5 * M)`):

1. Six strictly non-negative opponent concentration pairs `(W_p[0..5], W_n[0..5])` (`w_j = W_p[j] - W_n[j]`) represent the local monomer and heterodimer basis `[q0, q1, q2, q0*q1, q0*q2, q1*q2]` with zero hardcoded modality-to-meaning assignments, zero `.backward()`, zero `nn.Module`, zero external labels, and zero `vtgt`.
2. Motor chemotaxis follows the exact local chain-rule spatial gradient of the organism's own predicted viability field `v_hat(q0, q1, q2)` using cooperative Hill readout (`deadzone = 0.16`, gain `4.0`, clamped `[-1.2, 1.2]`) and unipolar pole navigation.
3. Local biochemical predictive coding updates `(W_p, W_n)` from viability prediction error `err = v_real - v_hat` with expectation-violation surprise modulation (`1.0 + 5.5 * clamp(|err| - 1.05, 0)`), while second-order channel precision (`Pi_1, Pi_2`) tracks each channel's own squared viability prediction error `(v_real - v_hat^(ch))^2`.
4. Every cognitive and predictive update explicitly transfers local precursor mass `S -> W` (`COG_UPDATE_COST_K = 0.015`), and constitutive viability requires unbroken BFS flood-fill enclosure (`min_cp_encl_25 >= 0.45`, `final_encl_30 >= 0.55`, `final_T_in <= 0.06`, `M_init_retention < 0.01`, `M_new_share_of_final >= 0.99`).

## 2. Five Embodied Ecology Families and Triple Dissociation

One identical frozen organism (zero ecology tags, zero per-family tuning) is evaluated across five pure lateral-wall ecology families (`0` bulk toxin injection):

* `F1_bait_trap_corrupt` (calibration + confirmatory): 3-modality exhausting bait-trap with fast-rotating centered distractors and sign/permutation-symmetric oxidative channel corruption (`q_k^c = clamp(-0.75*q_k - 0.65*q_{(k+1)%3}, -1, 1)` + `2.2x` swapped pole gradients).
* `F2_context_xor` (calibration + confirmatory): balanced 8-window relational context-gated XOR on `(q0, q1)` using pure nutrient famine (`s_amp = 0.0`) for sublethal aversive episodes (exact `0.0` linear marginal correlation).
* `F3_midlife_reversal` (calibration + confirmatory): asymmetric mid-life ecological contingency reversal (`400` steps `pol1 -> +1`, then `76`-step high-surprise famine reversal `pol1 -> -1`, followed by lethal bait-trap fork where `-pol1` is safe).
* `F4_heldout_xor_corrupt` (strictly held-out unseen family, confirmatory only): never-calibrated modality pair `(q1, q2)` XOR with `q0` moving distractor plus simultaneous oxidative channel corruption from `t >= 450`.
* `F5_heldout_double_shift` (strictly held-out unseen family, confirmatory only): joint mid-life first-order contingency reversal (`pol1 -> -pol1`) and second-order sensory-channel corruption switch (`ch_a -> ch_b`).

Nine strictly pairwise-distinct modes (`0` duplicates enforced automatically by [independent_raw_eval.py](./embodied_predictive_field_v1/independent_raw_eval.py)) test a clean triple mechanistic dissociation: `full_predictive`, `oracle`, `linear_only_field` (ablates bilinear weights `3..5`, expected to pass `F1/F3` and fail `F2/F4`), `hebbian_no_pred_error` (raw correlation without `- v_hat` or surprise gain, expected to pass `F1/F2` and fail `F3/F5`), `no_second_order_pi` (fixed `50/50` fusion, expected to pass `F2/F3` and fail `F1/F4/F5`), plus `no_efference`, `plasticity_only_frozen`, `symbolic_4bit_with_eff`, and `fixed_reflex`.

## 3. Disjoint Seeds and Pre-Registered 7-Gate Certification Rule

* Engineering (pre-freeze, calibration families `F1`–`F3` only; `F4` and `F5` hard-excluded): seeds `26000..26007` (`216` trials).
* Confirmatory (untouched until after Commit 1 push): `F1`–`F3` on `26100..26115` (`16` balanced seeds x `9` modes x `3` families = `432` trials) plus strictly held-out `F4` and `F5` on disjoint fresh seeds `26116..26131` (`16` seeds x `6` modes x `2` families = `192` trials; `624` confirmatory trials total).

`CERTIFIED_PHASE12A_EMBODIED_PREDICTIVE_FIELD_V1` is emitted if and only if all seven gates pass simultaneously when independently recomputed directly from raw files by [independent_raw_eval.py](./embodied_predictive_field_v1/independent_raw_eval.py):

1. `G1_calibration_families_primary`: `full_predictive` and `oracle` pass `>= 13 / 16` on each of `F1`, `F2`, `F3`, with `F1` `Pi_good >= 0.85` / `Pi_bad <= 0.15`, `F2` `fork_target_w >= 0.35`, `F3` `fork_target_w >= 0.30`, `cog_S_paid >= 10.0`, and `|W_eff - 2.6| <= 0.35`.
2. `G2_triple_mechanistic_dissociation`: `no_second_order_pi <= 2/16` on `F1` and `>= 12/16` on `F2/F3`; `linear_only_field <= 2/16` on `F2` and `>= 12/16` on `F1/F3`; `hebbian_no_pred_error <= 2/16` on `F3` and `>= 12/16` on `F1/F2`.
3. `G3_baseline_rivals_and_zero_duplicates`: all `9` modes strictly pairwise distinct (`0` duplicates) and `no_efference`, `plasticity_only_frozen`, `symbolic_4bit_with_eff`, `fixed_reflex` all `<= 2/16` across `F1`–`F3`.
4. `G4_heldout_f4_zero_shot_xor_corrupt`: on unseen `F4` (`26116..26131`), `full_predictive` and `oracle >= 12/16` (`Pi_good >= 0.85, Pi_bad <= 0.15`), while `linear_only_field <= 3/16`, `no_second_order_pi <= 3/16`, and `plasticity_only_frozen <= 2/16`.
5. `G5_heldout_f5_zero_shot_double_shift`: on unseen `F5` (`26116..26131`), `full_predictive` and `oracle >= 12/16` (`Pi_good >= 0.85, Pi_bad <= 0.15`), while `hebbian_no_pred_error <= 3/16`, `no_second_order_pi <= 3/16`, and `plasticity_only_frozen <= 2/16`.
6. `G6_full_array_replay_exact`: `18 / 18` confirmatory replays across all `5` families match at `0.00e+00` on all scalars, checkpoints, and exact SHA-256 of all `10` final state tensors.
7. `G7_numpy_500_post_fork_every_step`: clean-room pure-NumPy matches PyTorch `< 1e-10` on every state tensor at every single step across `500` post-fork steps across all `9` modes.

If any gate fails (including either strictly held-out unseen family `F4` or `F5`), the verdict must be recorded verbatim as `NEGATIVE_OR_INCOMPLETE` without editing frozen code or relaxing thresholds.

## 4. Standing Epistemic and Governance Locks

`bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_hardware_fabricated = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`. Phase 12A tests finite-horizon embodied predictive-field adaptation and cross-ecology generalization against the tested rival implementations; it does not establish self-awareness (`CG-11`), affective sentience (`CG-12`), physical embodiment (`CG-9`), or phenomenal consciousness (`C7`).
