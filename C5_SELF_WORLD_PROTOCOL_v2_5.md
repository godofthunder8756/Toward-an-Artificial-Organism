# Gate H5-A v2.5 Protocol: `C5` Temporal Self/World Organization with Pure 2-Bit Binary Biography and Onset-Safe Wave 2 (`c5_self_world_v2_5`)

## 1. Objective & Gap Target

Closes **Gap `L5-1` (`C5` temporal self/world organization)** inside ONE **`5,055`-trace zero-protected-weights vulnerable substrate**, applying the two exact empirical findings from [C5_SELF_WORLD_RESULTS_v2_4.md](./C5_SELF_WORLD_RESULTS_v2_4.md) (`32 / 32` replayed):

1. Replacing short harsh `W2_MULT = 2.02 × 4` (which caused onset MSB flips while leaving `memoryless_n4` under-pressured at `0.6900 < 0.72` on `G1`) with onset-safe duration-scaled `W2_MULT = 1.80 × 6` (`12` half-epochs, `R_BANK = 10`, `B_BOOST = 640`).
2. Using the parsimonious pure 2-bit recurrent `SelfGateNet(2+3->3->1)` reading `[1[ev >= 0.45], prev_b]` (which outperformed `EffNet` on `v2_4`: `0.5913` vs `0.6010`, `mean 0.7455` vs `0.8115`, `25 / 32` vs `22 / 32` non-`mn4` criteria, zero gap flicker).

Substrate composition (`5,055` vulnerable physical traces, zero protected weights):

* `W1RNN(4)`: `123` params × `8` = `984` logical bits (`2,952` traces).
* `EvalNet(9->4->1)`: `45` params × `8` = `360` logical bits (`1,080` traces).
* `SelfGateNet(2+3->3->1)` (**strictly 2-bit `[u_ev, prev_b]`, zero `spent` counter, pure `s_next` readout**): `40` params × `8` = `320` logical bits (`960` traces).
* `R_maint`: `21` logical bits (`63` traces).

## 2. Anti-Shortcut & Precautionary Guarantees

* **Zero token-counter shortcut:** `SelfGateNet` receives strictly `[u_ev_t, prev_b_t]` (`SELF_IN = 2`); no reserve/spent feature enters `SelfGateNet`.
* **Zero intensity shortcut:** `u_ev_t = 1[ev_t >= 0.45] in {0.0, 1.0}` is strictly 1-bit binary; Wave-1 and Wave-2 instantaneous inputs `[1.0, 0.0]` are bit-for-bit identical.
* **Pure recurrent state readout:** `SelfGateNet.out = Linear(3, 1)` reads strictly `s_next`.
* **Strict `X1-X5` precautionary compliance:** Bounded 72-epoch episodic trace with immediate termination; `persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.

## 3. Seeds, Calibration, Arms, and Binding Criteria

* **Engineering calibration (disjoint):** `12600..12607` (`8` seeds), selecting `b_base` from `B_BASE_GRID = (565, 575)`.
* **Confirmatory evaluation (untouched):** `12700..12731` (`32` seeds), `W1_MULT = 1.32`, `W1_LEN = 12`, `W2_MULT = 1.80`, `W2_LEN = 6`, `B_BOOST = 640`, `R_BANK = 10`, random `t1 in [10, 22]`, random `gap in [10, 18]`.
* **Independent audit and exact replay:** `4` audit seeds (`12700, 12707, 12715, 12731`) × `6` arms = **`24 / 24`** JSONL trace audits + exact fresh-instance replays (`< 1e-12`).
* **Seven binding Gate H5-A `C5` criteria (`>= 23 / 32` joint pass and `G1-G3` PASS required for `POSITIVE_C5_TEMPORAL_SELF_WORLD_ACQUIRED`):**
  1. `I6_prior_self_state_swap`: `p_w2 - p_w1 >= 0.25`, `p_w1 < 0.50 <= p_w2`, `|dBrier(s_lesion)| < 1e-6` under bit-for-bit identical `[1.0, 0.0]`.
  2. `C5_conserves_reserve_in_w1`: `tokens_at_w2(c5_v2_5) > tokens_at_w2(memoryless_n4)`.
  3. `C5_beats_memoryless_n4`: `lq(c5_v2_5) < lq(memoryless_n4)`.
  4. `C5_beats_s_lesion`: `lq(c5_v2_5) < lq(s_lesion)`.
  5. `C5_beats_s_inverted`: `lq(c5_v2_5) < lq(s_inverted)`.
  6. `C5_beats_world_history_episodic`: `lq(c5_v2_5) < lq(world_history_episodic)`.
  7. `C5_beats_fixed_cooldown_timer`: `lq(c5_v2_5) < lq(fixed_cooldown_timer)`.
* **Secondary diagnostic:** `C5_intact_post_w2 <= 0.72`.
