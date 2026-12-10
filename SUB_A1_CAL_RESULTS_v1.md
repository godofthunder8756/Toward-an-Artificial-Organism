# SUB-A1 calibration results v1 (A1-cal stages 1a, 1b, and 2 holdout)

2026-12-08. **STAGE 2 STOP: `HOLDOUT_FAIL_STOP_AND_REPORT`.**
No regime freeze (`SUB_A1_CAL_REGIME_v1.json`) was created. No candidate was
trained, developed, or evaluated, and no Q-LEARN re-test is authorized.

## Provenance and approval basis

* Boundary, protocol, validity gate, and v1 harness were frozen in
  [SUB_A1_CAL_FREEZE_v1.json](SUB_A1_CAL_FREEZE_v1.json) (`SHA-256`:
  `f5f9c004d351460ea0f4b7274d79c30b6ed91dce33680763acbfccaec506d576`) after the
  user replied `"Option A"` to [SUB_A1_SESSION_REPORT_v1.md](SUB_A1_SESSION_REPORT_v1.md).
* Stage 1a ran under frozen `sub_a1_cal_v1`. Stage 1b under v1's scalar arm loop
  measured `140.2 s` median per `H = 2896` job across the first 36 jobs
  (projecting `5,480 s > 3,600 s` frozen cap); that run was stopped early and
  preserved transparently in
  [sub_a1_cal_results_v1/stage1b_v1_stopped_cap_projection/](sub_a1_cal_results_v1/stage1b_v1_stopped_cap_projection/).
* A semantics-preserving batched execution engine ([sub_a1_cal_v2/](sub_a1_cal_v2/),
  `12.2x` faster per budget-job, `8` workers) was frozen in
  [SUB_A1_CAL_FREEZE_v2.json](SUB_A1_CAL_FREEZE_v2.json) (`SHA-256`:
  `1977c8709493e7a8a4123007669dbe63cab7636b385e193ca61c046986a341a5`) against the
  **byte-identical** v1 freeze, boundary, protocol, validity gate, and Stage 1a
  output. Zero scientific parameters, seeds, criteria, or wall caps changed.
* Cross-implementation replay: both a Stage 1b job (`seed 4007`, `s2_d4_e8`,
  `H = 1448`, `B = 80`) and a Stage 2 holdout job (`seed 4107`, `s2_d4_e8`,
  `H = 1448`, `B = 80`) were recomputed from scratch with BOTH batched v2 and
  original frozen scalar v1 (`replay_v2_exact: true`,
  `replay_v1_cross_implementation_exact: true`).
* Raw outputs: [sub_a1_cal_results_v1/](sub_a1_cal_results_v1/) (`stage1a/`,
  `stage1b/`, `stage2/`, logs, manifests, and summaries).

## Stage 1a: pressure screen (PASSED; 10 of 60 pairs admissible)

Calibration seeds `4000..4015`, 12 cells x 5 nested horizons (`192` jobs,
`386.51 s` wall). Each entry is `median(no_write)` and `(seeds < 0.90)`. Asterisk
`*` marks pairs satisfying G1 (`0.60 <= median <= 0.75`, `>= 12/16 < 0.90`) and
G3 (`min(immortal) == 1.000`, zero attempts/writes):

