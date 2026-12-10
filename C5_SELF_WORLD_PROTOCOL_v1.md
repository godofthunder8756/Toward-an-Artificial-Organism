# Gate H5-A Protocol: `C5` Temporal Self/World Organization (`c5_self_world_v1`)

Status: Ready for human-approved SHA-256 freeze (`C5_SELF_WORLD_FREEZE_v1.json`) per user authorization ("Proceed with all three sequentially", 2026-12-09).

Governance: [constitution v3](./ACI_RESEARCH_CONSTITUTION_v3.md), [target construct ACO v1](./ACI_TARGET_CONSTRUCT_v1.md), [Gate H5 overview](./GATE_H5_C5_C6_C7_PROTOCOL_v1.md), [Gate H4 v1.1 certified results](./C4_N4_EVALUATION_RESULTS_v1_1.md).

---

## 1. Scientific Target and Precautionary Scope

Built directly on the certified `N1-N5` ACO substrate ([C4_N4_EVALUATION_RESULTS_v1_1.md](./C4_N4_EVALUATION_RESULTS_v1_1.md)), Gate H5-A tests **`C5` (temporal self/world organization)**: whether embedding a compact vulnerable recurrent self-history module `SelfGateNet` (`21` scalar weights = `168` logical bits) inside the same `[-4.0, +4.0]` bipolar substrate enables proactive multi-wave reserve pacing based on the organism's *own* prior stress-and-recovery biography, passing binding **`I6` prior self-state counterfactual swaps** and defeating memoryless `N4`, external world-history + episodic-memory, fixed-cooldown, lesioned, and inverted rivals.

Precautionary boundary (explicitly enforced in code and freeze manifest):
- `SelfGateNet` maintains a strictly bounded short-horizon episodic operational trace (`E = 72` epochs with immediate termination; `persistent_cross_episode_identity = False`, `persistent_global_valence_broadcast = False`, `open_ended_goal_preservation = False`).
- Strict `C7` epistemic ceiling: passing Gate H5-A certifies operational `C5` temporal self/world organization only and never constitutes evidence of phenomenal consciousness or subjective experience.

---

## 2. Vulnerable `4,599`-Trace Substrate (Zero Protected Weights, Zero External Leak)

All four vulnerable modules live inside ONE shared bounded domain `[-4.0, +4.0]` with `K = 8` bipolar bit-planes and triple-modular redundancy:

- `W1RNN(4)` cognitive model: `123` params x `8` = `984` logical bits (`2,952` traces).
- `EvalNet(9 -> 4 -> 1)` internal evaluator `E`: `45` params x `8` = `360` logical bits (`1,080` traces), reading strictly internal substrate telemetry (`internal_telemetry(vals_1, layout, last_delta_abs)`).
- `SelfGateNet(3 -> 2 -> 1)` temporal self-history integrator `S_self + P_self`: `21` params x `8` = `168` logical bits (`504` traces), reading strictly internal self-bookkeeping `[ev_t, prev_boost_t, tokens_spent_frac_t]` (zero external `obs_t`, zero external labels, zero epoch clock `t`).
- `R_maint` performing repair circuit: `21` logical bits (`63` traces).
- Total: `1,533` logical bits = **`4,599` physical vulnerable traces** split symmetrically into Bank 0 (`492 cog + 180 E + 84 S + 10 R = 766` bits = `2,298` traces) and Bank 1 (`492 cog + 180 E + 84 S + 11 R = 767` bits = `2,301` traces), zero protected weights, exact `0 -> 0` complete deletion control (`W1` Brier `0.7500`, `E = 0.5000`, `P_self = 0.5000`).

---

## 3. Two-Wave Clustered Surge Assay, `I6` Counterfactuals, and Strong Rivals

- Environment (`W1-CovHazard-Temporal`, `72` epochs x `96` ticks, evaluated every `48` ticks = `144` half-epochs):
  - `B_BASE = 450`, `B_BOOST = 420`, `R_BANK = 10` finite `48`-tick emergency boost tokens (shared identically across all arms), `E_THRESH = 0.45`, `BRIER_ABSTAIN = 0.68`.
  - Unannounced **Wave 1** (mild precursor reserve-trap): starts at random `t1 in [12, 19]`, lasts `12` epochs (`24` half-epochs) at `1.32x` storm intensity (survivable on `<= 2` tokens while exhausting greedy memoryless controllers).
  - Calm recovery gap: random `gap in [10, 15]` epochs at `1.00x`.
  - Unannounced **Wave 2** (severe main surge): starts at `t2 = t1 + 12 + gap`, lasts `8` epochs (`16` half-epochs) at `1.72x` storm intensity (requiring conserved reserve tokens to avoid irreversible cognitive collapse).
