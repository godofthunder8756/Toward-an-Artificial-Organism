# P7bs trains on error that changes the action margin

P7br improved residual prediction without outperforming fixed renewal.
Its audit found that a lower average residual error could leave a
higher error in the work comparison. P7bs trains the residual
correction through the predicted contribution of each forecast to
renewal's gain minus protection's gain.

Reuse the P7bq matched development archive and all eight trained
carriers. Exclude one complete development offset at a time and
generate its provisional P7bq predictions from the other offsets.
Subtract the provisional bounded residual from the measured averaged
residual. For each action and forecast, take twice the provisional
mean movement divided by the number of forecast targets. Give
renewal's contribution a positive sign and protection's a negative
sign. The inner product of these signed weights with the measured
residual correction is the scalar error to minimize.

Fit a regularized residual correction from the same local inputs as
P7bq. PROJECTED learns the correction through that inner product.
UNWEIGHTED estimates the per-forecast correction directly.
MARGIN predicts the scalar correction and applies it symmetrically
to the two action scores, bypassing the factored reconstruction.
Use a ridge penalty of 15 on standardized inputs for all three
corrections. At evaluation the incumbent moments fit all development
offsets. Compare also with the unchanged COVARIANCE, PRODUCT, DIRECT,
EVENT_RISK and FIXED scorers. Every scorer reads the same current
carrier cues. No measured component of a held future is a policy input.

Generate fresh scheduled offsets 7200–7207 under both laws. Follow P7bq
for the genuine purchase, paired record cuts and independent next
transitions. Report mean proper-score gain from selected actions,
regret, error in the predicted action margin, probe count, and
agreement with the measured action ranking. Promote PROJECTED for
a live test if it gains at least .001 over every rival on at least
40 offers in six or more of the same substrates across both laws.
Before evaluation, expect the training objective to benefit margin
error more readily than the live-trial gate. The correction is an
approximation to how forecast errors affect spending. The score still
applies physical probability bounds at evaluation.

| Admission | Answer |
| --- | --- |
| Q1 | Can the model learn the errors that matter for selecting maintenance work? |
| Q2 | Assessment errors that change competing work scores receive explicit training credit. |
| Q3 | Weighting may emphasize errors in predicted forecast movement or fail to transfer across laws. |
| Q4 | Match local inputs, actions, prices and data and compare projected, unweighted and scalar correction. |
| Q5 | P7br separates average residual accuracy from accuracy about the action margin. |
| Q6 | Test entirely new offers in both laws on all eight carriers. |
| Q7 | Fit on physical cuts with paired independent future draws. Cross-fit the provisional movement and residual. |
| Q8 | Add a ridge correction to the existing assessor-derived scorer. |
| Q9 | Report absolute margin error and actual selection benefit together. |
| Q10 | Test whether the internal evaluation supports more useful use of an earned unit. |
| Q11 | This is one candidate connection from N4 to N3 on the route toward closure. |
| Q12 | Measured errors and alternate futures are labels in training and scientific measurement. |
| Q13 | A favorable result warrants a prospective continuous allocation trial. |
