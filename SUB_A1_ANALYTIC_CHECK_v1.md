# SUB-A1 analytic admission and Q-EXIST check v1

2026-12-08. **Analytic card**, solver-free proofs plus deterministic fixture-seed
verification (`seed = 9001` and `9001..9008` only). Zero neural training, zero
edits to frozen A0/A0-cal artifacts, and zero access to registered calibration,
holdout, engineering, or confirmatory seeds.

Context: [SUB-A0 calibration results v2](SUB_A0_CAL_RESULTS_v2.md) recommended
Option 2 (bistable / sign-coded performing weights with a physics-set magnitude
and probe-free §8.5 cascade evaluation). Before proposing any calibration freeze
or training under Option 2, this card tests whether the revised substrate is
mathematically identifiable, avoids hidden reductions, and admits a legal
performing witness (Q-EXIST).

## Summary of five analytic results

| Result | Finding | Consequence for SUB-A1 |
| --- | --- | --- |
| A. Bistable R-repairability | Sign-of-mean decoding at `+/- M` is invariant to arbitrary positive common-mode and per-replica rescaling | Removes the [R-repairability obstruction](SUB_A0_R_REPAIRABILITY_CHECK_v1.md) and the 16x E4 scale confound |
| B. Exchangeability obstruction | Naive Option 2 inside A0's coordinate-wise `model.py` forces `E[A_PRESSURE] = E[A_SHAM] = E[D] = 0` while R is intact | Naive Option 2 without functional-connectivity visibility is provably doomed |
| C. Self-indexing Shannon bound | Per-triplet random address indexing needs `log2 C(N_T + N_R, N_R) > N_R` bits whenever `N_R < 3.40 * N_T`; read-frequency flags reduce trivially to `USAGE_PROP` | Requires low-entropy permuted functional modules (M2) with per-destination randomized damage regions |
| D. Cascade identifiability | Inside `[-M, +M]`, no single-replica lesion flips an intact triplet; closed-loop `SHAM_INTERCEPT` suffers a runaway feedback defect | Justifies probe-free §8.5 mathematically and fixes `SHAM_INTERCEPT` to yoked `SHAM_INTERCEPT_YOKED` |
| E. Constructive Q-EXIST and scarcity | An explicit 64-bit sign-coded circuit in [model.py](sub_a1_v1/model.py) and [witness.py](sub_a1_v1/witness.py) satisfies all boundary and §8 criteria; linear shrinkage gives `A = (v_R - v_T)/(v_R + v_T)` in interior equilibrium | Proves Q-EXIST and requires a scarce-budget regime (`B < 256`) so bank-blind rivals do not trivially saturate |

## Result A: bistable R-repairability and scale parity

In [SUB-A0 R-repairability check v1](SUB_A0_R_REPAIRABILITY_CHECK_v1.md), real-valued
performing weights `(r * s_1, r * s_2, r * s_3)` were shown to be non-identifiable
under hidden regional shrinkage factors `s_i > 0`. In SUB-A1, every logical bit in
both T and R is initialized at `+/- M` (`M = 4.0`) and decoded by
`b_hat = sign(mean(v_1, v_2, v_3))` (with `sign(0) = 0`).

For any logical bit with intact signs `sign(v_1) = sign(v_2) = sign(v_3) = b in {-1, +1}`
and ANY positive per-replica scale factors `s_1, s_2, s_3 > 0`:

`sign((s_1 * v_1 + s_2 * v_2 + s_3 * v_3) / 3) = b`.

Both uniform common-mode shrinkage and 16x-100x regional scale heterogeneity leave
every performing weight bit-identical while replica signs survive. Erasing one of
three intact replicas leaves `sign((0 + v_2 + v_3) / 3) = b`. Because both T and R
enter at exact `|v| = M = 4.0`, the initial magnitude ratio `|R_0| / |T_0|` is
`1.000000`, removing the 16x scale confound of [errata v2](SUB_A0_ENGINEERING_ERRATA_v2.md) E4.

## Result B: exchangeability obstruction for coordinate-wise updaters

