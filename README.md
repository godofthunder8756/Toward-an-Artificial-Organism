# Artificial organism research — v0.3

Current ACI research starts with the [constitution v3](ACI_RESEARCH_CONSTITUTION_v3.md),
[research tree v5](ACI_MASTER_RESEARCH_TREE_v5.md), and
[evidence index v5](EVIDENCE_INDEX_v5.md). The historical
[agent guide](NEW_AGENT_GUIDE.md) preserves earlier assignments; its reproduction
commands are not current experiment authorization.

Prospective ACI work is governed by the
[research constitution v3](ACI_RESEARCH_CONSTITUTION_v3.md), which separates
causal organizational role, functional necessity, and engineering advantage.
The [bounded A6 effort closed UNRESOLVED](A6_GATE_DECISION_v1.md).
The shared R9 existence question remains open; no neural training is authorized.
[Exact gate reduction](A6_GATE_REDUCTION_v1.md) certifies that eight-symbol
unrestricted capacity suffices, without certifying the coupled deployed family.
The [synthesis](ACI_RESEARCH_SYNTHESIS_v1.md) and
[next human decision package](ACI_NEXT_EXPERIMENT_DECISION_v1.md) move the program
to an identifiable first-order question. No organism restart, new architecture
construction or consciousness claim is authorized.

## Methodology review v1 (2026-11-18, synthesis)

[ACI_METHODOLOGY_REVIEW_v1.md](ACI_METHODOLOGY_REVIEW_v1.md) reviews the
Track C swap line against the seven layers. It finds that the line
established Layer 0 → Layer 1 sufficiency but no Layer 1 difference an
accurate evaluator cannot buy, and that it tested the arrow G1 predicted to
be weakest. It proposes a prediction-first method, a ranked register of
decisive predictions led by Layer 0 → Layer 4 self-evaluation (P1), and a
brief assessment of the PI's
[self-state / viability-boundary architecture](docs/proposals/self_state_viability_architecture_2026-11-18.jpg).
No experiment is authorized by it.

P1 (Layer 0 → Layer 4 self-evaluation) was authorized by the PI on
2026-11-18. [P1_SELFEVAL_DESIGN_v1.md](P1_SELFEVAL_DESIGN_v1.md) holds the
analytic stage ([results](p1_selfeval_analytic/REPORT.md): the body-as-referent
signature exists in the optimal fate agent at 36 of 36 grid points and is
exactly absent in host and paid rivals), a descriptive check on stored
agents, the proposed neural design with RTSS arms, and the power check.
The neural study is frozen in [P1_SELFEVAL_PROTOCOL.md](P1_SELFEVAL_PROTOCOL.md)
(`trackc_swap/selfeval.py`, `run_p1_selfeval.py`). Four calibration rounds
are disclosed in [`p1_selfeval_calibration/`](p1_selfeval_calibration/).
- Calibration found that the RTSS network under its own fate rarely learned
  to regulate: 2 of 12 seeds, against 12 of 12 for a plain GRU.
- So the plain network carries the primary test: PFATE against a paid
  "panic"-loss rival (PLOSS) and a yoked rival (PYOKED), with RTSS-FATE as a
  secondary arm.
- Final run: 28 seeds, verified against the freeze.
  [P1_SELFEVAL_RESULTS.md](P1_SELFEVAL_RESULTS.md) gives the outcome:
  **REFERENT_SUPPORTED_ROUTED**, not weak after Holm.
  - The agent whose memory depends on its own body learns to abstain when
    shown a false low body reading. Its drain effect is 0.051, against 0.001
    for the paid rival (20/23 usable pairs) and −0.000 for the yoked rival
    (24/28).
  - Neither rival does this, though both regulate and judge the evidence
    as well.
  - Steering the agent's recurrent state along its own drain direction
    reproduces the effect (23/28).
  - The effect is small, about 9% of the analytic optimum.
  - The RTSS self-state loop again regulated rarely (7/28), so it is
    untested among regulators.
  - The container was reclaimed three times during the run; each restart
    resumed and is disclosed.

**P1b (precarious computation, run 2026-11-20): NOT_ESTABLISHED.**
[P1B_SELFCOMP_PROTOCOL.md](P1B_SELFCOMP_PROTOCOL.md) moves the precarious
part inside the agent.

