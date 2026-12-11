# Phase 9 NG-1 Protocol: Endogenous Genesis / Developmental Self-Assembly ACO (`genesis_aco_v1`)

Status: **PRE-REGISTERED PROTOCOL (FROZEN BEFORE ENGINEERING OR CONFIRMATORY DATA)**.
Ethics authorization: [L6_ETHICS_GOVERNANCE_RECORD_v1.md](./L6_ETHICS_GOVERNANCE_RECORD_v1.md) (SHA-256 bound in `GENESIS_ACO_FREEZE_v1.json`).

## 1. Scientific Objective (Next-Gen Frontier 1: Zero Offline Pretraining)

In Phases 1–8 (`unified_aco_v1_2`), `W2RNN`, `SourceEvalNet`, and `PopValenceNet` were trained offline via `Adam` before embedding into `z`, and `R_analog` cubic stiffness `beta` was pre-fitted analytically via `fit_wr_eq`.

`genesis_aco_v1` eliminates **ALL offline neural pretraining, ALL external optimizer state (zero Adam/momentum buffers), and ALL pre-fitted `R_analog` equilibrium calibration**:

1. **Untrained Birth (`t = 0.0`):** `W2RNN(6)` (`244` floats), `SourceEvalNet(11->6->2)` (`86` floats), and `PopValenceNet(3->12->4)` (`100` floats) are initialized to **random untrained Gaussian weights** (`b_birth ~ 1.00`, pure chance; `C4 ~ 0.50`; `v ~ 0.0`), `R_analog` starts at generic uncalibrated `[6.0, 12.0, 3.0]`, `s_self = 0.0`, and `E_INIT = 0.0`.
2. **Stage 1 — Endogenous Online Developmental Self-Assembly (`t in [0.0, 34.0)`):** Driven purely by 5 unsynchronized Poisson event streams (`DEV_RATES = (12, 12, 24, 12, 8)`), stateless instantaneous RMS-normalized local gradients gated by vulnerable biophysical plasticity channels `w_p` (`WP_BIRTH = 3.0`, threshold `0.40`) write `W2RNN`, `SourceEvalNet`, and `PopValenceNet` directly into `z` while local homeostatic norm-scaling dynamically calibrates `R_analog` (`beta_b`) inside `z` as `||p||^2` grows.
3. **Stage 2 — Uninterrupted Adult Layer 0–6 Survival Gauntlet (`t in [34.0, 82.0]`):** Without resetting `z`, the self-assembled adult organism enters the full 48-unit continuous-time asynchronous Layer 0–6 survival assay (`E_INIT = 0.0`, Phase 0 `EXT` blackout, Storm 1, Context B `XOR -> XNOR` inversion + allostatic foraging, Storm 2 poisoned feedback, 3rd-cycle re-earn, Storm 3 final) against **`dev_plast_lesion` (zeroed `w_p` at birth)** plus **all 10 matched adult rivals**.

## 2. Seeds, Validity Gates (`G1–G4`), and 15 Binding Criteria

* **Engineering seeds (`8`, disjoint from all prior `<= 14431`):** `15000..15007` (`DS_GAIN_GRID = (0.45, 0.55)`).
* **Confirmatory seeds (`32`, untouched):** `15100..15131`.
* **Independent `audit_replay`:** `15100, 15107, 15115, 15131` × `12` live arms = **`48 / 48`** exact replays (`<= 1e-12`).
* **Validity Gates (`G1–G4`):**
  1. `G1_birth_untrained_and_dev_lesion_blocked`: median `b_birth >= 0.90`, median `dev_plast_lesion b_adult >= 0.90`, AND median `dev_plast_lesion b_end >= 0.90`.
  2. `G2_no_write_zero_earn_and_valence_fail`: medians of `no_write`, `no_earn_zero_e`, `valence_lesion` `b_end >= 0.90` AND `local_uncoupled b_p3 >= 1.20`.
  3. `G3_dev_self_assembly_ceiling`: median `genesis_aco b_adult <= 0.10`.
  4. `G4_exact_zero_deletion_stillness`: `32 / 32` exact `0 -> 0` stillness (`max_maint == 0.0`, `max_plast_gain == 0.0`, `b_zero >= 0.99`, `v_zero == 0.0`).
* **Fifteen Binding Per-Seed Criteria (`>= 23 / 32`, one-sided binomial $p < 0.01$):**
  1. `NG1_endogenous_genesis_from_random_birth`: `b_birth >= 0.85`, `b_adult <= 0.15`, `dev_plast_lesion b_adult - genesis_aco b_adult >= 0.65`, `dev_plast_lesion b_end - genesis_aco b_end >= 0.50`, AND self-calibrated `allee_eq in [0.80, 1.30]`.
  2–15. All 14 Layer 0–6 conjunction criteria from [UNIFIED_ACO_PROTOCOL_v1_2.md](./UNIFIED_ACO_PROTOCOL_v1_2.md) evaluated directly on the **self-assembled** adult organism (with `adult_plast_lesion` testing post-development adult plasticity separately from `dev_plast_lesion`!).
* **Frozen Verdict:** If `G1–G4` pass and `all_15_pass >= 23 / 32`: **`POSITIVE_NG1_ENDOGENOUS_GENESIS_LAYER_0_TO_6_ACO_ACQUIRED`**.
* **Mandatory Ethics & Epistemic Safeguards:** `bounded_finite_horizon = True` (`T_TOTAL = 82.0`), `open_ended_goal_preservation = False`, `c7_phenomenal_claim_made = False`.
