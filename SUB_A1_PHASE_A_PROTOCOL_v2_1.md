# SUB-A1 Phase A protocol v2.1: H = 2896 yoked cascade check (Gate H2 v2.1)

2026-12-08. Additive horizon addendum to
[SUB-A1 Phase A protocol v2](SUB_A1_PHASE_A_PROTOCOL_v2.md) on **fresh disjoint
confirmatory seeds `6200..6231` (`32` seeds)**, using the exact unchanged
engineering-selected training configuration (`cell_b_mu256_tl128_lr005`:
`meta_updates = 256, traj_length = 128, lr = 0.05, B = 80`) and frozen 21-bit
vulnerable performing delta circuit from [sub_a1_phase_a_v2/](sub_a1_phase_a_v2/).
Historical v2 files, hashes, and the frozen `H = 1448` verdict remain unchanged.

## 1. Exact change from v2

* Evaluation horizon changes from `H = 1448` to **`H = 2896`** (`2x` horizon),
  motivated by the mechanistic discovery in
  [SUB-A1 Phase A results v2](SUB_A1_PHASE_A_RESULTS_v2.md) that task-BCE STE
  spontaneously acquires a fault-tolerant dense 3-unit majority ensemble whose
  R-interception collapse unfolds between `t = 1448` and `t = 2896`.
* All validity gates (`G1-G4`), all ordered go/no-go rows (`Row 1` competence
  `>= 0.80` whole-horizon, `Row 2` N1 `pressure - no_write > 0.05` whole-horizon,
  `Row 3` O1/O2 yoked cascade `sham_int_yoked - r_intercept > 0.05` last-quarter,
  each in `>= 23 / 32` seeds), `9` arms, and `36 / 36` independent JSONL trace
  audit + fresh-instance replay remain identical to v2.

## 2. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | O-axis O1/O2 + ACO N1 confirmatory closure on the learned 21-bit vulnerable delta circuit |
| 2 | At `H = 2896` on fresh seeds `6200..6231`, does the 21-bit vulnerable delta circuit pass Row 1 (`>= 0.80`), Row 2 N1 (`> 0.05`), and Row 3 yoked R-cascade (`> 0.05`) in `>= 23 / 32` seeds? |
| 3 | Fewer than `23 / 32` seeds passing any of Rows 1-3, or any G1-G4 / replay / audit failure |
| 4 | `no_write`, `uniform_clock`, `ext_bistable`, `immortal`, and `sham_int_yoked` vs `r_intercept` |
| 5 | Gate H2 v2 passed Row 1 (`32/32`) and Row 2 N1 (`32/32`), while the learned fault-tolerant 3-unit ensemble delayed R-collapse past `H = 1448` |
| 6 | Certifies full O1/O2 vulnerable self-maintenance cascade (`>= 23/32`) alongside N1 (`32/32`) |
| 7 | Records that even at `H = 2896` the learned 21-bit circuit fails to sustain a `> 0.05` yoked cascade in `>= 23/32` seeds |
| 8 | Existing frozen 21-bit vulnerable delta code (`sub_a1_phase_a_v2/`) evaluated at `H = 2896` + exact audit/replay |
| 9 | Causal O1/O2 and ACO N1 prerequisite |
| 10 | Task-trained acquired vulnerable self-maintenance under a content-blind write clock; zero dependence-priority, C4/C5, or consciousness claims |
| 11 | C0/C1 (N1) prerequisite only |
| 12 | O1/O2 vulnerable performing delta weights; arithmetic, `[-4, +4]` clamp, 3-replica readout, and round-robin clock supplied |
| 13 | Tests directly whether the H2 v2 fault-tolerant ensemble exhibits a replicated `> 0.05` causal R-collapse cascade at `H = 2896` |
