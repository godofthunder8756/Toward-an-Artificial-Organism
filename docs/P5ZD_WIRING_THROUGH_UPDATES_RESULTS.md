# P5zd wiring through recurrent updates

2026-12-02. **DISTRIBUTED MAINTENANCE PASSES PROPAGATION**. Spreading the
same 96 amplifier writes across the three intervening GRU updates raised
the rate at which an early map swap changed the next map. DISTRIBUTED
cleared the propagation criterion in 8/8 substrates. GATED cleared
the same gain against BURST in 8/8 and the incremental criterion
against DISTRIBUTED in 0/8. All three missed the full recurrence gate
(0/8 each). The protocol was frozen at `03fa0f86`.

| Timing | Median intermediate carrier MSE | Median change to next map | Median repair flip | Median report flip |
| --- | ---: | ---: | ---: | ---: |
| Burst | .0039 | 29.15% | .63% | .19% |
| Distributed | .0394 | 59.33% | 2.59% | 1.17% |
| Distributed with gate retention | .0362 | 58.94% | 2.39% | 1.37% |

Each comparison uses the same early and late learned routers, matched
state and observations, and equal work. The common-input state and
second proposal were identical between the first swap and the
second-map rescue before applying the rescue. This isolates the second
map's effect on the two frozen decisions. A second map change was
much easier to cause when upkeep was distributed, and the later
decisions remained comparatively stable.

Median agreement with both intact decisions was 90.60% for BURST,
85.85% for DISTRIBUTED and 83.22% for GATED. The distributed schedule
increased causal transmission to the second router under the
intervention and reduced normal decision fidelity in this diagnostic.
It can expose the first map's effect by both maintaining connected
coordinates and withholding upkeep from other coordinates during the
new observations. The study does not attribute its advantage to
preserving the original content alone.

Validity (.90) and the separate propagation outcome (.55) passed.
The joint recurrence outcome (.30) missed. The evidence applies to
common-input replay with frozen heads on 8,192 newly collected intact
lifetimes. It does not measure deployment payoff. Four CPU workers
took 27.59 seconds. The archived fits, interventions and reports
replayed exactly.
