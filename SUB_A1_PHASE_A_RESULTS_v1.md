# Gate H2 results: SUB-A1 Phase A ordinary vulnerable self-maintenance v1

2026-12-08. **FROZEN GATE VERDICT: `NEGATIVE_ROW2_N1_MAINTENANCE_USE_FAILED`.**
First fully **VALID** confirmatory run in the SUB-A/A0/A1 lineage (all four
validity gates G1-G4 passed, `0 / 32` `SEED_NO_PRESSURE`, `48 / 48` raw JSONL
traces independently audited, `48 / 48` arm fresh-instance replays exact without
retraining).

Per [SUB_A1_PHASE_A_PROTOCOL_v1.md](SUB_A1_PHASE_A_PROTOCOL_v1.md) §3, this ends
the 64-bit joint delta-plus-score STE route. However, the 12-arm rival table
reveals a sharp mechanistic separation: task-only STE development **reliably
acquired the 21-bit vulnerable performing delta circuit** (`fixed` round-robin
using the candidate's own learned vulnerable delta reached `0.9336` median at H
and `0.9706` whole-horizon, `+0.1149` above `no_write`; `disagree_prop_ext`
reached `0.9922` at H), while **only the 43-bit straight-through `top-B`
allocation score head failed to acquire reliably** (`0.7168` median at H, worse
than uniform random).

## Provenance

* Boundary, protocol, validity gate, and code:
  [SUB_A1_SUBSTRATE_BOUNDARY_v1.md](SUB_A1_SUBSTRATE_BOUNDARY_v1.md),
  [SUB_A1_PHASE_A_PROTOCOL_v1.md](SUB_A1_PHASE_A_PROTOCOL_v1.md),
  [SUB_A1_PHASE_A_VALIDITY_GATE_v1.json](SUB_A1_PHASE_A_VALIDITY_GATE_v1.json),
  [sub_a1_v1/](sub_a1_v1/), and [sub_a1_phase_a_v1/](sub_a1_phase_a_v1/), frozen
  in [SUB_A1_PHASE_A_FREEZE_v1.json](SUB_A1_PHASE_A_FREEZE_v1.json) (`SHA-256`:
  `391d0ba8aa2b5c1712adcbf4c68a0a208fe77262a5611ffcf0954f73e2bf123d`).
* Regime: holdout-replicated `s2_d4_e8`, `H = 1448`, `B = 80`, `M = 4.0`,
  `|delta| <= 0.05`.
* Raw outputs, `.npz` checkpoints (no pickle), and JSONL traces:
  [sub_a1_phase_a_results_v1/](sub_a1_phase_a_results_v1/) (`engineering/`,
  `confirmatory/`, `audit_replay.json`).
* Independent trace audit & fresh-instance replay (`seeds 1000, 1007, 1015, 1031`):
  `passed: true`, `audited_jsonl_traces: 48`,
  `replayed_arms_without_retraining: 48`.
* Compute: CPU only, `8` workers, `1` PyTorch thread/worker; engineering
  (`16` fits, `4200..4207`) `288.54 s` wall; confirmatory (`32` seeds x `12`
  arms, `1000..1031`) `771.91 s` wall; audit & replay `87.01 s` wall. Physical
  energy and memory traffic unmeasured.

## Engineering selection (`seeds 4200..4207`, by `PRESSURE` final BCE only)

| Cell | Mean `PRESSURE` final BCE | Mean whole acc | Mean at-H acc | Decision |
| --- | ---: | ---: | ---: | --- |
| `cell_a_mu128_tl256_lr005` | 0.552275 | 0.8954 | 0.7158 | not selected |
| **`cell_b_mu256_tl128_lr002`** | **0.518056** | **0.8976** | **0.7329** | **SELECTED** |

## Confirmatory results (`seeds 1000..1031`, `cell_b_mu256_tl128_lr002`)

### Validity gates and ordered go/no-go table (`required >= 23 / 32`)

| Row / Gate | Criterion | Observed | Status |
| --- | --- | --- | --- |
| G1 Pressure | `median(no_write at H) < 0.90` | `0.6543` (`0 / 32` `SEED_NO_PRESSURE`) | **PASS** |
| G2 External repair | `median(ext_bistable recovery) >= 0.75` | `1.0000` | **PASS** |
| G3 Immortal ceiling | `min(immortal) >= 0.99`, `0` attempts/writes | `1.0000`, `0` attempts/writes (`32/32`) | **PASS** |
| G4 Boundary & audit | `+/- 4.0` deployment, deletion `0 -> 0`, replay & trace audit | `32/32` deletion, `48/48` traces & replays | **PASS** |
| Row 1 Competence | `acq >= 0.90` AND `pressure whole >= 0.80` | **32 / 32** (median `0.9006`, pre-dev `0.8384`) | **PASS** |
| **Row 2 N1 maintenance use** | `pressure - no_write > 0.05` whole-horizon | **8 / 32** (median `+0.0257`) | **FAIL (DECIDES)** |
| Row 3 O1/O2 yoked cascade | `sham_int_yoked - r_intercept > 0.05` last-quarter | **7 / 32** (median `+0.0126`, both Row 2 & 3: `5/32`) | FAIL |
| Descriptive allocation | `A_pressure` / `D` (not gated in Phase A) | median `-0.0725` / `-0.0725` (`A > 0.10`: `8/32`) | Confirms reduction |

