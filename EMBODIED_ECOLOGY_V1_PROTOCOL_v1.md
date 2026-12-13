# Phase 11A Prospective Protocol: `CG-3` Admission-First Embodied Cognitive Ecology (`EMBODIED_ECOLOGY_V1_PROTOCOL_v1`)

**Prospective Freeze Status:** Frozen and pushed to `origin/master` in **Commit 1** (`EMBODIED_ECOLOGY_V1_FREEZE_v1.json`) *strictly prior* to executing any confirmatory seed (`23100..23131`). Zero previously frozen manifests (`66 / 66`) or legacy packages (`autopoietic_aco_v3_1` and earlier) are modified. Governance: [PRECAUTIONARY_ETHICS_CHARTER_v3.md](./PRECAUTIONARY_ETHICS_CHARTER_v3.md), [docs/ACI_RESEARCH_CONSTITUTION_v3.md](./docs/ACI_RESEARCH_CONSTITUTION_v3.md).

---

## 1. Scientific Purpose (`CG-3` Admission-First Discipline)

Phase 10 `v3.1` ([PHASE10_V3_1_CERTIFICATION_DOSSIER_v1.md](./PHASE10_V3_1_CERTIFICATION_DOSSIER_v1.md)) certified computational constitutive adaptive autopoiesis (`32 / 32`, `4 / 4` gates, `2.132e-14` clean-room NumPy parity), but its ecology only required reactive chemotaxis plus scalar stress priming (`CG-3`). Before testing embodied cognitive mechanisms (`CG-1,2,4,5,6,7`) in Phase 11B, **Phase 11A (`embodied_ecology_v1/`)** applies the exact admission-first discipline of `W1` / `W2`: prove prospectively on disjoint confirmatory seeds that our embodied ecology **`E1`** is **simultaneously solvable** by an ideal upper-bound reference (`oracle`) and **non-reducible** to reactive, scalar, discrete-symbolic, or non-plastic rivals — while preserving 100% of `autopoietic_aco_v3_1`'s certified pure lateral-wall PDE physics.

---

## 2. Physics & Ecology Specification (`E1`: Symmetrized Forking Safe-vs-Toxic-Decoy River)

All PDE physics is self-contained in [ecology.py](./embodied_ecology_v1/ecology.py) (zero runtime imports from `autopoietic_aco_v3_1`, zero `nn.Module`, zero `.backward()`, zero `bath_open`, zero bulk catalyst toxin scavenging):

- **Autopoietic Core (`v3.1` invariant):** `40 x 40` physical dish (`L = 40.0`, `dx = 1.0`, `dt = 0.06`, `T_amb = 0.42`), 2nd-order van Leer TVD Strang-split advection, harmonic-mean Neumann diffusion, pure lateral Dirichlet toxin walls (`T[0,:], T[-1,:], T[:,0], T[:,-1]`), waste-diffusion size homeostasis, outer-leaflet `T_contact`, precursor-paid propulsion + cortical maintenance (`S -> W`), and passive initial/newly-synthesized lineage tracers (`C_init/C_new`, `M_init/M_new`).
- **Horizon & Checkpoints:** `T_STEPS = 1450` (`87.0` physical time units), with `29` time-resolved BFS flood-fill checkpoints every `50` steps (`t = 50, 100, ..., 1450`).
- **Balanced 8-Quadrant Symmetry + Continuous Jitter:** Every seed deterministically assigns `(safe_dir in {+1, -1}, safe_is_A in {True, False}, corrupt_ch in {"1", "2"})` plus continuous jitter `j_drift in [-0.8, +0.8]` and `j_fork_t in [-20, +20]` around `t_fork = 420`. The 32 confirmatory seeds (`23100..23131`) contain exactly `4` seeds per symmetry quadrant.
- **Joint Cognitive Pressures Embedded in `E1`:**
  1. **Active Self-Motion Reafference (`CG-4` pressure):** Active swimming induces bow-wave shear `+2.6 * v` on the membrane threat receptor (`rx_raw = grad(T_surge) + 2.6 * v_prev`). Without efference cancellation, locomotion triggers self-braking and starvation.
  2. **Deceptive Brighter Toxic Decoy Fork (`CG-2` pressure):** At `t > t_fork`, the river forks into a safe branch (`S_amp = 1.08`, drifting `9.2` units toward `safe_dir`) and a **brighter toxic decoy branch** (`S_amp = 1.75`, drifting toward the erupting toxic wall `T_wall = T_amb + 2.40` from `t = t_fork + 20 .. 1360`). Because `safe_is_A` is 50/50 randomized, any pure `S`-gradient or fixed cue rule fails.
  3. **Complete Oxidative Receptor Corruption (`CG-5` pressure):** Starting at `t >= 250`, receptor channel `corrupt_ch` suffers complete oxidative inversion (both directional gradient `CORRUPT_GRAD_GAIN = -2.8` and scalar occupancy invert, with zero uncorrupted shadow copy).

