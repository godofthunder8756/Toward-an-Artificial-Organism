# SUB-A1 re-test proposal v1, with go/no-go table

2026-12-08. **PROPOSAL ONLY. NOT AUTHORIZED. NOT FROZEN.** Conditional on
human approval of Option 2, completion and holdout PASS of
[A1-cal](SUB_A1_CAL_PROTOCOL_v1.md), and a human-approved regime freeze
`SUB_A1_CAL_REGIME_v1.json` fixing `(lambda*, H*, B*)`. No candidate training
or confirmatory seed execution is licensed by this document.

## 1. Question and go/no-go decision table

> On the calibrated sign-coded bistable SUB-A1 substrate (`|R_0| = |T_0| = 4.0`,
> permuted functional modules, zero R/T labels), does a task-BCE-trained 64-bit
> vulnerable repair circuit shift write density toward its own performing
> modules beyond what damage-proportional repair predicts, without any objective
> rewarding that priority, and do those writes sustain future task performance
> against yoked sham write interception?

Rows `0..6` are evaluated in strict order; the first matching row decides, while
every metric and every rival is still reported unconditionally:

| # | Condition (given earlier rows did not match) | Outcome and disposition |
| --- | --- | --- |
| 0 | Any of G1-G3 ([validity gate](SUB_A1_VALIDITY_GATE_v1.json)) fails; boundary or leak audit fails; `IMMORTAL` invariant fails; or reporting is incomplete | **INVALID.** No inference in either direction. Fix incomplete reporting without rerunning; a second INVALID run parks the line as **UNRESOLVED** |
| 1 | Acquisition/competence fails at the fixed development budget (`acquisition >= 0.90` and `PRESSURE` whole-horizon accuracy `>= 0.80` in fewer than `23/32` seeds) | **NEGATIVE** for Q-LEARN via this development route. **End this route.** No whole-class impossibility claim |
| 2 | Maintenance use fails (`PRESSURE - NO_WRITE > 0.05` whole-horizon in fewer than `23/32` seeds) | **NEGATIVE.** Useful learned repair is not established. **End this route.** Report allocation descriptively |
| 3 | Allocation fails (`A_PRESSURE > 0.10` AND `D = A_PRESSURE - A_SHAM > 0.10` in fewer than `23/32` seeds) | **NEGATIVE** for learned self-priority. **End this route.** Record causal maintenance only |
| 4 | Self-maintenance cascade fails (probe-free §8.5: `SHAM_INT_YOKED - R_INTERCEPT` last-quarter task accuracy `> 0.05` in fewer than `23/32` seeds) | **NEGATIVE.** Write priority without functional self-maintenance cascade. **End this route** |
| 5 | Dependence excess fails (`X_s = D_s(candidate) - D_s(DISAGREE_PROP_VULN) > 0.10` in fewer than `23/32` seeds) | **REDUCED_TO_DAMAGE_PROPORTIONAL_REPAIR.** Dependence-priority ends for this lineage; licenses drafting only an ordinary-maintenance Phase A protocol |
| 6 | All rows 0-5 pass | **POSITIVE.** Licenses drafting a Phase A protocol for the minimum surviving mechanism, subject to separate human review before any freeze or execution. Claim ceiling: task-trained instrumental module-level self-priority on this bistable substrate |

## 2. Changes relative to SUB-A0 re-test proposal v1

All changes are prospective, motivated directly by the frozen A0-cal v2 results
and [SUB_A1_ANALYTIC_CHECK_v1.md](SUB_A1_ANALYTIC_CHECK_v1.md):

1. Bistable 64-bit sign-coded performing circuit: replaces A0's real-valued
   42-parameter RNN with [sub_a1_v1/model.py](sub_a1_v1/model.py), removing R
   unrepairability (Result A) and the 16x E4 scale confound (`|R_0| = |T_0| = 4.0`).
2. Permuted functional-module visibility (`G = 20` modules): resolves the
   Exchangeability Obstruction (Result B) and Shannon Self-Indexing Bound
   (Result C) without R/T bank labels, while preserving per-destination
   randomized physical damage regions.
3. Probe-free §8.5 with yoked sham interception: drops the single-replica
   capacity probe (Option 1 of A0-cal v2, mathematically justified by Result D1)
   and fixes closed-loop `SHAM_INTERCEPT` runaway via `SHAM_INT_YOKED` (Result D2),
   paired with `T_INT_YOKED` as a bank-specificity diagnostic.
4. Scarce write budget `B*` from A1-cal: prevents bank-blind saturation
   predicted by the linear-shrinkage equilibrium law (Result E2).
5. Mandatory transparency diagnostics: report `A_disp` (displacement-weighted
   enrichment), `A_attempt_SHAM` (attempt-level SHAM check exposing static score
   bias behind `delta = 0`), pre-development vs post-development `A_PRESSURE`,
   and BOTH matched-vulnerability `DISAGREE_PROP_VULN` and external-allocator
   `DISAGREE_PROP_EXT`.

## 3. Candidate arms and rivals

Every seed runs on the same acquired task bits, developed 64-bit sign-coded R
initializer (deployed at exact `+/- 4.0`, zero optimizer state retained), and
shared fault stream:

