# P6a separate world and integrity consumers

**SELECTIVE EXPERIMENTAL SWAPS PASS IN 6/8 AFTER ADAPTATION.
THE JOINT CRITERION PASSES IN 0/8.** The acquired carrier
supports delayed access to the first cue and internal-fault
detection. The fourth cue is near chance after adaptation.
The design was frozen at `ed9384e7`.

| Held-out median AUROC | Frozen carrier | Adapted carrier | Relevant simple control for adapted |
| --- | ---: | ---: | ---: |
| First ambiguity cue | .4956 | .9798 | .5006 |
| Fourth ambiguity cue | .5144 | .5080 | .5105 |
| Carrier overwrite | .7762 | .8310 | .4964 |
| Unseen carrier erasure | .7332 | .7587 | .4937 |

Both learned readers receive the full current carrier and the two
residual features. Swapping only the carrier raises the adapted
world loss by .1807 Brier at the paired median, while integrity
loss rises by .0006. Swapping only the residuals raises integrity
loss by .1609, while world loss rises by .0001. Four of eight
meet the joint integrity performance criterion. Zero meet the
two-query world performance criterion.

The original repair and report decisions change in 41.94% and
23.63% of held-fixed cases at the median after adaptation. The
report figure counts changes over all lives, with unavailable
reports masked. This is an interference diagnostic. The world
questions and integrity readout can be used to study separate
information needs, with sustained retention across multiple
observations and live deployment still open. All eight acquired
evaluation checkpoints and archived comparisons replay exactly.
