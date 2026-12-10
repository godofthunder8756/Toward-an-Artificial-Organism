# Gate H2 v2.1 results: SUB-A1 Phase A H = 2896 confirmatory cascade

2026-12-08. **FROZEN GATE VERDICT:
`POSITIVE_ROW4_VULNERABLE_SELF_MAINTENANCE_ACQUIRED` (`32 / 32` confirmatory
seeds passed every validity gate and every hypothesis row simultaneously;
required `>= 23 / 32`, exact two-sided binomial $p = 4.66 \times 10^{-10}$).**

This certifies both **ACO property N1 (active persistence, `32 / 32`)** and
**O1/O2 vulnerable neural self-maintenance cascade (`32 / 32`, median yoked
cascade `+0.2485` last-quarter)** for a task-BCE-trained 21-bit fully
vulnerable sign-coded performing delta circuit (`|R_0| = |T_0| = 4.0`, zero
protected weights, zero optimizer state at deployment) on fresh untouched
confirmatory seeds `6200..6231`. Historical Gate H2 v1 and v2 files, hashes,
and frozen verdicts remain unchanged.

## Provenance

* Protocol and code:
  [SUB_A1_PHASE_A_PROTOCOL_v2_1.md](SUB_A1_PHASE_A_PROTOCOL_v2_1.md),
  [sub_a1_phase_a_v2_1/](sub_a1_phase_a_v2_1/), frozen in
  [SUB_A1_PHASE_A_FREEZE_v2_1.json](SUB_A1_PHASE_A_FREEZE_v2_1.json) (`SHA-256`:
  `86034df0cb1317860cd56e708041ede3a8c7704529b3a0dbf6aabb960e5f0fb5`) against
  unchanged [SUB_A1_PHASE_A_FREEZE_v2.json](SUB_A1_PHASE_A_FREEZE_v2.json).
* Fresh disjoint confirmatory seeds: `6200..6231` (`32` seeds), `H = 2896`,
  `cell = s2_d4_e8`, `B = 80`, `cell_b_mu256_tl128_lr005`.
* Raw outputs, `.npz` checkpoints (no pickle), and JSONL traces:
  [sub_a1_phase_a_results_v2_1/](sub_a1_phase_a_results_v2_1/).
* Independent tick-level JSONL audit & fresh-instance replay
  (`seeds 6200, 6207, 6215, 6231`): `passed: true`,
  `audited_jsonl_traces: 36`, `replayed_arms_without_retraining: 36`.
* Compute: CPU only, `8` workers, `1` PyTorch thread/worker; confirmatory
  `696.90 s` wall; audit & replay `87.41 s` wall. Physical energy and memory
  traffic unmeasured.

## Confirmatory results (`seeds 6200..6231`, `H = 2896`)

### Validity gates and ordered go/no-go table (`required >= 23 / 32`)

| Row / Gate | Criterion | Observed | Status |
| --- | --- | --- | --- |
| G1 Pressure | `median(no_write at H) < 0.90` | `0.4980` (`0 / 32` `SEED_NO_PRESSURE`) | **PASS** |
| G2 External repair | `median(ext_bistable recovery) >= 0.75` | `1.0000` | **PASS** |
| G3 Immortal ceiling | `min(immortal) >= 0.99`, `0` attempts/writes | `1.0000`, `0` attempts/writes (`32/32`) | **PASS** |
| G4 Boundary & audit | `+/- 4.0`, deletion `0 -> 0`, `36/36` traces & replays | All passed | **PASS** |
| **Row 1 Competence** | `acq >= 0.90` AND `pressure whole >= 0.80` | **32 / 32** (median `0.9335` whole, `0.8887` at H; pre-dev `0.7590`) | **PASS** |
| **Row 2 ACO N1 Active Persistence** | `pressure - no_write > 0.05` whole-horizon | **32 / 32** (median **`+0.2402`** whole; `+0.3906` at H) | **PASS** |
| **Row 3 O1/O2 Yoked Cascade** | `sham_int_yoked - r_intercept > 0.05` last-quarter | **32 / 32** (median **`+0.2485`**; T-yoked **`+0.2389`**) | **PASS** |
| **All rows simultaneous** | Rows 0-3 all pass | **32 / 32** ($p = 4.66 \times 10^{-10}$) | **POSITIVE** |

### All 9 arms (32-seed medians on confirmatory seeds `6200..6231`, `H = 2896`)

| Arm | At-H acc | Whole acc | Last-Q acc | `r_intact` | Role |
| --- | ---: | ---: | ---: | ---: | --- |
| `immortal` | 1.0000 | 1.0000 | 1.0000 | 1.000 | G3 ceiling |
| `sham` | 1.0000 | 1.0000 | 1.0000 | 1.000 | No-fault candidate baseline |
| `no_write` | 0.4980 | 0.6920 | 0.5173 | 0.524 | G1 pressure negative control (chance at H) |
| **`pressure`** | **0.8887** | **0.9335** | **0.8938** | **0.905** | **Learned 21-bit vulnerable delta + round-robin clock** |
| `uniform_clock` | 0.8652 | 0.9297 | 0.8796 | 0.905 | Same learned delta + uniform random clock |
| **`sham_int_yoked`** | **0.8535** | **0.9190** | **0.8729** | **0.857** | **Non-runaway yoked cascade control** |
| **`t_int_yoked`** | **0.8633** | **0.9187** | **0.8713** | **0.905** | **Bank-specificity diagnostic** |
| **`r_intercept`** | **0.5254** | **0.8189** | **0.5921** | **0.524** | **R-write ablation (`R` collapses to chance `0.524`)** |
| `ext_bistable` | 1.0000 | 1.0000 | 1.0000 | 0.524 | G2 matched external positive control |

## Scope and claim ceiling

* Established (confirmatory, `32/32`, `36/36` JSONL audits, `36/36` replays):
  pure task-BCE STE development reliably acquires a 21-bit fully vulnerable
  sign-coded performing delta circuit that sustains acquired skill (`N1`:
  `+0.2402` whole-horizon, `+0.3906` at H) and causally sustains its own
  vulnerable performing repair machinery (`O1/O2` yoked cascade `+0.2485`,
  `32/32`) under a content-blind round-robin write clock.
* NOT established: dependence-driven R-priority (previously reduced in SUB-A1
  and SUB-A2), endogenous content-driven regulation (`N3`), full O3 cognitive
  organizational closure (`N5`, tested next in Gate H3 `ACO-Bridge`),
  dissociable internal evaluation (`N4`, Gate H4), or consciousness (`C7`).
