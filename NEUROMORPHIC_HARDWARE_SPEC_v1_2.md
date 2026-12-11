# Neuromorphic Analog Hardware Blueprint & Fabrication Specification v1.2 (`NEUROMORPHIC_HARDWARE_SPEC_v1_2`)

Additive successor to [NEUROMORPHIC_HARDWARE_SPEC_v1.md](./NEUROMORPHIC_HARDWARE_SPEC_v1.md) (`physical_hardware_fabricated = False`).
Companion SPICE netlist: [neuromorphic_aco_circuit_v1.cir](./neuromorphic_aco_circuit_v1.cir).
Companion software KCL verification: [neuromorphic_aco_v1_2/](./neuromorphic_aco_v1_2/).
Ethics gate: **MANDATORY INSTITUTIONAL ETHICS REVIEW REQUIRED PRIOR TO PHYSICAL SILICON FABRICATION** ([PRECAUTIONARY_ETHICS_CHARTER_v2.md](./PRECAUTIONARY_ETHICS_CHARTER_v2.md)).

## Experimentally Quantified CMOS / ReRAM Hardware Tolerance Specifications

Empirical KCL circuit sweeps across `neuromorphic_aco_v1` (`±5%`, uncalibrated), `v1_1` (`±5%`, die-calibrated), and `v1_2` (`±1.5%`, die-calibrated) established two concrete physical mixed-signal design requirements:

1. **Die-Specific Metacognitive Baseline Calibration:** Any nonzero per-node `C_i`/`G_i` fabrication mismatch projects the crossbar voltage `p_V` slightly into the orthogonal bath (`oe_tot`), requiring die-specific `SourceEvalNet` calibration on each fabricated chip's calm mismatch floor (zero individual resistor/capacitor trimming needed).
2. **Pelgrom Component Matching Bound (`<= 2.0%`):**
   * **`±1.5%` per-node `C_i` and `G_i` mismatch (`±3%` `tau_i = C_i/G_i` spread — 15x wider than standard 65nm matched MIM capacitor tolerance `~0.1%`):** Survives cleanly across storms (`b_end ~ 0.05..0.08`, `Phi_MIP^do ~ 1.8 nats` vs `0.0000` open-loop).
   * **`±2.0%` mismatch:** Marginal survival (`b_end ~ 0.18`).
   * **`±5.0%` mismatch (`±10%` `tau_i` spread):** Crosses the Wishart anisotropic mode-instability threshold across the 358-dim signal subspace during `3.75x` storms (`b` drifts to `> 0.50`).
   * **Hardware design rule:** Specify `<= 1.5%` matched MIM capacitors and unit-cell ReRAM/poly resistors per tile (comfortably achievable in standard 65nm / 180nm mixed-signal CMOS without post-fab trimming).
