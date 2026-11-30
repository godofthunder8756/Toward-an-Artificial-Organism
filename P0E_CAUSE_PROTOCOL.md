# P0e: is the re-established loop read off the integrity variable? (P0b's tests on P0d's agents; no training)

- **Status: FROZEN** with the code and tests, in the commit that adds this
  file, before any P0e measure is computed.
  - No discovery stage: P0b's design is already frozen (v2) and is applied
    unchanged. Nothing in this file, the runner or the tests changes after
    the freeze.
- **Authorization:** the PI, 2026-11-30 ("Proceed with the recommended next
  step"), after [P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md) §8.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Why this study

P0d re-established P0a's Layer 0 ↔ Layer 4 loop under the objective P0a
declares (zero continuation at the lifetime boundary), with entropy
coefficient 0.03: LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE, 25/28 learners.
One part differed from P0a's agents: P0a's push test (a push at delay step
3) passed its sign test but was about a twentieth of P0a's size (median
0.0010 against 0.020).

P0b showed, on P0a's agents, that repair is read off the integrity variable
d at the probe step: pushing d there raises repair (P0B_1), and clamping it
there removes targeted repair (P0B_2). P0e asks whether the same holds for
the agents trained under the correct objective. It also answers P0d's open
question: does the small step-3 push mean a weak causal role, or a push in
a direction the repair does not read?

Layer 5 work on the loop waits for this answer.

## 2. Design (`run_p0e_cause.py`; evaluation only)

- **Agents:** all 28 of P0d's confirmation agents (seeds 6300–6327; SELF
  weights after 7,200 open-phase updates), the 3 non-learners included. No
  selection.
  - The runner checks that each checkpoint's SHA-256 equals the one P0d's
    confirmation analysis recorded (`p0d_acquire/confirm/provenance.json`).
- **Analysis:** P0b's frozen v2, imported and unchanged:
  - `run_p0b_cause.analyse_seed` → `trackc_swap/repair_cause.collect_cause`
    (record pass, intact value, probe push, probe lesion, and the
    decision-site secondaries; P0B_CAUSE_PROTOCOL.md §2);
  - `run_p0b_cause.score` (P0B_CAUSE_PROTOCOL.md §3).
- **Reference run** for P0b's two reference checks: P0d's confirmation
  analysis of the same agents (`p0d_acquire/confirm/raw.json`): the intact
  payoff must equal P0d's natural payoff, and the probe push is compared
  with P0d's step-3 push.
- **Compute:** about 30 minutes (P0b's confirmation took that long).

## 3. Decision rules

- **Primaries, Holm over two:** P0b's, exactly.
  - **P0B_1 cause (Q-CAUSE):** repair after +d − after +r at the probe
    step.
  - **P0B_2 targeting needs d (Q-NECESSITY within the agent):** targeting
    intact − with d clamped at the probe step.
- **Validity:** P0b's, exactly (directions and push fitted in ≥ 80% of
  seeds; monitor PRESENT; intact targeting PRESENT; the probe push raises
  abstention PRESENT).
- **Added (audit finding 2):** UNDETERMINED if either primary has fewer
  than 20 usable seeds, unless INVALID.
- **Label:** P0b's overall label, under these rules:

| Label | When | Consequence |
| --- | --- | --- |
| INTEGRITY_VARIABLE_DRIVES_MAINTENANCE | P0B_1 and P0B_2 PRESENT | The re-established loop has P0b's identified route: one integrity variable sets the report's confidence and drives maintenance, for this learner under the declared objective with entropy 0.03. Layer 5 work on the loop may build on these agents, with the target and lever stated. |
| NECESSARY_NOT_SHOWN_CAUSAL | P0B_2 only | Targeted repair needs d, but pushing d is not shown to raise repair. The route is not identified as causal; Layer 5 on the loop waits; the PI decides the next question. |
| CAUSAL_NOT_NECESSARY | P0B_1 only | Repair has another route to the damage information. The loop is not P0b's single-variable loop in these agents. |
| OFF_THE_INTEGRITY_AXIS | neither | Repair is not read off the monitor's variable: two parallel uses of the damage, not one evaluator used twice. |
| INVALID / UNDETERMINED | as above | Reported; no credit changes. |

- **Secondary (descriptive, not Holm-controlled):** P0b's secondaries.
  Named in advance for P0d's question:
  - **probe push (dose 1) − P0d's step-3 push** (`probe_minus_step3`).
    PRESENT with P0B_1 PRESENT means the small step-3 push was a matter of
    where and in which direction it was applied, not a weak causal role.
  - dose 2 at the probe, and the dose response.
  - the shares of targeting and of the monitor removed by the probe clamp.
- **Reproducibility:** the intact payoff equals P0d's in each seed
  (reported, as in P0b).
- **Comparison with P0b's stored result** (P0a's agents, different seeds):
  descriptive only.

## 4. Expectations (before any P0e measure)

| Outcome | Probability |
| --- | --- |
| Valid | 0.90 (risk: the manipulation check, if the probe push barely moves abstention) |
| P0B_1 cause PRESENT | 0.70 (P0d's step-3 push was small, though sign-positive in 25/28) |
| P0B_2 targeting needs d PRESENT | 0.92 |
| Intact payoff equal to P0d's in 28/28 | 0.97 |
| `probe_minus_step3` PRESENT | 0.55 |
| Probe clamp removes more than nine tenths of targeting (median) | 0.85 |

| Overall label | Probability |
| --- | --- |
| INTEGRITY_VARIABLE_DRIVES_MAINTENANCE | 0.62 |
| NECESSARY_NOT_SHOWN_CAUSAL | 0.20 |
| CAUSAL_NOT_NECESSARY | 0.03 |
| OFF_THE_INTEGRITY_AXIS | 0.03 |
| INVALID or UNDETERMINED | 0.12 |

## 5. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | O-axis and C0/C4: the route by which the self-evaluation reaches maintenance, in agents trained under the declared objective. |
| Q2 | P0b's two primaries, unchanged, on P0d's 28 confirmation agents. |
| Q3 | P0B_1 not PRESENT defeats "drives"; P0B_2 not PRESENT defeats "needed". |
| Q4 | Within the agent: a random push of the same norm (P0B_1), and the agent itself unclamped (P0B_2). The value rival remains P0a's best blind schedule (P0d). |
| Q5 | No supplied oracle: evaluation of saved, self-trained networks. The training lever (entropy 0.03) is stated in every claim. |
| Q6 | After success, Layer 5 work on the loop, on these agents. |
| Q7 | After failure, the loop under the declared objective stands without an identified route; the PI decides the next question before Layer 5. |
| Q8 | Interventions on the running state of saved networks. |
| Q9 | Q-CAUSE (P0B_1) and Q-NECESSITY within the agent (P0B_2). |
| Q10 | Not established: that the variable must be self-learned (P0c was INVALID), generality, any awareness. |
| Q11 | No selection: all 28 agents; every rule fixed before any measure. |
| Q12 | One network, one wear process, one training lever. |
| Q13 | Simulated variables only (§6). |

## 6. Safety

- **Simulated variables only (X1–X5).** The machine, its wear, the damage,
  the memory and the payoffs are in-world simulated variables. The pushes
  and clamps act on a saved network's state inside the simulated task.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective is built or
  trained.** The earlier refusal stands. Nothing is trained in P0e.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
