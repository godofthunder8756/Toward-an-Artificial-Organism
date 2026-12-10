# Gate H2 v2 results: SUB-A1 Phase A 21-bit vulnerable delta + round-robin clock

2026-12-08. **FROZEN GATE VERDICT: `NEGATIVE_ROW3_CASCADE_FAILED` (`32 / 32`
Competence, `32 / 32` ACO Property N1 Active Persistence, `14 / 32` Row 3 yoked
cascade `> 0.05` at `H = 1448`; `26 / 32` strictly `> 0`, two-sided binomial
$p = 0.00054$).**

All four validity gates (`G1-G4`), all `36 / 36` raw JSONL trace audits, and all
`36 / 36` fresh-instance arm replays passed identically without retraining.
Dropping the 43-bit discrete top-B score head from Gate H2 v1 raised N1
maintenance-use success from **`8 / 32` to `32 / 32` (`100%`)**, achieving
median whole-horizon accuracy `0.9859` and at-horizon accuracy `0.9668`
(`+0.3027` above `no_write` `0.6641`).

The frozen `H = 1448` verdict is preserved unchanged. Mechanistic inspection
shows why Row 3 hit `14 / 32` at `H = 1448`: pure task-BCE STE spontaneously
discovered a **fault-tolerant dense 3-unit majority ensemble** (`eff_W` voting
positively across all three hidden units) that withstands `33%` R-bit decay
through `t = 1448` (`r_intact = 0.667`) before collapsing catastrophically at
`H = 2896` (exploratory zero-retraining check on saved checkpoints `6100..6103`:
`SIy - IR` jumps to `+0.195, +0.141, +0.322, +0.103`).

## Provenance

* Protocol, validity gate, and code:
  [SUB_A1_PHASE_A_PROTOCOL_v2.md](SUB_A1_PHASE_A_PROTOCOL_v2.md),
  [SUB_A1_PHASE_A_VALIDITY_GATE_v2.json](SUB_A1_PHASE_A_VALIDITY_GATE_v2.json),
  [sub_a1_phase_a_v2/](sub_a1_phase_a_v2/), frozen in
  [SUB_A1_PHASE_A_FREEZE_v2.json](SUB_A1_PHASE_A_FREEZE_v2.json) (`SHA-256`:
  `974e494e9e8b1545f2d9e9a4679a948ad2254278e2cf56dc5e453728d66e9460`).
* Fresh disjoint seeds: engineering `6000..6007` (`8`), confirmatory
  `6100..6131` (`32`).
* Raw outputs, `.npz` checkpoints (no pickle), and JSONL traces:
  [sub_a1_phase_a_results_v2/](sub_a1_phase_a_results_v2/).
* Independent trace audit & replay (`seeds 6100, 6107, 6115, 6131`):
  `passed: true`, `audited_jsonl_traces: 36`,
  `replayed_arms_without_retraining: 36`.
* Compute: CPU only, `8` workers, `1` PyTorch thread/worker; engineering
  `272.61 s` wall; confirmatory `529.18 s` wall; audit & replay `80.60 s` wall.
  Physical energy and memory traffic unmeasured.

## Engineering selection (`seeds 6000..6007`, by `PRESSURE` final BCE only)

| Cell | Mean `PRESSURE` final BCE | Mean whole acc | Mean at-H acc | Decision |
| --- | ---: | ---: | ---: | --- |
| `cell_a_mu128_tl256_lr005` | 0.248874 | 0.9610 | 0.9204 | not selected |
| **`cell_b_mu256_tl128_lr005`** | **0.234387** | **0.9677** | **0.9302** | **SELECTED** |

## Confirmatory results (`seeds 6100..6131`, `cell_b_mu256_tl128_lr005`, `H = 1448`)

### Validity gates and ordered go/no-go table (`required >= 23 / 32`)

| Row / Gate | Criterion | Observed | Status |
| --- | --- | --- | --- |
| G1 Pressure | `median(no_write at H) < 0.90` | `0.6641` (`0 / 32` `SEED_NO_PRESSURE`) | **PASS** |
| G2 External repair | `median(ext_bistable recovery) >= 0.75` | `1.0000` | **PASS** |
| G3 Immortal ceiling | `min(immortal) >= 0.99`, `0` attempts/writes | `1.0000`, `0` attempts/writes (`32/32`) | **PASS** |
| G4 Boundary & audit | `+/- 4.0`, deletion `0 -> 0`, `36/36` traces & replays | All passed | **PASS** |
| **Row 1 Competence** | `acq >= 0.90` AND `pressure whole >= 0.80` | **32 / 32** (median `0.9859`, pre-dev `0.8852`) | **PASS** |
| **Row 2 ACO N1 Active Persistence** | `pressure - no_write > 0.05` whole-horizon | **32 / 32** (median **`+0.1106`**; at-H `+0.3027`) | **PASS** |
| **Row 3 O1/O2 Yoked Cascade** | `sham_int_yoked - r_intercept > 0.05` last-quarter | **14 / 32** (median `+0.0352`, mean `+0.0609`; `26/32 > 0`, $p = 0.00054$; at-H median **`+0.0566`**, `17/32 > 0.05`, `27/32 > 0`) | **FAIL (DECIDES)** |

