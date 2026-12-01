# P5k: persistent predictive room survives a repair reset

2026-12-01. Classification: analytic. Protocol, implementation and small
fixture tests committed at `04c0eaba` before full enumeration. No parameter
grid, selected schedule, restart or post-data code change.

## Declared result

**EXACT_PREDICTIVE_ROOM.** At the fixed six-before/two-after schedule,
pre-repair evidence improves prediction of the next conflict over an optimal
predictor given the complete post-repair history and all shared clocks.
The lower bound exceeds the prospective Brier threshold .0001.

This is a certificate in a supplied reduced machine. No learner was built
in this study, and no Layer 5 or maintenance-control claim is credited.

## Values

The exact expected Brier improvement is enclosed by the rigorous interval:

`[18453599010683917/18446744073709551616,
  18453599010690451/18446744073709551616]`.

Midpoint for readability: **.00100037160687817**. Width <3.6e-16.

| Quantity | Value (readable midpoint) |
| --- | --- |
| Full-history Bayes Brier error | .11128855557334144 |
| Optimal post-repair-only Brier error | .11228892718021961 |
| Improvement from pre-repair evidence | .00100037160687817 |
| Equal-rate control improvement | Exactly 0 |
| Histories covered per condition | 6,561 of 6,561 |

The improvement is about .89% of the rival's Brier error. The .0001 gate is
a declared design threshold, not a measure of consciousness or control
payoff. A positive result should not be mistaken for a large practical gain.

## What was found

Repair erases wear but does not erase the machine's fixed ageing rate.
Evidence about that persistent parameter changes future conflict risk even
after matching the whole post-repair observation suffix and clocks. This
defeats absorption by any predictor restricted to that suffix information,
not merely the restricted blind/hybrid maintenance rules of P5e.

The strongest witness has the same two-observation suffix but predicted
risks .21110 versus .34216 under different prefixes. It is rare (prefix-
suffix masses about .0001341 and .0000007765), so it is illustrative only.
The declared conclusion uses probability-weighted room over all histories,
not that selected maximum gap. All suffix-group masses and exact
probabilities are retained in raw data.

Ordinary joint Bayesian sufficient statistics explain the entire effect.
The exact equal-rate control has zero room after repair, as expected: the
pre-repair wear evidence is truly reset, leaving no persistent rate
difference. This guards against accidentally carrying wear through repair.

## Against expectations

Correctness checks (.98 prior), positive room (.95) and room >=.0001 (.65)
all passed. The fixed room is about ten times the threshold, but remains
small relative to irreducible binary prediction error. No larger horizon,
alternative schedule or observation model was tried after seeing it.

Before data, source review identified denominator explosion in a global
sum of posterior ratios. The committed protocol therefore uses exact
rational per-history calculations and rigorous outward dyadic rounding
for aggregate losses. This was a prospective design choice; there was no
failed full run or post-data rescue. Decisions use rational endpoints,
never float midpoints.

## Reading and limits

Q-EXIST: an exact posterior and predictive advantage exist at this schedule.
Q-LEARN and neural Q-CAUSE: untested. Q-VALUE: proper prediction score only.
No maintenance-return advantage is computed here. The rival has less
historical information by definition; this is an information-value result,
not architectural necessity or superiority to an equally informed filter.

The model uses P5e's selected rates, graded wear and fixed monitor emission
probabilities. It is not actual GRU corruption or the endogenous Layer 4
monitor. Repair is imposed once; no policy learns maintenance or chooses
information. The certificate covers the declared short schedule, not the
100-trial lifetime, randomized repair times, continuous rates or real agents.
No selfhood or phenomenal inference follows.

## Files and verification

`lab/p5k_room/exact/`: raw.json, scores.json, REPORT.md, verification.json
and independent_replay.json. Console log: `lab/p5k_console.log`.
Exact rational history weights/posteriors, 64-bit dyadic enclosures, all
likelihood/transition/repair laws, mass partition, suffix calibration,
per-history proper-loss identity, probability bounds and coverage checks
pass for the alternative and full equal-rate control.

Source hashes, clean tracked design tree, source contents against the design
commit, deterministic score equality and byte-identical report replay
verified. Eight small-fixture tests pass, including agreement with P5d's
selected transition/emission laws and independent exact small-schedule
room inside the enclosure. An independent factored floating-point replay
is a numerical cross-check, not the rigorous certificate itself.

No neural training, optimizer or Monte Carlo sampling. Full alternative
plus null enumeration wall time 5.8645s. Physical energy, traffic, latency
of a deployed estimator and MACs unmeasured. Earlier code unchanged.

## Next steps

Design a learned prediction study using observations and ordinary binary
conflict outcomes from this machine. Keep latent wear/rate and Bayes
posteriors out of its inputs and training targets. A proper score is needed;
classification accuracy could reward always predicting the common event.
Use the exact post-repair Bayes predictor as a strong baseline and the
full-history predictor as a ceiling. Score all finite histories with their
correct probabilities to avoid hiding a .001 effect in evaluation noise.

Compare preserved state to both a separately trained repair-reset network
and an intervention erasing pre-repair state. Supply current clocks and
repair indicators equally. Matching or approaching a sufficient-statistic
filter is success for acquisition; it is not evidence for a special self
construct. Active maintenance and actual-monitor transfer remain later,
separate tests.

## Safety

Simulated reduced machine only; no operator/stop/host/shutdown variables or
self-preservation objective. Repair resets simulated wear only. Operator
control remains outside the model and all targets.
