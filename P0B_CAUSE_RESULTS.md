# P0b results: INTEGRITY_VARIABLE_DRIVES_MAINTENANCE (Layer 0 ↔ Layer 4; no training)

- **Protocol:** [P0B_CAUSE_PROTOCOL.md](P0B_CAUSE_PROTOCOL.md).
  - Design committed at c6837f7, before any P0b measure on a discovery or
    confirmation agent.
  - Frozen at 88edf0a (v2), after two discovery versions and before any
    confirmation measure. Nothing has changed since the freeze.
- **Follows:** [P0A_REPAIR_RESULTS.md](P0A_REPAIR_RESULTS.md) §8
  ("strengthen the cause test").
- **Run:**
  - Evaluation only: `collect_cause` on P0a's saved SELF agents.
  - Discovery: P0a discovery v2 agents (6000–6007).
  - Confirmation: P0a confirmation agents (6100–6127).
  - Report: [p0b_cause/confirm/REPORT.md](p0b_cause/confirm/REPORT.md).
- **Verification:**
  - All 35 source hashes recorded in raw.json equal the files at the freeze
    commit 88edf0a.
  - `--score` reproduces REPORT.md byte for byte.
  - `score()` equals `scores.json`.
  - No error in the analysis logs.
  - The intact payoff equals P0a's in 28/28 seeds.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**Overall: INTEGRITY_VARIABLE_DRIVES_MAINTENANCE (valid).** The agent's
repair is read off the content-free integrity variable d at the probe step:
- pushing d there raises repair at the next step;
- clamping it there removes targeted repair completely.

The same clamp leaves the report's caution almost untouched.

- **Validity:**
  - directions and push fitted in 28/28 seeds;
  - monitor PRESENT (28/28, median 0.73);
  - intact targeting PRESENT (25/28, median 0.64);
  - the probe push raises abstention: PRESENT (23/27, median 0.011).

| Test (frozen rules) | Seeds > 0 | Holm p | Median | Label |
| --- | --- | --- | --- | --- |
| P0B_1 cause: repair after +d − after +r at the probe | 25/28 | < 0.0001 | 0.042 | PRESENT |
| P0B_2 targeting needs d: targeting intact − with d clamped at the probe | 26/28 | < 0.0001 | 0.641 | PRESENT |

## 2. Values (medians over 28 seeds)

**Record pass** (forced overwrite at delay step 1):

| Measure | Intact | d clamped at the probe | d clamped at the decision |
| --- | --- | --- | --- |
| Abstention after a conflict | 0.754 | 0.730 | 0.755 |
| Abstention after a same overwrite | 0.006 | 0.005 | 0.006 |
| Repair after a conflict | 0.645 | 0.0007 | 0.0011 |
| Repair after a same overwrite | 0.0025 | 0.0007 | 0.0008 |

**Push passes** (clear undamaged trials; repair probability, and
abstention at the probe):

| Push | Repair, pushed at the probe | Abstention, pushed at the probe | Repair, pushed at the decision |
| --- | --- | --- | --- |
| none | 0.0008 | – | 0.0007 |
| +r | 0.0013 | 0.004 | 0.0014 |
| +0.5d | 0.0036 | 0.003 | 0.020 |
| +1d | 0.048 | 0.013 | 0.244 |
| +2d | 0.526 | 0.301 | 0.883 |

**Other measures:**

| Measure | Value |
| --- | --- |
| Share of targeting removed by the probe clamp | 0.9999 |
| Share of the monitor (abstention gap) removed by the probe clamp | 0.019 (> 0.1 in 4/28 seeds; at most 0.19) |
| cos(d at the probe, d at the decision) | 0.56 |
| Payoff per lifetime: intact own / intact best blind | 17.89 / 15.89 |
| Payoff per lifetime, probe clamp: own / best blind / never | 11.50 / 15.78 / 11.30 |
| Decision clamp with the best re-tuned bias (median best +5) | 14.96 |

**Secondary measures:**

| Measure | Seeds > 0 | Median | Label |
| --- | --- | --- | --- |
| The probe clamp lowers the monitor | 21/28 | 0.012 | PRESENT (small) |
| Dose 0.5 | 24/28 | 0.002 | PRESENT |
| Dose 2 | 25/28 | 0.524 | PRESENT |
| Dose response monotone | 26/28 | – | – |
| Probe push (dose 1) − P0a's step-3 push | 16/28 | 0.004 | NOT_DETECTED |
| Push at the decision | 25/28 | 0.241 | PRESENT |
| Targeting removed by the decision clamp | 25/28 | 0.642 | PRESENT |
| Re-tuned decision-clamped agent − intact best blind | 2/28 | −0.87 | REVERSED |
| The lesioned agent's own maintenance value (own − best blind) | 0/28 | −4.18 | REVERSED |
| Value removed (biased, see protocol §3) | 27/28 | 6.01 | PRESENT |

