# P5n forecasts of the acquired agent's own memory reliability

2026-12-02. Engineering discovery under the PI's continuation request.
Freeze this protocol and implementation before collecting fresh trajectories.
P5m supplies the archived agents and fitted probe directions.

| Admission question | Answer |
| --- | --- |
| Q1 | Can the acquired monitor support a useful estimate of future reliability that survives an imposed repair? |
| Q2 | Does a separately trained temporal consumer improve prediction of the same agent's later report error by using earlier evidence? |
| Q3 | Failure of the joint forecast and history-intervention gate defeats the recipe's discovery claim. |
| Q4 | Confidence history may explain the effect. A regularized logistic predictor can test whether ordinary summaries and sequence features account for the benefit. Use the strongest tested suffix rival selected on validation data. |
| Q5 | P5l establishes competence with supplied emissions. P5m admits actual own-memory evidence and leaves prediction open. |
| Q6 | A positive result motivates testing whether this estimate can guide a repair decision when supplied as an input to the decision mechanism. |
| Q7 | A null directs attention to the information in readily available observations, forecast noise, and possible history already expressed by the base GRU. |
| Q8 | Frozen P0d base agents, P5m's collection process, small GRU and statistical predictors. |
| Q9 | Learned temporal prediction with an acquired source and a supplied consumer. |
| Q10 | Forecasting role in this setting. Repair policy, architecture necessity and phenomenal inference require separate evidence. |
| Q11 | Persistence of own-memory evaluation is the functional hypothesis. Layer order is provisional. |
| Q12 | The base agent's real recurrent state is overwritten. Repair schedule, frozen readout, target and forecast learner are supplied. |
| Q13 | A positive result connects learned evaluation to acquired future prediction. A simpler matched predictor may realize the same role. |

## Data and models

All eight P5m substrates and fitted direction artifacts are used as recorded.
Verify their archived hashes. Use P5m's same collector and original
carry-state organization in MIXED_CARRY and EQUAL_CARRY. Generate 80 fresh
donor batches of 128 lifetimes per condition and substrate with world tags
76000–76079. Batches 0–39 fit, 40–51 select the suffix rival, and 52–79
measure. Each batch belongs to one split. The same tags across conditions
pair initial tapes while permitting divergent trajectories. Equal hazards
also change the wear mixture. Report their results as a diagnostic.

Use a binary ninth-probe candidate error on clear trials, including policy
abstentions. Forecasts use only the first eight probes. Features are the
frozen integrity coordinate, absolute report-logit margin, abstention
probability, observed ambiguity and time. Probe order encodes the fixed
six-before/two-after schedule. Normalize with training means and standard
deviations per observed channel using a minimum standard deviation .001.
The repair boundary is indicated explicitly at the seventh probe.
Outcome class, wear, damage, the cue target and ninth-probe states stay
outside the model inputs.

- FULL and SUFFIX use the same GRU consumer (24 hidden units) and linear
  output. SUFFIX starts at the first post-repair probe. CONFIDENCE keeps
  the full sequence and masks only integrity coordinates before repair.
  Suffix observations remain intact. This tests the contribution of the
  integrity history conditional on confidence and abstention history.
- A 32-unit tanh MLP reads the whole suffix as a flat vector. Suffix
  logistic regression and training prevalence round out the suffix family.
- The statistical full-history rival is logistic regression with
  positional features and pre-repair means and standard deviations.
  It receives the same measured history. This is a reduction comparator
  rather than an oracle.

Train on binary outcomes with binary cross-entropy, AdamW .003, weight
decay .01, batch 256 and 40 epochs. Models within each condition/substrate
use the same initialization seed (base seed + 81000) and batch order.
The GRU arms share exact parameter initialization. No checkpoint selection.
Use the suffix rival with best validation Brier (deterministic ties
resolved by fixed implementation order). The test on held-out batches uses
the selected rival without refit. A prevalence baseline and all other
comparisons are reported. Training and measurement have distinct labels.

## History intervention and gate

Measure FULL on the held-out recipients again after replacing the first six
probes' four signal channels (integrity, margin, abstention, ambiguity) with
the first six observed probes of a donor from another held-out donor batch.
Use one seeded random choice among the eight nearest eligible donors in
standardized complete suffix feature distance. Preserve the receiving
clock, suffix, underlying trajectory and outcome. Donor matching sees no
class or outcome values. This is a test of the forecast's use of predictive
pairing. Recombined histories approximate the observed joint distribution
since the suffix can inherit base state. Report match distance. The
intervention does not identify an isolated internal variable.

Require complete trajectories and valid P5m batch checks, donor application
at least .99 per condition, at least 1,000 clear test targets and >=50 errors
and nonerrors per substrate/condition, all predictions finite, and suffix
best validation Brier no worse than the fitted prevalence comparator by
construction. Use mean squared probability error. Register a joint gate
in at least 6/8 mixed substrates, both:

1. Selected suffix Brier minus FULL Brier >= .00025.
2. Donor-prefix FULL Brier minus original FULL Brier >= .00025.

Label a valid pass `FORECAST_HISTORY_DISCOVERY`, a valid failure
`NOT_DEMONSTRATED_AT_FIXED_BUDGET`, or failed validity `UNDETERMINED`.
Readiness and scoring require complete data. Descriptively report
differences versus CONFIDENCE and the statistical full-history rival,
equal-hazard comparisons, and paired standard errors with entire receiver
donor batches as blocks for the FULL versus suffix comparison. Permutation
uses targets shared with original forecasts, and donor reuse couples
predictions, so the intervention is a descriptive causal-use measurement
with no independent episode-level inference. A later confirmation needs new
substrates and unused streams. Pre-data expectations are .95 validity,
.60 joint gate and .35 for FULL beating CONFIDENCE by .00025 in >=6/8.

## Evidence and limits

Q-EXIST and Q-LEARN ask whether the supplied consumer can acquire this
forecast with the acquired monitor as its evidence source. Q-CAUSE compares
predictions under the history intervention. Q-VALUE is held-out forecast
value against the tested suffix family. Ordinary statistics may match
learned sequence processing. Because the base network carries state, the
suffix can already express earlier evidence. Neither success nor failure
settles architectural necessity, an internally acquired class variable,
active maintenance, or consciousness.

Record preregistered source and artifact hashes, new data splits,
predictions, decisions, saved fitted models and per-substrate metrics.
Report runtime and verified replay. The world and forecasting targets use
only simulated variables. Operator control remains outside the simulation.
