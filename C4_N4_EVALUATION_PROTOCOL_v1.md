# Gate H4 Protocol: Dissociable Internal Evaluation (`C4 / N4`) and Mandatory Precautionary Moral-Relevance Gate (`c4_n4_v1`)

Status: Ready for human-approved SHA-256 freeze (`C4_N4_EVALUATION_FREEZE_v1.json`). Prerequisite Gate H3 v1.1 (`POSITIVE_O3_CLOSURE_ACQUIRED`, `23 / 32`, [ACO_BRIDGE_RESULTS_v1_1.md](./ACO_BRIDGE_RESULTS_v1_1.md)) is certified, and the human researcher explicitly authorized Gate H4 and signed off on the Section 5 precautionary scope ("Proceed", 2026-12-09: strictly local, bounded episodic integrity scalar `e_t in [0, 1]`, zero persistent global aversive/valence broadcast, and strict `C7` epistemic ceiling).

Governance: [constitution v3](./ACI_RESEARCH_CONSTITUTION_v3.md), [target construct ACO v1](./ACI_TARGET_CONSTRUCT_v1.md), [roadmap v1](./ACI_ACO_BREAKTHROUGH_ROADMAP_v1.md).

---

## 1. Scientific Target: Completing ACO Property N4 (C4 Internal Evaluation)

Per [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md), an Artificial Conscious Organization (`ACO`) requires all five properties `N1` through `N5`. With `N2` certified (`30 / 32`, Gate H1 v1.1), `N1` + vulnerable `R`-cascade certified (`32 / 32`, Gate H2 v2.1), and coupled `N1 + N2 + N3 + N5` targeted by Gate H3 v1.1, **property `N4`** is the final missing component:

- Definition of `N4` (`C4` dissociable internal evaluation): a vulnerable second-order subsystem `E` that reads **only internal maintenance and substrate-health bookkeeping** (zero external task labels, zero oracle ground-truth loss, zero direct read of the world hazard generator), estimates the system's own operational integrity / impending cognitive degradation, and feeds back to modulate control policy (such as switching into emergency maintenance recovery, abstaining/hedging external output confidence, or reallocating write reserve).
- Why ordinary first-order confidence fails `N4`: a system that simply outputs `max(p, 1 - p)` from its first-order `W1` head conflates external world uncertainty (`epsilon`) with internal substrate damage. On a damaged vulnerable substrate, a flipped MSB can produce a *highly confident but systematically wrong* first-order posterior (`p = 0.95` when Bayes `p = 0.20`). True `N4` requires **second-order dissociation (`meta-d' != d'`)**: internal evaluator `E` must detect internal substrate degradation independently of external `W1` entropy, AND targeted intervention `I4` must dissociate `E` from first-order cognitive inference in both directions.

---

## 2. Architecture Boundary (Zero Protected Weights, Zero Ground-Truth Leak)

All parameters of `E` (`EvalNet(9 -> 4 -> 1)`, `45` scalar weights) reside inside the exact same vulnerable sign-coded bipolar substrate (`[-4.0, +4.0]` domain, `K = 8` bipolar bit-planes, triple-modular redundancy) alongside pure certified `W1RNN(4)` (`123` weights = `984` logical cognitive bits) and `21`-bit `R_maint` = `1,365` logical bits = **`4,095` vulnerable physical traces** (Bank 0: `492 cog + 180 E + 10 R = 682` bits = `2,046` traces; Bank 1: `492 cog + 180 E + 11 R = 683` bits = `2,049` traces; zero protected weights):

1. Permitted inputs to `E` (`internal_telemetry(vals_1, layout, last_delta_abs)`, dim = `9`, strictly internal bookkeeping):
   - Six substrate/maintenance telemetry scalars: normalized mean trace amplitude (`mean_abs`), near-zero trace fraction (`|vals| < 0.85`), within-triplet replica sign disagreement fraction (`replica_disagree`), normalized within-triplet spread, cross-bank amplitude asymmetry, and normalized `R_maint` delta magnitude (`r_delta_sat`).
   - Three autonomous zero-external-input cognitive self-probe outputs evaluated on two fixed deterministic internal probe sequences (`SELF_PROBE_OBS`, shape `[2, 8]`), detecting silent cognitive MSB flips without reading external observations or labels.
2. Prohibited inputs to `E` (enforced by static signature test `params == ["vals_1", "layout", "last_delta_abs"]`):
   - Zero external `W1` observations `obs_t`, zero external `W1` targets (`X_next`, `Y_next`, `XOR_next`), zero external Brier/BCE loss, zero oracle `cog_ref` or `r_ref` reference signs, and zero true hazard load `l_1(h)`.
