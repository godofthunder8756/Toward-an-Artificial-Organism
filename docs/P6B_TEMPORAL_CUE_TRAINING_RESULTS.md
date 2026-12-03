# P6b earlier supervision of a delayed world cue

**TEMPORAL RETENTION GATE MISSED IN 8/8. PRESERVATION CHECK
PASSED IN 8/8.** Training at cue arrival and after two later
updates leaves the fourth query near chance. Simultaneously
distilling the original task decisions reduces interference
substantially across all three training arms. The design was
frozen at `800280aa`.

| Mode | First cue AUROC | Fourth cue AUROC | Original decision mismatch |
| --- | ---: | ---: | ---: |
| Inherited P6a adapted carrier | .9818 | .5145 | 32.18% |
| Continue with balanced final cue supervision | .9880 | .5040 | 4.57% |
| Add weight to final fourth-cue supervision | .9882 | .5055 | 4.91% |
| Supervise the fourth cue at two earlier points | .9890 | .5296 | 4.69% |

The added preservation training reduces original mismatch while
retaining the first world cue. No arm meets the original P6a
joint gate. The comparison holds inference, budget, training
histories and labels fixed. The temporal taps operate only in
training. The reported rates refer to fixed observations and
comparison with the frozen carrier's outputs. They do not
measure live task payoff. The acquired checkpoints and all
held-out cue and integrity readouts replay exactly.
