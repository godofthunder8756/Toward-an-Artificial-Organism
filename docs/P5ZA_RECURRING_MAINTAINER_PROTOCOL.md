# P5za recurrent maintenance reconfiguration

Engineering discovery. P5z inserts a maintenance interval before either
consumer acts. P5za asks whether the early connection map changes the
later representation's own choice of maintenance map, and whether that
later choice affects the two downstream consumers. This tests two rounds
of the proposed ACO N5 relation in one lifetime.

## Apparatus

Use P5z's decay, amplifier bank and consumers. The first sixteen-tick
interval runs immediately before probe 4. Its input is the learned
carrier after probe 3. Process probes 4–6 normally. The second sixteen-tick
interval precedes the repair marker. It sees the resulting carrier after
probe 6. Online routing reads only each interval's current carrier. Both
intervals have 96 scheduled amplifier writes in every paid arm.

For development, reconstruct each P5r training trajectory before probe
4. Cross four first maps with four second maps by rolling the frozen
carrier forward through the same middle observations. Score the same
normalized head errors as P5z. Fit the first router on each initial
carrier with targets equal to each first map's minimum downstream loss
over second maps. Fit the second router on all resulting intermediate
carriers using their downstream losses by second map. Both routers use
P5z's ridge feature map and penalty. The fixed pair minimizes average
loss over all 16 pairs in that same development set.

## Fresh live interventions

Use the same eight inherited substrates and tags 81600–81607. All arms
share the row-local world. The offline common-input audit fixes suffix
observations and the report's repair flag, as in P5z. Report live payoffs
separately.

| Arm | First map | Second map |
| --- | --- | --- |
| FULL | First router | Second router |
| INTACT | No wear or upkeep | No wear or upkeep |
| HALT | Wear, upkeep halted | Wear, upkeep halted |
| FIXED | Fixed pair's first map | Fixed pair's second map |
| HOLD | First router | Keep first map |
| SWAP_FIRST | First router receives another intact life’s first carrier | Second router receives own altered current carrier |
| RESCUE_SECOND | Same first intervention as SWAP_FIRST | Compute the new proposal, then reinstall FULL’s second map |

Yoke first inputs with a within-batch derangement, with the same rate and
budget in both intervention arms. Save both proposal and installed map
separately. FULL and SWAP_FIRST must match in initial state and context.
SWAP_FIRST and RESCUE_SECOND must have identical intermediate states and
second proposals before the latter intervenes directly on that map.
Substituting the original second map can either improve or impair
decisions in the altered representation. Measure both readouts,
carrier state and payoffs. Reference and treatment prices are equal.

### Frozen decision

Discovery requires six of eight seeds to satisfy all four criteria:
at least 10% of first maps change, intermediate carrier MSE between
FULL and SWAP_FIRST is at least .002, at least 10% of second proposals
change, and intervening on the second map in the changed histories
alters repair and report decisions by at least 5% and 2.5% under the
same readout context. Audit equal paired initial states and costs, exact
donor and proposal replay, and equal pre-second states for the second
map intervention. Treat any audit failure as unresolved. Prior .90 for
validity and .45 for the joint result. Report head fidelity and live
payoff against FIXED, HALT and HOLD. These do not determine cycle credit.

| Admission | Answer |
| --- | --- |
| Q1 | ACO N5 across two successive maintenance intervals. |
| Q2 | Does a causal change to the first configuration propagate through the carrier into its next configuration and then into two consumer outputs? |
| Q3 | The registered matched-state and output gates can defeat the conclusion. |
| Q4 | Fixed pair and hold-first rivals have matched protected width, writes, observations and development access. A stored address mask can implement the same routing. |
| Q5 | P5z's topology is installed only once. |
| Q6 | A pass supports testing recovery under wear over longer lives and learned allocation of a replenishing common budget. |
| Q7 | A miss localizes the limiting link without moving the margins. |
| Q8 | Reuse one live GRU carrier and two versions of the same ridge router. |
| Q9 | Engineering discovery of a recurrent causal relationship. |
| Q10 | Bounded role under supplied wear, interface and timing. |
| Q11 | Tests a Layer 0/3/4 interaction across multiple intervals. |
| Q12 | The machinery, choice set and resource envelope are supplied. |
| Q13 | Distinguishes one-shot selection from a persistent effect through current state on a later reconfiguration. |

Q-EXIST uses the implemented dynamic maps. Q-LEARN uses the paired
development targets. Q-CAUSE cuts both links at distinct times.
Q-NECESSITY/VALUE tests the simpler stable and fixed-pair routes.
All variables are simulated and each episode has a fixed horizon.
