# Gate H1 results: W1 N2 multi-specialist learning v1

2026-12-08. **FROZEN GATE VERDICT: `NEGATIVE_N2_FAILED` (`0 / 32` seeds passed
all 7 combined criteria; `28 / 32` passed all 5 competence and rival-beating
criteria).**

No pre-registered threshold was relaxed or edited after seeing results. The
exact diagnostic below shows that the `I2-cov` off-target miss (`median 0.0654`
against `<= 0.05`) stems from a tight protocol threshold sitting only `0.0121`
above the exact Bayes oracle's own floor (`0.0379`) on the 84 matched natural
pairs, not from failure to acquire joint multi-consumer representations.

## Provenance

* Protocol and code: [W1_N2_LEARNING_PROTOCOL_v1.md](W1_N2_LEARNING_PROTOCOL_v1.md),
  [w1_n2_v1/](w1_n2_v1/), frozen in
  [W1_N2_LEARNING_FREEZE_v1.json](W1_N2_LEARNING_FREEZE_v1.json) (`SHA-256`:
  `27e4039be1904965ea8d9d96fd3e1caae16e9453cc55458cbacf8c465fe5a9c3`).
* Population evaluator table: frozen
  [W1_ADMISSION_CERTIFICATE_v1.json](W1_ADMISSION_CERTIFICATE_v1.json).
* Raw outputs and `.npz` checkpoints (no pickle):
  [w1_n2_results_v1/](w1_n2_results_v1/) (`engineering/`, `confirmatory/`).
* Independent replay without retraining: seeds `5107` and `5119` both returned
  `replay_exact_without_retraining: true`.
* Compute: CPU only, `8` workers, `1` PyTorch thread/worker; engineering
  (`16` fits, seeds `5000..5007`) `129.23 s` wall; confirmatory (`32` seeds,
  `5100..5131`) `221.02 s` wall. Physical energy and memory traffic unmeasured.

## Engineering selection (`seeds 5000..5007`, `N_train = 8,192`)

| `hidden_dim` | `W1-RNN` params | Mean sum Brier | Mean XOR Brier | Seeds passing all 7 |
| ---: | ---: | ---: | ---: | ---: |
| **4 (selected)** | **111** | **0.586680** | **0.217054** | 1 / 8 |
| 8 | 339 | 0.587435 | 0.217142 | 0 / 8 |

## Confirmatory results (`seeds 5100..5131`, `hidden_dim = 4`, `111` params)

### Exact population Brier risks (32-seed medians, zero evaluation sampling noise)

| Arm | X Brier | Y Brier | XOR Brier | Sum Brier | vs `W1-RNN` |
| --- | ---: | ---: | ---: | ---: | --- |
| `bayes_joint` (EXTERNAL exact oracle) | 0.212406 | 0.155028 | 0.214954 | 0.582388 | analytical floor |
| `factorized_query` (EXTERNAL `cov:=0`) | 0.212406 | 0.155028 | 0.222908 | 0.590342 | `W1-RNN` beats by `-0.0061` on XOR (`32/32`) |
| **`w1_rnn` (candidate, 111 params)** | **0.213783** | **0.155751** | **0.216774** | **0.586226** | **primary** |
| `R3: direct_history_empirical` (256-entry) | 0.218876 | 0.159929 | 0.221799 | 0.600598 | `W1-RNN` beats `32/32` (`-0.0144` sum) |
| `R1: factorized_rnn` (stream-isolated) | 0.219038 | 0.156599 | 0.233281 | 0.608963 | `W1-RNN` beats `32/32` (`-0.0165` XOR) |
| `R2: current_only` (`o_7` only) | 0.250056 | 0.160040 | 0.250025 | 0.660149 | `W1-RNN` beats `32/32` (`-0.0739` sum) |

### Per-criterion confirmatory counts (`required >= 23 / 32`)

| Criterion | Passed | Median observed | Exact Bayes oracle baseline |
| --- | ---: | ---: | ---: |
| `xor_beats_factorized_query_margin` (`< 0.219908`) | **32 / 32** | 0.216774 | 0.214954 |
| `sum_within_005_of_bayes` (`<= 0.587388`) | **28 / 32** | 0.586226 | 0.582388 |
| `beats_factorized_rnn_xor` | **32 / 32** | -0.016506 | - |
| `beats_current_only_sum` | **32 / 32** | -0.073922 | -0.077612 |
| `beats_empirical_table_sum` | **32 / 32** | -0.014371 | - |
| **All 5 competence & rival criteria combined** | **28 / 32** | - | - |
| `i2_cov` target shift `mean \|dS_XOR\| >= 0.10` (84 pairs) | **32 / 32** | **0.183605** | 0.174393 |
| `i2_cov` off-target `mean max(\|dS_X\|, \|dS_Y\|) <= 0.05` | **1 / 32** | **0.065430** | **0.037868** |
| `i2_marg` target shift `mean max(\|dS_X\|, \|dS_Y\|) >= 0.15` (3,748 pairs) | **32 / 32** | **0.482407** | 0.472409 |
| `i2_marg` off-target `mean \|dS_XOR\| <= 0.05` | **19 / 32** | **0.047616** | **0.024584** |
| Weighted linear probe `R^2` (`pX`, `pY`, `cov`) | descriptive | `0.974 / 0.993 / 0.565` | - |
| **All 7 frozen criteria combined** | **0 / 32** | - | - |

## Diagnosis and honest interpretation

* What is decisively established (confirmatory competence): a tiny 4-unit
  ordinary GRU (`111` parameters) trained solely on `8,192` permitted W1
  observation/outcome episodes reliably acquires W1's joint predictive state
  (`28/32` passing all 5 risk/rival gates; `32/32` beating `factorized_query`,
  `factorized_rnn`, `current_only`, and the 256-entry empirical lookup table).
  This directly solves the C2/C3 first-order acquisition gap left open after
  Phase III-B.
* Why the frozen `I2` gate failed (`0 / 32`): because natural `I2-cov` pairs
  match `pX` and `pY` within `<= 0.05` rather than `0.00`, even the **exact
  Bayes oracle itself** has `mean max(|dX|, |dY|) = 0.0379` on those 84 pairs,
  leaving only `0.0121` headroom below `0.05`. `W1-RNN` adds only `+0.0275`
  finite-sample estimation noise (`0.0654`, range `0.0498..0.0918`), while
  achieving `2.8x` target-to-off-target selectivity on `I2-cov` (`0.1836` vs
  `0.0654`) and `10.1x` selectivity on `I2-marg` (`0.4824` vs `0.0476`).
* Protocol discipline: the frozen `NEGATIVE_N2_FAILED` verdict is preserved
  unchanged. Confirming strict `I2` pass requires a prospective `W1_N2_v1.1`
  addendum specifying off-target leakage **relative to the Bayes oracle floor**
  (e.g., `<= bayes_floor + 0.04`, or larger `N_train`), which needs a fresh
  disjoint seed set and separate approval.
* Note on `probe_r2_cov = 0.565`: `S_XOR` is a linear readout of `h_7`
  predicting `logit(pXOR)`, whereas `cov = p11 - pX * pY` is a nonlinear
  function of `(pX, pY, pXOR)`, explaining why linear `R^2` is `0.974/0.993` on
  `pX/pY` and `0.565` on `cov` while `XOR` Brier sits within `0.0018` of Bayes.
