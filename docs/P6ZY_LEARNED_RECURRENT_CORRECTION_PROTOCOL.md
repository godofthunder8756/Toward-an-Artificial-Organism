# P6zy acquire a policy for the second physical correction

Engineering study. P6zx tests recurrence with an analytical second
correction. P6zy asks whether a controller can acquire the degree of
correction from paired physical outcomes on the same carrier. It keeps
the equal paid write and reading opportunities of P6zx and changes
only the gain of the signed command. The estimator still predicts the
executed transition, stores that prediction on the ledger and compares it
with the next actual register reading.

Expose five actuation gains, 0, .25, .55, .85 and 1.00, through the same
bound of ±.18 around the fused estimate. Even gain zero executes the
physical write and incurs its noise and cost. Give all policy variants
the same fused estimate and reference inside the signed actuator. Policies
can change only which gain the actuator uses. The observed context includes
the two initial reads, their fused estimate, the current target reference,
nominal precision, retained attenuation, and interactions between the
reference innovation and ADC disagreement.

On independent matched offsets 5030–5035, run every fixed gain through
the actual carrier. Fit one regularized multivariate linear predictor of
negative squared final physical target error relative to the registered
.55 gain. Use no held-out response or privileged state as a policy input.
Fit a comparison predictor of identical width, trained on the same
outcomes, after replacing the features that use actual fused state by the
same features built from the raw ADC. Both gain predictors see both
underlying measurements. `REPLACED` performs that substitution in the
learned full policy only at decision time, with fixed learned weights.

Use fresh offsets 5040–5043 under both laws. Compare `LEARNED` with the
same-information context rule `RAW_FEATURES`, the registered fixed .55,
and `ANALYTIC`, which uses the measured development variance of
reference minus fused estimate after subtracting nominal reference
noise. Per precision and attenuation stratum, shrunken sample variance
gives a nominal posterior gain, projected onto the same actuation set.
Include fixed actual gains at evaluation to audit that each allocated
trajectory agrees with its physically executed branch. The per-life
best branch is an outcome-fitted ceiling available to the audit.

Require physical target MSE improvement of at least .001 over
every registered control within at least six of eight substrates per
law. For causal state use, require a changed gain on at least 10% of
eligible opportunities and at least .0005 lower physical target MSE than
`REPLACED` in six of eight per law. Report updated self-state error and
legacy recommendation and payoffs without a gate. Fit and compare every
policy under the identical number of live acquisitions and actuator uses.

| Admission | Answer |
| --- | --- |
| Q1 | Can the physical observer acquire an adjustment policy for its own second upkeep action? |
| Q2 | Test gain selection learned from actual actions and outcomes under fixed service opportunities. |
| Q3 | The learned gain misses comparative improvement or actual state has little useful causal influence. |
| Q4 | Equal-experience raw-feature learning, a nominal statistical controller and a fixed gain. |
| Q5 | P6zx tests the causal loop with a supplied gain. |
| Q6 | Test endogenous timing and the choice of which measurement to acquire. |
| Q7 | Check the attainable outcome ceiling and whether error comes from noisy references or actuation limits. |
| Q8 | Each possible action executed on the real recurrent carrier under paired laws. |
| Q9 | Learning within a physically instantiated self-maintenance loop. |
| Q10 | Task, opportunities and admissible acts remain supplied. |
| Q11 | Test learnability of the link between local self-estimation and continuing upkeep. |
| Q12 | The code, sensor scheduling, actuator range and training error signal remain supplied. |
| Q13 | Determine whether the organism's maintained estimate provides useful context for acquiring control. |

Q-EXIST confirms physical and meter pairing. Q-LEARN fits gains on
actual past branches. Q-CAUSE substitutes the fused estimate only in the
gain features. Q-NECESSITY/VALUE compares control across the exact same
candidate actions. Prior for the shifted comparative gate is .35.
