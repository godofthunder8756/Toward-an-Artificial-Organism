# P6p learned calibration timing in recurrent replay

**COMPARATIVE MARGIN MISSED IN BOTH ACCESS LAWS.** The
factored rule uses damage evidence and expected port access
to allocate one timing token. The two-threshold rule has
slightly lower median error. The design was frozen at
`e1607d91`.

| Scheduler | Matched calibration MSE | Shifted calibration MSE |
| --- | ---: | ---: |
| Factored expected loss | .01616 | .04286 |
| Direct joint ridge | .01623 | .04292 |
| Two residual thresholds conditioned on port signal | .01569 | .04258 |
| Damage-only | .01643 | .04379 |
| Inherited threshold | .01825 | .04741 |
| Always save the token | .04615 | .08627 |
| External paired hindsight | .00993 | .02473 |

The paired median reductions over the strongest restricted
control are .00036 and .00111, below the .004 margin in all
eight substrates. Swapping damage evidence alone changes
47.40% of matched-law choices at the median. Swapping only
the port cue changes 9.11%. The effects transfer to the
shifted law. The token is charged in every policy, with
unused remeasurement capacity charged to dummy loads.
Both physical outcome branches, fitted timing rules and
the cue interventions replay.
