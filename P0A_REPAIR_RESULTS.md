# P0a results: MONITOR_DRIVEN_SELF_MAINTENANCE (Layer 0 ↔ Layer 4, trained)

- **Protocol:** [P0A_REPAIR_PROTOCOL.md](P0A_REPAIR_PROTOCOL.md).
  - Design, analytic stage, code and tests committed at c954dec, before any
    P0a agent was trained.
  - Frozen at be49730 (v2), after two discovery versions and before any
    confirmation seed was trained. Nothing has changed since the freeze.
- **Follows:** [P5A_LIFETIME_PROTOCOL.md](P5A_LIFETIME_PROTOCOL.md) (closed
  at the design stage), and the PI's direction to turn to Layer 0 by
  working back from the Layer 4 block.
  - The forward note is in
    [P1Q_SYMPTOM_RESULTS.md](P1Q_SYMPTOM_RESULTS.md) §8. P5a has no
    results card, and its protocol is one of P0a's hash-pinned sources.
- **Run:**
  - Training: `run_seed_repair`. Phase 1 as P5a's, then 1800 updates with
    repair closed, then 7200 with repair open.
  - Analysis: `collect_repair` (natural pass, scripted policies on the same
    lifetimes, record pass, push pass).
  - Discovery: seeds 6000–6007 (v1 and v2).
  - Confirmation: seeds 6100–6127, trained after the freeze in seven
    committed batches of four.
  - Report: [p0a_repair/confirm/REPORT.md](p0a_repair/confirm/REPORT.md).
- **Verification:**
  - All 31 source hashes recorded in raw.json equal the files at the freeze
    commit be49730.
  - `--score` reproduces REPORT.md byte for byte.
  - `score()` equals `scores.json`.
  - No error in the training or analysis logs.
- **Qualified by S1 (2026-11-30):** with the lifetime-boundary target
  corrected, the frozen scorer gives NO_TARGETED_REPAIR. See the S1 note
  before §9 and [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md).
- **Re-established by P0d (2026-11-30), with a stated lever:** with the
  corrected target and entropy coefficient 0.03 in phase 2, the frozen
  scorer gives MONITOR_DRIVEN_SELF_MAINTENANCE on 28 fresh seeds (25/28
  learners). See the P0d note before §9 and
  [P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md).
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**Overall: MONITOR_DRIVEN_SELF_MAINTENANCE (valid).** When the agent's own
memory machinery wears out at hidden, random times, the trained agent
learns to repair it when its integrity monitor detects damage. That policy
earns more than the best blind maintenance schedule fitted on the same
lifetimes. Pushing the monitor's variable d raises repair.

- **Validity:**
  - phase-1 memory median 0.999 (needed ≥ 0.8);
  - monitor PRESENT, 28/28, median 0.73;
  - room (gauge − best blind) PRESENT, 28/28, median 2.91 per lifetime
    (needed ≥ 0.5);
  - push fitted in 28/28 seeds.

| Test (frozen rules) | Seeds > 0 | Holm p | Median | Label |
| --- | --- | --- | --- | --- |
| P0A_1 targeting: repair after a conflict − after a same overwrite | 25/28 | 0.0001 | 0.654 | PRESENT |
| P0A_2 cause: repair after +d − after +r | 23/28 | 0.0009 | 0.020 | PRESENT |
| P0A_3 value: payoff per lifetime, own repair − best blind | 25/28 | 0.0001 | +1.97 | PRESENT |

**The label stands as frozen, but P0A_2 is a weak effect in most seeds**
(§3). It passes the sign test with a median of 0.020. It is large (≥ 0.10)
in 8 seeds, and below 0.01 in 8 of the 23 positive seeds.

## 2. Values (medians over 28 seeds)