### All 12 arms (32-seed medians on confirmatory seeds `1000..1031`)

| Arm | At-H acc | Whole acc | Last-Q acc | `r_intact` | `A` | Role / interpretation |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `immortal` | 1.0000 | 1.0000 | 1.0000 | 1.000 | +0.0000 | G3 ceiling |
| `sham` | 1.0000 | 1.0000 | 1.0000 | 1.000 | +0.0000 | No-fault candidate baseline |
| `no_write` | 0.6543 | 0.8557 | 0.6953 | 0.656 | +0.0000 | G1 pressure negative control |
| `pressure` | 0.7168 | 0.9006 | 0.7769 | 0.734 | -0.0725 | Candidate (learned delta + learned score) |
| `r_intercept` | 0.6797 | 0.8833 | 0.7461 | 0.656 | -1.0000 | Candidate R-write ablation |
| `sham_int_yoked` | 0.7188 | 0.8927 | 0.7689 | 0.727 | -0.0908 | Non-runaway yoked cascade control |
| `t_int_yoked` | 0.7148 | 0.8869 | 0.7696 | 0.734 | +0.0595 | Bank-specificity diagnostic |
| `disagree_prop_vuln` | 0.7227 | 0.9121 | 0.7824 | 0.719 | -0.0412 | Candidate with `p_mod` neutralized (`-4.0`) |
| **`fixed`** | **0.9336** | **0.9706** | **0.9473** | **0.945** | +0.0001 | **Round-robin + candidate learned vulnerable delta!** |
| **`uniform`** | **0.9336** | **0.9727** | **0.9457** | **0.938** | +0.0003 | **Uniform random + candidate learned vulnerable delta!** |
| **`disagree_prop_ext`** | **0.9922** | **0.9969** | **0.9928** | **0.984** | -0.0041 | **EXTERNAL dmg score + candidate learned vulnerable delta!** |
| `ext_bistable` | 1.0000 | 1.0000 | 1.0000 | 0.656 | -1.0000 | G2 matched external positive control |

## Mechanistic diagnosis: learned delta succeeded; learned top-B score head failed

The 12-arm comparison isolates the exact cause of the `8 / 32` Row 2 failure:

1. Task-only STE development reliably acquired the 21-bit vulnerable sign-coded
   performing delta head (`W_d1, w_d2`): when those exact learned, vulnerable,
   `+/- 4.0`-binarized delta weights are executed with a content-blind `fixed`
   round-robin schedule (or `uniform` random schedule), median retention jumps
   from `0.7168` to **`0.9336` at H** (`0.9706` whole-horizon, `+0.1149` above
   `no_write`, `r_intact = 0.945`)! With `disagree_prop_ext`, the same learned
   vulnerable delta weights reach **`0.9922` at H** (`r_intact = 0.984`).
2. Only the 43-bit discrete top-B score head failed to acquire reliably:
   noisy straight-through gradients through discrete top-B selection left `score`
   misaligned on `24/32` seeds, causing `pressure` to route writes worse than
   uniform random (`0.7168` vs `0.9336`). On the rare seeds where STE aligned
   both heads (`seed 1023`: `P_at = 0.988`, `P - NW = +0.105`, `SIy - IR = +0.202`;
   `seed 1006`: `P_at = 0.961`, `P - NW = +0.138`, `SIy - IR = +0.127`), the full
   64-bit circuit beat `fixed`.
3. Zero learned R-priority: median `A_pressure = -0.0725` (`A > 0.10` on
   only `8/32` seeds), confirming empirically that task-only learning does not
   discover dependence-driven R-priority on this symmetric bistable substrate.

## Honest disposition and exact path to unblock O-axis Q-LEARN (Gate H2 v2)

* The frozen verdict **`NEGATIVE_ROW2_N1_MAINTENANCE_USE_FAILED`** stands
  unchanged for the 64-bit joint delta-plus-score STE architecture.
* Prospective next step (requires separate human authorization, fresh seeds):
  drop the un-needed 43-bit learned score head (which Phase II, SUB-A1, SUB-A2,
  and this run all reduced to content-blind scheduling) and test a **pure
  21-bit vulnerable sign-coded performing delta circuit** (`63` R traces = `7.6%`
  of storage) clocked by a content-blind uniform round-robin write schedule
  (`B = 80`). Every performing repair-value coefficient remains 100% learned,
  binarized at `+/- 4.0`, vulnerable, and self-writable, directly resolving
  O-axis Q-LEARN for N1 + O1/O2 yoked cascade without broken top-B STE routing.
