# Live port-sensitive maintenance preserves one upstream return

P7bt tested four live allocators in 1,859 eligible lives across eight
substrates, two noise laws and two booking procedures. All arms used
the same carrier, reader, motor and earned prices. ADDRESS could
redirect protection to a probe when the physical port and the stored
source disagreed. HISTORY used the last paid switch. RENEW redirected
every eligible protection decision. POOLED used the inherited policy.

| Arm | Post-switch probes | Mean Brier improvement per post-switch probe | Earnings-funded first returns | Protection-dependent first returns | First records that changed later wiring |
| --- | ---: | ---: | ---: | ---: | ---: |
| ADDRESS | 1,181 | +.000106 | 1 | 1 | 0 |
| HISTORY | 1,247 | +.000323 | 2 | 1 | 1 |
| RENEW | 1,375 | +.000851 | 0 | 0 | 0 |
| POOLED | 739 | +.000437 | 0 | 0 | 0 |

ADDRESS and HISTORY verified the same protection-dependent first
return in shifted scheduled seed 6301, offset 7223, row 333. The
round-17 probe's record changed both later assessments. The
ordinary controller switched at round 18 and bought a probe at the
other port in round 19. Cutting the round-17 record left the round-18
wiring decision unchanged.

HISTORY verified another first return in matched acquired seed 6306,
offset 7239, row 811. The round-17 record changed the round-18 wiring
decision. Both continuations had two units at the next offer. A
supplied probe on each branch reached a different port with zero
Brier gain. The paired assessment-return test did not pass. The
ordinary and wiring-only controllers chose switching and protection.

All arms produced zero changes in a later probe's address or timing
that passed the registered causal gates. No strict or protection-
dependent second return passed. The three-consumer effects in RENEW
and POOLED occurred in separate lives.

The unconditional renewal arm bought the most post-switch probes.
In the historical audit, early renewal at the same price displaced an
earlier record that was needed for the world reader's later earned
unit. The [historical replay](P7BT_HISTORICAL_UPSTREAM_AUDIT.md) isolates
that effect. The [second-register prototype](DUAL_RECORD_WITNESS_PROTOTYPE.md)
tests retaining the displaced record during the paid probe and
selectively protecting the older charge with the existing budget.

From `lab/`, run
`..\.venv\Scripts\python.exe -m tools.verify_handoff_study p7bt --check-archives`.
It verifies all 482 frozen source hashes and all eight archives,
rescoring every law and booking cell and reproducing the report.
The source snapshot is `cc960f1b`.
The case audit repeated the first-return interventions on both
underlying fresh lives and followed their earned funds through
the two later offers. Independent replay reproduced both case records.
Run it with
`..\.venv\Scripts\python.exe -m audit_p7bt_upstream_choices --world-swap --causal`.

[Frozen protocol](P7BT_RECORD_PORT_MAINTENANCE_PROTOCOL.md) · [Full report](../lab/p7bt_record_port_maintenance/discovery/REPORT.md) · [Case audit](../lab/p7bt_record_port_maintenance/discovery/audits/upstream_choices.json)
