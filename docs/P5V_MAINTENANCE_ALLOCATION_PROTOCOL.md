# P5v learning to allocate carrier maintenance

P5t and P5u used a fixed restoration decision. P5v asks whether the surviving
carrier helps a learner choose how to maintain it from observed lifetime
payoff. The original live carrier, repair and report heads, and P5t restorers
are frozen. The simulated intervention occurs immediately before the first
repair marker update. It erases a uniformly sampled count from 0, 6, 12 and
18 of the 24 coordinates, using an independent uniform coordinate ordering.
The route receives the surviving coordinates and the keep mask. The mask
is supplied by the experiment.

## Development and evaluation

- Use the eight inherited seeds. Train from batch offsets 200–223.
  Independently assign each lifetime to passive, ridge or neural restoration
  with equal probability at the maintenance opportunity. Observe actual
  lifetime payoff and charge 0, .01 or .03 respectively.
- Fit ridge regression separately per route and erasure count on survivor
  values and keep indicators. Standardize features within route and count,
  with scale floored at .1, and use penalty .1 with an unpenalized intercept.
  The severity benchmark estimates each route's mean with the same labels
  and erasure counts. Both policies choose the maximum predicted net payoff,
  breaking ties toward lower cost. Processing never reads erased values.
- Estimate the full policy's route frequencies on independent batches
  300–305 stratified by erasure count. The shuffled policy draws from those
  frequencies conditional on count. This preserves allocation on average
  within severity without selecting from values or coordinate identities.
- Freeze all policies for paired test offsets 400–411 (donor tags
  80800–80811). Compare the full policy, severity, shuffled and each of the
  three fixed routes. Match source worlds and masks across policies.
  Report net payoff, gross payoff, tariff, route frequencies and paired
  per-batch effects. Each seed is the unit of the discovery decision.

## Decision rule

Credit a discovery if the full policy beats each rival by .01 net payoff
or more on at least six of eight seeds, and chooses a route different from
severity on at least 5% of held-out lives on those seeds. Require all live
interventions and donor-application audits to pass. Archive trajectories,
fitted coefficients and calibration frequencies. Replay route assignments,
restoration, aggregate metrics and the report. A miss does not establish
that the full state contains no useful allocation information.

Both restorers were fitted at 12 erased coordinates in P5t. Their reuse at
0, 6 and 18 is a distribution shift shared by all policies. The count and
tariffs are supplied. Passing would provide evidence for contextual selection
of fixed maintenance routes. A persistent budget and reorganization of the
machinery that maintains the carrier remain separate tests.