| Cell | H = 1024 | H = 1448 | H = 2048 | H = 2896 | H = 4096 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `s1_d1_e1` | 1.000 (0/16) | 0.990 (0/16) | 0.920 (5/16) | 0.754 (16/16) | 0.588 (16/16) |
| `s1_d1_e8` | 0.996 (0/16) | 0.975 (0/16) | 0.869 (11/16) | **0.723 (16/16)\*** | 0.553 (16/16) |
| `s1_d2_e1` | 0.975 (1/16) | 0.926 (5/16) | 0.814 (15/16) | **0.637 (16/16)\*** | 0.555 (16/16) |
| `s1_d2_e8` | 0.975 (0/16) | 0.910 (7/16) | 0.762 (14/16) | **0.629 (16/16)\*** | 0.529 (16/16) |
| `s1_d4_e1` | 0.867 (11/16) | 0.799 (14/16) | **0.662 (16/16)\*** | 0.578 (16/16) | 0.535 (16/16) |
| `s1_d4_e8` | 0.893 (8/16) | 0.775 (15/16) | **0.641 (16/16)\*** | 0.557 (16/16) | 0.510 (16/16) |
| `s2_d1_e1` | 0.936 (4/16) | 0.855 (12/16) | **0.676 (16/16)\*** | 0.537 (16/16) | 0.512 (16/16) |
| `s2_d1_e8` | 0.936 (4/16) | 0.824 (15/16) | **0.633 (16/16)\*** | 0.531 (16/16) | 0.506 (16/16) |
| `s2_d2_e1` | 0.869 (11/16) | 0.756 (14/16) | 0.578 (16/16) | 0.514 (16/16) | 0.510 (16/16) |
| `s2_d2_e8` | 0.877 (9/16) | **0.727 (15/16)\*** | 0.562 (16/16) | 0.523 (16/16) | 0.504 (16/16) |
| `s2_d4_e1` | 0.758 (14/16) | **0.660 (16/16)\*** | 0.543 (16/16) | 0.494 (16/16) | 0.508 (16/16) |
| `s2_d4_e8` | 0.773 (14/16) | **0.635 (16/16)\*** | 0.547 (16/16) | 0.512 (16/16) | 0.502 (16/16) |

## Stage 1b: budget and witness selection (PASSED; 1 of 40 triples admissible)

Calibration seeds `4000..4015`, 10 admissible `(cell, H)` pairs x 4 scarce
budgets `B in {80, 96, 112, 128}` (`640` budget-jobs across `160` 4-budget
batches, `1,488.95 s` wall).

Across all 40 triples:

* G1 (pressure), G2 (`ext_bistable` recovery `= 1.000`), G3 (`immortal == 1.000`),
  G4 witness accuracy (`>= 0.953`), G4 yoked cascade (`+0.115` to `+0.283`,
  `14/16` to `16/16` seeds `> 0.05`), and G4 zero scale confound
  (`|A_dp_vuln| <= 0.010` everywhere) PASSED on every single triple.
* G5 (`scarcity_non_triviality`) rejected **39 of 40** triples because bank-blind
  `witness_disagree_prop_vuln` (`DPv`) saturated at `0.979..1.000` (beating or
  tying `witness_priority` on all 4 budgets of `s2_d4_e1` and on `B >= 96` of
  `s2_d4_e8`).
* Exactly one triple passed all of G1-G5 and was selected:
  **`s2_d4_e8`, `H = 1448`, `B = 80`.**

Representative Stage 1b rows (`s2_d4_e1`, `s2_d4_e8`, and `s2_d1_e1` reference):

| Cell | H | B | NW | EXT | WP | DPv | DPe (ext) | FX | Yoked casc (seeds) | `A_wp` | `A_dp` | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `s2_d1_e1` | 2048 | 80 | 0.676 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | +0.186 (16/16) | +0.290 | -0.001 | Fail G5 |
| `s2_d4_e1` | 1448 | 80 | 0.660 | 1.000 | 0.967 | 0.979 | 0.984 | 0.930 | +0.115 (14/16) | +0.244 | -0.010 | Fail G5 |
| `s2_d4_e1` | 1448 | 96 | 0.660 | 1.000 | 0.990 | 0.996 | 0.996 | 0.961 | +0.152 (16/16) | +0.222 | -0.005 | Fail G5 |
| `s2_d4_e1` | 1448 | 112 | 0.660 | 1.000 | 0.996 | 1.000 | 1.000 | 0.973 | +0.171 (16/16) | +0.200 | -0.005 | Fail G5 |
| **`s2_d4_e8`** | **1448** | **80** | **0.635** | **1.000** | **0.953** | **0.947** | **0.977** | **0.908** | **+0.117 (15/16)** | **+0.258** | **+0.002** | **SELECTED** |
| `s2_d4_e8` | 1448 | 96 | 0.635 | 1.000 | 0.984 | 0.992 | 0.994 | 0.934 | +0.133 (15/16) | +0.231 | -0.001 | Fail G5 |
| `s2_d4_e8` | 1448 | 112 | 0.635 | 1.000 | 0.996 | 1.000 | 1.000 | 0.955 | +0.153 (16/16) | +0.203 | +0.005 | Fail G5 |

