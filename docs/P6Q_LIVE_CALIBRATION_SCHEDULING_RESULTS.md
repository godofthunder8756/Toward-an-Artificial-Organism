# P6q live calibration scheduling

**COMPARATIVE CALIBRATION AND JOINT BEHAVIORAL GATES MISS
IN BOTH ACCESS LAWS.** The acquired timing rules operate
inside the original streaming world without access to future
port state. The design was frozen at `86dacf16`.

| Scheduler | Matched calibration MSE | Shifted calibration MSE |
| --- | ---: | ---: |
| Factored | .01631 | .03948 |
| Two thresholds | .01621 | .03962 |
| Damage-only | .01671 | .04051 |
| Inherited | .01821 | .04359 |
| Factored with swapped damage evidence | .03464 | .06381 |
| Factored with swapped port cue | .01736 | .04192 |

Median paired advantage over the stronger restricted scheduler
is .00004 under matched access and .00085 under shift.
Swapping damage evidence changes roughly 45–47% of timing
choices. Swapping port evidence changes roughly 9–11%.
The calibration effect transfers in small magnitude. The
original task payoff and new query miss the joint margins
in both laws. Late repairs use the factored policy's
recipient assignments in every damaged arm to hold late
correction cost fixed. The equal charges, early evidence
and live behavior scores replay exactly.
