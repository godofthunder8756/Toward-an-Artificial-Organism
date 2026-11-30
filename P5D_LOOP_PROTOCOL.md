# P5d: a lifetime estimate on the maintenance loop, with graded, ageing wear? (Layer 5 on Layer 0 ↔ Layer 4)

> **Result (2026-11-30):** NO_ROOM_WITH_GRADED_WEAR (0/144 points qualify;
> maximum room +0.14). See [P5D_LOOP_RESULTS.md](P5D_LOOP_RESULTS.md).

- **Status: analytic stage (method §4.2).** The model, the grid and the
  decision rule (§4) are committed with this file, before the grid is run.
  No learner is built at this stage.
  - A trained stage, if the analytic stage finds room, gets its own
    design, discovery and freeze.
- **Authorization:** the PI, 2026-11-30 ("I authorize the next steps"),
  after [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md) §8 ("Layer 5 on the
  loop, on P0d's agents").
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study

Layer 0 ↔ Layer 4's loop is now acquired under the declared objective
(P0d) and has an identified route (P0e, P0f). Layer 5 on the loop would be
an agent that keeps a belief about its own machine, accumulated over its
monitor's evidence from many trials, and maintains itself on that belief.

P5b closed this question at the analytic stage for P0a's world: with
two-state, memoryless wear, one detection is already nearly sufficient
evidence, so integration adds little over the per-trial rule (median +0.15
per lifetime). P5b's first design suggestion was **graded or ageing wear**,
"so that the machine's state is a quantity accumulated over time rather
than a switch, and history is the state". P5d is that analytic stage.

## 2. Model (`p5d_loop/analytic/model.py`)

A reduced trial-level model with P5b's table structure (P0a's world:
natural damage always a conflict):
- **Graded, ageing wear:** level w ∈ {0, …, 4}; 0 at birth and after each
  repair; after each active trial w → w + 1 with probability H (no ageing
  during repair downtime).
- **Damage rises with wear:** per delay step b(w) = 0.004 + (bmax − 0.004)
  (w/4)^p.
- **Monitor:** on a clear conflict it fires with probability mu (the agent
  abstains, 0), otherwise the agent answers (−1.5); on a clear trial
  without a conflict it fires falsely with probability fa (0), otherwise
  +1. Unclear trials: abstain, 0, monitor blind.
- **The agent observes only** fired / answered without firing / unclear.
  No reward, damage or machine signal (P0a's world).
- **Repair:** the next D trials do not happen, then w = 0. 40 trials per
  lifetime.
- **Assumptions (as P5b's):** binary monitor output with fixed rates;
  trial-level transitions; no timing of damage within a trial; no other
  history a neural learner could use.

**Policies** (each with a final cutoff c ∈ {0, D}):

| Family | Policy | Role |
| --- | --- | --- |
| never | no repair | rival |
| single | repair iff the monitor fired on this trial | rival: the per-trial rule |
| blind(k) | repair after k completed trials since the last repair, k 1–20 | rival: a clock |
| hybrid(a, k) | repair if fired and at least a trials since repair, or at least k trials | rival: clock + per-trial evidence, no integration |
| count(n, w) | n firings among the last w trials since repair | integrator |
| belief(θ) | an exact Bayesian filter over w; repair when the next trial's expected deficit r(0) − E[r(w)] ≥ θ | integrator |
| gauge(k*) | repair iff the true w ≥ k* | ceiling (sees the machine) |

- **Integration room** = best integrator − best simpler rival (never,
  single, blind, hybrid), per lifetime.
  - The simpler rivals include a clock and clock-plus-evidence rules, so
    the room counts only what accumulating *evidence* adds. That is
    Layer 5's claim, and what a learner with memory must beat.
  - The integrators are not the optimal POMDP policy, so the room is a
    lower estimate of what full integration can add in this model.
- **Method:** Monte Carlo with common random numbers. Every family's
  parameters are chosen on set A (20,000 lifetimes); the chosen policies
  are scored on an independent set B (100,000 lifetimes). The room and its
  paired standard error come from set B.
- **Validation (run before the grid, disclosed):** with K = 1 (two-state)
  the simulation reproduces P5b's exact never, single and gauge values at
  three points to within 0.017 per lifetime (`model.py check`). One timing
  run used a point outside the grid with 2,000 lifetimes; its values were
  not read.
- **Also reported:** the room against per-trial rules only (never,
  single), which is what an agent without memory across trials (P5a's
  RESET) can do.

## 3. Grid (144 points)

H ∈ {0.05, 0.1, 0.2} per trial; bmax ∈ {0.1, 0.2}; p ∈ {1, 2} (damage
linear or convex in wear); mu ∈ {0.5, 0.8}; fa ∈ {0.02, 0.08}; D ∈ {1, 2,
3}. K = 4 and b0 = 0.004 fixed. P0a's monitor is mu 0.8, fa 0.02.

## 4. Decision rule (fixed before the grid is run)

- A point **qualifies** for a trained stage if:
  - integration room ≥ 1.0 per lifetime (P5b's reference size; about 5–6%
    of payoff; P0a's detectable margin over blind was 1.97);
  - maintenance pays: best simpler rival − never ≥ 1.0; and
  - the room's paired standard error ≤ 0.1.
- **Selection:** among qualifying points, P0a's monitor (mu 0.8, fa 0.02)
  first, then the largest room, then the smaller D.
- **Outcomes:**
  - **ROOM_FOR_LAYER5_ON_THE_LOOP:** at least one point qualifies. The
    selected point becomes the world of a trained stage (a graded-wear
    RepairWorld; a lifetime agent against a per-trial rival and a clock
    rival), designed, discovered and frozen separately.
  - **NO_ROOM_WITH_GRADED_WEAR:** no point qualifies. P5d closes at the
    analytic stage and P5b's other suggestions (weak evidence by design, a
    maintenance choice with a horizon) are reported to the PI.

## 5. Expectations (before the grid)

| Outcome | Probability |
| --- | --- |
| At least one point qualifies | 0.55 |
| A qualifying point with P0a's monitor (mu 0.8, fa 0.02) | 0.35 |
| Median room over the grid ≥ +0.3 | 0.50 |
| The best integrator is belief (not count) at most qualifying points | 0.80 |

## 6. Admission questions (constitution v3; analytic stage)

| # | Answer |
| --- | --- |
| Q1 | C5 on C0/C4: a lifetime model of one's own machine, built on the credited maintenance loop. |
| Q2 | Analytic: is there room for evidence integration over the strongest non-integrating rivals? |
| Q3 | No qualifying point closes P5d at this stage. |
| Q4 | Rivals with the same observations, including a clock and clock-plus-evidence rules. |
| Q5 | P5b closed the two-state version; this tests its proposed alternative. |
| Q7 | After NO_ROOM, the PI decides among P5b's other suggestions. |
| Q12 | Graded, ageing wear is supplied substrate; the agent's observation is unchanged. |
| Q13 | Simulated variables only (§7). |

## 7. Safety

- **Simulated variables only (X1–X5).** Wear, damage, the monitor and
  payoffs are variables of a reduced model; nothing is trained.
- **No operator, stop, shutdown or host variable exists.** The operator
  stop stays outside any agent's world and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands. Repair restores a simulated
  memory's reliability for the task; a lifetime is a fixed-horizon episode.
- **Additive files only.** Earlier modules are unchanged and hash-pinned.
