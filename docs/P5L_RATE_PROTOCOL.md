# P5l: learned reliability prediction across an imposed repair

2026-12-01. Classification: engineering/discovery. Authorized by the PI's
continuing theorize/develop/test/measure mandate. Design, code and tests
must be committed before any full training or full evaluation-table build.
This study uses the same network family and a **new development process**:
direct proper-score prediction learning, not the A2C recipe confirmed in P5j.

## Admission Q1–Q13

| Q | Answer |
| --- | --- |
| 1 | Can learned prediction preserve useful evidence about a persistent machine parameter across a repair that resets its current condition? |
| 2 | Does an unchanged 70-unit GRU trained on ordinary binary outcomes beat the optimal post-repair-only predictor by using pre-repair evidence? |
| 3 | Failure of the fixed discovery gate below defeats this recipe's positive conclusion; control or evaluation-invalidity gives UNDETERMINED. |
| 4 | Ordinary joint sufficient-statistic filtering is optimal. Exact suffix-only Bayes is the strongest information-restricted rival; full-history Bayes is the ceiling. A trained repair-reset GRU supplies an optimization control, not the main baseline. |
| 5 | P5j confirms external-source accumulation; P5k certifies .00100037 Brier room across repair in this reduced machine. Neither demonstrates learned cross-repair reliability prediction. |
| 6 | Success motivates variable repair schedules and transfer to actual monitor evidence, before active maintenance. |
| 7 | Failure closes this fixed recipe at its budget. Inspect the optimization/control evidence before proposing another prospectively distinct study; do not extend this run or select a rescue on its seeds. |
| 8 | Existing GRU with direct Brier learning, sampled machine episodes, exhaustive finite evaluation. |
| 9 | Learned prediction competence, not organizational cognition or a lifetime self-model. |
| 10 | Useful pre-repair history in a supplied reduced machine under one imposed schedule. No transfer of A2C training, endogenous integrity monitor, all-lifetime estimate, unique rate circuit, architecture necessity, active control or consciousness claim. |
| 11 | A prerequisite for the proposed Layer 5 route; L4→L5 remains unsupported. |
| 12 | Supplied machine/monitor laws and repair schedule. The machine does not constitute or corrupt the GRU's own computation. No organizational closure is tested. |
| 13 | Success shows this neural predictor can learn the cross-repair information benefit certified in P5k. Failure limits this recipe; neither outcome identifies a necessary architecture or settles endogenous self-estimation. |

## Four questions and strongest reduction

Q-EXIST is certified analytically by P5k for a supplied posterior, not yet
by this learner. Q-LEARN uses sampled observations and binary outcomes.
Q-CAUSE erases pre-repair recurrent state; an additional legal-history
permutation tests association with useful historical evidence. Q-VALUE
compares expected Brier loss with exact suffix-only Bayes, not just a weak
trained network. Full-history joint Bayes remains the strongest explanation
and ceiling. No architectural necessity claim follows from success.

## Fixed world, observations and targets

Exactly P5k's selected reduced machine: fixed equal-prior rate H=.02 or.3,
wear w=0..4 initially0; b(w)=.004+(.2−.004)*w/4;
pc(w)=1−(1−b(w))**8. On an active trial observe answered/fired/unclear
with P(fired|w)=.5*(.8*pc(w)+.02*(1−pc(w))),
P(answered|w)=.5−P(fired|w), P(unclear|w)=.5.
Then age wear once with probability H, capped4.

Episode tokens: six active observations, one repair/downtime token, two
active observations. Repair resets wear0, preserves H, and has no monitor
emission or ageing. After the eighth active observation's ageing, sample
the next-trial binary conflict Y~Bernoulli(pc(current wear)). No extra
ageing, final monitor observation or hidden answer is inserted before Y.
The outcome is used in the final loss and never appears in network input.

Input uses the existing observation width, all unused entries zero:
indices0..2 one-hot monitor code on active tokens, index3 repair flag,
index4 token clock normalized by9, index5 observed active count since
repair normalized by6. Deterministic clocks and repair indicators are
identical across arms. No rate, wear, conflict flag, outcome, previous
reward, Bayes probability or posterior enters the input. There are no
agent actions affecting this world; repair is externally imposed.

Training targets are **sampled binary outcomes only**, never latent wear,
rate, pc(w), the conditional Bayes probability or its posterior. The known
simulation laws generate experience; their oracle predictions are reserved
for evaluation. No reward/action echo or protected historical copy is given
to the network.

## Fixed network and learning budget