| Measure | Value |
| --- | --- |
| Payoff per lifetime: own repair | 17.89 |
| Best blind schedule (best of never and every k, chosen per seed) | 15.89 (every 8 in 19/28 seeds) |
| Never repair | 11.52 |
| First-order rule (repair after any abstention) | 12.76 |
| Gauge (repair when the machine is WORN) | 18.81 |
| Recovery: (own − blind) / (gauge − blind) | 0.69 |
| Repairs per lifetime | 2.22 |
| Trials per lifetime (cancelled trials removed) | 39.0 |
| Repair probability on natural trials, WORN / OK | 0.527 / 0.023 |
| Repair probability after a clear conflict / a clear trial with no damage / an unclear trial with no damage | 0.743 / 0.0007 / 0.0009 |
| Record pass: abstention after a conflict / a same overwrite | 0.767 / 0.007 |
| Record pass: repair after a conflict / a same overwrite | 0.655 / 0.002 |
| Push pass: repair after +d / +r / none | 0.021 / 0.001 / 0.001 |
| Push pass: abstention after +d / +r | 0.122 / 0.002 |
| Trial payoff, OK / WORN machine | 0.483 / 0.140 |

**Secondary measures** (not Holm-controlled):

| Measure | Seeds > 0 | Median | Label |
| --- | --- | --- | --- |
| Own repair − never | 26/28 | +6.26 | PRESENT |
| Own repair − first-order rule | 26/28 | +5.14 | PRESENT |
| Own repair − gauge | 0/28 | −0.90 | REVERSED (expected: the gauge sees the machine) |
| Dissociation: repair after a clear conflict − after an unclear trial with no damage | 25/28 | 0.654 | PRESENT |
| Repair probability, WORN − OK | 25/28 | 0.504 | PRESENT |
| Cost of damage per trial (OK − WORN) | 28/28 | 0.338 | PRESENT |
| Abstention induced by +d | 25/28 | 0.075 | PRESENT |

## 3. What was found

- **25 of 28 seeds learned condition-based self-maintenance.**
  - They repair after most detected conflicts (0.74 natural, 0.65 in the
    record pass) and almost never otherwise (about 0.1–0.2%).
  - Repair follows the monitor, not uncertainty in general:
    - an unclear trial with no damage (register accuracy 0.75) almost
      never triggers repair (0.0009);
    - the first-order rule "repair when not confident" earns 5.1 per
      lifetime less than the agent.
  - The repair probability is 0.53 when the hidden machine is WORN and 0.02
    when it is OK. The agent never observes the machine state. It infers
    it from damage to its own memory.
  - Learning takes off at different times (training curves).
    - 11 seeds averaged more than one repair per lifetime in the first
      eighth of the open phase (90 of 720 lifetimes).
    - The latest, 6113 and 6107, took off after about 315 and 360
      lifetimes.
    - 6101, 6106 and 6126 learned slowly and kept improving to the end.
- **3 seeds never learned to repair** (6100, 6125, 6127). They converged
  on "never" and lose 4.2–4.8 per lifetime to the blind schedule.
  - 6100 and 6127 have good monitors (0.76, 0.75), like v2's 6005.
  - 6125's monitor is weak (0.13; room 0.99).
  - 6101 also has a weak monitor (0.25) but learned targeted repair worth
    +0.72.
- **Value:** the learners earn +0.7 to +2.3 per lifetime over the best
  blind schedule. They recover about 0.69 of the room that a gauge of the
  hidden machine state could add.
- **Cause (P0A_2) is real but concentrated.**
  - Per seed, repair after +d − after +r:
    - ≥ 0.10 in 8 seeds (0.13–0.36);
    - 0.01–0.10 in 7;
    - 0–0.01 in 8;
    - < 0 in 5, which include the 3 non-learners.
  - Among the 25 learners, the effect on repair tracks the push's effect on
    abstention (correlation 0.68).
    - 10 learners have +d raising abstention by more than 0.1. In 7 of
      them, repair rises by 0.58–0.84 of that amount (6105, 6107, 6108,
      6109, 6111, 6123, 6124).
    - In 6115, 6116 and 6122 it rises by only 0.10–0.31 of it (for
      example 6115: abstention +0.52, repair +0.05).
    - 6126 is the reverse: repair +0.36 with abstention only +0.07.
  - So the d → repair route is clear in about a third of the seeds and
    faint or absent elsewhere, as in discovery. The test is limited by how
    strongly the push reaches the policy at the probe.

## 4. Against the discovery set and the expectations

| Outcome | Expected (§7) | Result |
| --- | --- | --- |
| Valid | 0.90 | Yes |
| P0A_1 PRESENT | 0.92 | Yes (25/28) |
| P0A_3 PRESENT | 0.80 | Yes (25/28) |
| P0A_2 PRESENT | 0.40 | **Yes** (23/28; median 0.020) |
| MONITOR_DRIVEN_SELF_MAINTENANCE | 0.33 | **This** |
| REPAIR_VALUE_OTHER_ROUTE (central expectation) | 0.40 | No |

