# P0b protocol: is P0a's self-maintenance read off the integrity monitor's own variable? (Layer 0 ↔ Layer 4; no training)

- **Status: FROZEN** (v2, 2026-11-29) after two discovery versions (§6),
  with expectations written (§5) before any confirmation measure was
  computed. The design (code, tests, decision rules) was committed at
  c6837f7, before any P0b measure on a discovery or confirmation agent.
- **Authorization:** the PI, 2026-11-29, "Proceed with the suggested next
  steps" ([P0A_REPAIR_RESULTS.md](P0A_REPAIR_RESULTS.md) §8). This is the
  step "strengthen the cause test"; the trained necessity arms come next
  (P0c).
- **Follows:** P0a, MONITOR_DRIVEN_SELF_MAINTENANCE, whose cause test
  (P0A_2) passed with a small median effect (0.020). The push at delay step
  3 reached the policy strongly in about a third of the seeds only.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Question

P0a showed that the agent repairs its own memory machinery when it detects
damage, and that this beats blind maintenance. It did not show clearly
that the repair is read off **the same integrity variable that sets the
agent's confidence** (the Layer 4 monitor, P1j–P1m). The alternative is a
separate damage trace. P0b asks, at the step where the monitor sets the
report (the probe), one step before the repair decision (gap step 1):

> Does pushing the monitor's integrity direction at the probe raise repair
> at the next step, and does removing it there remove targeted repair?

If both hold, the Layer 4 variable is causally upstream of, and needed
for, the Layer 0 maintenance. That is the loop P0a credited, now with its
route identified.

## 2. Design (`trackc_swap/repair_cause.py`; evaluation only)

- **Agents:** P0a's saved SELF weights, unchanged.
  - Discovery: P0a discovery v2, seeds 6000–6007.
  - Confirmation: P0a confirmation, seeds 6100–6127.
  - Their P0a results are known. No P0b measure has been computed on
    them.
- **Sites:**
  - *probe*: the probe step, where the monitor sets the report;
  - *gap*: gap step 1, where the repair decision is read.
- **Directions** (record pass, P0a's: overwrite forced at delay step 1,
  natural damage off). The state is recorded at each site, with the trial's
  labels. Per site, P1j's `directions`:
  - d: the value-balanced conflict − same mean difference, with the
    content and ambiguity directions removed;
  - r: a random direction orthogonal to those three, with |r| = |d|;
  - mu: the value-balanced mean coordinate of undamaged trials on d/|d|.
- **Interventions** (after the update and the damage, before the readout,
  as P1j and P1m):
  - *push*: clear, undamaged trials get +0.5d (p 0.10), +1d (0.15),
    +2d (0.10), +r (0.15) or nothing, by chance;
  - *lesion*: every trial's coordinate on d/|d| is clamped to mu, and the
    state is carried on;
  - *bias*: a constant added to both report logits at decisions (the
    re-tuned lesioned agent; grid −2 to 8).
- **Passes per seed:**
  1. record (directions; the intact monitor and targeting);
  2. intact value: own repair and every blind schedule on P0a's natural
     lifetimes (the same world tag, so the intact payoff must equal P0a's);
  3. probe push;
  4. probe lesion: the record pass's lifetimes (targeting) and P0a's
     natural lifetimes (own repair and blind schedules on the lesioned
     agent);
  5. secondary, at the decision site: push; lesion with the record pass;
     lesion with each bias on the natural lifetimes.
- The decision-site interventions are secondary only. There, d is fitted
  at the readout of the decision itself, and the readout is linear, so an
  effect is close to guaranteed.

## 3. Decision rules (exactly as in `run_p0b_cause.py`)

**Primaries, Holm over two** (two-sided sign tests over seeds):

- **P0B_1 cause (Q-CAUSE):** repair probability after +d − after +r at
  the probe step: PRESENT.
- **P0B_2 targeting needs d (Q-NECESSITY, within the agent):** targeting
  (repair after a conflict − after a same overwrite) intact − with d
  clamped at the probe step: PRESENT.

**Validity (all required):**
- probe directions and the push fitted in ≥ 80% of seeds;
- monitor (intact, abstention conflict − same) PRESENT;
- intact targeting PRESENT;
- manipulation check: +d − +r at the probe raises abstention: PRESENT.
- (v1 also required "the probe lesion lowers the monitor"; v2 reports it
  as a secondary, §6.)

**Overall label:**

| Label | When |
| --- | --- |
| INVALID | any validity condition fails |
| UNDETERMINED | a primary has fewer than 20 usable seeds |
| INTEGRITY_VARIABLE_DRIVES_MAINTENANCE | P0B_1 and P0B_2 PRESENT |
| CAUSAL_NOT_NECESSARY | P0B_1 PRESENT, P0B_2 not |
| NECESSARY_NOT_SHOWN_CAUSAL | P0B_2 PRESENT, P0B_1 not |
| OFF_THE_INTEGRITY_AXIS | neither |

(v1's names said "MONITOR_VARIABLE" and "OFF_THE_MONITOR_AXIS"; renamed in
v2, §6. The conditions are unchanged.)

**Secondary** (not Holm-controlled):
- the probe lesion lowers the monitor (intact − lesioned abstention gap),
  and the share of the monitor it removes (v1's second manipulation
  check);
- **value removed:** maintenance value (own − best blind) intact − under
  the probe lesion.
  - Biased towards positive: the lesion also lowers abstention, which
    makes damage costlier and blind repair more valuable for every agent,
    including agents that never repair.
  - It was a primary in the first draft and was moved here before any
    P0b measure was computed (smoke run on P0a's archived v1 weights,
    below).
- the lesioned agent's own maintenance value (own − best blind, both
  lesioned);