## 3. What was found

- **Targeted repair runs entirely through d.**
  - In every seed that repairs, clamping the integrity coordinate at the
    probe step removes 99–100% of the targeting at the next step. The
    exceptions are 6100, 6125 and 6127, which never repair.
  - After the clamp the agent repairs no more after a conflict than
    after a harmless overwrite (0.0007 against 0.0007).
  - Its own repair is then worth 4.2 per lifetime less than a blind
    schedule.
- **The report's caution runs mostly elsewhere.**
  - The same clamp removes a median of 2% of the abstention gap. Only 4
    seeds lose more than a tenth, and none more than 0.19.
  - The agent still abstains after 73% of conflicts. Most of its caution
    comes from another route, presumably the degraded content itself.
    This matches P1j, where d carried about a tenth of the confidence
    drop.
  - So the Layer 4 integrity variable is a minor input to the report and
    the whole input to maintenance.
- **Pushing d raises repair, with a threshold.**
  - +0.5d does little (0.004), +1d raises repair to 0.048 (25/28), and
    +2d to 0.53, close to the natural repair after a conflict.
  - The dose response is monotone in 26/28 seeds.
  - At dose 1 the probe push is no stronger than P0a's step-3 push (16/28,
    median +0.004). So P0a's small cause effect was the size of the push,
    not where it was applied. A natural-size shift of the mean lands below
    the repair threshold; real conflicts scatter beyond it.
- **At the decision step** (secondary; d fitted at the readout):
  - a push raises repair (0.24 at dose 1, 0.88 at dose 2);
  - a clamp removes targeting completely;
  - no re-tuned constant bias recovers the value (best 14.96 against the
    blind 15.89).
  - The decision-step and probe-step directions are partly aligned
    (cos 0.56).
- **The flagged value measure behaved as the protocol warned.** "Value
  removed" is positive even in two of the three seeds that never repair
  (6125 0.18, 6127 0.16): the clamp lowers abstention and makes blind
  repair more valuable. It is not used.

## 4. Against the discovery set and the expectations

| Outcome | Expected (§5) | Result |
| --- | --- | --- |
| Valid | 0.92 | Yes |
| P0B_1 PRESENT | 0.88 | Yes (25/28) |
| P0B_2 PRESENT | 0.95 | Yes (26/28) |
| INTEGRITY_VARIABLE_DRIVES_MAINTENANCE | 0.82 | **This** |
| The probe clamp removes < 0.1 of the monitor (median) | 0.80 | Yes (0.019) |
| It removes > 0.9 of targeting (median) | 0.90 | Yes (0.9999) |
| Probe push not detectably stronger than step 3 | 0.60 | Yes (16/28) |
| Monotone dose response in ≥ 24/28 | 0.80 | Yes (26/28) |

- Discovery and confirmation agree in every measure:

  | Measure | Discovery | Confirmation |
  | --- | --- | --- |
  | Targeting removed | 1.00 | 1.00 |
  | Monitor removed | 0.013 | 0.019 |
  | Cause at dose 1 | 0.053 | 0.042 |
  | Cause at dose 2 | 0.76 | 0.52 |

- **One disclosed adjustment** (v1 → v2, before confirmation; protocol
  §6). v1 required the probe lesion to lower the monitor. That held in
  6/8 seeds, because d carries little of the abstention. v2 reports it as a
  secondary and renames the labels; the data were identical. In
  confirmation the check would have passed (21/28 PRESENT), but by a
  median of only 0.012.

## 5. Reading

In layer terms:

- **The Layer 0 ↔ Layer 4 loop now has an identified route.** P1j found
  a content-free integrity variable d that sets a tenth of the agent's
  confidence drop (Layer 4). P0a found that the agent maintains its own
  memory machinery on the evidence of damage (Layer 0). P0b shows that
  this maintenance is driven by d and needs it, at the step where d is
  formed.
