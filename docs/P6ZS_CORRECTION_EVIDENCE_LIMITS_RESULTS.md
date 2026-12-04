# P6zs the correction is limited by its target and its final read

In the shifted trials, supplying the exact target offset lowered
late calibration MSE by .02572 at the paired median. Supplying
the exact current register state lowered it by .00057. Giving the
ordinary corrected state an exact terminal read lowered it by
.05739. The target criterion passed in eight of eight shifted
and five of eight matched substrates. The design was frozen at
`f8412693`.

| Shifted evidence | Physical coordinate MSE | Late measured calibration MSE |
| --- | ---: | ---: |
| Skip the second correction | .040568 | .097392 |
| Ordinary estimated-state correction | .032452 | .088707 |
| Exact current state | .031412 | .088535 |
| Exact correction target | .007419 | .063072 |
| Both exact | .006254 | .062454 |
| Ordinary correction with exact terminal read | .032452 | .032452 |

The shifted median MSE of the observer's estimated target offset
was .030843. The error of its actual-state estimate was .001304.
The executable audit reproduces the archived no-correction and
physical forced-correction reads before substituting privileged
evidence. The substitutions keep the actuator range, applicable
noise draws and physical exposure fixed. They quantify calibration
headroom, without a new measurement of query or legacy behavior.

The useful missing information concerns the intended calibration
and the precision of the final read. More accurate estimates of
the current physical register alone leave most of that error in
place under the declared shift and sensor law.

[Frozen protocol](P6ZS_CORRECTION_EVIDENCE_LIMITS_PROTOCOL.md) ·
[Full report](../lab/p6zs_correction_evidence_limits/audit/REPORT.md)