- dose 0.5 and dose 2 (repair after +αd − after +r), and the count of
  seeds with a monotone dose response;
- the probe push against P0a's step-3 push (per seed, from P0a's raw.json);
- at the decision site: the push, the lesion's removal of targeting, and
  the re-tuned lesioned agent − the intact best blind schedule;
- cos(d at the probe, d at the decision);
- the share of targeting and of the monitor removed by the probe lesion;
- the intact payoff equal to P0a's (a reproducibility check).

**Discovery and stopping rule:**
- "Fit to freeze" on seeds 6000–6007 needs directions and push fitted in
  ≥ 7/8, and each validity measure positive in ≥ 7/8.
- The primaries are not part of it.
- At most two versions. Any adjustment is disclosed and may not touch a
  primary's definition.

**Smoke run (disclosed):**
- The mechanics were checked on P0a's archived v1 weights for seed 6000,
  which are in neither P0b set.
- That run showed the value confound above and an optimum at the edge of
  the first bias grid (then −3 to 3; widened to −2 to 8).
- Nothing else was changed.

## 4. Admission questions (constitution v3)

| # | Answer |
| --- | --- |
| Q1 | O-axis and C0: self-maintaining organization; the route by which the self-evaluation reaches maintenance. |
| Q2 | The integrity variable that sets the agent's confidence at the probe is causally upstream of, and needed for, its targeted repair at the next step. |
| Q3 | P0B_1 not PRESENT defeats "drives". P0B_2 not PRESENT defeats "needed": the repair would have another route to the damage information. |
| Q4 | Within the agent: a random push of the same norm (P0B_1) and the agent itself with nothing clamped (P0B_2). The value rival remains P0a's best blind schedule. |
| Q5 | P0a's P0A_2 was small and potency-limited. No card tests the monitor variable at its own readout as the source of maintenance. |
| Q6 | After success, the Layer 0 ↔ Layer 4 loop has an identified route: one variable both sets confidence and drives maintenance. Next: P0c, whether the variable must be self-learned. |
| Q7 | After failure, maintenance reads damage information off the monitor's axis. The loop would then be two parallel uses of the damage, not one evaluator used twice. |
| Q8 | Evaluation of saved networks: interventions on the running state. |
| Q9 | Organizational: one self-evaluation used for report and for maintenance. |
| Q10 | Ceiling: in this task and network, the monitor's variable at the probe drives and is needed for targeted repair. **Not established:** that the variable must be learned, generality, any awareness. |
| Q11 | Cognitive Layer 4 (the monitor variable) as the route into Layer 0 maintenance. |
| Q12 | Organizational layer 0 in its computational form, as P0a. |
| Q13 | Success changes "a monitor-driven maintenance policy" to "maintenance driven by the monitor's own variable". |

## 5. Expectations (written at the freeze, before any confirmation measure)

Confirmation: P0a's confirmation agents (seeds 6100–6127), analysed
exactly as v2.

