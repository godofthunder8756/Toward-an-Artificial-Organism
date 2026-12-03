# P6r a matched reduction under one-dimensional drift

**THE INVARIANT MEETS ITS EQUIVALENCE RULE IN 6/8 MATCHED
AND 8/8 SHIFTED SUBSTRATES.** Summing the two sensor values
cancels their opposite additive offset. It uses the same
raw readings and drops from two restored directions to one.
The Calibrated sensor superiority gate passes in none.
The design was frozen at `0a3a6817`.

| Shifted sensor | Overwrite / erasure AUROC | Equal-weight query and legacy mismatch |
| --- | ---: | ---: |
| Retained calibration | .6957 / .7537 | 3.223% |
| Same-readings cancellation | .9016 / .9537 | 2.637% |
| One stable reference | .8741 / .9118 | 2.555% |
| Extra reference in an existing payload slot | .9180 / .9820 | 2.425% |

The cancellation arm keeps the late payload identical.
The reference comparators assume a directly readable zero.
The extra-reference variant pays for it by giving up one
payload contact. Both test laws retain the original single
offset direction. This reduction leaves the P6o causal
effect intact and limits its necessity to contexts where
the calibrated route is used. The matched geometry,
reinstatement constraints and scores replayed.
