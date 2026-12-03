# P5zh consumer-specific maintenance contacts

**SPECIALIST GATE NOT MET.** The separate-objective controller met the
specialist criterion in 1/8 substrates. The pooled objective under the
same bank restriction met it in 0/8. Neither the value nor recurring
cycle gate passed in any substrate. The design was frozen at `1a7b4b2f`.

| Controller | Median repair agreement | Median report agreement | Median agreement with both |
| --- | ---: | ---: | ---: |
| Split priorities | 87.11% | 96.89% | 82.97% |
| Shared priorities, same banks | 87.35% | 96.12% | 84.42% |
| Pooled priorities, freely wired | 87.70% | 96.12% | 84.60% |
| Best tested fixed contacts | 86.33% | 95.33% | 82.67% |
| Original map catalog | 88.43% | 95.33% | 85.21% |

Swapping repair-maintenance input in the split controller changed
repair and report choices by medians of 2.59% and 1.06%. Swapping
report-maintenance input changed them by 1.71% and 1.27%. The shared
objective generated shifts of comparable size. Selective routing
changed contacts more often than it changed behavior. After
swapping the first router's input, the median fraction with a
changed second contact set was 67.72%. Clamping that set back onto
the altered carrier changed repair and clear-report decisions in a
median of 2.10% and .39%, respectively.

The evidence concerns selection of individual coordinates in the
original carrier. Both readouts remain frozen, and the intervention
computation holds later observations fixed. It tests separate
objectives at equal capacity and leaves possible benefits of a
different basis or jointly learned representation open. The fitted
controllers and all matched readouts replayed exactly. Four CPU
workers took 21.75 seconds for 8,192 held-out intact live trajectories
and their matched intervention replays. Validity passed its
expectation and the specialist, value and recurring cycle expectations
did not.
