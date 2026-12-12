# Phase 10 Confirmatory Results v1 (Superseded by `v1.1` Following Independent Code Review): Constitutive Spatial Adaptive Autopoiesis (`autopoietic_aco_v1`)

> **Review Audit Notice (`2026-12-11`):** An independent pre-commit code review identified three issues in `autopoietic_aco_v1`: (1) `blind_random_walk` coupled its heading to `theta_food` at `2.15x` food speed, (2) four parameter descriptions in `AUTOPOIETIC_ACO_PROTOCOL_v1.md` differed slightly from the frozen code, and (3) the binomial p-value for `>= 26/32` was stated as `1.2e-4` instead of exact `2.68e-4`. In accordance with our append-only scientific integrity rules, `autopoietic_aco_v1` and [AUTOPOIETIC_ACO_FREEZE_v1.json](./AUTOPOIETIC_ACO_FREEZE_v1.json) are preserved unmodified here for audit traceability; the **authoritative certified Phase 10 result** is the remediated successor **[AUTOPOIETIC_ACO_RESULTS_v1_1.md](./AUTOPOIETIC_ACO_RESULTS_v1_1.md)** (`autopoietic_aco_v1_1`, fresh untouched seeds `19300..19331`, `29/32`, `32/32` on 11/12 criteria including unbiased run-and-tumble `blind_random_walk`, `48/48` `0.00e+00` exact replays).

Date: `2026-12-11`. Protocol: [AUTOPOIETIC_ACO_PROTOCOL_v1.md](./AUTOPOIETIC_ACO_PROTOCOL_v1.md). Gap Analysis: [AUTOPOIESIS_GAP_ANALYSIS_v1.md](./AUTOPOIESIS_GAP_ANALYSIS_v1.md). Freeze Manifest: [AUTOPOIETIC_ACO_FREEZE_v1.json](./AUTOPOIETIC_ACO_FREEZE_v1.json). Raw Confirmatory Artifacts: [autopoietic_aco_results_v1/confirmatory/](./autopoietic_aco_results_v1/confirmatory/).

## 1. Frozen Verdict

**`POSITIVE_PHASE10_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_ACQUIRED`**

- **Engineering Calibration (`19000..19007`, `N = 8`):** **`8 / 8` (`100.0%`)** passing all-12 criteria jointly ($p = 3.91 \times 10^{-3}$).
- **Untouched Confirmatory Suite (`19100..19131`, `N = 32`):** **`29 / 32` (`90.6%`)** passing all-12 conjoined criteria (**$p = 1.28 \times 10^{-6}$** vs `0.50`, pre-registered bar `>= 26/32`), with **`32 / 32` (`100%`) on 10 of 12 criteria** (`31/32` on `c09`, `30/32` on `c11`).
- **Independent Exact Replay Audit (`audit_replay.json`, seeds `19100, 19107, 19115, 19131`):** **`48 / 48` exact matches (`max_abs_err = 0.00e+00`)**.
- **Static & Numerical Invariants (`pytest autopoietic_aco_v1/test_autopoietic_aco_v1.py`, `5/5` PASS):**
  - Zero `nn.Module`, zero `.backward()`, zero `torch.optim`, zero `Q0/Q1`, zero global coordinate calls inside `step_pde` (AST-verified).
  - Closed-box stoichiometric mass conservation ($S + C + M + V + H + W$): drift `< 1e-10` (measured `5.68e-14`).
  - Spatial translation invariance on the $32 \times 32$ periodic torus: exact `0.00e+00`.
  - Abiotic vacuum stillness ($0 \to 0$): exact `0.00e+00`.
- **Standing Honesty & Ethics Flags:** `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_biochemistry_synthesized = False` (`AP-6`), `c7_phenomenal_claim_made = False` (`C7`).

## 2. Summary of Confirmatory Outcomes (`N = 32`, Untouched Seeds `19100..19131`)

### A. Constitutive Closure, Adaptive Motility, and All Seven Rival Ablations

