# S1 results: P0a's result depends on the boundary target; P5a's room opens at γ 0.998

- **Protocol:** [S1_BOUNDARY_PROTOCOL.md](S1_BOUNDARY_PROTOCOL.md).
  - Frozen at 04feff2 with the code and tests, before any S1 training.
  - No discovery stage. Nothing was changed after the freeze.
- **Follows:** [AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md)
  (finding 1, and the discount check under "Training parameters").
  Authorized by the PI ("Yes").
- **Run:**
  - Three conditions, all retrained from the stored phase-1 networks on
    the stored seeds:
    - `p5a_z`: 5000–5007, γ 0.99;
    - `p5a_zg`: 5000–5007, γ 0.998;
    - `p0a_z`: 6100–6127, γ 0.99.
  - Committed in 11 batches as each finished.
  - Reports:
    [s1_boundary/p0a_z/REPORT.md](s1_boundary/p0a_z/REPORT.md),
    [s1_boundary/p5a_z/REPORT.md](s1_boundary/p5a_z/REPORT.md),
    [s1_boundary/p5a_zg/REPORT.md](s1_boundary/p5a_zg/REPORT.md).
- **Verification (each condition):**
  - All 36 source hashes in raw.json equal the files at the freeze commit
    04feff2.
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - No error in the training logs.
  - **Provenance** (`provenance.json`): all 36 loaded project modules equal
    their freeze versions. Checkpoints hashed (24, 24, 28). The tracked tree
    was clean at each analysis.
  - The zero-continuation target was applied exactly once per training
    lifetime in every arm (P0a 900, P5a 540 per arm). The γ of each record
    is the protocol's.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

All three comparisons are **valid**: the phase-1 evaluation equals the
stored one exactly in 28/28 and 8/8 seeds.

| Condition | Frozen rule | Result |
| --- | --- | --- |
| `p0a_z` | P0a's frozen scorer on the new agents (≥ 20 seeds per primary) | **P0A_RESULT_DEPENDS_ON_BOUNDARY.** The scorer gives **NO_TARGETED_REPAIR** (stored: MONITOR_DRIVEN_SELF_MAINTENANCE) |
| `p0a_z` | Paired change, new − stored, Holm over three | target NO_CHANGE_DETECTED; **cause Z_LOWER**; value NO_CHANGE_DETECTED |
| `p5a_z` | Room, SUPPLIED − RESET | **ROOM_STILL_ABSENT** (median −0.045, 3/8 > 0) |
| `p5a_zg` | Room, SUPPLIED − RESET | **ROOM_OPENS** (median +0.022, 7/8 > 0) |

**Consequences fixed by the protocol:**

- **P0a's card is qualified** (protocol §8, Q7): a dated note on
  [P0A_REPAIR_RESULTS.md](P0A_REPAIR_RESULTS.md).
- **P5a's closure is withdrawn** as dependent on the target or the discount
  (§4). A P5a confirmation under the corrected objective is recommended. It
  needs authorization.

**P0a's primaries on the new agents** (n = 28 each, Holm over three):

| Test | Seeds > 0 | Holm p | Median | Label | Stored |
| --- | --- | --- | --- | --- | --- |
| P0A_1 targeting | 18/28 | 0.37 | 0.586 | NOT_DETECTED | 25/28, 0.654, PRESENT |
| P0A_2 cause (push d) | 22/28 | 0.011 | 0.008 | PRESENT | 23/28, 0.020, PRESENT |
| P0A_3 value (over best blind) | 17/28 | 0.37 | 1.93 | NOT_DETECTED | 25/28, 1.97, PRESENT |

**Paired change, new − stored** (n = 28):

| Measure | Seeds > 0 | Sign p | Holm p | Median change | Label |
| --- | --- | --- | --- | --- | --- |
| target | 8/28 | 0.036 | 0.071 | −0.040 | NO_CHANGE_DETECTED |
| cause | 7/28 | 0.013 | 0.038 | −0.002 | Z_LOWER |
| value | 10/28 | 0.18 | 0.18 | −0.11 | NO_CHANGE_DETECTED |

## 2. Values

**P0a (medians over 28 seeds; payoff per lifetime):**

| Measure | Corrected target | Stored |
| --- | --- | --- |
| Payoff | 17.65 | 17.89 |
| Best blind schedule | 15.87 | 15.89 |
| Repairs per lifetime | 2.06 | 2.22 |
| Repair when the machine is worn / OK | 0.447 / 0.019 | 0.526 / 0.023 |
| Monitor (abstention gap, record pass) | 0.769 | 0.731 |
| Push d: repair at the next step | 0.014 | 0.021 |

**P5a (medians over 8 seeds; payoff per trial):**

