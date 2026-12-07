# P7bj shows a paid protection decision can enable another sensing purchase

P7bj compared three ways to spend the policy's existing protection purchase
in 1,839 eligible lives across eight substrates. WITNESS protected the
physical reliability record for one interval. DUMMY paid for the same work
and diverted the pulse. DATA protected the inherited data rail. The
allocator, monitor, world reader and motor used the same learned parameters.

| Outcome from records at least two rounds old | WITNESS | DUMMY | DATA |
| --- | ---: | ---: | ---: |
| Assessment changes under record removal | 4,886 | 4,372 | 4,387 |
| World action changes | 123 | 101 | 112 |
| Earnings changes | 70 | 56 | 55 |
| Reciprocal balance-mediated work changes | 24 | 14 | 17 |
| Original probes with a verified assessment return | 4 | 3 | 3 |
| Original returns at a changed address or earlier time | 0 | 0 | 0 |

In WITNESS, selectively diverting the earlier protection pulses changed
the assessment in 34 cases already selected for changing earnings under
record removal. It changed the world action in 14 of those cases. One
original paid return passed both the record-write cut and the
protection-only cut. All original sensing returns from older records
occurred in scheduled booking. All arms produced zero strict full paths.

## Matched scheduled seed 6305, offset 6900, row 92

The round-9 intake probe wrote the record. The inherited allocator spent
one unit on protection in round 11 and another in round 12, with both
pulses routed to the record. Under ordinary control the world action at
round 13 earned one unit. The allocator used it for a lane-0 probe in
round 14. Selectively removing the probe's write changed the following
assessment.

Deleting just the intake record or diverting just its two protection
pulses changed world action 2 to 0 at fixed motor command and upkeep.
Both cuts removed the incoming unit and changed the next choice from
probing to saving. Swapping balances swapped the two next work choices
in each comparison. Removing the initial record moved the round-13
assessment by `.21637`. Diverting its physical protection moved it by
`.10853`. At the registered round-15 test the new round-14 record changed
the assessment and left the wiring choice unchanged. This verifies the
upstream link and the first sensing return.

## Exploratory later wiring offer

The delayed audit followed all 11 original first-probe rows across arms
and tested their same records one offer later than the registered assay.
In the protection-dependent case, the round-14 record changed the funded
round-16 decision from rewiring right to saving. The wiring-only contrast
spent its only unit on the switch and had zero units at the next two
offers. The original continuation saved at both offers with one unit.
Neither supplied another probe for the same-record return. One DUMMY life
also gained a wiring effect at the later offer. The delayed audit found
zero additional address or timing returns.

Restoring one unit to the rewired continuation at either round 17 or 18
left its choice at saving. When both continuations were given equal funds
and the probe was selected by intervention, they sampled lanes 0 and 1.
Matching the physical port recovered the original witness value.
Transplanting that value into the rewired continuation changed its next
assessment at otherwise matched inputs. This demonstrates capacity for the
second return in this life. The ordinary allocator's choice to buy that
probe remains open.

The new record at the rewired port reduced next-offer Brier loss by
`.00331` when bought at round 17 and increased it by `.00772` when bought
at round 18. Both trials passed the physical assessment-return criterion.
Whether a changed record improves accuracy depends on when it is acquired.

```powershell
..\.venv\Scripts\python.exe -m audit_p7bj_protection_probe
..\.venv\Scripts\python.exe -m audit_p7bj_protection_probe --delayed
..\.venv\Scripts\python.exe -m tools.verify_handoff_study p7bj --check-archives
```

The run used the frozen design `bcfc5fea`. All 469 source hashes and eight
archive hashes passed verification in the original worktree and from a
fresh LF checkout. An independent full run reproduced every archived
array and the report. The test suite passed 573 tests.

[Frozen protocol](P7BJ_PAID_WITNESS_PROTECTION_PROTOCOL.md) · [Full report](../lab/p7bj_paid_witness_protection/discovery/REPORT.md)