| Experimental Arm | Role / Gap Tested | Median Final Core `C_tot` | Median Final Membrane `M_tot` | Pass Count (`N = 32`) |
| --- | --- | --- | --- | --- |
| **`adaptive_full`** | **Intact constitutive adaptive autopoietic protocell** (`AP-1..AP-5`) | **`178.34`** (min `96.82`, max `245.62`) | **`70.68`** | **`32 / 32`** (`c01..c04`) |
| `no_membrane_synth` | $B \to R$ ablation (proves self-produced boundary necessary for metabolism) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c05`) |
| `no_catalyst_regen` | $R \to B$ ablation (proves internal metabolism necessary for boundary) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c06`) |
| `starvation_control` | Conserved precursor shutoff (`AP-3` thermodynamic turnover) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c07`) |
| `non_motile_passive` | Passive static autopoiesis (`AP-4` chemotactic agency necessity) | **`0.0107`** | **`3.2432`** | **`32 / 32`** (`c08`) |
| `blind_random_walk` | Non-chemotactic locomotion control | **`0.0000`** | **`0.0338`** | **`32 / 32`** (`c08`) |
| `no_valence_v` | Internal allostatic breach/toxin stress signal $V$ ablation | **`0.0000`** | **`0.0000`** | **`31 / 32`** (`c09`) |
| `no_memory_h` | Internal chemical memory $H$ ablation (Wave-1 priming -> Wave-2 defense) | **`0.0000`** | **`0.0000`** | **`32 / 32`** (`c10`) |

### B. Spatial Topology, Chemotactic Translation, Wound Healing, and Direct Interventions (`I12` & `I13`)

| Quantitative Metric | Confirmatory Median (`N = 32`) | Range (`Min .. Max`) | Pass Rate |
| --- | --- | --- | --- |
| Membrane angular completeness (`12` sectors) | **`1.0000`** (`12/12` sectors) | `1.00 .. 1.00` | **`32 / 32`** |
| Membrane ring-to-interior/exterior contrast | **`12.91x`** | `>= 2.0x` | **`32 / 32`** |
| Catalyst interior confinement ratio (`C_core / C_ext`) | **`323,054x`** | `>= 50x` | **`32 / 32`** |
| Transmembrane oxidant exclusion (`T_in` vs `T_out`) | **`0.0129`** vs **`0.4247`** (`32.9x` exclusion) | `T_in < 0.25 T_out` | **`32 / 32`** |
| Self-bounded torus body migration (`disp`, target drift `13.0 px`) | **`12.85 px`** | `11.68 .. 14.55 px` | **`32 / 32`** |
| **`155°` physical membrane wound healing (`intact_V` vs `no_V`)** | **`C = 77.35, comp = 1.00`** vs **`C = 0.00, comp = 0.00`** | `cut_comp <= 0.75` | **`30 / 32`** (`c11`) |
| **`I12` direct internal $V$ injection in calm unwounded twin (`dM`)** | **`+2.0612`** | `+1.298 .. +2.458` | **`32 / 32`** (`c12`) |
| **`I13` aligned endogenous $H$ transplant (`C_trans - C_naive`)** | **`+23.58`** | `+9.64 .. +37.15` | **`32 / 32`** (`c12`) |

## 3. Honest Audit of the 3 Non-Passing Confirmatory Seeds

Every non-passing seed is logged verbatim without post-hoc threshold adjustment:
1. **Seed `19105` (`c11` only):** `wound_intact_V` healed robustly (`C = 56.7, comp = 1.00`), outperforming `wound_noV` by `+27.0` core mass (`29.7`), but passive baseline lipid assembly also resealed `wound_noV`'s arc (`comp = 1.00`, missing the `>= 0.25` completeness margin). Passed `11/12` criteria.
2. **Seed `19114` (`c09` only):** `adaptive_full` finished strong (`C > 150`), while `no_valence_v` retained a small surviving remnant (`C = 11.84` vs threshold `< 1.0`). Passed `11/12` criteria.
3. **Seed `19130` (`c11` only):** `wound_intact_V` healed to `C = 86.4, comp = 1.00`, outperforming `wound_noV` by `+49.8` core mass (`36.6`), while `wound_noV` recovered to `comp = 0.92` (`delta_comp = 0.08 < 0.25`). Passed `11/12` criteria.

Notably, **`adaptive_full` itself survived with complete `12/12` membrane closure, `>= 11.68 px` chemotactic migration, and positive `I12`/`I13` causal interventions on `32 / 32` (`100%`) of untouched confirmatory seeds.**

## 4. Autopoiesis Gaps Closed vs. Honest Remaining Boundary

- **Closed computationally (`AP-1`–`AP-5`):** Self-produced spatial topological membrane with dual reciprocal closure ($B \leftrightarrow R$), homogeneous translation-invariant local PDEs with zero `Q0/Q1`/`nn.Module`/`.backward()`/external labels, stoichiometric mass conservation & continuous turnover, localized $155^\circ$ physical wound healing, self-bounded chemotactic sensorimotor agency across periodic space, and direct internal interventions `I12` and `I13`.
- **Honest Non-Simulated Boundaries Preserved:**
  - **`AP-6` (`physical_biochemistry_synthesized = False`):** This is certified *computational constitutive adaptive autopoiesis* (Bourgine–Stewart / Di Paolo / McMullin sense), not literal wet-chemistry carbon/lipid molecular synthesis.
  - **`C7` (`c7_phenomenal_claim_made = False`):** Zero phenomenal consciousness or subjective experience claim is made.
