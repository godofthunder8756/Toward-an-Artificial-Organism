# SUB-A1 Phase A protocol v2: 21-bit vulnerable delta + round-robin clock (Gate H2 v2)

2026-12-08. Additive successor to [SUB-A1 Phase A protocol v1](SUB_A1_PHASE_A_PROTOCOL_v1.md)
on **fresh disjoint seeds** (`6000..6007` engineering, `6100..6131` confirmatory),
motivated by the exact mechanistic split in
[SUB-A1 Phase A results v1](SUB_A1_PHASE_A_RESULTS_v1.md). Historical v1 files,
hashes, and the frozen v1 verdict (`NEGATIVE_ROW2_N1_MAINTENANCE_USE_FAILED`)
remain unchanged.

## 1. Exact change from v1

Gate H2 v1 proved that task-only STE development reliably acquired the **21-bit
vulnerable sign-coded performing delta circuit** (`fixed` + learned vulnerable
delta hit `0.9336` at H, `+0.1149` above `no_write`), while ONLY the 43-bit
discrete `top-B` allocation score head stalled (`0.7168`). Phase A v2 removes
that un-needed 43-bit score head and uses a **content-blind uniform round-robin
write clock** (`B = 80` per tick over all `831 = 3 * (256 + 21)` physical
destinations), keeping **100% of the performing repair-value weights (`W_d1`:
18 bits -> 9 ternary weights; `w_d2`: 3 binary bits; `63` vulnerable traces =
`7.58%` of storage)** learned by task BCE alone, strictly binarized to `+/- 4.0`,
vulnerable, and self-writable.

## 2. Regime, envelope, and go/no-go table

* Regime: `cell = s2_d4_e8`, `H = 1448`, `B = 80`, `M = 4.0`, `|delta| <= 0.05`.
* Engineering (`6000..6007`, 8 seeds): pick ONE of `cell_a` (`mu=128, tl=256, lr=0.05`)
  or `cell_b` (`mu=256, tl=128, lr=0.05`) by lowest mean `PRESSURE` final BCE
  at `H = 1448`.
* Confirmatory (`6100..6131`, 32 seeds; `9` arms: `immortal`, `no_write`, `sham`,
  `pressure`, `r_intercept`, `sham_int_yoked`, `t_int_yoked`, `uniform_clock`,
  `ext_bistable`; requiring `>= 23 / 32` seeds, exact two-sided binomial
  reference `0.02006`), plus independent tick-level JSONL audit and fresh-instance
  replay on `4` seeds (`36` traces + `36` arm replays).

| # | Condition (first matching row decides) | Outcome and disposition |
| --- | --- | --- |
| 0 | Any of G1-G4 ([validity gate v2](SUB_A1_PHASE_A_VALIDITY_GATE_v2.json)) fails | **INVALID.** No hypothesis inference |
| 1 | Acquisition `>= 0.90` AND `pressure` whole-horizon `>= 0.80` in `< 23/32` | **NEGATIVE** competence |
| 2 | `pressure - no_write > 0.05` whole-horizon in `< 23/32` | **NEGATIVE** ACO N1 active persistence |
| 3 | `sham_int_yoked - r_intercept > 0.05` last-quarter in `< 23/32` | **NEGATIVE** O1/O2 vulnerable self-maintenance cascade |
| 4 | All rows 0-3 pass | **POSITIVE.** Certifies acquired N1 + O1/O2 vulnerable neural self-maintenance and satisfies the O-axis prerequisite for Gate H3 (`ACO-Bridge`) |

## 3. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | O-axis O1/O2 -> ACO N1 prerequisite: acquired vulnerable neural self-maintenance via the minimal 21-bit delta circuit |
| 2 | Does pure task-BCE STE acquire a 21-bit vulnerable sign-coded delta circuit under a content-blind round-robin clock passing competence (`>= 0.80`), N1 (`> 0.05`), and yoked R-cascade (`> 0.05`) in `>= 23/32` seeds? |
| 3 | Any valid run hitting rows 1-3 of the go/no-go table |
| 4 | `no_write`, `uniform_clock`, `ext_bistable`, `immortal`, and `sham_int_yoked` vs `r_intercept` |
| 5 | Gate H2 v1 showed learned 21-bit delta + `fixed` hit `0.9336` at H while the 43-bit score head stalled (`0.7168`) |
| 6 | Satisfies the O-axis N1 + O1/O2 prerequisite for Gate H3 (`ACO-Bridge`: `N1 + N2 + N3 + N5`) |
| 7 | Keeps O-axis vulnerable neural Q-LEARN unestablished and blocks `ACO-Bridge` |
| 8 | Small 21-bit vulnerable delta circuit (`831` traces), CPU-only STE + exact replay + JSONL audit |
| 9 | Substrate competence and causal O1/O2 / N1 prerequisite |
| 10 | Task-trained acquired vulnerable self-maintenance under a content-blind write clock; zero dependence-priority, C4/C5, or consciousness claims |
| 11 | C0/C1 (N1) prerequisite only; C4/C5/C6 remain unadmitted |
| 12 | O1/O2 vulnerable performing delta weights; arithmetic, `[-4, +4]` clamp, 3-replica readout, and round-robin clock are supplied |
| 13 | Tests directly whether dropping the broken discrete top-B score head unlocks reliable Q-LEARN acquisition of vulnerable neural self-maintenance |
