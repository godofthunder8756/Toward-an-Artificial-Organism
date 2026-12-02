# P5zc maintenance routing trained around both decision boundaries

Engineering discovery. The P5z four-map audit found that the learned
logit-trained router preserves both intact decisions less often than
the best static map at the median, even where scalar head fidelity
improves. Test whether a direct decision-preservation target improves
maintenance and exposes bilateral causal influence. Use P5zb's 32
address maps, six amplifiers, work schedule, frozen consumers and ridge
fitter. Use fresh world tags 81800–81807.

The offline action target is a mismatch with the intact decision at
the frozen repair threshold and at the report threshold separately
under both repair choices. Average the two report penalties and weight
their mean equally with repair. Add .05 times the standardized squared
head error clipped at one as a tie breaker per output. Use identical
training trajectories for a logit-only reference, with the original
P5zb objective. Its learned policy is also run live on the same test
worlds. The complete P5z interventions and frozen cycle rule apply to
the decision-trained router.

An additional development-to-test rule asks for an improvement in
matching both intact decisions on at least .01 of clear test lives
relative to the logit-trained reference, and an improvement of at
least .01 over the strongest fixed or yoked comparator. Repair and
report agreement must each lose no more than .01 relative to the
logit-trained reference. Require six of eight seeds. Agreement for
the report uses the intact repair flag in all arms. Compare live
payoff descriptively. The reference needs the same initial state,
suffix, wear and work as the decision-trained learner. Validity prior
.90, hard-agreement prior .40, and joint cycle prior .45.

| Admission | Answer |
| --- | --- |
| Q1 | Test bilateral use of a maintained representation under a specified cycle. |
| Q2 | Does learning to preserve both downstream action boundaries outperform learning to preserve logits under matched routing capacity? |
| Q3 | The registered held-out decision, independent intervention and technical gates. |
| Q4 | Refit the same router with the original objective and use the same fixed and matched yoke comparators. |
| Q5 | P5z separates strong readout fidelity from weak decision effects. |
| Q6 | A pass supports a decision-relevant objective for subsequent recurring configurations. |
| Q7 | A miss calls for tracing consumer signal or learning the maintainer's contacts under repeated wear. |
| Q8 | Existing apparatus with one changed offline loss and one extra live arm. |
| Q9 | Engineering test of maintainable use by two consumers. |
| Q10 | Both consumers, thresholds, topology candidates and active capacity are supplied. |
| Q11 | Tests an architectural Layer 0/3/4 dependency. |
| Q12 | Supplied resource envelope, timing and offline improvement teacher. |
| Q13 | Distinguishes fitting well-scaled logits from preserving actual downstream choices. |

Q-EXIST and Q-CAUSE use the persistent routing and intervention protocol.
Q-LEARN and Q-NECESSITY/VALUE use the new objective, held-out outcomes
and matched comparisons. Only simulated fixed-horizon episodes are used.
