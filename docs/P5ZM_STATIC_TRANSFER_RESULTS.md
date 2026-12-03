# P5zm localization of improved static maintenance

**LATER RECURRENT UPDATES PASS THE LOCALIZATION GATE.** Swapping the
later cell to its acquired weights clears the three-point margin in
6/8 substrates with the acquired intermediate state held fixed.
Changing only the stored state clears its criterion in 2/8 with
the later cell held frozen. The design was fixed at `74291cf1`.

| Intermediate carrier source | Recurrent cell after late wear | Median joint agreement |
| --- | --- | ---: |
| Frozen | Frozen | 77.52% |
| Frozen | Trained under static wiring | 87.77% |
| Trained under static wiring | Frozen | 78.85% |
| Trained under static wiring | Trained under static wiring | 95.10% |

The stagewise median paired gains are +1.21 points from replacing
the early state with the frozen later cell held fixed, and +7.22
points from replacing the later cell with the trained early state
held fixed. Each choice uses the same original heads, later
observations, physical write budget and static addresses. The
fully trained configuration exactly reproduces its prerecorded
heads. Median energy in the protected subspace before late wear
is 24.21% for the frozen state and 25.85% for the trained state.
Energy alone is a descriptive measure.

The result localizes part of the benefit to processing the
maintained state together with subsequent observations. The two
trained stages can also contribute jointly. This test grants no
new need for state-dependent routing or credit for live payoff.
Every crossed result and all 32 equal-width comparisons replayed
exactly from `lab/p5zm_static_transfer/audit/`.
