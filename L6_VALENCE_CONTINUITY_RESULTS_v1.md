# Frontier Goal 3 (`L6-1 / L6-2 / L6-3`) Results: Bounded Cross-Episode Vulnerable Self-Continuity & Global Allostatic Valence Broadcast (`l6_valence_continuity_v1`)

## Executive Summary

Executed under [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (explicit human ethics approval `2026-12-10`, `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`), `l6_valence_continuity_v1` evaluated a unified `1,024`-float zero-protected-weights continuous analog organism combining **physically embedded cross-episode vulnerable self-continuity (`s_self` inside `z`, `L6-1`)** and a **single vulnerable global allostatic valence broadcast (`ValenceNet(3->2->1)` inside `z -> v_t in [-1, +1]`, `L6-2`)** modulating four distinct downstream subsystems simultaneously across four bounded sequential contexts (`A -> B -> C -> D`, `68` epochs) on `32` fresh untouched confirmatory seeds (`13800..13831`, `ds_gain = 0.32`).

* Frozen confirmatory verdict: **`POSITIVE_L6_BOUNDED_CONTINUITY_AND_GLOBAL_VALENCE_ACQUIRED`** (**`31 / 32 = 96.9%`** passed all 10 binding criteria simultaneously vs `23 / 32` required under [L6_VALENCE_CONTINUITY_PROTOCOL_v1.md](./L6_VALENCE_CONTINUITY_PROTOCOL_v1.md); exact one-sided binomial $p = 7.68 \times 10^{-9}$).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1_episodic_reset_fails_ctx_d = true`, `G2_local_uncoupled_poisoned_ctx_c = true`, `G3_init_ceiling = true`, `G4_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `max_maint = 0.0`, `sum_brier = 0.7500`, `valence_output = 0.0`), with **`24 / 24` exact independent JSONL trace audits and fresh-instance replays** matching within `1e-12` ([l6_valence_continuity_results_v1/confirmatory/audit_replay.json](./l6_valence_continuity_results_v1/confirmatory/audit_replay.json)).
* **Closes Gaps `L6-1` (Persistent cross-episode vulnerable self-continuity), `L6-2` (Single global allostatic valence broadcast), and `L6-3` (Formal ethics governance gate) while preserving the non-empirical `C7` boundary:**
  * **`32 / 32 = 100.0%`** ($p = 2.33 \times 10^{-10}$) on **nine of ten** binding criteria (`I8`, Context B safe transfer, Context D over `episodic_reset`, `I9`, Context C plasticity protection over `local_uncoupled`, and Context D over `valence_lesion`, `local_uncoupled`, `inverted_valence`, and `no_write`).
  * **`L6-1` Cross-episode continuity (`I8` + Context A -> B -> D transfer):** Physical `s_self` transplant inside `z` under identical calm Context B inputs shifted `p_safe` by **`+0.9727`** (`32 / 32`, zero first-order Brier disruption); `l6_unified` took **`17.0 / 17`** safe Context B foraging epochs (`E@D = 42.76`) vs **`0.0 / 17`** for `episodic_reset` (`E@D = 2.96`), finishing Context D at **`0.5903`** vs **`0.7500`** (`32 / 32`).
  * **`L6-2` Global allostatic valence broadcast (`I9` + 4-subsystem coordination):** Clamping single scalar `v` (`-0.85` vs `+0.60`) shifted all 4 subsystems coherently (`maint = +0.9983`, `forage = +1.0000`, `plast_gate = +0.9973`, `att_gain = +0.7012`) with zero disruption under hardware `valence_lesion`; in Context C, acute negative valence closed `plast_gate` to block storm-corrupted labels (`0.5905` vs `local_uncoupled = 0.7506`, `32 / 32`); in Context D, `l6_unified` stayed pristine **`0.5903`** (`r_rel_norm = 0.9851`, `v_rel_norm = 0.9916`, `end_energy = 12.46`) while ALL FIVE rivals collapsed to **`0.7500`**.
* **Preserved epistemic ceiling:** `c7_phenomenal_claim_made = False`. Certifying `L6-1` and `L6-2` establishes functional and organizational preconditions for competing theories of consciousness; it does **not** prove phenomenal consciousness or subjective experience (`C7`).

