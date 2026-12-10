# Gate H5-A v2.3 Protocol: `C5` Temporal Self/World Organization with Pure 2-Bit Reafference Biography (`c5_self_world_v2_3`)

## 1. Objective & Gap Target

Closes **Gap `L5-1` (`C5` temporal self/world organization)** inside ONE **`5,895`-trace zero-protected-weights vulnerable substrate**, remediating the `spent = 0` arming mismatch diagnosed on `c5_self_world_v2_2` (`11800..11807`) by removing the reserve/spent counter completely from `SelfGateNet`:

* `W1RNN(4)`: `123` params × `8` = `984` logical bits (`2,952` traces).
* `EvalNet(9->4->1)`: `45` params × `8` = `360` logical bits (`1,080` traces).
* `EffNet(4->4->3)` (`0.25`-scaled readout, calm-trained, **zero storm labels**): `35` params × `8` = `280` logical bits (`840` traces).
* `SelfGateNet(2+3->3->1)` (**strictly 2-bit `[u_exo, prev_b]` input — zero `spent` counter — pure `s_next` readout**): `40` params × `8` = `320` logical bits (`960` traces).
* `R_maint`: `21` logical bits (`63` traces).
* **Total: `1,965` logical bits = `5,895` vulnerable physical traces**, zero protected weights.

## 2. Anti-Shortcut & Precautionary Guarantees

* **Zero token-counter shortcut:** `SelfGateNet` receives strictly `[u_exo_t, prev_b_t]` (`SELF_IN = 2`); no reserve/spent feature enters `SelfGateNet`.
* **Zero intensity shortcut:** `u_exo_t in {0.0, 1.0}` (`REAFF_THRESH = 0.022`) is strictly 1-bit binary; Wave-1 and Wave-2 instantaneous inputs `[1.0, 0.0]` are bit-for-bit identical.
* **Pure recurrent state readout:** `SelfGateNet.out = Linear(3, 1)` reads strictly `s_next`.
* **Calm-only self-supervised `EffNet`:** Trained strictly on `1.0x` calm transitions with zero storm labels.
* **Strict `X1-X5` precautionary compliance:** Bounded 72-epoch episodic trace with immediate termination; `persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.

## 3. Seeds, Calibration, Arms, and Binding Criteria

* **Engineering calibration (disjoint):** `12200..12207` (`8` seeds), selecting `b_base` from `B_BASE_GRID = (660, 675)`.
* **Confirmatory evaluation (untouched):** `12300..12331` (`32` seeds), `W1_MULT = 1.32`, `W1_LEN = 12`, `W2_MULT = 2.02`, `W2_LEN = 4`, `B_BOOST = 735`, `R_BANK = 10`, random `t1 in [10, 22]`, random `gap in [10, 18]`.
* **Independent audit and exact replay:** `4` audit seeds (`12300, 12307, 12315, 12331`) × `8` arms = **`32 / 32`** JSONL trace audits + exact fresh-instance replays (`< 1e-12`).
* **Eight binding per-seed criteria (`>= 23 / 32` joint pass and `G1-G3` PASS required for `POSITIVE_C5_EFFERENCE_COPY_SELF_WORLD_ACQUIRED`):**
  1. `I6_prior_self_state_swap`: `p_w2 - p_w1 >= 0.25`, `p_w1 < 0.50 <= p_w2`, `|dBrier(s_lesion)| < 1e-6` under bit-for-bit identical `[1.0, 0.0]`.
  2. `I7_efference_copy_counterfactual`: `r_eff(a=1) - r_eff(a=0) >= 0.03`, `|r_lesion_shift| < 1e-6`, `|dBrier(eff_lesion)| < 1e-6`.
  3. `C5_conserves_reserve_in_w1`: `tokens_at_w2(c5_eff_v2_3) > tokens_at_w2(memoryless_n4)`.
  4. `C5_beats_memoryless_n4`: `lq(c5_eff_v2_3) < lq(memoryless_n4)`.
  5. `C5_beats_s_lesion`: `lq(c5_eff_v2_3) < lq(s_lesion)`.
  6. `C5_beats_s_inverted`: `lq(c5_eff_v2_3) < lq(s_inverted)`.
  7. `C5_beats_world_history_episodic`: `lq(c5_eff_v2_3) < lq(world_history_episodic)`.
  8. `C5_beats_fixed_cooldown_timer`: `lq(c5_eff_v2_3) < lq(fixed_cooldown_timer)`.
* **Secondary reported diagnostics (non-gating, transparently audited):** `C5_beats_eff_hw_lesion` (physical `EffNet` ablation clamped dead), `C5_beats_no_eff_ev_v1`, `C5_intact_post_w2 <= 0.72`.
