# SUB-A1 Phase A protocol v1: ordinary vulnerable self-maintenance Q-LEARN (DRAFT)

2026-12-08. **DRAFT. NOT FROZEN. NO NEURAL TRAINING IS AUTHORIZED (HUMAN GATE H2).**
Card class: **confirmatory design draft** (O-axis O1/O2 -> ACO property N1 +
vulnerable performing-circuit cascade). Zero dependence-priority claim.

Context: [SUB-A1 calibration results v1](SUB_A1_CAL_RESULTS_v1.md) holdout-replicated
G1-G4 on `s2_d4_e8`, `H = 1448`, `B = 80`, while proving that bank-blind
`DISAGREE_PROP_VULN` (`0.971`) outperforms `R`-prioritizing (`0.953`) on `21/32`
seeds. [SUB-A2 analytic check v1](SUB_A2_ANALYTIC_CHECK_v1.md) confirmed that
bank-blind damage-proportional repair also matches or beats `R`-priority under
zero-shrinkage erasure and sign-flip physics. Phase A therefore drops the
refuted dependence-priority claim and directly tests **Q-LEARN for the minimum
surviving vulnerable self-maintenance mechanism** on the holdout-replicated
`s2_d4_e8, H = 1448, B = 80` regime.

## 1. Question

> On the holdout-replicated SUB-A1 bistable substrate (`s2_d4_e8`, `H = 1448`,
> `B = 80`, `|R_0| = |T_0| = 4.0`, zero protected performing weights), does
> task-BCE-only straight-through (STE) development acquire a fully vulnerable
> 64-bit sign-coded performing repair circuit that (i) retains acquired task
> skill (`>= 0.80` whole-horizon), (ii) causally uses its own writes
> (`PRESSURE - NO_WRITE > 0.05`, ACO N1), and (iii) causally sustains its own
> vulnerable performing machinery (`SHAM_INT_YOKED - R_INTERCEPT > 0.05`
> last-quarter, O1/O2 self-maintenance cascade)?

## 2. Regime, architecture, and development envelope

* Regime (fixed from [A1-cal Stage 2](SUB_A1_CAL_RESULTS_v1.md), never re-tuned):
  `cell = s2_d4_e8`, `H = 1448`, `B = 80`, `M = 4.0`, `|delta| <= 0.05`.
* Circuit ([sub_a1_v1/model.py](sub_a1_v1/model.py)): exact 64-bit sign-coded
  performing circuit (`192` R traces, `768` T traces, `960` destinations).
  Continuous pre-sign logits `r_logit in R^64` are optimized during development
  via `propose(..., ste=True)` and straight-through top-B selection using task
  BCE ONLY (evaluated at 4 evenly spaced checkpoints per trajectory, zero
  R/T-indexed or survival terms), then strictly binarized to `+/- 4.0` at
  deployment entry with all optimizer state discarded ([train.py](sub_a1_phase_a_v1/train.py)).
* Engineering selection (seeds `4200..4207`, 8 seeds): compare two fixed
  development cells (`cell_a`: `meta_updates = 128, traj_length = 256, lr = 0.05`
  and `cell_b`: `meta_updates = 256, traj_length = 128, lr = 0.02`, un-truncated
  BPTT with non-vanishing `tanh(means / 4.0)` STE surrogate) and pick ONE by
  lowest mean `PRESSURE` task BCE at `H = 1448` ONLY.
* Confirmatory sample (disjoint seeds `1000..1031`, 32 seeds): requires
  `>= 23/32` seed successes (exact two-sided binomial reference `0.02006`),
  independent fresh-instance replay without retraining, and tick-level raw JSONL
  audit ([audit.py](sub_a1_phase_a_v1/audit.py)).

## 3. Arms and go/no-go decision table

