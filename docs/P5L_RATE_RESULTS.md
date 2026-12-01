# P5l: learned predictive evidence survives an imposed repair

2026-12-01. Classification: engineering/discovery. Protocol, code and tests
committed at `e9155462` before the full evaluation table or any training.
Eight fresh discovery seeds 7100–7107. No restart, seed exclusion, changed
budget or post-data study-source change.

## Declared result

**DISCOVERY_QUALIFIES**, joint gate passed in 8/8. All validity checks pass.
Every CARRY predictor improves expected Brier loss over the **optimal**
complete-post-repair-history/clock predictor by more than .0001, and loses
more than .0001 when pre-repair recurrent state is erased.

This is learned persistent-parameter prediction in a supplied reduced
machine. It is a new direct Brier development process, not transfer of the
A2C recipe confirmed in P5j. No confirmation or new layer credit.

## Values

Medians across the eight independently trained seeds. Lower Brier is better;
all 6,561 histories scored with their generating probabilities.

| Quantity | Value |
| --- | --- |
| Full-history Bayes Brier | .111288555573 |
| Optimal post-repair-history Bayes Brier | .112288927180 |
| CARRY Brier | .111448271415 |
| Independently trained RESET_REPAIR Brier | .112366271774 |
| Improvement over optimal post-repair predictor | .000840655765 |
| Fraction of available predictive room recovered | .840343488 |
| CARRY Bayes regret | .000159715842 |
| RESET_REPAIR regret over its information optimum | .000077344594 |
| CARRY Brier after zero-state erasure at repair | .119576549225 |
| Erasure excess loss | .008117111989 |
| In-support prefix-permutation excess loss (descriptive) | .001870442393 |

Medians of seedwise differences need not equal differences of medians.
CARRY range .111362764122–.111583176624. Improvement over the optimal suffix
predictor ranges .000705750557–.000926163059, recovering 70.5–92.6% of room.
All eight reset controls meet their .001 regret tolerance, and all eight
prefix-permutation losses are positive. The tolerance is coarse relative to
room; the primary's exact optimal baseline prevents a weak control from
manufacturing success.

## What was found

A GRU can acquire useful evidence about a persistent machine parameter
from ordinary monitor observations and binary future outcomes, then retain
its predictive benefit across a repair that resets wear. The predictor
does not receive latent rate, wear or conditional probabilities as input or
training target. Known posterior values are evaluation instruments only.

This result goes beyond beating a clock or a poorly trained repair-reset
network: it beats the optimum for the entire observed suffix and shared
clocks. The main alternative remains ordinary learned sufficient statistics;
the supplied full-history Bayesian filter is still better.

State erasure is a severe distribution shift here. Its .0081 median loss is
much larger than the .00084 useful-history advantage over the optimal rival.
It must **not** be read as the value of the estimate or proof of a unique
rate circuit. The in-support prefix permutation independently breaks the
prefix/target relation while preserving the legal input distribution and
suffix. Its positive loss supports useful historical pairing without that
zero-state intervention. It is descriptive, not an extra discovery gate.

## Against expectations

Validity (.85 pre-data expectation) passed; joint gate (.55) passed 8/8;
positive prefix-permutation loss in >=6/8 (.80) occurred 8/8. The room is
small in absolute Brier units but acquisition recovered a substantial
fraction. The new proper-score learning rule succeeded at the fixed budget;
this does not explain why A2C's long-discount recipe failed in P5h.

## Reading and limits

Q-EXIST/LEARN: positive discovery evidence for learned cross-repair predictive
history in this network/world. Q-CAUSE: history reliance plus descriptive
conditional permutation; no uniquely identified internal variable.
Q-VALUE: bounded forecast advantage over an information-restricted optimum.
No architectural necessity or advantage over an equally informed exact
filter.

The predicted machine is supplied and does **not** constitute or damage the
GRU's own computation. Monitor emission rates are supplied, not the learned
Layer 4 monitor. Repair is imposed once at a fixed time. There is no learned
maintenance policy, active information gathering, lifetime self-model,
endogenous own-integrity estimate, Layer 4→5 arrow or consciousness claim.
One schedule, two hidden rates, short nine-token episodes, one architecture,
one new learning rule, eight discovery seeds. Confirmation, variable schedules
and transfer to actual acquired integrity-monitor evidence remain untested.

## Files, compute and verification

`lab/p5l_rate/discovery/`: raw.json, scores.json, REPORT.md, run.log,
evaluation.npz, 16 checkpoints, verification.json, table_replay.json and
checkpoint_replay.json. Full progress log: `lab/p5l_console.log`.

Verified source/checkpoint/table hashes; per-seed frozen configuration;
clean tracked design tree; every loaded project module against the design
commit; score equality and byte-identical report replay; no training errors.
Windows CRLF normalization applies only to git-blob comparison, not raw
byte-hash matching. All16 checkpoints and all 24 model metric groups replay
exactly. Independently computed float64 Brier, Bayes regret, decomposition
and conditional prefix-permutation risks agree within 1e-12.

Independent table replay uses original P5d laws and a factored per-class
algorithm, not the new table builder. It agrees across all 6,561 histories:
max mass error 1.73e-18, full-history probability error 3.33e-16 and suffix
probability error 1.67e-16. Both Bayes baselines reproduce P5k. Proper-loss
decomposition, probability/mass/coverage and Bayes lower-bound checks pass.
Eight new small-fixture tests and thirteen related prior-study tests pass.

CPU only, four spawned workers, one torch thread each. Sixteen networks
with 34,449 allocated parameters each, 2,000 updates ×128 sampled episodes
per arm =4,096,000 episode/outcome pairs,36,864,000 forward observation
tokens total. Final loss backpropagates through nine tokens; no intermediate
oracle labels. Collection/training/evaluation wall time 66.34s. Physical
energy, memory traffic, deployed latency and MACs unmeasured.

## Next steps

The more informative next bridge is actual acquired integrity-monitor
evidence, rather than another similar reduced-machine prediction study.
Use frozen P0d acquired-loop agents, validate historical input provenance,
and ask whether pre-repair monitor evidence predicts **their own future
memory errors** under persistent hidden susceptibility. Retain full-suffix,
clock/current-evidence and ordinary statistical-estimator rivals. Preserve
cue-content/ambiguity competence and the monitor's established role under
the changed wear process. Do not treat the P5k fixed-emission Bayes model
as an exact optimum for continuous neural monitor observations.

The separate prospective bridge design should choose history interventions
on the temporal consumer while replaying identical underlying agent
trajectories, avoiding lesions that change both evidence and target. Keep
all preselected historical agents, including nonlearners; no choosing the
best checkpoints after measuring transfer.

## Safety

Simulated machine/finite episodes only. No operator/host/stop/shutdown
variables or self-preservation objective. The repair resets simulated wear;
operator control stays outside simulation. Earlier modules unchanged.
