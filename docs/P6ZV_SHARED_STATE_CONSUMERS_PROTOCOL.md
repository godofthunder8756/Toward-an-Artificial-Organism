# P6zv can two live consumers use the maintained state estimate?

Engineering study. P6zt found small task utility gains even when a second
measurement improved calibration. P6zu tests a different terminal reader
at the original sensing budget. P6zv asks whether the two specialist
consumers can acquire useful access to its improved calibration under
matched training. It keeps the same observation schedule, corrections,
contact losses, first-order answer mechanisms, and downstream task rules.

Fit one classifier for the operating fault and a separate coherent
posterior for the query. Both receive the actual live absolute residual
and decoded protection context. The query specialist also receives both
first-order answer margins, the query identity and the actual retained
cue. The fault specialist takes two residuals, their squares and the
decoded context. Both use the existing coherent logistic fitter to
adjust their original specialist's log odds. This gives each arm the
full existing specialists as a starting point. The query specialist
uses the original fault score inside that anchor and excludes adapted
fault scores, so the two adjustments can be assessed independently.
All labels are used only in training.

Fit independently on actual matched offsets 4990 through 4995 for the
full fusion, raw ADC, commanded-state fusion, and direct reference
readers. Use the same number of examples and the same model class for
each arm. On offsets 5000 through 5004 under both laws, physically rerun
the carrier with its fitted specialists. Compare the full model with the
fitted raw, commanded-state and reference controls. The original heads
with full fusion quantify the impact of adaptation on the same sensor
path. A readback replacement intervention shares the full reader's
weights and replaces only its confirmation inside the estimator. Audit
the terminal input and outputs against those used by the actual task.

Require at least .001 lower all-trial fault Brier and no more than .002
lower query utility against each fitted control, in at least six of
eight substrates per law. Report separate query Brier and selected
action changes. For a live task value credit additionally require at
least .001 higher joint value over each fitted control. For causal
usefulness require .0005 higher joint value and a changed live repair
or defer selection on at least 1% of eligible lives relative to the
same-weights replacement, in six of eight per law. Use paired medians
and keep legacy payoff visible. The prior for the shifted joint gate is .30.

| Admission | Answer |
| --- | --- |
| Q1 | Can two specialist decisions acquire useful access to the same physically maintained estimate? |
| Q2 | Can fitting each specialist on fused reads reveal functional value of actual write confirmation? |
| Q3 | The matched trained rivals reach the same metrics, or the readback replacement has no useful causal effect. |
| Q4 | Compare equal-capacity specialists reading raw ADC, command-based fusion and the direct target reference. |
| Q5 | P6zt found a gap between calibration gains and task value while P6zu varies only interpretation of the final measurement. |
| Q6 | On success, route consumer-specific demand into the next physical maintenance action. |
| Q7 | On failure, test consumer-specific returns and the amount of label-relevant information the carrier can deliver. |
| Q8 | Actual recurrent carrier with two fitted readers and paired physical interventions. |
| Q9 | A shared input to two dissociable live consumers of the maintained machinery. |
| Q10 | The outcome measures a supplied estimator and supervised specialists in one environment. |
| Q11 | Test the N2/N4 link using a maintained signal with a bounded N5 physical write history. |
| Q12 | Physical state model, acquisition opportunities, classification labels and costs remain supplied. |
| Q13 | Test whether state-estimation gains can matter to the existing system when the consumers learn on that state distribution. |

Q-EXIST audits live input and output correspondence. Q-LEARN fits the
two consumers on paired development trajectories. Q-CAUSE replaces the
readback solely in the reader with shared fitted weights.
Q-NECESSITY/VALUE compares equally trained alternative state readers.
