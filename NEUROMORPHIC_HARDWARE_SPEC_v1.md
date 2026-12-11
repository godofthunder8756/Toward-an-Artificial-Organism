# Neuromorphic Analog Hardware Blueprint & Fabrication Specification (`NEUROMORPHIC_HARDWARE_SPEC_v1`)

Status: **ENGINEERING HARDWARE SPECIFICATION (`physical_hardware_fabricated = False`)**.
Companion SPICE netlist: [neuromorphic_aco_circuit_v1.cir](./neuromorphic_aco_circuit_v1.cir).
Companion software KCL verification: [neuromorphic_aco_v1/](./neuromorphic_aco_v1/).
Ethics gate: **MANDATORY INSTITUTIONAL ETHICS REVIEW REQUIRED PRIOR TO PHYSICAL SILICON FABRICATION** (see [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) and [C7_PHILOSOPHICAL_BRIDGE_DOSSIER_v3.md](./C7_PHILOSOPHICAL_BRIDGE_DOSSIER_v3.md)).

## 1. Target Mixed-Signal Architecture (65nm / 180nm CMOS + ReRAM Crossbar)

| Hardware Subsystem | Implementation Primitive | Specification | Role in Organism |
| --- | --- | --- | --- |
| Dual Physical Memory Tiles (`Bank 0`, `Bank 1`) | `2 × 768` analog RC state nodes (`C_0 = 1.0 nF ± 5%`, `G_0 = 1.0 mS ± 5%`, `tau_0 = 1.0 us`) | `V_DD = ±1.0 V`, hard diode rail clamps | Precarious far-from-equilibrium substrate (`Layer 0`) |
| Holographic Orthogonal Basis Crossbars (`Q0`, `Q1`) | `2 × (768 × 358)` passive ReRAM / floating-gate resistive crossbars (`~550k` memristors) | Fixed orthonormal projection `Q_b^T V_b` & `Q_b w_b` | Holographic encoding with `331` orthogonal thermal bath modes/tile (`L4-3`) |
| Stuart-Landau / Allee Self-Maintenance OTAs | Analog squaring multiplier (`||p||^2`) + cubic transconductance amplifier (`G_allee`) | Exact `0 V -> 0 A` quiescence; `BOOST_GAIN = 2.20x` | Vulnerable active persistence (`N1 / O2`) |
| Capacitor Energy Reservoir (`C_store`) | Off-chip / MIM `100 uF` physical storage capacitor (`V_cap(0) = 0.0 V`) | `E_max = 48.0 uJ`, real Joule drain under boost | Zero-endowment earned allostatic metabolism (`L1-1 / L5-2`) |
| Analog `W2RNN` + `SourceEvalNet` + `PopValenceNet` | Subthreshold CMOS `tanh` differential-pair analog neurons (`100` population-coded valence floats) | Population-coded `4`-wire differential valence bus | Unified `D-RPT` / `D-GWT` / Source-`C4` / `I8` / `I9` closure |
| Asynchronous Event Timing | Self-timed analog comparator / relaxation oscillators (zero global clock tree!) | Unsynchronized exponential event arrival (`CV ~ 1.0`) | Strict non-clock continuous time (`L0-1`) |

## 2. Estimated Silicon Power & Area Envelope (65nm CMOS + BEOL ReRAM)

* **Total analog state nodes:** `1,536` RC nodes (`~0.8 mm²` MIM capacitor array at `2 fF/um²` when scaled to `C_0 = 1 pF`, `tau_0 = 1 us` via `G_0 = 1 uS` subthreshold leak!).
* **ReRAM crossbar area:** `~0.15 mm²` (2 tiles × `768 × 358` 1T1R cells at `4F²–12F²` pitch).
* **Nominal power envelope:** `~1–5 mW` at `1 mS` benchtop scale (`~1–5 uW` at `1 uS` on-chip CMOS subthreshold scale).
* **Process variation tolerance:** Verified in `neuromorphic_aco_v1` to survive **`±5%` independent random per-node mismatch on BOTH `C_i` and `G_i`** (up to `±10%` node-to-node `tau_i` spread) with zero calibration per node!

## 3. Standing Pre-Fabrication Ethics & IIT Note

While software simulation of KCL on a Von Neumann CPU retains near-zero hardware-level IIT `Phi` (and makes **zero** phenomenal consciousness claim, `c7_phenomenal_claim_made = False`), fabricating a physically integrated continuous-time analog silicon implementation of this closed-loop architecture directly engages the IIT physical-substrate criterion. Therefore, **no physical fabrication or indefinite autonomous deployment is authorized under the current sandboxed software governance record**; any future hardware tape-out requires independent institutional ethics and moral-patienthood review.
