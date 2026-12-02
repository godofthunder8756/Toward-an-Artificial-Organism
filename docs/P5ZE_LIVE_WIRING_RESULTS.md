# P5ze live wiring through recurrent updates

2026-12-02. **LIVE PROPAGATION REPLICATED**. Spreading the same
maintenance work across ordinary recurrent updates cleared the
propagation rule in all eight substrates. The full recurrent
two-choice rule passed in zero substrates for all three schedules.
The live test used the frozen P5zd fits and design `1dd6556b`.

| Timing | Joint gate | Median next map change | Median repair flip | Median clear-report flip | Live payoff gain over own fixed map |
| --- | ---: | ---: | ---: | ---: | ---: |
| Burst | 0/8 | 28.39% | .85% | 0.00% | +.02214 |
| Distributed | 0/8 | 58.59% | 2.47% | 1.31% | −.00391 |
| Distributed with gate retention | 0/8 | 58.59% | 1.76% | .77% | +.00065 |

All paid arms spent exactly 96 amplifier writes in each interval.
YOKE and RESCUE agreed in intermediate state and in the unmodified
second proposal. After the independently imposed second map, most
downstream effects remained on the same side of the decision
thresholds. For the distributed arm, none crossed the repair margin
at the required rate, and two substrates reached the report margin.
The extra update gate provided no consistent propagation gain over
ordinary distributed updates. It adds computation to the existing
GRU write.

The distributed policy's median slot 10–17 payoff difference was
−.03385 from intact and −.00130 from its yoke. The median slot 11
payoff difference was −.00326 from its fixed rival. The propagation
result concerns the causal effect on the next map. The increased
sensitivity did not improve live payoff in the matched comparisons.
It remains unknown whether some other late map can reliably change
both decisions in these same states.

All technical checks passed (.90 prior) and the propagation result
passed (.55 prior). Joint recurrence missed (.30 prior). The fresh
live states matched the common-input recurrence to a maximum
absolute discrepancy of 2.99e-7. Replay verified all maps, budgets,
matched outputs, and payoff scores. The run took 125.21 seconds on
four CPU workers for 79,872 simulated lives.

The Windows console raised an encoding error on the final report
print after all eight runs, scores and the UTF-8 report had been
written. The frozen source and artifacts were retained. Verification
under UTF-8 exited successfully and reproduced the report exactly.
