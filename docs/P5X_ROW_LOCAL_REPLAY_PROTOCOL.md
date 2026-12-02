# P5x row-local environmental randomness

This follows the P5w replay diagnostic with the same outcomes, decision rule,
costs, starting weights and four live policies. P5w matched 4,073 of 4,096
lifetime outcomes after removing batch-donor draws. World randomness still
advances conditionally on the batch's events. P5x keys cue, register and
auxiliary draws by absolute step and stream. Each life receives a fixed
index within each draw. Repeated observations at one time reuse the same
interoceptive noise. At runtime food respawns use a uniform choice from the
legal cells, keyed by step, food index and life, so the number of other
respawns cannot change the draw. Initialization uses the inherited sampler.

Use offsets 520–523, corresponding to world tags 80920–80923, never used in
P5v or P5w. Keep P5w's absolute tolerance of 1e-6 for restoration and exact
match for repair and every recorded payoff slot. Only valid outcome tables
receive an empirical hindsight ceiling against oracle selection of a fixed
route by damage severity. The prior for full replay is .85. The prior for
above-margin room in at least six valid seeds is .65.

P5w's Q1–Q13 remain applicable with the broader independence intervention.
The world changes its random-number coupling while preserving the local
draw laws for task events and spawn locations. A pass qualifies this world
for future paired training. A miss leaves pairing unresolved. The ceiling
uses future information and grants no learner or ACO credit.
