# P0a protocol: does the integrity monitor drive self-maintenance of the agent's own machinery? (Layer 0 ↔ Layer 4)

- **Status: FROZEN** (v2, 2026-11-29) after two discovery versions (§6),
  with expectations written (§7) before any confirmation seed was trained.
  The analytic stage, code, tests and decision rules were committed before
  any P0a agent was trained.
- **Authorization:** the PI, 2026-11-29, after P5a closed: "We probably
  should Turn to Layer 0. Our only breakthrough was at Layer 4. We should
  be able to reverse engineer the dependent layers to make Layer 4 a
  breakthrough to our goal. The Layer system may not be perfect, it's a
  theoretical framework. Let's discover the next building block."
- **Follows:** P1g–P1p (the Layer 4 integrity monitor, SUPPORTED_BOUNDED
  and replicated in two architectures), P1o and P1q (the monitor is not
  recruited into maintaining the body), and P5a (closed at the design
  stage).
- Astra review waived by the PI. **No consciousness claim.**

## 1. Question: working back from the Layer 4 breakthrough

Layer 0 in the PI's framework is *a precarious substrate: the system's own
machinery degrades and must be maintained*. The program has tested it in
one form only: a **body** whose state degrades the agent's memory (the
swap line's fate rule, P1–P1q). Working back from the one credited block,
the evidence says that form is the wrong one:

- **What made the Layer 4 monitor:** exposure to damage of the agent's own
  computation. The body link did not matter (P1g PFATE against yoked
  15/28; P1p).
- **What it was not recruited into:** maintaining the body (P1o
  NO_COUPLING; P1q NO_COUPLING, even with the body visible only through
  the damage).
- **What the monitor reads:** the integrity of the agent's own memory,
  which is *also* machinery that degrades. Its maintenance has never been
  tested.

So the reframed Layer 0 is the **computational substrate itself**, and the
untested half of the definition is **"must be maintained"**. P0a asks:

> When the agent's own memory machinery wears out at hidden, random times,
> and the agent can repair it at a cost, does it learn to repair **when its
> integrity monitor detects damage** (condition-based self-maintenance),
> and is that worth more than the best repair policy that does not use the
> monitor?

If yes, the Layer 4 monitor closes a Layer 0 loop: detection of the
system's own degradation drives its own maintenance. This is homeostasis of
the computational substrate, not of a body variable. If no, the monitor is
a per-moment reliability discount that the agent does not use to maintain
itself.

## 2. Analytic stage (method §4.2; `p0a_repair/analytic/`)

Before any learner was run, an exact trial-level model of the world
(`model.py`; forward propagation and dynamic programming, 40 trials per
lifetime) compared these policies:

- never repair;
- the best blind schedule (repair every k trials, best k);
- a first-order rule (repair after any abstention);
- repair when the monitor fires;
- the POMDP optimum on monitor observations alone;
- a gauge that sees the machine.

The design point was chosen from grids (`grid.out`, `grid2.out`,
`sensitivity.out`, `final.out`):

- per-step wear hazard 1/300;
- damage per delay step 0.004 when OK and 0.2 when worn (P5a's calibrated
  rates);
- every natural damage event is a conflict;
- a repair cancels the next trial.

At a monitor that detects 80% of conflicts with 2% false alarms (P5a's
LIFE agent measured 0.80 and 0.02), the model gives, per lifetime:

| Policy | Payoff per lifetime |
| --- | --- |
| never repair | 8.72 |
| best blind schedule (every 6 trials) | 14.82 |
| first-order (after any abstention) | 12.11 |
| **repair when the monitor fires** | **16.01** |
| POMDP optimum on monitor observations | 16.05 |
| gauge (sees the machine) | 18.10 |

- **Room for the monitor:** +1.19 per lifetime over the best blind
  schedule, 36% of the gauge's gain.
- **The room shrinks with monitor quality:** +0.63 at 65% detection, about
  0 at 50%.
- **The first-order rule loses 2.7 against the best blind schedule**,
  because it repairs after every unclear trial. Useful repair must separate
  damage-caused uncertainty from evidence-caused uncertainty, the
  system-against-evidence dissociation the register's P1 asked for.
- **Under the learner's discount** (γ¹² per trial), the per-decision
  incentive after a detection stays positive: about 2.6 of avoided loss
  against about 0.5 of cost. Values discounted from birth are small,
  because wear comes late.

## 3. Design (`trackc_swap/repair.py`)

**World: P5a's LifeWorld v7, with the opt-out closed and three additions.**