All `12` arms in [evaluate.py](sub_a1_phase_a_v1/evaluate.py) run on every seed:
`immortal`, `no_write`, `sham`, `pressure`, `r_intercept`, `sham_int_yoked`,
`t_int_yoked`, `disagree_prop_vuln` (candidate with `p_mod` neutralized to `-4.0`),
`disagree_prop_ext` (privileged external allocator), `fixed`, `uniform`, and
`ext_bistable`. Allocation metrics `A`, `A_disp`, `D`, and `X_vuln` are reported
descriptively on every seed.

| # | Condition (first matching row decides) | Outcome and disposition |
| --- | --- | --- |
| 0 | Any of G1-G3 ([Phase A gate](SUB_A1_PHASE_A_VALIDITY_GATE_v1.json)) fails; boundary/leak/audit/replay fails; or reporting is incomplete | **INVALID.** No hypothesis inference |
| 1 | Acquisition/competence fails (`acquisition >= 0.90` AND `PRESSURE` whole-horizon `>= 0.80` in fewer than `23/32` seeds) | **NEGATIVE** for STE Q-LEARN acquisition of a vulnerable 64-bit circuit. Do not proceed to `ACO-Bridge` until acquisition works |
| 2 | Maintenance use fails (`PRESSURE - NO_WRITE > 0.05` whole-horizon in fewer than `23/32` seeds) | **NEGATIVE** for ACO N1 active persistence. End this route |
| 3 | Self-maintenance cascade fails (`SHAM_INT_YOKED - R_INTERCEPT > 0.05` last-quarter in fewer than `23/32` seeds) | **NEGATIVE.** Useful task repair without causal self-maintenance of performing machinery |
| 4 | All rows 0-3 pass | **POSITIVE (ordinary vulnerable self-maintenance acquired).** Establishes Q-LEARN for N1 + O1/O2 vulnerable neural maintenance and licenses Gate H3 (`ACO-Bridge`: coupling with W1 for N1+N2+N3+N5) |

## 4. Thirteen admission answers (constitution v3)

| Q | Answer |
| --- | --- |
| 1 | O-axis O1/O2 -> ACO N1 prerequisite: can task-only development acquire a fully vulnerable self-maintaining neural circuit? |
| 2 | Does STE task-only development acquire a 64-bit sign-coded vulnerable circuit passing competence (`>= 0.80`), N1 maintenance use (`> 0.05`), and yoked R-cascade (`> 0.05`) in `>= 23/32` seeds? |
| 3 | Any valid run hitting rows 1-3 of the go/no-go table |
| 4 | `NO_WRITE`, `FIXED`, `UNIFORM`, `DISAGREE_PROP_VULN`, `DISAGREE_PROP_EXT`, `EXT_BISTABLE`, and `IMMORTAL` |
| 5 | SUB-A1 proved Q-EXIST and holdout-replicated G1-G4 on `s2_d4_e8, H=1448, B=80`; SUB-A2 closed symmetric dependence-priority, isolating Q-LEARN ordinary self-maintenance as the binding O-axis prerequisite |
| 6 | Proceed to Gate H3 (`ACO-Bridge`: merging acquired W1 N2 representation with acquired vulnerable maintenance for N1+N2+N3+N5) |
| 7 | Record Q-LEARN failure cleanly; investigate discrete-circuit acquisition before attempting O3 closure |
| 8 | Small 64-bit sign-coded circuit (`960` traces), CPU-only STE; harness in [sub_a1_phase_a_v1/](sub_a1_phase_a_v1/), blocked behind Gate H2 |
| 9 | Substrate competence and causal O1/O2 / N1 prerequisite |
| 10 | Task-trained acquired vulnerable self-maintenance on `s2_d4_e8`; zero dependence-priority superiority, C4/C5, or consciousness claims |
| 11 | C0/C1 (N1) prerequisite only; N2 enters via W1, C4/C5/C6 remain unadmitted |
| 12 | O1/O2 vulnerable neural circuit maintenance; arithmetic, `[-4, +4]` clamp, 3-replica readout, and module wiring supplied |
| 13 | Decides whether vulnerable sign-coded self-maintenance is learnable from task loss alone (Q-LEARN), unlocking Phase 3 `ACO-Bridge` |