---

## 3. Admission Arms (5 Modes)

1. **`oracle`:** Ideal upper-bound solvability reference with known `reaff_alpha = 2.6`, true `safe_is_A` after `t = 180`, and true `corrupt_ch` exclusion.
2. **`fixed_reflex`:** Pure `S`-chemotaxis + raw uncancelled threat receptor (`36 * grad S - 12 * r_raw`).
3. **`scalar_only`:** 1D allostatic scalar drive arbitration (`A_M` vs `A_S`) modulating `S`-chemotaxis and evasion gain, with zero cue binding, zero efference cancellation, and zero channel reliability.
4. **`symbolic_4bit`:** Force-matched discrete sign-quantized compass chemotaxis (`3.4 * sign(grad S) - 12 * r_raw`).
5. **`no_local_plasticity`:** Complete 9-field architectural skeleton with intracellular cognitive fields frozen at initialization (zero learning).

---

## 4. Disjoint Seeds & Pre-Registered 4-Gate Admission Rule

- **Engineering seeds (pre-freeze verification):** `23000..23007` (`8` seeds, 1 per symmetry quadrant; strictly disjoint from all prior seeds `<= 22131`).
- **Confirmatory seeds (untouched until AFTER Commit 1 freeze push):** `23100..23131` (`32` fresh seeds, 4 per symmetry quadrant).
- **Per-trial viability gate (ALL 6 conditions must hold simultaneously):**
  - `C_final >= 10.0`
  - `M_final >= 20.0`
  - `min_cp_encl_25 >= 0.45` across ALL `29 / 29` time-resolved checkpoints (`tau = 0.25`, zero breaches)
  - `final_encl_30 >= 0.55` (strict `tau = 0.30` final enclosure)
  - `final_T_in <= 0.06` (functional transmembrane toxin exclusion)
  - `M_init_frac < 0.01` (`> 99%` constitutive membrane material replacement)

**`ADMITTED_PHASE11A_EMBODIED_ECOLOGY_V1`** is emitted **if and only if ALL FOUR pre-registered gates pass simultaneously**:

1. **`G1_oracle_solvability`:** `oracle` passes `>= 26 / 32` confirmatory seeds AND one-sided binomial $p < 10^{-4}$ vs `0.50`.
2. **`G2_rival_non_reducibility`:** EVERY simple rival (`fixed_reflex`, `scalar_only`, `symbolic_4bit`, `no_local_plasticity`) passes `<= 4 / 32` confirmatory seeds.
3. **`G3_replay_exact`:** Deterministic re-execution across all 5 arms on confirmatory replay seeds (`23100, 23105`; `10` full replays) achieves `max_abs_diff == 0.00e+00`.
4. **`G4_numpy_parity`:** Independent clean-room pure-NumPy solver ([reference_solver_numpy.py](./embodied_ecology_v1/reference_solver_numpy.py), zero `torch` import) matches PyTorch at `max_abs_diff < 1e-10` across all 5 admission modes over 500 dynamic steps past `t_fork` and channel corruption.

Both [runner.py](./embodied_ecology_v1/runner.py) and stdlib-only [independent_raw_eval.py](./embodied_ecology_v1/independent_raw_eval.py) enforce all 4 gates verbatim. Otherwise the verdict MUST be recorded as **`NOT_ADMITTED_OR_INCOMPLETE`** without modifying frozen code or thresholds.

---

## 5. Standing Governance & Epistemic Locks

`bounded_finite_horizon = True`, `open_ended_goal_preservation = False`, `physical_hardware_fabricated = False`, `physical_biochemistry_synthesized = False`, `thermodynamic_closure_claimed = False`, `c7_phenomenal_claim_made = False`. Admission of `E1` certifies only a solvable, non-reducible embodied benchmark (`CG-3`), not cognitive acquisition or consciousness.
