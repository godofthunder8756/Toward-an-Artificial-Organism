# P7bk audit of the second probe under earned balances

This exploratory replay covered all 21 arm-by-life original first-probe
events in the frozen P7bk archive. Seven events in two matched acquired lives
depended on paid protection. The first record still changed the assessment
at both follow-up offers in those lives, with zero wiring responses. Five
events in two separate scheduled lives changed wiring in response to the
first probe. Each scheduled life had a subsequent offer where both branches
could afford another probe at the existing price without a balance change.

| Substrate and case | Archived arms | Wiring offer | Funded follow-up | Ordinary work at follow-up | Wiring-only work at follow-up | Gain from renewed record on ordinary / wiring-only port |
| --- | --- | ---: | ---: | --- | --- | ---: |
| 6304 shifted scheduled, offset 7004, row 463 | ROUTED, MEAN | 17 | 18 | Probe lane 1 | Protect | +.022339 / −.001643 |
| 6306 matched scheduled, offset 7000, row 13 | POOLED, MEAN, FROZEN | 16 | 17 | Protect | Switch right | +.029222 / −.011772 |

At each listed follow-up both banks held one earned unit. With the existing
probe selected in both branches, matching the physical port recovered the
ordinary witness value. Transplanting that value changed the evaluation
at matched other observations. Gains in the table are the signed Brier
improvement attributable to the new witness within each branch. The
6306 branches had converged on lane 1 by round 18.

In 6304, the ordinary sequence bought its first probe at round 16, used
that record to switch right at round 17, and chose a valuable probe at
the new port in round 18. The wiring-only branch bought a probe during
the round-17 intervention and chose protection at round 18. Exchanging
only the ports or last-switch cues did not exchange either round-18 choice,
including when those two inputs were exchanged together. Exchanging the
previous-probe flag alone changed protection to renewal in the wiring-only
branch. Exchanging that flag and the circulating record together preserved
protection. This verifies a useful ordinary sequence, with no pass on the
registered reciprocal-port timing or paired-purchase address criteria.

In 6306, exchanging just the circulating records at the funded round-17
offer changed the ordinary choice from protection to switching and the
wiring-only choice from switching to renewal. This exposes an allocator
trade-off in a case where an existing probe at the actual port would have
improved assessment. The earlier protection-dependent P7bj case also
had a funding shortfall. On the present P7bk evidence, funding and the
choice of work both warrant separate tests.

From `lab/`, run
`..\.venv\Scripts\python.exe -m audit_p7bk_earned_second_probe`.

[Case archive](../lab/p7bk_route_conditioned_renewal/discovery/audits/earned_second_probe.json) · [P7bk results](P7BK_ROUTE_CONDITIONED_RENEWAL_RESULTS.md)
