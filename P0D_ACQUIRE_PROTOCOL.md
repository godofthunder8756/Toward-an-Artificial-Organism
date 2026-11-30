# P0d: does P0a's maintenance loop form reliably under the declared objective?

- **Status: FROZEN (2026-11-30), selected variant `ent`.** The code, tests and
  the discovery rule (§5) were committed with this file at the design stage
  (7a0c5b0), before any P0d training. The discovery outcome is in §5a.
  - The freeze sets `SELECTED = "ent"` in `run_p0d_acquire.py` and adds the
    confirmation rules' final wording (§4a), before any confirmation seed is
    trained. Nothing in this file changes after the freeze.
- **Authorization:** the PI, 2026-11-30 ("Proceed with your recommendation
  in alignment with our big picture"), after
  [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md) §8.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study, and why now

The program builds the layers in order, and every later layer stands on the
earlier ones. Layer 0 ↔ Layer 4 (P0a, P0b) is the program's only credited
loop between self-monitoring and self-maintenance. Layer 5 work on the loop
(P5b) has been built on it.

S1 found that P0a's credit depended on a learning target that did not
implement P0a's own objective, payoff per lifetime.
- With the target corrected, the same learner acquires the loop in 17/28
  seeds against 25/28, and P0a's frozen scorer gives NO_TARGETED_REPAIR.
- Where acquired, the loop is unchanged.

Before more is built on this loop (Layer 5 on the loop, or P5a's
confirmation, whose own lifetime arm collapsed at γ 0.998), the foundation
has to be re-established under the correct objective, or found not to
stand. This is cheaper and more basic than P5a's redesign.

## 2. Question

Under zero continuation at the lifetime boundary, does one of three
training levers make P0a's learner acquire the maintenance loop reliably?
"Reliably" is judged by P0a's own frozen scorer on 28 fresh seeds.

None of the levers changes the world, the agent's information, the
network, the rivals or the evaluation. Each changes one training
parameter of phase 2:

| Variant | Change from S1's `p0a_z` | Rationale |
| --- | --- | --- |
| `long` | 14,400 open-phase updates instead of 7,200 | P0a's own precedent: v2 doubled training because three of four non-learning v1 seeds took off when continued. Same streams, so it passes through S1's run at 7,200 (checked bit for bit) |
| `gamma` | γ 0.998 instead of 0.99 | The objective is undiscounted payoff per lifetime; γ 0.998 discounts the far end of a lifetime by 0.37, not 0.007. Risk: P5a's LIFE arm (also full recurrent memory) collapsed at γ 0.998 |
| `ent` | entropy coefficient 0.03 instead of 0.01 | In 7 of the 9 flipped seeds repair dies out early in the open phase; more exploration may keep it alive long enough to be valued |
| `ctrl` | world tag 71 → 571 (world, damage and action-sampling streams) | **Control:** a trajectory-only change. S1 showed any change in trajectory can flip a seed (6127 gained the loop), so a lever must beat this |

## 3. Discovery

- **Seeds:** 6104, 6106, 6109, 6110, 6114, 6116, 6120, 6123. These are the
  first eight, by number, of S1's nine flipped seeds: they learned the
  loop with the original target and not with zero continuation.
  - These are P0a's confirmation seeds. So the confirmation uses fresh
    seeds.
  - Choosing known failures makes discovery sensitive. A lever must rescue
    seeds the corrected target lost.
- **Measure per seed:** P0a's frozen per-seed measures.
  - A seed has **learned** the loop if targeting ≥ 0.10 and value over
    the best blind schedule > 0.
- **Compute:** about 5 hours (`long` takes twice as long as the others).

## 4. Confirmation (after the freeze)

- **Seeds:** 6300–6327. These have never been used in RepairWorld or
  LifeWorld; the numbers appear only in an unrelated earlier study with a
  different world.
- **Training:** the selected variant, with zero continuation.
- **Primary:** P0a's frozen scorer (`run_p0a_repair.score`, unchanged),
  with an explicit minimum of 20 usable seeds per primary (audit finding
  2).
  - **LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE** if it gives
    MONITOR_DRIVEN_SELF_MAINTENANCE;
  - **LOOP_NOT_RELIABLY_ACQUIRED** with the label it gives otherwise;
  - **INVALID** if P0a's validity fails;
  - UNDETERMINED below 20 usable seeds.
- **Secondary (descriptive):** learners out of 28, and P0a's medians.
- **Consequences:**
  - LOOP_ACQUIRED: P0a's Layer 0 ↔ Layer 4 credit is restored for this
    learner under the declared objective, with the lever stated.
    Then P0b's evaluation-only cause and necessity tests would be repeated
    on these agents (a separate freeze).
  - Otherwise: the credited loop stays qualified. The next step would be a
    question about the learner (curriculum, architecture), for the PI.
- **Compute:** about 3.5 hours (7 hours if `long` is selected).

### 4a. Confirmation rules, final wording (at the freeze)

- **Variant:** `ent`: phase 2 with entropy coefficient 0.03; otherwise
  exactly S1's `p0a_z` (7,200 open-phase updates, γ 0.99, world tag 71, zero
  continuation at the lifetime boundary, phase 1 unchanged).
