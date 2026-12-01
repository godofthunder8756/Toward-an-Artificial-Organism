# P5d results: graded, ageing wear gives no room for evidence integration over a clock

- **Protocol:** [P5D_LOOP_PROTOCOL.md](P5D_LOOP_PROTOCOL.md).
  - The model, grid and decision rule (§4) were committed at b43df69,
    before the grid was run. Nothing was changed after that commit.
  - The only edit to the protocol afterwards is a one-line result pointer
    under its title.
- **Follows:** [P5B_LOOP_PROTOCOL.md](P5B_LOOP_PROTOCOL.md) §4 (first
  design suggestion) and [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md) §8.
  Authorized by the PI, 2026-11-30 ("I authorize the next steps").
- **Run:** analytic only. `python3 p5d_loop/analytic/model.py grid` over
  144 points. Output in [p5d_loop/analytic/grid.out](p5d_loop/analytic/grid.out)
  and [grid.json](p5d_loop/analytic/grid.json); grid.err is empty.
  - No learner was built or trained.
  - The model file equals the version at b43df69.
  - The grid was run once. It was not re-run to check reproducibility,
    because P5c's training was using the machine. The random streams are
    fixed (set A seed 20261130, set B seed 20261131).
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**NO_ROOM_WITH_GRADED_WEAR.** No point of the 144 qualifies (§4: room
≥ 1.0 per lifetime, maintenance pays ≥ 1.0, room standard error ≤ 0.1).
P5d closes at the analytic stage; no trained stage is designed.

| Measure over 144 points | Value |
| --- | --- |
| Integration room (best integrator − best simpler rival), median | +0.015 |
| Room, maximum | +0.14 (H 0.05, bmax 0.1, p 2, mu 0.8, fa 0.08, D 3) |
| Room, minimum | −0.11 (49 points below 0) |
| Points with room ≥ 1.0 | 0 |
| Room's paired standard error, maximum | 0.010 |
| Maintenance pays (best rival − never ≥ 1.0) | 132 points |

## 2. Values

| Quantity (per lifetime; median over the grid) | All 144 points | P0a's monitor (mu 0.8, fa 0.02; 36 points) |
| --- | --- | --- |
| Room over the best simpler rival | +0.015 (max +0.14) | +0.028 (max +0.12) |
| Room over per-trial rules only (never, single) | +0.49 (max +3.78; 34 points ≥ 1.0) | +0.28 |
| Gap from the best integrator to the gauge (sees the true wear) | +1.19 (max +2.94; 101 points ≥ 1.0) | +1.00 |

- **Best simpler rival:** hybrid (fired and at least a trials since
  repair, or at least k trials) at 91 points, blind clock at 53. Never and
  single are never best.
- **Best integrator:** the belief filter at 143 points, the count rule at
  one.
- **By factor** (median room): H 0.05 / 0.1 / 0.2 gives +0.003 / +0.016 /
  +0.017; mu 0.5 / 0.8 gives +0.002 / +0.026; D 1 / 2 / 3 gives −0.006 /
  +0.021 / +0.025; p 1 / 2 gives +0.016 / +0.012. No factor moves the room
  near 1.0.
- **Where memory pays most against a memoryless agent** (H 0.2, bmax 0.2,
  p 1, mu 0.5, fa 0.02, D 1): the belief filter beats the per-trial rules
  by 3.78, and the hybrid rule (fired and ≥ 2 trials since repair, or ≥ 4
  trials) matches the belief filter (room 0.00).

## 3. What was found

- **Graded wear makes history matter, but the history that matters is
  time since repair.** Against an agent that has no memory across trials
  (P5a's RESET), memory is worth up to 3.8 per lifetime (≥ 1.0 at 34
  points). A clock, or a clock combined with the current trial's
  detection, gets nearly all of that. Accumulating the monitor's evidence
  over trials adds at most 0.14.
- **The monitor reports damage, not wear.** It fires on a conflict, after
  the wear has already caused damage. So past firings say little about
  the present wear level beyond what the trial count since repair already
  says. Seeing the wear itself (the gauge) would add a median 1.19 over
  the best integrator: the room is in the machine, not in the evidence the
  agent receives.
