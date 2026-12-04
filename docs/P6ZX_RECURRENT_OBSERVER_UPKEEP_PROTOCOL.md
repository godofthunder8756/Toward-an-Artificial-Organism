# P6zx recirculate the physical observer estimate through a second upkeep action

Engineering study. P6zw retained a forecast on the paid ledger and used
it to read the calibration register. P6zx tests the next causal link.
During the existing slot 8 decision the fused register estimate drives
an additional signed calibration update. The carrier stores a prediction
of the result on that same ledger, keeps the actual amended coordinate
across another wear event, and checks it at slot 9 before the existing
live recommendation. This is a local forward observer of the kind used
to separate intended and actual sensorimotor outcomes.
[Wolpert, Ghahramani and Jordan](https://mlg.eng.cam.ac.uk/zoubin/papers/WolGhaJor95.pdf)

## Apparatus

Use the frozen P6zw full reader in every arm through the slot 8 task
decision. Eligible lives are the same lives with an actual midpoint
write and no scheduled late reference refresh. After the existing
terminal read, grant each eligible life one independently noisy target
reference with nominal low/high standard deviations .08/.18 and shifted
values .11/.24. Apply the same update rule in each funded arm. Multiply
the target-minus-estimate innovation by .55 and clip the signed increment
to ±.18. One physical application costs .001, including a zero command.
Independent write noise has standard deviation .025/.04 for the two laws.
Apply the update to the actual register in its existing attenuation scale.
The reference, action noise and true register are separate data paths.

Immediately write the model's bounded predicted outcome of that command
into the existing P6zw ledger. Carry only live recurrent coordinates
across the transition. At the next observation, use the existing wear
operator and the same first contact map with one contact unpowered. The
third dropout alternates between the addressed register and content
cache, opposite the second dropout. The register and ledger are read
once each with independent nominal draws. The ledger uses .04 noise in
both laws and the raw register ADC uses the existing law-specific standard
deviations. Correct the ADC scale and fuse the result with the forecast,
using nominal variances. The two stored coordinates pass through the
existing GRU observation at slot 9 with their measured wear retained.
Deliver the corrected estimate in the addressed coordinate of the live
recommendation read. The actual register and coded forecast persist in
the underlying carrier state. Count the extra two observations at slot 9
and the target reference at slot 8 separately from the earlier apparatus.

## Comparators and acceptance

- `FULL` uses the fused slot 8 estimate for the act and both slot 9 reads for correction.
- `RAW_ACTION` drives the same actuator with the slot 8 calibration ADC only.
- `LEDGER_ACTION` drives it with the same slot 8 ledger forecast alone.
- `NO_ACTION` retains the actual register and carries the full slot 8 estimate forward. It receives the same observations and spends no extra write token.
- `PREDICTION_ONLY` executes the exact `FULL` action and acquires both slot 9 observations. At the recommendation its estimator uses only the physical forecast.
- `CONFIRMATION_ONLY` executes the exact `FULL` action and uses only the new register ADC in its recommendation estimate.

Use offsets 5020 through 5023 in both laws and the same eight substrates.
Match the original task decision and physical history through slot 8
before the new write. For the read intervention arms, require identical
actual writes, held coordinates, and observations through slot 9. Compare
the rule against the strong evidence-preserving alternatives under the
same actuator and sensor draws. The physical target and newly realized
coordinate are available to the audit and simulator.

1. For action causality, the difference relative to `RAW_ACTION` must be at
   least .01 on at least 20% of eligible lives for both commanded and
   realized increment in six of eight substrates under each law.
2. For comparative physical upkeep, require `FULL` to lower register
   error relative to the external target by .002 against both funded
   action rivals and by .002 against `NO_ACTION`, in at least six of
   eight substrates under each law.
3. For useful second readback, `FULL` must lower state-estimation MSE by
   .001 against both one-read comparators and change the estimate by
   .01 on at least 20% of eligible lives compared with prediction alone,
   in six of eight under each law. Report late recommendation and risk
   changes at fixed physical outcome. Legacy payoff is a separate measure.

| Admission | Answer |
| --- | --- |
| Q1 | Can a physically stored self-estimate make a second upkeep action and use the resulting evidence? |
| Q2 | Test an estimate-to-action-to-new-estimate recurrence in one episode. |
| Q3 | The estimate fails to alter actual actuation, or new confirmation fails to improve estimation. |
| Q4 | Matched direct measurement and ledger-only controllers, with one-read estimator ablations at fixed actuation. |
| Q5 | P6zw established physical persistence with limited comparative task utility. |
| Q6 | Test the repeated loop when target evidence or actions must be chosen under a budget. |
| Q7 | Identify whether action calibration or readback utility stops the recurrence from helping. |
| Q8 | Actual recurrent state and matched live trajectories in the existing simulator. |
| Q9 | Functional self-state estimation used to influence its own maintenance. |
| Q10 | The trial tests one coordinate, one additional event, and a supplied learning-free controller. |
| Q11 | Test the N4 to N5 link under an active N1 carrier. |
| Q12 | Independent reference, actuator noise, cost and event schedule remain supplied. |
| Q13 | Test whether the retained forecast has a role beyond one-time readout. |

Q-EXIST verifies slot order, axis state, spending, and the real task
interface. Q-LEARN is outside the supplied analytic controller. Q-CAUSE
intervenes separately on action input and confirmation. Q-NECESSITY/VALUE
compares the matched alternatives. The prior for the joint physical upkeep
gate under shift is .45.
