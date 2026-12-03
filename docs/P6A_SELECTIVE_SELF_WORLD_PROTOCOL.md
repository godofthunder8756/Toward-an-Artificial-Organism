# P6a two consumers with separate world and integrity questions

**Engineering discovery.** P5zz finds little influence on the old
reporting decision even when a hindsight selector chooses the late
wiring. Test whether the same attended carrier can support two
consumers with different informational needs when the world
consumer answers a retrospective question. This is a probe of a
different consumer design for N2, with an N4 discrimination test.

At the end of maintained recurrence and before the later task
observations are delivered, give two readouts the same local
information: the 24-coordinate carrier and two absolute prediction
discrepancies. Fit the first readout to answer whether an observable
ambiguity cue was present at the first or fourth probe. Which query
is asked can be chosen after wear. Fit the second readout to judge
whether its own carrier was corrupted. It receives no fault label,
clean carrier or world ambiguity target at inference. Hold the known
power budget at 96 writes per stage, with six early data contacts and
four late data plus two witness contacts. Keep the P5zr selectors and
P5zs projection fixed. Each selector recomputes its contacts from
the currently running carrier, using the existing reserve.

Compare a frozen carrier with a jointly trained one initialized from
the same checkpoint. Both learn 32-unit hidden readouts for the two
world queries and the integrity decision. Only the jointly trained
variant can tune the existing recurrent cell. Use 28 AdamW epochs
at .002, batch 192, with learning from the P5r development histories.
Train on half healthy and half random six-coordinate overwrites.
Use a .05 mean-square anchoring penalty to the frozen clean
pre-wear carrier for both conditions. At test, use independent P5r
world batches 3400–3407 and the P5zu fault mixture, including unseen
six-coordinate erasures. Fit a same-data suffix-only logistic world
control and a carrier-only logistic integrity control.

Test matched readout interventions through two separate swaps
using the same seeded batch derangement. Swap only the residual features while holding
the current carrier identical. Swap only the carrier while holding
the two residual features fixed. These are interventions on readout
inputs. They grant no claim of naturally occurring consistency or
identity discrimination. Measure discrimination and Brier loss.
Report the acquired carrier's effect on the two original downstream
head decisions as a diagnostic of interference.

Pass if both world AUROCs exceed .70 and their suffix rivals by .08,
both integrity AUROCs exceed .75 and their state-only rivals by .075,
and the swaps selectively hurt the intended reader in six of eight
substrates. Specifically, require at least .04 mean world Brier
increase after the carrier swap and .03 mean integrity Brier
increase after swapping residuals. The absolute cross-effect must
be at most .03 for each. Integrity discrimination scores each fault
against healthy cases and the swap loss pools the registered mix.
Priors are .9 for valid parity, .55 for learned world decoding and
.25 for the joint gate. Readout responses are held-fixed, with no
live payoff or phenomenological claim.

| Admission | Answer |
| --- | --- |
| Q1 | Test distinct world and internal evaluation uses of the same maintained state for N2 and N4. |
| Q2 | Can one maintained carrier support both a delayed world answer and an independently perturbable integrity readout? |
| Q3 | Failure of either held-out score or selective swaps. |
| Q4 | Same feature access across the two heads, paired swaps, suffix rival for world, and carrier-only rival for integrity. |
| Q5 | P5zy and P5zz find negligible influence on the old report path. |
| Q6 | Use both outputs during a live two-stage maintenance loop with competing access. |
| Q7 | Identify deficient content persistence, integrity coverage, or adaptation interference. |
| Q8 | Frozen topology policies, existing GRU, maintained rank-two witness, and two readouts. |
| Q9 | Organizational cognition and learning of functional readouts. |
| Q10 | Evidence is held-fixed and conditional on the supplied query, fault, and maintenance interfaces. |
| Q11 | Sustained representation and self-evaluation relevant to Layers 3–4. |
| Q12 | Upkeep timing and window, simulated decay, labels in development, and fixed selector weights remain supplied. |
| Q13 | Tests whether the former reporting bottleneck persists with an explicit past-world question. |

Q-EXIST and Q-LEARN compare frozen and adapted carriers. Q-CAUSE
uses separate readout-input swaps. Q-NECESSITY/VALUE uses the
suffix and carrier-only alternatives and measures interference.
