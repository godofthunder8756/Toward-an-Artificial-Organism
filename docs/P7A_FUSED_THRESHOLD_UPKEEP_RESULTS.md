# P7a simple selective upkeep transfers under shift

The fused threshold reduced net maintenance loss against the forced
write, forced skip and coin policies by the registered margin in 5/8
matched and 7/8 shifted substrates. The stronger comparison with an
independently trained raw-ADC threshold passed in 5/8 matched and 4/8
shifted substrates. The causal substitution gate passed in 5/8 under
each law.

| Paired net maintenance gain | Matched | Shifted |
| --- | ---: | ---: |
| Against always writing | .003651 | .002628 |
| Against never writing | .001874 | .008324 |
| Against the development-rate coin | .002543 | .007216 |
| Against the same threshold with raw ADC substituted | .000738 | .001164 |
| Against a separately optimized raw-ADC threshold | .001054 | .000709 |

Under shift the fused threshold spent on 29.94% of eligible lives at
the substrate median, compared with 44.95% for the independently fit raw
threshold. Replacing the estimate at the original cutoff changed 14.72%
of eligible shifted writes at the paired median. Raw target MSE and
legacy value are reported separately. The gain relative to always
writing is a tradeoff at the declared `.006` score price. Under shift,
the fused threshold's unpriced target MSE is .001316 higher than
always writing and .000440 lower than the trained raw threshold at
paired medians.

The fused threshold was frozen on the same matched development data as
P6zz. The new runtime reproduced its exact cutoff and re-estimated the
raw threshold from identical physical training branches. The results
come from fresh offset panels on the existing eight substrates. They
support useful selective spending under shift, with bounded evidence for
the specific fused estimate as the source of that advantage over equally
calibrated raw sensing. The design was frozen at `bb52260f`.

[Frozen protocol](P7A_FUSED_THRESHOLD_UPKEEP_PROTOCOL.md) ·
[Full report](../lab/p7a_fused_threshold_upkeep/held_out/REPORT.md)
