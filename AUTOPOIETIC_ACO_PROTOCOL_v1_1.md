# Phase 10 Pre-Registered Protocol v1.1 (Review-Remediated): Constitutive Spatial Adaptive Autopoiesis (`autopoietic_aco_v1_1`)

Date: `2026-12-11`. Governance: [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md), [PRECAUTIONARY_ETHICS_CHARTER_v2.md](./PRECAUTIONARY_ETHICS_CHARTER_v2.md), [AUTOPOIESIS_GAP_ANALYSIS_v1.md](./AUTOPOIESIS_GAP_ANALYSIS_v1.md).

## 0. Audit Remediation From `autopoietic_aco_v1`

An independent pre-commit code review of `autopoietic_aco_v1` (which remains preserved unmodified under `AUTOPOIETIC_ACO_FREEZE_v1.json`) identified three defects that are fully remediated in `autopoietic_aco_v1_1` on fresh, strictly disjoint seeds (`19200..19207` engineering, `19300..19331` untouched confirmatory):

1. **Unbiased time-varying run-and-tumble `blind_random_walk`:** Removed all coupling to `theta_food`; `blind_random_walk` now executes a true unbiased bacterial run-and-tumble random walk at food-comparable speed `0.16` (food drift speed `13.0 / (1250 * 0.08) = 0.13`), re-sampling a uniform heading $\phi_k \sim \mathcal{U}[0, 2\pi)$ every `100` steps from an independent RNG draw with zero dependence on `theta_food` (verified explicitly by `pytest`).
2. **Exact verbatim protocol-to-code alignment:** Every diffusivity constant, stencil geometry, wave window, and noise distribution below matches `autopoietic_aco_v1_1/chemistry.py` and `autopoietic_aco_v1_1/runner.py` verbatim.
3. **Exact binomial threshold equivalence:** Corrected the exact one-sided binomial p-value for `>= 26 / 32` against `0.50` to `p <= 2.68e-4` (`1,149,017 / 2^32 = 2.6753e-4`).

## 1. Scientific Objective & Exact Governing Equations

`autopoietic_aco_v1_1` closes Autopoiesis Gaps **`AP-1` through `AP-5`** inside a **100% homogeneous, translation-invariant, mass-conserving 2D spatial reaction-diffusion medium** ($\Omega = \{0, \dots, 31\}^2$ periodic torus, `1,024` sites, `float64` finite-volume solver, `DT = 0.08`):

- **Zero `Q0/Q1` matrices, zero `nn.Module` neural networks, zero `.backward()`, zero `torch.optim`, zero supervised target labels, and zero global centroid/coordinate references inside `step_pde`** — verified statically via AST inspection and numerically by `pytest`.
- **Fields (`S, T, C, M, V, H, W, px, py`):**
  1. $S(x,y,t)$: conserved environmental precursor / nutrient substrate (`D_S = 0.48 / (1 + 0.08 M)`).
  2. $T(x,y,t)$: ambient hydrolytic/oxidative external solvent (`T_AMBIENT = 0.42`) plus localized approaching lytic toxin waves (`D_T = 0.50 exp(-(8.0 + 30.0 (H + H_nbr)) M)`).
  3. $C(x,y,t)$: interior cooperative Hill-3 autocatalytic enzyme/metabolite core (`D_C = 0.58 exp(-10.5 M)`, exact `0 -> 0` abiotic vacuum stillness; rapidly destroyed if exposed to ambient $T$ without a membrane).
  4. $M(x,y,t)$: self-produced amphiphilic membrane lipid synthesized strictly at the $C$ rim (`D_M = 0.005`) from conserved $S$; physically confines $C, V, H$ and excludes $T$.
  5. $V(x,y,t)$: internal allostatic breach/toxin stress signal (`D_V = 0.36 exp(-9.5 M)`) synthesized from $S$ when infiltrating $T$ breaches the interior (`T > 0.095`) or attacks $M$ (`T > 0.54`); locally up-regulates emergency membrane lipid repair.
  6. $H(x,y,t)$: durable cytoplasmic hormesis / chemical memory (`D_H = 0.72 exp(-10.5 M)`) consolidated stoichiometrically from $V$ (`V -> H`); provides adaptive toxin-wave membrane hardening, intracellular detox shielding, and moderate toxin sidestepping, while hydrolyzing rapidly if exposed to open-ocean $T > 0.16$.
  7. $W(x,y,t)$: conserved decay waste (`D_W = 0.30`) returned by continuous turnover of $C, M, V, H$.
  8. $(p_x, p_y)$: strictly local $5 \times 5$ disk (21-cell stencil `_K25`, `iters = 6`) elastic-cortex polarization field equilibrated inside the connected cell halo (`halo_mask`), driven at membrane pixels by $\nabla S$ and $-\nabla T_{\text{exc}}$, capped at `0.36`, and transported via conservative Strang-split upwind advection (`x(dt/2) -> y(dt) -> x(dt/2)`).

## 2. Per-Seed Stochastic World & Eight-Arm Design