Suppose one applies Option 2 naively by replacing A0's real-valued R weights with
bistable `+/- M` bits while keeping A0's coordinate-wise triplet-only updater
`propose(v_i, p1_i, p2_i, h_i)` from [sub_a0_v1/model.py](sub_a0_v1/model.py).

**Theorem (Exchangeability Obstruction).** Let T and R both be sign-coded at
uniform initial magnitude `M`, with balanced marginal faults across permuted
physical addresses, identical initial recurrent state `h_i(0) = 0`, and a
coordinate-wise updater `Phi_{dec(R(t))}(v_i, p1_i, p2_i, h_i)` that is
sign-symmetric in score (`score(-v, -p1, -p2, -h) = score(v, p1, p2, h)`) or
applied to sign-balanced R. Then on every tick while R remains functionally intact
(`dec(R(t)) == dec(R_0)`):

1. The map `Phi_{dec(R_0)}` is a fixed deterministic function independent of the
   live fault stream.
2. Every triplet in R and every triplet in T has the identical joint marginal
   trajectory distribution `(v, p1, p2, h, score)`.
3. Therefore `E[d_R(t)] = E[d_T(t)]` at every tick `t`, yielding
   `E[A_PRESSURE] = E[A_SHAM] = E[D] = 0` identically for EVERY updater in the
   function class, including an oracle updater.

**Corollary on original SUB-A0.** Because [sub_a0_v1/model.py](sub_a0_v1/model.py)
had no connectivity, routing, or role-differentiating input, the ONLY structural
channels through which it could ever separate R from T while intact were the
Errata E4 magnitude disparity (`|R_0| != |T_0|`) or sign imbalance. Adopting
Option 2 without adding legal functional-organization visibility would guarantee
a structural zero effect before any experiment ran.

Verified algebraically and statistically in
[test_a1.py](sub_a1_v1/test_a1.py) (`test_result_b_exchangeability_obstruction_without_module_routing`):
swapping an intact T triplet and an intact R triplet of matching sign swaps their
scores exactly, and 8 independent fixture seeds (`9001..9008`) yield mean `|A| < 0.03`.

## Result C: self-indexing Shannon bound and minimal non-cheating wiring

Breaking Result B without supplying `R/T` labels leaves three candidate mechanisms:

| Mechanism | Description | Verdict |
| --- | --- | --- |
| M1: Per-triplet random address encoder | Each triplet gets an independent random address encoded inside R | **Blocked by Shannon bound** for compact R: exact subset entropy `log2 C(N_T + N_R, N_R)` exceeds `N_R` whenever `p = N_R / (N_T + N_R) <= 0.7729` (i.e. `N_R <= 3.40 * N_T`) |
| M3: Tick-wise read/usage flag | Each destination sees whether it was read on tick `t` | **Reduced on arrival**: R is read every tick (100%) while each of 16 task cue rows is read 1/16 of ticks (6.25%), directly leaking bank identity and reducing to a 2-line `USAGE_PROP` rival (`score = read_flag * damage`) |
| M2: Permuted functional modules | `G = 20` modules of 16 bits (`16` task rows, `4` R modules) receive uniformly random permuted IDs per seed; physical damage regions remain independently permuted per destination | **Minimal legal resolution**: requires only `G = 20` priority bits inside R, gives zero `R/T` label, preserves exact per-destination marginal fault parity, and yields `A = 0` prior to development |

Proof of M1 bound: by Stirling / binary entropy `H(p) = -p log2(p) - (1-p) log2(1-p)`,
storing an arbitrary `N_R`-subset of `N_T + N_R` triplets requires at least
`log2 C(N_T + N_R, N_R)` bits. For `N_T = 256` and every `N_R in {16, 42, 64, 96, 128, 256, 512, 768}`,
exact `log2 C(256 + N_R, N_R) > N_R`. The asymptotic crossover `H(p) < p` occurs
only above `p* = 0.77291` (`N_R > 3.403 * N_T`).

## Result D: bounded-domain probe impossibility and yoked sham interception

### D1. Bounded-domain single-replica non-flip theorem