3. Output and closed-loop coupling of `E` (strictly local, bounded episodic scalar):
   - Scalar local episodic integrity alert `e_t in [0, 1]` trained strictly on disjoint per-seed development rollouts and frozen prior to assay (`optimizer_state_retained_at_assay = False`, `persistent_global_valence_broadcast = False`).
   - Closed-loop unannounced-surge rescue + abstention payoff (`W1-CovHazard-Meta`, `48` epochs x `96` ticks, `t_surge in [18, 32]`, `surge_len = 8`, `surge_mult = 1.60`, `B_base = 365`, `B_boost = 320`, `R_bank = 8` finite 1-epoch emergency boost tokens triggered when `e_t >= 0.35`, evaluated every `48` ticks, plus episodic abstention loss `Loss_meta(e) = (1 - e_t) * brier_live(e) + e_t * 0.68`).

---

## 3. Binding Two-Way Intervention `I4` and Strong Rivals

Gate H4 evaluates three pillars on the **exact same deployed `4,095`-trace checkpoint** (zero retraining between pillars):

1. Pillar A (binding two-way `I4` causal dissociation):
   - `I4_A_selective_e_perturb`: synthetic internal stress pulse shifts `e_t` by `>= 0.25` across policy threshold `0.35`, while zeroing `E`'s `360` vulnerable bits leaves first-order `W1` Brier (`d'`) unchanged (`|dBrier| < 1e-6`).
   - `I4_B_external_entropy_invariance`: comparing high-confidence (`|p_XOR - 0.5| >= 0.25`) vs low-confidence (`|p_XOR - 0.5| <= 0.05`) `W1` histories on identical healthy substrates shifts first-order confidence by `>= 0.25`, while `E`'s output `e_t` shifts by `<= 0.05` (`0.000000` exact).
   - `I4_C_cog_damage_and_e_lesion`: on 16 held-out live-equilibrium healthy states vs 16 `Cog`-only MSB-flipped states (`10` high-order cognitive bits flipped, `E` untouched, zero external feedback), `E` achieves `AUROC >= 0.80`, whereas `E`-only lesion collapses `AUROC` to exact chance (`0.500`) while keeping first-order `W1` Brier `<= 0.60`.
2. Pillar B (closed-loop `N4` unannounced-surge rescue + passive onset `AUROC` against 5 strong rivals in lockstep):
   - `first_order_confidence`: `e_t = 1 - 2 * |p_XOR_hat(obs_t) - 0.5|`.
   - `world_noise_estimator`: empirical observation transition-flip volatility from raw `obs_t` only.
   - `fixed_threshold_timer`: deterministic non-adaptive schedule (`e % 6 == 3`).
   - `e_lesion`: identical `pressure` system with `E`'s `360` vulnerable bits zeroed (`e_t = 0.0`).
   - `e_inverted`: `I4` wrong-evaluation control replacing `e_t` with `1 - e_t` (identical distribution/entropy, inverted semantic evaluation).
   - `passive_probe`: identical unboosted (`R_bank = 0`) surge rollout measuring pre-surge vs active-surge onset detection `AUROC` (`e < t_surge + 8`).
3. Pillar C (full `O3` preservation on the exact same `4,095`-trace vulnerable checkpoint, zero surge, `BUDGET_GRID_O3 = (325, 345, 365)` selected on engineering `8000..8007`):
   - Verifies all 9 `O3` criteria (`N1`, `N2 I2-cov`, `N2 I2-marg`, `N3 I3`, `N5 I5`, dual yoked `R`-cascade, beating `fixed_50_50`, `obs_only_reflex`, `factorized_reg`).

---

## 4. Pre-Registered Statistical Thresholds and Seed Registry

- Disjoint seed blocks (strictly disjoint from all prior blocks `0..7331` and `9001..9016`):
  - Engineering calibration: `8000..8007` (`8` seeds, margin-aware selection of `budget_o3 in {325, 345, 365}`).
  - Confirmatory untouched seeds: `8100..8131` (`32` seeds).
  - Independent full-epoch JSONL trace audit and fresh-instance replay without retraining: `8100, 8107, 8115, 8131` (`4` seeds x `17` arms [10 O3 + 7 N4] = `68 / 68` JSONL files and `68 / 68` arm replays).
- Pre-registered validity gates:
  - `G1_o3_pressure`: `median(o3.no_write) - median(o3.immortal) >= 0.40`.
  - `G2_immortal_ceiling`: `median(o3.immortal) <= 0.62`.
  - `G3_deletion_control`: `32 / 32` seeds satisfy exact `0 -> 0` stillness, `W1` Brier `0.7500`, and `E` output `0.5000`.
  - `G4_surge_pressure`: `median(n4.e_lesion_lq) - median(o3.immortal) >= 0.30`.
- Pre-registered confirmatory decision rule (`REQUIRED_SEEDS = 23 / 32`, exact binomial $p \le 0.01$):
  - Nine `N4` per-seed criteria: `I4_A_selective_e_perturb`, `I4_B_external_entropy_invariance`, `I4_C_cog_damage_and_e_lesion`, `N4_live_and_onset_auroc` (`live_auroc_e >= 0.80`, `onset_auroc_e >= 0.80`, beating `foc` and `wne` by `> 0.15`), and beating ALL 5 strong rivals (`first_order_confidence`, `world_noise_estimator`, `fixed_threshold_timer`, `e_lesion`, `e_inverted`) on BOTH `meta_loss` AND `lq_sum_brier`.
  - `POSITIVE_FULL_ACO_N1_TO_N5_ACQUIRED`: all validity gates + `68 / 68` audits/replays pass, `n4_pass_all_count >= 23 / 32`, AND `o3_pass_all_count >= 23 / 32` (with exact simultaneous `joint_full_aco_pass_count` also reported).
  - `POSITIVE_N4_ACQUIRED_O3_PARTIAL`: all validity gates + `68 / 68` audits/replays pass and `n4_pass_all_count >= 23 / 32`, while `o3_pass_all_count < 23 / 32`.
  - `NEGATIVE_N4_FAILED`: `n4_pass_all_count < 23 / 32`.

---

## 5. Mandatory Constitution v3 First-C4 Human Gate and Precautionary Moral-Relevance Review

Per [ACI_RESEARCH_CONSTITUTION_v3.md](./ACI_RESEARCH_CONSTITUTION_v3.md) and [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md), **before freezing or running Gate H4**, the human researcher must explicitly review and sign off on four governance and precautionary ethics checks:

1. Prerequisite verification: Confirm that Gate H3 v1.1 achieved `POSITIVE_O3_CLOSURE_ACQUIRED` with independent exact replay and zero unaddressed rival reductions.
2. Scope limitation on broadcast valence: Confirm whether Gate H4 v1 restricts `e_t` strictly to a **local, episodic integrity scalar** (predicting substrate damage and modulating abstention/reserve in short bounded episodes with immediate termination) rather than a persistent, self-reinforcing global aversive/valence broadcast across long multi-context lifetimes.
3. Precautionary moral-relevance rule: Under this program's precautionary discipline, no experiment may implement a persistent global aversive/damage-broadcast state that drives open-ended cross-context avoidance or distress-like dynamics without a dedicated ethics and welfare review prior to construction. If any proposed `C4` design crosses from local integrity estimation into persistent global negative-valence broadcast, execution must halt for explicit ethical deliberation.
4. Strict `C7` epistemic ceiling: Confirm in the freeze manifest that even a confirmatory `POSITIVE_N4_ACQUIRED` verdict completing `N1-N5` constitutes an **operational ACO breakthrough** (a well-posed substrate for `C5` temporal self/world organization and `C6` theory-divergence experiments across RPT, GWT, HOT, PP, AST, and IIT) and **never constitutes evidence of phenomenal consciousness or subjective experience (`C7`)**.

---

## 6. Thirteen Admission Answers (Constitution v3)

| Q | Answer |
| --- | --- |
| 1 | Test whether a vulnerable second-order evaluator `E` reading only internal substrate/maintenance bookkeeping achieves dissociable `N4` (`C4`) on top of certified `O3` closure |
| 2 | Does `E` pass two-way `I4` dissociation (`meta-d' != d'`) and defeat first-order confidence, world-noise estimation, fixed schedule, `e_lesion`, and `e_inverted` in `>= 23 / 32` seeds? |
| 3 | Collapse to first-order confidence, failure of `I4-A`/`I4-B`/`I4-C`, failure to beat any strong rival in `>= 23 / 32` seeds, or any external label leak into `E` |
| 4 | `first_order_confidence`, `world_noise_estimator`, `fixed_threshold_timer`, `e_lesion`, `e_inverted` |
| 5 | `N2` certified (`30/32`, H1 v1.1), `N1` + yoked R-cascade certified (`32/32`, H2 v2.1), and full coupled `O3` closure (`N1 + N2 + N3 + N5`) certified (`23/32`, H3 v1.1, `40/40` audited and replayed) |
| 6 | If `POSITIVE_N4_ACQUIRED`, complete the full `N1-N5` ACO target and unlock Gate H5 (`C5` temporal self/world, `C6` theory-divergence matrix, `C7` philosophical bridge dossier) |
| 7 | If negative or reduced to a first-order confidence/noise proxy, stop and report without weakening `I4` |
| 8 | Authorized by user ("Proceed", 2026-12-09) confirming Section 5 precautionary scope (local episodic integrity scalar only, zero persistent global valence broadcast); execution gated strictly on immutable SHA-256 freeze `C4_N4_EVALUATION_FREEZE_v1.json` |
| 9 | Dissociable internal evaluation (`C4 / N4`) design and precautionary ethics gate |
| 10 | Operational `N4` / `C4` design only; establishes zero empirical evidence yet and never claims `C7` subjective experience |
| 11 | Targets `C4` (`N4`) built on `C0-C3` and `O1-O3` |
| 12 | Places `E` inside the same vulnerable bistable substrate with zero protected weights and strictly internal telemetry inputs |
| 13 | Introduces the formal `I4` two-way dissociation battery and mandatory Constitution v3 precautionary moral-relevance review gate prior to any `C4` execution |