- **Learners:** 25/28 (0.89), against 7/8 in discovery. The non-learner
  rate (3/28) is about what was expected ("about 1 in 8").
- **Effect sizes match discovery v2:**

  | Measure | Discovery v2 | Confirmation |
  | --- | --- | --- |
  | Targeting | 0.65 | 0.65 |
  | Value (per lifetime) | +2.04 | +1.97 |
  | Recovery | about 0.72 | 0.69 |
  | Cause | 0.012 | 0.020 |

- **Why P0A_2 passed against expectation:** the expectation came from 8
  seeds in which the push moved abstention strongly in about a third. In
  confirmation it did so in 12/28 seeds (≥ 0.1; 10 of them learners), and among learners the
  small effects elsewhere were mostly positive.
  - Read the label with §3's caution. The causal arrow from d is
    established by the frozen test, but its size is small in the median
    seed.
- **Against the analytic stage:** the measured agent beats the analytic
  "monitor" policy's margin over blind (+1.97 measured, +1.19 modelled). The
  model's fixed detection rate (0.8) and trial-level memory understate what
  the trained monitor does. The model also preferred every 6; the measured
  best blind schedule was usually every 8.

## 5. Reading

In layer terms:

- **Layer 0, in its computational form, now has a credited arrow.** The
  precarious substrate is the agent's own memory machinery, which wears
  out at hidden times. The agent maintains it on evidence from its
  self-learned integrity monitor (Layer 4).
- **The loop is condition-based and evidence-specific.** The agent does
  not repair:
  - on a schedule: it beats the best one, tuned in hindsight;
  - on low confidence: it beats the first-order rule by 5.1;
  - on unclear trials: they almost never trigger repair.

  It repairs when the monitor reports that its own memory was corrupted.
  It thereby infers a hidden degradation of itself, at 0.53 repair
  probability on WORN against 0.02 on OK.
- **Working back from Layer 4, this explains the earlier failures.**
  - P1o and P1q asked the monitor to maintain a *body*, which it does not
    read: NO_COUPLING twice.
  - P0a asked it to maintain the machinery it *does* read, and it does,
    in 25/28 seeds.

  The building block is a self-evaluation used to maintain the evaluator's
  own substrate. This is homeostasis of the computation rather than of a
  body variable.
- **What is not shown:**
  - that the monitor must be self-learned (a supplied gauge was not given
    to a trained arm);
  - that the loop generalises beyond this task, network and wear process;
  - that d is the main route in most seeds (§3). In most seeds the
    route from d is real but faint. Other parts of the network's damage
    signal may carry most of the decision.

## 6. Limits

- **One task, one network (the 70-unit GRU), one training length (7200
  open updates), one wear process.**
  - The wear process has two machine states and a memoryless hazard.
  - Graded or ageing wear would favour blind schedules and is not tested.
- **Repair is one coarse act** with a fixed cost (one cancelled trial) and
  a perfect effect.
- **The rival is scripted.** A separately trained agent with the monitor
  lesioned could find other cues. The best blind schedule bounds the
  counting route, and choosing it on the scored lifetimes makes it
  optimistic.
- **P0A_2's push** is P1g's d push at delay step 3. It reaches the policy
  at the probe strongly in about a third of the seeds only. The label
  credits direction, not magnitude.
- **3/28 seeds never learn to repair.** The result is about what this
  training reliably produces, not about every run.
- **Discovery took two versions.** v2 doubled the open phase after v1's
  learning was bimodal (protocol §6). No primary, threshold or world
  parameter changed.

## 7. Files

| Path | Contents |
| --- | --- |
| `trackc_swap/repair.py` | RepairWorld, RepairRunner, run_seed_repair, evaluation |
| `run_p0a_repair.py` | Training, analysis, scoring, report |
| `test_p0a_repair.py` | 11 tests (world, repair, forced policies, runner, no operator variables) |
| `p0a_repair/analytic/` | The exact trial-level model and its grids |
| `p0a_repair/train_discovery_v1/`, `discovery_v1/`, `diagnostics/` | v1 and its continuation diagnostic |
| `p0a_repair/train_discovery/`, `discovery/` | v2 discovery (frozen design) |
| `p0a_repair/train_confirm/` | Confirmation training records, weights and log |
| `p0a_repair/confirm/` | raw.json, scores.json, REPORT.md, logs |