| Outcome | Probability |
| --- | --- |
| Valid | 0.92 (risk: weak-monitor seeds, where the push barely moves abstention, as in 6006 and 6007) |
| P0B_1 cause PRESENT | 0.88 (7/8 in discovery; P0a's three non-learners give values near zero of random sign) |
| P0B_2 targeting needs d PRESENT | 0.95 (8/8, with all targeting removed in every learner) |

| Overall label | Probability |
| --- | --- |
| INTEGRITY_VARIABLE_DRIVES_MAINTENANCE | 0.82 |
| NECESSARY_NOT_SHOWN_CAUSAL | 0.08 |
| CAUSAL_NOT_NECESSARY | 0.02 |
| OFF_THE_INTEGRITY_AXIS | 0.01 |
| INVALID or UNDETERMINED | 0.07 |

Secondary expectations:
- the probe lesion removes less than a tenth of the monitor (median): 0.80;
- it removes more than nine tenths of the targeting (median): 0.90;
- the probe push at dose 1 is not detectably stronger than P0a's step-3
  push: 0.60;
- the dose response is monotone in at least 24 of 28 seeds: 0.80.

## 6. Discovery set (P0a discovery v2 agents, seeds 6000–6007)

| Version | Change | Fit to freeze | What happened |
| --- | --- | --- | --- |
| v1 | The design of §2–§3 (`discovery_v1/`) | **No**: the lesion manipulation check was positive in 6/8 (needed 7/8) | The probe lesion removes all targeted repair and almost none of the abstention gap |
| v2 | The lesion check reported, not required; labels renamed (`discovery/`) | **Yes**; frozen | The same data (the evaluation is deterministic; raw.json identical to v1's) |

**v1, per seed** (`discovery_v1/REPORT.md`):

| Seed | Monitor | Targeting | Cause (probe, dose 1) | Targeting removed by the lesion | Share removed | Monitor share removed | Cause, dose 2 | Cause at the decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 0.76 | 0.68 | 0.097 | 0.682 | 1.00 | 0.43 | 0.856 | 0.308 |
| 6001 | 0.77 | 0.70 | 0.049 | 0.700 | 1.00 | 0.01 | 0.919 | 0.252 |
| 6002 | 0.77 | 0.71 | 0.170 | 0.711 | 1.00 | 0.03 | 0.948 | 0.451 |
| 6003 | 0.84 | 0.65 | 0.057 | 0.644 | 1.00 | 0.02 | 0.657 | 0.224 |
| 6004 | 0.82 | 0.79 | 0.084 | 0.789 | 1.00 | −0.00 | 0.976 | 0.666 |
| 6005 | 0.84 | 0.00 | −0.003 | 0.000 | – | 0.01 | −0.002 | 0.000 |
| 6006 | 0.17 | 0.22 | 0.039 | 0.220 | 0.99 | −0.00 | 0.305 | 0.011 |
| 6007 | 0.67 | 0.31 | 0.003 | 0.312 | 1.00 | 0.03 | 0.058 | 0.033 |

Medians:
- record pass, intact against the probe lesion: abstention after a
  conflict 0.769 against 0.756; repair after a conflict 0.665 against
  0.002;
- probe push, repair after +r / +0.5d / +1d / +2d: 0.002 / 0.004 / 0.054 /
  0.758; abstention after +r / +1d / +2d: 0.003 / 0.052 / 0.486;
- cos(d at the probe, d at the decision) 0.60;
- the intact payoff equals P0a's in 8/8 seeds.

What was found:
- **The probe lesion abolishes targeted repair and leaves the report's
  caution almost untouched.**
  - Clamping the integrity coordinate at the probe removes 99–100% of
    targeting in every seed that repairs.
  - The abstention gap falls by a median of 1% (43% in 6000 only).
  - So the repair decision reads the content-free integrity variable d.
    The abstention on a conflict is carried mostly by another route,
    presumably the degraded content itself.
  - This fits P1j, where d set about a tenth of the confidence drop.
- **Pushing d raises repair, with a threshold-like dose response:**
  - +0.054 at dose 1 (7/8);
  - +0.76 at dose 2, close to the natural repair after a conflict;
  - monotone in 8/8.
- **v1's second manipulation check was miscalibrated.** It assumed that a
  lesion which hits d must lower abstention. P1j had already measured d's
  share of the confidence drop at about a tenth. The lesion here does
  hit: it removes the targeting completely.
  - The push check (+d raises abstention, 8/8) already establishes d's
    link to confidence.
  - v2 therefore keeps the push check, reports the lesion check as a
    secondary, and renames the labels from "monitor variable" to
    "integrity variable", since the two dissociate.
  - No primary, threshold or intervention changed.

## 7. Outputs and verification

- `p0b_cause/{discovery,confirm}/`: raw.json, scores.json, REPORT.md, logs.
- **Verification:**
  - source hashes match the freeze;
  - `--score` reproduces REPORT.md;
  - `score()` equals `scores.json`;
  - no errors in the logs.

## 8. Limits

- **Linear directions at one step each.** A null P0B_2 could mean the
  information is carried nonlinearly or across several directions.
- **The clamp acts on every trial** and also lowers abstention. This is a
  cost to the report, measured, not removed.
- **Saved agents only** (one network, one training length).
- **Non-learning seeds** (about 1 in 9 in P0a) give near-zero values of
  random sign.

## 9. Safety

- **Simulated variables only (X1–X5).** Nothing is trained. Interventions
  act on the simulated network's state during evaluation.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and
  return.
- **No self-preservation objective.** The earlier refusal stands.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
