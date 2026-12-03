# P6i protect existing decisions during witness correction

**Engineering assay.** P6g repairs the witness projections in
live simulation and improves the new query relative to no
correction. Improvement across both uses remains unestablished.
Test a different correction action before training more
allocators. It should preserve the same two witness constraints
while reducing disturbance to legacy computations.

Use the original P6g development outcomes and the frozen
PAIR_ADAPT models. At each development STAY state, calculate
the gradients of its original repair and two counterfactual
report scores with respect to the pre-observation carrier.
The original observations may be used to fit these directions
in development. Normalize each score by its development
standard deviation, floored at .1. Learn the top two directions
of the resulting gradient second moment. At evaluation they are
fixed and are available before later observations.

For each correction the ordinary update reinstates the two
recorded projections. The guarded update adds a component in
the orthogonal complement of the witness. This component
dampens the original update's projection on the two learned
legacy-sensitive axes. Use the regularized two-dimensional
least-squares solve with penalty .03 and cap the norm of the
additional component at that of the original correction. Compare
GUARDED with the ordinary STANDARD update, the same guard
using seeded RANDOM axes and STAY. The paid arms use exactly
the archived LOCAL allocation mask for each P6h evaluation
world. The correction token and the 96+96 upkeep ledger remain
unchanged. The guard adds compute and uses no new dynamic
state. It receives no label, future observation, or payoff.

Use all eight archived P6h outcomes, with held-fixed subsequent
observations. Verify that the standard arm reconstructs binary
query answers and original repair choices, and that all paid
arms reinstate the *same* witness projections within 2e−6.
Compare legacy decision mismatch with the original healthy
carrier on the same observations. The primary gate requires
GUARDED to reduce mean legacy two-head mismatch by .003 over
both paid rivals and leave binary query error at most .002
higher, in six substrates. The reporting mismatch uses the
healthy repair condition and masks unavailable reports, as in
P5zy. Also compare with STAY to distinguish preserving current
behavior from recovering healthy behavior. Priors are .85 for
replay and .35 for the primary effect. This test uses held-fixed
contexts to select a candidate for later live deployment.

| Admission | Answer |
| --- | --- |
| Q1 | Improve own-memory repair while protecting two other uses of the state. |
| Q2 | Can a correction satisfying the same two witness values interfere less with legacy use? |
| Q3 | Fail the legacy benefit or query preservation margin, or fail physical matching. |
| Q4 | Same budgets, sensors and witness reinstatement, plus a random guard of the same rank. |
| Q5 | P6g detects faults accurately and still misses its joint payoff gate. |
| Q6 | Deploy the less disruptive action live and test its usefulness across a second upkeep window. |
| Q7 | Consider separate correction actions for different maintained contents or add a training-time preservation constraint. |
| Q8 | A rank-two linear guard added to the existing correction action. |
| Q9 | Engineering test of a maintenance operator under a shared carrier constraint. |
| Q10 | Matched-context head fidelity with an exact reinstatement audit. |
| Q11 | Measures coexistence of repaired external content, internal evaluation and legacy behavior. |
| Q12 | Fault law, clean development references and correction opportunity remain supplied. |
| Q13 | Separates missing allocation skill from an unnecessarily disruptive repair transform. |

Q-EXIST constructs a constrained correction with the same witness
output. Q-LEARN fits sensitivity axes on development. Q-CAUSE and
Q-NECESSITY/VALUE compare different paid transforms on identical
recipients.
