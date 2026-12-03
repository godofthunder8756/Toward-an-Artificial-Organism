# P6c locate the missing fourth cue

**Engineering audit of P6b's TEMPORAL arm.** Fit equally expressive
external probes at successive checkpoints. Determine whether the
fourth cue can be read when it arrives and where it becomes less
readable during the later updates or powered wear. Use the P5r
development histories to fit probes and the archived independent
P6b test histories to score them. Freeze all carrier weights.

Compare recurrent output immediately after the fourth probe,
recurrent output after the sixth, the state after the remaining
early wear, and the powered late state before and after the
administered late fault. Transform all taps to the maintained
basis, adding no discrepancy features. Every probe is a 24-input,
32-tanh-unit head with two binary outputs. Fit for 20 AdamW
epochs at .003, using batch size 192, the same seed and sample
order across taps, and the P6a first and fourth cue targets.

Prespecify three findings. Readability at arrival requires a
fourth-cue AUROC of .80. Loss during recurrence requires that
arrival criterion and a drop of .15 between the fourth and
sixth output. Loss across wear requires a sixth-output AUROC
of .80 and a drop of .15 between the sixth output and late
pre-fault state. Count each in eight substrates and require six
for a broadly replicated finding. A late probe AUROC of .80
with a .10 advantage over the deployed fourth-cue readout also
counts as evidence for available but unused readout information.
These are comparative decoder results with no general claim
about recoverability by every class of probe. The first cue is
an internal positive control. Verify that the diagnostic taps
leave the deployed predictions unchanged. Priors are .8 for
arrival readability, .6 for recurrent loss, .3 for wear loss
and .25 for available but unused late information.

| Admission | Answer |
| --- | --- |
| Q1 | Locate a persistence bottleneck for accessing multiple contents from one maintained state. |
| Q2 | Is the fourth cue readable on arrival and at which transition is its readout lost? |
| Q3 | No early readability, no registered loss in later taps, or diagnostic changes to inference. |
| Q4 | Same decoder, feature dimension, training data and label access at each checkpoint. |
| Q5 | P6b preserves the original decisions and the first cue while still missing the fourth. |
| Q6 | Modify recurrent writes or wear protection at the measured loss point. |
| Q7 | Try explicit query-conditioned encoding or a separate test of late readout learning. |
| Q8 | Fixed carrier with external read-only probes. |
| Q9 | Competence diagnosis under the current maintenance law. |
| Q10 | Measures probe readability under this model, not a deployed behavioral mechanism. |
| Q11 | Temporal persistence of external content as a prerequisite for selective access. |
| Q12 | Simulated upkeep and cue schedule remain supplied. |
| Q13 | Distinguishes a predictable readout limitation from a likely temporal writing bottleneck. |

Q-EXIST and Q-LEARN concern the diagnostic probes only. Q-CAUSE
audits that the probes leave the deployed readout unchanged.
Q-NECESSITY/VALUE compares probe families along the same carrier.
