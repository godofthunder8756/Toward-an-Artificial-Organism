# P5r a learned memory estimate at two live decisions

2026-12-02. **USEFUL_DUAL_ACCESS_DISCOVERY**. Seven of eight preselected
substrates passed the joint choice and payoff gate. The design at
`f9688f37` was committed before data collection. The intervention used
intact controller states from independent development trajectories, each
matched to the recipient's complete observed post-repair suffix.

| Measurement | Substrate median | Positive agents |
| --- | ---: | ---: |
| Repair choices changed under the same-history swap | 33.94% | 8/8 |
| Clear-probe report choices changed under the same-history swap | 7.69% | 8/8 |
| Total payoff loss when swapping at repair | .11255 | 8/8 |
| Slot 11 payoff loss when swapping at report acceptance | .02002 | 8/8 |
| Shared policy gain over suffix-only policy | .14209 | 8/8 |
| Shared policy gain over full-history linear policy | .03638 | 5/8 |

Seed 6302 scored positive payoff gains under both comparisons. Its
same-history report change was 1.99%, below the predefined 2.5% choice
margin. Validity (.95 prior), dual use (.65) and joint value (.35) passed.
State matching used context and no target or latent class. Median distance
was .07569 in normalized suffix coordinates. All donor states were within
GRU coordinate bounds. The match approximates the relation of the state
to other aspects of the recipient's trajectory.

## Functional result

One acquired temporal state supplied two live decisions with different
inputs and consequences. The earlier decision changes repair and forfeits
a scheduled trial when selected. The later decision can release or
withhold the actual candidate report, whose content comes from the base
agent. It sees the repair choice and remaining eligibility at the probe.
Swapping only the input to either decision alters that decision, while
estimated utility comes from running the corresponding policy in the
world. Whole donor batches are paired because peers can affect damage.

The acceptance head and its connection are fitted and supplied by the
experiment. The carrier was learned for repair, then held fixed when the
second head was fitted. The linear full-history system remains a strong
alternative. Q-EXIST, Q-CAUSE and bounded Q-VALUE support useful dual
access in this assembly. Q-LEARN of the second readout is separate from
learning when or where to broadcast. This addresses part of N2 and the
Layer 3 hypothesis. It does not establish a workspace, active
maintenance of the shared state, or the ACO conjunction.

The next study removes the retained raw-prefix input at deployment and
tests live recurrence through repair. This applies even if a simpler
estimator can realize the same roles.

## Evidence

Each of the eight substrates has 24 developmental and 16 held-out donor
batches per live policy. All study arms met validity. Fresh collection
and evaluation took 157.28 seconds with four CPU workers. Twelve focused
tests passed before collection. All 40 decision and report replays matched.
Use `python run_p5r_consumers.py --verify`
from `lab/` to replay the saved evidence. All variables concern the
simulated system. Operator control remains outside its world.