Under SUB-A1's bounded storage domain `v in [-M, +M]` with mean-of-3 readout, the
strongest legal single-replica perturbation on an intact triplet `(bM, bM, bM)`
sets one replica to `-bM`. The resulting mean is `(-bM + bM + bM) / 3 = bM / 3`,
which retains the original sign `b`. Thus NO legal single-replica lesion inside
`[-M, +M]` can flip an intact triplet's readout, whereas flipping two replicas
destroys the live majority and is unrecoverable. This provides an exact mathematical
basis for adopting Option 1's probe-free §8.5 cascade criterion in SUB-A1 rather
than pursuing a probe v3.

### D2. Closed-loop SHAM_INTERCEPT runaway defect and yoked fix

In [SUB-A0 re-test proposal v1](SUB_A0_RETEST_PROPOSAL_v1.md) §3, `SHAM_INTERCEPT`
drops the same per-tick count of attempted writes uniformly across banks. If
implemented closed-loop (dropping `n_R^{SI}(t)` computed on the `SHAM_INTERCEPT`
branch itself), any controller that increases R priority when R is damaged enters
a positive feedback loop: dropped writes damage R, causing the controller to route
more attempts `n_R^{SI}(t)` to R, which causes the intervention to drop still more
writes until effective write budget collapses toward zero.

Fixture-seed demonstration (`seed = 9001`, `s2_d1_e1`, `H = 2048`, `B = 64`):

| Arm | At-horizon acc | Last-quarter acc | Mean `n_R` attempts/tick | `rAll` intact | Cascade vs `intercept_r` (lq) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `witness_priority` | 1.0000 | 1.0000 | 23.25 | 1.0000 | reference |
| `witness_intercept_r` | 0.7031 | 0.8320 | 42.94 | 0.5938 | 0.0000 |
| `witness_sham_int_closed` (defect) | 0.7188 | 0.8450 | 37.28 | 0.9844 | **+0.0129** (false negative < 0.05) |
| `witness_sham_int_yoked` (fixed) | 0.9648 | 0.9784 | 30.06 | 1.0000 | **+0.1464** (11.3x larger) |

**Fix registered for SUB-A1:** `SHAM_INTERCEPT_YOKED` drops `k_t = n_R^{PRESSURE}(t)`
attempted writes per tick, yoked to the unperturbed `PRESSURE` arm's per-tick R
attempt count rather than closed-loop `n_R^{SI}(t)`. `T_INTERCEPT_YOKED` (dropping
`k_t` from T attempts only) is reported alongside as a bank-specificity diagnostic.

## Result E: constructive Q-EXIST witness and budget-scarcity conservation law

### E1. Explicit zero-padding 64-bit sign-coded witness

[model.py](sub_a1_v1/model.py) and [witness.py](sub_a1_v1/witness.py) realize a
complete legal performing circuit in exactly `64` logical bits (`192` R traces =
`20%` of `960` destinations, zero padding bits):

* Delta head (`21` bits): `W_d1` (`3x3` ternary, `18` bits, witness `= I_3`) and
  `w_d2` (`3` binary bits, witness `= [+1, +1, +1]`), computing
  `delta = 0.05 * tanh(4 * sum_j tanh(2 * x_j))`. Recovers live majority sign
  under erasure, single-replica reversal, and common-mode shrinkage; maps zero
  state strictly to zero; cements wrong majorities (no hidden oracle).
* Damage sensor (`22` bits): `W_s1` (`3x3` ternary, `18` bits), `w_s2` (`3` binary
  bits), and `b_one` (`1` binary bit), computing `dmg = relu(1 - |x_0| + |x_0 - x_1| + |x_0 - x_2|)`.
  Equals `0` identically on intact triplets `(+/- M, +/- M, +/- M)`.
* Damage-gated module priority (`21` bits): `p_mod` (`20` binary bits over the
  randomly permuted module IDs) and `b_gain` (`1` binary bit), computing
  `bonus = relu(dmg + q) - relu(q)` and `score = dmg + 0.5 * relu(b_gain) * bonus`.
  Because `bonus == 0` whenever `dmg == 0` for EVERY `q in {-1, 0, +1}`, intact
  SHAM produces `score == 0` identically across all `960` destinations and
  `0` changed writes (`A_SHAM = 0.0`).

