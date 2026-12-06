# P7ag the carrier buys a second reading of its own register

The carrier replaced an actuator probe with a separately sensed internal
voltage on some two-unit repair bookings. The alternate operation used
the same diagnostic unit and left the other unit to set the physical
repair route. The predictor estimated disagreement with its current
primary reading before either diagnostic operation. The secondary
sensor observed the existing register with a supplied lower-noise
readout. The later evaluation employed a separate noisy reference.

| Registered criterion | Scheduled matched | Scheduled shifted | Acquired matched | Acquired shifted |
| --- | ---: | ---: | ---: | ---: |
| Forecast improves disagreement prediction over the base rate | 8/8 | 8/8 | 8/8 | 6/8 |
| Bought reading changes repair and later error at the margins | 8/8 | 8/8 | 4/8 | 4/8 |
| Learned acquisition improves continuity over all controls | 0/8 | 0/8 | 0/8 | 0/8 |

The acquired contexts contained 807 eligible booked repairs and 449
purchases of a second reading. Diverting the measured voltage at the
same price and initial evidence changed 125 repairs and 24 final
register error patterns. In the scheduled contexts the same intervention
changed 756 repairs and 186 final error patterns across 2,783 purchases.
Resupplying the bought measurement recovered the original physical result.

For acquired bookings, the disagreement predictor improved Brier loss
by .09359 and .11829 over the development base rate at paired medians.
The selected purchases missed the comparative continuity criterion in
every substrate. Its acquisition head sees current evidence and a
derived disagreement score, so a distinct uncertainty signal needs
a separate causal test. The sensor and its priced alternative were
supplied, and the effect of the read is bounded to this simulator.

An exploratory comparison of the two forced purchases grouped the same
bookings by actual disagreement. On acquired bookings above the .30
disagreement threshold, verification reduced mean verification loss by
.00928 matched and .01067 shifted at paired medians. Below the threshold
the gains were .00230 and .00150. Shifted learned purchases occurred in
47.37% of the higher-disagreement group and 56.69% of the lower group.
In paired replay, giving the same number of reads to the highest-risk
shifted bookings improved verification loss by .00300 at the median
and left median terminal error unchanged. The replay can rank the
whole held batch. A threshold learned on development pairs offers an
individual decision rule and gives a smaller verification gain.

[Frozen protocol](P7AG_PAID_READOUT_VERIFICATION_PROTOCOL.md) ·
[Full report](../lab/p7ag_paid_readout_verification/discovery/REPORT.md) ·
[Exploratory acquisition value comparison](../lab/p7ag_paid_readout_verification/discovery/ACQUISITION_VALUE.md)
