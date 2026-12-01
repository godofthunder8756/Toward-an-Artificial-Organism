# P5h results: control failure leaves accumulation undetermined

Engineering/discovery, 2026-12-01. Protocol/code/tests committed at
`0d61e49e` before any training. No recipe changes, restarts or confirmation.

## Declared result

**UNDETERMINED**, exactly as the prospective validity rule requires. Both
CARRY and RESET achieve 0.500 late greedy accuracy in all eight seeds.
RESET therefore fails the one-sample competence check (within .03 of .6
in at least 6/8). This is not evidence that the architecture cannot accumulate.

## Values

Eight seeds 6800–6807; 400 updates per arm. CARRY−RESET and CARRY minus
history-erased CARRY are 0.000 in every seed. All-history Bayes late accuracy
ranges .9532–.9627; window10 .7330–.7410. The world contains ample information,
but this training recipe does not even demonstrate the simpler control.

## What was found

The isolated weak-evidence task still collapses into a fixed report under
the existing long-discount A2C recipe. Independent code review found no
blocking implementation defect. It identified a prospective optimization
confound: RESET's critic has no clock, although the remaining finite-episode
return varies by time. A good one-sample actor has expected return about
54.43 at step 1 and .60 at step 100 for gamma .998. The immediate action
advantage is small beside this critic fit and long-horizon return variance.
This is a plausible explanation, not a causally established diagnosis.

## Against expectations

Validity was assigned .90 probability and failed. The history gate (.65)
cannot be interpreted because validity failed. No training budget was
extended or seed discarded after observing this failure.

## Reading and limits

Ordinary sufficient statistics remain sufficient analytically. Q-LEARN is
undetermined under this recipe; Q-CAUSE and value are not demonstrated.
No Layer 4 or Layer 5 credit changes; no consciousness inference.
One observation distribution, one architecture and fixed small budget.
All-history erasure would demonstrate history use, not a uniquely isolated
accumulator. A clockless RESET critic is a limitation of this diagnostic.

## Files and verification

`lab/p5h_accumulate/discovery/`: raw.json, scores.json, REPORT.md and sixteen
checkpoints. `lab/p5h_discovery.log`: complete log, no training errors.
Report byte replay and score equality verified. Source hashes, all checkpoint
hashes, clean tracked design tree and all nine loaded project modules against
the design commit verified (LF-normalized git comparison for Windows CRLF).
267 pre-existing tests passed; six new diagnostic tests passed.

## Next discriminator

A separately registered engineering diagnostic can set gamma=0 on fresh
seeds. Because actions do not change future observations or latent state,
the Bayes-optimal action at each step is unchanged. Immediate reward targets
remove finite-horizon value variation and future reward variance while
retaining recurrent state and within-rollout backpropagation. Success would
localize a learning-recipe bottleneck; it would not establish the original
gamma .998 recipe or long-horizon maintenance competence.

## Safety

Simulated variables only; operator control remains outside world and return.
No self-preservation or shutdown-resistance objective. All changes additive.
