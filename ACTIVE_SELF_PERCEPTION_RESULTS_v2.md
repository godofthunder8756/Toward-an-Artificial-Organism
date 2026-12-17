---
title: "Active self-perception v2: a path check can itself be misled"
description: "Fresh-seed paired-phase diagnostics, successful delayed transfers, simpler controls and a failed within-pair stability test."
---

## Verdict

`NEGATIVE_OR_INCOMPLETE`, seven of eight gates passed. On the six
conditions outside interleaving, the paired controller made 221 correct
decisions, 163 abstentions and no wrong repairs. When routing changed
between readings it made 32 wrong repairs, all on external-only changes.
This was an anticipated adversarial limit of the supplied instrument.
The result is not a general self-model or a consciousness finding.

The local [17-input freeze](./ACTIVE_SELF_PERCEPTION_FREEZE_v2.json),
commit `d216430921fc65720ed3ae2df87fd346a454c241`, preceded confirmation
at `2026-12-17T18:25:52Z`. The [engineering summary](./active_self_perception_results_v2/engineering/summary.json)
and [engineering archive](./active_self_perception_results_v2/engineering/raw.json.gz)
contain 240 rows on 28800 through 28803. Confirmation ran from
`18:26:14Z` to `18:27:19Z` on December 17, 2026. The
[registered protocol](./ACTIVE_SELF_PERCEPTION_PROTOCOL_v2.md) specified
32 fresh seeds (28900 through 28931), seven conditions and ten arms.
The 4,480 records are paired interventions, not independent replications.

## Attribution and repair

| Condition   | Both correct / 32 | Correct / 64 | Wrong | Abstain |
|-------------|-------------------|--------------|-------|---------|
| Direct      | 32                | 64           | 0     | 0       |
| Rotated     | 31                | 63           | 0     | 1       |
| Blocked     | 0                 | 0            | 0     | 64      |
| Distant     | 22                | 54           | 0     | 10      |
| Switch      | 0                 | 0            | 0     | 64      |
| Leak        | 8                 | 40           | 0     | 24      |
| Interleaved | 0                 | 26           | 32    | 6       |

Both the known rotation and the distant rotation moved the bypass without
telling the controller. Detection on the leak was asymmetric: 32/32
external cases but only 8/32 internal cases were correct. An accurate
decision in 40/64 cases does not mean reliable paired discrimination.
The blocked and switch conditions warranted abstention. Every correct
decision restored both native error norms within tolerance after the
16-step delay. The 247 correct outcomes matched the intact-reference
state hashes within their seed. Erasure and inversion passed their controls.

The seven successful gates were direct and rotated coverage, no wrong
repairs outside interleaving, blocked abstention, delayed transfer, exact
replay, distant and leak coverage, and switched-path abstention.
Interleaving failed its zero-wrong gate. The
[summary](./active_self_perception_results_v2/confirmatory/summary.json)
contains all ten arms and all gate decisions.

## Simpler alternatives

| Rule                     | Correct / 384 outside interleaving | Wrong / 384 | Wrong / 64 interleaved |
|--------------------------|------------------------------------|-------------|------------------------|
| Paired                   | 221                                | 0           | 32                     |
| Nominal positive         | 256                                | 128         | 0                      |
| Split two                | 288                                | 96          | 2                      |
| Scan then positive       | 268                                | 32          | 32                     |
| Scan then negative       | 192                                | 32          | 0                      |
| Parallel                 | 246                                | 28          | 30                     |
| Fixed pair without scan  | 64                                 | 0           | 0                      |
| Reverse order            | 223                                | 0           | 0                      |

All arms paid the same 0.019 local precursor charge. The paired arm used
3 to 6 readings, mean 3.98, versus one for nominal. The diagnostic
instrument is supplied, as is the correct inverse if the cause is known.
No energetic advantage or spontaneous acquisition follows.

## Timing counterexample

In the registered interleaving, an external change yielded exactly the
same sequence of addresses, phases, amounts and readings as a direct
internal fault on all 32 seeds. A bypass fraction of 0.75 during the
negative phase gives `0.6 * 0.25 - 0.75 = -0.6`. A closed path during the
positive phase gives `+0.6`. Median motor error went from 0.00747 without
repair to 0.53953 with the mistaken repair. Median precursor error went
from 0.05502 to 0.06954. Both worsened on every external case.

The reverse-order rule abstained on all 64 registered interleaved trials.
In a separate post hoc scalar check, we mirrored the bypass sequence
from `(0.75, 0, 0.75)` to `(0.75, 0.75, 0)` and reused the same noise.
Now the reverse-order arm gave 32/32 false internal decisions with exact
transcript equality to its direct internal twin. The original order
abstained on all 32. Keeping the bypass at 0.75 throughout gave 32/32
correct external decisions in both orders. Changing the order alone
does not resolve the measurement ambiguity.

## Reproducibility

The [confirmation archive](./active_self_perception_results_v2/confirmatory/raw.json.gz)
has SHA-256 `97ae5814351cad5ef6098d6f29af169ef8968d3481bfe9a9faa753a1c2cbbb94`.
The [scalar evaluator](./active_self_perception_v2/evaluate.py) independently
reconstructed both summaries. Both complete endpoint records replayed,
including 2,800 final tensor digests. This is deterministic replay and
an independent diagnostic calculation, not independent PDE replication.
The [charter](./PRECAUTIONARY_ETHICS_CHARTER_v3.md) remains in force.

```powershell
python -m active_self_perception_v2.runner --verify engineering
python -m active_self_perception_v2.runner --verify confirmatory
python -m pytest -q active_self_perception_v2\test_study.py
```
