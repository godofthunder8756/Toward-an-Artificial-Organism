# P5zq contact depletion as an endogenous constraint

Test whether a maintenance choice reorganizes future feasible
maintenance. Preserve the P5zn original carrier initialization,
late basis, frozen heads and two 96-write powered intervals.
Each lifetime begins with 24 charged contact addresses. First
availability is the same random 12-of-24 draw. Each chosen first
address depletes its charge and cannot be used at the second
interval. Independently sample an 18-of-24 late permission mask.
Effective late availability is that mask with all six depleted
addresses removed. There are always at least 12 usable addresses.
Addresses are shared resources across the early and late circuits,
which apply them in the original and functional bases respectively.
Both circuits read only current contact availability and the signals
specified in P5zn.

Train STATE, AVAILABLE and PRIORITY with the same common-input
target, optimizer, number of epochs and data as P5zn. Because late
feasibility is discrete, use ordered sampling without replacement
from Gumbel-perturbed early scores during training. Use the score
function of the ordered draw with per-minibatch centered per-life
loss as baseline. Backpropagate the readout loss through the recurrent
states and the late straight-through choice. Test greedily. Pair all
permission masks and Gumbel streams during development, with identical
initialized carrier and selectors per substrate. This is offline
teacher-supervised learning on simulated observations. It supplies no
future mask to either selector.

Use matched intact observation trajectories from fresh tags
82800–82807. In YOKE alter the first selector's input with the
paired donor and apply its selected early map to the recipient.
In RESTORE_RESERVE use the same altered state but replace the
six depleted addresses with the depleted addresses from the ordinary
STATE life, before evaluating the late map. In RESTORE_SIGNAL keep
the altered history and reserve and send the intact intermediate
carrier to the late selector. Those two interventions spend the
same number of writes as STATE. Restoring the reserve substitutes
the identities of the depleted addresses and preserves the total
charge. Both restores leave the affected intermediate signal on the
path to the actual readouts. HALT applies late wear with zero late
power after the ordinary first choice.

Require all masks and work audits and exact matching of the altered
carrier among the two late restoration arms and YOKE. The primary
retention gate is .01 joint agreement over both STATE-blind controls
in six of eight. Separately apply the original P5za joint cycle
criterion to restoring the reserve and to restoring the selector
signal. For the reserve criterion use the first-map change, actual
matched intermediate-state shift, late installed-map change, and
repair and report choice differences between YOKE and RESTORE_RESERVE.
Report both resources and decision effects. Priors .9 validity,
.45 relative retention, .40 reserve-path joint, .30 signal-path joint.
Matched-context choices do not measure live deployment payoff.

| Admission | Answer |
| --- | --- |
| Q1 | Test a causal path from the carrier to its own future available maintenance. |
| Q2 | Does coupling the scarce reserve to the first maintenance map carry downstream influence into both decisions? |
| Q3 | Either preserved-reserve or preserved-signal intervention can fail the registered cycle criterion. |
| Q4 | Availability-only and fixed-priority controls amortize the same endogenous constraint under matched feedback and resources. |
| Q5 | P5zn's externally moving contact sets allowed both simpler controls to match state routing. |
| Q6 | Test the coupled reserve and learned selectors during live behavior. |
| Q7 | Trace whether either mediator changes choices or only availability bookkeeping. |
| Q8 | Existing GRU, two legal selectors and a simulated per-address reserve. |
| Q9 | Engineering discovery on frozen downstream objective. |
| Q10 | Supplied charge law, work timing, readouts, role and masks. |
| Q11 | Layers 0/3/4 with a recurrent relation between upkeep actions and later resource feasibility. |
| Q12 | Feasibility and charge mechanics are supplied. |
| Q13 | Separates policy reliance on a previously changed reserve from reliance on altered stored content. |

Q-EXIST is the coupled simulated reserve. Q-LEARN uses actual
discrete effects during development. Q-CAUSE restores the two
mediators separately. Q-NECESSITY/VALUE retains the acquired
matched controls. All variables are simulated.