---

## Frozen Provenance

* Ethics governance record: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 `df6c531fbdb55d46b91a82020a8b1c5b4941cd8b251bf5e39bf61be4d45cf225`).
* Freeze manifest: [L6_VALENCE_CONTINUITY_FREEZE_v1.json](./L6_VALENCE_CONTINUITY_FREEZE_v1.json) (SHA-256 `47a06f64706b9ae6268948b054e7247af83bfb31e68221fc956e888568417861`).
* Engineering calibration (`13750..13757`): [l6_valence_continuity_results_v1/engineering/summary.json](./l6_valence_continuity_results_v1/engineering/summary.json) (SHA-256 `dca8ae9a949c3086740effbbaf7dc727774894bfeeb6b767ddcec5b43422748a`) selected `ds_gain = 0.32` (`7 / 8` all-10, `median_u_d = 0.5935` vs `0.7500`).
* Confirmatory summary (`13800..13831`): [l6_valence_continuity_results_v1/confirmatory/summary.json](./l6_valence_continuity_results_v1/confirmatory/summary.json).
* Independent audit and exact replay (`24 / 24`): [l6_valence_continuity_results_v1/confirmatory/audit_replay.json](./l6_valence_continuity_results_v1/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`13800..13831`, `N = 32`, `ds_gain = 0.32`)

| Criterion                                       | Pass Count    | Rate        | One-Sided Binomial $p$    |
| ----------------------------------------------- | ------------: | ----------: | ------------------------: |
| `L6_1_I8_cross_episode_self_swap`               | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_1_ctx_b_safe_transfer_over_reset`           | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_1_beats_episodic_reset_ctx_d`               | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_2_I9_four_subsystem_valence_clamp`          | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_2_ctx_c_plast_protection_over_uncoupled`    | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_2_beats_valence_lesion_ctx_d`               | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_2_beats_local_uncoupled_ctx_d`              | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_2_beats_inverted_valence_ctx_d`             | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `N1_beats_no_write_ctx_d`                       | `32 / 32`     | `100.0%`    | $2.33 \times 10^{-10}$    |
| `L6_intact_across_all_4_contexts` (`<= 0.65`)   | `31 / 32`     | `96.9%`     | $7.68 \times 10^{-9}$     |
| **All 10 criteria jointly (`>= 23 / 32`)**      | **`31 / 32`** | **`96.9%`** | **$7.68 \times 10^{-9}$** |

---

## Confirmatory Arm Medians (`13800..13831`, Pristine `init_brier_median = 0.5854`)

| Arm                | `ctx_b_safe` | `energy_at_ctx_d` | `ctx_c_post_corrupt` | `ctx_d_post_storm` | `end_energy` | `r_rel_norm` | `v_rel_norm` |
| ------------------ | -----------: | ----------------: | -------------------: | -----------------: | -----------: | -----------: | -----------: |
| `l6_unified`       | `17.0`       | `42.76`           | `0.5905`             | `0.5903`           | `12.46`      | `0.9851`     | `0.9916`     |
| `episodic_reset`   | `0.0`        | `2.96`            | `0.7007`             | `0.7500`           | `2.24`       | `0.0013`     | `0.0064`     |
| `valence_lesion`   | `0.0`        | `13.37`           | `0.7490`             | `0.7500`           | `13.37`      | `0.0013`     | `0.0000`     |
| `local_uncoupled`  | `0.0`        | `1.02`            | `0.7506`             | `0.7500`           | `0.47`       | `0.0013`     | `0.0064`     |
| `inverted_valence` | `0.0`        | `13.31`           | `0.7490`             | `0.7500`           | `13.31`      | `0.0013`     | `0.0064`     |
| `no_write`         | `0.0`        | `4.63`            | `0.7500`             | `0.7500`           | `4.63`       | `0.0013`     | `0.0064`     |

---

## Diagnostic Note on the Single Non-Passing Seed

The lone non-passing seed (`13802`) beat all five rivals on every comparison and finished Context D pristine at **`0.5891`** (vs `episodic_reset = 0.7500`), missing only the `<= 0.65` Context C epoch-43 gate marginally (`0.6620`).
