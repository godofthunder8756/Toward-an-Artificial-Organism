# Phase 10 v3.1 4/4-Gate Certification & Audit Reconciliation Dossier (`PHASE10_V3_1_CERTIFICATION_DOSSIER_v1`)

Date: `2026-12-12`.
Prospective Pre-Execution Freeze Commit: **`e837134d`** ([AUTOPOIETIC_ACO_V3_1_FREEZE_v1.json](./AUTOPOIETIC_ACO_V3_1_FREEZE_v1.json), [AUTOPOIETIC_ACO_V3_1_PROTOCOL_v1.md](./AUTOPOIETIC_ACO_V3_1_PROTOCOL_v1.md), [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md)).
Standalone Package & Clean-Room Reference Solver: [autopoietic_aco_v3_1/](./autopoietic_aco_v3_1/) (`11` complete standalone transitive SHA-256 hashes; zero legacy imports).
Untouched Confirmatory Results (`22100..22131`) & Disjoint-Seed (`22100..22103`) Audit Battery: [autopoietic_aco_results_v3_1/confirmatory/](./autopoietic_aco_results_v3_1/confirmatory/).

---

## 1. Executive 4-Gate Certification Verdict (`CG-0` CLOSED)

**Unified 4-Gate Protocol Verdict: `POSITIVE_PHASE10_V3_1_CONSTITUTIVE_ADAPTIVE_AUTOPOIESIS_CERTIFIED` — ALL `4 / 4` PRE-REGISTERED GATES PASSED ON UNTOUCHED PROSPECTIVELY FROZEN SEEDS (`22100..22131`, Commit `e837134d`):**

| Gate | Requirement ([AUTOPOIETIC_ACO_V3_1_PROTOCOL_v1.md](./AUTOPOIETIC_ACO_V3_1_PROTOCOL_v1.md)) | Observed Result | Status |
| --- | --- | --- | --- |
| **Gate 1** | Confirmatory `n_pass_all >= 26 / 32` across all 10 criteria incl. `36/36` time-resolved checkpoints | **`32 / 32` (`100.0%`, exact one-sided binomial $p = 2.33 \times 10^{-10}$ vs `0.50`; `1,152 / 1,152` checkpoints sealed)** | **PASS** |
| **Gate 2** | Zero-import `independent_raw_eval.py`: `exact_match_with_summary = True`, `mismatches = []` | **`exact_match_with_summary = True`, `mismatches = []`** | **PASS** |
| **Gate 3** | Deterministic same-implementation replays (`22100, 22107, 22115, 22131`): `28 / 28`, `0.00e+00` | **`28 / 28`, `max_abs_err = 0.00e+00`, `checks_exact_match = True`** | **PASS** |
| **Gate 4** | Clean-room pure-NumPy reference solver (zero `torch`) `< 1e-10` across all 5 calm arms + 600-step dynamic storm arm | **`max_abs_diff = 2.132e-14` (`<= 4.44e-16` calm, `2.13e-14` 600-step dynamic; `agrees_within_1e_10 = True`)** | **PASS** |

---

## 2. Reconciled Finding-by-Finding Ledger (`P10-01`–`P10-10`, Strictly Disjoint Seeds `22100..22103`)

