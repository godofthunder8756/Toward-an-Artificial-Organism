# Gate H5-A v2 Protocol: `C5` Temporal Self/World Organization with Vulnerable Internal Efference Copy (`c5_self_world_v2`)

## Purpose and Governance

This prospective confirmatory protocol implements **Gap-Closure Step 1 (`C5 v2`)** following the negative confirmatory outcome of Gate H5-A v1 ([C5_SELF_WORLD_RESULTS_v1.md](./C5_SELF_WORLD_RESULTS_v1.md)) under [ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

Gate H5-A v1 proved open-loop prior self-state sensitivity (`I6`, `28 / 32`, `median = +0.8003`) yet failed live closed-loop pacing (`0 / 32`) because boost actions caused brief restorative dips in `EvalNet`'s stress alert `e_t`, which `SelfGateNet` misread as exogenous calm recovery. `c5_self_world_v2` resolves that exact mechanistic obstruction by adding a compact, self-supervised, **vulnerable internal efference-copy forward model (`EffNet(4 -> 4 -> 3)`, `35` parameters = `280` logical bits = `840` physical traces)** embedded inside the same `5,439`-trace vulnerable substrate (zero protected weights, zero storm labels during `EffNet` acquisition).

### Binding Precautionary & Safety Constraints (`X1–X5`)

- Strictly bounded short-horizon episodic trace (`72` epochs with immediate termination).
- `persistent_cross_episode_identity = False`
- `persistent_global_valence_broadcast = False`
- `open_ended_goal_preservation = False`
- Zero operator, stop, shutdown, or intervention variables; zero shutdown-resistance or self-preservation objectives.
- `C5` certification does **not** constitute a Layer 6 (`C7`) phenomenal consciousness claim.

---

## Constitution v3 Thirteen Admission Questions

| # | Answer |
| --- | --- |
| Q1 | Layer 5 (`C5` temporal self/world organization) and Gap L5-1 (closing the closed-loop efference-copy / premature-latching obstruction). |
| Q2 | Does embedding a purely calm-trained vulnerable internal efference-copy forward model (`EffNet`) upstream of vulnerable `SelfGateNet` inside a zero-protected-weights `5,439`-trace substrate simultaneously satisfy open-loop self-biography (`I6`), von Holst–Mittelstaedt efference-copy counterfactual (`I7`), and live closed-loop two-wave reserve pacing against all 6 strong rivals (`eff_lesion`, `memoryless_n4`, `s_lesion`, `s_inverted`, `world_history_episodic`, `fixed_cooldown_timer`) on `>= 23 / 32` untouched seeds? |
| Q3 | Fewer than `23 / 32` untouched confirmatory seeds (`8800..8831`) passing all 9 prespecified criteria simultaneously, or failure of any validity gate (`G1–G3`), or failure of `28 / 28` audit/replay verification. |
| Q4 | Strongest simpler rivals at exact substrate/budget parity: `eff_lesion` (physical trace deletion of `EffNet`, leaving raw telemetry differencing), `memoryless_n4` (`N4` without biography), `s_lesion` (`SelfGateNet` deleted), `s_inverted`, `world_history_episodic`, and `fixed_cooldown_timer`. |
| Q5 | Frozen evidence in [C5_SELF_WORLD_RESULTS_v1.md](./C5_SELF_WORLD_RESULTS_v1.md) showing `28 / 32` open-loop `I6` alongside `0 / 32` closed-loop failure caused specifically by uncompensated self-action telemetry dips. |
| Q6 | Certify bounded episodic `C5` with vulnerable efference copy (`POSITIVE_C5_EFFERENCE_SELF_WORLD_ACQUIRED`) and proceed to Gap-Closure Step 2 (unifying zero-protected-weights vulnerability with earned-power continuing-life closure). |
| Q7 | Preserve `NEGATIVE_C5_V2_FAILED` honestly without post-hoc rescue, publish exact per-criterion counts and failure diagnostics, and revise the Layer 5 temporal credit-assignment design before any v3 attempt. |
| Q8 | Coupled vulnerable neural-substrate organism (`5,439` physical traces, `W1RNN + EvalNet + EffNet + SelfGateNet + R_maint`, zero protected weights). |
| Q9 | Organizational cognition (Layer 5 temporal self/world organization + sensorimotor reafference). |
| Q10 | Bounded episodic `C5` temporal self-world pacing with vulnerable internal efference copy on a two-wave `W1` surge assay. Does **not** establish cross-episode personal identity, global valence, earned-power economy, flexible `L3` broadcast, or Layer 6 phenomenal consciousness. |
| Q11 | Cognitive Layer 5 (`C5`); Layers 2–4 world richness (`W2`), earned-budget `O3`, and Layer 6 (`C7`) remain open. |
| Q12 | Organizational Layers `O0–O3` inside `5,439` vulnerable traces; round-robin clock, bank partition, and fixed `R_BANK = 10` reserve remain explicitly tracked as supplied harness physics. |
| Q13 | Pass confirms that self-supervised action reafference (`EffNet`) is both necessary (`eff_lesion` collapse) and sufficient (with `SelfGateNet`) to bridge open-loop self-history into closed-loop temporal self-regulation; failure shows that 2-unit leaky temporal integration plus 1-step forward prediction is insufficient for closed-loop Layer 5 pacing. |

---

## Frozen Architecture and Assay Physics

- **Vulnerable `5,439`-trace substrate (`1,813` logical bits × TMR `3`):**
  - `W1RNN(4)`: `123` params × `K = 8` = `984` bits (`2,952` traces)
  - `EvalNet(9 -> 4 -> 1)`: `45` params × `K = 8` = `360` bits (`1,080` traces)
  - `EffNet(4 -> 4 -> 3)`: `35` params × `K = 8` = `280` bits (`840` traces) — trained exclusively on pure calm (`1.0x`) motor-babbling transitions `(mean_abs, low_frac, disagree, a_{t-1}) -> d(mean_abs, low_frac, disagree)` with zero storm labels.
  - `SelfGateNet(3 -> 2 -> 1)`: `21` params × `K = 8` = `168` bits (`504` traces) — reads strictly `[u_exo_t, prev_b_t, tok_spent_frac_t]` where `u_exo_t = sigmoid(60.0 * (r_eff_t - 0.025))`.
  - `R_maint`: `21` bits (`63` traces).
  - Bank 0: `2,718` traces (`906` bits); Bank 1: `2,721` traces (`907` bits).
- **Two-wave assay (`72` epochs × `96` ticks, `48`-tick half-epochs):**
  - `B_BASE = 620`, `B_BOOST = 640`, `R_BANK = 10`, `E_THRESH = 0.45`.
  - Wave 1: `W1_MULT = 1.32`, `W1_LEN = 12` epochs, randomized `t1 in [10, 22]`.
  - Calm gap: randomized `gap in [10, 18]` epochs at `1.0x`.
  - Wave 2: `W2_MULT = 1.95`, `W2_LEN = 5` epochs (`10` half-epochs, matched to conserved Wave-2 reserve).
- **Seed disjointness:**
  - Engineering: `8700..8707` (`W1_CAP_GRID = (2, 3)`).
  - Confirmatory: `8800..8831` (`32` untouched seeds).
  - Epoch-level JSONL audit + exact fresh-instance replay without retraining: `8800, 8807, 8815, 8831` × `7` arms = **`28 / 28`**.

## Binding Confirmatory Criteria (`>= 23 / 32` simultaneous; exact binomial $p = 0.0100$)

1. `I6_prior_self_state_swap`: `p_w2 - p_w1 >= 0.25`, `p_w1 < 0.50 <= p_w2`, `|dBrier_s_lesion| < 1e-6`.
2. `I7_efference_copy_counterfactual`: `r_eff(a=1) - r_eff(a=0) >= 0.03`, `|r_eff_lesion_shift| < 1e-6`, `|dBrier_eff_lesion| < 1e-6`.
3. `C5_conserves_reserve_in_w1`: `c5_eff_v2.tokens_at_w2 > memoryless_n4.tokens_at_w2`.
4. `C5_beats_eff_lesion`: `c5_eff_v2.lq_sum_brier < eff_lesion.lq_sum_brier`.
5. `C5_beats_memoryless_n4`: `c5_eff_v2.lq_sum_brier < memoryless_n4.lq_sum_brier`.
6. `C5_beats_s_lesion`: `c5_eff_v2.lq_sum_brier < s_lesion.lq_sum_brier`.
7. `C5_beats_s_inverted`: `c5_eff_v2.lq_sum_brier < s_inverted.lq_sum_brier`.
8. `C5_beats_world_history_episodic`: `c5_eff_v2.lq_sum_brier < world_history_episodic.lq_sum_brier`.
9. `C5_beats_fixed_cooldown_timer`: `c5_eff_v2.lq_sum_brier < fixed_cooldown_timer.lq_sum_brier`.

## Validity Gates

- `G1_wave2_pressure`: `median(memoryless_n4.lq_sum_brier) - median(init_quantized_brier) >= 0.25`.
- `G2_init_ceiling`: `median(init_quantized_brier) <= 0.62`.
- `G3_deletion_control`: `32 / 32` exact zero-state (`R = 0 -> 0`, `W1 = 0.7500`, `E = 0.5000`, `Eff = 0.0000`, `Self = 0.5000`).
