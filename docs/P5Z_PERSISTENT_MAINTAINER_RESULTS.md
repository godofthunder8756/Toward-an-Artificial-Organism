# P5z persistent state-dependent maintenance routing

2026-12-02. **MAINTAINER_CYCLE_GATE_NOT_MET**. Two of eight substrates
met the joint cycle criterion, with six required. Seven of eight passed
the separate readout-fidelity gate. The design and decision rule were
frozen at `c046323e` before the eight fresh paired batches per arm.

| Measure | Substrate median |
| --- | ---: |
| Map changes after swapping the input to the router | 54.00% |
| Repair flips under common context | 8.59% |
| Clear report-release flips at a common repair action | 2.52% |
| Late carrier MSE, persistent route versus one-tick pulse | .07577 |
| Gain in normalized repair error over halted upkeep | .24306 |
| Gain in normalized report error over halted upkeep | 6.04603 |
| Live slot 10–17 payoff difference over halted upkeep | +.02441 |
| Live payoff difference over fixed maintenance | +.01074 |
| Live payoff difference over yoked maintenance | +.01563 |

The maintainer uses six amplifiers with 96 writes per interval. In the
yoked arm, another intact carrier determines the map while the current
carrier is held fixed at the intervention. Restoring its own map
reproduces the late state and both live outputs exactly, including
payoff. The pulse arm has the same first maintenance tick and the same
number of total writes as FULL. Later carrier states diverge when the
pulse switches to the fixed map. These results identify the routing and
persistent-maintenance links in this apparatus. The joint behavioral
effect is heterogeneous, and one learned router always selects the same
map. The separate fidelity gate measures closeness to the intact head
outputs on the same subsequent observations. It does not equate a given
change in a logit with a change in the corresponding decision.

An exploratory exact replay of all four maps on the held-out context
finds four substrates where an arbitrary topology selector cannot bring
both flip rates to their required margins. Two have too little report
movement and two have too little repair movement. The maximum share
of lives with a map-dependent decision is 31.10% for repair and 15.88%
for clear reports at the substrate median. Across substrates, the median
both-decision agreement is 76.02% for the learned router, 82.03% for the
best fixed map chosen retrospectively, and 89.55% for a hindsight
selector. The latter two figures use held-out labels or future context.

Validity (.90 prior) and separate fidelity benefit (.35) passed. The
joint cycle criterion (.55) missed. The maintainer and wear process are
supplied. A conventional stored mask and amplifier update can
implement the same mechanism. The study gives partial causal evidence
for ACO N5 in the live carrier and leaves its reliable recurrence open.

All 56 arms were replayed exactly, including router fitting, amplifier
writes, frozen head outputs, scores and report. Four CPU workers took
89.18 seconds for 57,344 simulated lives. Artifacts and the exploratory
audit are in `lab/p5z_maintainer/discovery/`.
