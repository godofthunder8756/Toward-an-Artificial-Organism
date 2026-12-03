# P6o live repair of the later integrity observer

**OPERATIONAL OBSERVER GATE PASSES IN 8/8. JOINT LIVE
BENEFIT PASSES IN 1/8.** The first correction restores a
calibration value needed by the later integrity observer.
Changing only that calibration transfers the observer effect
at identical current data and raw witness. The design was
frozen at `fd682847`.

| Arm | Calibration MSE | Overwrite / erasure AUROC | Query error | Original payoff |
| --- | ---: | ---: | ---: | ---: |
| Own early repair | .00066 | .9317 / .9831 | 2.669% | 2.98503 |
| Yoked early repair | .03172 | .8239 / .8375 | 3.060% | 2.98242 |
| Own history with yoked calibration | .03172 | .8239 / .8375 | 3.060% | 2.98242 |
| Yoked history with own calibration | .00066 | .9317 / .9831 | 2.669% | 2.98503 |
| Fresh late pulse calibration | .00043 | .9443 / .9846 | 2.604% | 2.98307 |

The paired median AUC advantages are .10801 for overwrite
and .11940 for erasure. Calibration-only swaps reproduce
those effects at the displayed precision and change 11.72%
of late threshold recommendations at the paired median.
The ordinary OWN arm uses those recommendations to act.
Controls spend on the same recipients at the second stage
to measure effects of repair quality at exact work.

The paired median query gain is .651 percentage points and
the paired median original payoff gain is zero. Fresh
remeasurement and own early repair are tied on query error
and original payoff at the paired median. Fresh remeasurement
has .00905 and .00142 higher AUROC at the paired medians.
The remeasurement arm receives reference pulses at the late
opportunity. Internal persistence carries the earlier
measurements when pulses are available only at the first window.

The calibration variable, initial measurement opportunity and
repair window are supplied. The study establishes a concrete
causal contribution of repairing one component of the future
observer. Acquisition of the architecture that decides how and
when to maintain this component remains open. All 6,144 matched
worlds pass parity. Fits, intervention scores, spend and realized
outcome contrasts replay from the archived live traces.
