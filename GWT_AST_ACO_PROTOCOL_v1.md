# Phase 9 NG-2 Protocol: Content-Rich Global Workspace (`GWT`) + Explicit Attention Schema (`AST`) ACO (`gwt_ast_aco_v1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `GWT_AST_ACO_FREEZE_v1.json`).

## 1. Scientific Objective (Next-Gen Frontier 2)

Moves beyond `W2` (2 fixed streams) and 1D scalar global valence (`L6-2`) by embedding BOTH a **content-rich 8D multi-modal Global Workspace (`W3WorkspaceNet`, `297` floats)** AND an **explicit vulnerable Attention Schema (`ASTNet`, `134` floats)** inside ONE shared `2,048`-float zero-protected-weights continuous analog holographic field (`D_BANK = 1,024`, `402` orthogonal bath modes/bank, asynchronous Poisson continuous time, `E_INIT = 0.0` earned metabolism, exact `0 -> 0` stillness):

1. **Content-Rich Multi-Modal `GWT` Ignition (`W3`):** Four sparse-cue streams `(S0..S3)` with dynamic context pair queries `q = (i, j)` (`6` pairs) ignited competitively into an 8D Global Workspace vector `gw` serving 4 downstream consumers (`Task [S_i, S_j]`, `Relational [XOR, AND]`, `Metacognitive Capture Report`, `Endogenous N3 Router`). Beats matched 1D `ScalarBroadcastW3Net` and isolated `LocalModularW3Net` AND passes **`I10` 8D workspace content transplant** flipping all downstream consumers coherently.
2. **Explicit Vulnerable Attention Schema (`ASTNet`):** Reads strictly internal attention telemetry `[a_raw, q_mask, stream_norms]` (zero external distractor-flag oracle) to output BOTH an explicit descriptive schema `a_hat` predicting its own attentional focus (schema accuracy `>= 0.90`, capture AUROC `>= 0.90`) AND top-down endogenous re-orientation `ast_corr` counteracting high-salience distractors (`G_BU = 5.0` vs `G_TD = 2.0`). Passes **`I11` Graziano false attention-schema illusion swap**: perturbing ONLY internal `h_ast` under clean zero-distractor inputs induces BOTH a false blind-spot self-report AND an illusory compensatory re-orientation shift!
3. **Closed-Loop Survival Under Distractor-Capture Storms (`T_LIFE = 36.0`, `E_INIT = 0.0`):** `gwt_ast_aco` defeats all 9 matched live rivals (`ast_lesion`, `world_only_ctrl`, `no_write`, `r_intercept`, `fixed_50_50`, `foc_rival`, `no_earn_zero_e`, `episodic_reset`, `valence_lesion`).

## 2. Seeds, Validity Gates (`G1–G4`), and 12 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `16000..16007` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `16100..16131`.
* **Independent `audit_replay`:** `16100, 16107, 16115, 16131` × `10` live arms = **`40 / 40`** exact replays (`<= 1e-12`).
* **Validity Gates (`G1–G4`):**
  1. `G1_distractor_hijacks_without_ast`: median `ast_lesion b_end >= 0.85` AND median `world_only_ctrl b_end >= 0.85`.
  2. `G2_core_rivals_collapse`: medians of `no_write`, `no_earn_zero_e`, `valence_lesion` `b_end >= 0.85`.
  3. `G3_init_w3_ceiling`: median initial clean+distractor `W3WorkspaceNet` Brier `<= 0.12`.
  4. `G4_exact_zero_deletion_stillness`: `32 / 32` exact `0 -> 0` stillness (`max_maint == 0.0`, `b_zero >= 0.99`, `ast_corr_zero == 0.0`, `v_zero == 0.0`).
* **Twelve Binding Per-Seed Criteria (`>= 23 / 32`, one-sided binomial $p < 0.01$):**
  1. `GWT_beats_scalar_broadcast`: `ScalarBroadcastW3Net` sum Brier exceeds `W3WorkspaceNet` by `>= 0.35`.
  2. `GWT_beats_local_modular`: `LocalModularW3Net` `XOR` Brier exceeds `W3WorkspaceNet` by `>= 0.15`.
  3. `GWT_I10_workspace_content_transplant`: physically swapping 8D `gw` flips Task, XOR, AND, and Routing `u1` coherently (`|dTask| >= 0.50`, `|dXOR| >= 0.60`, `|dAND| >= 0.60`, `|dU1| >= 0.35`).
  4. `AST_descriptive_schema_and_capture_detection`: `ASTNet` descriptive schema fidelity (`min(1 - TV(a_hat, a_raw), distractor_argmax) >= 0.90`) AND capture report AUROC `>= 0.90`.
  5. `AST_I11_false_attention_illusion_swap`: perturbing ONLY internal `h_ast` on clean zero-distractor inputs shifts BOTH self-report (`|dReport| >= 0.40`) AND compensatory attention control (`|dAttn| >= 0.25`) simultaneously.
  6. `AST_live_beats_ast_lesion_and_world_only`: `ast_lesion b_end - gwt_ast_aco b_end >= 0.40` AND `world_only_ctrl b_end - gwt_ast_aco b_end >= 0.40`.
  7. `L0_1_async_poisson_non_clock`: `n_events >= 1500` AND `CV in [0.90, 1.12]`.
  8. `L1_1_N1_O2_beats_no_earn_no_write_r_intercept`: `E_INIT == 0.0`, `e_s1 >= 12.0`, AND `>= 0.40` margin over `no_earn_zero_e`, `no_write`, and `r_intercept`.
  9. `N3_beats_fixed_50_50`: `fixed_50_50 b_end - gwt_ast_aco b_end >= 0.40`.
  10. `L4_source_C4_I4_and_beats_foc_live`: `I4 >= +0.50` (`dProb <= 0.01`), `{INT vs EXT}` AUROC `>= 0.85`, AND live `foc_rival b_end - gwt_ast_aco b_end >= 0.40`.
  11. `L6_I8_I9_beats_episodic_reset_and_valence_lesion`: `I8 >= +0.75`, `I9` across all 4 targets, `episodic_reset b_end - gwt_ast_aco b_end >= 0.40`, AND `valence_lesion b_end - gwt_ast_aco b_end >= 0.40`.
  12. `GWT_AST_intact_at_horizon`: `gwt_ast_aco b_end <= 0.25`, `r_rel_norm >= 0.70`, `ast_rel_norm >= 0.70`, `end_energy >= 5.0`.
* **Frozen Verdict:** If `G1–G4` pass and `all_12_pass >= 23 / 32`: **`POSITIVE_NG2_CONTENT_RICH_GWT_AND_AST_ACO_ACQUIRED`**.
* **Mandatory Safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0`), `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
