# Phase 10 Pre-Registered Protocol: Constitutive Spatial Adaptive Autopoiesis (`autopoietic_aco_v1`)

Date: `2026-12-11`. Governance: [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md), [PRECAUTIONARY_ETHICS_CHARTER_v2.md](./PRECAUTIONARY_ETHICS_CHARTER_v2.md), [AUTOPOIESIS_GAP_ANALYSIS_v1.md](./AUTOPOIESIS_GAP_ANALYSIS_v1.md).

## 1. Scientific Objective & Autopoiesis Gaps Closed

`autopoietic_aco_v1` directly closes Gaps **`AP-1` through `AP-5`** identified in [AUTOPOIESIS_GAP_ANALYSIS_v1.md](./AUTOPOIESIS_GAP_ANALYSIS_v1.md) inside a **single 100% homogeneous, translation-invariant, mass-conserving 2D spatial reaction-diffusion medium** ($\Omega = \{0, \dots, 31\}^2$ periodic torus, `1,024` spatial sites, `float64` finite-volume solver):

- **Zero `Q0/Q1` matrices, zero `nn.Module` neural networks, zero `.backward()`, zero `torch.optim`, zero supervised target labels, and zero global centroid/coordinate references inside the dynamics (`step_pde`)** — verified statically and numerically by `pytest`.
- **Six physical fields + local elastic-cortex polarization (`S, T, C, M, V, H, W, px, py`):**
  1. $S(x,y,t)$: conserved environmental precursor / nutrient substrate.
  2. $T(x,y,t)$: ambient hydrolytic/oxidative external solvent (`T_amb = 0.42`) plus localized approaching lytic toxin waves.
  3. $C(x,y,t)$: interior cooperative autocatalytic enzyme/metabolite core (Hill-3 kinetics with exact `0 -> 0` abiotic vacuum stillness; rapidly destroyed if exposed to ambient $T$ without a membrane).
  4. $M(x,y,t)$: self-produced amphiphilic membrane lipid synthesized strictly at the $C$ rim from conserved $S$; physically confines $C, V, H$ (`D_C = 0.58 exp(-10.5 M)`) and excludes $T$ (`D_T = 0.50 exp(-(8.0 + 28(H+H_nbr))M)`).
  5. $V(x,y,t)$: internal allostatic breach/toxin stress signal synthesized from $S$ when infiltrating $T$ breaches the interior (`T > 0.095`) or attacks $M$ (`T > 0.54`); locally up-regulates emergency membrane lipid repair.
  6. $H(x,y,t)$: durable internal chemical memory consolidated stoichiometrically from $V$ (`V -> H`); provides adaptive toxin-wave barrier hardening (`m_lys_shield`) and sharpened early chemotactic avoidance.
  7. $W(x,y,t)$: conserved decay waste returned by continuous turnover of $C, M, V, H$.
  8. $(p_x, p_y)$: strictly local $3 \times 3$ elastic-cortex polarization field driven at membrane pixels by $\nabla S$ and $-\nabla T_{\text{exc}}$ and equilibrated locally inside the connected cell body (zero radial tearing, zero global coordinates).

## 2. Per-Seed Stochastic World & Eight-Arm Design

Each seed $s$ draws:
- Uniform random initial spawn location $(x_0, y_0) \in [0, 32)^2$ on the periodic torus;
- Uniform random nutrient-patch migration direction $\theta_{\text{food}} \in [0, 2\pi)$ drifting `13.0` grid units across the torus over `1,500` steps (`DT = 0.08`), crossing periodic boundaries seamlessly;
- Mild Priming Toxin Wave 1 (`t = 200..430`, `ts = 0.85`) and Severe Lytic Toxin Wave 2 (`t = 820..1200`, `ts = 2.75`) flanking the moving nutrient corridor with seed-jittered spatial offsets and bounded spatio-temporal environmental noise (`sigma = 0.015`);
- Uniform random membrane wound excision angle $\theta_{\text{wound}} \in [0, 360^\circ)$ for the independent `155°` physical membrane-breach repair sub-experiment (`wound_intact_V` vs `wound_no_V_repair`).

