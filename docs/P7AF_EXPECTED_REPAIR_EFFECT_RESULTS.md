# P7af predicts the movement caused by a paid signed repair

The learned `MOTOR` readout predicts the immediate voltage change from
each of four real candidate repairs. The candidates cover both contacts
and both command signs at equal magnitude. The acting policy chooses
the predicted movement that best reduces measured disagreement with
the earlier reading. The paired `CURRENT` readout uses the same
experience and common offset model, with current measurements as its
input. All policies share the paid diagnostic and two-unit booking.

| Registered criterion | Scheduled matched | Scheduled shifted | Acquired matched | Acquired shifted |
| --- | ---: | ---: | ---: | ---: |
| Physical receipt improves the learned movement forecast | 8/8 | 0/8 | 8/8 | 3/8 |
| Receipt controls signed repair and final error at their margins | 0/8 | 0/8 | 2/8 | 1/8 |
| Immediate reconstruction improves over all matched controls | 0/8 | 0/8 | 0/8 | 1/8 |
| Final truth-relative integrity improves over all matched controls | 0/8 | 0/8 | 0/8 | 0/8 |

The acquired assay covered 878 actual quick repairs. Diverting the
physical receipt changed the sign or destination of 48 repairs. The
diversion changed 14 final error patterns and seven later answers.
Restoring just the receipt recovered the intact trajectory. In the
scheduled assay there were 335 signed or routed repair changes across
5,739 bookings. Each actual selected command reproduced the physical
forced endpoint at the same price and starting state.

The paired median improvement in total forecast MSE over the current-only
model was .00307 on acquired matched repairs and .00011 under shift.
An exploratory decomposition attributes more than 99.7% of the full
model's absolute MSE to error common to both signs. The worst 5% of
scheduled bookings account for 95.46% and 96.07% of that offset error
at the paired medians. The physically
paired signed response was better predicted in matched trials. Under
shift, the current-only predictor had lower median signed-response
error in both booking contexts. A useful response prediction requires
reliable measurements of the register the motor is meant to restore.
The experiment also distinguishes immediate movement from the weaker
effect of making a useful repair choice over several rounds.

[Frozen protocol](P7AF_EXPECTED_REPAIR_EFFECT_PROTOCOL.md) ·
[Full report](../lab/p7af_expected_repair_effect/discovery/REPORT.md) ·
[Exploratory forecast error decomposition](../lab/p7af_expected_repair_effect/discovery/FORECAST_ERROR.md)