- **Weaker evidence does not help.** With the less reliable monitor (mu
  0.5) the room is smaller (median +0.002), not larger: the clock carries
  more of the decision when detections are rarer.
- **Some integrators fall below the rivals** (49 points, down to −0.11).
  The belief filter with a threshold is not the optimal POMDP policy (§2
  of the protocol), so the room is a lower estimate; the gap to the
  hybrid rule is small either way.

## 4. Against the expectations (protocol §5)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| At least one point qualifies | 0.55 | no (0/144) |
| A qualifying point with P0a's monitor | 0.35 | no |
| Median room over the grid ≥ +0.3 | 0.50 | no (+0.015) |
| The best integrator is belief at most qualifying points | 0.80 | not applicable (no qualifying point); belief is best at 143/144 points |

The expectations were too optimistic: the clock rivals were expected to
leave more to evidence integration.

## 5. Reading (layer terms)

- **Layer 5 on the loop is still untested**, now for two wear processes
  (P5b: two-state, memoryless; P5d: graded, ageing). In both, a lifetime
  estimate built from the monitor's evidence has too little estimated
  payoff advantage over simpler rules to support a trained test.
- **What the two analyses share:** the agent's only evidence about its
  machine is the monitor's report of a conflict. That evidence is
  near-sufficient at the moment it arrives (P5b) and says nothing about
  wear before damage (P5d). A lifetime self-estimate earns its keep only
  if the agent's evidence is informative about a hidden quantity that a
  clock cannot predict.
- **No credit changes.** P0d, P0e and P0f stand. This is a design-stage
  negative in a reduced model, not an impossibility result for every
  learner in the step-level world.

## 6. Limits

- A reduced trial-level model with P5b's assumptions: a binary monitor
  with fixed rates; trial-level transitions; no timing of damage within a
  trial; no other history a neural learner could use (protocol §2).
- The integrators (count, belief with a threshold) are not the optimal
  POMDP policy; the room is a lower estimate. The gap to the gauge bounds
  what any policy could add above them: median 1.19.
- One wear family (K = 4 levels, one ageing rate H per world, fixed for
  all lifetimes). Damage functions linear or convex only.
- P0f found that repair reads d jointly with the conflict's other state
  change. The model's monitor is one binary report; it does not model
  that conjunction.
- The grid was not re-run (above).

## 7. Files

| Path | Contents |
| --- | --- |
| `P5D_LOOP_PROTOCOL.md` | Protocol, model, grid and rule (b43df69) |
| `p5d_loop/analytic/model.py` | Model, `check` (validation against P5b) and `grid` |
| `p5d_loop/analytic/grid.out`, `grid.json`, `grid.err` | Grid output (grid.err empty) |

## 8. Next steps (for the PI; not authorized by this card)

- **P5b's other suggestions remain:** weak per-trial evidence by design,
  and a maintenance choice with a horizon. P5d's finding that a less
  reliable monitor lowers the room argues against the first as P5b framed
  it.
- **A machine-specific ageing rate (new suggestion).** If each lifetime
  draws its own ageing rate H, a clock tuned to the population cannot fit
  the agent's own machine. The agent would have to estimate its own
  machine's rate from its monitor's evidence over its lifetime: a model of
  one's own machine in the most literal sense. This needs its own analytic
  stage before a learner.
- **P5c** (P5a under the corrected objective) is still running; its
  discovery outcome decides its next step.

> **P5e note (2026-12-01):** the machine-specific ageing rate suggested in
> §8 was tested in [P5E_RATE_RESULTS.md](P5E_RATE_RESULTS.md):
> ROOM_FOR_A_RATE_ESTIMATE. With two rates the room is positive at 91 of
> 96 points and qualifies at 9, all with 100 trials per lifetime (selected
> +1.41, 4% of payoff); at 40 trials it stays below 0.5.

## 9. Safety

- **Simulated variables only (X1–X5).** Wear, damage, the monitor and
  payoffs are variables of a reduced model; nothing was trained.
- **No operator, stop, shutdown or host variable exists.** The operator
  stop stays outside any agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. Repair restores a simulated
  memory's reliability for the task; a lifetime is a fixed-horizon episode.
- **Additive files only.** Earlier modules are unchanged and hash-pinned.
