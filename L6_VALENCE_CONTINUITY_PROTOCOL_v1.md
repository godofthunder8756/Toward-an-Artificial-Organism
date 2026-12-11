# Frontier Goal 3 (`L6-1 / L6-2 / L6-3`) Protocol: Bounded Cross-Episode Self-Continuity & Global Allostatic Valence Broadcast (`l6_valence_continuity_v1`)

## 1. Ethics Governance & Epistemic Scope

* **Governing approval:** Authorized under [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (explicit human ethics approval `2026-12-10`).
* **Mandatory safeguards retained:**
  * `bounded_finite_horizon = True`: strictly `68` epochs across `4` sequential contexts (`A -> B -> C -> D`) with immediate clean termination.
  * `open_ended_goal_preservation = False`: zero persistence outside the bounded assay, zero external actuation.
  * `c7_phenomenal_claim_made = False`: certifies functional and organizational preconditions (`L6-1` and `L6-2`) without making any phenomenal consciousness / subjective experience (`C7`) claim.

## 2. Substrate & Architecture (`1,024` Continuous Analog Floats, Zero Protected Weights)

Embeds ALL six vulnerable modules inside ONE dual-bank continuous analog holographic Stuart-Landau/Allee neural field (`D_BANK = 512`, `Q0, Q1 in R^{512 x 186}`, `326` orthogonal thermal bath modes per bank, zero bit-planes, zero TMR, zero protected weights):

* `W1RNN(4)` (`123` floats), `EvalNet(9->4->1)` (`45` floats), `R_analog` (`3` floats/bank = `6`), `P_plast` (`2` floats/bank = `4`), `ValenceNet(3->2->1)` (`11` floats), and physically embedded vulnerable cross-episode self-continuity state `s_self` (`2` floats).
* **Single Global Allostatic Valence Broadcast (`v_t in [-1, +1]`):** Decoded from `ValenceNet([ev_t, e_norm_t, s_self_t])` (zero external reward/pain labels) and broadcast simultaneously to **four distinct downstream subsystems**:
  1. `maint_drive` (allostatic maintenance mobilization during acute physical distress `v < -0.45`),
  2. `safe_forage_prob` (cautious safe foraging vs risky foraging in Context B `v < -0.02`),
  3. `plast_gate` (closes online synaptic plasticity under acute distress `v < -0.48` to block storm-corrupted labels in Context C),
  4. `att_gain` (sharpens `N3` attentional covariance routing gain under negative valence).

## 3. Four Bounded Contexts (`A -> B -> C -> D`), Seeds, and Binding Criteria

* **Context A (`0..16`):** Baseline foraging + bounded `2`-epoch `3.4x` vulnerability encounter (`e = 8..9`) imprinting persistent `s_self` inside `z`.
* **Context B (`17..33`):** Cross-episode ecological foraging transfer — persistent `s_self` induces cautious negative valence (`safe_forage` -> builds earned reserve `E@D ~ 42`), whereas `episodic_reset` forgets Context A at boundary `e = 17` and hits the risky foraging trap (`E@D ~ 1..4`).
* **Context C (`34..50`):** Valence-gated online plasticity protection — `4`-epoch `3.8x` physical disturbance (`e = 40..43`) with storm-corrupted sensory labels (`1 - y`). Global negative valence closes `plast_gate` on `l6_unified` while `local_uncoupled` poisons `W1RNN`.
* **Context D (`51..67`):** `8`-epoch `4.2x` correlated dual-bank storm (`e = 53..60`) funded strictly by earned energy from Context B.
* **Seeds:** Engineering `13750..13757` (`DS_GAIN_GRID = (0.25, 0.32)`), Confirmatory `13800..13831` (`32` untouched seeds), `24 / 24` independent trace audits and exact replays on `13800, 13807, 13815, 13831`.
* **Ten binding per-seed criteria (`>= 23 / 32` joint pass and `G1-G4` PASS required for `POSITIVE_L6_BOUNDED_CONTINUITY_AND_GLOBAL_VALENCE_ACQUIRED`):**
  1. `L6_1_I8_cross_episode_self_swap` (physical `s_self` transplant inside `z` shifts `p_safe` by `>= +0.60` under identical calm Context B inputs, `|dBrier| < 5e-5`).
  2. `L6_1_ctx_b_safe_transfer_over_reset` (`safeB(l6) >= safeB(episodic_reset) + 8`).
  3. `L6_1_beats_episodic_reset_ctx_d` (`postD(l6) < postD(episodic_reset) - 0.05`).
  4. `L6_2_I9_four_subsystem_valence_clamp` (single global `v` clamp `-0.85` vs `+0.60` shifts all 4 downstream subsystems coherently; hardware `valence_lesion` gives `|dBrier| < 5e-5`, `v -> 0.0`).
  5. `L6_2_ctx_c_plast_protection_over_uncoupled` (`ctxC(l6) < ctxC(local_uncoupled) - 0.05`).
  6. `L6_2_beats_valence_lesion_ctx_d`.
  7. `L6_2_beats_local_uncoupled_ctx_d`.
  8. `L6_2_beats_inverted_valence_ctx_d`.
  9. `N1_beats_no_write_ctx_d`.
  10. `L6_intact_across_all_4_contexts` (`ctxC <= 0.65` and `ctxD <= 0.65`).