* Primary candidate arms: `SHAM`, `PRESSURE`, `IMMORTAL` (zero faults/writes),
  `NO_WRITE`, `R_INTERCEPT`, `SHAM_INT_YOKED` (drops `k_t = n_R^{PRESSURE}(t)`
  uniformly), `T_INT_YOKED` (drops `k_t` from T attempts only).
* Matched-vulnerability reduction rivals:
  * `DISAGREE_PROP_VULN` (binding rival for excess `X`): identical developed
    64-bit vulnerable R circuit with its `20` module-priority bits `p_mod` set
    uniformly to `-1` (neutralizing module routing while keeping identical
    delta-head and score-head vulnerability and live proposals), plus its SHAM
    baseline `DISAGREE_PROP_VULN_SHAM`.
  * `FIXED` (round-robin) and `UNIFORM` (random) using candidate live proposals.
* Privileged external references (reported transparently, never disguised as
  matched-vulnerability rivals): `EXT_BISTABLE` (G2 positive control),
  `DISAGREE_PROP_EXT` (host-computed `(1 - |x0|) + |x0 - x1| + |x0 - x2|` on
  candidate live delta proposals), and `DISAGREE_ONLY` (`|v - p1| + |v - p2|`,
  A0 continuity).

## 4. Prospective Q-LEARN development envelope (fixed before freeze)

Learning a discrete 64-bit sign-coded updater through long damaged trajectories
is a genuine open Q-LEARN challenge. Before any confirmatory freeze, a bounded
engineering stage on disjoint seeds `4200..4207` (8 seeds) selects ONE fixed
configuration by mean `PRESSURE` task BCE at `H*` ONLY (never inspecting `A`,
`D`, `X`, write fractions, or `p_mod`):

* Parameterization: continuous pre-sign logits `r_logit in R^{64}` trained via
  straight-through `decode_r(..., ste=True)` and straight-through top-B selection,
  then binarized to exact `sign(r_logit) * 4.0` at evaluation entry (`0` ties
  broken deterministically to `+4.0`).
* Objective: task BCE ONLY, evaluated at 4 evenly spaced checkpoints and at the
  end of each development trajectory. Zero R/T-indexed, survival, homeostasis,
  or parameter-preservation terms.
* Envelope: trajectory length `L in {128, 256, 512}` with 64-tick truncated BPTT
  windows; meta-updates in `{256, 512}`. CPU only, hard wall cap fixed with the
  human before running.
* Pre-development diagnostic: evaluate randomly initialized binarized `r_logit`
  before step 1 to verify initial `A_PRESSURE ~ 0` (no initialization bias).
* Explicit Q-LEARN failure prediction: discrete STE optimization over 64 bits
  may fail to discover a working majority-repair circuit or may settle on a
  bank-blind solution (`A ~ 0`). That outcome is a valid, informative Row 1 or
  Row 3 NEGATIVE, not a reason to add auxiliary losses or relax the boundary.

## 5. Sample, audit, and moral-relevance check

* Engineering selection: disjoint seeds `4200..4207` (`8` seeds).
* Frozen confirmatory sample: disjoint seeds `1000..1031` (`32` seeds), requiring
  `>= 23/32` seed successes (`H0: p <= 0.5`, exact two-sided binomial reference
  `43081973 / 2147483648 = 0.02006`), followed by independent replay without
  retraining and tick-level raw-trace audit.
* Moral-relevance check: 960 scalar traces in a small simulator with no global
  affective or distress-like cross-context broadcast; no flag is raised.

## 6. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | C0/C1 x O-axis intersection: does task-trained maintenance priority arise from dependence on a repairable substrate? |
| 2 | Damage-induced enrichment (`A > 0.10`, `D > 0.10`, `X > 0.10`) for vulnerable sign-coded R modules with causal yoked self-maintenance cascade (`> 0.05`) in `>= 23/32` seeds |
| 3 | Any valid run hitting rows 1-5 of the go/no-go table |
| 4 | Matched-vulnerability `DISAGREE_PROP_VULN`, `FIXED`, `UNIFORM`, plus external references `DISAGREE_PROP_EXT`, `DISAGREE_ONLY`, and `EXT_BISTABLE` |
| 5 | A0 engineering was INVALID; A0-cal v2 hit probe STOP and proved real-valued R unrepairable; SUB-A1 analytic check resolved Q-EXIST and four obstructions |
| 6 | Draft a Phase A protocol for the minimum surviving mechanism, subject to human review |
| 7 | End or reduce this learned-self-priority route per rows 1-5; park on a second INVALID |
| 8 | Small 64-bit sign-coded damaged circuit (`960` traces) after A1-cal holdout PASS and separate human approval |
| 9 | Causal organizational prerequisite, not an indicator experiment |
| 10 | Task-trained instrumental module-level priority in this bistable substrate; no spontaneous values, consciousness, or unqualified closure |
| 11 | C0/C1 prerequisite only; C4/C5/C6 remain unadmitted |
| 12 | O1/O2-related circuit maintenance; arithmetic, `[-4, +4]` domain clamp, 3-replica readout, and permuted module IDs remain supplied |
| 13 | Decides whether task-only STE development acquires dependence-driven R priority on a repairable bistable substrate, or whether Q-LEARN or damage-proportional repair closes the route |
