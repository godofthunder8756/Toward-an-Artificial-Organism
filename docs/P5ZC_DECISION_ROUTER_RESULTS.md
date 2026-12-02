# P5zc decision-trained maintenance routing

2026-12-02. **MAINTAINER_CYCLE_GATE_NOT_MET**. The decision-trained
router improves joint agreement with the intact agent in all eight
live comparisons against the logit-trained router. Four of eight pass
the registered agreement criterion against the logit and simpler
comparators, with six required. Three of eight meet the separate
behavioral cycle gate. The design was frozen at `6bfca0a3`.

| Measurement | Value |
| --- | ---: |
| Median change in both-decision agreement vs logit-trained routing | +5.28 percentage points |
| Median joint agreement advantage over strongest fixed or yoked policy | +4.69 percentage points |
| Median map change after routing-input swap | 84.77% |
| Median choice change after routing-input swap, repair | 6.49% |
| Median choice change after routing-input swap, clear report | 4.53% |
| Median live payoff difference vs halted maintenance | +.07422 |
| Median live payoff difference vs logit-trained routing | +.01563 |

The same-world logit reference uses the same fitter, topology bank,
maintenance capacity, development histories and frozen consumers.
The treatment changes the training objective. Report agreement in the
primary audit uses the intact repair action in both arms. Live payoff
was higher for the decision-trained router in six of eight substrates.
Repair agreement improved in every substrate. Report agreement lost
more than one point in two. The other two misses in the agreement gate
gained .58 points and zero points against their strongest simpler
rival. The separate logit-fidelity criterion passed in 5/8.

Technical validity passed (.90 prior). Registered hard agreement (.40)
and the cycle gate (.45) missed. The result shows that changing the
learning target can improve behavioral retention at a fixed topology
budget. It leaves open whether two consumers consistently depend
on the same state through repeated reconfiguration. The recurrent test
in P5za used the earlier map bank and learning objective. A subsequent
recurrence test should retain a matched logit and static reference and
measure where the first intervention's effect vanishes over subsequent
observations.

Four CPU workers took 106.58 seconds for 65,536 simulated lives.
Replayed both router fits, all archived maintenance outputs, direct
head effects, payoff summaries and reports exactly. Artifacts are in
`lab/p5zc_decision/discovery/`.
