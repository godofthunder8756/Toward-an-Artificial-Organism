# P6zo midpoint calibration writes break the live order reduction

The physical midpoint write made the order of two equal-exposure
protection windows consequential in all eight substrates under both
access laws. In the shifted cohort, reversing order changed terminal
calibration by at least .01 in 90.57% of written lives without a
later refresh, at the substrate median. The median calibration gap
was .08416. Final query or repair choices changed in .74% of those
lives. The no-write comparison preserved the count-only reduction.
The protocol was frozen at `7515f0b0`.

| Shifted policy | Joint utility | Query utility | Fault Brier | Unrefreshed calibration MSE | Write rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cue-aware allocator | .93331 | .98629 | .22160 | .15168 | 28.03% |
| Context-only allocator | .93330 | .98630 | .22081 | .15164 | 28.91% |
| Innovation threshold | .93280 | .98609 | .21998 | .14462 | 45.21% |
| Always write when offered | .93323 | .98566 | .21829 | .13636 | 50% |
| Skip the write | .92994 | .98594 | .23154 | .18466 | 0% |

The cue-aware allocator missed the joint value gate in all eight
substrates under both laws. Reflecting the cue at the controller
input changed 40.43% of eligible shifted write decisions and
passed the full causal value gate in three of eight. The paired
median joint gain against the strongest prospective comparison
was −.00028 under shift.

Both orders use the same total powered exposure and the same
midpoint measurement opportunity. The physical rewrite resets
the affected coordinate's previous exposure before the remaining
wear. The measured order effect is specific to this changed
physical state. It leaves the question of when to use the cue to
choose the write open.

In a secondary paired comparison, always writing when offered
beat skipping on the combined score in seven of eight shifted
substrates. Its paired median gain was .00329 after charging the
write. On offered lives without a later refresh, the median fault
Brier improved by .02707. The evidence supports the physical
update as a useful option, with weaker evidence for the learned
choice of when to use it.

[Frozen protocol](P6ZO_MIDPOINT_COUPLED_UPKEEP_PROTOCOL.md) ·
[Full report](../lab/p6zo_midpoint_coupled_upkeep/discovery/REPORT.md)