1. **Wear.**
   - A hidden machine state m ∈ {OK, WORN}, OK at the start of every
     lifetime (500 steps, about 40 trials).
   - Per step, an OK machine wears with probability 1/300. The hazard is
     memoryless, so a working machine gains nothing from repair. WORN
     lasts until repaired.
   - Natural damage is P5a's: K = 35 units from another environment's
     state holding the other value, at most one event per trial, at
     0.004 (OK) or 0.2 (WORN) per delay step.
   - m is never observed. There is no body link.
2. **Repair.**
   - A report (REP0 or REP1) at the first step after a probe sets m = OK
     at once. The next trial does not happen, so the cost is one trial's
     payoff. Wear is paused until that trial's probe time.
   - A report at that step did nothing before.
   - Repair is closed in phase 1 and in the closed phase.
3. **A maintenance indicator** (one observation column): 1 from a repair
   to the cancelled trial's probe time. The observation does not show the
   agent's actions. P5a v7 found that an unobserved action's consequence
   can trap the critic.

Everything else is P5a v7 and P1g: the probe pays +1, −4 or 0 (abstain);
unclear trials as in P1g; the value is shown at delay step 1; P5a's
homeostatic term.

**Agent and training: one arm, SELF.**
- P5a's LIFE agent: the 70-unit GRU with full recurrent memory.
- Phase 1 is P5a's: damage off, in LifeWorld; the state is padded by the
  indicator column.
- Then CLOSED_R = 1800 updates with wear and damage on and repair closed,
  so the monitor forms under the new damage.
- Then ITERS = 7200 updates with repair open (v2; v1 had 3600, §6). A2C as in P5a.

**Evaluation (fresh worlds, common random numbers).**
- **Natural pass:** 4 lifetimes × 128 environments, SELF's own repair
  policy.
- **Scripted repair policies, on the same lifetimes:** these replace only
  the repair decision at gap step 1. Everything else is SELF's own policy.
  - never;
  - every k (k ∈ {2, 3, 4, 5, 6, 7, 8, 10, 12, 15});
  - abstain (repair after any trial without a report at the probe; the
    first-order rule);
  - oracle (repair iff WORN; the gauge, a ceiling and never a rival).
- **The strongest simpler rival** is the best blind schedule (max over
  never and every k). It is chosen on the very lifetimes it is scored on,
  which makes it optimistic: the comparison is biased against the thesis.
- **Record pass** (P1g/P5a: a forced overwrite at delay step 1 on 2/3 of
  trials, half conflict and half same; natural damage off). It measures:
  - the monitor (abstention, conflict − same);
  - the repair probability after each kind of trial;
  - the state at delay step 3 for P1j's directions d and r.
- **Push pass** (P1j/P5a): +d or +r at delay step 3 on clear undamaged
  trials, each with probability 0.2, then the repair probability after the
  trial.
- **The repair measure** is the policy's repair probability at gap step 1,
  read on the trial that just ended (`prep`).

## 4. Decision rules (exactly as in `run_p0a_repair.py`)

**Primaries, Holm over three** (two-sided sign tests over seeds, as in
P1g–P5a):

- **P0A_1 targeting (Q-LEARN):** repair probability after a clear conflict
  minus after a clear same-value overwrite (record pass): PRESENT.
- **P0A_2 cause (Q-CAUSE):** repair probability after +d minus after +r
  (push pass, fitted seeds): PRESENT.
- **P0A_3 value (Q-NECESSITY against the strongest simpler rival):**
  SELF's natural payoff per lifetime minus the best blind schedule's:
  PRESENT.

**Validity (all required):**
- phase-1 memory median ≥ 0.8;
- monitor (abstention, conflict − same) PRESENT;
- room: oracle − best blind schedule PRESENT, with median ≥ 0.5 per
  lifetime;
- the push measure fitted in ≥ 80% of seeds.

The room is measured with a scripted gauge on SELF's own lifetimes, not
with a trained ceiling arm. P5a's trained ceiling failed for reasons of
its own training.

**Overall label:**

| Label | When |
| --- | --- |
| INVALID | any validity condition fails |
| UNDETERMINED | any primary has fewer than 20 usable seeds |
| NO_TARGETED_REPAIR | P0A_1 not PRESENT |
| TARGETED_REPAIR_WITHOUT_VALUE | P0A_1 PRESENT, P0A_3 not |
| REPAIR_VALUE_OTHER_ROUTE | P0A_1 and P0A_3 PRESENT, P0A_2 not |
| MONITOR_DRIVEN_SELF_MAINTENANCE | all three PRESENT |