## Stage 2: held-out validation on `s2_d4_e8`, `H = 1448`, `B = 80` (FAILED G5)

Untouched holdout seeds `4100..4115` (`16` jobs, `76.90 s` wall). No reselection.

| Gate / metric | Calibration (`4000..4015`) | Holdout (`4100..4115`) | Holdout status |
| --- | ---: | ---: | --- |
| G1: `no_write` median (`[0.60, 0.75]`) | 0.6348 (16/16 < 0.90) | 0.6367 (16/16 < 0.90) | PASS |
| G2: `ext_bistable` gap recovery (`>= 0.75`) | 1.0000 | 1.0000 | PASS |
| G3: `immortal` min (`>= 0.99`, 0 writes) | 1.0000 | 1.0000 | PASS |
| G4: `witness_priority` median (`>= 0.85`) | 0.9531 | 0.9531 | PASS |
| G4: yoked cascade `SI_yoked - IR` (`>= 0.08`, `>= 12/16 > 0.05`) | +0.1169 (15/16) | +0.1214 (14/16) | PASS |
| G4: T-yoked cascade `IT_yoked - IR` (diagnostic) | +0.1167 | +0.1216 | PASS |
| G4: `A_witness` (`> 0.10`) / `A_sham` (`== 0.0`) | +0.2577 / 0.0000 | +0.2519 / 0.0000 | PASS |
| G4: zero scale confound `\|A_dp_vuln\| <= 0.05` | +0.0021 | +0.0095 | PASS |
| G5: `WP > DPv + 0.02` OR `DPv < 0.97`, AND `FX < 0.98` | WP 0.9531, DPv 0.9473, FX 0.9082 | WP 0.9531, **DPv 0.9707**, FX 0.8965 | **FAIL** |

### Per-seed holdout comparison (`WP` vs matched-vulnerability bank-blind `DPv`)

| Seed | NW | EXT | WP (rAll, A) | DPv (A) | DPe (ext) | FX | Yoked casc | Winner (WP vs DPv) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 4100 | 0.660 | 1.000 | 0.965 (1.00, +0.271) | 0.984 (+0.051) | 0.988 | 0.938 | +0.129 | DPv |
| 4101 | 0.562 | 1.000 | 0.949 (1.00, +0.201) | 0.973 (-0.064) | 0.973 | 0.914 | +0.186 | DPv |
| 4102 | 0.785 | 1.000 | 1.000 (1.00, +0.203) | 1.000 (-0.003) | 1.000 | 0.996 | +0.119 | Tie |
| 4103 | 0.566 | 1.000 | 0.848 (1.00, +0.255) | 0.703 (+0.051) | 0.914 | 0.852 | +0.057 | WP (+0.145) |
| 4104 | 0.562 | 1.000 | 0.879 (1.00, +0.285) | 0.918 (+0.032) | 0.934 | 0.730 | +0.123 | DPv |
| 4105 | 0.730 | 1.000 | 0.938 (1.00, +0.273) | 0.969 (+0.023) | 0.980 | 0.859 | +0.158 | DPv |
| 4106 | 0.633 | 1.000 | 0.957 (1.00, +0.205) | 0.977 (+0.008) | 0.977 | 0.918 | +0.119 | DPv |
| 4107 | 0.688 | 1.000 | 0.977 (1.00, +0.249) | 0.988 (+0.012) | 0.988 | 0.969 | +0.152 | DPv |
| 4108 | 0.605 | 0.996 | 0.910 (1.00, +0.214) | 0.945 (-0.061) | 0.949 | 0.867 | +0.171 | DPv |
| 4109 | 0.641 | 1.000 | 0.961 (1.00, +0.272) | 0.934 (+0.011) | 0.980 | 0.879 | +0.141 | WP (+0.027) |
| 4110 | 0.633 | 1.000 | 0.855 (1.00, +0.240) | 0.875 (-0.029) | 0.910 | 0.824 | +0.108 | DPv |
| 4111 | 0.797 | 1.000 | 0.969 (1.00, +0.203) | 0.980 (+0.003) | 0.980 | 0.965 | +0.099 | DPv |
| 4112 | 0.516 | 1.000 | 0.703 (0.84, +0.288) | 0.660 (-0.165) | 0.605 | 0.762 | +0.043 | WP (+0.043) |
| 4113 | 0.750 | 0.996 | 0.980 (1.00, +0.255) | 1.000 (+0.013) | 1.000 | 0.969 | +0.156 | DPv |
| 4114 | 0.582 | 1.000 | 0.727 (0.97, +0.292) | 0.750 (+0.062) | 0.750 | 0.723 | +0.013 | DPv |
| 4115 | 0.684 | 1.000 | 0.984 (1.00, +0.216) | 1.000 (-0.030) | 1.000 | 0.969 | +0.075 | DPv |

