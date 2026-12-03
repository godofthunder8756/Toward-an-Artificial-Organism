# P6u distinguish data damage from uncertainty about the observer

**Engineering discovery.** A large witness discrepancy can
come from damaged data or a poorly calibrated sensor. Test
whether a learned estimate of the observer's own calibration
uncertainty improves the diagnosis, including under increased
drift and reduced access. A successful detector would have
separate internal evidence about two causes of the same
observed discrepancy.

Use the P6s development scenes and actual selected policy.
Fit a linear estimate of each channel's squared calibration
error from the eight first-window discrepancy features, noisy
port signal, chosen action, known success of fresh remeasurement,
and current two calibration values. True physical offsets are
labels only during fitting and external scoring. Clip predicted
variance to [.001,.6]. As a simpler variance estimate use the
empirical mean for the same early choice and remeasurement
status, with a small pooled prior of 16 development examples.

Fit four logistic detectors on the same development cases.
RAW receives the two absolute discrepancies. STRATIFIED
receives raw, variance-normalized, and standard-deviation
features from the simple group estimate. FORECAST receives
the same features from the learned channel-specific estimate.
CONTEXT receives raw residuals, the complete available context
and its interactions with each raw residual. Thus the latter
can learn the task straight from the same input without an
explicit calibration prediction. Use the first four development
draws for the uncertainty estimates and four disjoint draws
for all four detectors. Keep those fits fixed.

Test on the actual P6t LEARNED live traces under both laws.
Neither new detector acts on those traces. Forecast features
read archived early evidence through the analysis harness.
Maintaining that early evidence for the new detector is a
separate architecture step. Shuffle only the estimated
variance and hold both raw discrepancies, current calibration
and data fixed. Also shuffle within the same batch, early
action and remeasurement groups. Test whether learned
within-group information affects the detector, while the
simple stratified estimate stays the same.

Report squared error of the claimed uncertainty, Brier score
for fault detection, both held-out fault AUROCs, and changes
at an 80th-percentile healthy-development cutoff. In the
shifted law require FORECAST to reduce Brier by .005 over RAW
and STRATIFIED, by .002 over CONTEXT, and for its within-group
swap to worsen Brier by .002, in six substrates. Posterior
quality is scored separately against the stratified estimates.
Priors are .85 for valid matching, .35 for superiority over
the raw and group-based models and .20 for the full gate.
Functional scope is an observer's estimate of its own sensor
calibration uncertainty, with early evidence supplied to the
later reader by this assay.

| Admission | Answer |
| --- | --- |
| Q1 | Test whether an internal evaluator can use evidence about its own evaluation quality. |
| Q2 | Does calibration uncertainty identify unreliable discrepancies at matched raw evidence? |
| Q3 | The structured forecast fails against direct context and stratified estimates or swapping within-group forecasts has little effect. |
| Q4 | Same development labels and all local context available to a direct classifier, plus a grouped variance estimate. |
| Q5 | P6t maintains the calibration itself and the inherited classifier uses magnitude residuals. |
| Q6 | Maintain the acquired reliability signal inside the live carrier and intervene on its role in future repair. |
| Q7 | Test whether other sensor evidence or a nonlinear readout is needed. |
| Q8 | Existing actual traces, an uncertainty fit, and matched causal feature swaps. |
| Q9 | Functional engineering of internal evaluation under uncertain instrumentation. |
| Q10 | Predictive and causal readout evidence under archived live histories. |
| Q11 | Tests two levels of functional self-evaluation with separate experimental variables. |
| Q12 | First-window context transport and the sensing/correction law remain supplied. |
| Q13 | Distinguishes fixed error detection from useful information about the observer's own measurement reliability. |

Q-EXIST builds conditional fault detection. Q-LEARN estimates
calibration risk and detector parameters. Q-CAUSE swaps only
the risk signal. Q-NECESSITY/VALUE compares simpler models with
matched information.
