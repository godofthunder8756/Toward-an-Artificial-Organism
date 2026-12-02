# P5w independent damage and counterfactual feasibility

P5v tests deployment policies at the batch level. Its natural-damage rule
samples donor states from other active lives and consumes a variable number
of random draws, so those rollouts cannot serve as an individual outcome
table. This analytic and engineering diagnostic uses exogenous zero
replacement for base-memory damage to remove those dependencies.

On the same eight frozen substrates, use new offsets 500–503 (world tags
80900–80903). Run all three fixed routes and uniformly random route assignment.
Replace selected coordinates of the base GRU with zero on the original
natural damage events. Keep the wear hazard, event rates, selection masks,
carrier damage, route costs, learned weights, sensors and decision interfaces.
Use one fixed-shaped action-noise draw at every simulator step, shared by
the arms. Record all trajectories. Check identical pre-intervention states
and carrier masks across arms. Replay mixed-route payoffs using fixed-route
payoffs at the same row, requiring equality in every lifetime. Also check
restorations within 1e-6 across batch widths and exact repair choices.

If the replay passes, report external hindsight minus the best fixed route
within each erasure count. This bound includes advance knowledge of later
randomness. It only rules out a net gain of .01 on a seed when the sample
bound is below .01. An above-margin bound need not be attainable from the
carrier. No policy is fitted in this study. Expected replay probability
.90, and probability .65 of an above-margin pooled bound in at least six
seeds, using each seed's empirical count weights.

| Question | Answer |
| --- | --- |
| Q1 | Identify a valid individual outcome test for ACO N1 and N3 maintenance choices. |
| Q2 | Can the selected fixed route exactly predict the corresponding live outcome under independent damage? |
| Q3 | Any payoff or repair mismatch defeats the outcome-table interpretation. A replay exception leaves it unresolved. |
| Q4 | A matching world seed is weaker than independent outcomes. Verify a live random mixture against fixed arms with the same states, masks and costs. |
| Q5 | Same-route outcomes in P5v differ across batch policies despite matching pre-intervention states. |
| Q6 | Use fresh crossed trajectories for learning action contrasts if the external ceiling leaves room. |
| Q7 | Investigate any remaining cross-life dependence. If the ceiling is small, move to a substrate where maintenance routes have distinct effects. |
| Q8 | Reuse frozen controllers and test four policies in a small local simulator. |
| Q9 | Identification and engineering, with no claimed organizational credit. |
| Q10 | A replay certificate and empirical hindsight ceiling for this damage law. Acquired selection and closure remain open. |
| Q11 | A prerequisite for testing the maintenance loop across Layers 0, 1 and 4. |
| Q12 | Supplied damage, carrier, maintenance routes, schedule and tariffs. |
| Q13 | Passing supports this world for paired action-contrast training. Failure blocks interpretation of those contrasts. |

Q-EXIST covers individual outcome pairing. Q-CAUSE comes from actual route
changes in live trajectories. Q-LEARN and architectural necessity are open.
All quantities are simulated, with a fixed episode horizon.