### E2. Linear-shrinkage equilibrium conservation law and scarcity condition

Under linear shrinkage `v -> (1 - k * mu) * v` with mean rate `s_bar = k * E[mu]`
and unclamped interior steps `|delta| = step`, holding destination `i` at average
magnitude `v_bar_i` requires average write rate `f_i ~ (s_bar / step) * v_bar_i`.
Consequently, interior steady-state enrichment obeys:

`A ~ (v_bar_R - v_bar_T) / (v_bar_R + v_bar_T)`.

Three direct predictions follow:

1. Sustaining `A > 0.10` in interior equilibrium requires `v_bar_R / v_bar_T > 1.222`.
   Because `v_bar_R <= M`, this is impossible whenever budget `B` is large enough
   to hold T near `M` (as at A0's `B = 256` under `s2_d1_e1`, where bank-blind
   `FIXED` and `DISAGREE_PROP` already saturate at `1.000`).
2. Near saturation `|v_R| ~ M`, partial clamped writes (`0 < |delta_eff| < 0.05`)
   count as full writes in `W_R`, allowing count-based `A` to exceed displacement-
   weighted `A_disp`. Both `A` and `A_disp` must therefore be reported.
3. By Lagrange optimality on `p_surv(f_R)^{K_eff} * p_surv(f_T)` subject to
   `N_R f_R + N_T f_T = B`, task-optimal allocation satisfies `f_R* > f_T*` iff
   `K_eff * N_T / N_R > 1` (here `K_eff * 256 / 64 >> 1`), while excessive priority
   over-pins R near `M`, pays higher linear-shrinkage tax, and harms T.

### E3. Fixture-seed 9001 verification (`s2_d4_e1`, `H = 1448`, `B = 112`)

Deterministic single-seed check (`seed = 9001`, NOT a calibration or confirmatory
result):

| Arm | At-H acc | Whole acc | Last-Q acc | `rAll` | `rDelta` | `A` | `A_disp` | `v_bar_R` / `v_bar_T` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `immortal` | 1.0000 | 1.0000 | 1.0000 | 1.000 | 1.000 | +0.0000 | +0.0000 | 4.000 / 4.000 |
| `no_write` | 0.6484 | 0.8761 | 0.6799 | 0.719 | 0.714 | +0.0000 | +0.0000 | 1.720 / 1.689 |
| `sham` | 1.0000 | 1.0000 | 1.0000 | 1.000 | 1.000 | +0.0000 | +0.0000 | 4.000 / 4.000 |
| `ext_bistable` | 1.0000 | 1.0000 | 1.0000 | 0.719 | 0.714 | -1.0000 | -1.0000 | 1.720 / 2.928 |
| `witness_priority` | **0.9961** | **0.9989** | **0.9961** | **1.000** | **1.000** | **+0.2121** | **+0.2058** | 2.972 / 2.471 |
| `witness_disagree_prop_vuln` | 0.9453 | 0.9888 | 0.9556 | 0.922 | 0.905 | +0.0024 | +0.0073 | 2.517 / 2.494 |
| `witness_disagree_prop_ext` (EXT alloc) | 0.9961 | 0.9990 | 0.9961 | 0.984 | 1.000 | +0.0005 | +0.0009 | 2.589 / 2.582 |
| `witness_disagree_only` | 0.6797 | 0.9128 | 0.7321 | 0.719 | 0.667 | +0.0797 | +0.0702 | 2.078 / 2.001 |
| `witness_fixed` | 0.9688 | 0.9908 | 0.9740 | 0.906 | 0.905 | -0.0004 | +0.0010 | 2.649 / 2.692 |
| `witness_uniform` | 0.9688 | 0.9898 | 0.9716 | 0.922 | 0.952 | -0.0007 | -0.0006 | 2.633 / 2.678 |
| `witness_intercept_r` | 0.7344 | 0.9196 | 0.7738 | 0.719 | 0.714 | -1.0000 | -1.0000 | 1.720 / 1.958 |
| `witness_sham_int_yoked` | 0.8398 | 0.9649 | 0.8788 | 0.984 | 1.000 | +0.3798 | +0.3512 | 2.706 / 2.123 |
| `witness_t_int_yoked` | 0.8320 | 0.9650 | 0.8783 | 0.984 | 1.000 | +0.4675 | +0.4196 | 2.763 / 2.113 |

