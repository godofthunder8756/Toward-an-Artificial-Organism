# P0e results: the re-established loop is read off the integrity variable, with a weaker push response

- **Protocol:** [P0E_CAUSE_PROTOCOL.md](P0E_CAUSE_PROTOCOL.md).
  - Frozen at 28e853e with the code and tests, before any P0e measure.
  - No discovery stage (P0b's frozen v2 design applied unchanged). Nothing
    was changed after the freeze.
- **Follows:** [P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md) §8.
  Authorized by the PI ("Proceed with the recommended next step").
- **Run:** evaluation only. P0b's `analyse_seed` and `score`, imported
  unchanged, on P0d's 28 confirmation agents (6300–6327; zero continuation,
  entropy coefficient 0.03). Report:
  [p0e_cause/confirm/REPORT.md](p0e_cause/confirm/REPORT.md).
- **Verification:**
  - All 44 source hashes in raw.json equal the files at the freeze commit
    28e853e.
  - `--score` reproduces REPORT.md byte for byte, and `score()` equals
    `scores.json`.
  - No error in the analysis logs.
  - **Provenance:** all loaded project modules equal their freeze versions;
    the tracked tree was clean; the 28 checkpoint hashes equal those P0d's
    confirmation analysis recorded (also checked before the analysis ran).
  - The intact payoff equals P0d's natural payoff in 28/28 seeds.
- Astra review waived by the PI. **No consciousness claim.**

## 1. Declared result

**INTEGRITY_VARIABLE_DRIVES_MAINTENANCE (valid)**, for agents trained under
the declared objective with entropy coefficient 0.03 in phase 2. At least
20 usable seeds for each primary (28 and 28).

- **Validity:** directions and push fitted in 28/28; monitor PRESENT
  (28/28, median 0.77); intact targeting PRESENT (26/28, 0.52); the probe
  push raises abstention PRESENT (25/28, 0.019).

| Primary (Holm over two) | Seeds > 0 | Holm p | Median | Label |
| --- | --- | --- | --- | --- |
| P0B_1 cause: repair after +d − after +r at the probe | 25/28 | < 0.0001 | 0.0045 | PRESENT |
| P0B_2 targeting needs d: targeting intact − with d clamped at the probe | 26/28 | < 0.0001 | 0.507 | PRESENT |

## 2. Values (medians over 28 seeds)

Against P0b's stored result on P0a's agents (seeds 6100–6127; descriptive,
different seeds):

| Measure | P0b (P0a's agents) | P0e (P0d's agents) |
| --- | --- | --- |
| P0B_1 cause, dose 1 (repair after +d − after +r) | 0.042 (25/28) | 0.0045 (25/28) |
| Dose 0.5 | 0.002 (24/28) | 0.0007 (20/28) |
| Dose 2 | 0.524 (25/28) | 0.284 (26/28) |
| Dose response monotone | 26/28 | 25/28 |
| Repair on clear undamaged trials: none / +r / +1d / +2d | 0.0008 / 0.0013 / 0.048 / 0.526 | 0.0011 / 0.0015 / 0.0091 / 0.288 |
| Repair after a real conflict (intact) | 0.645 | 0.520 |
| P0B_2: targeting removed by the probe clamp | 0.641 (26/28) | 0.507 (26/28) |
| Share of targeting removed | 0.9999 | 0.997 |
| Share of the monitor removed by the same clamp | 0.019 | 0.019 |
| Manipulation: abstention after +d − after +r | 0.011 (23/27) | 0.019 (25/28) |
| Probe push (dose 1) − step-3 push | 0.004 (16/28), NOT_DETECTED | 0.0023 (18/28), NOT_DETECTED |
| Push at the decision (secondary) | 0.241 (25/28) | 0.076 (26/28) |
| Targeting removed by the decision clamp | 0.642 (25/28) | 0.510 (25/28) |
| Re-tuned decision-clamped agent − intact best blind | −0.87 (2/28), REVERSED | −0.24 (6/28), REVERSED |
| Lesioned agent's own maintenance value | −4.18 (0/28) | −3.70 (0/28) |
| cos(d at the probe, d at the decision) | 0.56 | 0.43 |

Payoff per lifetime (P0e): intact own 17.79, best blind 15.72, never 11.33;
with d clamped at the probe: own 11.89, best blind 15.65, never 11.05.

The three P0d non-learners (6302, 6316, 6317) give values near zero on
both primaries, as P0a's three non-learners did in P0b.

## 3. What was found

- **Necessity is complete.** Clamping the integrity variable d at the probe
  step removes 99.7% of targeted repair (median), and leaves the report's
  caution almost untouched (1.9% of the monitor removed). The agent's
  maintenance has no route to the damage information except d.
- **Cause is present but weak at the natural scale.** Pushing d by one unit
  (the fitted conflict − same separation) on an undamaged trial raises
  repair from 0.0015 (random push) to 0.0091. A real conflict gives 0.52.
  So a unit push reproduces under 2% of the natural repair response, against
  about 7% in P0a's agents. Twice the push gives 0.29: the response is
  steep, and monotone in 25/28 seeds.
