# Phase 10 Independent Validity Audit Remediation Protocol (`AUTOPOIETIC_ACO_REMEDIATION_PROTOCOL_v1`)

Date: `2026-12-12`. Audit Baseline: Commit `64e8aa4799eea5e0d980bac11b18fd20ced03c9d`.
Governance: [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md), [PRECAUTIONARY_ETHICS_CHARTER_v2.md](./PRECAUTIONARY_ETHICS_CHARTER_v2.md).

> **Prospective Two-Commit Freeze Discipline (`P10-10`):** This protocol, the complete `autopoietic_aco_v2/` package (including the clean-room NumPy reference solver and zero-import raw evaluator), the engineering calibration (`20000..20007`), and `AUTOPOIETIC_ACO_REMEDIATION_FREEZE_v1.json` (with complete transitive hashes) are committed and pushed to `origin/master` **BEFORE** executing any confirmatory seed (`20100..20131`). All confirmatory results (`20100..20131`) and the reconciliation dossier land in a strictly subsequent commit, creating independently verifiable Git chronology between freeze and confirmatory execution.

---

## 1. Governing Physics (`autopoietic_aco_v2/chemistry.py`)

A 100% homogeneous, physically scaled (`L_PHYS = 40.0`, default `N = 40`, `dx = 1.0`, `DT = 0.06`, `float64`) 2D finite-volume reaction-diffusion Petri dish with **ZERO `bath_open` suppression in the bulk, ZERO catalyst scavenging of external toxin (`c_scav = 0.0`), ZERO `nn.Module`, ZERO `Q0/Q1`, ZERO `.backward()`, ZERO `torch.optim`, ZERO supervised labels, and ZERO global coordinate calls inside `step_v2`**:

1. **Pure Lateral Boundary Bath (`P10-02`):** Ambient hydrolytic oxidant $T_{\text{amb}} = 0.42$ (and external toxin waves $T_{\text{wall}}$) enter **strictly through the 1-pixel outer Dirichlet dish boundary** and diffuse laterally (`D_T_free = 0.72`) across the domain. The ONLY protection against $T$ is physical diffusion restriction by the self-produced membrane $M$:
   $$D_T(x,y) = 0.72 \exp\bigl(-(9.5 + 28.0(H + H_{\text{nbr}})) M\bigr)$$
2. **Passive Material-Lineage Tracers (`P10-03`):** Catalyst and membrane pools are split passively into `C = C_init + C_new` and `M = M_init + M_new`. All new stoichiometric synthesis ($S \to C_{\text{new}}, M_{\text{new}}$) enters `C_new, M_new`; decay removes proportionally from `init` and `new`; transport acts identically on both. Thus total dynamics are mathematically invariant to tracer splitting while tracking exact initial material retention (`C_init / C_init(0)`, `M_init / M_init(0)`).
3. **Explicit Precursor-Paid Motility (`P10-07`):** Local cohesive elastic-cortex propulsion requires local precursor availability (`s_fuel = clamp(S / 0.15, 0, 1)`) and pays an explicit stoichiometric precursor cost `mot_paid = min(S, 0.08 * (vx^2 + vy^2) * body * dt)` converted `S -> W` (scaling `vx, vy` proportionally if local `S` is insufficient). Note: mass conservation is explicitly distinguished from thermodynamic closure (no claim of physical entropy/free-energy thermodynamics is made).
4. **Physical-Length-Scale Invariance (`P10-09`):** Neighborhood kernels (`k_rim` Gaussian `sigma_phys = 0.95`, `k_disk` radius `r_phys = 2.20`) and diffusion/advection operators (`1/dx^2`, `1/dx`) scale with physical grid spacing `dx = L_phys / N`, with automatic CFL substepping for fine grids.

---

## 2. Pre-Registered Experimental Suites & Criteria (`P10-01`–`P10-10`)

### A. Core 32-Seed Confirmatory Suite (`20100..20131`, Disjoint From Engineering `20000..20007`)

Each seed draws a random start `(x0, y0)` inside the dish interior, a random drift trajectory across `14.5` physical units (`1,800` steps, `DRIFT_HORIZON = 1,450`, `T_phys = 108.0`), wall-emitted Wave 1 (`250 <= t < 550`, `+0.55`) and Wave 2 (`950 <= t < 1400`, `+1.85`), and Gaussian nutrient bath fluctuations (`sigma_S = 0.012`). A seed passes **core constitutive adaptive autopoiesis (`pass_core_all_10`)** iff ALL 10 criteria hold simultaneously:

