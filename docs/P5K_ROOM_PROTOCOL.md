# P5k: exact room for persistent reliability evidence across repair

2026-12-01. Classification: analytic. Authorized by the PI's continuing
research-loop instruction. This is a reduced-machine identifiability
certificate, not neural learning, maintenance control or a Layer 5 claim.
Commit this protocol, implementation and tests before full enumeration.

## Admission Q1–Q13

| Q | Answer |
| --- | --- |
| 1 | Can evidence about a persistent machine property remain predictively useful after repair resets its current condition? |
| 2 | In P5e's selected reduced machine, does pre-repair observation history improve next-conflict prediction over the optimal entire-post-repair-history predictor at a fixed short schedule? |
| 3 | Exact zero room falsifies predictive value at this schedule; room below .0001 defeats the declared practical-room conclusion; arithmetic/invariant failure is UNRESOLVED. |
| 4 | Ordinary joint Bayes filtering over rate and wear explains everything. The rival is the optimal predictor given the entire post-repair suffix and all clocks, stronger than a current-event/clock-only rival. |
| 5 | P5i found neural accumulation competence; P5e's +1.41 control room was only against restricted policy families. Neither establishes predictive room against this stronger clock/history rival. |
| 6 | Practical room motivates a separately designed learned rate-prediction task with proper scoring and history interventions. |
| 7 | Small/zero room closes this short schedule; do not train an underidentified task or tune horizons inside this study. |
| 8 | Exact finite rational enumeration with rigorous dyadic bounds on aggregate losses, no optimizer or Monte Carlo. |
| 9 | Analytic information/competence prerequisite, not organizational cognition. |
| 10 | Exact predictive room in a supplied reduced machine under an imposed repair. No acquisition, active information seeking, maintenance advantage, actual GRU integrity monitor, selfhood or consciousness claim. |
| 11 | A prerequisite for testing a persistent own-reliability estimate. L4→L5 remains unsupported. |
| 12 | All machine dynamics, observations, probabilities and repair actions supplied; no organizational closure. |
| 13 | Positive room shows a repair-reset clock and all recent evidence cannot absorb every predictive benefit of pre-repair history at this schedule. Zero room defeats this proposed discriminator, not rate estimation generally. |

## Model and fixed coverage

Reimplement P5e's selected reduced-machine transition/emission laws exactly
as rational arithmetic, leaving its old code unchanged. Equal-prior fixed
rate H in {1/50,3/10}; wear w in {0,1,2,3,4}, initially0. Per-delay damage
b(w)=1/250+(1/5−1/250)*(w/4), and trial conflict probability
pc(w)=1−(1−b(w))**8. After each active trial wear increments with probability
H, capped at4. No ageing during repair downtime.

An observation comes before ageing: fired with probability
L1(w)=.5*(.8*pc(w)+.02*(1−pc(w))); answered without firing with
L0(w)=.5−L1(w); unclear with L2(w)=.5. No hidden wear, rate, conflict or
reward label is observed. Every estimator receives the same observations
and known repair schedule. These are fixed-rate supplied monitor emissions,
not the learned Layer 4 circuit.

Schedule: six active trials, repair at the end of trial6, one downtime slot,
two active trials, then predict conflict in the next active trial. Repair
resets wear to0 but preserves the rate. Enumerate all 3**8=6,561 observation
histories with exact nonnegative rational masses. No parameter grid, chosen
histories, stochastic seed or horizon search. Aggregate loss sums use
rigorous rational enclosures as specified below; there is no floating-point
decision or uncertified numerical approximation.

The full estimator conditions on all eight observations and the schedule.
The strongest simpler rival conditions on the entire two-observation
post-repair suffix, the full imposed schedule, episode time and time since
repair. It marginalizes the unknown prefix exactly rather than fitting a
restricted table. With deterministic schedule, clocks are shared within
each suffix group. This is an optimal information-restricted predictor, not
a rival with full history or an endogenous acquired estimator.

Targets refer to conflict probability at the next trial, using the joint
state after the last observed trial's ageing, consistent with P5e's timing.
The full posterior preserves historical evidence about rate while wear has
been reset. Prediction of a future hidden target is allowed; the target is
never given as an input.

## Exact certificate and decision rule

Let h be full history, s its post-repair suffix, m(h) its exact probability,
q(h) the Bayes probability of next conflict and q(s) the suffix-only optimum.
For binary target Y and Brier loss (prediction−Y)**2, compute exact room
R=sum_h m(h)*(q(h)−q(s))**2. This equals expected Brier loss of suffix-only
minus full-history Bayes, by conditional expectation. It is nonnegative.

For each nonnegative exact rational summand x, compute integer
floor(x*2**64) and ceil(x*2**64). Sum these integers to obtain a rigorous
dyadic enclosure [R_lower,R_upper]. Each history mass, posterior and
summand stays exact; only the aggregate is enclosed. Width is at most
6561/2**64 (<3.6e-16). Use the same method for aggregate full/suffix Brier
losses. Check the proper-loss identity exactly per history before enclosing.
This avoids enormous least-common-denominator growth in sums of posterior
ratios. This implementation choice is made before full enumeration, not
in response to its outcome. Floating-point versions are display only.

Required invariants: total history mass=1, group masses partition it,
probabilities in [0,1], group conditional calibration
sum_{h:s}m(h)q(h)=m(s)q(s), observation likelihoods sum to1 at every wear,
stochastic transition matrices, and repair preserves each class mass while
resetting wear. Equal-rate control H=(1/50,1/50) must give both room bounds=0 exactly at
the same full schedule. This checks that room is not residual wear evidence
carried through an incorrectly implemented repair.

Correct and R_lower>=1/10000 => EXACT_PREDICTIVE_ROOM. Correct with
R_upper<1/10000 => NO_PRACTICAL_ROOM_THIS_SCHEDULE (report strictly positive
room separately when certified). A threshold-straddling enclosure is
UNRESOLVED, never decided by its midpoint or display float.
Any invariant/coverage failure => UNRESOLVED. An interrupted incomplete
enumeration is INCOMPLETE, never a zero-room verdict. The .0001 Brier bar is
a prospective design threshold, not a consciousness threshold or maintenance
payoff. It may reject a real but small mathematical difference.

Also report one within-suffix pair attaining the largest q difference,
its prefix/suffix and masses, as a concrete witness, not an independently
selected experiment. All histories, including rare ones, enter R. The
expected room certificate prevents a rare-witness-only practical claim.

## Four questions, expectations and limits

Q-EXIST: exact supplied posterior construction and information advantage.
Q-LEARN and neural Q-CAUSE: untested. Q-VALUE: proper prediction score only,
not control return. Ordinary sufficient-statistic filtering is the principal
account. Even a positive result does not require a special self construct.

Pre-data expectations: invariant checks pass .98; R>0 .95; R>=.0001 .65.
No neural-training authorization is inferred merely from a positive result;
the next learned study needs a separate committed protocol under the user's
ongoing mandate. No widening this certificate to 100 trials, randomized
repair schedules, continuous rates or another monitor without new work.

## Provenance and safety

Record protocol/source hashes, loaded-module provenance, clean design
commit, exact rational strings and interval endpoints, floats only for
readability, and wall time.
Deterministic score/report replay; source bytes checked against manifest and
design commit. Report every deviation/restart. Unit tests may use smaller
known fixtures before the committed full enumeration.

Simulated reduced machine only. No operator/stop/host/shutdown variables in
world or target and no self-preservation objective. Imposed repair changes
simulated wear only. Operator control stays outside the model.
