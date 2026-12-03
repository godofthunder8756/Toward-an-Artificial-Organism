# P5zw learn a witness basis for functional correction

Keep the four-data, two-witness circuit, equal rank-two correction
cost, frozen reserve and frozen heads. Change which two
projections the observer stores. Compare P5zs's PCA projection,
a seeded random orthonormal projection, and a learned projection
initialized from PCA. The learned fit uses the original healthy
head outputs to optimize how useful the two numbers are for
repair. Runtime contains no clean data copy or task label.

Use the same P5r half healthy and half overwrite development
mixture as P5zt. Share the physical stimulus and independent
observation noise across projections. Fit the learned pair by
thin QR of a 24-by-2 parameter before each forward pass. Apply
rank-two correction in that basis and evaluate the frozen reader.
The targets are healthy logits centered at the appropriate
decision thresholds and scaled to their developmental deviations
with .1 floor. Use smooth L1 plus binary cross entropy with those
scaled logits' sigmoid as soft target. Weight .5 for repair and
.25 for each of the two hypothetical report conditions. Use
AdamW at .005 for 20 passes, batch 256 and gradient norm cap 1.
The PCA and random comparators require no fit to downstream
outcomes. Keep the same sensor and correction dimension.

Use fresh held-fixed observation tags 83400–83407. Use the same
mixed fault proportions as P5zt, including held-out zeroing.
Require .003 less matched weighted decision error versus both
controls in six of eight seeds under an identical token count.
The PCA's development 80th-percentile residual threshold fixes
the token count in each test batch. The other projections use
their own residual rankings with that budget. Also report
unconditional correction, no correction, and per-fault error.
Priors are .9 for valid audits and .45 for the comparative gate.
This is an offline comparison without a live payoff claim.

| Admission | Answer |
| --- | --- |
| Q1 | Test whether the integrity circuit can learn what to monitor for repair. |
| Q2 | Can training the protected directions improve useful corrections? |
| Q3 | Exact power and orthogonality checks or held-out value can fail. |
| Q4 | Equal information-bearing dimension, data work, sensor noise, and token budget across PCA, random, and learned directions. |
| Q5 | Earlier witness control works with a generic high-variance projection. |
| Q6 | Deploy the acquired directions and measure both actual actions. |
| Q7 | Test dynamic directions or a higher-order role without increasing protected payload. |
| Q8 | A two-dimensional parameter and the existing correction path. |
| Q9 | Engineering discovery. |
| Q10 | Supplied observer interface, correction law and held-fixed context. |
| Q11 | Learned Layer 4 assessment with Layer 0/1 correction. |
| Q12 | Dimension, budgets, readouts and training targets remain supplied. |
| Q13 | Distinguishes selecting signals for high variance from acquiring information for useful upkeep. |

Q-EXIST and Q-CAUSE use equal-rank reinstatement. Q-LEARN fits
only the witness directions. Q-NECESSITY/VALUE compares the
same repair operation in all bases. All variables are simulated.