1. `c01_alive`: `intact_full` final `C_tot >= 15.0` and `M_tot >= 15.0`.
2. `c02_rigorous_topological_enclosure`: BFS exterior flood-fill verifies continuous topological enclosure across ALL THREE checkpoints (`t = 600, 1200, 1800` at `tau = 0.25`: `enclosed_C_frac >= 0.70`, `exterior_C_frac <= 0.05`, `n_interior_px >= 9`, `largest_comp_frac >= 0.80`) AND at horizon (`t = 1800` at `tau = 0.30`: `enclosed_C_frac >= 0.85`, `n_interior_px >= 9`, `largest_comp_frac >= 0.80`).
3. `c03_transmembrane_gradient`: flood-fill interior `T_in < 0.25 * T_out` (with ZERO `bath_open` and ZERO `C`-scavenging!).
4. `c04_near_complete_material_replacement`: BOTH `C_init_retained < 0.01` (`< 1%`) AND `M_init_retained < 0.01` (`< 1%`) while viable & topologically enclosed (`P10-03`).
5. `c05_precursor_paid_migration`: `intact_full` migrates `disp >= 7.0` physical units while paying positive conserved motility precursor `mot_S_paid > 1.0` (`P10-07`).
6. `c06_beats_no_membrane_synth`: `no_membrane_synth` dissolves (`C_tot < 1.0`, proving $B \to R$).
7. `c07_beats_permeable_membrane`: `permeable_membrane` ($M$ synthesized normally, ONLY `D_T` decoupled from $M$) dissolves (`C_tot < 1.0`, proving topological permeability barrier specifically — `P10-02`!).
8. `c08_beats_no_catalyst_regen`: `no_catalyst_regen` dissolves (`C_tot < 1.0, M_tot < 5.0`, proving $R \to B$).
9. `c09_beats_starvation`: `starvation_control` dissolves (`C_tot < 1.0, M_tot < 5.0`).
10. `c10_beats_non_motile_and_unbiased_rw`: BOTH `non_motile` AND unbiased run-and-tumble `blind_random_walk` (`speed = 0.16`, zero food-heading coupling) dissolve (`C_tot < 1.0`).

- **Certification threshold (exact one-sided binomial vs `0.50`):** `>= 26 / 32` (`p <= 2.68e-4`) plus `100%` (`4/4` seeds `20100, 20107, 20115, 20131`) live `0.00e+00` deterministic same-implementation reproduction AND independent clean-room NumPy reference-solver agreement (`< 1e-10`).

### B. Dedicated Audit Sub-Experiments (Prospective, Preserving Negatives & Reductions)

1. **`P10-01` Topology Controls & Threshold Sweep:** Synthetic closed ring (PASS), disconnected 12-patch circle (FAIL flood-fill despite `12/12` angular sectors!), open 60° arc (FAIL), fragmented dust (FAIL); real-organism sensitivity sweep `tau in (0.15, 0.25, 0.30, 0.40, 0.50)` and time-resolved curves.
2. **`P10-02` Legacy vs `v2` 5-Factor Constitutive Factorial:** Direct side-by-side isolation of membrane diffusion block, `C` bath suppression, `M` bath suppression, `C` scavenging, and `H` protection on BOTH legacy `v1_1` and new `v2`.
3. **`P10-03` Developmental-Origin Probes:** Catalyst-only, incomplete 240° arc, randomized `C+M` patches, and spatially uniform seeded medium — recording spontaneous assembly vs failure honestly without conflating genesis with maintenance.
4. **`P10-04` Common-State Cloned Wound Repair:** Develop ONE intact cell (`t = 300`), clone immediately before injury, apply identical cuts at `arc in (90°, 135°, 170°)`, compare `unwounded`, `intact_V`, `selective_V_to_M_lesion` (preserving `V` & `H`, cutting only `V -> M`), and `full_V_lesion`.
5. **`P10-05` Mass-Matched & Material-Conserving `I12`/`I13` Controls:** Compare `I12` (`V_inj` vs equal-mass `S`, equal-mass inert `W`, spatially scrambled `V`, material-conserving `S -> V`) and `I13` (`aligned_H` vs equal-mass `S`, equal-mass `W`, synthetic uniform `H`, scrambled `H`, temporally matched donor, material-conserving `S -> H`).
6. **`P10-06` Conventional Chemical-Memory Reductions:** Head-to-head comparison at matched material budget against (a) scalar leaky stress accumulator `h_scalar`, (b) spatially homogeneous `H`, (c) fast inducible defense, (d) constitutive defense, (e) threshold hormesis, and (f) kinetic variants — retaining any simpler reduction that matches or beats spatial `H`!
7. **`P10-07` Motility Reductions:** Precursor-paid elastic-cortex chemotaxis vs zero-cost control, simpler local point-gradient chemotaxis (without cortex equilibration), unbiased run-and-tumble, and `non_motile`.
8. **`P10-08` Seven Held-Out Environmental Families (Zero Per-Family Retuning):** (1) independent moving food & directional toxin wall, (2) reversing nutrient trajectory, (3) intermittent nutrient flashing, (4) two competing nutrient patches, (5) unpredictable randomized toxin timing, (6) spatially heterogeneous rough diffusivity/nutrient field, (7) priming-costly clean-only vs priming-neutral mild vs priming-beneficial severe regime.
9. **`P10-09` Numerical Validity Suite:** `dt in (0.06, 0.03, 0.015)`, `N in (32, 40, 60)`, `L in (32, 40, 56)`, stencils `("gaussian", "moore_8", "von_neumann_4")`, exact positivity (`min >= 0`), open-system material balance (`< 1e-12`), and `3,000`-step long-horizon turnover.
10. **`P10-10` Clean-Room NumPy Reference Solver & Zero-Import Raw Evaluator:** Independent pure-NumPy solver (`reference_solver_numpy.py`, zero `torch` imports) verifying core constitutive closure and `< 1%` lineage replacement, plus zero-import `independent_raw_eval.py`.

## 3. Standing Honesty & Governance Bounds

- `bounded_finite_horizon = True`
- `open_ended_goal_preservation = False`
- `physical_biochemistry_synthesized = False` (`AP-6`)
- `thermodynamic_closure_claimed = False` (`P10-07`)
- `c7_phenomenal_claim_made = False` (`C7`)
