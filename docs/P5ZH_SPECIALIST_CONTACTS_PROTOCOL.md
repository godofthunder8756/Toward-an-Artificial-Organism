# P5zh consumer-specific maintenance contacts

Test whether two consumers of the same live representation benefit from
different maintenance priorities. Keep the 24-coordinate carrier, six
powered contacts, 192 writes across both intervals, distributed first
schedule and frozen consumers. Replace the late menu of 32 maps with a
learned controller that can assemble its six contacts from coordinates.
The first router remains frozen from P5zd.

## Development

Use archived P5r development trajectories. Evaluate late maintenance
after ordinary and yoked early-map assignments at distributed timing.
Evaluate 96 balanced six-contact training masks made by cyclic shifts
of four random templates from a fixed generator, seed 82101. Each
coordinate appears in 24 masks. On matched observations compute P5zc
decision loss separately for repair and report. A coordinate's target
is mean loss without that coordinate minus mean loss with it, marginal
over that training set of masks. Fit both targets from the same carrier
with the same standardized linear and square features and prior ridge
penalty. Future observations are used only to label training contrasts.

The two contact banks each contain 12 coordinates. Rank coordinates
by the difference between the consumers' normalized mean absolute
marginal effects. Assign the first 12 to repair and the rest to report.
The late SPLIT controller assigns three contacts from each bank using
only the scores for its corresponding consumer. POOL uses the mean
of both scores and selects six contacts freely. SHARED scores both
banks with the pooled objective but has the same three-per-bank
restriction. FIXED uses the training-best static set among the 96
training masks and the two sets ranked by population marginal means.
CATALOG uses P5zd's original late router. All routines obey the same
six-contact budget. Both heads read the same resulting carrier.

## Held-out replay

Collect fresh intact world observations from tags 82100–82107 on the
eight inherited substrates. Use exact fixed-context replay through
the original GRU and frozen heads. In paired interventions, swap only
the input to the repair or report selector with a donor from the same
batch. Verify the other bank and original recipient state remain
identical. The FULL early assignment also has a yoked-early and a
late-map rescue comparison. Compare the split and shared objectives
under both single-bank interventions. As in P5zd, fix the report's
repair choice using the intact reference. No deployment payoff is
inferred from these matched observations.

The registered specialist gate requires repair flip .03 under
repair-only swap, report flip .02 under report-only swap, and
at least .01 greater effect from the corresponding selector than
from the other selector on each consumer. Require six of eight
substrates with exact audits. Report how often the pooled-objective
control also passes the same gate. Value is separate: require SPLIT
to improve joint hard-decision agreement by .01 over both FIXED
and CATALOG in six substrates. Also report SPLIT against POOL and
SHARED, and score the original P5za recurring-cycle gate with first
map swap and second map rescue. Priors for validity .90, selective
specialist gate .55, bounded value .35 and recurrence .30.

| Admission | Answer |
| --- | --- |
| Q1 | Test N2 and the link from N5 upkeep to functional availability. |
| Q2 | Does separately scoring maintenance contacts enable selective effects on both users of one shared carrier? |
| Q3 | Failure of either matched selectivity margin, validity or replication count. |
| Q4 | A pooled objective with the same bank constraints, a free pooled selector, the static matched work and the original catalog. |
| Q5 | Equal-work timing improved topology propagation and constrained subsequent choice capacity. |
| Q6 | Translate the frozen controllers and input-specific interventions into live behavior. |
| Q7 | Identify whether continuous influence is absent, choices are insensitive, or pooled salience suffices. |
| Q8 | Existing live carrier and heads, learnt address selectors and matched replay. |
| Q9 | Engineering discovery of functional selectivity. |
| Q10 | The architecture still supplies both consumer roles, task feedback and maintenance timing. |
| Q11 | Tests joint Layer 0/3/4 dependencies. |
| Q12 | Work limits, original state and heads are supplied. |
| Q13 | Distinguishes separate maintenance priorities from a generic pooled quality signal. |

Q-EXIST covers distinct available changes. Q-LEARN covers conditional
contact scoring. Q-CAUSE swaps only selector inputs. Q-NECESSITY/VALUE
uses the registered matched competitors. All variables are simulated.