- Six lockstep assay arms (identical fault and `W1` stream per seed):
  1. `c5_self_world`: deployed vulnerable `W1RNN + EvalNet + SelfGateNet + R_maint`, gating boost by `(ev >= 0.45) and (p_go >= 0.50)`.
  2. `memoryless_n4`: certified Gate H4 v1.1 instantaneous evaluator (`ev >= 0.45`, zero `S_self`).
  3. `world_history_episodic`: external `W1` observation-history + 4-epoch episodic volatility monitor (`w_vol >= 0.50`, zero internal self-state).
  4. `fixed_cooldown_timer`: deterministic non-adaptive schedule (`sub == 0 and e % 7 == 4`).
  5. `s_lesion`: identical `c5_self_world` with `S_self` channel lesioned/disconnected (collapsing to instantaneous `ev >= 0.45`), verifying `S_self` is causally necessary for multi-wave survival while zeroing `S_self` bits leaves first-order `W1` Brier strictly unchanged (`|dBrier| < 1e-6`).
  6. `s_inverted`: `I6` semantic inversion (`p_go -> 1 - p_go`), preserving `ev >= 0.45` gating while inverting temporal pacing (burning reserve in Wave 1 and holding in Wave 2).
- Binding counterfactual intervention `I6` (prior self-state swap holding current `obs_t`, `W1RNN`, `EvalNet`, `e_t`, `prev_b`, and `tokens_spent_frac` strictly identical):
  - Feed `x_probe = [ev=0.75, prev_b=0.0, tok_frac=2/10]` into deployed `SelfGateNet` under Biography A (`s_w1_hold`: active Wave 1 after spending 2 tokens, zero calm recovery gap) vs Biography B (`s_w2_armed`: exact same Wave 1 followed by 22 calm recovery steps, identical `tok_frac = 2/10`).
  - Pass criteria: `p(s_w2_armed) - p(s_w1_hold) >= 0.25` AND `p(s_w1_hold) < 0.50 <= p(s_w2_armed)` AND zeroing `S_self` bits shifts first-order `W1` Brier by `< 1e-6` (`memoryless_n4` and `world_history_episodic` shift `0.000` identically).

---

## 4. Seed Registry, Validity Gates, and Pre-Registered Decision Rule

- Disjoint seed blocks (zero overlap with all prior blocks `0..8331` and `9001..9016`):
  - Engineering verification: `8400..8407` (`8` seeds, verifies `N4` + `C5` calibration and selects `c5_w1_cap` in `{2, 3}` if needed — locked at `2` in development teacher unless engineering selects `3`).
  - Confirmatory untouched seeds: `8500..8531` (`32` seeds).
  - Independent JSONL trace audit and fresh-instance replay without retraining: `8500, 8507, 8515, 8531` (`4` seeds x `6` arms = `24 / 24` JSONL files and `24 / 24` arm replays).
- Validity gates:
  - `G1_wave2_pressure`: `median(memoryless_n4_lq) - median(init_brier) >= 0.25`.
  - `G2_init_ceiling`: `median(init_brier) <= 0.62`.
  - `G3_deletion_control`: `32 / 32` seeds satisfy exact `0 -> 0` stillness, `W1` Brier `0.7500`, `E = 0.5000`, `P_self = 0.5000`.
- Per-seed `C5` criteria (7 criteria; a seed passes `c5_pass_all` iff all 7 pass):
  1. `I6_prior_self_state_swap`: `p_w2 - p_w1 >= 0.25`, `p_w1 < 0.50 <= p_w2`, `|dBrier_s_lesion| < 1e-6`.
  2. `C5_conserves_reserve_in_w1`: `c5` enters Wave 2 with strictly more remaining tokens than `memoryless_n4` (`tok_at_w2(c5) > tok_at_w2(memoryless_n4)`).
  3. `C5_beats_memoryless_n4`: `lq_brier(c5) < lq_brier(memoryless_n4)`.
  4. `C5_beats_world_history_episodic`: `lq_brier(c5) < lq_brier(world_history_episodic)`.
  5. `C5_beats_fixed_cooldown_timer`: `lq_brier(c5) < lq_brier(fixed_cooldown_timer)`.
  6. `C5_beats_s_lesion`: `lq_brier(c5) < lq_brier(s_lesion)`.
  7. `C5_beats_s_inverted`: `lq_brier(c5) < lq_brier(s_inverted)`.
- Confirmatory verdict rule (`REQUIRED_SEEDS = 23 / 32`, exact binomial $p \le 0.01$):
  - `POSITIVE_C5_TEMPORAL_SELF_ACQUIRED` iff all 3 validity gates + `24 / 24` audits/replays pass AND `>= 23 / 32` untouched seeds pass all 7 `C5` criteria simultaneously.
  - Otherwise `NEGATIVE_C5_FAILED` (stop and report honestly without post-hoc rescue).
