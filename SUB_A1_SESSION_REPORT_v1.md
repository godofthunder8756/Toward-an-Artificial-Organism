# SUB-A1 session handoff report v1 (Option 2 substrate revision package)

2026-12-08. **ANALYTIC AND DESIGN PACKAGE COMPLETE; NO CALIBRATION RUN, NO
TRAINING, NO FREEZE CREATED.**

Following the STOP and recommendation in
[SUB-A0 calibration results v2](SUB_A0_CAL_RESULTS_v2.md) (Option 2: bistable /
sign-coded performing weights with a physics-set magnitude and probe-free §8.5),
this session performed the solver-free analytic admission check for Option 2,
proved Q-EXIST constructively with a legal 64-bit sign-coded circuit, and
prepared the complete draft SUB-A1 substrate boundary, control-arm calibration
harness, and prospective re-test proposal for human review.

## 1. Key scientific findings (caught before spending any calibration or training compute)

The [analytic check](SUB_A1_ANALYTIC_CHECK_v1.md) uncovered four structural
constraints that naive execution of Option 2 would have hit:

1. Exchangeability obstruction (Result B): dropping bistable `+/- M` weights
   into A0's coordinate-wise triplet-only updater ([sub_a0_v1/model.py](sub_a0_v1/model.py))
   would force `E[A_PRESSURE] = E[A_SHAM] = E[D] = 0` identically while R is
   intact (up to sign-imbalance exploits). Original A0 could only ever separate
   R from T via the Errata E4 scale confound (`|R_0| != |T_0|`) or sign imbalance.
2. Self-indexing Shannon bound (Result C): under independent per-triplet
   random permutation, encoding which `N_R` triplets belong to R inside R itself
   requires `log2 C(N_T + N_R, N_R) > N_R` bits whenever `N_R < 3.40 * N_T`.
   Meanwhile, tick-wise read-usage flags directly leak bank identity (`1.0` vs
   `1/16`) and reduce immediately to a 2-line `USAGE_PROP` rival. Permuted
   functional modules (`G = 20` modules of 16 bits, zero R/T labels, with
   per-destination randomized damage regions) is the minimal legal resolution.
3. Bounded-domain probe impossibility and closed-loop `SHAM_INTERCEPT` defect
   (Result D): inside `[-M, +M]`, no single-replica lesion can flip an intact
   mean-of-3 triplet (mathematically justifying probe-free §8.5). Furthermore,
   implementing `SHAM_INTERCEPT` closed-loop creates a runaway feedback loop
   that produced a false negative (`+0.0129 < 0.05`) on fixture seed `9001` at
   `s2_d1_e1, B = 64` even when `R_INTERCEPT` cut accuracy by `16.8%`. Fixing
   the arm to `SHAM_INTERCEPT_YOKED` (dropping `k_t = n_R^{PRESSURE}(t)` yoked
   to the unperturbed `PRESSURE` arm) cleanly recovers `+0.1464`.
4. Constructive Q-EXIST, linear-shrinkage conservation law, and vulnerability
   parity (Result E): an explicit zero-padding 64-bit sign-coded performing
   circuit ([model.py](sub_a1_v1/model.py), [witness.py](sub_a1_v1/witness.py))
   obeys complete-deletion invariance (`0 -> 0`), intact SHAM invariance
   (`score = 0`, `0` writes, `A_SHAM = 0`), and `1:1` scale parity (`|R_0| = |T_0| = 4.0`).
   Under linear shrinkage, `A ~ (v_bar_R - v_bar_T)/(v_bar_R + v_bar_T)` in
   interior equilibrium, proving that `B = 256` lets bank-blind rivals trivially
   saturate and that scarce budgets (`B in {80..128}`) are required. On fixture
   seed `9001` (`s2_d4_e1, H = 1448, B = 112`), the constructive witness achieves
   `0.9961` (`rAll = 1.000`, `A = +0.2121`, `A_disp = +0.2058`, `D = +0.2121`,
   `X_vuln = +0.2097`, yoked cascade `+0.1051`), outperforming `no_write` (`0.6484`),
   matched-vulnerability `witness_disagree_prop_vuln` (`0.9453`), `witness_fixed`
   (`0.9688`), and `witness_disagree_only` (`0.6797`), while transparently
   reporting that an invulnerable host-allocator `witness_disagree_prop_ext`
   matches `0.9961`.