| ID | Disposition | Exact Audited Outcome (`autopoietic_aco_results_v3_1/confirmatory/`) |
| --- | --- | --- |
| **`P10-01`** | **`RETAINED`** | 4-connected BFS flood-fill passes closed ring (`1.0`) and rejects all 3 disconnected/open negatives (`0.0` vs legacy angular `1.0`). Confirmatory (`22100..22131`): **`32 / 32` (`100.0%`) continuously sealed across ALL `36 / 36` checkpoints every 50 steps (`t = 50..1800`)** (`med_min_cp_e25 = 0.7683`, `med_max_cp_ext25 = 0.000054`, `med_encl = 0.8697`, `med_T_in = 0.0103` vs `T_out = 0.7374`). |
| **`P10-02`** | **`RETAINED`** | ZERO `bath_open` in bulk, ZERO bulk `C`-scavenging (`c_scav_k = 0.0`). Calm `intact = 21.0836 (encl = 1.0, T_in = 0.00194)` vs **`0.0000`** on `no_membrane_synth`, **`permeable_membrane`**, `no_catalyst_regen`, and `starvation`; replicated **`32 / 32`** in dynamic confirmatory (`intact = 47.7415` vs `0.0000` on all ablations) and `<= 4.44e-16` in clean-room pure NumPy. |
| **`P10-03`** | **Maintenance: `RETAINED` / Noise-soup genesis: `REFUTED`** | Confirmatory: **`32 / 32` `< 1%`** initial material retained (`med C_init = 0.000000`, `med M_init = 0.000179` = **`99.9821%` replaced**). Calm 2,400-step lineage trajectory reaches `M_init = 0.0257%` uninterrupted across all 48 50-step checks (`min_encl = 0.7747`, final `encl = 1.0`). Origins (`22100..22103`): `incomplete_240deg_membrane` self-seals (`21.93, encl = 1.0`); `catalyst_only` closes into a smaller vesicle (`11.51, encl = 1.0`, below `>= 15.0` full-size bar -> `self_assembled = False`); `randomized_patches` (`0 / 4`, median `C = 0.0`) & `uniform_seeded` (`0.0`) dissolve. |
| **`P10-04`** | **`NARROWED`** | Common-state cloned wounds (`22100..22103`, `N=4`): calm `90°/135°/170°` reseal `4/4` on all arms (`intact_V` `2–3×` faster, `6.3–11.6×` lower peak `T_in`, with slightly lower calm `post_C` at `135°/170°` under higher `S` spend). Direct wound-site `T = 2.40` bolus: `intact_V` survives & reseals **`4/4` (`120°`, `post_C = 9.26, encl = 0.9995`)** and **`3/4` (`150°`, `7.42, 0.9924`)**, while **`selective_V_to_M_lesion` and `full_V_lesion` both die `0/4` (`0.0007..0.0019`)** (`unwounded` unaffected because the distant 120-step wall surge does not reach center). |
| **`P10-05`** | **`I12`: `RETAINED` / `I13`: `NARROWED`** | `I12`: `conserved_S_to_V` (`+0.3587`) matches `V_injected` (`+0.3631`) vs equal-mass `S` (`+0.0389`), inert `W` (`-0.0006`), scrambled `V` (`0.0`). `I13` (synthetic coat `8.1` vs natural `t=550` donor `0.8221`, `consolidate_h = False`, `W2 = 16.0`): `aligned_west_H` & `conserved_S_to_H` stay sealed (`19.61, encl = 1.0, T_in = 0.0019`) vs breach (`encl = 0.0, T_in = 1.53`) on `sham`, `S`, `W`, `opposite_east_H`, and `uniform_ring_H_matched_mass`. |
| **`P10-06`** | **Inducible defense: `NARROWED` / Spatial exclusivity: `REFUTED`** | Under lethal `W2 = 16.0`, `no_H_lesion` collapses (`0.0387, encl = 0.0`) and `constitutive` degrades (`12.65, 0.850`), while `spatial_H` survives (`19.29, 1.0`). Budget-matched `scalar_leaky_stress_accumulator` (`18.92`), `spatially_homogeneous_H` (`18.18`), `fast_inducible` (`19.10`), and `threshold_hormesis` (`18.38`) also survive and `W->W` matches `W->E` (`19.29` vs `19.35`). Reduction retained honestly. |
| **`P10-07`** | **`RETAINED` (precursor-paid cohesive motility) / `NARROWED` (externally specified PDE; no thermodynamic closure)** | Disjoint `N=4` varied-angle comparison (`22100..22103`): **`precursor_paid_cortex_chemotaxis`** (`C = 64.17, disp = 11.385, encl_tau25 = 0.8421, encl_tau30 = 0.8727, ext = 1.9e-5, 0.0/28 breaches at BOTH tau=0.25 & tau=0.30, S_paid = 38.51`), `zero_cost` (`64.91, 0.0/28`), and **`high_cost_5x`** (`60.35, 188.58 S paid, encl_tau30 = 0.8779, 0.0/28 breaches`) decisively beat **`simpler_local_gradient_paid` (`0.0, 22.0/28 breaches`)**, `unbiased_rw` (`0.0`), and `non_motile` (`5.53, encl = 0.0`). `thermodynamic_closure_claimed = False`. |
| **`P10-08`** | **`NARROWED`** | Single frozen organism on disjoint `22100..22103` (`N=4`, zero retuning): passes `4/4` on **`5 / 7` complete families** (`F1` `0.888`, `F2` `0.895`, `F4` `0.885`, `F5` `0.876`, `F6` `0.866`) + partial `F3` (`F3a` 80-off `4/4` `0.928`; `F3b` 150-off `0/4`; `F3c` 260-off `0/4`) + partial `F7` (`F7a` clean `4/4` `0.869`; **`F7c` unprimed `1.85` surge `4/4` `0.885`**; `F7b` primed `W1+W2` `e25 = 0.834, e30 = 0.0`, `0/4`) = **`8 / 11` regimes (`32 / 44` viable trials)**. |
| **`P10-09`** | **`RETAINED`** | `dt` (`0.06/0.03/0.015`: `0.024%` in `C`, `0.037%` in `M`, `encl = 1.0`); `N` (`32/40/60`: non-monotonic `C_phys = 24.79/21.31/25.57` [`16.7%` vs `N=60`, `+20.0%` vs `N=40`], `encl = 1.0`, `T_in` `2.21×` to `0.00429`); `L` (`32/40/56`: identical `21.3079`); stencils (`C = 21.28..21.31`, `M = 26.29..29.79`, `encl = 1.0`); `min = 0.0`; open balance `2.0e-11..2.7e-11`; `3,000`-step turnover (`M_init = 0.0034%`, `encl = 1.0`). |
| **`P10-10`** | **`RETAINED`** | Prospective Commit `e837134d` (`11` standalone hashes), `28/28` `0.00e+00` replays, zero-import raw evaluator (`exact_match = True`, all `4/4` gates), disjoint confirmatory audit seeds `22100..22103`, and clean-room pure-NumPy parity **`max_abs_diff = 2.132e-14 < 1e-10`** across all 6 arms (5 calm + 600-step dynamic storm). Deterministic replay remains distinct from external independent replication. |

---

## 3. Standing Honesty Boundaries Preserved

`bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_biochemistry_synthesized = False`, `physical_hardware_fabricated = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`. This certified computational autopoiesis baseline (`CG-0` closed) provides the unblemished foundation for Phase 11A/B (`CG-1`–`CG-7`).
