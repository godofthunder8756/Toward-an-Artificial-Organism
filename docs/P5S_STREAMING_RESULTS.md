# P5s live recurrent evidence through repair

2026-12-02. **NOT_DEMONSTRATED** under the dual-choice and joint-value
gate. The frozen design is `33ea9f7c`. The live controller reproduced
the two original decision paths in all eight substrates without
reconstructing the full history. The two-probe suffix was still supplied
to the acceptance head. External audit telemetry was separate.

| Measurement | Result |
| --- | ---: |
| Maximum state discrepancy versus original prefix replay | 4.18e-7 |
| Decisions differing from original replay | 0 |
| Median repair choice flip on a carried history with state reset | 32.36% |
| Median report choice flip on a carried history with state reset | 3.74% |
| Agents crossing both choice margins | 4/8 |
| Median summed payoff gain of live carry over actual reset | +.12174 |
| Agents with positive payoff gain over reset | 8/8 |
| Median summed payoff gain over skipping the repair-token update | +.00977 |

The dual-use and value gates required six substrates. Although the
median report change exceeded the 2.5% threshold, four substrates
had less than 1% direct report change. Overall payoff declined under
reset in all eight. This whole-policy decline can reflect repair-mediated
changes to later observations and memory reliability, even when the
report readout itself often takes the same choice. It should not be
read as uniform dependence by both consumers on the pre-repair prefix.

P5r established useful dual access under intact-state substitution.
P5s cuts only the earlier portion of the live carrier. Those are different
interventions. Later observations and state updates can compensate for the
earlier cut. The repair-token omission produced much smaller, mixed total
effects. The live implementation establishes Q-EXIST without raw prefix
readback. It inherits learning from P5p and P5r. The state-cut experiment
bears on Q-CAUSE and Q-VALUE with the limits above. The live carrier still
holds a numerical value by primitive persistence between updates. ACO N1
requires an active paid process.

All 24 arms passed technical validity and reproduced their measures and
report on replay. Twelve paired batches per arm and substrate used fresh
trajectories, for 36,864 simulated lifetimes. Four CPU workers took 58.37s.
Fourteen related tests passed. Replay from `lab/` with
`python run_p5s_streaming.py --verify`. Only simulated variables were used.
