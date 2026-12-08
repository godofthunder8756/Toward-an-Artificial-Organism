# P7br learns error frequency separately from the existing forecast

Replacing the estimated residual with measured values from a separate
set of futures recovered the most value of any individual substitution
in the P7bq audit. P7br estimates its two parts separately. A bounded
event head forecasts the frequency of the actual error across possible
next observations. A separate head estimates the mean probability
the assessor would assign if the paid witness were withheld. Their
difference enters the same action-value equation as the learned
residual in P7bq.

Train all challengers and controls on the P7bq matched development
offers within each substrate. Use new scheduled offsets 7170–7177
under both laws. Retain the same physical action pairs, forked
evaluation, local features and training information. The error
frequency head uses binomial logistic loss with measured error
fractions as targets. The withheld-record forecast head uses the
existing ridge estimator with probabilities clipped to [.01, .99].
The observed training residual has a nonzero sign and the forecast
lies strictly between zero and one. These properties let the labels
be recovered from the archived residual without adding an outcome
input to the deployed scorer.

| Arm | Treatment of the expected error residual |
| --- | --- |
| EVENT_RISK | Substitute the difference of the two estimated probabilities for the directly fitted residual and retain covariance. |
| EVENT_PRODUCT | Use the same estimated probabilities and set covariance to zero. |
| COVARIANCE and PRODUCT | Use the directly fitted residual from P7bq with and without covariance. |
| DIRECT | Predict the signed gain with the existing ridge estimator. |
| FIXED | Choose the action with larger development mean gain. |

Hold the other moments fixed in the two new challengers. Report
expected residual error, event Brier score against a fixed
development frequency, selected gain, regret and probe count.
EVENT_RISK warrants a live trial if it gains at least .001 over
every control on at least 40 fresh offers in six or more of the
same substrates under both laws. Before screening, expect it to be
more likely to improve residual accuracy than to clear the full
action-value gate. The P7bq substitution had a greater effect on
gain than any individual alternative but had weaker benefit than
joint replacement.

| Admission | Answer |
| --- | --- |
| Q1 | Does a model with a separate future error head improve the valuation of acquiring or preserving a record? |
| Q2 | The choice can use an estimate of disagreement between an independent predicted outcome and the assessor's baseline. |
| Q3 | Event frequency may be predictable while decision margins still depend on other terms. |
| Q4 | Hold current local inputs, paired labels and prices fixed and compare direct and separate head fits. |
| Q5 | P7bq identifies the averaged residual as a useful target under a measured substitution. |
| Q6 | Test fresh offers under both laws. |
| Q7 | The paired measures decompose the gain exactly and score predictions on independent future draws. |
| Q8 | Add a bounded probabilistic outcome head and a baseline forecast head using existing estimators. |
| Q9 | Preserve calibration and decision metrics separately. |
| Q10 | This tests a route from evaluation to endogenous spending. |
| Q11 | It probes a candidate N4 to N3 edge that could support later recurrent closure. |
| Q12 | Only the current local readings are supplied for choosing. |
| Q13 | A positive screen warrants deployment and its causal controls. |
