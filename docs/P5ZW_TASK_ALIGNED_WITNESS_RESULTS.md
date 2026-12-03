# P5zw task-aligned witness directions

**COMPARATIVE GATE MISSED IN 8/8.** Training the two maintained
witness directions on healthy head outputs improves matched
decision fidelity over random directions in all eight substrates.
The trained directions improve on PCA in six. The largest paired
improvement over PCA is .15 percentage points, below the .30-point
margin. The design was frozen at `c94873e6`.

| Witness directions | Median matched-budget error | Median error with correction on every case |
| --- | ---: | ---: |
| PCA | .42% | .49% |
| Random orthonormal | 1.10% | 1.07% |
| Learned from head fidelity | .37% | .39% |
| No correction | 1.29% | — |

Median paired improvements are .05 percentage points over PCA
and .78 over random directions. The three active arms spend the
same number of tokens in each batch. They have the same two powered
witness slots and correction rank. The learned fit uses healthy
head outputs in development. Test correction uses only the two
recorded witness values and the current carrier. The study measures
decision fidelity under the registered faults and fixed observations.
Fitted bases, spending, repaired decisions and scores replay exactly.
