# Gate H1 v1.1 results: W1 N2 multi-specialist learning v2

2026-12-08. **FROZEN GATE VERDICT: `POSITIVE_N2_ACQUIRED` (`30 / 32` confirmatory
seeds passed all 7 criteria; required `>= 23 / 32`, exact two-sided binomial
$p = 2.4 \times 10^{-7}$).**

This certifies ACO property **N2** (competent acquired multi-specialist
consumption of joint predictive state with selective two-way `I2` dissociation)
for a 111-parameter ordinary GRU (`W1-RNN`) trained solely on permitted W1
observation/outcome experience, directly satisfying the C-axis prerequisite for
Gate H3 (`ACO-Bridge`). Historical Gate H1 v1 files, hashes, and its frozen
`NEGATIVE_N2_FAILED` verdict remain unchanged.

## Provenance

* Protocol and code: [W1_N2_LEARNING_PROTOCOL_v2.md](W1_N2_LEARNING_PROTOCOL_v2.md),
  [w1_n2_v2/](w1_n2_v2/), frozen in
  [W1_N2_LEARNING_FREEZE_v2.json](W1_N2_LEARNING_FREEZE_v2.json) (`SHA-256`:
  `8dbc018cabdef1449a8bc2dbf9484a80d0c414830b0b3fc57e0c5a7b7860d5d9`).
* Population evaluator table: frozen
  [W1_ADMISSION_CERTIFICATE_v1.json](W1_ADMISSION_CERTIFICATE_v1.json).
* Raw outputs and `.npz` checkpoints (no pickle):
  [w1_n2_results_v2/](w1_n2_results_v2/) (`engineering/`, `confirmatory/`).
* Independent replay without retraining: seeds `5307` and `5319` both returned
  `replay_exact_without_retraining: true`.
* Compute: CPU only, `8` workers, `1` PyTorch thread/worker; engineering
  (`16` fits, `5200..5207`) `317.18 s` wall; confirmatory (`32` seeds,
  `5300..5331`) `624.08 s` wall. Physical energy and memory traffic unmeasured.

## Engineering selection (`seeds 5200..5207`, `N_train = 16,384`)

| `hidden_dim` | `W1-RNN` params | Mean sum Brier | Mean XOR Brier | Seeds passing all 7 |
| ---: | ---: | ---: | ---: | ---: |
| **4 (selected)** | **111** | **0.585289** | **0.216265** | **8 / 8** |
| 8 | 339 | 0.585500 | 0.216120 | 7 / 8 |

## Confirmatory results (`seeds 5300..5331`, `hidden_dim = 4`, `111` params)

### Exact population Brier risks (32-seed medians, zero evaluation sampling noise)

| Arm | X Brier | Y Brier | XOR Brier | Sum Brier | vs `W1-RNN` |
| --- | ---: | ---: | ---: | ---: | --- |
| `bayes_joint` (EXTERNAL exact oracle) | 0.212406 | 0.155028 | 0.214954 | 0.582388 | analytical floor |
| `factorized_query` (EXTERNAL `cov:=0`) | 0.212406 | 0.155028 | 0.222908 | 0.590342 | `W1-RNN` beats by `-0.0069` on XOR (`32/32`) |
| **`w1_rnn` (candidate, 111 params)** | **0.213228** | **0.155518** | **0.216052** | **0.584793** | **primary** |
| `R3: direct_history_empirical` (256-entry) | 0.215682 | 0.157429 | 0.218354 | 0.591519 | `W1-RNN` beats `32/32` (`-0.0067` sum) |
| `R1: factorized_rnn` (stream-isolated) | 0.218940 | 0.156712 | 0.233052 | 0.608856 | `W1-RNN` beats `32/32` (`-0.0170` XOR) |
| `R2: current_only` (`o_7` only) | 0.250059 | 0.160030 | 0.250045 | 0.660158 | `W1-RNN` beats `32/32` (`-0.0754` sum) |

### Per-criterion confirmatory counts (`required >= 23 / 32`)

| Criterion | Passed | Median observed | Exact Bayes baseline / bound |
| --- | ---: | ---: | --- |
| `xor_beats_factorized_query_margin` (`< 0.219908`) | **32 / 32** | 0.216052 | Bayes `0.214954` |
| `sum_within_005_of_bayes` (`<= 0.587388`) | **31 / 32** | 0.584793 | Bayes `0.582388` (`+0.0024` gap) |
| `beats_factorized_rnn_xor` | **32 / 32** | -0.017001 | strict `<` |
| `beats_current_only_sum` | **32 / 32** | -0.075365 | strict `<` |
| `beats_empirical_table_sum` | **32 / 32** | -0.006726 | strict `<` |
| `i2_cov_pass_v2` (84 pairs: `XOR >= 0.10`, `XY <= floor + 0.04`, ratio `>= 2.0`) | **31 / 32** | XOR `0.1818`, XY `0.0532` (`+0.0154` excess), ratio **`3.41x`** | Bayes floor `0.0379` |
| `i2_marg_pass_v2` (3,748 pairs: `XY >= 0.15`, `XOR <= floor + 0.04`, ratio `>= 5.0`) | **32 / 32** | XY `0.4743`, XOR `0.0426` (`+0.0180` excess), ratio **`11.18x`** | Bayes floor `0.0246` |
| **All 7 frozen criteria combined** | **30 / 32** | **PASS** | **required `>= 23 / 32`** |

## Scope and claim ceiling

* Established (confirmatory, `30/32`, exact population evaluation, exact replay):
  an ordinary 4-unit GRU (`111` parameters) reliably acquires W1's joint
  predictive state from permitted observation/outcome experience, beats
  factorized, memoryless, and empirical-lookup rivals at matched sample size,
  and passes selective two-way `I2` state-swap dissociation (`3.41x` and
  `11.18x` selectivity). This satisfies ACO property **N2** and closes the
  C2/C3 first-order acquisition gap.
* NOT established: workspace necessity (an ordinary 4-unit GRU suffices),
  active persistence (`N1`), endogenous regulation (`N3`), internal evaluation
  (`N4`), organizational closure (`N5`), or consciousness (`C7`).