## 8. Next steps (for the PI; not authorized by this card)

- **Q-NECESSITY for the self-learned monitor:**
  - a trained arm given the gauge (or a supplied damage flag) in place of
    its own monitor, and a trained arm with the monitor lesioned (no
    exposure to damage in phase 1);
  - this would separate "self-maintenance needs a self-learned evaluator"
    from "any damage signal will do".
- **Strengthen the cause test:**
  - a pre-registered push at the probe step (where the repair decision is
    read), or a graded dose of d;
  - fresh seeds.
- **Robustness of the block:**
  - ageing or graded wear (where blind schedules are stronger);
  - a costlier or imperfect repair;
  - P1p's second architecture.
- **Back to Layer 5 on this foundation:**
  - P5a failed partly because a supplied posterior crowded out the
    monitor;
  - a lifetime agent that schedules its own maintenance from the monitor's
    history (repair now or later) would test Layer 5 on the credited loop
    rather than on a supplied estimate.

> **Forward note (2026-11-29):** P0b found
> INTEGRITY_VARIABLE_DRIVES_MAINTENANCE. Pushing the integrity direction d
> at the probe raises repair, with a threshold-like dose response, and
> clamping it there removes all targeted repair. So P0A_2's small effect was
> a matter of push size. See [P0B_CAUSE_RESULTS.md](P0B_CAUSE_RESULTS.md).

> **Audit note (2026-11-29):** the protocol's "fewer than 20 usable seeds
> = UNDETERMINED" rule is implemented by a shared helper with a minimum of
> 14. This changes no verdict here (three primaries n = 28). The lifetime-boundary bootstrap
> (audit finding 1) applies to these agents' training. See
> [AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md).

> **S1 note (2026-11-30): this result depends on the lifetime-boundary
> target.** S1 retrained this agent on the same seeds and phase-1 networks
> with zero continuation at the lifetime boundary, which is what this
> card's objective (payoff per lifetime) requires. Under the frozen S1
> protocol the result is P0A_RESULT_DEPENDS_ON_BOUNDARY: this study's
> frozen scorer gives NO_TARGETED_REPAIR (targeting 18/28, value 17/28,
> cause 22/28 PRESENT). The learner acquired targeted repair in 17/28 seeds
> against 25/28 here; 9 seeds lost it and 1 gained it. In the 16 seeds that
> learn under both targets, targeting, value and the push effect are
> unchanged. So the measurements above describe these agents correctly,
> but "this learner, trained on payoff per lifetime, acquires the loop" is
> not supported at this card's standard. See
> [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md).

> **P0d note (2026-11-30): the loop is re-established under the declared
> objective, with more exploration.** P0d
> ([P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md)) kept the corrected
> target (zero continuation) and selected, by a rule fixed in advance,
> entropy coefficient 0.03 in phase 2. On fresh seeds 6300–6327 this card's
> frozen scorer gives MONITOR_DRIVEN_SELF_MAINTENANCE: 25/28 learners;
> targeting 26/28 (median 0.53), cause 25/28 (median 0.0010), value 25/28
> (median 2.02). Payoff, repairs and the monitor match this card's values.
> The push effect is much smaller than here (median 0.0010 against 0.020).
> The credit now holds for this learner under the declared objective *with
> that lever*; at the original entropy coefficient it does not (S1).

> **P0e note (2026-11-30):** on P0d's agents, P0b's tests give
> INTEGRITY_VARIABLE_DRIVES_MAINTENANCE: the re-established loop is read off
> the integrity variable, with a weaker push response
> ([P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md)).

## 9. Safety

- **Simulated variables only (X1–X5).** The machine state, its wear, the
  damage, the memory and the payoffs are in-world simulated variables. No
  real process was affected.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and
  return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands.
  - The reward is the task's probe payoff and P5a's homeostatic term,
    unchanged.
  - Repair restores the reliability of a simulated memory for the task. It
    does not extend the lifetime, avoid or delay the episode's end, or
    relate to the operator stop.
  - A lifetime is a fixed-horizon episode, with no termination and no
    in-world death.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
