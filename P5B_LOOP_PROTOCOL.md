# P5b: a lifetime estimate on the maintenance loop? (Layer 5 on Layer 0 ↔ Layer 4) — CLOSED AT THE ANALYTIC STAGE

- **Status: CLOSED AT THE ANALYTIC STAGE** (2026-11-29). No learner was
  built or trained. The analytic stage (method §4.2) found too little room
  for a trained test in this world family.
- **Authorization:** the PI, 2026-11-29, "Proceed with the suggested next
  steps" ([P0A_REPAIR_RESULTS.md](P0A_REPAIR_RESULTS.md) §8, "Back to
  Layer 5 on this foundation").
- **Follows:**
  - P0a: MONITOR_DRIVEN_SELF_MAINTENANCE;
  - P0b: INTEGRITY_VARIABLE_DRIVES_MAINTENANCE;
  - P5a: closed at the design stage after its room check failed.
- Astra review waived by the PI. **No consciousness claim.**
- **Revised 2026-11-29 (audit finding 4;
  [AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md)).** The
  ceiling language was narrowed:
  - the room is a numerical estimate in a reduced trial-level model, not
    a bound on every learner in the step-level world;
  - the model's observation assumptions are now listed (§2);
  - a grid-convergence check was added;
  - a module-name collision in `model.py` that affected only importing it
    as a module was fixed; the grids reproduce byte for byte.

  No number changed.

## 1. Question

Layer 5 in the PI's framework is a lifetime model of oneself. Built on
P0a's credited loop, it would be an agent that keeps a belief about its own
hidden machine state, accumulated over the monitor's evidence from many
trials. It would repair on that belief, not on the current trial's
detection alone.

Before building such an agent and its per-trial rival (P5a's RESET design),
the question is how much that integration can be worth at all.

## 2. Analytic model (`p5b_loop/analytic/model.py`)

- P0a's trial-level model, imported and unchanged (forward propagation,
  and a POMDP solved by dynamic programming on a grid of 2,001 belief
  points with linear interpolation). One correction for P0a's world:
  natural damage is always a conflict (P0a's model took half).
- **It is a reduced model of the trained world.** Its assumptions:
  - the monitor's output is binary per trial, with fixed detection and
    false-alarm rates;
  - transitions are trial-level, with wear aggregated over a
    representative 12-step trial;
  - repair cancels a fixed number of trials;
  - 40 trials per lifetime.

  It does not represent continuous confidence, the timing of damage within
  a trial, or any other history a neural learner could use. Its POMDP is the
  best use of *these* observations, not a bound on every learner in the
  step-level world.
- **Convergence:** at the three largest-room points, 8,001 belief points
  change the POMDP value by at most 3.3 × 10⁻⁶. The PI's audit found at
  most 1.1 × 10⁻⁵ over all of grid2.
- **Policies:**
  - never;
  - the best blind schedule;
  - **single**: repair iff the monitor fired on this trial. This is the
    per-trial rule, all that an agent without memory across trials can
    use;
  - count rules: repair on n firings among the last w trials;
  - **POMDP**: the optimal policy on the model's monitor observations over
    the whole history. It is the reduced model's best lifetime estimate,
    not a learner-wide ceiling;
  - the gauge.
- **Room for Layer 5 = POMDP − max(single, blind, never)**, per lifetime of
  40 trials.
- **Grids:**
  - grid1, P0a's neighbourhood (36 points): wear per step 1/300 and
    1/150; damage per delay step OK 0.004–0.02 and WORN 0.04–0.1; repair
    cost 1–2 trials.
  - grid2, a wide search (144 points), to favour integration: more damage
    on an OK machine (0.01–0.03), costlier repair (2–3 trials), a weaker
    monitor (detection 0.5 or 0.8) and more false alarms (0.02 or 0.08).

## 3. Result

| Grid | Points | Room for Layer 5, median | Maximum | Points with room ≥ 1.0 |
| --- | --- | --- | --- | --- |
| grid1 (P0a's neighbourhood) | 36 | +0.15 | +0.46 | 0 |
| grid2 (wide search) | 144 | +0.21 | +0.87 | 0 |

- The largest room (+0.87) needs heavy damage on both machine states and a
  three-trial repair. Payoffs there fall to about 10 per lifetime, against
  P0a's 18. At P0a's own design point the room was +0.04 (P0a §2).
- For comparison, the room the program has been able to detect:
  - P0a's margin over the blind schedule was +1.97 per lifetime;
  - P5a's room check failed at a supplied-over-rival difference of about
    0.05 per trial.
- **The reason is the structure of this world.** One conflict detection is
  already strong evidence that the machine is worn, because damage on an
  OK machine is rare where maintenance pays at all. Waiting for a second
  detection costs a damaged trial.
  - So the per-trial rule is already close to the optimal use of the
    whole history.
  - Count rules ("two firings in the last w trials") do worse than the
    single rule in most of grid1.

## 4. Decision

- **P5b is closed at the analytic stage, for compute efficiency.** No
  learner is built. This is not an impossibility result: the supported
  statement is that, in this reduced model of the world family, history
  integration has little estimated payoff advantage over the per-trial
  rule. Layer 5 remains untested on the loop. A trained
  LIFE-against-RESET test here would compare arms whose ideal difference is
  0.1–0.5 per lifetime, about 1–3% of payoff. That is below what this
  program's learners have reliably shown (P5a).
- **What would give Layer 5 room on this loop** (design suggestions for the
  PI, not authorized):
  - **graded or ageing wear**, so that the machine's state is a quantity
    accumulated over time rather than a switch, and history is the state;
  - **weak per-trial evidence by design**, for example small damage (low
    K) that the monitor detects unreliably;
  - **a maintenance choice with a horizon**, for example a cheap partial
    repair now or a costly full one later, so that what matters is the
    expected future of the machine rather than its present state.

  Each needs its own analytic stage before a learner.

> **P5d note (2026-11-30):** the first suggestion, graded and ageing
> wear, was tested at the analytic stage in
> [P5D_LOOP_RESULTS.md](P5D_LOOP_RESULTS.md): NO_ROOM_WITH_GRADED_WEAR.
> Memory pays against a memoryless agent (up to 3.8 per lifetime), but a
> clock since repair, alone or with the current detection, captures it;
> evidence integration adds at most 0.14.

## 5. Admission questions (constitution v3; analytic stage only)

| # | Answer |
| --- | --- |
| Q1 | C1/C2: a lifetime model of one's own state, built on the credited maintenance loop. |
| Q2 | Not tested: the analytic room is too small for a trained test. |
| Q5 | P5a tested a supplied posterior and failed its room check. The analytic room here bounds any learner. |
| Q7 | Closed at the analytic stage. Layer 5 is untested on the loop. |
| Q12 | The world's two-state, memoryless wear makes the present detection nearly sufficient. That is a property of the supplied substrate, not of the agent. |

## 6. Files

| Path | Contents |
| --- | --- |
| `p5b_loop/analytic/model.py` | The model (imports P0a's) |
| `p5b_loop/analytic/grid1.out`, `grid2.out` | The two grids |

## 7. Safety

- **Analytic only:** nothing was trained or run on a learner.
- **No operator, stop, shutdown or host variable exists.** The earlier
  refusal stands.
