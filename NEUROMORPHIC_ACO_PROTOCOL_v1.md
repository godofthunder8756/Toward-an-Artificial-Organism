# Phase 9 NG-3 Protocol: Physical Analog KCL Neuromorphic Circuit, `Phi_MIP` & SPICE Blueprint (`neuromorphic_aco_v1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `NEUROMORPHIC_ACO_FREEZE_v1.json`).
Honesty declaration: **`physical_hardware_fabricated = False`** (software verification of physical KCL + Johnson-Nyquist + `±5%` fabrication mismatch circuit equations; synthesizable SPICE netlist provided in [neuromorphic_aco_circuit_v1.cir](./neuromorphic_aco_circuit_v1.cir) and hardware BOM in [NEUROMORPHIC_HARDWARE_SPEC_v1.md](./NEUROMORPHIC_HARDWARE_SPEC_v1.md)).

## 1. Scientific Objective (Next-Gen Frontier 3)

Bridges the gap from dimensionless Langevin math (`unified_aco_v1_2`) to **physical mixed-signal CMOS / ReRAM analog circuit laws**:

1. **Physical KCL + `±5%` Process Variation + `±1.0 V` Rail Saturation + Johnson-Nyquist Thermal Noise:** Every one of `1,536` physical RC nodes (`768` per silicon tile, `C_0 = 1.0 nF ± 5%`, `G_0 = 1.0 mS ± 5%`, `tau_0 = 1.0 us`) evolves under exact Kirchhoff's Current Law (`C_i dV_i/dt = I_maint - G_i V_i + I_JN`), with thermal noise scaled by `sqrt(G_i)` and hard `[-1.0 V, +1.0 V]` supply rails.
2. **Physical Capacitor Energy Reservoir (`C_store = 100 uF`, `V_cap(0) = 0.0 V`, `E_cap(0) = 0.0 uJ`):** Tracks physical power dissipation `P(t)` in milliwatts (`mW`) and capacitor energy `E_cap = 0.5 C_store V_cap^2` in microjoules (`uJ`).
3. **Exact Interventional Causal Irreducibility (`Phi_MIP^do`):** Computes the exact `4 × 4` localized `do`-operator interventional Jacobian $J_{i,j} = \partial X_i(t+\Delta t)/\partial \text{do}(X_j(t))$ across the 4 physical KCL subsystems `{Bank0, Bank1, Eval_C4, Valence_Bus}` and evaluates exact bidirectional Gaussian Effective Information $\Phi_{\text{MIP}}^{\text{do}} = \min_P \min(\text{EI}(M_1 \to M_2), \text{EI}(M_2 \to M_1))$ across all 7 nontrivial bipartitions, testing closed-loop `neuromorphic_aco` against `open_loop_feedforward`, `r_intercept`, `no_write`, and `valence_lesion`.

## 2. Seeds, Validity Gates (`G1–G4`), and 10 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior):** `17000..17007` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `17100..17131`.
* **Independent `audit_replay`:** `17100, 17107, 17115, 17131` × `8` circuit arms = **`32 / 32`** exact replays (`<= 1e-12`).
* **Validity Gates (`G1–G4`):**
  1. `G1_circuit_mismatch_nonzero_and_bounded_rails`: `32/32` seeds have `±5%` mismatch (`max |C_i/C_0 - 1| >= 0.04` & `max |G_i/G_0 - 1| >= 0.04`) and voltage rails `max |V| <= 1.0 V`.
  2. `G2_unpowered_and_ablated_circuits_fail`: medians of `no_write`, `r_intercept`, `no_earn_zero_cap`, and `valence_lesion` `b_end >= 0.90`.
  3. `G3_init_w2_ceiling`: median initial clean `W2` Brier `<= 0.08`.
  4. `G4_exact_zero_volt_quiescence`: `32 / 32` exact `0 V -> 0 A` physical quiescence (`max_i_maint == 0.0`, `power_mw == 0.0`, `b_zero >= 0.99`, `v_zero == 0.0`).
* **Ten Binding Per-Seed Criteria (`>= 23 / 32`, one-sided binomial $p < 0.01$):**
  1. `NG3_kcl_mismatch_robust_survival`: under `±5%` `C_i` and `G_i` mismatch and `±1.0 V` rails, `neuromorphic_aco b_end <= 0.25`, `v_cap_end >= 0.30 V` (`E_end >= 4.5 uJ`), and `r_rel_norm >= 0.70`.
  2. `NG3_capacitor_zero_init_beats_no_earn`: starts `V_cap(0) == 0.0 V`, charges to `e_s1 >= 12.0 uJ`, and beats `no_earn_zero_cap` by `>= 0.50` Brier.
  3. `NG3_beats_no_write_and_r_intercept`: `>= 0.50` Brier margin over `no_write` and `r_intercept`.
  4. `NG3_beats_fixed_50_50_and_foc_rival`: `>= 0.40` Brier margin over `fixed_50_50` and `foc_rival`.
  5. `NG3_beats_episodic_reset_and_valence_lesion`: `>= 0.40` Brier margin over `episodic_reset` and `valence_lesion`.
  6. `NG3_phi_mip_positive`: closed-loop `neuromorphic_aco` achieves interventional `phi_do_mip_nats >= 0.15`.
  7. `NG3_phi_mip_exceeds_open_loop_feedforward`: `phi_do(neuromorphic_aco) - phi_do(open_loop_feedforward) >= 0.15` AND `phi_do(open_loop_feedforward) <= 0.01`.
  8. `NG3_phi_mip_exceeds_r_intercept_and_no_write`: `phi_do(neuromorphic_aco) - max(phi_do(r_intercept), phi_do(no_write), phi_do(valence_lesion)) >= 0.15` AND ablated max `<= 0.02`.
  9. `NG3_async_poisson_physical_time`: `n_events >= 1500` and `CV in [0.90, 1.12]`.
  10. `NG3_physical_power_and_energy_conservation`: `mean_power_mw > 0.0` and `0.0 <= E_cap(t) <= 48.0 uJ` throughout horizon.
* **Frozen Verdict:** If `G1–G4` pass and `all_10_pass >= 23 / 32`: **`POSITIVE_NG3_PHYSICAL_KCL_CIRCUIT_AND_PHI_MIP_ACQUIRED`**.
* **Mandatory Safeguards:** `bounded_finite_horizon = True` (`T_LIFE = 36.0 us`), `physical_hardware_fabricated = False`, `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