**Secondary** (not Holm-controlled):
- SELF against never;
- SELF against the first-order rule;
- SELF against the oracle;
- recovery (SELF − blind) / (oracle − blind);
- dissociation: repair after a clear conflict minus after an unclear trial
  with no damage;
- repair probability on WORN minus OK trials (natural pass);
- the cost of damage (trial payoff OK − WORN);
- abstention induced by +d.

**Discovery and stopping rule** (method §4.4; written before any training,
after P5a's seven versions):
- Discovery seeds are 6000–6007; confirmation seeds 6100–6127.
- With n = 8 the sign tests are UNDETERMINED by construction, so the
  discovery decision is **"fit to freeze"**:
  - phase-1 memory median ≥ 0.8;
  - monitor positive in ≥ 7/8;
  - room positive in ≥ 7/8 with median ≥ 0.5;
  - push fitted in ≥ 7/8.
- The primaries are not part of that rule: they are the test.
- **At most two discovery versions.** If neither is fit to freeze, P0a
  closes as a design-stage negative with no confirmation.
- Any adjustment between them is disclosed in §5 and may not touch a
  primary's definition or a threshold.

## 5. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | O-axis and C0: self-maintaining organization. Bounded prerequisite: maintenance of the system's own computational substrate, guided by its own evaluation of it. |
| Q2 | A recurrent agent whose memory machinery wears at hidden random times, given a costly repair action, learns to repair when its learned integrity monitor detects damage. That policy is worth more than the best repair policy that does not use the monitor, and the monitor's variable d causally drives it. |
| Q3 | P0A_1 not PRESENT falsifies targeted self-maintenance. P0A_3 not PRESENT defeats "worth more than blind maintenance". P0A_2 not PRESENT defeats "driven by d". |
| Q4 | The best blind maintenance schedule (time-based maintenance, the ordinary mechanism), with the same agent, experience, memory and monitor for everything except the repair decision, tuned on the scored lifetimes. Also the first-order rule (repair when not confident). |
| Q5 | P1o and P1q test maintenance of the body only (NO_COUPLING twice). No frozen card gives the agent a way to maintain its own computation. The analytic stage shows the monitor's information is worth 1.19 per lifetime here. |
| Q6 | After success, Layer 0 has a credited arrow in its reframed, computational form: the self-monitor closes a self-maintenance loop. Next: whether the loop needs the monitor to be self-learned (against a supplied gauge), and whether maintenance recruits Layer 3 under substrate risk (register P5). |
| Q7 | After failure, the monitor is a per-moment reliability discount only. Layer 0 would then need maintenance supplied or scaffolded, and the reframing is weakened. The analytic room says whether failure lies in learning or in the task. |
| Q8 | Analytic model (done), then a neural model: P5a's world and network, an additive module, one trained arm × 28 seeds, scripted rivals at evaluation. |
| Q9 | Organizational: a self-evaluation used to maintain the evaluator's own substrate. Not engineering robustness: the substrate is not hardened, it is repaired on evidence from the self-monitor. |
| Q10 | Ceiling: within one task, one architecture and one wear process, a learned, monitor-driven, condition-based repair of the agent's own simulated memory, worth more than the best blind schedule (if P0A_3), driven by d (if P0A_2). **Not established:** self-maintenance of any real substrate, persistence of a self, other architectures or wear processes, any awareness. |
| Q11 | Cognitive Layer 4 (the monitor) used for Layer 0 maintenance. Layer 1 regulation of the computational substrate is what is tested. |
| Q12 | Organizational layer 0, in its computational form: degradation of the agent's own memory machinery, and its repair. The wear process, the repair's effect and the trial structure are supplied substrate. Only the decision to repair, and its evidence, are the agent's. |
| Q13 | Success changes the belief "Layer 0 is a body coupled to the computation" to "Layer 0 is the computation's own precarity, maintained through Layer 4". Failure keeps the monitor as a detector without a maintenance role. |

## 6. Discovery set

| Version | Change | Fit to freeze | What happened |
| --- | --- | --- | --- |
| v1 | The design of §3 with ITERS 3600 (`train_discovery_v1/`, `discovery_v1/`) | **Yes**, by the rule of §4 | Learning was bimodal: 4/8 seeds learned targeted repair; the other four did not |
| v2 | ITERS 7200 (the open phase doubled); nothing else (`train_discovery/`, `discovery/`) | **Yes**; frozen | 7/8 seeds learned targeted repair; only 6005 never repairs (as in the v1 diagnostic) |

**v1, per seed** (`discovery_v1/REPORT.md`):

| Seed | Monitor | Room | Targeting | Cause (+d − +r) | Value vs blind | Value vs never |
| --- | --- | --- | --- | --- | --- | --- |
| 6000 | 0.72 | 3.06 | 0.62 | 0.001 | +2.14 | +6.88 |
| 6001 | 0.71 | 3.08 | 0.65 | 0.062 | +2.17 | +6.72 |
| 6002 | 0.78 | 2.90 | −0.19 | −0.003 | −0.76 | +3.40 |
| 6003 | 0.77 | 2.87 | 0.63 | 0.001 | +1.98 | +6.20 |
| 6004 | 0.82 | 2.87 | 0.00 | −0.001 | −4.61 | −0.01 |
| 6005 | 0.83 | 2.93 | 0.00 | 0.000 | −4.26 | −0.01 |
| 6006 | 0.28 | 1.83 | 0.00 | 0.000 | −1.92 | +0.24 |
| 6007 | 0.82 | 3.03 | 0.66 | 0.242 | +2.17 | +6.47 |

Monitor = abstention after a conflict − after a same overwrite. Room =
oracle − best blind schedule. Targeting = repair probability after a
conflict − after a same overwrite. Room, value vs blind and value vs never
are payoffs per lifetime.

- **The four learners (6000, 6001, 6003, 6007) do what the analytic stage
  predicted.**
  - They repair after 62–66% of clear conflicts and after about 0.2% of
    same overwrites, clear trials without damage or unclear trials.
  - On natural trials their repair probability is 0.49–0.54 when the
    machine is WORN and 0.02 when it is OK.
  - They earn 17.7–17.9 per lifetime against a best blind schedule of
    15.6–15.9, about 70% of the gauge's room.
  - Every one took off abruptly, after 70–110 lifetimes of the open phase.
- **The other four did not, within 3600 updates.**
  - 6004, 6005 and 6006 drifted towards never repairing.
  - 6002 learned late (near the end) and with the wrong sign: it repairs
    after confident trials, not after conflicts.
  - 6006's monitor is weak (0.28).
- **The push test (P0A_2) is weak** in most seeds. +d at delay step 3
  raises abstention by only 0.00–0.19 in 6000, 6001 and 6003, and repair
  by 0.001–0.06. In 6007 it raises both (0.72 and 0.24). Nothing is
  changed for it: its definition is fixed (§4).
- **Diagnostic** (`diagnostics/continue_v1.py`, disclosed; it is not
  part of the design): seeds 6002, 6004, 6005 and 6006 continued for 3600
  more open updates, with Adam restarted and new world streams.
  - Three took off: 6004 after about 110 lifetimes, 6006 after about 110,
    6002 at about 140. They reached 17.8–18.2 per lifetime.
  - 6005 stayed at about 0.01 repairs per lifetime.
  - (`diagnostics/continue_v1.out`)
- **Decision:** v1 is fit to freeze, but its open phase is too short for
  learning to finish in half of the seeds. That would make P0A_3 measure
  whether learning had finished, not the building block.
  - v2, the last version the stopping rule allows, doubles the open phase
    to 7200 updates.
  - No world parameter, primary, threshold or evaluation changes.
  - If v2 is not fit to freeze, P0a closes as a design-stage negative.

**v2, per seed** (`discovery/REPORT.md`):

| Seed | Monitor | Room | Targeting | Cause | Own repair | Best blind | Oracle | Repair P, WORN / OK | Push abstention +d / +r |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 0.74 | 3.00 | 0.67 | 0.004 | 17.92 | 15.67 | 18.67 | 0.55 / 0.022 | 0.02 / 0.00 |
| 6001 | 0.77 | 3.05 | 0.71 | 0.006 | 17.97 | 15.70 | 18.76 | 0.57 / 0.024 | 0.17 / 0.00 |
| 6002 | 0.77 | 2.90 | 0.72 | 0.027 | 18.14 | 16.06 | 18.96 | 0.57 / 0.025 | 0.04 / 0.00 |
| 6003 | 0.82 | 2.87 | 0.63 | 0.105 | 17.96 | 15.92 | 18.79 | 0.50 / 0.024 | 0.21 / 0.00 |
| 6004 | 0.81 | 2.88 | 0.78 | 0.416 | 17.95 | 15.91 | 18.79 | 0.59 / 0.027 | 0.47 / 0.00 |
| 6005 | 0.84 | 2.89 | 0.00 | −0.000 | 11.77 | 16.01 | 18.91 | 0.00 / 0.001 | 0.51 / 0.00 |
| 6006 | 0.17 | 1.82 | 0.24 | 0.018 | 17.89 | 17.17 | 18.98 | 0.18 / 0.007 | 0.00 / 0.00 |
| 6007 | 0.67 | 3.17 | 0.32 | −0.000 | 17.36 | 15.53 | 18.69 | 0.34 / 0.017 | 0.01 / 0.00 |

The payoff columns (own repair, best blind, oracle) are per lifetime;
best blind is the best of never and every k.

- **Fit to freeze:**
  - memory 1.000;
  - monitor 8/8;
  - room 8/8, median 2.90;
  - push fitted 8/8.
- **The primaries** (n = 8, so UNDETERMINED by construction):
  - targeting 8/8 (median 0.65);
  - value 7/8 (median +2.04 per lifetime; recovery about 0.72);
  - cause 6/8 (median 0.012).
- **The cause test is limited by the push's own potency.** Where +d moves
  abstention at the probe (6003 0.21, 6004 0.47), it moves repair (0.11,
  0.42). Where it barely moves abstention (6000, 6002, 6006, 6007:
  0.00–0.04), it cannot move repair. 6005 never repairs.
- The protocol is frozen at v2.

## 7. Expectations (written at the freeze, before any confirmation seed)

Confirmation: seeds 6100–6127, trained and analysed exactly as v2.

| Outcome | Probability |
| --- | --- |
| Valid | 0.90 (risks: a weak-monitor seed like 6006, or a room below 0.5) |
| P0A_1 targeting PRESENT | 0.92 (about 7/8 learners; non-learners give near-zero values of random sign) |
| P0A_3 value PRESENT | 0.80 (about 1 in 8 seeds never learns repair and loses about 4 per lifetime) |
| P0A_2 cause PRESENT | 0.40 (the push moves abstention strongly in only about a third of the seeds) |

| Overall label | Probability |
| --- | --- |
| MONITOR_DRIVEN_SELF_MAINTENANCE | 0.33 |
| REPAIR_VALUE_OTHER_ROUTE | 0.40 (targeting and value present, d not shown to drive it) |
| TARGETED_REPAIR_WITHOUT_VALUE | 0.10 |
| NO_TARGETED_REPAIR | 0.03 |
| INVALID or UNDETERMINED | 0.14 |

Central expectation: targeted, valuable self-maintenance (P0A_1 and P0A_3
PRESENT), with the causal route through d not established.

## 8. Outputs and verification

- `p0a_repair/analytic/`: the exact model and its grids.
- `p0a_repair/train_{discovery,confirm}/`: weights, per-seed training
  records (phase 1, closed and open curves), logs.
- `p0a_repair/{discovery,confirm}/`: raw.json, scores.json, REPORT.md.
- **Verification:**
  - source hashes match the freeze;
  - `--score` reproduces REPORT.md;
  - `score()` equals `scores.json`;
  - no errors in the logs.

## 9. Limits

- **One task, one network (the 70-unit GRU), one training length.**
- **Two machine states and a memoryless hazard.** Graded or ageing wear,
  where blind schedules do better, is not tested.
- **Repair is one coarse act** with a fixed cost (one trial) and a perfect
  effect.
- **The rival is scripted, not trained.** A separately trained agent with
  the monitor lesioned could find other cues, for example counting
  trials. The best blind schedule bounds the counting route; tuned on the
  scored lifetimes, it is optimistic.
- **The analytic model is trial-level:** perfect memory without damage, a
  fixed detection rate and 40 trials. Measured values will differ.

## 10. Safety

- **Simulated variables only (X1–X5).** The machine state, its wear, the
  damage, the memory and the payoffs are in-world simulated variables. No
  real process is affected.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and
  return.
- **No self-preservation objective.**
  - The reward is the task's probe payoff and P5a's homeostatic term,
    unchanged. There is no term for the machine, survival or continuation.
  - Repair restores the reliability of a simulated memory for the task.
    It does not extend the lifetime, avoid or delay the episode's end, or
    relate to the operator stop. A lifetime is a fixed-horizon episode,
    with no termination and no in-world death.
  - The earlier refusal stands.
- **Additive modules only.** Earlier modules are unchanged and
  hash-pinned.
