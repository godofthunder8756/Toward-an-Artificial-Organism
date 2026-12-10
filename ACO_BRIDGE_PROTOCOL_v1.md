# Gate H3 protocol: ACO-Bridge (coupled N1 + N2 + N3 + N5 / O3 closure)

2026-12-08. Card class: **confirmatory** (C0-C3 x O1-O3 intersection).
Implementation: [aco_bridge_v1/](aco_bridge_v1/).

Inputs (both confirmatory prerequisites passed):

* C-axis **N2** certified (`30 / 32` confirmatory):
  [W1 N2 learning results v2](W1_N2_LEARNING_RESULTS_v2.md) (4-unit ordinary
  GRU, beats factorized/memoryless/empirical rivals `32/32`, `3.41x` and
  `11.18x` selective two-way `I2` dissociation).
* O-axis **N1 + O1/O2 cascade** certified (`32 / 32` confirmatory at `H = 2896`):
  [SUB-A1 Phase A results v2.1](SUB_A1_PHASE_A_RESULTS_v2_1.md) (21-bit fully
  vulnerable sign-coded delta circuit, `+0.2402` N1, `+0.2485` yoked cascade).

## 1. Scientific question (the missing O3 / N5 constitutive cycle)

> When the `W1` multi-consumer latent cognitive system and its 21-bit vulnerable
> performing repair circuit share one bounded damageable substrate (`[-4.0, +4.0]`,
> 3-replica sign-coded traces, zero protected copies, long horizon `H = 2896`),
> can a single system jointly satisfy **N1** (active persistence), **N2**
> (multi-specialist consumption of `W1` joint predictive state), **N3**
> (endogenous regulation: `W1` content causally redirects maintenance budget/mode),
> and **N5** (full O3 cognitive organizational closure: intervening on `W1`
> content alters the maintaining organization `M`, which alters survival of
> future cognitive/maintenance machinery, which alters future `W1` content),
> while defeating fixed-schedule, content-decoupled, and one-way maintainer
> rivals?

## 2. Minimal coupled architecture (zero extraneous machinery)

1. Vulnerable cognitive-maintenance substrate (`T_cog`, `R_maint`):
   * Cognitive parameters (`T_cog`): all `128` scalar weights of `BridgeCogNet(4)`
     (`123` `W1-RNN` + `5` `head_reg`) encoded as `K = 6` signed bipolar
     bit-planes (`W_MAX = 4.0`, `768` logical cognitive bits = `2,304` traces).
   * Performing maintenance circuit (`R_maint`): `21`-bit vulnerable sign-coded
     delta circuit (`63` traces) maintaining BOTH `T_cog` and `R_maint` inside
     one shared `[-4.0, +4.0]` domain (`2,367` total traces).
   * Symmetric bank split: Bank 0 holds `384` `T_cog` + `10` `R_maint` bits
     (`1,182` traces); Bank 1 holds `384` `T_cog` + `11` `R_maint` bits
     (`1,185` traces), internally shuffled per seed.
2. Content-coupled hazard world (`W1-Hazard`, `E = 24` epochs x `96` ticks =
   `2,304` maintenance ticks):
   * Each epoch samples a fresh length-8 `W1` episode `(o_0..o_7)` with unseen
     terminal parity `z_e = XOR(X_7, Y_7) in {0, 1}`.
   * Using current live damaged `T_cog`, the agent computes `S_X`, `S_Y`,
     `S_XOR` (**N2**) and endogenous upkeep regulator `u_e = sigmoid(S_reg(h_7))`
     (**N3**), splitting total budget `B` between Bank 1 (`round(B * u_e)`) and
     Bank 0 (`B - round(B * u_e)`).
   * Over the `96` ticks of epoch `e`, Bank `z_e` receives a localized storm
     (`shrink = 0.0055`, `drift = 0.055`) while the calm bank receives
     `shrink = 0.0001`, `drift = 0.001`.
   * Engineering seeds `7000..7007` (`8` seeds) select ONE budget
     `B in {180, 195, 210}`; confirmatory seeds `7100..7131` (`32` seeds) run
     all `10` arms plus `40 / 40` epoch-JSONL audits and exact replays on 4
     audit seeds (`7100, 7107, 7115, 7131`).
