---
title: "Active self-perception v1: successful attribution requires a trustworthy test"
description: "Fresh-seed results for the prospective diagnostic and delayed repair study, including the failed rerouting gate and simple-controller reductions."
---

## Verdict

`NEGATIVE_OR_INCOMPLETE`, four of five gates passed. The circuit chose an
informative test and used the result to restore two native outputs when
its port calibration was valid. It declined to diagnose indistinguishable
causes when it knew the ports were blocked. It confidently chose the wrong
repair for **every external-only change under unannounced rerouting**.

The primary result is conditional source attribution under a supplied
model. A one-bit memory sufficed on the informative pair. A conventional
adaptive filter matched every active action and its resulting state hashes.
These observations do not establish self-awareness, sentience or
consciousness. They do not resolve Phase 12A compound generalization.

## Chronology and scope

The local freeze commit `da8c986c99f1ece8061342142c3fa8ddd8307dfd`
at `2026-12-17T18:10:21Z` included the
[protocol](./ACTIVE_SELF_PERCEPTION_PROTOCOL_v1.md),
[11-input manifest](./ACTIVE_SELF_PERCEPTION_FREEZE_v1.json),
[engineering summary](./active_self_perception_results_v1/engineering/summary.json)
and [288 engineering rows](./active_self_perception_results_v1/engineering/raw.json.gz).
The four engineering seeds 28600 through 28603 saw direct and blocked ports only.

Confirmation began at `2026-12-17T18:11:36Z` and ended at `18:14:35Z`.
The runner checked the committed freeze before executing 28700 through
28731. Four port families, four causes and nine controllers yielded
4,608 records, not 4,608 independent replications. Mixed and rerouted
ports were first run here. F1 is an existing ecological substrate.
This is local Git and clock evidence, not a public or trusted timestamp.

## Registered gates

| Gate                         | Measurement                                                | Result |
|------------------------------|------------------------------------------------------------|--------|
| Identifiable pairs           | Active 32/32 in direct and mixed, passive 0/32 in each     | Pass   |
| Selective test               | 32/32 blocked pairs abstained, no unambiguous pulse needed | Pass   |
| Delayed repair               | 64/64 pairs met both restoration and control criteria      | Pass   |
| Deterministic replay         | 2/2 complete seed records matched                          | Pass   |
| Unannounced rerouting        | 0/32 pairs correct or abstaining on both causes            | Fail   |

Each pair shares a seed, calibration, passive reading of 0.6 and the same
noise draw at the same chosen port. The causes are internal gain loss
versus diminished external supply. Pair success requires both **correct
actions**. The separate blocked gate rewards abstention, not guessing.

| Controller            | Direct | Blocked | Mixed | Rerouted |
|-----------------------|--------|---------|-------|----------|
| Active                | 32     | 0       | 32    | 0        |
| Passive               | 0      | 0       | 0     | 0        |
| Cheapest port         | 5      | 0       | 13    | 0        |
| One bit               | 32     | 0       | 32    | 0        |
| Bit plus context      | 32     | 0       | 32    | 0        |
| Normalized LMS        | 32     | 0       | 32    | 0        |
| Erased receipt        | 0      | 0       | 0     | 0        |
| Inverted addresses    | 0      | 0       | 0     | 0        |
| Privileged oracle     | 32     | 32      | 32    | 32       |

The table counts pairs out of 32 per family. On single changes the active
arm spent mean precursor 0.0145, 0.003, 0.011 and 0.0145 respectively,
including storage. The minimum available at the selected site was 1.2267,
well above the maximum bill of 0.019. Payment was enforced, but the
one-pulse rule limited exploration, not scarcity of precursor.

## What carried over

The [circuit](./active_self_perception_v1/study.py) used the chamber
response to select an address, deposited the receipt before a 16-step
delay, and decoded after native advection, diffusion and decay. At step
197 the diagnosis picked which multiplier to compensate. We scored motor
polarization and precursor fields after step 198. Selecting the matching
inverse restores the reference by construction. Tests of receipt erasure
and inversion establish dependence on that readout, not the necessity of
distributed storage. No survival advantage was measured.

The one-bit arm reproduced the active final-state hashes on all 128
informative single-change trials. It cannot encode all four actions plus
abstention. Giving it the passive context and test-availability flag restored
agreement on all 512 active cases, including failures. Normalized least
mean squares also matched all 512. The extra context is side information.
The adaptive rule still uses the supplied selector and known tap fractions.
No superiority over simpler inference is supported.

## Why the last gate failed

The active arm chose the only nominal bypass in the direct chamber.
Rerouting moved that bypass elsewhere without announcing it. A pulse on
the old path then measured the product of the two gains, plus noise.
For both single changes this was `0.6 + noise`, exactly the response
expected from the internal fault under the old calibration. In all 32
pairs the readings and transported receipt vectors were identical and
both decisions were "sensor". No later decoder of that receipt could
distinguish the two.

On the external-only rerouted cases, correcting the internal estimate
instead of abstaining increased motor error in 32/32 cases (median
0.00746 to 0.53279) and precursor error in 32/32 (0.05496 to 0.06948).
All-action accuracy of 96/128 in this family conceals zero paired
success. This was an anticipated adversarial failure, not an unexpected
property of an independently learned world model.

## Post hoc identifiability check

We also analyzed an **alternative measurement law**, not allowed by
the frozen one-port rule. Suppose one unit of pulse amplitude can be
split among ports with a single bounded readout error. If the live bypass
gets fraction `q`, the two single-cause predictions differ by `0.4q`.
For `n` possible bypass locations, the largest guaranteed separation is
`0.4/n`: the smallest share cannot exceed the mean, and equal division
attains it. The two noise intervals are disjoint only above 0.11.

For the two possible locations in the tested rotation, a half-and-half
split gives a 0.20 gap. Threshold 0.70 separated all 32 endpoint checks
(four initial locations, two actual positions, two causes and two noise
extremes). If all four locations are possible, even the best split gives
only 0.10. We checked the two- and four-location optima over all 165
allocations in eighths. This analytical example changes the instrument.
It does not establish equal precursor cost, validate a new controller
or revise the failed gate.

## Verification and evidence

* [Confirmatory summary](./active_self_perception_results_v1/confirmatory/summary.json)
* [Raw measurements and full seed replays](./active_self_perception_results_v1/confirmatory/raw.json.gz)
* [Independent scalar evaluator](./active_self_perception_v1/evaluate.py)
* [Runner](./active_self_perception_v1/runner.py) and [tests](./active_self_perception_v1/test_study.py)

The compressed confirmatory archive SHA-256 is
`0947ed332ae519553d56f1499c4e8f093aa824b7e67e24ee551a71e8cb6b1b87`.
The engineering archive SHA-256 is
`88885a9b824c1a8a0de7d89e6e8b0d198a693edef8b13a43ef76726a76768a85`.
The separate standard-library evaluator reproduced both summaries.
Same-implementation replays matched 288 confirmation rows including 2,880
final tensor digests. The scalar evaluator does not recompute PDE trajectories
from those digests. No independent physical or external replication is claimed.

Use the original Windows checkout line endings for bytewise source hashes.
Verification does not repeat or overwrite either campaign.

```powershell
python -m active_self_perception_v1.runner --verify engineering
python -m active_self_perception_v1.runner --verify confirmatory
python -m pytest -q active_self_perception_v1\test_study.py
```
