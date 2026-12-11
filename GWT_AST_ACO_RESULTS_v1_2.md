# Phase 9 NG-2 Results: Content-Rich Global Workspace (`GWT`) + Explicit Attention Schema (`AST`) ACO (`gwt_ast_aco_v1_2`)

## Executive Summary

Executed under [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (`bounded_finite_horizon = True`, `T_LIFE = 36.0`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`), `gwt_ast_aco_v1_2` evaluated a `2,304`-float (`D_BANK = 1,152`, `363` orthogonal thermal bath modes/bank, zero bit-planes, zero TMR, zero protected weights, zero global clock, `E_INIT = 0.0`) continuous analog organism combining a **12D content-rich multi-modal Global Workspace (`W3WorkspaceNet`)** with a **vulnerable single-focus inhibitory Attention Schema (`ASTNet`)** across `32` fresh untouched confirmatory seeds (`16500..16531`, `ds_gain = 0.45`).

* Frozen confirmatory verdict: **`POSITIVE_NG2_CONTENT_RICH_GWT_AND_AST_ACO_ACQUIRED`** (**`30 / 32 = 93.8%`** passed ALL 12 binding criteria simultaneously vs `23 / 32` required under [GWT_AST_ACO_PROTOCOL_v1_2.md](./GWT_AST_ACO_PROTOCOL_v1_2.md); exact one-sided binomial $p = 1.23 \times 10^{-7}$).
* Validity gates and independent audit/replay: **`VALID`** across all 4 validity gates (`G1–G4` PASS, `32 / 32` exact `0 -> 0` stillness), with **`40 / 40` exact independent JSONL trace audits and fresh-instance replays** achieving **`max_abs_err = 0.00e+00`** ([gwt_ast_aco_results_v1_2/confirmatory/audit_replay.json](./gwt_ast_aco_results_v1_2/confirmatory/audit_replay.json)).
* **Closes Next-Gen Frontier 2 (`NG-2` — Content-Rich `GWT` Ignition & Explicit `AST`):**
  * **`GWT` (`32 / 32` across all three tests):** `W3WorkspaceNet` (`gw_sum = 0.0005`, `gw_xor = 0.0002`) beat both 1D `ScalarBroadcastW3Net` (`0.4573`, `915x`) and isolated `LocalModularW3Net` (`xor = 0.2505`, `1,250x`) on `32 / 32` seeds, and passed **`I10` 12D workspace content transplant** flipping all downstream consumers coherently (`dTask = +0.9749`, `dXOR = +0.9738`, `dAND = +0.9816`, `dU1 = +0.6099`, `32 / 32`).
  * **`AST` (`32 / 32` direct + `31 / 32` live):** `ASTNet` accurately modeled its own internal attentional allocation (`schema_acc = 0.9863`, `rep_auroc = 1.0000`, `32 / 32`), passed **`I11` Graziano false attention-schema illusion swap** under clean zero-distractor sensory inputs (`dRep = +0.8829` false capture self-report paired with `dAttn = +0.4618` illusory attentional re-orientation, `32 / 32`), and defeated BOTH `ast_lesion` (`1.0001`, `E = 0.0`) AND `world_only_ctrl` (`1.0001`, `E = 0.0`) live under distractor-capture storms (`31 / 32`).
  * **Full Layer 0–6 closure preserved:** `gwt_ast_aco` finished pristine at **`b_end = 0.0085`** (`E = 23.4 / 48.0 / 35.0`, `safe_p2 = 0.99`, `r_rel = 0.881`, `ast_rel = 0.879`) while ALL NINE matched live rivals collapsed (`0.9315..1.0001`).
* **Preserved epistemic ceiling:** `c7_phenomenal_claim_made = False`.

---

## Frozen Provenance

* Freeze manifest: [GWT_AST_ACO_FREEZE_v1_2.json](./GWT_AST_ACO_FREEZE_v1_2.json) (SHA-256 `581877f17e0d98bd9b67963f10fe2f3a3aa867d73e49de0fb5cc060b7000cef2`).
* Engineering calibration (`16400..16407`): [gwt_ast_aco_results_v1_2/engineering/summary.json](./gwt_ast_aco_results_v1_2/engineering/summary.json) (SHA-256 `a27d8cc81d0c71e1c836d2245d139a600dad9c970199ec31fb09ec74aa3e9eb4`) selected `ds_gain = 0.45` (`8 / 8 = 100.0%` all-12, `med_b_end = 0.0045`).
* Confirmatory summary (`16500..16531`): [gwt_ast_aco_results_v1_2/confirmatory/summary.json](./gwt_ast_aco_results_v1_2/confirmatory/summary.json).
* Independent audit and exact replay (`40 / 40`, `max_err = 0.00e+00`): [gwt_ast_aco_results_v1_2/confirmatory/audit_replay.json](./gwt_ast_aco_results_v1_2/confirmatory/audit_replay.json).

---

## Binding Criterion Pass Rates (`16500..16531`, `N = 32`, `ds_gain = 0.45`)

| Criterion | Pass Count | Rate | One-Sided Binomial $p$ |
| --- | ---: | ---: | ---: |
| `GWT_beats_scalar_broadcast` (`0.0005` vs `0.4573`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `GWT_beats_local_modular` (`0.0002` vs `0.2505`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `GWT_I10_workspace_content_transplant` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `AST_descriptive_schema_and_capture_detection` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `AST_I11_false_attention_illusion_swap` (`+0.883 / +0.462`) | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `AST_live_beats_ast_lesion_and_world_only` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L0_1_async_poisson_non_clock` | `32 / 32` | `100.0%` | $2.33 \times 10^{-10}$ |
| `L1_1_N1_O2_beats_no_earn_no_write_r_intercept` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `N3_beats_fixed_50_50` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L4_source_C4_I4_and_beats_foc_live` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `L6_I8_I9_beats_episodic_reset_and_valence_lesion` | `31 / 32` | `96.9%` | $7.68 \times 10^{-9}$ |
| `GWT_AST_intact_at_horizon` (`b_end = 0.0085`) | `30 / 32` | `93.8%` | $1.23 \times 10^{-7}$ |
| **All 12 criteria jointly (`>= 23 / 32`)** | **`30 / 32`** | **`93.8%`** | **$1.23 \times 10^{-7}$** |

## Confirmatory Arm Medians (`16500..16531`)

| Arm | `b_p1` | **`b_end`** | `E` (`s1 / s2 / end`) | `safe_p2` | `r_rel` | `ast_rel` |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| **`gwt_ast_aco`** | **`0.0029`** | **`0.0085`** | **`23.4 / 48.0 / 35.0`** | **`0.99`** | **`0.881`** | **`0.879`** |
| `ast_lesion` (`AST`) | `1.3342` | `1.0001` | `0.0 / 0.0 / 0.0` | `1.00` | `0.003` | `0.007` |
| `world_only_ctrl` (`AST`) | `1.1552` | `1.0001` | `0.0 / 0.0 / 0.0` | `1.00` | `0.003` | `0.007` |
| `no_write` (`N1`) | `0.9996` | `1.0001` | `4.3 / 0.0 / 0.0` | `0.63` | `0.003` | `0.007` |
| `r_intercept` (`O2`) | `0.9996` | `1.0001` | `4.3 / 0.0 / 0.0` | `0.63` | `0.003` | `0.007` |
| `fixed_50_50` (`N3`) | `0.9432` | `1.0001` | `23.4 / 19.4 / 19.4` | `1.00` | `0.003` | `0.007` |
| `foc_rival` (`L4`) | `0.9765` | `0.9998` | `17.2 / 19.9 / 19.9` | `1.00` | `0.003` | `0.007` |
| `no_earn_zero_e` (`L1-1`) | `0.9898` | `1.0001` | `0.0 / 0.0 / 0.0` | `0.00` | `0.003` | `0.007` |
| `episodic_reset` (`L6-1`) | `0.0029` | `0.9315` | `23.4 / 0.0 / 0.0` | `0.00` | `0.666` | `0.474` |
| `valence_lesion` (`L6-2`) | `0.9593` | `1.0001` | `23.4 / 0.0 / 0.0` | `0.64` | `0.003` | `0.007` |
