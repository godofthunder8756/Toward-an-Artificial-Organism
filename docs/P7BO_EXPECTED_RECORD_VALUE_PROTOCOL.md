# P7bo tests whether local cues can learn expected record value

P7bn found that averaging future outcomes improved selection on matched
offers and had a smaller advantage under shifted noise. P7bo tests
whether an allocator can learn from those average targets and use only
current local information to choose under each law. The experiment
compares the training targets and the inputs independently.

Pool the matched-law P7bn offers from seven substrates and hold the
eighth substrate out of training. Repeat for all eight. Generate new
offers for each held substrate at offsets 7130–7135 using P7bn's frozen
procedure under both laws. Train on physically paired renewal and
protection gains. Use the same ridge estimation and evaluation offers
for every learned comparison.

| Arm | Target | Cues available for choosing |
| --- | --- | --- |
| EXPECTED | Average gain across all 24 training draws | Stationary raw cues and four counterfactual assessment features |
| NATIVE | Gain on the realized training tape | Stationary raw cues and the same four assessment features |
| EXPECTED_RAW | Average gain across all 24 training draws | Stationary raw cues |
| NATIVE_RAW | Gain on the realized training tape | Stationary raw cues |
| FIXED | Average expected gain across the pooled training offers | One action for every held offer |

Every model selects the action with the higher predicted gain. Evaluate
each choice on all 24 future draws at that new offer. Measure selected
gain, regret against the better realized average, agreement with its
ranking, and the number of chosen probes. Expect any useful performance
to be more likely under matched noise. P7bn produced a small pooled
shifted-law margin even for the rule that can see measured futures.
A live trial is warranted if EXPECTED exceeds every comparison by at
least .001 on at least 30 offers in six or more of the same substrates
under both laws. The prior probability of that joint result is below
one half. The learned action selection is measured on fixed offers.
Its effect on a continuing controller's own choices and resources
requires a separate deployment experiment.

| Admission | Answer |
| --- | --- |
| Q1 | Can current local cues select useful paid operations from averages of physical outcomes? |
| Q2 | Training on a more stable target may let internal evaluation guide maintenance choices. |
| Q3 | Stable action values may remain inaccessible from the current local input or under a new noise law. |
| Q4 | Match every training and held offer while varying targets and internal features separately. |
| Q5 | P7bn demonstrates some repeatable within-state action advantage at the same price. |
| Q6 | Test on a substrate excluded from the fit and on new offsets under both laws. |
| Q7 | Preserve paid-work pairing and independent future draws from P7bn. |
| Q8 | Fit small existing regressors to the two physical action values. |
| Q9 | Preserve selected gain, regret, directional agreement, counts and substrate gates. |
| Q10 | Test whether model-derived evaluation can make a resource allocation more useful. |
| Q11 | Transfer of the learned cue is a candidate N4 to N3 edge for later closure experiments. |
| Q12 | Future outcomes are measurement labels. Only current local data are input to the fitted scorer. |
| Q13 | A successful screen justifies a live controller comparison under the same prices and sensing law. |
