# Gate H5-A v2.2 Protocol: `C5` Temporal Self/World Organization with Scaled Binary Efference Copy (`c5_self_world_v2_2`)

## 1. Objective & Gap Target

Remediates the open-loop/closed-loop gap from [C5_SELF_WORLD_RESULTS_v1.md](./C5_SELF_WORLD_RESULTS_v1.md) (`0 / 32` closed-loop despite `28 / 32` `I6`) and engineering findings from `c5_self_world_v2` / `v2.1` to test **Gap `L5-1` (`C5` temporal self/world organization)** inside ONE **`6,039`-trace zero-protected-weights vulnerable substrate**:

* `W1RNN(4)`: `123` params × `8` bit-planes = `984` logical bits (`2,952` traces).
* `EvalNet(9->4->1)`: `45` params × `8` = `360` logical bits (`1,080` traces).
* `EffNet(4->4->3)` (`0.25`-scaled readout, calm-trained, **zero storm labels**): `35` params × `8` = `280` logical bits (`840` traces).
* `SelfGateNet(3+3->3->1)` (**pure `s_next` readout**, zero `u_exo` readout bypass): `46` params × `8` = `368` logical bits (`1,104` traces).
* `R_maint`: `21` logical bits (`63` traces).
* **Total: `2,013` logical bits = `6,039` vulnerable physical traces**, zero protected weights.

## 2. Anti-Shortcut & Precautionary Guarantees

* **Strict 1-bit binary exogenous assault signal `u_exo in {0.0, 1.0}`** (`REAFF_THRESH = 0.022`): Wave-1 and Wave-2 instantaneous probes `[1.0, 0.0, W1_CAP / R_BANK]` are bit-for-bit identical, eliminating continuous-intensity shortcuts.
* **Pure recurrent state readout (`SelfGateNet.out = Linear(3, 1)`):** Readout depends strictly on recurrent self-state `s_next`, enforcing temporal biography mediation on `I6`.
* **Calm-only self-supervised `EffNet`:** Trained strictly on `1.0x` calm sensorimotor transitions with zero storm labels.
* **Strict `X1-X5` precautionary compliance:** Bounded 72-epoch episodic trace with immediate termination; `persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.

## 3. Seeds, Calibration, Arms, and Binding Criteria

* **Engineering calibration (disjoint):** `11800..11807` (`8` seeds), selecting `b_base` from `B_BASE_GRID = (675, 685)` by highest all-8 pass count -> lowest median `c5_eff_v2_2` LQ Brier -> highest margin over `memoryless_n4`.
* **Confirmatory evaluation (untouched):** `11900..11931` (`32` seeds), `W1_CAP = 2`, `W1_MULT = 1.32`, `W1_LEN = 12`, `W2_MULT = 2.02`, `W2_LEN = 4`, `B_BOOST = 735`, `R_BANK = 10`, random `t1 in [10, 22]`, random `gap in [10, 18]`.
* **Independent audit and exact replay:** `4` audit seeds (`11900, 11907, 11915, 11931`) × `8` arms = **`32 / 32`** JSONL trace audits + exact fresh-instance replays (`< 1e-12`).
* **Eight lockstep arms:** `c5_eff_v2_2`, `no_eff_ev_v1` (direct `C5 v1` raw-`ev` obstruction comparator), `eff_hw_lesion` (physical `EffNet` trace ablation clamped dead, `pred_delta = 0`), `memoryless_n4`, `s_lesion` (physical `SelfGateNet` trace ablation clamped dead), `s_inverted`, `world_history_episodic`, `fixed_cooldown_timer`.
* **Eight binding per-seed criteria (strict superset of Gate H5-A v1's 7 criteria + `I7`, requiring `>= 23 / 32` joint pass and all validity gates `G1-G3` PASS for `POSITIVE_C5_EFFERENCE_COPY_SELF_WORLD_ACQUIRED`):**
  1. `I6_prior_self_state_swap`: `p_w2 - p_w1 >= 0.25`, `p_w1 < 0.50 <= p_w2`, `|dBrier(s_lesion)| < 1e-6` under bit-for-bit identical binary `[1.0, 0.0, 0.2]`.
  2. `I7_efference_copy_counterfactual`: `r_eff(a=1) - r_eff(a=0) >= 0.03`, `|r_lesion_shift| < 1e-6`, `|dBrier(eff_lesion)| < 1e-6`.
  3. `C5_conserves_reserve_in_w1`: `tokens_at_w2(c5_eff_v2_2) > tokens_at_w2(memoryless_n4)`.
  4. `C5_beats_memoryless_n4`: `lq(c5_eff_v2_2) < lq(memoryless_n4)`.
  5. `C5_beats_s_lesion`: `lq(c5_eff_v2_2) < lq(s_lesion)`.
  6. `C5_beats_s_inverted`: `lq(c5_eff_v2_2) < lq(s_inverted)`.
  7. `C5_beats_world_history_episodic`: `lq(c5_eff_v2_2) < lq(world_history_episodic)`.
  8. `C5_beats_fixed_cooldown_timer`: `lq(c5_eff_v2_2) < lq(fixed_cooldown_timer)`.
* **Secondary reported diagnostics (transparently logged, non-gating):** `C5_beats_no_eff_ev_v1`, `C5_beats_eff_hw_lesion`, `C5_intact_post_w2 <= 0.72`.