Each seed $s$ draws:
- Uniform random initial spawn location $(x_0, y_0) \in [0, 32)^2$ on the periodic torus;
- Uniform random nutrient-patch migration direction $\theta_{\text{food}} \in [0, 2\pi)$ drifting `13.0` grid units across the torus over `DRIFT_HORIZON = 1,250` steps (`FORAGE_STEPS = 1,500`, `DT = 0.08`, drift speed `0.13` grid units / time unit);
- Mild Priming Toxin Wave 1 (`200 <= t < 430`, `ts = 0.85`, offset `w1_back in [4.2, 4.6]`) and Severe Lytic Toxin Wave 2 (`820 <= t < 1180`, `ts = 2.65`, offset `w2_back in [2.2, 2.6]`) flanking the moving nutrient corridor;
- Unbounded Gaussian spatio-temporal environmental bath fluctuations (`sigma_S = 0.014`, `sigma_T = 0.012`, `61` frames refreshed every `25` steps, clamped only at non-negativity of `S, T`), applied identically across all arms of a seed;
- Independent unbiased run-and-tumble headings $\phi_0, \dots, \phi_{14} \sim \mathcal{U}[0, 2\pi)$ (re-sampled every `100` steps at speed `0.16`, zero dependence on $\theta_{\text{food}}$) for `blind_random_walk`;
- Uniform random membrane wound excision angle $\theta_{\text{wound}} \in [0, 360^\circ)$ for the independent `155°` physical membrane-breach repair sub-experiment (`wound_intact_V` vs `wound_no_V_repair`).

**Eight Experimental Arms + Two Direct Causal Interventions per Seed:**
1. `adaptive_full`: intact constitutive adaptive autopoietic protocell.
2. `no_membrane_synth` ($B \to R$ ablation): membrane synthesis disabled.
3. `no_catalyst_regen` ($R \to B$ ablation): catalyst autocatalysis disabled.
4. `starvation_control` (precursor cut): environmental nutrient replenishment disabled (`food_strength = 0.0`).
5. `non_motile_passive` (passive static autopoiesis): chemotaxis disabled.
6. `blind_random_walk`: unbiased time-varying run-and-tumble motility (speed `0.16`, heading re-sampled uniformly every `100` steps, zero coupling to `theta_food`).
7. `no_valence_v`: internal allostatic stress signal $V$ disabled.
8. `no_memory_h`: internal chemical memory $H$ disabled.
9. **`I12` Stress Signal Injection (calm unwounded twin):** direct internal $V$ injection (`+0.70` inside core `C > 0.30`) thickens self-produced membrane $M$ over `120` calm steps under identical external fields.
10. **`I13` Aligned Chemical Memory Transplant (Pre-Wave-1 Rescue `t = 199 -> 820`, `consolidate_h = False`):** forks the compact living `H = 0` naive forager (`no_memory_h` at `t = 199`) into two bit-identical twins, transplants ONLY the centroid-aligned endogenous chemical memory field $H$ from `adaptive_full` (`t = 819`, masked strictly inside recipient's body) into `st_trans`, and evolves both twins through Wave 1 + migration (`t = 200..820`) with *de novo* $V \to H$ consolidation paused so `C_trans - C_naive` isolates strictly the causal sufficiency of transplanted $H$ molecules.

## 3. Pre-Registered Confirmatory Pass Criteria (Per Seed, All 12 Conjoined)

Identical 12 criteria to `v1` (zero relaxed bars):
1. `c01_alive`: `adaptive_full` final `C_tot >= 15.0` and `M_tot >= 20.0`.
2. `c02_topological_closure`: `adaptive_full` final `ring_comp >= 0.90` (`>= 11/12` sectors) and `ring_contrast >= 2.0`.
3. `c03_confinement_and_gradient`: `adaptive_full` `confinement >= 50.0` AND `T_in < 0.25 * T_out`.
4. `c04_adaptive_migration`: `adaptive_full` `disp >= 8.0` grid units.
5. `c05_beats_no_membrane`: `no_membrane_synth` `C_tot < 1.0`.
6. `c06_beats_no_catalyst`: `no_catalyst_regen` `C_tot < 1.0` and `M_tot < 5.0`.
7. `c07_beats_starvation`: `starvation_control` `C_tot < 1.0` and `M_tot < 5.0`.
8. `c08_beats_non_motile_and_random`: BOTH `non_motile_passive` and unbiased run-and-tumble `blind_random_walk` dissolve (`C_tot < 1.0`).
9. `c09_beats_no_valence`: `no_valence_v` `C_tot < 1.0`.
10. `c10_beats_no_memory_h`: `adaptive_full["C_tot"] - no_memory_h["C_tot"] >= 12.0`.
11. `c11_wound_healing_v_gated`: after `155°` excision (`cut_comp <= 0.75`), `wound_intact_V` heals to `post_comp >= 0.90` and `post_C >= 20.0`, beating `wound_no_V` by `delta_C >= 10.0` and `delta_comp >= 0.25`.
12. `c12_interventions_i12_i13`: `I12` `dM >= +0.80` AND `I13` `dC >= +2.0`.

## 4. Seed Plan, Certification Bar, and Standing Governance Bounds

- **Engineering seeds (fresh disjoint):** `19200..19207` (`8` seeds).
- **Confirmatory seeds (fresh disjoint, untouched until SHA-256 freeze):** `19300..19331` (`32` seeds).
- **Audit replay seeds:** `(19300, 19307, 19315, 19331)` (`48 / 48` exact checks, `max_abs_err = 0.00e+00`).
- **Certification threshold:** `>= 26 / 32` (`>= 81.25%`) passing all-12 conjoined (exact one-sided binomial **`p <= 2.68e-4`** vs `0.50`), plus `100%` (`48 / 48`) exact fresh-instance replay and passing `pytest` invariants (including strict `theta_food`-independence of `blind_random_walk`).
- **Standing Epistemic & Ethics Flags:** `bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_biochemistry_synthesized = False` (`AP-6`), `c7_phenomenal_claim_made = False` (`C7`).