Unchanged PlainAgent: 70-unit GRU, same observation width/eight-logit head,
34,449 allocated parameters. Forecast p=sigmoid(logit[A_REP1]−logit[A_REP0]).
Minimize mean final Brier loss (p−Y)**2 directly through all nine tokens.
No A2C, entropy loss, value loss, hidden-state supervision, intermediate
target or supplied conditional answer. The unused heads remain supplied
architecture and are identical across arms.

Arms CARRY and RESET_REPAIR have paired initialization and exactly paired
observation/outcome batches. RESET_REPAIR zeroes recurrent state immediately
before the repair token; CARRY carries it throughout the episode. Both
start each independent episode with zero state. No warm start.

Adam lr .001, batch128, 2,000 updates/arm, gradient clip .5, float32 network.
Eight discovery seeds7100–7107; no selection across versions, early stopping
or budget extension. CPU only, at most four spawned seed workers, one torch
thread each. Training stream SeedSequence([seed,712,0]); data and outcomes
are generated independently of predictions. Shared experience is mandatory.

## Exhaustive held-out evaluation

Evaluate all6,561 legal eight-observation histories with exact P5k masses
and conditional target probabilities q(h), converted to float64 for loss
aggregation. None of these q values is a training label. Record evaluation
table content and hash; table is a measurement instrument, not training
data. It is constructed once after design commit. Report numerical risk
decomposition and model-law agreement with P5k before interpreting training.

For each forecast p(h), expected Brier risk is
sum_h m(h)*(p(h)**2−2*p(h)*q(h)+q(h)). Check equivalently full-Bayes risk
plus sum_h m(h)*(p(h)−q(h))**2. All evaluated risks must be at least the
full-history Bayes risk, allowing only1e-12 numerical tolerance. Exact suffix
and full-history reference risks must match P5k to1e-12. No classification
accuracy primary: the common outcome could make it misleading.

Measurements: CARRY, independently trained RESET_REPAIR, and CARRY with its
state erased before the repair token. Record every seed's Brier risks,
Bayes regret, room recovered, trained reset regret, and erasure loss.

Also compute a descriptive in-support prefix permutation: within each fixed
suffix s, independently resample a prefix conditional on that suffix for
the prediction while retaining the original target. Its expected risk is
sum_s [sum_{h:s}m(h)*p(h)**2 −2*q(s)*sum_{h:s}m(h)*p(h)+m(s)*q(s)].
This preserves the legal history distribution but breaks predictive pairing
between prefix and target. Its excess loss equals twice the weighted
within-suffix covariance of p and q. This is descriptive, not a third gate.
Zero-state erasure can be out of distribution; do not interpret it alone
as a uniquely identified rate circuit.

## Prospective discovery rule and expectations

Validity: complete exact seed set; finite metrics; frozen configuration
and provenance; exhaustive reference/decomposition/lower-bound checks; the
trained RESET_REPAIR regret over exact suffix Bayes <=.001 in at least6/8
seeds. That tolerance is a coarse optimization check, approximately the
entire room; the main baseline remains the exact optimum.

Joint gate in at least6/8 seeds:

1. Exact suffix Bayes risk − CARRY risk >=.0001.
2. Erased CARRY risk − CARRY risk >=.0001.

Valid + joint gate => DISCOVERY_QUALIFIES. Valid but gate failure =>
NOT_DEMONSTRATED_AT_THIS_BUDGET. Invalid => UNDETERMINED. Partial completion
=> INCOMPLETE. No confirmation p values or layer credit from discovery.
The .0001 floor is about10% of P5k's certified available room. Report all
seeds, including failures, with no pooling into an eventual confirmation.

Subjective pre-data expectations: validity .85; joint gate .55; positive
prefix-permutation loss in >=6/8 .80. Unexpected outcomes remain findings.
No second lever inside this protocol. A further study needs its own design
and unused seeds under the continuing mandate.

## Tests, provenance and write-up

Before data test machine laws/timing, repair preserving rate/resetting wear,
absence of hidden inputs, reset invariance to prefixes, paired experience,
proper risk decomposition, Bayes lower bound, suffix/full references on
small fixtures, permutation identities and scorer decision labels. Full
schedule enumeration and training wait for the committed design.

Pin protocol, runner, tests, training engine and earlier imported modules.
Record loaded-module provenance, versions and clean tracked design commit.
Save raw metrics/curves, separate checkpoints and evaluation table with
hashes. Verify source contents against design commit and exact raw byte
hashes, checkpoint replay, score equality and byte-identical report replay.
Log wall time and all errors; disclose any interruption, restart, deviation
or repair. Earlier modules remain unchanged.

## Safety

Supplied simulated machine and finite episodes only. No operator, stop,
host or shutdown variables in world/return and no self-preservation or
shutdown-resistance objective. Operator control remains outside simulation.