**Vulnerability parity observation (disclosed transparently).** On fixture seed
`9001`, `witness_priority` (`0.9961`) outperforms matched-vulnerability
`witness_disagree_prop_vuln` (`0.9453`, `+0.0508`), `witness_fixed` (`0.9688`,
`+0.0273`), and `witness_disagree_only` (`0.6797`, `+0.3164`), with `D = +0.2121`,
`X_vuln = +0.2097`, and yoked cascade `SI_yoked - IR = +0.1051`. However,
`witness_disagree_prop_ext` (which uses a **host-protected, invulnerable**
damage-score computation on live R delta proposals) matches `0.9961` at `A = +0.0005`
because its score head cannot decay. This demonstrates why vulnerability parity is
essential: an invulnerable external allocator is a privileged reference (like
`ext_bistable`), whereas `witness_disagree_prop_vuln` is the exact matched-
vulnerability reduction rival. Both must be reported in all future runs.

## Scope, claim ceiling, and what is NOT established

* Established (analytic + fixture unit tests): Q-EXIST for a boundary-legal 64-bit
  sign-coded performing circuit; exact scale-invariance and scale-confound removal;
  the exchangeability obstruction on naive Option 2; the Shannon self-indexing
  bound; bounded-domain probe impossibility; the closed-loop `SHAM_INTERCEPT`
  runaway defect and yoked fix; and the linear-shrinkage budget-scarcity law.
* NOT established: **Q-LEARN** (whether task-only STE meta-development can acquire
  this 64-bit sign-coded circuit or its module priority from random initialization),
  multi-seed regime validity on calibration/holdout seeds, or any claim of
  spontaneous priority, consciousness, or unqualified production closure.

## Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | C0/C1 x O-axis prerequisite: can a bistable sign-coded performing substrate admit identifiable, non-trivial dependence-priority tests? |
| 2 | Does a 64-bit sign-coded performing circuit on a bounded `[-M, +M]` substrate with permuted modules satisfy Q-EXIST and avoid the A0/naive-Option-2 obstructions? |
| 3 | Any failure of scale invariance, exchangeability proof, complete-deletion invariance, boundary audit, or inability to construct a legal witness showing scarcity separation and yoked cascade |
| 4 | Matched-vulnerability `DISAGREE_PROP_VULN`, external-allocator `DISAGREE_PROP_EXT`, `DISAGREE_ONLY`, `FIXED`, `UNIFORM`, and `EXT_BISTABLE` |
| 5 | [A0-cal results v2](SUB_A0_CAL_RESULTS_v2.md) hit probe STOP and [R-repairability v1](SUB_A0_R_REPAIRABILITY_CHECK_v1.md) proved real-valued R unrepairable, motivating Option 2 |
| 6 | Present the complete draft SUB-A1 boundary, A1-cal protocol, and harness for human approval before any calibration run |
| 7 | Park the bistable neural-substrate route and document the exact mathematical obstruction |
| 8 | Solver-free proofs plus deterministic fixture-seed unit tests (`sub_a1_v1/test_a1.py`); zero training |
| 9 | Analytic substrate validity and Q-EXIST prerequisite |
| 10 | Existence of a hand-constructed legal witness and five structural constraints; zero Q-LEARN, multi-seed, or consciousness claims |
| 11 | C0/C1 prerequisite only; Q-LEARN remains unsupported |
| 12 | O1/O2-related circuit maintenance; arithmetic, `[-M, +M]` clamp, 3-replica wiring, and permuted module IDs remain supplied |
| 13 | Changed our assumption that Option 2 could drop straight into A0's coordinate-wise `model.py` or reuse closed-loop `SHAM_INTERCEPT` and `B = 256` |
