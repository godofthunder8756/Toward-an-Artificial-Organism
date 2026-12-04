# P6zs isolate the evidence limits of signed observer correction

**Structural secondary analysis of P6zr.** An accurate estimate
of the calibration register is useful only when the controller
also knows what value the register should contain and can reliably
read the repaired sensor. Separate those three sources of error
using the actual signed-actuator traces.

Use the lives eligible for a second correction in the P6zr
always-apply branches. Reconstruct the independent actuator error
and late sensor read noise from their frozen streams. First require
that the ordinary formula reproduces the actual physical amended
coordinate and the final calibrated reading. Hold physical work,
the actuator noise, and the signed increment limit fixed. Compare
the same correction using the inferred current state, the true
current state, the true target offset, or both separately. Also
score an exact late read of the original corrected state. These
are privileged error-budget diagnostics. They are not feasible
live policies and the true quantities are absent from the actual
controller.

Report reconstruction and target-estimation MSE, calibration MSE
before the final detector read, and MSE after the noisy late read.
The target-error criterion is at least .01 lower final calibration
MSE and at least twice the gain available by supplying the exact
current state. Report the number of substrates meeting it, and
the independent amount of improvement from an exact terminal read.
Evaluate both access laws on the frozen actual branches. The
counterfactual calculation covers only the calibrated coordinate.

| Admission | Answer |
| --- | --- |
| Q1 | Which evidence must a self-correcting observer acquire to repair its own machinery? |
| Q2 | Does the unknown target or the uncertain current state impose the stronger limit? |
| Q3 | Exact target does not improve enough over the ordinary and exact-current-state responses. |
| Q4 | Same physical actions and noise with the three evidence interventions isolated. |
| Q5 | P6zq estimates actual state accurately; P6zr correction still misses live value margins. |
| Q6 | Give the strongest missing evidence a causal, paid measurement path. |
| Q7 | If the evidence gains are small, change the attainable actuation or read quality first. |
| Q8 | Reconstruct one physical coordinate from frozen live branches and evaluate privileged substitutions. |
| Q9 | Mechanistic error-budget analysis. |
| Q10 | Bounds for this signed controller and calibration read. |
| Q11 | Helps locate bottlenecks on the N3–N5 path. |
| Q12 | True state, true target and exact read are host-only diagnostic information. |
| Q13 | Separates knowing one's own configuration from knowing what correct configuration to seek. |

Q-EXIST checks exact reconstruction. Q-CAUSE substitutes one
source of error at a time. Q-NECESSITY/VALUE compares remaining
calibration error under the same actuator limit. Prior for a
shifted target evidence limit is .65.