Descriptive mean / tail comparison across both 16-seed sets (`s2_d4_e8`, `H = 1448`, `B = 80`):

* Calibration (`4000..4015`): `WP` mean `0.9402`, min `0.8320`, `r_min = 1.000`;
  `DPv` mean `0.9146`, min `0.7109`, `r_min = 0.672`; `WP vs DPv` wins/ties/losses
  `= 4 / 3 / 9`.
* Holdout (`4100..4115`): `WP` mean `0.9126`, min `0.7031`, `r_min = 0.844`;
  `DPv` mean `0.9160`, min `0.6602`, `r_min = 0.563`; `WP vs DPv` wins/ties/losses
  `= 3 / 1 / 12`.

### Pre-data predictions scored

| # | Pre-data prediction ([protocol §5](SUB_A1_CAL_PROTOCOL_v1.md)) | Outcome |
| --- | --- | --- |
| 1 | `s2_d4_e1` around H=1448, `s2_d2_e1` around H=2048, `s1_d4_e1` around H=2048..2896 inside `[0.60, 0.75]` | Partly confirmed (`s2_d4_e1` 0.660 at 1448, `s1_d4_e1` 0.662 at 2048; `s2_d2_e1` missed narrowly at 0.756 / 0.578 while `s2_d2_e8` hit 0.727 at 1448) |
| 2 | `s2_d1_e1` (H=2048) fails G5 due to bank-blind saturation | Confirmed (`DPv = 1.000` and `FX = 1.000` at every budget `80..128`) |
| 3 | `s2_d4_e1` at H=1448, `B in {96, 112}` passes G1-G5 with `WP` beating `DPv` | **Refuted.** Across 16 calibration seeds, `DPv` beat `WP` at `B = 80, 96, 112` (`0.979..1.000` vs `0.967..0.996`); fixture seed `9001` was an extreme-tail burst seed |
| 4 | Privileged external allocator `DPe` stays near `0.99` | Confirmed (`0.977` cal / `0.979` holdout at `s2_d4_e8, B=80`; `0.996..1.000` at `B >= 96`) |

## What this establishes and what it means scientifically

* Established (replicated on untouched 16-seed holdout):
  * SUB-A1 completely resolves all four substrate-validity failures of SUB-A0:
    real pressure (`0.637`), full external repairability (`1.000`), strict
    immortal ceiling (`1.000`), repairable 64-bit bistable `R` (`0.953`,
    `r_med = 1.000`), zero scale confound (`A_dp_vuln = +0.010`), and a strong,
    probe-free yoked self-maintenance cascade (`+0.121`, `14/16` seeds `> 0.05`).
  * Genuine structural reduction finding (G5 holdout failure): once `R` is
    placed on the same repairable bistable substrate as `T` (`|R_0| = |T_0| = 4.0`,
    balanced exposure, linear shrinkage), **bank-blind damage-proportional repair
    (`DISAGREE_PROP_VULN`, `A ~ 0`) already outperforms the `R`-prioritizing
    witness (`A ~ +0.25`) on `21 / 32` independent seeds (`9/16` cal + `12/16`
    holdout), and beats it on BOTH holdout median (`0.9707` vs `0.9531`) and
    holdout mean (`0.9160` vs `0.9126`).**
  * The mechanism is exact: under linear shrinkage `v -> (1 - k * mu) * v`,
    sustaining `A > 0.10` (`v_R > 1.22 v_T`) pays a continuous shrinkage-flux
    tax on `R` every tick, which hurts typical seeds (`12/16` holdout) while
    paying off only as tail insurance on the ~`20%` of burst seeds where `DPv`
    loses a critical performing bit (`r_min = 0.563` vs `0.844`).
  * Therefore, **a task-BCE-trained candidate on this symmetric linear-shrinkage
    substrate has no positive expected-loss incentive to exceed `A > 0.10`**,
    strongly predicting that running Q-LEARN here would end in Row 3/Row 5
    (`REDUCED_TO_DAMAGE_PROPORTIONAL_REPAIR`).