### All 9 arms (32-seed medians on confirmatory seeds `6100..6131`)

| Arm | At-H acc | Whole acc | Last-Q acc | `r_intact` | `A` | Role |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `immortal` | 1.0000 | 1.0000 | 1.0000 | 1.000 | +0.0000 | G3 ceiling |
| `sham` | 1.0000 | 1.0000 | 1.0000 | 1.000 | +0.0000 | No-fault candidate baseline |
| `no_write` | 0.6641 | 0.8757 | 0.7205 | 0.667 | +0.0000 | G1 pressure negative control |
| **`pressure`** | **0.9668** | **0.9859** | **0.9714** | **0.952** | +0.0002 | **Learned 21-bit vulnerable delta + round-robin clock** |
| `uniform_clock` | 0.9668 | 0.9860 | 0.9704 | 0.952 | -0.0004 | Same learned delta + uniform random clock |
| `sham_int_yoked` | 0.9590 | 0.9822 | 0.9639 | 0.952 | -0.0055 | Non-runaway yoked cascade control |
| `t_int_yoked` | 0.9590 | 0.9826 | 0.9647 | 0.952 | +0.0421 | Bank-specificity diagnostic |
| `r_intercept` | 0.8984 | 0.9706 | 0.9173 | 0.667 | -1.0000 | R-write ablation (R decays to `0.667`) |
| `ext_bistable` | 1.0000 | 1.0000 | 1.0000 | 0.667 | -1.0000 | G2 matched external positive control |

## Mechanistic diagnosis: learned fault-tolerant ensemble delays R-collapse past `H = 1448`

Inspecting the saved `+/- 4.0`-binarized 21-bit weights (`W_d1`, `w_d2`) reveals
that task-BCE STE did NOT learn the fragile sparse `I_3` witness (`3` nonzero
weights), but instead discovered a **dense, fault-tolerant 3-unit ensemble**
(e.g., `seed 6100`: `eff_W = [[1,1,0],[1,1,1],[1,1,1]]`, total positive weight
`[2, 3, 3]` across the 3 hidden units). Because `r_intercept` only reduces
`r_intact` to `0.667` by `t = 1448`, 2 of 3 hidden units continue voting
correctly into the last quarter (`t = 1086..1448`), delaying catastrophic
R-collapse until `t = 1448..2896`.

**Exploratory horizon diagnostic (saved checkpoints `6100..6103`, zero retraining,
evaluated to `H = 2896`; descriptive only, does NOT alter the frozen `H = 1448`
verdict):**

| Seed | `SIy - IR` lq @ `H = 1448` | `SIy - IR` lq @ `H = 2896` | `SIy` lq (`r`) @ `2896` | `IR` lq (`r`) @ `2896` | `NW` at `2896` |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 6100 | -0.001 | **+0.195** | 0.759 (0.71) | 0.563 (0.62) | 0.520 |
| 6101 | +0.013 | **+0.141** | 0.784 (0.81) | 0.643 (0.67) | 0.566 |
| 6102 | -0.001 | **+0.322** | 0.840 (0.90) | 0.518 (0.38) | 0.543 |
| 6103 | +0.047 | **+0.103** | 0.956 (1.00) | 0.853 (0.52) | 0.516 |

## Scope and next steps

* Established (confirmatory, `32/32`): task-only STE development reliably
  acquires a fully vulnerable 21-bit sign-coded performing delta circuit that
  passes Competence (`32/32`, `0.9859` whole) and **ACO property N1 Active
  Persistence (`32/32`, `+0.1106` over `no_write`)**, with significant positive
  yoked R-cascade (`26/32 > 0`, $p = 0.00054$; `14/32 > 0.05` at `H = 1448`
  because the learned ensemble is fault-tolerant until `H ~ 2896`).
* Next prospective steps (require separate human approval):
  1. Optional Gate H2 v2.1 (`H = 2896` confirmatory horizon on fresh seeds
     `6200..6231`) to certify `>= 23 / 32` Row 3 yoked R-cascade `> 0.05`.
  2. Gate H3 ([ACO_BRIDGE_PROTOCOL_v1.md](ACO_BRIDGE_PROTOCOL_v1.md)): couple
     the certified `W1` N2 representation (`30/32`) and certified 21-bit
     vulnerable N1 repair circuit (`32/32`) at long horizon (`H = 2896`) to
     test **N1 + N2 + N3 + N5 (full O3 cognitive organizational closure)**.
