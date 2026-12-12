# Phase 10 Confirmatory Results v1.1 (Review-Remediated): Constitutive Spatial Adaptive Autopoiesis (`autopoietic_aco_v1_1`)

Date: `2026-12-11`. Protocol: [AUTOPOIETIC_ACO_PROTOCOL_v1_1.md](./AUTOPOIETIC_ACO_PROTOCOL_v1_1.md). Gap Analysis: [AUTOPOIESIS_GAP_ANALYSIS_v1.md](./AUTOPOIESIS_GAP_ANALYSIS_v1.md). Freeze Manifest: [AUTOPOIETIC_ACO_FREEZE_v1_1.json](./AUTOPOIETIC_ACO_FREEZE_v1_1.json). Raw Confirmatory Artifacts: [autopoietic_aco_results_v1_1/confirmatory/](./autopoietic_aco_results_v1_1/confirmatory/). Pre-review `v1` archive preserved unmodified: [AUTOPOIETIC_ACO_RESULTS_v1.md](./AUTOPOIETIC_ACO_RESULTS_v1.md), [AUTOPOIETIC_ACO_FREEZE_v1.json](./AUTOPOIETIC_ACO_FREEZE_v1.json).

## 1. Frozen Verdict & Pre-Commit Review Remediation

**`POSITIVE_PHASE10_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_ACQUIRED`**

Following an independent pre-commit code review of `autopoietic_aco_v1`, `autopoietic_aco_v1_1` was frozen on strictly disjoint seeds (`19200..19207` engineering, `19300..19331` untouched confirmatory) after remediating all three review findings:
1. Replaced the `theta_food`-coupled ballistic control with a **100% unbiased, `theta_food`-independent, food-speed-matched (`0.16` vs drift `0.13`) time-varying run-and-tumble `blind_random_walk`** (re-sampling a uniform heading every `100` steps from an independent RNG stream, verified statically and statistically by `pytest`).
2. Aligned [AUTOPOIETIC_ACO_PROTOCOL_v1_1.md](./AUTOPOIETIC_ACO_PROTOCOL_v1_1.md) verbatim with `chemistry.py` and `runner.py` (`D_T` coeff `30.0`, `5x5` disk stencil `_K25` iterated `6` times, Wave 2 `820 <= t < 1180, ts = 2.65`, Gaussian noise `sigma_S = 0.014, sigma_T = 0.012`).
3. Corrected the exact one-sided binomial threshold equivalence for `>= 26 / 32` vs `0.50` to **`p <= 2.68e-4`** (`1,149,017 / 2^32 = 2.6753e-4`, unit-tested in `pytest`).

**Headline Confirmatory Metrics:**
- **Engineering Calibration (`19200..19207`, `N = 8`):** **`6 / 8` (`75.0%`)** all-12 (`8 / 8` on 11 of 12 criteria, `ENGINEERING_PASS`).
- **Untouched Confirmatory Suite (`19300..19331`, `N = 32`):** **`29 / 32` (`90.6%`)** passing all-12 conjoined criteria (**$p = 1.28 \times 10^{-6}$** vs `0.50`, clearing `>= 26 / 32`, `p <= 2.68e-4`), with **`32 / 32` (`100%`) on 11 of 12 criteria** (`29/32` on `c11`).
- **Independent Exact Replay Audit (`audit_replay.json`, seeds `19300, 19307, 19315, 19331`):** **`48 / 48` exact matches (`max_abs_err = 0.00e+00`)**.
- **Static & Numerical Invariants (`pytest autopoietic_aco_v1_1/test_autopoietic_aco_v1_1.py`, `6/6` PASS):**
  - Zero `nn.Module`, zero `.backward()`, zero `torch.optim`, zero `Q0/Q1`, zero global coordinate calls inside `step_pde` (AST-verified).
  - Closed-box stoichiometric mass conservation ($S + C + M + V + H + W$): drift `< 1e-10`.
  - Spatial translation invariance on the $32 \times 32$ periodic torus: exact `< 1e-12` (`0.00e+00`).
  - Abiotic vacuum stillness ($0 \to 0$): exact `0.00e+00`.
  - Unbiased run-and-tumble `blind_random_walk` independent of `theta_food`: AST + 64-seed isotropy verified.
- **Standing Honesty & Ethics Flags:** `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_biochemistry_synthesized = False` (`AP-6`), `c7_phenomenal_claim_made = False` (`C7`).

## 2. Summary of Confirmatory Outcomes (`N = 32`, Fresh Untouched Seeds `19300..19331`)

### A. Constitutive Closure, Adaptive Motility, and All Seven Rival Ablations