- **Seeds:** 6300–6327, all 28, trained and analysed by
  `python run_p0d_acquire.py --train confirm` and `--analyse confirm`.
- **Label:** as §4, from `run_p0a_repair.score` unchanged, with at least 20
  usable seeds per primary.
- **Every claim from a pass names the lever:** "with entropy coefficient
  0.03 in phase 2". A pass does not show that the loop forms at P0a's
  original entropy coefficient under the declared objective; S1 showed it
  does not reliably.
- **Reported descriptively:** learners of 28; P0a's medians; any seed whose
  payoff falls below never-repair.

## 5. Discovery rule (fixed before any P0d training)

- Let c be the control's learners (of 8).
- A lever **qualifies** if:
  - its learners are at least max(6, c + 3); and
  - its median M_probe (the record-pass monitor) is at least 0.5, so the
    loop's monitor is intact.
- The qualifying lever with the most learners is **selected**. Ties are
  broken in the order `long`, `gamma`, `ent` (least change to the learner
  and the objective first).
- If no lever qualifies: no freeze, no confirmation. The discovery result
  is reported to the PI as a design-stage negative.
- Also reported:
  - whether `long`'s weights at 7,200 updates equal S1's (they must: same
    seed, streams and configuration);
  - each variant's P0a medians, and any collapse (payoff below the
    never-repair policy).

### 5a. Discovery outcome (before the freeze)

Verified: source hashes equal the design commit, `--score` reproduces each
REPORT.md, the scores equal scores.json, and the logs are clean.

| Variant | Learners of 8 | Median M_probe | Median payoff (never-repair) |
| --- | --- | --- | --- |
| `ctrl` | 3 (6104, 6106, 6110) | 0.751 | 14.06 (11.65) |
| `long` | 4 (6104, 6109, 6110, 6116) | 0.522 | 17.87 (11.97) |
| `gamma` | 2 (6104, 6109) | 0.000 | 0.00 (0.00): collapse |
| `ent` | 7 (all but 6120) | 0.714 | 17.86 (11.67) |

- Need = max(6, 3 + 3) = 6. Only `ent` qualifies; it is selected.
- `long` at 7,200 updates equals S1's weights bit for bit in all 8 seeds.
- `gamma` collapses: in 5 of 8 seeds the agent stops acting (payoff 0,
  monitor 0), as P5a's LIFE arm did at γ 0.998.
- 6120 fails under every variant, the control included.
- Against §6: control below 4/8 (0.65), `long` does not qualify (0.65),
  `gamma` does not qualify and collapses (0.25), `ent` qualifies (0.35).
- Files: `p0d_acquire/discovery_{ctrl,long,gamma,ent}/`,
  `p0d_acquire/discovery/SELECTION.md`.

## 6. Expectations (before any P0d data)

| Outcome | Probability |
| --- | --- |
| `long` at 7,200 equals S1 bit for bit | 0.97 |
| Control: at least 4/8 learners (re-randomization alone) | 0.35 |
| `long` qualifies | 0.35 |
| `gamma` qualifies | 0.25 |
| `gamma`: a collapse like P5a's LIFE (median payoff below never-repair) | 0.25 |
| `ent` qualifies | 0.35 |
| At least one lever qualifies | 0.60 |
| If one is selected: LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE in confirmation | 0.60 |

## 7. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | C0/C4 (Layer 0 ↔ Layer 4): does the learner acquire monitor-driven self-maintenance under the objective the study declares? |
| Q2 | P0a's three primaries (targeting, cause, value), unchanged, on fresh seeds. |
| Q3 | The strongest simpler rival is P0a's: the best blind repair schedule fitted on the same lifetimes (optimistic). Also never-repair, every k, the abstention rule, and the gauge as a ceiling. |
| Q4 | Matched information: the rivals act in the same lifetimes; the agent's observation is P0a's, with no damage, machine or reward signal. |
| Q5 | No supplied oracle: the levers are training parameters. The selected one is stated in every claim. |
| Q6 | After success, P0b's cause and necessity tests on the new agents, then Layer 5 on the loop. |
| Q7 | After failure, the loop stays qualified, and the program asks about the learner before building on the loop. |
| Q8 | Q-EXIST and Q-LEARN: the loop is learned from the task's payoff alone. |
| Q9 | Q-CAUSE: P0a's push test is one of the primaries (P0b's stronger test follows a success). |
| Q10 | Q-NECESSITY: not addressed (P0c was INVALID). |
| Q11 | Selection on discovery seeds only; confirmation on fresh seeds with every rule fixed. |
| Q12 | Rollout length and recurrent-gradient truncation are not varied. One network, one wear process. |
| Q13 | Simulated variables only (§8). |

## 8. Safety

- **Simulated variables only (X1–X5).** The machine, its wear, the damage,
  the memory and the payoffs are in-world simulated variables. "Zero
  continuation" is a property of the learning target at the end of a
  simulated, fixed-horizon lifetime.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands.
  - Repair restores a simulated memory's reliability for the task. It does
    not extend the episode.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
