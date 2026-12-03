# P6t acquired two-channel observer upkeep live

**TIMING GATE PASSES IN 8/8 UNDER BOTH ACCESS LAWS.** The
calibration-only causal gate passes in 5/8 under each law,
and the joint live behavior gate passes in 0/8. The design
was frozen at `c09c6c47`.

| Live measure | Matched access | Shifted access |
| --- | ---: | ---: |
| Paired calibration MSE gain over the stronger fixed scheduler | +.00771 | +.00983 |
| Closed-port detector criterion versus opportunistic references | 7/8 | 6/8 |
| Paired closed-port overwrite / erasure AUROC gain | +.09938 / +.15927 | +.08464 / +.08775 |
| Late recommendations changed by calibration-only swap | 10.35% | 13.22% |
| Paired gain in world-query accuracy over the stronger timing rival | −.130 percentage points | 0.000 percentage points |
| Paired gain in original payoff over the stronger timing rival | −.00065 | −.00326 |

The two fixed schedulers receive the same timing allowance.
The learned arm acts on its own late detector. Controls
spend their late corrections on the same recipients, holding
that work fixed. The calibration intervention borrows the
MAX_ERROR value without changing the recipient's actual
current data or its raw witness. It tests the path from a
first scheduling action to future evaluation. A small
average calibration error does not guarantee better original
actions or payoff.

When the later reference port opens, DIRECT's median
overwrite / erasure AUCs are .9255 / .9913 under shift
while LEARNED reaches .7975 / .8472. Those open cases expose
an observation the maintained observer may lack. The live
acquisition result is therefore scoped to upkeep and
closed-port observation. All conditions pass the matched
resource and history audits, and the archived live outcomes
replay.