| Experimental Arm | Role / Gap Tested | Median Final Core `C_tot` | Median Final Membrane `M_tot` | Pass Count (`N = 32`) |
| --- | --- | --- | --- | --- |
| **`adaptive_full`** | **Intact constitutive adaptive autopoietic protocell** (`AP-1..AP-5`) | **`165.05`** (min `85.18`, max `235.46`) | **`70.24`** | **`32 / 32`** (`c01..c04`) |
| `no_membrane_synth` | $B \to R$ ablation (proves self-produced boundary necessary for metabolism) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c05`) |
| `no_catalyst_regen` | $R \to B$ ablation (proves internal metabolism necessary for boundary) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c06`) |
| `starvation_control` | Conserved precursor shutoff (`AP-3` thermodynamic turnover) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c07`) |
| `non_motile_passive` | Passive static autopoiesis (`AP-4` chemotactic agency necessity) | **`0.0068`** | **`3.2294`** | **`32 / 32`** (`c08`) |
| `blind_random_walk` | **Unbiased run-and-tumble** (`speed = 0.16`, zero `theta_food` coupling) | **`0.0000`** (max `0.0000`) | **`0.0555`** | **`32 / 32`** (`c08`) |
| `no_valence_v` | Internal allostatic breach/toxin stress signal $V$ ablation | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c09`) |
| `no_memory_h` | Internal chemical memory $H$ ablation (Wave-1 priming -> Wave-2 defense) | **`0.0000`** (`17/32` collapse; beaten by `+56.68..+235.46`, med `+145.73`) | **`0.2685`** | **`32 / 32`** (`c10`) |

### B. Spatial Topology, Chemotactic Translation, Wound Healing, and Direct Interventions (`I12` & `I13`)

| Quantitative Metric | Confirmatory Median (`N = 32`) | Range (`Min .. Max`) | Pass Rate |
| --- | --- | --- | --- |
| Membrane angular completeness (`12` sectors) | **`1.0000`** (`12/12` sectors) | `1.00 .. 1.00` | **`32 / 32`** |
| Membrane ring-to-interior/exterior contrast | **`10.28x`** | `>= 2.0x` | **`32 / 32`** |
| Catalyst interior confinement ratio (`C_core / C_ext`) | **`353,146x`** | `>= 50x` | **`32 / 32`** |
| Transmembrane oxidant exclusion (`T_in` vs `T_out`) | **`0.0116`** vs **`0.4249`** (`36.6x` exclusion) | `T_in < 0.25 T_out` | **`32 / 32`** |
| Self-bounded torus body migration (`disp`, target drift `13.0 px`) | **`12.96 px`** | `11.64 .. 14.58 px` | **`32 / 32`** |
| **`155°` physical membrane wound healing (`intact_V` vs `no_V`)** | **`C = 77.87, comp = 1.00`** vs **`C = 0.00, comp = 0.00`** | `cut_comp <= 0.75` | **`29 / 32`** (`c11`) |
| **`I12` direct internal $V$ injection in calm unwounded twin (`dM`)** | **`+1.9038`** | `+0.948 .. +2.815` | **`32 / 32`** (`c12`) |
| **`I13` aligned endogenous $H$ transplant (`C_trans - C_naive`)** | **`+22.30`** | `+2.83 .. +41.03` | **`32 / 32`** (`c12`) |

## 3. Honest Audit of the 3 Non-Passing Confirmatory Seeds

Every non-passing seed is logged verbatim without post-hoc threshold adjustment:
1. **Seed `19316` (`c11` only):** `wound_intact_V` healed robustly (`C = 86.3, comp = 1.00`), beating `wound_noV` by `+45.0` core mass (`41.3`), while passive baseline lipid synthesis also closed `wound_noV`'s arc (`comp = 1.00`, missing the `>= 0.25` completeness margin). Passed `11/12` criteria.
2. **Seed `19320` (`c11` only):** `wound_intact_V` survived strongly (`C = 52.7` vs `wound_noV = 0.0`), recovering `10/12` sectors (`comp = 0.83`, just short of the `>= 0.90` `11/12` bar). Passed `11/12` criteria.
3. **Seed `19322` (`c11` only):** `wound_intact_V` healed to `C = 88.0, comp = 1.00`, beating `wound_noV` by `+51.7` core mass (`36.3`), while `wound_noV` recovered `comp = 1.00`. Passed `11/12` criteria.

Notably, **`adaptive_full` achieved `32 / 32` (`100%`) survival, topological enclosure, chemotactic migration, all 7 rival-ablation victories (including unbiased run-and-tumble `blind_random_walk = 0.0000` on `32/32`), and both direct causal interventions (`I12` and `I13`).**

## 4. Autopoiesis Gaps Closed vs. Honest Remaining Boundaries

- **Closed computationally (`AP-1`–`AP-5`):** Self-produced spatial topological membrane with dual reciprocal closure ($B \leftrightarrow R$), homogeneous translation-invariant local PDEs with zero `Q0/Q1`/`nn.Module`/`.backward()`/external labels, stoichiometric mass conservation & continuous turnover, localized $155^\circ$ physical wound healing, self-bounded chemotactic sensorimotor agency across periodic space, and direct internal interventions `I12` and `I13`.
- **Honest Non-Simulated Boundaries Preserved:**
  - **`AP-6` (`physical_biochemistry_synthesized = False`):** Certified *computational constitutive adaptive autopoiesis*, not wet-chemistry carbon/lipid molecular self-fabrication.
  - **`C7` (`c7_phenomenal_claim_made = False`):** Zero phenomenal consciousness or subjective experience claim is made.
