# Gate H5-A Results: `C5` Temporal Self/World Organization (`c5_self_world_v1`)

## Executive Summary

Gate H5-A (`c5_self_world_v1`) tested **`C5` (temporal self/world organization)** by embedding a compact vulnerable `21`-parameter gated leaky self-history module (`SelfGateNet(3 -> 2 -> 1)`, `168` logical bits) alongside `W1RNN(4)`, `EvalNet(9 -> 4 -> 1)`, and `21`-bit `R_maint` inside a single `4,599`-trace vulnerable substrate (zero protected weights; strictly bounded 72-epoch episodic scope with `persistent_cross_episode_identity = False` and `persistent_global_valence_broadcast = False`).

- Frozen confirmatory verdict: **`NEGATIVE_C5_FAILED`** (`0 / 32` untouched seeds passed all 7 `C5` criteria simultaneously vs `23 / 32` required under [C5_SELF_WORLD_PROTOCOL_v1.md](./C5_SELF_WORLD_PROTOCOL_v1.md)).
- Validity and independent audit status: `VALID` across all 3 validity gates (`G1_wave2_pressure = true`, `G2_init_ceiling = true`, `G3_deletion_control = true`, `32 / 32` exact `0 -> 0` stillness with `W1` Brier `0.7500`, `E = 0.5000`, `P_self = 0.5000`), with **`24 / 24` audited epoch JSONL traces** (`8500, 8507, 8515, 8531` x 6 arms) and **`24 / 24` fresh-instance arm replays without retraining** matching within `1e-12`.
- Major mechanistic dissociation uncovered:
  - Open-loop **`I6` prior self-state counterfactual swaps PASSED on `28 / 32` untouched seeds** ($p = 9.65 \times 10^{-6}$, `median_i6_shift = +0.8003`, `max |dBrier_s_lesion| = 0.000000`), proving that the vulnerable `168`-bit `SelfGateNet` genuinely learned and retained a temporal biography distinguishing active Wave-1 pacing from post-recovery Wave-2 commitment at identical instantaneous `obs_t`, `e_t`, `prev_b`, and `tokens_spent_frac`.
  - Live closed-loop reserve conservation (`C5_conserves_reserve_in_w1 = 9 / 32`) and Wave-2 survival over `memoryless_n4` (`5 / 32`) **FAILED** due to a genuine **closed-loop efference-copy / premature-latching obstruction**: on `23 / 32` seeds, spending the first `2` boost tokens during Wave 1 caused a brief action-induced dip in `EvalNet`'s stress alert `e_t`, which `SelfGateNet` misread as exogenous calm recovery between waves, arming `p_go -> 1.0` prematurely while still inside Wave 1 and collapsing behaviorally into `memoryless_n4` (identical `tokens_at_w2` and identical `lq_sum_brier` on `8502, 8503, 8504, 8505`).

This negative confirmatory result is preserved honestly without post-hoc rescue and feeds directly into the `C7` philosophical and architectural synthesis ([C7_PHILOSOPHICAL_BRIDGE_DOSSIER_v1.md](./C7_PHILOSOPHICAL_BRIDGE_DOSSIER_v1.md)).

---

## Frozen Provenance and Configuration

- Freeze manifest: [C5_SELF_WORLD_FREEZE_v1.json](./C5_SELF_WORLD_FREEZE_v1.json) (SHA-256 `d06fed208894d4925a88c20254b22cabf010d50a22c38217c41dc20246e16b0d`, `human_approved: true`, `precautionary_c5_gate_signed: true`).
- Protocol: [C5_SELF_WORLD_PROTOCOL_v1.md](./C5_SELF_WORLD_PROTOCOL_v1.md) (SHA-256 `5a2c22775b6d6b653e2179f2f7229c721cb133883fb6a6e15480dfb3084065c3`).
- Git commit at execution: `b7e7cae834f8d811e8858fc0399cb3fb18964a4f`.
- Coupled substrate: `W1RNN(4)` (`984` cog bits) + `EvalNet(9 -> 4 -> 1)` (`360` eval bits) + `SelfGateNet(3 -> 2 -> 1)` (`168` self bits) + `21`-bit `R_maint` = `1,533` logical bits (`4,599` vulnerable physical traces split into Bank 0 `2,298` and Bank 1 `2,301`; zero protected weights).
- Assay physics: `72` epochs x `96` ticks (`48`-tick sub-epochs), `B_BASE = 450`, `B_BOOST = 420`, `R_BANK = 10`, `E_THRESH = 0.45`, Wave 1 = `12` epochs at `1.32x` (`t1 in [12, 19]`), calm gap `10..15` epochs, Wave 2 = `8` epochs at `1.72x`.
- Compute wall time: engineering (`8400..8407`, `W1_CAP_GRID = (2, 3)`) `1,097.79 s`; confirmatory (`8500..8531`, 32 seeds x 6 arms, `OMP_NUM_THREADS=1`) `1,946.05 s` (cumulative single-thread training time `13,181.23 s`, median `395.31 s` per seed).

---

## Engineering Calibration (`8400..8407`)