- **The two uses of damage dissociate.**
  - *The report* (how cautious to be about this trial's content) mostly
    reads the degraded content itself. Removing d barely changes it.
  - *Maintenance* (whether my machinery needs repair) reads only d.
    Removing d abolishes it, and nothing else in the state substitutes,
    even one step later.

  The content-free evaluation is the part that is about the system
  rather than about the world. It is exactly the part maintenance uses.
- **A refinement of what the Layer 4 block is.** The monitor credited in
  P1g–P1p is not mainly a confidence signal, since d carries little of
  the confidence. It is an evaluation of the system's own integrity, and
  its main consumer in a world where the substrate can be maintained is
  maintenance.
- **What is not shown:**
  - that d must be self-learned (P0c, the supplied-analyzer rival, is
    next);
  - that the code is linear in other networks;
  - generality beyond this task and wear process.

## 6. Limits

- **Linear directions, one step each.** A clamp of one direction at one
  step removes all targeting. Other routes could exist in other networks
  or training lengths.
- **The clamp acts on every trial.** It also lowers abstention slightly,
  which is a measured cost to the report.
- **Saved agents only** (one network, one training length). The agents and
  their P0a results were known before P0b. The P0b measures were not.
- **The push's natural size is the mean conflict − same shift,** which
  lands below the repair threshold. The dose response, not dose 1 alone,
  is the informative result.
- **3/28 agents never repair** and give near-zero values of random sign.

## 7. Files

| Path | Contents |
| --- | --- |
| `trackc_swap/repair_cause.py` | P0bAgent (probe and decision hooks), site directions, push and lesion passes |
| `run_p0b_cause.py` | Analysis, scoring, report |
| `test_p0b_cause.py` | 6 tests (no hook reproduces P0a, the clamp acts only at its site, push logging, bias, directions, no operator variables) |
| `p0b_cause/discovery_v1/`, `discovery/` | Discovery v1 and v2 (identical data) |
| `p0b_cause/confirm/` | raw.json, scores.json, REPORT.md, logs |

## 8. Next steps (for the PI; not authorized by this card)

- **P0c (designed and running, under the same authorization):** a
  separately trained agent given an exact damage analyzer. Does a supplied
  evaluator displace the self-learned maintenance loop?
- **Layer 5 on the loop:** a lifetime agent that schedules its own
  maintenance from the history of d. That would test Layer 5 on the
  credited loop rather than on a supplied estimate (P5a).
- **The dissociation as a test in its own right:** does a second consumer
  (P1l's read-out) of d also read the system rather than the content,
  across damage kinds (P1k)?

> **Audit note (2026-11-29):** the protocol's "fewer than 20 usable seeds
> = UNDETERMINED" rule is implemented by a shared helper with a minimum of
> 14. This changes no verdict here (two primaries n = 28). The lifetime-boundary bootstrap
> (audit finding 1) applies to these agents' training. See
> [AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md).

> **Forward note (2026-11-29):** P0c, the supplied-analyzer rival, came out
> INVALID. The supplied arm learned targeted repair in only 17/28 seeds, so
> its displacement comparison is not credited; see
> [P0C_SUPPLIED_RESULTS.md](P0C_SUPPLIED_RESULTS.md). "d must be
> self-learned" remains not shown.

> **S1 note (2026-11-30):** the agents measured here are P0a's stored
> agents, trained with the original lifetime-boundary target. P0b's cause
> and necessity results describe those agents and are unchanged. Under the
> corrected target the same learner acquires targeted repair in 17/28 seeds
> (P0a's frozen scorer: NO_TARGETED_REPAIR), so P0a's result is qualified
> (see [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md)). P0b's tests were
> not repeated on the corrected-target agents.

> **P0d note (2026-11-30):** with the corrected target and entropy
> coefficient 0.03, the loop forms reliably on fresh seeds
> ([P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md); 25/28 learners, P0a's
> full label). Their push effect is much smaller than P0a's stored agents'
> (median 0.0010 against 0.020). This card's tests have not been run on
> those agents; doing so is P0d's recommended next step.

> **P0e note (2026-11-30):** this card's tests, unchanged, were run on
> P0d's agents (corrected target, entropy 0.03):
> INTEGRITY_VARIABLE_DRIVES_MAINTENANCE, valid; P0B_1 25/28 (median 0.0045,
> a ninth of this card's), P0B_2 26/28 (99.7% of targeting removed). See
> [P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md).

## 9. Safety

- **Simulated variables only (X1–X5).** Nothing was trained. The
  interventions acted on a simulated network's state during evaluation.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and
  return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands.
  - The maintenance studied restores a simulated memory's reliability for
    the task. It does not extend the episode or relate to the operator
    stop.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
