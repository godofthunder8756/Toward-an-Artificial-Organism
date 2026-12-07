# P7bi separates world earnings from the value of the next reserve

P7bh left a coordination problem. The immediate-credit allocator chose
two paid probes in a counterfactual branch, while the world reader's
original choice earned zero there. A useful world action must both earn
power and leave an offer on which that power improves upkeep. This
development screen tests whether predicting those consequences separately
helps pick the action. The decomposition follows the general modeling
idea of factoring consequences in a decision problem. [Guestrin, Koller and Parr](https://proceedings.neurips.cc/paper_files/paper/2001/file/7af6266cc52234b5aa339b16695f7fc4-Paper.pdf)

## Physical branches

- Hold the P7bh IMMEDIATE allocator, tagged monitor and motor fixed. The
  P7bg LONG world reader generates the continuing behavior. At rounds 10,
  12 and 14, enact each existing world reading on the same offer at fixed
  contemporaneous upkeep and motor command.
- For each reading, construct two post-action states differing only in
  the amount retained in the bank. The lower balance is the incoming
  bank less the actual spend. The higher balance adds the existing one-unit
  payment up to the actual cap. Check that the actual action's earnings
  recover the simulator's ledger entry. Recompute both offers and require
  every other observed field to match.
- Continue both checked states for three rounds under the same inherited
  policies and measure discounted verification loss. Each continuation
  must balance against its own starting reserve and subsequent world
  earnings. The added unit is a development intervention only. A reading
  is eligible for a useful earned probe when it actually earns a unit,
  the higher balance causes a first probe at that offer, and the higher
  balance reduces verification loss. Compare these offers only when some
  readings earn a unit and others earn none.

## Predictive comparison

Use matched-law fit offsets 6880–6887. Every fitting arm sees the ordinary
world reader features, balance after current work, and the recent probe
and switch flags. The FACTORED reader predicts immediate utility, earned
probability, loss at lower balance and the signed improvement due to the
extra unit. Its score subtracts discounted lower-balance loss from utility
and adds the discounted predicted improvement weighted by the predicted
earnings probability. The product assumes that this factorization is a
useful approximation at the observed state. The DIRECT control learns the
same realized utility-minus-loss score directly on the very same branches.
IMMEDIATE fits utility alone. INHERITED uses the original chosen reading.

Score decisions on disjoint development offsets 6890–6893 under both
noise laws. Report the available earnings and probe opportunities, regret
against the best physically replayed reading, verification loss, work and
the rate of useful earned probes. The score is a decision over paired
offers from the inherited trajectories. Any later test of a newly learned
reader must deploy it for continuing lives on fresh offsets and repeat the
world-only, reciprocal bank and reciprocal port interventions. Those
interventions and the two-record path remain the criteria for the live test.