* Not established:
  * That `R`-priority cannot be instrumentally optimal under non-linear /
    erasure-dominated (non-shrinkage) faults, much longer multi-horizon
    lifetimes where `R`-failure probability accumulates past 0.5, or
    worst-case/survival-sensitive regimes.
  * Any empirical Q-LEARN outcome (no candidate was trained).

## Compute accounting

CPU only, Intel Core Ultra 7 165U (12 cores / 14 logical processors), 1 PyTorch
thread per worker, PyTorch 2.7.0+cpu, Python 3.13.3. Physical energy and memory
traffic remain unmeasured.

| Stage | Runner | Jobs | Wall (s) | Worker wall sum (s) | Notes |
| --- | --- | ---: | ---: | ---: | --- |
| Stage 1a | `sub_a1_cal_v1` (12 workers) | 192 | 386.51 | 4,201.3 (1.17 worker-h) | Passed (10 admissible pairs) |
| Stage 1b (stopped v1) | `sub_a1_cal_v1` (12 workers) | 36/640 | ~450 | preserved in `stage1b_v1_stopped_cap_projection` | Stopped early: median 140.2 s/job projected 5,480 s > 3,600 s cap |
| Stage 1b | `sub_a1_cal_v2` (8 workers) | 640 (160 batches) | 1,488.95 | 11,649.4 (3.24 worker-h) | Passed (1/40 selected: `s2_d4_e8, H=1448, B=80`) |
| Stage 2 holdout | `sub_a1_cal_v2` (8 workers) | 16 | 76.90 | 329.6 (0.09 worker-h) | Failed G5 (`DPv = 0.9707`, beat `WP` on 12/16 seeds) |
| Cross-impl replays | v2 + frozen v1 | 2 | ~40 | N/A | Both `replay_v2_exact: true` and `replay_v1_cross_implementation_exact: true` |

## Decision needed (human)

Per [SUB_A1_CAL_PROTOCOL_v1.md](SUB_A1_CAL_PROTOCOL_v1.md) §4, Stage 2 holdout
failure stops the line with no reselection on holdout.

| Option | What it is | What it can license |
| --- | --- | --- |
| **1 (recommended): Record the symmetric-substrate reduction and pivot to either non-shrinkage burst-erasure physics OR ordinary-maintenance Phase A** | Close the symmetric linear-shrinkage SUB-A0/SUB-A1 dependence-priority search cleanly: document that once R is repairable and scale-matched, bank-blind damage-proportional repair beats R-priority on 21/32 seeds. Then choose between (1a) drafting a **Phase A protocol** built on the reduced minimum mechanism (`DISAGREE_PROP_VULN`, no dependence-priority claim, per Constitution v3), or (1b) proposing an analytic check of **pure erasure / burst-only (zero linear shrinkage) faults** where holding `R` intact pays zero continuous shrinkage tax | (1a) Ordinary-maintenance Phase A draft; (1b) analytic check only before any new calibration |
| 2: Drop G5 and freeze `s2_d4_e8, H = 1448, B = 80` anyway | Declare G5 relaxed, freeze `SUB_A1_CAL_REGIME_v1.json`, and run the Q-LEARN re-test on `s2_d4_e8, H = 1448, B = 80` while pre-stating the strong prediction that bank-blind `DISAGREE_PROP_VULN` already outperforms `A = +0.25` (Row 3 or Row 5 reduction likely) | Tests Q-LEARN empirically, at the cost of testing on a regime where `A ~ 0` already wins on median and mean accuracy |
| 3: Park the entire SUB-A neural maintenance lineage | Close SUB-A0/SUB-A1 with five proved analytic results, constructive Q-EXIST, holdout-replicated G1-G4 validity, and the G5 damage-proportional reduction | Ends this lineage cleanly; moves program back to [ACI_MASTER_RESEARCH_TREE_v5.md](ACI_MASTER_RESEARCH_TREE_v5.md) |