3. Why this closes the full O3 / N5 cycle without cheating:
   * If `W1` content (`XOR`) is selectively flipped via an `I2-cov` state swap
     (`I3 / I5`), `S_reg` routes maintenance to the **wrong** bank -> the true
     threatened bank holding vulnerable `T_cog` / `R_maint` degrades ->
     degrading future `W1` predictive accuracy on subsequent epochs!
   * Neither `X` alone nor `Y` alone predicts the hazard bank (requires joint
     `XOR` from `W1`, preventing collapse to a 1-bit observation reflex!).

## 3. Selective interventions (`I1, I2, I3, I5`) and mandatory rivals

All four interventions must pass in `>= 23 / 32` disjoint confirmatory seeds
(exact two-sided binomial reference `0.02006`) with exact replay and JSONL
trace audit:

| Property | Selective intervention | Binding strong rival that must fail |
| --- | --- | --- |
| **N1** (`I1`) | Cut maintenance writes (`NO_WRITE`) | Pristine backup excluded by boundary; `PRESSURE - NO_WRITE > 0.05` |
| **N2** (`I2`) | Natural `W1` `I2-cov` and `I2-marg` swaps | Stream-isolated `factorized_rnn` and memoryless `current_only`; Bayes-relative off-target leakage `<= floor + 0.04` |
| **N3** (`I3`) | `I2-cov` swap on `W1` state while holding external inputs fixed | Content-decoupled fixed-schedule rival (`50/50` split) and observation-only reflex (`o_7 -> bank`); upkeep bank allocation must co-vary with swapped `XOR` content (`>= 0.15` shift) |
| **N5 / O3** (`I5`) | `I2-cov` swap at epoch `e` -> measure `M` bank reconfiguration -> measure downstream vulnerable machinery survival (`r_intact`, `cog_intact`) -> measure future `W1` accuracy at epoch `e + k` | Matched yoked/fixed maintainer (`R <- M` one-way dependency without content return edge) AND `r_intercept` vs `sham_int_yoked` at `H = 2896` (`> 0.05` cascade) |

## 4. Moral-relevance check and claim ceiling

* Moral-relevance check: `ACO-Bridge` uses a binary `W1` parity prediction to
  steer local bank upkeep without any persistent cross-context global damage or
  distress-like valence broadcast. A fresh moral-relevance review is mandatory
  BEFORE Gate H4 (`C4 / N4` internal evaluation) introduces any persistent
  self-integrity broadcast.
* Claim ceiling: passing Gate H3 establishes `N1 + N2 + N3 + N5` (full O3
  cognitive organizational closure) in a small coupled neural system. It does
  NOT establish `N4` (second-order dissociable evaluation, Gate H4), `C5`, `C6`,
  or `C7` phenomenal consciousness.

## 5. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | C0-C3 x O1-O3 intersection: full cognitive organizational closure (`N1 + N2 + N3 + N5`) |
| 2 | Can a coupled vulnerable `W1` + 21-bit repair system pass selective `I1, I2, I3, I5` interventions simultaneously against fixed, factorized, reactive, and one-way maintainer rivals? |
| 3 | Failure of any of `I1, I2, I3, I5` in `>= 23/32` seeds, or reproduction by a content-decoupled / fixed-schedule / observation-only rival |
| 4 | Fixed 50/50 schedule, observation-only reflex, stream-isolated factorized RNN, yoked one-way maintainer, and `no_write` |
| 5 | Gate H1 v1.1 certified `N2` (`30/32`) and Gate H2 v2 certified `N1` (`32/32`) + `H = 2896` R-cascade (`+0.10..+0.32`) |
| 6 | Proceed to Gate H4 (`C4 / N4` dissociable second-order internal evaluation + moral-relevance review) to complete the full `N1-N5` ACO target |
| 7 | Isolate which arrow (`N1`, `N2`, `N3`, or `N5`) broke before attempting C4/N4 |
| 8 | Small coupled CPU-only neural substrate (`W1-RNN` + 21-bit vulnerable delta circuit); awaits separate Gate H3 human freeze approval |
| 9 | Causal organizational cognition (O3 / N5 closure) |
| 10 | Bounded `N1+N2+N3+N5` closure under supplied write clock and arithmetic; zero N4, C5, C6, or consciousness claims |
| 11 | Integrates C0-C3 (`N1, N2, N3, N5`); C4 (`N4`), C5, C6 remain unadmitted |
| 12 | Targets full O3 closure; arithmetic, storage clamp, 3-replica readout, and clock switching primitive remain supplied |
| 13 | Tests whether cognitive content can causally direct maintenance of its own enabling future cognitive machinery beyond fixed/reactive control |