**Eight Experimental Arms + Two Direct Causal Interventions per Seed:**
1. `adaptive_full`: intact constitutive adaptive autopoietic protocell.
2. `no_membrane_synth` ($B \to R$ ablation): membrane synthesis disabled -> proves self-produced boundary is causally necessary for interior metabolism.
3. `no_catalyst_regen` ($R \to B$ ablation): catalyst autocatalysis disabled -> proves interior metabolism is causally necessary to sustain boundary.
4. `starvation_control` (precursor cut): environmental nutrient replenishment disabled -> proves strict thermodynamic turnover / conserved precursor dependence.
5. `non_motile_passive` (passive static autopoiesis): chemotaxis disabled -> proves Bourgine–Stewart / Di Paolo adaptive cognitive autopoiesis is strictly required over mere static autopoiesis in a shifting world.
6. `blind_random_walk`: random non-chemotactic motility vector -> controls against mere locomotion.
7. `no_valence_v`: internal allostatic stress signal $V$ disabled -> fails acute damage/wound survival.
8. `no_memory_h`: internal chemical memory $H$ disabled -> loses Wave-1-primed hardening/avoidance during Wave 2.
9. **`I12` Stress Signal Injection (calm unwounded twin):** direct internal $V$ injection thickens self-produced membrane $M$ under identical calm external fields.
10. **`I13` Aligned Chemical Memory Transplant (Pre-Wave-1 Rescue at `t = 199 -> 820` with `consolidate_h = False`):** forks the compact, living, `H = 0` naive forager (`no_memory_h` at `t = 199`, immediately before Wave 1) into two bit-identical twins, transplants ONLY the centroid-aligned endogenous chemical memory field $H$ from `adaptive_full` (`t = 819`, masked strictly inside recipient's body) into `st_trans`, and evolves both twins through Wave 1 + migration (`t = 200..820`) with *de novo* $V \to H$ consolidation paused so survival divergence (`C_trans - C_naive`) isolates strictly the causal sufficiency of transplanted $H$ molecules.

## 3. Pre-Registered Confirmatory Pass Criteria (Per Seed, All 12 Conjoined)

A seed passes **all-12 (`pass_all`)** if and only if ALL 12 criteria hold simultaneously:
1. `C_alive`: `adaptive_full` final core mass `C_tot >= 15.0` and `M_tot >= 20.0`.
2. `topological_closure`: `adaptive_full` final membrane ring completeness `>= 0.90` (`>= 11/12` sectors) and `ring_contrast >= 2.0`.
3. `confinement_and_gradient`: `adaptive_full` interior confinement ratio `C_core / (C_ext + 1e-6) >= 50.0` AND transmembrane exclusion `T_in < 0.25 * T_out`.
4. `adaptive_migration`: `adaptive_full` physically translates its self-bounded body across the torus by `torus_distance >= 8.0` grid units.
5. `beats_no_membrane`: `no_membrane_synth` dissolves (`C_tot < 1.0`, proving $B \to R$ closure).
6. `beats_no_catalyst`: `no_catalyst_regen` dissolves (`C_tot < 1.0` and `M_tot < 5.0`, proving $R \to B$ closure).
7. `beats_starvation`: `starvation_control` dissolves (`C_tot < 1.0` and `M_tot < 5.0`, proving conserved precursor turnover).
8. `beats_non_motile_and_random`: BOTH `non_motile_passive` and `blind_random_walk` dissolve (`C_tot < 1.0`), proving adaptive chemotactic agency beats mere static autopoiesis and blind drift.
9. `beats_no_valence`: `no_valence_v` dissolves (`C_tot < 1.0`) in the dynamic world.
10. `beats_no_memory_h`: `adaptive_full` beats `no_memory_h` by at least `+12.0` interior catalyst mass (`C_full - C_noH >= 12.0`).
11. `wound_healing_v_gated`: after physical excision of a `155°` membrane arc (`cut_comp <= 0.75`), `wound_intact_V` heals back to `post_comp >= 0.90` and `C_post >= 20.0`, beating `wound_no_V_repair` by `C_wound_V - C_wound_noV >= 10.0` and `comp_wound_V - comp_wound_noV >= 0.25`.
12. `causal_interventions_i12_i13`: `I12` yields `dM_i12 >= +0.80` AND `I13` yields `dC_i13 = C_trans - C_naive >= +2.0`.

## 4. Seed Plan, Certification Bar, and Standing Governance Bounds

- **Engineering seeds:** `19000..19007` (`8` seeds).
- **Confirmatory seeds (untouched until SHA-256 freeze):** `19100..19131` (`32` seeds).
- **Certification threshold:** `>= 26/32` (`>= 81.25%`) passing all-12 conjoined (`p <= 1.2e-4` vs `0.50`), plus `100%` (`4/4` seeds: `19100, 19107, 19115, 19131`) exact fresh-instance replay (`max_abs_err = 0.00e+00`) and passing `pytest` invariants (closed-box mass drift `< 1e-10`, translation invariance `< 1e-12`, abiotic vacuum `= 0.0`, zero `nn.Module`/`.backward()`/`torch.optim`).
- **Standing Epistemic & Ethics Flags:** `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_biochemistry_synthesized = False` (`AP-6`), `c7_phenomenal_claim_made = False` (`C7`).