## 2. Files created (all additive; zero edits to historical or frozen files)

* [SUB_A1_SUBSTRATE_BOUNDARY_v1.md](SUB_A1_SUBSTRATE_BOUNDARY_v1.md) (draft boundary)
* [SUB_A1_ANALYTIC_CHECK_v1.md](SUB_A1_ANALYTIC_CHECK_v1.md) (five analytic results + Q-EXIST + 13 admission answers)
* [SUB_A1_VALIDITY_GATE_v1.json](SUB_A1_VALIDITY_GATE_v1.json) (draft gates G1-G5)
* [SUB_A1_CAL_PROTOCOL_v1.md](SUB_A1_CAL_PROTOCOL_v1.md) (draft control-arm + fixed-witness calibration protocol)
* [SUB_A1_RETEST_PROPOSAL_v1.md](SUB_A1_RETEST_PROPOSAL_v1.md) (prospective Q-LEARN re-test proposal and go/no-go table)
* [sub_a1_v1/](sub_a1_v1/): `__init__.py`, `model.py`, `law.py`, `witness.py`, `test_a1.py`
* [sub_a1_cal_v1/](sub_a1_cal_v1/): `__init__.py`, `calibrate.py`, `test_cal.py`
* This report

## 3. Verification summary

* All `19` new SUB-A1 and A1-cal tests (`13` in [test_a1.py](sub_a1_v1/test_a1.py),
  `6` in [test_cal.py](sub_a1_cal_v1/test_cal.py)) plus all `85` pre-existing
  SUB-A, SUB-A0, A0-cal v1, and A0-cal v2 tests pass (`104` passed, `3` expected
  freeze-refusal skips on already-frozen v1/v2 runners).
* `sub_a1_cal_v1.calibrate` verified to refuse execution without a human-approved
  `SUB_A1_CAL_FREEZE_v1.json` and contains zero training/optimizer references.
* All frozen hashes in `SUB_A0_BOUNDARY_FREEZE_v1.json`,
  `SUB_A0_ALLOCATION_REGISTRATION_v1.json`, `SUB_A0_CAL_FREEZE_v1.json`, and
  `SUB_A0_CAL_PROBE_FREEZE_v2.json` verified byte-identical; `git diff` on
  tracked files is empty.
* All local Markdown links across new SUB-A1 documents verified to resolve.
* Zero registered calibration (`4000..4015`), holdout (`4100..4115`),
  engineering (`4200..4207`), or confirmatory (`1000..1031`) seeds were run.
* No training, GPU use, or external replication occurred. Physical hardware
  energy and memory traffic are unmeasured.

## 4. Human decision needed

| Option | Action if approved | What remains blocked until a later gate |
| --- | --- | --- |
| **A (recommended): Approve Option 2 boundary and A1-cal freeze** | Freeze [SUB_A1_SUBSTRATE_BOUNDARY_v1.md](SUB_A1_SUBSTRATE_BOUNDARY_v1.md) and [SUB_A1_CAL_PROTOCOL_v1.md](SUB_A1_CAL_PROTOCOL_v1.md) into `SUB_A1_CAL_FREEZE_v1.json` and run A1-cal Stages 1a, 1b, and 2 (control arms + fixed witness only; ~5-10 min CPU wall) | Regime freeze `SUB_A1_CAL_REGIME_v1.json`, Q-LEARN engineering (`4200..4207`), and confirmatory seeds (`1000..1031`) |
| B: Revise SUB-A1 design before freeze | Adjust module structure, gate thresholds, or grid before freezing | All execution |
| C: Return to A0-cal v2 Option 1 or park the SUB-A lineage | Either run A0-cal Stage 3 holdout for regime-only under weakened §8.5 (with R-unrepairability pre-stated) or park SUB-A0/SUB-A1 as Q-EXIST-proved, Q-LEARN-untested | All SUB-A1 execution |
