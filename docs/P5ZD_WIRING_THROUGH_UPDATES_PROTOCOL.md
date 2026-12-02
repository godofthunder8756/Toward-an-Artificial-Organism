# P5zd maintenance wiring through recurrent updates

Engineering diagnostic for ACO N5. P5za found that the difference
caused by an early maintenance map shrank across the next three GRU
updates. This study tests whether coordinating active maintenance with
those updates preserves the causal effect and carries it into the next
maintenance decision. Wear, the set of 32 six-contact maps, readout
weights and total amplifier writes follow P5zc.

## Interventions

The early router reads the carrier after probe 3 and assigns six
contacts. Holding that assignment across probes 4–6, compare three
dynamics with 16 wear ticks and 96 powered writes:

| Dynamics | Wear and update rule |
| --- | --- |
| BURST | All 16 ticks before probe 4. Ordinary updates at probes 4–6. |
| DISTRIBUTED | Four ticks before each of the three updates and four after the last update. Ordinary GRU update. |
| GATED | Same distributed wear and physical budget. During an ordinary update, connected coordinates receive 25% of the standard increment. This changes how the existing state write is computed. No saved carrier or separate state is read. |

After probe 6, a common trained second router selects another map from
the current carrier. All three dynamics then use 16 ticks and 96 writes
with that map, before the frozen consumers receive the same later
observations. In YOKE replace only the input to the first router with the
intact initial carrier from another life in the same batch. In RESCUE
use that same altered history but override its second choice with the
map selected in FULL. FIXED uses the best static early map from the
shared development targets and the best late map for that dynamics on
the corresponding fixed early histories. Both train on the same readout
labels. Report work in amplifier writes. GATED adds arithmetic to the
existing GRU update.

## Training and held-out scoring

- Use P5r development histories only. Use the archived P5zc
  decision-trained late router as a fixed development reference. At each
  early state evaluate every first map under all three dynamics. Fit
  one shared first router to the mean decision-preservation loss of
  the reference continuation across the dynamics. Use the inherited
  ridge fitter and both-decision objective. Keep the best constant
  early map for the fixed rival.
- Refit a shared second router on the intermediate states generated
  by the learned and yoked first maps under each of the three dynamics.
  Balance the six resulting sets. Supply the paired outcome for every
  second map, using P5zc's loss with matched later observations.
  Develop fixed late maps separately under the fixed early map.
- Collect fresh intact trajectories in the row-local simulator with
  world tags 81900–81907 on the eight inherited substrates. Replay
  the interventions on the actual frozen carrier and heads using the
  same downstream observations throughout. Archive the input worlds
  and cross-arm traces. These are common-input causal effects, with no
  claim about live environment payoff. The report uses the intact
  repair flag on all interventions.

Primary credibility requires all traces and equal work, identical early
maps across dynamics, and an identical altered intermediate state and
proposal for YOKE and RESCUE. Score recurrence separately for each
dynamics using P5za's original five margins (first map change .10,
intermediate MSE .002, second proposal change .10, repair choice flip
.05, clear report choice flip .025). Six of eight seeds are required.
For a separate propagation result, require a gain of at least .05 in
the rate of second map changes relative to BURST in six of eight.
GATED must also clear that comparison against DISTRIBUTED for a gate-specific
result. Record agreement against FIXED and differences in intermediate
carrier MSE. Expected probabilities are .90 for all audits, .55 for
propagation support in at least one changed dynamics, and .30 for a
joint recurrence pass. This is a diagnostic, with live-deployment
replication on new worlds needed for behavioral credit.

| Admission | Answer |
| --- | --- |
| Q1 | Test the recurrent carrier–maintainer relation in ACO N5. |
| Q2 | Does distributing active wiring or coupling it to the recurrent write preserve influence on the next topology and both consumers? |
| Q3 | The single-component, joint and propagation gates can fail independently. |
| Q4 | Shared first and second learned routers match information and experience. BURST matches total work, DISTRIBUTED isolates timing from gate retention, and FIXED controls persistent scheduled upkeep. |
| Q5 | The P5za intervention effect attenuated before the second routing window. |
| Q6 | A propagation pass merits an independent live test of the same frozen dynamics. |
| Q7 | A miss localizes the limit to either retention, selection or consumer influence. |
| Q8 | Frozen live carrier and two heads under controlled replay of fresh observations. |
| Q9 | Mechanism and engineering discovery. |
| Q10 | Short episodes with two configurations, an externally specified gate, and six supplied contacts. |
| Q11 | Interaction of Layers 0, 3 and 4 within one lifetime. |
| Q12 | Hard capacity, timing, architecture, candidates and teacher labels remain supplied. |
| Q13 | Directly separates ordinary contraction, wear timing and wiring-dependent integration. |

Q-EXIST implements the dynamics. Q-LEARN tests common offline routers.
Q-CAUSE intervenes on both maps. Q-NECESSITY/VALUE uses matched schedules
and static maintenance. All quantities are simulated.