- There is no register: the agent holds the cue in its own recurrent state,
  and noise whose size follows its own body (the swap line's D19 rule)
  disturbs that state.
- A state-monitoring route is therefore possible alongside the body route.
- Every arm has the same innate homeostatic drive, so Layer 1 is equal
  across arms.
- Primary test: does the agent whose computation depends on its own body
  (PFATE) abstain on a false low body reading more than a rival with the
  same noise not tied to its body (PYOKED) and a never-noised rival
  (PNOFATE)? Steering is the mechanism check.
- Six calibration rounds and two engineering checks are disclosed in
  [`p1b_selfcomp_calibration/`](p1b_selfcomp_calibration/). Along the way,
  calibration found a death spiral: a fate on all computation without a
  drive.
- **Result** ([P1B_SELFCOMP_RESULTS.md](P1B_SELFCOMP_RESULTS.md)):
  **NOT_ESTABLISHED**, the central expectation written at the freeze.
  - Valid, gate passed, 19 usable pairs. The drain effect is about zero in
    every arm (PFATE vs PYOKED 7/17; vs PNOFATE 14/27; steering 10/26).
  - Post-hoc (disclosed): with the drive, natural noise left clear-trial
    errors at 7%, below the 20% at which abstaining pays (+1 / −4), so a body
    route had nothing to earn.
  - Both noised arms instead became *robust* to the noise (probe accuracy
    0.84–0.87 vs 0.67 for the never-noised arm), not self-monitoring.
  - Lesson: precarity is answered first by hardening. A body referent can
    form only where hardening is insufficient and the body changes the best
    action.
  - Recommended next step (for the PI): precarity that robustness cannot
    absorb.

**P1c (unhardenable precarious computation, frozen 2026-11-20).**
[P1C_SELFOVER_PROTOCOL.md](P1C_SELFOVER_PROTOCOL.md) follows P1b's lesson.

- With a probability set by its body, the agent's whole recurrent state is
  overwritten by another agent's state, so no hardening can keep the held
  value. This is P1's corruption rule, applied to the agent's own
  computation: p = min(0.3, 1.0 × gain) per step.
- A new validity condition requires that PFATE meets clear trials on which
  abstaining pays.
- Arms and tests as in P1b. P1c-1 (PFATE against PYOKED) runs over all
  seeds.
- Four calibration rounds are disclosed in
  [`p1c_selfover_calibration/`](p1c_selfover_calibration/).
- **Result** ([P1C_SELFOVER_RESULTS.md](P1C_SELFOVER_RESULTS.md)):
  **NOT_ESTABLISHED** at 3600, the central expectation written at the freeze.
  - Valid, gate passed 28/28. Drain effect PFATE vs PYOKED and vs PNOFATE
    18/28 each; steering CAUSAL (24/28). At 1800 all three passed (20/28,
    20/28, 23/28) and then faded.
  - Pre-registered secondary: with the same drive, PFATE keeps its body in
    band more than both rivals (0.947 vs 0.856 and 0.892; 27/28, 23/28).
    Precarious computation recruits regulation (L0 → L1).
  - Post-hoc (disclosed): the frozen drain is one-sided, but the fate is
    two-sided, and the probe pushed bodies above the band. Split by the
    pre-drain reading, PFATE abstains more when the drain makes its body
    look worse (+0.16, 28/28) and less when it looks better (−0.15, 27/28).
    PYOKED does not move (about 0.001). In natural running, PFATE abstains on
    low-reliability trials far more than PYOKED (0.27 vs 0.15, 26/28).
  - Recommended next step (for the PI): the one allowed post-hoc
    confirmation, on fresh seeds with a two-sided, pre-registered probe.

**P1d (confirmation of P1c's post-hoc finding, run 2026-11-20):
CONFIRMED_ROUTED.** [P1D_CONFIRM_PROTOCOL.md](P1D_CONFIRM_PROTOCOL.md) was
frozen before any final seed. It uses P1c's training unchanged on 28 fresh
seeds, with probes whose direction is fixed in advance: "worse" always moves
the shown body reading away from the band centre, and "relief" moves it
toward the centre.

- **Result** ([P1D_CONFIRM_RESULTS.md](P1D_CONFIRM_RESULTS.md)):
  **CONFIRMED_ROUTED**, the central expectation written at the freeze.
  Natural discrimination: CONFIRMED.
  - Worse effect, PFATE vs PYOKED and vs PNOFATE: 28/28 each (0.242 vs
    0.002 and 0.000). Steering along PFATE's own worse direction: CAUSAL
    (21/28). Natural low-reliability discrimination: 26/28 (0.225 vs 0.132).
  - Two-sided: relief lowers PFATE's abstention on out-of-band bodies
    (26/28); P1c's drain split replicates (28/28 looks worse, 24/28 looks
    better). Rivals do not move.
  - Regulation replicates: PFATE in band 0.956 vs 0.851 (PYOKED) and 0.916
    (PNOFATE). Monitoring of an overwritten state is equal across arms.
  - **The program's first confirmed building block in which self-evaluation
    is grounded in the precarity of the agent's own computation.**
  - Recommended next step (for the PI): L0 → L3, whether the body-grounded
    self-state is globally available to a second, unrelated decision.

**P3 (L0 → L3: global availability, run 2026-11-21): GLOBAL_ROUTED,
UNGATED.** [P3_GLOBAL_PROTOCOL.md](P3_GLOBAL_PROTOCOL.md) adds two decisions
to P1c's world that are never trained while the body-linked damage is on:

- B, a second held-cue decision for which a body warning is relevant;
- C, a decision the body cannot affect.

Only A runs in the fate phase; B and C are kept working by safe rehearsal
(overwrite off). Three calibration rounds were run, blind to every B and C
effect, and a pre-treatment usability rule kept 19 of 28 seeds.

- **Result** ([P3_GLOBAL_RESULTS.md](P3_GLOBAL_RESULTS.md)):
  **GLOBAL_ROUTED, UNGATED**, against the central expectation written at the
  freeze (LOCAL).
  - The fated agent abstains when its body looks bad on B (19/19 vs both
    rivals; 0.041 vs 0.006 and 0.002), at about half its strength on A
    (transfer ratio 0.53), and equally on C (18/19; 0.043).
  - The rivals, with the same architecture, losses and rehearsal, do not.
  - B uses the spread state in natural running (15/19). Regulation
    replicates (19/19 vs both).
  - Steering along A's direction moves B (15/19, CAUSAL). Post-hoc this
    routing is fragile: the same direction is no better than random on A
    itself.
  - **The program's first Layer 3 result:** the body-grounded self-state is
    a global state of the agent, but undifferentiated, more like a global
    affective tone than a content-specific self-model.
  - Recommended next step (for the PI): P3b, differentiation (a second,
    separate precarity for B).

**P3b (L3 → L4: differentiation, run 2026-11-22): UNDETERMINED; partial
reading A_SIDE_SPECIFIC, NO_SPREAD.**
[P3B_DIFF_PROTOCOL.md](P3B_DIFF_PROTOCOL.md) gives two decisions risks on
opposite sides of the same body variable:

- A (memory): the agent's recurrent state is overwritten at every step when
  the body is low;
- C (perception): the value C reads is replaced by a coin when the body has
  been high over the trial.

Four calibration rounds (one redesign) were blind to every cross-side
measure; 27 of 28 seeds were usable.

- **Result** ([P3B_DIFF_RESULTS.md](P3B_DIFF_RESULTS.md)): **UNDETERMINED**,
  the central expectation written at the freeze. The pre-registered
  perception referent ("body high, so abstain on C") did not form (18/27
  against the yoked rival).
  - The memory referent replicates and is side-specific (A_low 25/27,
    about 0 in both rivals).
  - **No mood spread, the reverse.** When the body looks low the fated
    agent abstains *less* on C (7/27 vs yoked, p 0.019). The global
    component is behind both rivals.
  - The differentiation index, its halves and the selectivity all pass
    (D 26/27, S 1.38). Post-hoc, the C half is mostly a release of caution
    when the body looks low.
  - The same body variable is read with opposite signs by two decisions,
    independently across seeds. This is descriptive, not a confirmed
    differentiated self-model.
  - Calibration finding: precarity of the agent's own computation at every
    step gives a body referent reliably; precarity confined to task windows
    did not.
  - Recommended next step (for the PI): P3c, a confirmation of the
    opposite-sign readout on new seeds plus a cross-steering test of
    decision-specific directions.

**P3c (L3 → L4: confirmation and cause, run 2026-11-23): CONFIRMED_CAUSAL;
structure ONE_DIRECTION_TWO_READOUTS.**
[P3C_STEER_PROTOCOL.md](P3C_STEER_PROTOCOL.md) reruns P3b's frozen training
on 28 new seeds (2600–2627) and then steers the saved nets along each
decision's probe-induced "body looks low" direction, with both signs, so
that a direction-free sensitivity cancels. The steering was redesigned in
calibration (clamped to the GRU's range after the unclamped version leaked);
the scale (0.5) was set by a rule written before the round.

- **Result** ([P3C_STEER_RESULTS.md](P3C_STEER_RESULTS.md)): the
  opposite-sign readout replicates in behaviour (A_low 26/28, C release
  23/28 against the yoked rival; P3b's own rules now give DIFFERENTIATED).
  - Steering along the body direction moves A (25/28, robust) and releases
    C (20/28, Holm p 0.036). Random directions do nothing.
  - **One axis, not two directions:** u_A and u_C have cosine 0.99, in every
    arm. The fate does not create separate directions; it makes each
    decision read the shared axis with the sign of its own risk (toward
    "low", A abstains; away from it, C abstains).
  - **The C half is fragile.** It passes by one seed, and post-hoc a
    direction-specific carry-over of the steering into later unsteered C
    trials inflates it; a contrast that avoids that baseline gives 19/28
    (p 0.087). The A half survives every check.
  - Post-hoc: A abstains on the body reading, not on the state of its
    memory (much more abstention with its content intact under +u_A; little
    when random pushes scramble it).
  - **Layer reading:** a differentiated readout of one shared interoceptive
    state, closer to one body signal with decision-specific appraisals than
    to a self-model with separate contents.
  - Recommended next step (for the PI): P3d, necessity (remove the body axis
    during the delay) and content separation (two body-linked risks for one
    decision).

**P1e (L0 → L4: self-monitoring of the agent's own computation, run
2026-11-24): INVALID (exposure below the frozen floor).**
[P1E_SELFMON_PROTOCOL.md](P1E_SELFMON_PROTOCOL.md) damages the agent's
memory in a way it can detect: half its units are overwritten from another
trial. A conflict (the other value) is compared with a matched overwrite
with the same value, against a network never damaged (PNOFATE) and an agent
with the same damage not tied to its body (PYOKED). Seeds 2800–2827; one
calibration round, blind to every monitoring measure.

- **Result** ([P1E_SELFMON_RESULTS.md](P1E_SELFMON_RESULTS.md)): the run
  fails its own validity rule. PFATE's share of clear trials with a
  conflict was 0.014 at 3600 (floor 0.02; calibration gave 0.032), because
  it regulated its body well and so was damaged less. No label is claimed.
  - Descriptively, a monitor formed in nearly every seed anyway. PFATE
    abstains about 0.8 more after a conflict than after a matched overwrite
    with the same value. The never-damaged net does not respond (27/28 on
    both frozen monitor tests).
  - The yoked agent monitors slightly more (5/28): exposure, not the body
    link, produces the monitor.
  - Post-hoc: the trained nets keep a conflict visible as low-confidence
    content. The monitor reads first-order ambiguity in the agent's own
    state, not a trace held beyond it.
  - The body referent of P1c and P1d did not replicate here.
  - **Layer reading:** the first sign in this line that the agent reads the
    integrity of its own computation, not only its body. It is first-order
    and not yet confirmed.
  - Recommended next step (for the PI): P1f, a confirmation with exposure
    secured, plus the second-order test (does a conflict predict abstention
    at matched decoder margin?), first as a stage 0 on P1e's saved weights.

**P1f (L0 → L4: confirmation of the self-monitor and the second-order
test, 2026-11-24): STOPPED at calibration.**
[P1F_CONFIRM_PROTOCOL.md](P1F_CONFIRM_PROTOCOL.md) reruns P1e on new seeds
with the damage rate raised by pre-written rules, and adds a test of
whether a conflict still predicts abstention at matched first-order
confidence.

- **Result** ([P1F_CONFIRM_RESULTS.md](P1F_CONFIRM_RESULTS.md)): three
  blind calibration rounds (damage rate 3, 6, 12; eight seeds each) failed
  the exposure criterion (median PFATE conflict share 0.019, 0.025, 0.029
  against 0.035). Per the rules: no freeze, no stage 0, no final run. No
  monitoring measure was seen.
  - Descriptively, the agent's regulation holds the damage it takes near a
    fixed level: a fourfold rise in the rate moves exposure at 3600 from
    0.019 to 0.029, and at 1800 not at all (about 0.03).
  - **Layer reading:** nothing new at Layer 4; at Layer 1, allostasis
    absorbing a fourfold change in the damage rate — the competence that
    makes damage matter keeps it rare.
  - Stage 0 (P1e's saved weights; run afterwards as a disclosed
    deviation): declared label SECOND_ORDER_SIGNAL with thin overlap (M2
    0.116 vs 0.000, 28/28). Post-hoc, tighter matching on the agent's own
    confidence shrinks it 10–20× (nearest-neighbour 0.010 at EARLY, 19/26;
    nothing at LATE): the monitor is first-order in substance.
  - Next (chosen by the PI): P1g, with damage on a fixed schedule that
    regulation cannot reduce.

**P1g (L0 → L4: self-monitoring with exposure fixed by design and graded
damage, 2026-11-25): MONITOR_SECOND_ORDER (declared), small in size.**
[P1G_GRADED_PROTOCOL.md](P1G_GRADED_PROTOCOL.md) adds a base damage rate
that regulation cannot reduce, and draws the damage size from 9–35 of 70
units so that some conflicts stay confident. Frozen after one calibration
round; 28 seeds.

- **Result** ([P1G_GRADED_RESULTS.md](P1G_GRADED_RESULTS.md)): the monitor
  is confirmed — after a conflict in its own memory the agent abstains
  0.58 more than after a same-value overwrite; the never-damaged net does
  not (28/28). Abstention rises with the size of the damage (0.03 → 0.61).
  - Second order (declared): at matched own confidence a conflict still
    raises abstention, 25/27 seeds — but by only 0.005, about 1% of the
    monitor effect.
  - Post-hoc (disclosed): unlike stage 0, the residue survives a five
    times tighter match and holding the damage size equal. Matching also
    on a decoder's confidence removes about half of it; about 0.002 remains
    (23/27). It may still be first-order information in a non-linear form.
  - The body link does not matter (PFATE vs yoked 15/28); P1e's yoked lead
    did not replicate. Regulation by precarity replicates (20/28).
  - **Layer reading:** Layer 4 confirmed in its first-order form, with a
    dose-response; a small, qualified first candidate for a signal beyond
    first-order confidence. Layer 0 does not shape the monitor; exposure
    does.

**P1h (L4: is P1g's residue explained by a non-linear read of the
evidence?, 2026-11-25): no signal beyond the agent's own confidence; a
learned, calibrated integrity discount inside it.**
[P1H_EVIDENCE_PROTOCOL.md](P1H_EVIDENCE_PROTOCOL.md) uses the policy's exact
abstention probability and a cross-fitted decoder of the stored value that
never sees a conflict. It was validated on synthetic controls and frozen
before any measure was computed. Stage 1 ran on P1g's weights.

- **Result** ([P1H_EVIDENCE_RESULTS.md](P1H_EVIDENCE_RESULTS.md)):
  - **Declared:** matched on both the agent's own confidence and the evidence,
    a residue of 0.0007 remains (24/28). That is 0.2% of the gap, within the
    method's leak range, so there is no second-order claim. The gate kept
    stage 2 (fresh seeds) from running.
  - **Pre-registered secondary:** matched on evidence alone, the
    damage-trained agent abstains 0.10 more on conflicts (28/28); the
    never-damaged net shows 0.000. The state carries a trace of the conflict
    even at matched evidence (pair AUC 0.88, against 0.64 in the
    never-damaged net).
  - **Post-hoc (disclosed):** the discount is warranted, because at matched
    evidence conflicted memories are wrong more often (0.88 vs 1.00).
    - The agent's confidence and abstention fall in proportion, growing with
      the damage size (abstention +0.006 at 9 units to +0.29–0.40 at 35, as
      reliability falls from 1.00 to 0.50). The trace predicts the drop.
    - The never-damaged net is just as exposed to unreliable memories but
      does not discount: it is overconfident.
  - P1h also shows the LDA checks in P1g's post-hoc were leaky; they are
    superseded.
  - **Layer reading:** Layer 4. The self-monitor acts through the agent's
    content confidence, but what it reads goes beyond the evidence: a
    learned cue that its own memory was tampered with, calibrated to how
    reliable such memories are. It comes from exposure to damage, not from
    the body link. This is a discovery-set result that needs confirmation.
  - Recommended next step: P1i, confirmation of the calibrated discount on
    fresh seeds.

**P1i (L4: the calibrated integrity discount on fresh seeds, 2026-11-25):
CALIBRATED_DISCOUNT_CONFIRMED.** [P1I_CALIB_PROTOCOL.md](P1I_CALIB_PROTOCOL.md)
fixed three primaries before the analysis touched any of 28 fresh seeds
(3400–3427, trained with P1g's frozen design).

- **Result** ([P1I_CALIB_RESULTS.md](P1I_CALIB_RESULTS.md)):
  - **Learned:** at matched evidence, the damage-trained agent abstains 0.064
    more on a conflicted memory; the never-damaged net 0.000 (27/28).
  - **Warranted:** at matched evidence, conflicted memories really are wrong
    more often (0.071, 28/28). The discount grows with damage size as
    reliability falls (K 9: +0.006 at 0.997 reliable; K 35: +0.25 at 0.51).
  - **Calibrated:** within strata of evidence, the agent's confidence
    separates its own right from wrong reports on conflicts (type-2 AUC
    0.628); the never-damaged net's does not (0.507, 28/28).
  - The effects are about two-thirds of the discovery-set values, with the
    same signs and labels.
  - P1g replicates on these seeds: MONITOR_SECOND_ORDER, EXPOSURE_SUFFICES,
    and regulation by precarity (23/28).
  - **Layer reading:** Layer 4, now confirmatory. A self-model variable about
    the agent's own memory is learned from exposure to damage and used to
    weigh its own content, improving its error discrimination beyond the
    evidence. The body link is not needed (yoked arm the same). No awareness
    claim.
  - **Main alternative:** the evidence decoder never saw damaged states, so
    part of the gain could be a better first-order read of damaged content.
  - Recommended next step: P1j, the type-2 test against a decoder trained on
    conflict states too.

**P1j (L4: does a content-free integrity variable causally set the agent's
confidence?, 2026-11-26): LEARNED_SIGNED_INTEGRITY_VARIABLE.**
[P1J_STEER_PROTOCOL.md](P1J_STEER_PROTOCOL.md) replaces the P1j proposed
above.

- **Why the proposal was replaced.** The agent's confidence is the size of its
  own linear decision variable, so a decoder trained on conflict states could
  not separate the two accounts. P1i's type-2 result shows a different read
  of damaged content, not metacognition beyond the agent's own evidence
  (addendum in P1I_CALIB_RESULTS.md).
- **Design:** an intervention.
  - Find the shift that conflict trials share whichever value is stored, with
    the content and ambiguity directions removed.
  - Push it into the running network at delay step 5, against a random push
    of the same size, and read the agent's confidence at step 9.
  - Discovery runs on P1g's seeds (three, disclosed); frozen; confirmed on
    P1i's seeds.
- **Result** ([P1J_STEER_RESULTS.md](P1J_STEER_RESULTS.md)):
  - Adding the variable to intact memories lowers the agent's confidence
    (22/28). Removing it from conflicted memories restores confidence
    (25/28). Accuracy does not change.
  - In the never-damaged net the variable is about 9 times smaller and does
    nothing. Pushed equally hard along its own conflict direction, the
    never-damaged net does not respond as to a signed variable (23/28 at
    natural size and 23/28 at equal size).
  - Each direction moves about 10% of the natural confidence drop; the rest
    runs through value-signed components.
  - The yoked arm is the same: exposure suffices.
  - **Layer reading:** Layer 4. A content-free variable about the integrity of
    the agent's own memory, produced by its dynamics, causally sets its
    confidence in that memory in both directions, and is learned from
    exposure to damage. No awareness claim.
  - Recommended next step: P1k, whether the variable generalizes to damage
    types never seen in training.

**P1k (L4: is the integrity variable general?, 2026-11-26):
GENERAL_INTEGRITY_VARIABLE.**
[P1K_TRANSFER_PROTOCOL.md](P1K_TRANSFER_PROTOCOL.md) applies three kinds of
damage the agent never met in training. P1j's direction d is estimated from
the trained damage only. The test is whether the state moves along d under
the new damage, and whether removing d restores confidence. Discovery runs
on P1g's seeds (two, disclosed); frozen; confirmed on P1i's seeds.

- **Result** ([P1K_TRANSFER_RESULTS.md](P1K_TRANSFER_RESULTS.md)):
  - Scrambling units, noise and zeroing all move the state along d (27/28
    each; cosine 0.61–0.72), in proportion to the damage size.
  - Removing d restores confidence under each of them (24, 22 and 23 of
    28).
  - A same-value overwrite, which leaves a valid state, does not move d.
  - The never-damaged net has only an unused axis of generic perturbation.
  - The yoked arm matches the damage-trained agent.
  - **Generality without calibration:** the damage-trained agent stays
    0.99 accurate under the new damage, yet the variable fires and it
    abstains more. It is over-cautious on unfamiliar anomalies.
  - **Layer reading:** Layer 4. A learned, general, content-free monitor of
    whether the agent's own memory state is anomalous. It is graded, causal
    on confidence in both directions, and abstracts from the cause of the
    damage. No awareness claim.
  - Recommended next step: reportability. Can a second consumer (a separate
    report) read the variable?

**P1l (L4 → L3: is the integrity variable accessible to a second consumer,
and is it the same variable?, 2026-11-26): SHARED_GENERAL_ACCESS.**
[P1L_ACCESS_PROTOCOL.md](P1L_ACCESS_PROTOCOL.md) trains a linear "my memory
is corrupted" read-out on the frozen agent's state, using the trained damage
only. It tests generality on new damage, and whether steering P1j's d
upstream moves the read-out downstream. Discovery on P1g's seeds (primaries
fixed before the run); frozen; confirmed on P1i's seeds.

- **Result** ([P1L_ACCESS_RESULTS.md](P1L_ACCESS_RESULTS.md)):
  - The read-out flags three damage types it never saw (AUC 0.78–0.84, 27/28),
    and does not flag a harmless overwrite (0.54).
  - Pushing d at step 5 moves its verdict at step 9 (22/28), alongside the
    agent's confidence: one variable, two consumers.
  - The never-damaged net offers weaker, less general access (0.67, 24/28).
  - The yoked arm matches the damage-trained agent.
  - **Layer reading:** Layer 4 → Layer 3, the first step. The self-model
    variable is explicit, general and shared enough to be broadcast. That it
    is broadcast within the agent is not shown. No awareness claim.
  - **Status against the constitution:** the building block is described
    (P1h–P1l) but not yet credited. That needs Q-NECESSITY: the monitor must
    beat the strongest simpler rival (a supplied damage flag) on the agent's
    own performance. Recommended next step.

**P1m (Q-NECESSITY: does the integrity variable earn its keep against the
strongest simpler rival?, 2026-11-26): VALUE_CREDITED.**
[P1M_NECESSITY_PROTOCOL.md](P1M_NECESSITY_PROTOCOL.md) removes the variable
online, by clamping P1j's direction at every step from the damage to the
readout. It compares the agent's probe payoff (+1 / −4 / 0) against the
strongest reduction without retraining: the same lesioned agent with its
caution re-tuned optimally. A supplied oracle (damage flag and size) bounds
the room. Discovery on P1g's seeds; frozen; confirmed on P1i's seeds.

- **Result** ([P1M_NECESSITY_RESULTS.md](P1M_NECESSITY_RESULTS.md)):
  - Against the rival, the variable earns +0.042 per probe trial (26/28).
    That is about half of what the supplied oracle earns, with no supplied
    information.
  - As used it is worth +0.076 (28/28).
  - The never-damaged net's counterpart earns nothing (23/28), and the yoked
    arm is the same as PFATE.
  - At training exposure the value is about 1% of payoff, and three times
    larger when errors cost more.
  - On unfamiliar damage it costs a little, as used (P1k's over-caution).
  - **Credit:** the Layer 4 building block (a learned integrity monitor of
    the agent's own memory) is **SUPPORTED_BOUNDED** in this system. It
    passes Q-EXIST, Q-LEARN, Q-CAUSE and Q-NECESSITY against the matched
    lesion rival.
  - **Not established:** separately trained rivals (for example, a network
    given a supplied damage flag), other architectures or tasks, and the
    Layer 0 arrow. No awareness claim.
  - Recommended next step: separately trained rivals, then replication in a
    second architecture or task.

**P1n (a separately trained rival with a supplied damage analyzer,
2026-11-27): SUPPLY_DISPLACES_MONITOR.**
[P1N_SUPPLIED_PROTOCOL.md](P1N_SUPPLIED_PROTOCOL.md) trains the
constitution's supplied-substrate rival. It has the same 70-unit network and
the same damage training as PFATE, plus an external analyzer as input:
damaged, conflicting, and the size of the overwrite. It is evaluated with the
analyzer working and with it silent. Discovery on 8 of P1g's seeds; frozen;
the rival was then trained and confirmed on P1i's 28 seeds.

- **Result** ([P1N_SUPPLIED_RESULTS.md](P1N_SUPPLIED_RESULTS.md)):
  - While the analyzer works, the rival earns no more than the endogenous
    agent (0.794 against 0.805 per probe trial; ahead on only 11/28). The
    endogenous agent recovers all of the analyzer's gain (median 1.01).
  - The analyzer displaces the network's own monitor: its integrity
    direction is about a quarter as large (0.38 against 1.31; 27/28).
  - With the analyzer silent, the rival falls to 0.634 (28/28 below the
    endogenous agent), though it stays above the never-damaged net.
  - On novel damage it does not cover, the rival is behind on scramble and
    noise (24/28, 22/28) but not on zeroing.
  - **Credit:** the Layer 4 building block stays **SUPPORTED_BOUNDED**, now
    also against a separately trained, better-informed rival. It is equal
    while the supply works, and ahead when the supply is silent or meets
    damage it was not built for.
  - **Not established:** a rival trained with the analyzer sometimes absent
    (likely to keep its own monitor), a larger rival, other architectures
    or tasks, and the Layer 0 arrow. No awareness claim.
  - Recommended next step: the analyzer-dropout rival, then replication in a
    second architecture or task.

**P1o (does precarity couple the integrity monitor to self-maintenance?,
2026-11-27): NO_COUPLING.**
[P1O_COUPLING_PROTOCOL.md](P1O_COUPLING_PROTOCOL.md) asks whether a
precarious body matters for control rather than detection. For the fated
agent, a detected memory corruption is strong evidence that its body is out
of band. For the yoked agent it is not. The measure is the policy's foraging
drive after a corruption, on saved agents. The primaries were revised after
discovery v1 (disclosed), then frozen and confirmed on P1i's seeds.

- **Result** ([P1O_COUPLING_RESULTS.md](P1O_COUPLING_RESULTS.md)):
  - The information is there: at the same interoceptive reading, a
    corruption raises the fated agent's chance of being out of band from 5%
    to 41% (room 0.33, 28/28).
  - The agent does not use it:
    - the body-appropriate foraging response is not detected (20/28, Holm
      p 0.11);
    - it does not differ from the yoked agent's (18/28);
    - the never-damaged net shows the same asymmetry (21/27).
  - Pushing d does not drive foraging (12/28).
  - The discovery pattern (a yoked suppression of foraging, and a
    side-specific response in PFATE) did not replicate.
  - **Layer reading:** the precarity thesis is not supported for the
    integrity monitor on either arrow tested, detection (P1g–P1n) or
    control (P1o). The Layer 4 block stays SUPPORTED_BOUNDED.
  - Recommended next step: replication of the Layer 4 block in a second
    architecture or task. Alternatively, a trained test with a maintenance
    action whose benefit depends on the fate.

**P1p (replication of the Layer 4 block in a second architecture,
2026-11-28): PARTIAL_REPLICATION.**
[P1P_REPLICATION_PROTOCOL.md](P1P_REPLICATION_PROTOCOL.md) trains a
35-cell CIFG-LSTM with P1g's training, and runs the batteries of P1g, P1j,
P1k, P1l and P1m with their own frozen rules.
- The CIFG keeps the GRU's 70-number state, has a separate cell memory, and
  has 45% of the GRU's parameters.
- One disclosed change after discovery v1: a longer phase-1 warm-up (3,600
  updates). The CIFG learns the memory about half as fast.
- The protocol was frozen after discovery v2 and confirmed on P1i's seeds.

- **Result** ([P1P_REPLICATION_RESULTS.md](P1P_REPLICATION_RESULTS.md)):
  - **Replicate:**
    - the learned monitor (26/28);
    - the causal, signed, learned integrity variable d (P1j: induce 24/28,
      rescue 21/28, learned 23/28);
    - shared general access (P1l: novel AUC 0.71, 25/28; d moves the
      read-out, 22/28).
  - **Do not pass their families:**
    - generality of d across untrained damage (P1k: all six tests 20–22/28,
      Holm 0.063; DONOR_SPECIFIC);
    - value against the re-tuned lesion (P1m: +0.030, 20/28, Holm 0.071;
      used, 22/28, but USED_NOT_NECESSARY).
  - No precarity arrow (P1G_3 17/28): exposure suffices, as in the GRU.
  - **Layer reading:**
    - The Layer 4 core (monitor, causal variable, shared access) is
      SUPPORTED_BOUNDED in two architectures.
    - Generality across damage and Q-NECESSITY remain GRU-only.
    - Capacity is not separated from architecture.

**P1q (does precarity recruit the monitor into self-maintenance when the body
can only be sensed through it?, 2026-11-28): NO_COUPLING.**
[P1Q_SYMPTOM_PROTOCOL.md](P1Q_SYMPTOM_PROTOCOL.md) is a trained test of the
Layer 0 arrow on control. Every arm is trained with an effectively blind
interoceptive channel (noise SD 100), so that for the fated agent the damage
its own body causes is the only signal of that body. P1o's analysis and
frozen rules are applied unchanged, together with P1g's validity checks. The
protocol was frozen after discovery and confirmed on P1i's seeds.

- **Result** ([P1Q_SYMPTOM_RESULTS.md](P1Q_SYMPTOM_RESULTS.md)):
  - **Valid.** For the fated agent, 94% of damage events come with an
    out-of-band body (room 0.12, 28/28).
  - Blindness costs regulation in every arm: in band about 0.36, against
    about 0.8 with sight.
  - **No body-appropriate coupling:**
    - foraging after a corruption is the same at low and high energy
      (14/28, Holm 1.0);
    - no difference from the yoked agent (14/28);
    - pushing d does nothing (15/28).
  - **Secondary, not Holm-controlled:** precarity produced a small,
    undirected tendency to forage after any corruption. It is specific to
    the fated agent (22/28; ahead of yoked 21/28 and of never-damaged
    21/28), present at high energy too, and not routed through d.
  - **Layer reading:** Layer 0 → Layer 4 is not supported on control, now
    under the conditions most favourable to it.

**P5a (a lifetime self-estimate fed by the integrity monitor?, 2026-11-29):
CLOSED AT THE DESIGN STAGE (design-stage negative, never frozen).**
[P5A_LIFETIME_PROTOCOL.md](P5A_LIFETIME_PROTOCOL.md) was the first Layer 5
study, authorized by the PI. A recurrent agent faces hidden, lifetime-fixed
fragility and may decline a trial at its cue. The question is whether it
learns its own fragility from what its Layer 4 monitor sees, against a
per-trial rival (memory reset at each cue) and an oracle arm given the
exact posterior.

- **Seven discovery versions; none fit to freeze** (protocol §5). Each of
  v1–v6 exposed a loophole that let agents avoid the question:
  - phase-1 collapse;
  - damage that depended on the population's choices;
  - declining by cue value, so that no memory was needed;
  - a decline trap from an unobserved action.
- **v7 repaired them** but failed the pre-set room check: the oracle arm
  was below the per-trial rival (median −0.053, 2/8). Its supplied
  posterior appears to crowd out the integrity monitor (abstention on
  conflict 0.21, against 0.60 for the rival).
- **Descriptive only, not credited:** in 3 of 8 discovery seeds the
  lifetime agent learned within its life to decline when fragile (0.95
  against 0.03–0.09 when robust), from no separation on its first trial.
- **Layer reading:** Layer 5 is untested. No confirmation was run and no
  primary result is declared.
- **Closure withdrawn by S1 (2026-11-30, below):** retrained with zero
  continuation at the lifetime boundary and γ 0.998, the oracle arm uses
  its fragility estimate and the room check passes. The lifetime arm
  collapsed in that condition.

**P0a (does the integrity monitor drive self-maintenance of the agent's own
machinery?, 2026-11-29): MONITOR_DRIVEN_SELF_MAINTENANCE (qualified by S1;
re-established by P0d with entropy 0.03).**
[P0A_REPAIR_PROTOCOL.md](P0A_REPAIR_PROTOCOL.md),
[P0A_REPAIR_RESULTS.md](P0A_REPAIR_RESULTS.md). On the PI's direction to turn
to Layer 0 by working back from the Layer 4 block, Layer 0 is reframed as
the precarity of the agent's own computation. Its memory machinery wears out
at hidden, random times, and it may repair it at the cost of one trial.
Frozen at be49730 after two discovery versions; confirmed on 28 fresh seeds
(6100–6127).

- **All three primaries PRESENT (Holm):**
  - targeting: repair after a detected conflict − after a harmless
    overwrite, 25/28, median 0.65;
  - value: payoff over the best blind schedule fitted on the same
    lifetimes, 25/28, median +1.97 per lifetime, about 0.69 of a gauge's
    room;
  - cause: pushing the monitor's variable d raises repair, 23/28, median
    0.020.
- **The cause effect is small in most seeds:** ≥ 0.10 in 8, below 0.01 in
  8 of the 23 positive ones. It is clear where the push reaches the policy
  at the probe.
- The agent repairs with probability 0.53 when the hidden machine is worn
  and 0.02 when it is not. Unclear trials without damage almost never
  trigger repair, and "repair when not confident" earns 5.1 less. 3/28
  seeds never learned to repair.
- **Layer reading:** Layer 0, in its computational form, has its first
  credited arrow. The self-learned Layer 4 monitor closes a loop that
  maintains its own substrate. The body-maintenance tests (P1o, P1q) had
  found no such loop. Not shown: that the monitor must be self-learned,
  or generality beyond this task, network and wear process.
- **Qualified by S1 (2026-11-30, below):** with the lifetime-boundary
  target corrected to implement payoff per lifetime, the same learner
  acquires the loop in 17/28 seeds, and P0a's frozen scorer gives
  NO_TARGETED_REPAIR. Where acquired, the loop is unchanged.
- **Re-established by P0d (2026-11-30, below), with a stated lever:** with
  the corrected target and entropy coefficient 0.03, the frozen scorer
  gives MONITOR_DRIVEN_SELF_MAINTENANCE on 28 fresh seeds (25/28 learners),
  with a much smaller push effect. P0e: P0b's tests on those agents give
  INTEGRITY_VARIABLE_DRIVES_MAINTENANCE (weaker push gain).

**P0b (is that maintenance read off the integrity variable?, 2026-11-29):
INTEGRITY_VARIABLE_DRIVES_MAINTENANCE.**
[P0B_CAUSE_PROTOCOL.md](P0B_CAUSE_PROTOCOL.md),
[P0B_CAUSE_RESULTS.md](P0B_CAUSE_RESULTS.md). Evaluation only, on P0a's
saved agents (frozen at 88edf0a after two discovery versions; confirmed on
6100–6127). Both primaries PRESENT (Holm):

- **cause:** pushing the content-free integrity direction d at the probe
  raises repair at the next step (25/28; 0.048 at dose 1, 0.53 at dose 2,
  monotone in 26/28);
- **necessity:** clamping d at the probe removes 99.99% of targeted repair
  (26/28), while removing only 2% of the report's caution (abstention
  after a conflict 0.73 against 0.75).

**Layer reading:** the Layer 0 ↔ Layer 4 loop has an identified route.
The report mostly reads the degraded content; maintenance reads only the
self-directed integrity variable.

**Audit (2026-11-29).** The PI's code and research-integrity audit found
no evidence of sabotage, and five implementation and inference problems.
[AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md) confirms them
and lists what was changed (P0c amendment 1, a provenance tool, P5b's
narrowed language) and what is proposed. The lifetime-boundary bootstrap
in P5a and P0a training was tested by S1 (below): it matters.

**P5b (a lifetime estimate on the maintenance loop?, 2026-11-29): CLOSED AT
THE ANALYTIC STAGE.** [P5B_LOOP_PROTOCOL.md](P5B_LOOP_PROTOCOL.md). In a
reduced trial-level model of P0a's world (a numerical estimate, not a bound
on every learner; audit finding 4), the most that integrating the monitor's evidence across a
lifetime can add over the per-trial rule is small:
- median +0.15 per lifetime near P0a's design (maximum +0.46);
- median +0.21 in a wide search (maximum +0.87; no point reaches 1.0).

One detection is already near-sufficient evidence, so no learner was
built. Layer 5 is untested on the loop. Graded or ageing wear is proposed.

**P0c (does a supplied damage analyzer displace the self-learned
maintenance loop?, 2026-11-29): INVALID.**
[P0C_SUPPLIED_RESULTS.md](P0C_SUPPLIED_RESULTS.md). The supplied rival, P0a's
agent trained with an exact damage flag, was meant to learn targeted repair
from it. It did so in only 17/28 seeds. The other 11 learned a non-targeted
rule worth no more than a blind schedule. So the frozen validity check
failed, and no displacement claim is made.
- Descriptively, silencing the flag leaves every supplied agent with no
  monitor and no targeting of its own (28/28).
- Rules from [P0C_AMENDMENT_1.md](P0C_AMENDMENT_1.md) (after the audit,
  before the analysis) applied; full provenance recorded.

**S1 (lifetime-boundary and discount sensitivity, 2026-11-30): P0a's result
depends on the boundary target; P5a's room opens at γ 0.998.**
[S1_BOUNDARY_PROTOCOL.md](S1_BOUNDARY_PROTOCOL.md) (frozen before any
training), [S1_BOUNDARY_RESULTS.md](S1_BOUNDARY_RESULTS.md). P0a's agent
(6100–6127) and P5a's three arms (5000–5007) were retrained from the same
phase-1 networks with zero continuation at the lifetime boundary, and for
P5a also with γ = 0.998. All comparisons valid (phase 1 identical).

- **P0a: P0A_RESULT_DEPENDS_ON_BOUNDARY.** P0a's frozen scorer gives
  NO_TARGETED_REPAIR: targeting 18/28, value 17/28 (both NOT_DETECTED),
  cause 22/28 PRESENT.
  - Seeds are bimodal: the loop is learned in 17/28 against 25/28. 9 seeds
    lost it and 1 gained it.
  - In the 16 seeds that learn under both targets, targeting, value and
    the push effect are unchanged.
- **P5a:** ROOM_STILL_ABSENT at γ 0.99 (median −0.045, 3/8); ROOM_OPENS at
  γ 0.998 (+0.022, 7/8). By the frozen rule the closure is withdrawn.
  - At γ 0.998 the oracle arm opts out when fragile in 6/8 seeds.
  - The lifetime arm collapsed to abstaining on everything in 7/8.
- **Layer reading:** no positive claim is added. Layer 0 ↔ Layer 4's
  credited loop is qualified: its acquisition depends on the learning
  target. Layer 5 remains untested.

**P0d (does P0a's loop form reliably under the declared objective?,
2026-11-30): LOOP_ACQUIRED_UNDER_DECLARED_OBJECTIVE, with entropy
coefficient 0.03.** [P0D_ACQUIRE_PROTOCOL.md](P0D_ACQUIRE_PROTOCOL.md),
[P0D_ACQUIRE_RESULTS.md](P0D_ACQUIRE_RESULTS.md). The foundation comes
before more is built on it.

- **Discovery** (eight of S1's flipped seeds; rule fixed before training):
  three single training levers under zero continuation, against a
  trajectory-only control (3/8 learners).
  - Twice the training: 4/8. It passes through S1's run bit for bit.
  - γ 0.998: 2/8, and collapses (5/8 stop acting), like P5a's LIFE arm.
  - Entropy coefficient 0.03: 7/8. Selected; frozen at d32287c.
- **Confirmation** (fresh seeds 6300–6327, P0a's frozen scorer):
  MONITOR_DRIVEN_SELF_MAINTENANCE, valid, 28 usable seeds per primary.
  - 25/28 learners;
  - targeting 26/28 (median 0.53), value 25/28 (+2.02 per lifetime);
  - cause 25/28, but small (median 0.0010 against P0a's 0.020).
  - Payoff, repairs and the monitor match P0a's original agents.
- **Layer reading:** Layer 0 ↔ Layer 4's loop is re-established under the
  objective P0a declares, for this learner with more exploration. It does
  not form reliably at the original setting (S1). Its causal handle is
  weaker. P0b's tests on these agents are the recommended next step,
  before Layer 5 on the loop.

**P0e (is the re-established loop read off the integrity variable?,
2026-11-30): INTEGRITY_VARIABLE_DRIVES_MAINTENANCE.**
[P0E_CAUSE_PROTOCOL.md](P0E_CAUSE_PROTOCOL.md),
[P0E_CAUSE_RESULTS.md](P0E_CAUSE_RESULTS.md). P0b's frozen cause and
necessity tests, unchanged, on P0d's 28 confirmation agents (no training;
frozen with the code at 28e853e).

- **Valid.** Monitor 28/28; intact targeting 26/28; the probe push moves
  abstention 25/28.
- **Necessity (P0B_2):** clamping d at the probe removes targeted repair,
  26/28, 99.7% of it (median), and 1.9% of the monitor.
- **Cause (P0B_1):** pushing d at the probe raises repair, 25/28, but
  weakly: median 0.0045 against P0b's 0.042. Twice the push gives 0.29.
- **P0d's question:** the probe push is not stronger than the step-3 push
  (NOT_DETECTED), so the small push effect is a weaker gain of repair on d,
  not a different direction.
- **Layer reading:** the Layer 0 ↔ Layer 4 loop, acquired under the
  declared objective (with entropy 0.03), has P0b's identified route. Layer
  5 work on the loop may build on these agents, with the target and lever
  stated.

**P0f (why does a push of d reproduce so little repair?, 2026-11-30):
SPREAD_AND_STATE_BEYOND_D.**
[P0F_SUFFICIENCY_PROTOCOL.md](P0F_SUFFICIENCY_PROTOCOL.md),
[P0F_SUFFICIENCY_RESULTS.md](P0F_SUFFICIENCY_RESULTS.md). Evaluation only:
real conflicts' changes of state transplanted into undamaged trials at the
probe (P0d's 28 agents; P0a's as a secondary set). Frozen after one
discovery version.

- The whole change reproduces 96% of natural repair targeting (P0a's
  agents: 99%).
- Its part along d gives 7% (30% in P0a's agents); its part outside d,
  0.4%. Spread along d matters (27/28) but little.
- **Reading:** repair reads d jointly with the conflict's other state
  change. With P0e, d is needed, not sufficient. No credit changes.

**P5c (a lifetime self-estimate under the corrected objective?,
2026-12-01): no lever qualifies (design-stage negative).**
[P5C_LIFETIME_PROTOCOL.md](P5C_LIFETIME_PROTOCOL.md),
[P5C_LIFETIME_RESULTS.md](P5C_LIFETIME_RESULTS.md). P5a's world, arms and
frozen scorer, trained with zero continuation at γ 0.998, with entropy as
the lever for LIFE (0.03, then 0.05) against a trajectory-only control.
- The room is stable there: SUPPLIED − RESET median +0.019 to +0.026,
  positive in 7–8 of 8, in every variant (original target: +0.013, 5/8).
- LIFE trains in 3/8 (entropy 0.03) and 1/8 (0.05) against 1/8 for the
  control; 6 needed. Entropy changes how LIFE fails (from abstaining at
  every probe to opting out of every clear trial), not whether.
- No freeze, no confirmation. P5a's question stays open; a lever aimed at
  LIFE's failure (warm start from RESET, a discount schedule) is suggested.

**P5d (a lifetime estimate on the loop with graded, ageing wear?,
2026-11-30): NO_ROOM_WITH_GRADED_WEAR.**
[P5D_LOOP_PROTOCOL.md](P5D_LOOP_PROTOCOL.md),
[P5D_LOOP_RESULTS.md](P5D_LOOP_RESULTS.md). Analytic only, testing P5b's
first suggestion: wear in five levels that rise with age, damage rising
with wear. Over 144 points, accumulating the monitor's evidence adds a
median +0.015 per lifetime over a clock or a clock-plus-detection rule
(maximum +0.14; the bar was 1.0).
- Memory pays against a memoryless agent (up to 3.8), but the history that
  matters is time since repair.
- The monitor reports damage, not wear: seeing the wear would add a median
  1.19 over the best integrator.
- No learner was built. Layer 5 on the loop remains untested; a
  machine-specific ageing rate is suggested to the PI.

**P5e (a lifetime estimate of one's own machine's ageing rate?,
2026-12-01): ROOM_FOR_A_RATE_ESTIMATE, in longer lives only.**
[P5E_RATE_PROTOCOL.md](P5E_RATE_PROTOCOL.md),
[P5E_RATE_RESULTS.md](P5E_RATE_RESULTS.md). Analytic only, testing P5d's
suggestion: P5d's graded wear, with each lifetime drawing its machine's
ageing rate. An exact Bayesian filter over (rate, wear), kept across
repairs, against clock and clock-plus-detection rules tuned to the
population.
- The room is positive at 91 of 96 points and qualifies at 9, all with
  100 trials per lifetime (selected point +1.41 per lifetime, 4% of
  payoff). At P0a's 40 trials it stays below 0.5.
- The gain comes from learning that one's own machine is slow and not
  repairing it on the population's schedule.
- No learner was built. A trained stage at the selected point (100-trial
  lifetimes) is proposed to the PI.

**P5f (a lifetime self-estimate, with LIFE warm-started from the
per-trial agent?, 2026-12-01): no lever qualifies (design-stage
negative).** [P5F_WARM_PROTOCOL.md](P5F_WARM_PROTOCOL.md),
[P5F_WARM_RESULTS.md](P5F_WARM_RESULTS.md). P5c's question and rule, with
LIFE started from RESET's trained weights, then trained for 3,600 updates
at γ 0.998 under zero continuation, against LIFE continued from its own
start.
- LIFE trains in 3/8 (warm start) and 2/8 (warm start with entropy 0.03)
  against 0/8 for the control; 6 needed. One of those seeds in each is
  trivial: the rivals also opt out.
- RESET's weights, run with their state carried across trials, do not do
  the task: they start at 0.04 per robust trial against RESET's 0.47.
  LIFE reached the task in 4 seeds and kept it in 2.
- The room stays open (+0.029, 8/8). One analysis fix after the design
  commit is disclosed (erratum E1). No freeze, no confirmation; annealing
  the state reset is suggested to the PI.

**P5g (a lifetime self-estimate, with the lifetime arm trained under an
annealed state reset?, 2026-12-01): no lever qualifies (design-stage
negative).** [P5G_ANNEAL_PROTOCOL.md](P5G_ANNEAL_PROTOCOL.md),
[P5G_ANNEAL_RESULTS.md](P5G_ANNEAL_RESULTS.md). P5c's question and rule;
LIFE starts from RESET's weights, with its state reset at each cue with a
probability lowered from 1 to 0 over 2,400 (v1) or 3,300 (v2) of 3,600
updates. Rivals and control are P5f's runs.
- LIFE trains in 4/8 and 5/8 (control 0/8; 6 needed), the best of six
  levers so far (median LIFE − RESET −0.066 and −0.020). It holds RESET's
  level while most cues reset and collapses in 3–4 seeds as the reset
  becomes rare.
- Where LIFE learns the task, its late opt-out does not depend on
  fragility (delta_late about 0, against SUPPLIED's 0.97).
- No freeze, no confirmation. Closing P5a's trained line is recommended to
  the PI.

## Grounding analysis G1 (2026-11-10, analytic)

[GROUNDING_ANALYSIS_v1.md](GROUNDING_ANALYSIS_v1.md) asks what makes a body
variable matter to a system and not only to its evaluator, in an exact finite
model whose [protocol](GROUNDING_PROTOCOL_v1.md) was frozen before the run.
Dependence of the system's own memory on the variable does; a homeostatic
reward and a terminal state do not. It carries design consequences for Track C
H3/H4. [RWM_DESIGN_v1_REVIEW_1.md](RWM_DESIGN_v1_REVIEW_1.md) retracts one
finding of the RWM card and narrows its verdict.

Track C follow-up (design only):
[objective-swap amendment A1](docs/trackC/trackC_amendment_A1_objective_swap_v1.md)
adds the degradation-only cell with task rewards as the test of derived
regulation. [G1 erratum 1](GROUNDING_ANALYSIS_v1_ERRATUM_1.md) corrects a
mislabelled arm.

**[Swap erratum 1](TRACKC_SWAP_ERRATUM_1.md) (2026-11-12) applies to every
swap run from v2 to v8 below.** In each scaffolded pair, the fate and yoked
agents shared Adam optimizer state, so their learning was coupled. The main
result (fate agents regulate, yoked partners do not) is probably
conservative, but its rates under an ordinary optimizer are not yet known.
Option R is the first run with independent optimizers; options R2, R3 and
R4 confirm it on 28 further seeds each, option G in two further cells, and
option T over three times the training, and option G2 in the
two-variable cell to 14 400 updates; option W found no difference in
what the two arms' states hold, and option B no benefit of the derived
objective when the world changes.

First Track C training run (2026-11-10):
[objective-swap results](TRACKC_SWAP_RESULTS_v1.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v1.md). Derived regulation did not
emerge in this learner at any noise dose.

Second run, a 2×2 of scaffolded start × graded gain:
[results v2](TRACKC_SWAP_RESULTS_v2.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v2.md). Regulation emerged in no cell.
Scaffolded agents learned to absorb the noise ("ARMOURED") instead of
regulating, which points to the additive noise form as the obstacle.

Third run, erasure-type fate with a scaffolded start:
[results v3](TRACKC_SWAP_RESULTS_v3.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v3.md). Regulation again did not emerge.
The skill stayed intact, but no agent found the multi-meal schedule that
erasure makes valuable, so discovery is now the leading obstacle.

Fourth run, the same with a gentler maintenance duty (wear 0.005 → 0.001):
[results v4](TRACKC_SWAP_RESULTS_v4.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v4.md). Regulation did not emerge
(one cell PARTIAL, three NO_EMERGENCE). For the first time, agents ate more
and stayed in band longer than their yoked partners, in all four cells and
not under the null objective. The difference was about a third to two-thirds of the margin
and still growing when the budget ended.

Fifth run, the same with three times the phase-2 budget:
[results v5](TRACKC_SWAP_RESULTS_v5.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v5.md). The frozen emergence rule was
met in no cell (one PARTIAL, one NO_EMERGENCE, two ARMOURED). In the SAT,
rate 0.3 cell, six of nine agents learned to keep their energy in band, timed
to need, without being paid for it. They were in band up to 0.94 of the time,
against at most 0.51 for their yoked partners. Elsewhere agents made their
memory robust to erasure instead. This per-agent finding was made after the
run and needs confirmation on fresh seeds.

Sixth run, a confirmation of that cell on 18 fresh seeds, under a per-agent
regulator criterion frozen in advance:
[results v6](TRACKC_SWAP_RESULTS_v6.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v6.md). **CONFIRMED.** Seven of 18
fate agents regulated their energy, in band 0.66–0.90 of the time and eating
3–17 times more often when low than when high, against 0 of 18 yoked partners
and 0 of 18 agents under the control objective. This is the program's first
pre-registered positive result on derived regulation, limited to this cell.
All 11 other agents made their memory robust to erasure instead (Spearman
−0.95 between the two), so the dependence must not be bypassable. Final
weights are saved for identifying the bypass (option K).

Option K, step 1: locating the bypass in v6's saved agents, with no training:
[results](TRACKC_BYPASS_DIAG_RESULTS.md), with its
[frozen protocol](TRACKC_BYPASS_DIAG_PROTOCOL.md). The frozen verdict is
NOT_IDENTIFIED, because the test of external storage was too strict. The data
are clear, though. Every bypass agent walks to a place that encodes the cue
and reads it back from the walls it sees: shuffling the wall inputs removes
most of its erasure robustness, while food and interoception carry nothing.
Step 2 (erasure also relocates the agent) was then run on the PI's decision.

Seventh run, option K step 2, the same four cells as v5 on fresh seeds, with
every erasure now also moving the agent to a random cell:
[results v7](TRACKC_SWAP_RESULTS_v7.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v7.md).
- **The primary test passed: 8 of 9 fate agents regulate** in the cell where
  v6 found 7 of 18, with the bypass closed. A second cell (GRADED, `r` = 0.3)
  went from 0 of 9 in v5 to 6 of 9. Across all four cells, 21 of 36 agents
  regulate, against 6 of 36 in v5, while 0 of 54 yoked or control agents do.
- With the position bypass closed, regulation became the rule. The competing
  route is what held v6's rate down.
- **The `r` = 0.1 cells were labelled "bypass open"** by a threshold that was
  set for `r` = 0.3. Every agent there scores exactly what internal memory
  alone predicts. SAT `r` = 0.1 has 7 of 9 regulators, which is descriptive
  only. Correcting that label is post hoc.

Eighth run, option M, a confirmation of v7's open cells on fresh seeds. Each
cell had a non-memory control at the same gain and rate, and a bypass check
matched to the erasure rate:
[results v8](TRACKC_SWAP_RESULTS_v8.md), with its
[frozen protocol](TRACKC_SWAP_PROTOCOL_v8.md).
- **Both claims were CONFIRMED, each with 9 of 9 regulators:** SAT `r` = 0.1
  and GRADED `r` = 0.3. Both cells had 0 of 9 in v5, while the bypass was
  open.
- GRADED `r` = 0.1, where erasure is weak and continues in band, has 3 of 9.
- Pooled over v7 and v8, the confirmed cells stand at 16 of 18 and 15 of 18.
  No yoked partner or control agent has regulated (0 of 108).
- For this learner and world, derived regulation is the rule wherever the
  dependence cannot be routed around and leaving the band costs enough.

Option P: probing the saved v7 and v8 agents, with no training:
[results](TRACKC_PROBE_RESULTS.md), with its
[frozen protocol](TRACKC_PROBE_PROTOCOL.md).
- Regulators' states carry a better current estimate of E than their delayed
  interoceptive input. Part of the reason is that they anticipate the effect
  of their own eating: they lead their yoked partners in 41 of 42 pairs, by
  about 2.6×.
- Scrambling interoception abolishes the eat timing in all 42 regulators.
  This is descriptive: the frozen test of that question was one agent short
  and is UNDETERMINED.
- Yoked partners, whose E does not matter to them, still encode E almost as
  strongly. What fate added is the use of E and the anticipation, not the
  representation itself.
  ([Erratum 1](TRACKC_PROBE_ERRATUM_1.md) corrects a description; no number
  changes.)

Route check requested by the PI:
[TRACKC_ROUTE_ASSESSMENT_v1.md](TRACKC_ROUTE_ASSESSMENT_v1.md). The swap line
has firmly established that dependence produces regulation. The thesis's own
claim, that grounding by dependence matters for what sits above it, has not
been tested yet. The deciding experiment is derived against paid regulators
(option R).

Option Q: causal probes of the saved regulators, with no training:
[results](TRACKC_CAUSAL_RESULTS.md), with its
[frozen protocol](TRACKC_CAUSAL_PROTOCOL.md).
- **Regulation is a closed loop through interoception (holds).** Under their
  own fate, 42 of 42 regulators regulate, and none does with interoception
  scrambled.
- **Anticipation is used, but weakly (frozen claim fails, 26 of 42).** Every
  regulator is less ready to eat after a meal it has not yet sensed, by a
  median 13%.
- **Erasure that tracks E adds little as a signal (frozen claim fails, 22 of
  42).** Erasure of any kind raises in-band time slightly.

Option R: derived against paid regulators, the first run with independent
optimizers: [results](TRACKC_PAID_RESULTS.md), with its
[frozen protocol](TRACKC_PAID_PROTOCOL.md). SAT, `r` = 0.3, 18 fresh seeds.
- **Derived regulation holds without the optimizer coupling (R0).** 18 of 18
  derived agents regulate (0.92 in band) and 0 of 18 yoked agents do. For this
  cell the coupling of erratum 1 had weakened the result.
- **A paid regulator reproduces most of what P and Q found.** Paid agents,
  matched for in-band time, also anticipate, suppress eating after a meal and
  need interoception. They are equally robust to world shifts (R3: no
  difference).
- **Derived agents are ahead on one of three measures (R1, anticipation: 13
  of 16, p = 0.021).** This is the first direct support for the thesis's
  claim, and it is weak: one uncorrected test of three, and it changes with
  the seed set. Post-meal suppression misses its bar by one seed (R2).
- **Each regulation lasts only while its ground does (R4).** Regulation is
  lost in 16 of 16 seeds when the dependence is removed, and in 16 of 16 when
  the payment is removed. Derived regulation goes faster (post hoc).
- **Post hoc:** 7 of 18 derived agents regulate through where they go, with
  no gating of the eat action. No paid agent does.

Option R2: replication of R on 28 fresh seeds, with a relocation control:
[results](TRACKC_PAID2_RESULTS.md), with its
[frozen protocol](TRACKC_PAID2_PROTOCOL.md).
- **Derived regulation is confirmed again (C0).** 28 of 28 derived agents
  regulate and 0 of 28 yoked agents do.
- **R1 did not replicate (C1, primary).** Derived agents are ahead on the
  anticipation index in 12 of 17 pairs (p = 0.14). The thesis keeps no
  support from the state measure.
- **R's post-hoc observation replicated as two pre-stated claims.** After a
  meal they have not yet sensed, derived agents hold back from getting
  another more than matched paid agents do (C3: 21 of 23 pairs, p = 0.0001).
  Eleven of 27 derived agents regulate through where they go, against 1 of
  27 paid (C2: p = 0.002). Both pass after Holm adjustment.
- **Relocation does not explain it (C4).** A paid agent whose relocations
  follow its own body state behaves like any paid agent.
- **Open:** whether the difference comes from the dependence of memory on
  the body state or from the absence of payment. A derived agent that is
  also paid would decide it.

Option R3: a derived agent that is also paid, and a sparse payment, on 28
fresh seeds: [results](TRACKC_PAID3_RESULTS.md), with its
[frozen protocol](TRACKC_PAID3_PROTOCOL.md).
- **Derived regulation is confirmed a third time (E0).** 28 of 28 derived
  agents regulate and 0 of 28 yoked agents do.
- **R2's behavioural difference replicated again (E1).** Derived agents have
  the higher post-meal suppression index K in 23 of 24 pairs (0.90 against
  0.50).
- **An agent that is both dependent and paid behaves like a derived agent
  (E2, primary: DEPENDENCE_SUFFICES).** It is above the paid agent in 21 of
  23 pairs (p < 0.0001) and not below the derived agent. The payment does
  not prevent the behaviour.
- **A rare, random payment with erasure's statistics gives a paid agent's
  solution (E3: SPARSE_NOT_SUFFICIENT).** It is above the dense payment in
  14 of 24 pairs (p = 0.54); derived agents are above it in 20 of 25
  (p = 0.004).
- Both labels hold after Holm adjustment. The protocol named this pair in
  advance as the strongest support for the thesis available at this scale.
- **One alternative remains.** Every arm without the behaviour had its
  memory erased at times set by another agent's body. A paid agent with
  undisturbed memory has not been run, so the difference could still be a
  cost of replayed erasure and not something the dependence adds (option
  R4).

Option R4: a paid agent with undisturbed memory, and a derived agent with
added replayed erasures, on 28 fresh seeds:
[results](TRACKC_PAID4_RESULTS.md), with its
[frozen protocol](TRACKC_PAID4_PROTOCOL.md).
- **Derived regulation is confirmed a fourth time (F0).** 28 of 28 derived
  agents regulate and 0 of 28 yoked agents do.
- **The behavioural difference replicated a third time (F1).** Derived
  agents have the higher K in 22 of 25 pairs (0.88 against 0.53); 81 of 88
  pairs over the four runs.
- **R3's open alternative fails (F2, primary: REPLAY_DOES_NOT_EXPLAIN).** A
  paid agent whose memory is never erased is not above the ordinary paid
  agent (6 of 20; K 0.37 against 0.53), and derived agents are above it in
  17 of 19 (p = 0.0007; holds after Holm adjustment). Most such agents do
  not hold back after an unsensed meal at all. The paid agents' low K was
  not a cost of replayed erasure.
- **A derived agent given the paid agent's erasures on top of its own shows
  less of the behaviour (F3: REPLAY_REMOVES, weak).** Derived agents are
  above it in 14 of 18 (p = 0.031; 0.093 after Holm adjustment). The arm is
  erased 2.4 times as often and regulates less tightly, and its K tracks its
  regulation, so amount of erasure, its timing and looser regulation are not
  separated.
- The anticipation index, which started this line in option R, shows no
  direction here (10 of 19) and no longer separates the arms.
- Still one behaviour in one small world with one learner; the mechanism is
  not known.

Option G (generality): the derived, yoked and paid arms in two new cells, a
128-unit learner (H128) and a two-variable body (B2), 28 fresh seeds each:
[results](TRACKC_GENERAL_RESULTS.md), with its
[frozen protocol](TRACKC_GENERAL_PROTOCOL.md).
- **Derived regulation extends to both cells (G0).** 28 of 28 derived
  agents regulate and 0 of 28 yoked agents do, in each cell.
- **The behavioural difference is found with the larger learner, smaller
  (G1, H128: DERIVED_AHEAD).** Derived agents have the higher K in 19 of 25
  pairs (p = 0.015; 0.91 against 0.77). The median difference is 0.12,
  against 0.24 to 0.40 in the base cell, because paid agents' K rose.
- **It is not found with a two-variable body (G1, B2:
  NO_DIFFERENCE_DETECTED).** Paid agents have the higher K in 17 of 25
  pairs (p = 0.11; 0.88 against 0.85). The cell also has twice the items
  and three times the training, so the run does not say which change
  matters.
- **Most of the post-meal suppression in B2 is not specific to the variable
  that was fed,** in either arm. What K measures is less clear than R2 to
  R4 assumed.
- Overall label: HOLDS_IN_H128_ONLY. The downstream claim is narrower than
  R2 to R4 suggested: paid agents can acquire the behaviour, and how far
  they do depends on the cell. The run was interrupted once and resumed
  from its finished jobs.

Option T (training length): the base cell unchanged, derived, yoked and
paid arms on 28 fresh seeds, trained to 10 800 updates (three times the
base length) and measured at 3600, 7200 and 10 800:
[results](TRACKC_LENGTH_RESULTS.md), with its
[frozen protocol](TRACKC_LENGTH_PROTOCOL.md).
- **Derived regulation lasts (T0).** 28 of 28 derived agents regulate at
  every point and 0 of 28 yoked agents do.
- **The behavioural difference replicated a fifth time at the base length
  (T1: DERIVED_AHEAD).** At 3600 updates derived agents have the higher K
  in 24 of 26 pairs (0.87 against 0.53).
- **It is gone at three times the training (T2: NO_DIFFERENCE_DETECTED).**
  At 10 800 updates derived agents have the higher K in 13 of 27 pairs
  (0.93 against 0.94); the interval for the median difference is −0.06 to
  0.04.
- **It closed from the paid side (T3: NARROWS).** The within-pair
  difference is smaller at the end in 24 of 25 seeds (p = 0.000002). Paid
  agents' median K went from 0.53 to 0.89 to 0.94.
- Overall label: CLOSES. The downstream difference of R2 to R4 is a stage
  of learning: derived agents come to hold back after a meal sooner, and
  paid agents get there with more training. Nothing in the swap line now
  shows a lasting behavioural difference between a derived and a paid
  regulator. The expectation written before the run was that the
  difference would persist (about 40%, against about 15% for this label).

Option G2 (specificity): option G's two-variable cell unchanged, derived,
yoked and paid arms on 28 fresh seeds, measured at 3600, 7200, 10 800
(primary) and 14 400 updates; the claim is option G's post-hoc contrast,
fixed in advance: [results](TRACKC_SPECIFIC_RESULTS.md), with its
[frozen protocol](TRACKC_SPECIFIC_PROTOCOL.md).
- **Derived regulation holds (S0).** 27 then 28 of 28 derived agents
  regulate; 0 of 28 yoked agents do. Paid agents regulate sooner (28 of 28).
- **Derived regulators' post-meal suppression is more specific to the
  variable that was fed (S1: DERIVED_AHEAD).** Own-meal K minus other-meal
  K is larger in the derived agent in 19 of 23 pairs at 10 800 (p = 0.003;
  0.18 against 0.07), with K itself equal.
- **Still there at 14 400 (S2: DERIVED_AHEAD),** in 21 of 25 pairs, with no
  detectable change (S3). Paid agents hold back almost as much after a meal
  of the other kind; at 14 400 their K is slightly the higher.
- Overall label: PERSISTS (not weak). This is the swap line's first
  evidence of a difference in content where K does not favour the derived
  arm. It is a difference of degree; both arms grow more general with
  training, and the pre-stated stage-matched check did not detect a
  difference (18 of 28), so a stage account is not excluded. The run was
  interrupted twice by container restarts and resumed.

Option W (mechanism, no training): the 336 stored two-variable agents of
options G and G2, probed as their behavioural runs probed them; a linear
decoder asks how much the hidden state adds, beyond the agent's inputs,
about which variable was eaten 2-5 steps ago:
[results](TRACKC_MECHANISM_RESULTS.md), with its
[frozen protocol](TRACKC_MECHANISM_PROTOCOL.md).
- **Both arms' states remember which variable was just fed, equally**
  (about 0.2 bits beyond the inputs; derived higher in 13 of 23, 15 of 25
  and 14 of 25 pairs in the three sets). Yoked agents' states do not.
- The memory covers exactly the five steps before the delayed readings
  show the meal, in both arms.
- Overall label: READ_OUT. The difference of options G and G2 is in how
  the policy acts on a memory both arms share, not in what the state
  holds. Every probe reproduced its behavioural run's trajectory.

Option B (benefit, no training): the 252 stored two-variable agents of
options G and G2, with erasure off, in the base world and four fixed
variants (wear doubled or tripled; fewer or more items):
[results](TRACKC_BENEFIT_RESULTS.md), with its
[frozen protocol](TRACKC_BENEFIT_PROTOCOL.md).
- **No benefit of the derived objective when needs rise.** With wear
  doubled both arms lose about a sixth of their in-band time; derived
  agents lose slightly more (B1: derived ahead in 6 of 23 pairs,
  p = 0.035; the same direction, not detected, in the other two sets).
- Paid agents cope better when items are scarcer (all three sets); derived
  agents cope slightly better when items are denser (all three sets).
- Overall label: COST, weak (B1 does not survive Holm adjustment). Paid
  agents eat more when their readings say they need to. Across the swap
  line, no difference between derived and paid regulators has been shown
  to benefit the agent.

## RWM design card (2026-11-01, design only)

[RWM_DESIGN_v1.md](RWM_DESIGN_v1.md) specifies a recurrent workspace /
higher-order monitor / metabolic perception-action architecture as discrete
logic-gate primitives, with exact integration (Phi_s) and causal-density
instruments and a pre-scale gate. Its result is NO_GO: the RWM-8 skeleton
has Phi_s = 0 on all closed-loop stationary mass. No training is authorized.
Reproduce with `python -m unittest test_rwm` and `python verify_rwm.py --out <new dir>`.

## Status at 2026-10-23 hand-off

Open pull requests #3 through #14 are brought onto this branch with merge
commits. The next team should start at
[docs/handoff_2026-10-23/](docs/handoff_2026-10-23/). The lead machine's
working tree and the literature search are in
[archive/local_workspace_2026-10-23/](archive/local_workspace_2026-10-23/).

E1a implements the behavioral and causal gate for acquiring a new maintenance
priority. A learned recurrent memory circuit requires precursor for its actual
recurrent connections. An ordinary online controller learns resource choices.
Read RESEARCH_NOTEBOOK.md for the findings and E1_PROTOCOL.md for the exact scope.

This is a scaffolded research benchmark, not an artificial living or conscious
system. It does not yet implement locally growing neural tissue. The main
controller receives an explicit net-energy-production objective.

## Reproduce E1a

Python 3 and NumPy suffice for training/replay. Matplotlib exports figures.
Actual tested versions are recorded in e1_results/run.json and
e1_results/analysis_environment.json. Run from this directory:

```bash
python -m unittest -v test_e1
python -m e1.experiment --config e1/frozen_config.json --out reproduced_e1
python analyze_e1.py reproduced_e1
python export_e1_figure.py reproduced_e1
python verify_e1.py reproduced_e1
```

The runner refuses to overwrite an existing directory. No GPU, pretrained
models, text dataset, online service, or network access is required. Setting
OPENBLAS_NUM_THREADS=1 can avoid small-matrix thread overhead. Runtime and exact
numerical reproducibility depend on hardware and numerical-library versions.

A short engineering run uses only two seeds:

```bash
python -m e1.experiment --feasibility --out new_feasibility
python analyze_e1.py new_feasibility
```

To observe a trained agent without retraining:

```bash
python replay_e1.py --results e1_results --seed 100 --variant neural_q --stage acquired --world 0 --out replay.csv
```

Other stages: pre, acute, dependency, rescue, sham, lost_usefulness.
Other variants: tabular_q, frozen_neural_q, fixed_drive_q.
Checkpoints load without pickle. Evaluation replay is supported; exact
mid-training resumption is not currently supported.

## Implementation

| File | Purpose |
| --- | --- |
| e1/circuits.py | Sparse recurrent circuit, rewarded exploration, BPTT and Adam |
| e1/environment.py | Fixed grid paths, cues, energy and connection conductance |
| e1/control.py | Neural/tabular Q learning, frozen and assigned-drive controls |
| e1/experiment.py | Paired branches, training, evaluation and checkpoints |
| e1/config.py, e1/frozen_config.json | Default and frozen configuration |
| E1_PROTOCOL.md | Objectives, budgets, gates and departures from developmental tissue |
| E1_FREEZE.json | Hashes recorded before final data collection |
| ENGINEERING_LOG.md | Feasibility findings and baseline correction |
| test_e1.py | Ten numerical, causal, information-leak and geometry tests |
| analyze_e1.py | Seed-level inference, tables and PNG/PDF figures |
| replay_e1.py | Saved-policy evaluation without training |
| verify_e1.py | Frozen-source, coverage and exact-checkpoint-replay audit |

## Evidence

- e1_results/RESULTS.md: all controller/condition means and paired contrasts.
- e1_results/summary.json: seed means, bootstrap intervals and frozen gates.
- e1_results/E1_RESULTS.png and .pdf: exportable research figure.
- e1_results/evaluation.csv: all 4,480 final evaluation episodes.
- e1_results/assays.csv: initial, learned, degraded, lesioned and restored recall.
- e1_results/budgets.csv: planned/realized experience and parameter counts.
- e1_results/run.json: configuration, source hashes, versions and runtime.
- e1_results/VALIDATION.json: data audit and 28 exact checkpoint replays.
- e1_results/seed_100 through seed_119: per-seed adaptation logs, evaluation
  and checkpoints. Seed-100/world-0 traces were selected before evaluation.
- e1_feasibility_v1 and e1_feasibility_v2: exploratory runs, excluded from the
  final sample. V1 also preserves its differing module source.

## Earlier E0 pilot

pilot.py and results/ preserve the original experiment. Its notebook remains
in history/RESEARCH_NOTEBOOK_v0_1.md.

```bash
python pilot.py --out reproduced_e0
```

E2 now partially implements that target in `e2/`: one maintained recurrent
network jointly learns resource choices and delayed recall while local edge
biomass develops under material constraints. See `E2_PROTOCOL.md`,
`e2_results/RESULTS.md`, and `E2_DIAGNOSTIC_PROTOCOL.md`.

E2 found history-sensitive resource preferences and lesion dependencies, but
activity-guided local growth was less reliable than a fixed structural target.
The current frontier is `E3_DESIGN.md`: preserving acquired neural information
without a protected perfect copy. E1a remains the ordinary-learning baseline.


## Repository layout

The repository is a research log with frozen, hash-checked artifacts, so files
are intentionally **not** relocated: scripts import each other as flat modules
and many results/protocols reference paths and hashes verbatim.
See [docs/REPOSITORY_MAP.md](docs/REPOSITORY_MAP.md) for a navigation guide by
filename prefix.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` lists the third-party libraries imported by the code
(NumPy core; Matplotlib for figures; PyTorch only for the `phase3*`/bridge work).
Run scripts and tests from the repository root, e.g. `python -m unittest -v test_e1`.

See [CONTRIBUTING.md](CONTRIBUTING.md) before changing anything.
