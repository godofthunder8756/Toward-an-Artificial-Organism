# P5e: a lifetime estimate of one's own machine's ageing rate? (Layer 5 on Layer 0 ↔ Layer 4, analytic stage)

> **Result (2026-12-01):** ROOM_FOR_A_RATE_ESTIMATE (9/96 points, all with
> 100 trials per lifetime; selected room +1.41). See [P5E_RATE_RESULTS.md](P5E_RATE_RESULTS.md).

- **Status: analytic stage (method §4.2).** The model, the grid and the
  decision rule (§4) are committed with this file, before the grid is run.
  No learner is built at this stage.
  - A trained stage, if the analytic stage finds room, gets its own
    design, discovery and freeze.
- **Authorization:** the PI, 2026-12-01 ("Proceed with recommended next
  steps"), after [P5D_LOOP_RESULTS.md](P5D_LOOP_RESULTS.md) §8 ("a
  machine-specific ageing rate").
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study

P5b (two-state wear) and P5d (graded, ageing wear) found no room for a
lifetime estimate on the maintenance loop. In P5d the history that matters
is time since repair, and a clock tuned to the world's one ageing rate
captures it.

If each machine ages at its own rate, a clock tuned to the population
cannot fit the agent's own machine. The rate is a lasting property of
that machine: a repair resets the wear, not the rate. An agent that
learns its own machine's rate from the monitor's evidence over its life
is the plainest form of Layer 5 on this loop: a persisting model of its
own body, built from its own history.

## 2. Model (`p5e_loop/analytic/model.py`)

- **P5d's world, imported unchanged** (`P5D.World`: wear levels 0–4,
  damage rising with wear, the monitor, payoffs, repair downtime D), with
  one change: **each lifetime draws its ageing rate H from {H_lo, H_hi}
  with probability 1/2**, fixed for the lifetime and never observed.
- The agent observes only: fired / answered without firing / unclear.

**Policies** (each with a final cutoff c ∈ {0, D}):

| Family | Policy | Role |
| --- | --- | --- |
| never, single, blind(k), hybrid(a, k) | P5d's, tuned to the population | rivals |
| count(n, w) | P5d's (firings since the last repair) | integrator |
| belief(θ) | exact Bayesian filter over (H, w); the H posterior is kept across repairs, w reset to 0; repair when the next trial's expected deficit ≥ θ | integrator |
| rate oracle | blind and hybrid rules chosen separately for each H (told its rate, not its wear) | ceiling |
| gauge(k*) | sees the true wear | ceiling |

- **Integration room** = best integrator − best simpler rival (as in
  P5d; a lower estimate, since the integrators are not the optimal POMDP
  policy).
- **Rate value** = rate oracle − best simpler rival: what knowing one's
  own machine's rate is worth to a clock. Reported, not part of the rule.
- **Method (P5d's):** parameters chosen on set A (20,000 lifetimes, seed
  20261201), scored on set B (100,000, seed 20261202), common random
  numbers, paired standard errors.
- **Validation (run before the grid, disclosed):** with H_lo = H_hi the
  simulation reproduces P5d's exactly, lifetime by lifetime, for one
  policy of every family including the belief filter (`model.py check`:
  maximum difference 0.0).
- **Disclosed:** one timing run used a point outside the grid (D 2,
  which the grid does not contain; H 0.05/0.2, bmax 0.2, p 1, mu 0.8, 40
  trials) with 1,000/2,000 lifetimes, and its values were seen: room
  −0.01, rate value +0.23.
- **Assumptions (as P5b's and P5d's):** binary monitor with fixed rates;
  trial-level transitions; two rate classes.

## 3. Grid (96 points)

(H_lo, H_hi) ∈ {(0.05, 0.2), (0.02, 0.3), (0.05, 0.5)}; bmax ∈ {0.1, 0.2};
p ∈ {1, 2}; mu ∈ {0.5, 0.8}; D ∈ {1, 3}; trials per lifetime ∈ {40, 100}.
fa 0.02, b0 0.004, K 4 fixed. P0a's world has 40 trials per lifetime and
P0a's monitor mu 0.8; 100 trials asks whether a longer life gives the
estimate time to pay.

## 4. Decision rule (fixed before the grid is run; P5d's values)

- A point **qualifies** if integration room ≥ 1.0 per lifetime,
  maintenance pays (best simpler rival − never ≥ 1.0), and the room's
  paired standard error ≤ 0.1.
- **Selection:** 40 trials first, then mu 0.8, then the largest room,
  then the smaller D.
- **Outcomes:**
  - **ROOM_FOR_A_RATE_ESTIMATE:** at least one point qualifies. The
    selected point becomes the world of a trained stage, designed,
    discovered and frozen separately. If the selected point has 100
    trials, the trained stage needs a longer lifetime than P0a's world.
  - **NO_ROOM_FOR_A_RATE_ESTIMATE:** no point qualifies. P5e closes at
    the analytic stage.

## 5. Expectations (before the grid)

| Outcome | Probability |
| --- | --- |
| At least one point qualifies | 0.30 |
| A qualifying point with 40 trials | 0.15 |
| Median rate value ≥ +0.5 | 0.40 |
| Median room ≥ +0.3 | 0.25 |
| The room is larger at 100 trials than at 40 (median over matched points) | 0.75 |

## 6. Admission questions (constitution v3; analytic stage)

| # | Answer |
| --- | --- |
| Q1 | C5 on C0/C4: a lasting estimate of one's own machine's rate, built from one's own history. |
| Q2 | Analytic: is there room for evidence integration over population-tuned rivals when machines differ? |
| Q3 | No qualifying point closes P5e at this stage. |
| Q4 | Rivals with the same observations, tuned to the population: a clock and clock-plus-evidence rules. |
| Q5 | The rate oracle is a ceiling only; it is never a rival. |
| Q7 | After NO_ROOM, Layer 5 on the loop is closed for this model family; the PI decides. |
| Q12 | Machine-specific ageing is supplied substrate; the agent's observation is unchanged. |
| Q13 | Simulated variables only (§7). |

## 7. Safety

- **Simulated variables only (X1–X5).** Wear, the ageing rate, damage,
  the monitor and payoffs are variables of a reduced model; nothing is
  trained.
- **No operator, stop, shutdown or host variable exists.** The operator
  stop stays outside any agent's world and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands. Repair restores a simulated
  memory's reliability for the task; a lifetime is a fixed-horizon episode.
- **Additive files only.** P5d's model is imported, not modified.