Artifact: [c5_self_world_results_v1/engineering/summary.json](./c5_self_world_results_v1/engineering/summary.json) (SHA-256 `a96616a04a970a266386d4f68e91d5037fa2aea190b213da5147015a1340ab9c`).

| `w1_cap` | Median `c5_self_world` LQ | Median `memoryless_n4` LQ | Margin (`mn4 - c5`) | Median `I6` Shift | Engineering `seeds_pass_all` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `2` (selected) | `1.0259` | `1.1607` | `+0.1349` | `+0.7860` | `3 / 8` |
| `3` | `1.1755` | `1.1607` | `-0.0147` | `+0.5028` | `0 / 8` |

---

## Confirmatory Results (`8500..8531`, `w1_cap = 2`, 32 Untouched Seeds)

Artifact: [c5_self_world_results_v1/confirmatory/summary.json](./c5_self_world_results_v1/confirmatory/summary.json).

### 6-Arm Two-Wave Performance Table

| Arm | Median LQ Brier | Mean LQ Brier | Median `meta_loss` | Median Tokens at Wave 2 | Median `cog_intact` | Median `self_intact` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `c5_self_world` | `1.1802` | `1.1592` | `0.6736` | `2.0` | `0.7764` | `0.7738` |
| `memoryless_n4` | `1.1883` | `1.1499` | `0.6765` | `2.0` | `0.8069` | `0.8006` |
| `s_lesion` | `1.1883` | `1.1499` | `0.6765` | `2.0` | `0.8069` | `0.8006` |
| `world_history_episodic` | `1.1941` | `1.1722` | `0.6947` | `0.0` | `0.7302` | `0.7113` |
| `fixed_cooldown_timer` | `1.1527` | `1.1522` | `0.6877` | `5.0` | `0.7769` | `0.7619` |
| `s_inverted` | `1.1127` | `1.0915` | `0.6822` | `4.0` | `0.8105` | `0.8006` |

### Per-Criterion Confirmatory Counts (Required: `23 / 32`)

| Criterion | Seeds Passing | Key Metric / Interpretation |
| --- | ---: | --- |
| `I6_prior_self_state_swap` | `28 / 32` | Median `I6` shift `+0.8003`, `max |dBrier_s_lesion| = 0.000000` ($p = 9.65 \times 10^{-6}$) |
| `C5_conserves_reserve_in_w1` | `9 / 32` | Premature recovery-latching reduced `c5` `tokens_at_w2` median to `2.0` (matching `memoryless_n4`) |
| `C5_beats_world_history_episodic` | `19 / 32` | World-only episodic monitor burned all tokens early (`tokens_at_w2 = 0.0`) |
| `C5_beats_fixed_cooldown_timer` | `14 / 32` | Fixed timer inadvertently conserved `5.0` tokens until Wave 2 |
| `C5_beats_s_inverted` | `11 / 32` | `s_inverted` accidentally conserved `4.0` tokens in Wave 1 by inverting `p_go` after premature arming |
| `C5_beats_memoryless_n4` | `5 / 32` | Exact tie on `23 / 32` seeds due to premature Wave-1 arming |
| `C5_beats_s_lesion` | `5 / 32` | Matches `memoryless_n4` |
| `c5_pass_all_count` (`7 / 7`) | `0 / 32` | Frozen verdict: `NEGATIVE_C5_FAILED` |

### Independent Audit and Replay (`24 / 24` Exact)

Artifact: [c5_self_world_results_v1/confirmatory/audit_replay.json](./c5_self_world_results_v1/confirmatory/audit_replay.json).

- Audited seeds: `8500, 8507, 8515, 8531` (24 JSONL files across all 6 arms).
- Trace audit: `24 / 24` matched normalized SHA-256 and exact LQ / end Brier / meta-loss recomputation within `1e-12`.
- Fresh-instance replay without retraining: `24 / 24` arm evaluations reproduced identical `trace_sha256` and exact floating-point metrics from saved `acquired_<seed>.npz`.

---

## Scientific Interpretation: The Closed-Loop Self-Action / Efference-Copy Obstruction

Gate H5-A exposes a genuinely informative boundary between **open-loop temporal self-representation** (`I6` passed `28 / 32`, `+0.8003` shift) and **closed-loop temporal self-world control** (`0 / 32`):

1. When a self-maintaining organism deploys a boost action (`B_BOOST`), its *own* action temporarily restores substrate amplitude and lowers its internal stress sensor `e_t`.
2. Without an explicit **internal forward model / efference copy** subtracting the expected sensory consequence of its own boost from `e_t` (so it can distinguish "my boost temporarily relieved stress during an ongoing storm" from "the external world storm actually ended"), a compact `2`-unit leaky integrator mistakes post-boost telemetry dips for exogenous recovery and transitions prematurely to Wave-2 commitment.
3. Consequently, **C5 temporal self/world organization remains UNCERTIFIED** at the current program frontier, establishing an exact, non-trivial target (self-action efference copy separating endogenous relief from exogenous recovery) for any future `C5 v2` work.
