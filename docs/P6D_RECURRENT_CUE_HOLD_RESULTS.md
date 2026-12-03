# P6d rank-one hold across recurrent writes

**CUE RETENTION GATE MISSED IN 8/8. COEXISTENCE CHECK PASSED
IN 8/8.** Holding the learned fourth-cue direction during
updates five and six produces only a small gain after the
remaining wear. The design was frozen at `7bd3d82f`.

| Update rule | First cue AUROC | Fourth cue AUROC | Mismatch with the unchanged update's original decisions |
| --- | ---: | ---: | ---: |
| Refit existing readouts | .9843 | .5327 | 0.00% |
| Hold randomly chosen direction | .9799 | .5274 | 1.22% |
| Hold learned fourth-cue direction | .9854 | .5493 | .49% |

All three use the same carrier width, upkeep budget and learned
contact selectors. The learned hold preserves the projection of
the already-worn input to the recurrent cell. Intervening in the
write does not protect that direction during the adjacent wear
steps. None meets the original joint N2/N4 consumer criterion.

An exploratory readout of the held projection alone gave median
fourth-cue AUROC of 1.0 at arrival, .5745 after update six and
.5327 after late wear just before the fault. Under the unchanged
update, the same projection scored .5443 and .5100 at the latter
two checkpoints. This descriptive check leaves open protection
of the direction through both recurrent writes and wear.
The preregistered direction fits, checkpoints, readout swaps and
summary replayed exactly.