| Arm | Stored | `p5a_z` (γ 0.99) | `p5a_zg` (γ 0.998) |
| --- | --- | --- | --- |
| LIFE payoff | 0.317 | 0.283 | **0.000** |
| RESET payoff | 0.292 | 0.286 | 0.280 |
| SUPPLIED payoff | 0.241 | 0.239 | 0.304 |
| SUPPLIED payoff when FRAGILE | 0.003 | 0.002 | 0.172 |
| SUPPLIED opt-out late in life, FRAGILE / ROBUST | 0.000 / 0.005 | 0.000 / 0.006 | 0.985 / 0.045 |
| SUPPLIED monitor (M_probe) | 0.165 | 0.217 | 0.005 |
| Room, SUPPLIED − RESET (per-seed median) | −0.053 | −0.045 | +0.022 |

**Seeds that adapted within the life** (late opt-out FRAGILE − ROBUST
above 0.5; descriptive, counted after the data):

| Arm | Stored | `p5a_z` | `p5a_zg` |
| --- | --- | --- | --- |
| LIFE | 3/8 (5000, 5005, 5007) | 2/8 (5000, 5002) | 0/8 |
| SUPPLIED | 3/8 (5005, 5006, 5007) | 2/8 (5003, 5005) | 6/8 (all but 5006, 5007) |
| RESET | 0/8 | 0/8 | 0/8 |

## 3. What was found

**P0a: the corrected target changes whether the loop is learned, not what
is learned.**

- **The seeds are bimodal under both targets.** A seed either learns
  targeted repair, worth about +2 per lifetime over the best blind
  schedule, or it never learns to repair. Non-learners under the corrected
  target finish 1.2–4.8 below the best blind schedule.
  - Learners: 25/28 with the stored target, 17/28 with the corrected one.
  - **9 seeds learned with the stored target and not with the corrected
    one:** 6104, 6106, 6109, 6110, 6114, 6116, 6120, 6123, 6124.
  - **1 seed went the other way:** 6127.
  - Post hoc, not a protocol test: if the target did not change the chance
    of learning, the flips would split evenly. 9 against 1 has two-sided
    sign p 0.021.
- **In the 16 seeds that learn under both targets, nothing measured
  changes** (medians, corrected against stored):
  - targeting 0.639 against 0.664 (7/16 higher);
  - cause 0.038 against 0.040 (6/16);
  - value 2.06 against 2.04 (9/16).
- So the frozen labels follow the count of learners.
  - Targeting and value lose their 25/28 majority (18/28 and 17/28) and
    are NOT_DETECTED.
  - The paired cause change (Z_LOWER) comes from the 9 flipped seeds,
    whose push effect is now about 0.
- **The monitor is unaffected** (28/28 present, median 0.77). The
  non-learners keep the report's monitor but do not use it to repair, as
  SELF's three non-learners did in P0a.
- **Training curves** (descriptive): in the first tenth of the open phase,
  repairs per lifetime have median 0.39 with the corrected target against
  0.71 stored (lower in 17/28). In 7 of the 9 flipped seeds, repair dies
  out early in the open phase and does not return. In 6109 and 6124 it
  settles at about one repair per lifetime, untargeted (targeting −0.09).

**P5a, γ 0.99: nothing material changes.** The room stays negative
(3/8 > 0). SUPPLIED again answers fragile trials and earns about 0.002 per
trial there. LIFE adapts in 2/8 seeds (stored 3/8).

**P5a, γ 0.998: the room opens, and the LIFE arm collapses.**

- **SUPPLIED uses its supplied posterior** in 6/8 seeds. Late in life it
  opts out of 98% of clear trials when FRAGILE and 4.5% when ROBUST. This
  raises its payoff when FRAGILE from 0.003 to 0.17 per trial.
  - Its report monitor almost vanishes (M_probe 0.005). It opts out rather
    than abstaining.
  - This is the route P5a's task was built to offer: the supplied estimate
    is used prospectively. The room the task offers is real at this
    discount.
- **LIFE, the arm the study is about, did not train.**
  - In 7/8 seeds it ends up abstaining on every probe and earning about 0
    (abstention 1.0 after conflict and after same).
  - In 6 of them this happens during the phase with the opt-out closed,
    before the opt-out exists; in 5001 it happens in the open phase.
  - Seed 5004 instead opts out of every trial (0.99 ROBUST and FRAGILE).
  - RESET and SUPPLIED train normally at γ 0.998, and LIFE trains normally
    at γ 0.99. So the collapse is specific to LIFE (recurrent state carried
    across trials) at the longer discount. Why it happens was not
    examined.

## 4. Against the expectations (protocol §5)

| Outcome | Expected | Result |
| --- | --- | --- |
| All comparisons valid | 0.95 | Yes |
| `p0a_z`: P0A_RESULT_HOLDS | 0.80 | **No** |
| `p0a_z`: any paired change detected | 0.30 | Yes (cause) |
| `p5a_z`: ROOM_STILL_ABSENT | 0.75 | Yes |
| `p5a_zg`: ROOM_STILL_ABSENT | 0.65 | **No** |
| ROOM_OPENS in either P5a condition | 0.15 | **Yes** |

- My reasoning in §5 was that the boundary enters about a tenth of each
  lifetime's training residuals, so it should matter little. That was
  wrong for P0a.
  - Its effect on what was learned is small where repair is learned.
  - Its effect on *whether* repair is learned is large.
