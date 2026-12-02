# P5p learning when to repair across repeated decisions

2026-12-02. Engineering discovery. Freeze the design and implementation before
collecting randomized experience. P5o demonstrated an imposed connection
from an error forecast to one choice. P5p asks whether the decision can be
learned directly from the finite task consequences of repair and deferral.

| Admission question | Answer |
| --- | --- |
| Q1 | Can an acquired own-memory monitor support learned, repeated regulation? |
| Q2 | Can a learned action-value consumer use monitor history to select beneficial repairs at several opportunities in a simulated life? |
| Q3 | Failure of the frozen choice-use or payoff gates defeats the corresponding claim in this recipe. |
| Q4 | A whole-suffix consumer, a same-history linear action-value model, a random policy approximately matched on stage-specific repair rate, and the static extremes are rivals. |
| Q5 | P5o used a supplied median threshold on a forecast of error. P5p acquires the decision from randomized action outcomes and repeats it. |
| Q6 | Success motivates prospective confirmation and tests of shared accessibility across decisions other than repair. |
| Q7 | A null leaves the prior predictive and one-decision findings intact. Assess horizon, learned action advantages, and distribution shift. |
| Q8 | Frozen base agents, finite randomized repair experience, fitted two-action payoff predictors and actual closed-loop evaluation. |
| Q9 | Acquisition of a bounded control role using an acquired source. |
| Q10 | Repeated finite decisions in a supplied training harness. No general autonomy, optimal lifetime planner, architecture necessity or phenomenal conclusion. |
| Q11 | Links persistent evaluation and regulation of the agent's own memory. The provisional map concerns Layers 0, 1, 4 and a precursor of 5. Layers 2 and 3 receive no new test. |
| Q12 | Actual degradation and repair of the base GRU. Probe readout, repair opportunities, action interface and development process are supplied. |
| Q13 | Positive evidence supports the usefulness of the learned connection. A simpler same-history learner can support the same qualitative role. |

## World and objective

Use all eight P5m substrates and their verified direction artifacts in the
mixed-susceptibility world. Keep the base weights and recurrent carry
throughout. The sixth original probe is followed by the obligatory initial
repair, canceling slot 7. Optional decisions occur after original slots
9, 15 and 21. Each chosen repair cancels the immediately following slot.
At other times optional repair remains closed. The measured payoff is the
sum from original slots 10–27, all ambiguities included, using actual base
actions and original probe pay. A canceled opportunity contributes zero.
The six slots following each decision are the target for that decision.
This is a local six-slot utility objective with a three-decision evaluation.
Later decisions can see the consequences of earlier choices, and the total
is the actual realized trajectory payoff.

For each substrate collect 48 whole donor batches of 128 lifetimes with
world tags 79000–79047. Assign each optional action independently with
probability .5 from an RNG separate from the simulation and model streams.
The six-slot target measures the randomized action under randomly acting
peers and earlier randomized actions. Evaluation runs a chosen policy in
all environments of a batch. Donor exchanges create interference, so the
two heads approximate payoff conditionals in the sampled regime, and policy
value is measured by the fresh whole-batch interventions.

## Evidence and prediction

The time series starts at slot 1 and has one row per original opportunity.
At an active probe observe P5m's calibrated integrity coordinate, absolute
report margin, abstention probability, ambiguity and normalized clock. Add
active-probe and preceding-repair flags. For a canceled slot only the repair
flag is present. For each decision include history only through its current
probe. Standardize the first five channels from active training rows, with
a scale floor .001. Preserve zero channels at canceled opportunities.

FULL and SUFFIX use a 24-unit GRU and two linear outputs for defer and
repair. FULL reads the entire observed prefix. SUFFIX zeros its state
immediately before processing the canceled-slot repair token, so it has
only the latest post-repair observations and clocks. The same-history
linear rival uses the flattened standardized history, with zero padding
up to slot 21. All learn the observed payoff for the assigned action via
mean squared error, with no target for an unchosen action in that record.
Use matched initialization for both GRUs, the same randomized records
and batch order, 24 AdamW epochs at .003 with .01 weight decay and batch
256. No model selection. The learned rule chooses repair if predicted six-slot
payoff is greater for repair than deferral. The tie rule defers. No P5n
forecaster output is supplied. Wear, damage, latent class and future probe
observations are excluded from all inputs.

## Interventions and controls

On 8 disjoint calibration batches (tags 79100–79107) run FULL. Store
its three empirical stage repair rates. On 24 fresh paired test batches
(79200–79223) evaluate FULL, SUFFIX, LINEAR, allocation-independent SHAM
sampled at FULL's calibrated stage rates, ALWAYS and NEVER at optional
slots. All arms retain initial repair and identical opportunity clocks.
The use intervention asks whether the FULL choice would differ on its
reaching history when the preference sign is instead supplied by SHAM.
The live SHAM arm tests utility in the actual system. Match quality is
audited, and any residual mismatch is disclosed.

## Frozen gates

Require all 8 substrates, finite outputs, valid opportunity accounting for
every lifetime, exactly three observed decisions, observed repair counts
matching the issued choices, no payoff during canceled slots, frozen base
weights, donor application >=.99 and randomized stage repair rates within
.05 of .5. Failures give UNDETERMINED. Check by paired whole donor batches.

The use gate requires same-history disagreements >=.10 in at least 6/8
FULL substrates. The control gate requires a >=.04 summed-payoff gain over
the best realized rival in at least 6/8. This best-rival maximum includes
SUFFIX, LINEAR, SHAM, ALWAYS and NEVER and is deliberately favorable to
the controls. Joint pass in at least 6/8 gives LEARNED_REPEATED_CONTROL.
A use-only pass gives LEARNED_CHOICE_WITHOUT_CREDITED_VALUE. Report per-arm
repair rates and paired-batch standard errors. Report FULL against each
rival, including whether the same-history statistical model can explain
the role. Stage-specific rate mismatch above .10 qualifies the SHAM
interpretation. No paid repair, hidden-state oracle, or normalized
per-actually-played-trial score is used. Pre-data expectations are .90
validity, .85 use, .35 joint value.

## Scope and replication

Q-EXIST tests the assembly, Q-LEARN the acquired decision predictor,
Q-CAUSE the supplied preference input and actual repair choice, and Q-VALUE
the policy contrast. Same-history choice change alone is a manipulation
check. A useful learned statistical rule also realizes the proposed
functional role. This study adds no claim about Layer 6.

Record frozen source and archive provenance, randomized training records,
weights, calibration rates, choices and finite rewards. Replay predictions,
scoring and reports from the saved files. Use simulated variables only.
Operator control remains outside the experiment's world and objective.
