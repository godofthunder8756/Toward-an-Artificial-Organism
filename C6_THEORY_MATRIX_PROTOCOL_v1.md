# Gate H5-B Protocol: `C6` Theory-Divergence Perturbation Matrix (`c6_theory_matrix_v1`)

Status: Ready for human-approved SHA-256 freeze (`C6_THEORY_MATRIX_FREEZE_v1.json`) per user authorization ("Proceed with all three sequentially", 2026-12-09).

Governance: [constitution v3](./ACI_RESEARCH_CONSTITUTION_v3.md), [target construct ACO v1](./ACI_TARGET_CONSTRUCT_v1.md), [Gate H5 overview](./GATE_H5_C5_C6_C7_PROTOCOL_v1.md), [Gate H4 v1.1 certified results](./C4_N4_EVALUATION_RESULTS_v1_1.md).

---

## 1. Scientific Purpose (Explicitly NOT a Consciousness Score)

Per [ACI_TARGET_CONSTRUCT_v1.md](./ACI_TARGET_CONSTRUCT_v1.md), `C6` rejects additive "consciousness indicator checklists." Instead, Gate H5-B applies **five targeted, parameter-matched or checkpoint-matched architectural perturbations** directly to the certified `4,095`-trace `N1-N5` ACO organism (`W1RNN(4) + EvalNet(9 -> 4 -> 1) + 21-bit R_maint`, zero protected weights) across `32` fresh untouched confirmatory seeds (`8600..8631`), mapping **replicated causal dissociations where major consciousness theories (RPT, GWT, HOT, AST, PP, IIT) make genuinely divergent structural predictions**.

No perturbation outcome is combined into a consciousness score or equated with phenomenal experience (`C7`).

---

## 2. Baseline and Five Theory-Divergence Perturbations (`8600..8631`)

Every seed trains and deploys the exact certified Gate H4 v1.1 `4,095`-trace `N1-N5` baseline (`B_o3 = 345`, `N4` surge `B_base = 365, surge = 1.60x, B_boost = 350, R_bank = 8`, `N4_THRESH = 0.35`, `persistent_global_valence_broadcast = False`) and evaluates five targeted perturbations on the exact same `W1` and fault streams:

1. `D-RPT` (recurrent feedback cut via matched-capacity feedforward `FFHistNet(8 -> 10 -> 3)`):
   - Replaces recurrent `W1RNN(4)` (`123` params) with a purely feedforward MLP `FFHistNet(8 -> 10 -> 3)` having the **exact same `123` scalar parameters** (`8*10 + 10 + 10*3 + 3 = 123`), quantized in `K = 8` bipolar bit-planes (`984` cognitive bits) inside the exact same `4,095`-trace vulnerable substrate (zero protected weights, zero recurrence).
   - Divergence tested: RPT emphasizes recurrent feedback processing, whereas feedforward-compatible functionalist accounts predict preservation of `W1` competence, `O3` survival, and `N4` surge rescue when parameter capacity and input history are matched.
2. `D-GWT` (shared-bottleneck split via isolated parallel channels `SplitChannelRNN`):
   - Replaces `W1RNN(4)`'s single shared `4`-unit recurrent bottleneck (`S_X, S_Y, S_XOR` reading one shared `h_t`) with **three causally isolated parallel consumer RNNs** (`GRUCell(3, 2)` for `X`, `GRUCell(3, 2)` for `Y`, `GRUCell(3, 2)` for `XOR`; `45 * 3 = 135` params = `1,080` cognitive bits, proportionally scaled `B_o3 = 374`, `B_base = 396`, `B_boost = 380` to preserve exact write-fraction parity).
   - Divergence tested: GWT emphasizes a shared low-dimensional global broadcast bottleneck; modular/parallel accounts test whether `W1` competence, `O3` persistence, and `N4` rescue survive when consumers share zero latent hidden state, while cross-consumer shared-state swaps (`I2` shared-state unity) are eliminated by construction.
3. `D-HOT_AST` (second-order internal evaluator decoupling on the exact `aco_baseline` checkpoint):
   - Evaluates `e_lesion` (zeroing `E`'s `360` vulnerable bits) and `first_order_confidence` (replacing internal bookkeeping `E` with first-order external uncertainty `1 - 2*|p_XOR - 0.5|`) on the exact same deployed `4,095`-trace checkpoint.
   - Divergence tested: HOT and AST predict a sharp double dissociation where first-order `O3` competence (`W1` Brier, `I2`, `I3`, `O3` survival) stays completely intact while second-order metacognitive rescue (`N4` `meta_loss`, `lq_brier`, `I4-C` silent-damage `AUROC`) collapses; pure first-order accounts treat first-order `O3` integrity as sufficient.
4. `D-PP` (precision-weighted routing cut to coarse binary gating on the exact `aco_baseline` checkpoint):
   - Replaces continuous covariance-precision routing `u = clip(0.5 - 5.5 * cov_hat, 0.15, 0.85)` with coarse sign-only binary switching (`u = 0.80` if `cov_hat < 0` else `0.20`), holding total write budget `B_o3 = 345` and sign-direction accuracy (`dir_agree = 1.000`) strictly identical.
   - Divergence tested: Predictive Processing predicts graded precision-weighted allocation is functionally essential under resource scarcity and coarse binary over-gating causes bank starvation on low-`|cov|` epochs; discrete-gating accounts predict sign-only switching suffices.
5. `D-IIT` (physical cross-bank causal partition cut on the exact `4,095`-trace substrate):
   - Partitions `R_maint` into two causally isolated bank-local repair circuits (`R_0` maintaining Bank 0 only, `R_1` maintaining Bank 1 only; zero cross-bank causal coupling in repair computation) vs unified `aco_baseline` (`21`-bit `R_maint` split `10` Bank 0 / `11` Bank 1 jointly maintaining BOTH banks).
   - Applies **unilateral Bank-0 `R`-interception** (blocking writes ONLY to `R` traces inside Bank 0 while leaving Bank 1 `R` writes untouched) to both `aco_baseline` and `D-IIT`, measuring **Bank-1 cognitive degradation (`bank1_cog_drop`)** and overall `O3` Brier alongside normal un-intercepted survival.
   - Divergence tested: IIT and strong organizational unity (`O4`) distinguish unified cross-bank interdependence (unilateral Bank-0 `R` loss cascades across Bank 1) from modular fault-isolated sub-substrates (Bank 1 remains intact under unilateral Bank-0 `R` loss), whereas pure input-output functionalism treats modular `D-IIT` as equivalent or superior.

---

## 3. Seed Registry, Independent Audit/Replay, and Reporting Rule

- Disjoint registered confirmatory seeds: `8600..8631` (`32` untouched seeds, strictly disjoint from all prior blocks `0..8531` and `9001..9016`).
- Independent trace audit and fresh-instance replay without retraining: `8600, 8607, 8615, 8631` (`4` seeds x `12` key arm traces = `48 / 48` JSONL trace files and `48 / 48` exact arm replays).
- Reporting rule (descriptive causal matrix, zero consciousness scoring):
  - For each of the 5 perturbations, report median and mean effect sizes (`delta` vs `aco_baseline`), exact seed win/loss counts out of `32`, exact two-sided / one-sided binomial $p$-values, and which theories' predictions were supported vs strained by the empirical dissociation.
  - Verdict string records `MATRIX_COMPLETE_VALID_AND_REPLAYED` when all validity gates (`G1-G4`) and `48 / 48` audits/replays pass (never a binary "conscious / not conscious" label).
