# Where P7bg loses the earned sensing loop

The P7bg replay recovered all 52 arm-specific offers where the world action
changed earnings, plus the equal-earnings offer with three independent
effects. These 53 rows correspond to 34 distinct substrate, cohort, life and
round combinations. Some readers reproduced the same underlying case.

The original and record-suppressed branches used the same paid work and
motor command at the first offer. The reciprocal balance check then asked
whether exchanging only the next balances exchanged both work choices. It
passed in 22 rows. Twelve of the other rows chose the same next work, and
18 changed work without passing both directions of the balance check.

| World reader | Earnings changes | Original branch earned more | Reciprocal balance check | Extra unit funded protection | Extra unit funded rewiring | Extra unit funded a probe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LONG | 18 | 6 | 9 | 6 | 1 | 2 |
| SHORT | 19 | 5 | 7 | 4 | 2 | 1 |
| DIRECT | 15 | 6 | 6 | 4 | 2 | 0 |

In every mediated row, the lower-earning branch had zero units and saved.
The higher-earning branch had one unit. The original branch earned that
unit in five mediated rows and spent it on protection or rewiring each time.
The three probe returns came from record-suppressed branches in two shifted
lives. At round 13, the restored probe record had a causal effect on the
monitor's estimate in both lives. Suppressing that record changed neither
the raw-cue wiring decision nor the motor error at that offer. This locates
another break after the first paid return, even on the branch where it
occurred.

## Check whether spending the unit on sensing is enough

For each of the 22 mediated rows, replay the higher-earning branch once
with the existing one-unit probe at the next offer. Match contemporaneous
paid work in the no-write control. Use the frozen motor and world policies
throughout and return control to the frozen allocator immediately after the
probe. These rows cover 13 distinct life and round combinations. Three
probes already occurred in the original P7bg branch comparisons.

| World reader | Eligible replays | New record changes assessment | Same record changes later wiring | Next paid return on a changed address |
| --- | ---: | ---: | ---: | ---: |
| LONG | 9 | 4 | 1 | 0 |
| SHORT | 7 | 3 | 0 | 0 |
| DIRECT | 6 | 2 | 0 | 0 |

The single wiring response occurred in shifted acquired seed 6305, offset
6747, after the round-15 world action. In the higher-earning branch, the
frozen allocator bought protection at round 16. Spending that unit on
the existing probe instead yielded a lane-1 record. At round 17 the record
changed the choice between renewal and rewiring, with the motor command
held fixed in the routing test. Its independent motor test showed no error
effect.

The rewired branch bought a lane-0 probe in round 18. The other branch
rewired in round 18, and both branches bought a lane-0 probe in round 19.
Exchanging the physical port coordinate reciprocally exchanged the round-18
work choices while preserving each branch's balance and work-history inputs.
Suppressing just the earlier probe's write at fixed work changed the next
assessment. This links a physical routing change to an earlier evidence
return in the branch with the supplied first probe. The registered test
requires paired probes at different addresses and remained open. The
convergence by round 19 fixes the timing difference at one round for this
probe. Biological accounts of closure also make causal claims relative to
the time scale of the mechanism. [Montévil and Mossio, §3–4](https://montevil.org/publications/articles/2015-mm-organisation-closure-constraints/)

Fresh development pairs should measure the effect of sensing, protection
and rewiring on the next two paid opportunities at equal price. Score the
separate effects on assessment, routing, probe timing and probe address
before fitting a new allocator. The immediate-credit and phase-independent
raw-cue controls should receive the same observations and branches. A
longer world-reader target alone leaves open whether the allocator can turn
a particular paid record into a later choice and evidence return.

## Reproduce the audit

Run from `lab` in the [Windows handoff environment](HANDOFF.md).

```powershell
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
..\.venv\Scripts\python.exe -m audit_p7bg_earned_trace
```

The JSON records the fitted arm, phase, row, actual payments, both balance
substitutions, and the probe replays. The follow-up rounds list the balance,
work code and probe address. A probe address of `-1` indicates no purchase.
Use `--seed 6305` to replay the shifted timing case in isolation.
[Frozen protocol](P7BG_EARNED_CONSEQUENCES_AND_LINKED_RENEWAL_PROTOCOL.md) ·
[P7bg results](P7BG_EARNED_CONSEQUENCES_AND_LINKED_RENEWAL_RESULTS.md) ·
[Audit source](../lab/audit_p7bg_earned_trace.py)