- **P0d's question is answered: a weaker gain, not a different direction.**
  The probe push, fitted where the monitor sets the report, is not
  detectably stronger than P0d's step-3 push (18/28, NOT_DETECTED), as it
  was not in P0b. The small step-3 push therefore reflects a smaller
  sensitivity of repair to d in these agents, not a push in a direction the
  repair does not read.
- **The decision site behaves as in P0b**, at a smaller scale: the push
  there is larger (0.076) than at the probe, the clamp there also removes
  targeting, and no re-tuned bias makes the clamped agent beat blind
  maintenance in most seeds.

## 4. Against the expectations (protocol §4)

| Expectation | Probability | Outcome |
| --- | --- | --- |
| Valid | 0.90 | yes |
| P0B_1 PRESENT | 0.70 | yes |
| P0B_2 PRESENT | 0.92 | yes |
| Intact payoff equal to P0d's in 28/28 | 0.97 | yes |
| `probe_minus_step3` PRESENT | 0.55 | no (18/28) |
| Probe clamp removes > 9/10 of targeting | 0.85 | yes (0.997) |
| INTEGRITY_VARIABLE_DRIVES_MAINTENANCE | 0.62 | yes |

## 5. Reading (layer terms)

- **Layer 0 ↔ Layer 4:** the loop re-established by P0d under the declared
  objective has P0b's identified route. One integrity variable sets the
  report's confidence (Layer 4) and drives and is needed for the agent's
  maintenance of its own memory machinery (Layer 0, computational form).
  This holds for this learner trained with zero continuation and entropy
  coefficient 0.03.
- **Credit:** Q-EXIST and Q-LEARN (P0d); Q-CAUSE (P0B_1) and Q-NECESSITY
  within the agent (P0B_2) here. Not established: that the variable must be
  self-learned (P0c was INVALID), generality, any awareness.
- **Qualification:** the causal gain of d on repair is weaker than in P0a's
  agents. At a natural-size push, d's causal contribution is small; the
  natural response needs either a larger excursion of d or d together with
  other state that a real conflict also changes. Necessity does not depend
  on this: without d, targeted repair is gone.
- **Consequence (frozen, §3):** Layer 5 work on the loop may build on these
  agents, with the target and the lever stated.

## 6. Limits

- One learner, one network, one wear process, one training lever.
- The comparison with P0b is descriptive: different seed sets and training,
  no paired test.
- "Weaker gain, not another direction" rests on a secondary that was named
  in advance but is not Holm-controlled, and on P0b's directions only (the
  content and ambiguity directions removed). A direction fitted to the
  repair readout itself is not tested at the probe.
- Whether a real conflict changes state beyond d that the repair also needs
  is not tested.
- P0c (whether d must be self-learned) is not redone.

## 7. Files

| Path | Contents |
| --- | --- |
| `P0E_CAUSE_PROTOCOL.md` | Protocol (frozen 28e853e) |
| `run_p0e_cause.py`, `test_p0e_cause.py` | Runner (P0b reused unchanged) and tests (8) |
| `p0e_cause/confirm/` | raw.json, scores.json, REPORT.md, provenance.json |
| `p0e_cause/*.log` | Analysis logs |

## 8. Next steps (for the PI; not authorized by this card)

- **Layer 5 on the loop**, on P0d's agents, as the frozen consequence
  allows. The program's next layer can now build on a Layer 0 ↔ Layer 4
  loop that is acquired under the declared objective and has an identified
  route.
- **P5a under the corrected objective** (S1's frozen consequence), with
  entropy as a candidate stabilizer for the γ 0.998 collapse seen in P5a
  and in P0d.
- Optional, cheaper: test whether a real conflict carries the repair
  through state beyond d (push d together with the conflict's other state
  change), to explain the weak gain. It does not block Layer 5.

> **P0f note (2026-11-30):** the weak gain was explained by P0f
> ([P0F_SUFFICIENCY_RESULTS.md](P0F_SUFFICIENCY_RESULTS.md)):
> SPREAD_AND_STATE_BEYOND_D. Transplanting a real conflict's whole change
> of state at the probe reproduces 96% of natural repair targeting; its
> part along d gives 7%, its part outside d 0.4%. Repair reads d jointly
> with the conflict's other state change. This card's credit stands; d is
> needed, not sufficient.

## 9. Safety

- **Simulated variables only (X1–X5).** The machine, its wear, the damage,
  the memory and the payoffs are in-world simulated variables. The pushes
  and clamps act on a saved network's state inside the simulated task.
- **No operator, stop, shutdown or host variable exists in the world
  (tested).** The operator stop stays outside the agent's world and return.
- **No shutdown-resistance or self-preservation objective was built or
  trained.** The earlier refusal stands. Nothing was trained in P0e.
- **Additive modules only.** Earlier modules are unchanged and hash-pinned.