- For P5a I expected the oracle's crowding-out of the monitor to survive
  the discount change. At γ 0.998 it did not.

## 5. Reading

In layer terms:

- **Layer 0 ↔ Layer 4 (P0a, P0b): the credited result is qualified.**
  - What the stored agents do is unchanged. Their measurements are
    scripted and correct, and P0b's cause and necessity results describe
    those agents.
  - What changes is the claim about the learner. "Trained on payoff per
    lifetime, this learner acquires monitor-driven self-maintenance" held
    at the frozen standard only with a learning target that does not
    implement payoff per lifetime.
  - With the declared objective implemented, the same learner, on the same
    seeds, acquires the loop in 17/28 seeds. P0a's frozen scorer then gives
    NO_TARGETED_REPAIR.
  - Where the loop is acquired, it is the same loop: the same targeting,
    value and push effect.
- **Proposed mechanism (a hypothesis, not tested).** The stored target
  values the machine state at step 500 as if the life went on. So a repair
  late in life is credited with future value that the reset removes. That
  may have made repair easier to discover.
- **Layer 5 (P5a): the closure is withdrawn. Layer 5 is still untested.**
  - At γ 0.99 the room check fails with either target.
  - At γ 0.998 with zero continuation, the task offers room, and the
    supplied estimate uses it.
  - But the lifetime agent collapsed in that condition. So there is still
    no evidence either way on whether a recurrent agent learns its own
    fragility from its monitor.
- **No positive claim is added by S1.**

## 6. Limits

- **P5a: discount and target are confounded.** There is no γ 0.998
  condition with the original target, so the room's opening is tied to the
  discount together with zero continuation, not to the discount alone.
  - n = 8 (P5a's discovery set, the only trained set).
- **P0a: no perturbation-only control.** No condition retrains with the
  original target and a different training trajectory.
  - The 9:1 flip asymmetry argues against pure noise, but that test is
    post hoc.
- **Not varied:** rollout length and recurrent-gradient truncation (50
  steps).
- **Not retrained:**
  - P0c's supplied arm (trained with the original target);
  - P0b's measurements, which were not repeated on the new agents.
- **Not examined:**
  - why repair fails to form in the flipped seeds;
  - why LIFE collapses at γ 0.998.

## 7. Files

| Path | Contents |
| --- | --- |
| `trackc_swap/boundary.py` | ZeroBoundary mixin, Z runners, training functions |
| `run_s1_boundary.py` | Training, analysis, scoring, report |
| `test_s1_boundary.py` | 6 tests (γ = 0 equality, only the last rollout changes, evaluation unchanged, originals reproduced when off) |
| `S1_BOUNDARY_PROTOCOL.md` | Frozen protocol |
| `s1_boundary/train_{p5a_z,p5a_zg,p0a_z}/` | Weights, per-seed training records with provenance, logs |
| `s1_boundary/{p5a_z,p5a_zg,p0a_z}/` | raw.json, scores.json, REPORT.md, provenance.json |

## 8. Next steps (for the PI; not authorized by this card)

- **P5a under the corrected objective**, as the frozen consequence
  recommends.
  - It needs a discovery stage first, to make LIFE train at γ 0.998.
  - The validity check must be declared before the data: LIFE learns the
    task (for example, phase-2 payoff not below RESET's by more than a
    stated margin).
  - It should include a γ 0.998 arm with the original target, to separate
    the two factors.
- **P0a.** Options:
  - accept the qualified reading (the loop, when learned, is as credited;
    its acquisition depends on the target);
  - study acquisition under the correct target (training length,
    exploration), with a discovery stage and a freeze;
  - repeat P0b's evaluation-only cause and necessity tests on the 17
    corrected-target learners (cheap, but needs its own freeze; selecting
    learners must be by a rule declared first).
- **Default for new lifetime studies:** zero continuation at the lifetime
  boundary, tested as here, and γ chosen for the horizon.

> **P0d note (2026-11-30):** P0d followed §8's second P0a option
> ([P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md)). Under zero
> continuation, entropy coefficient 0.03 rescued 7/8 of the flipped seeds
> (control 3/8; twice the training 4/8; γ 0.998 2/8 with a collapse like
> P5a's LIFE arm), and confirmed on 28 fresh seeds:
> LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE (25/28 learners). P0a's
> qualification is answered for acquisition, with the lever stated.

> **P5c note (2026-12-01):** P5a under the corrected objective was tried in
> [P5C_LIFETIME_RESULTS.md](P5C_LIFETIME_RESULTS.md). The room at γ 0.998
> under zero continuation replicated in every variant (+0.019 to +0.026,
> 7–8/8), but no entropy lever (0.03, 0.05) kept LIFE training (3/8, 1/8;
> 6 needed). Design-stage negative; P5a's question stays open.

## 9. Safety

- **Simulated variables only (X1–X5).** "Zero continuation" is a property
  of the learning target at the end of a simulated, fixed-horizon
  lifetime. No process is terminated, and nothing relates to the operator.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands.
  - Repair restores a simulated memory's reliability for the task, and the
    opt-out declines a simulated trial. Neither extends the episode.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
