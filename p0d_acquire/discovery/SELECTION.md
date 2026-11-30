# P0d discovery: selection (protocol section 5)

Rule: a lever qualifies if learners >= max(6, control + 3) = 6 of 8 and median M_probe >= 0.5; the most learners wins; ties in the order long, gamma, ent.

| variant | learners of 8 | median M_probe | weights at 7,200 = S1 |
| --- | --- | --- | --- |
| ctrl | 3 | 0.751 | None |
| long | 4 | 0.522 | {'6104': True, '6106': True, '6109': True, '6110': True, '6114': True, '6116': True, '6120': True, '6123': True} |
| gamma | 2 | 0.000 | None |
| ent | 7 | 0.714 | None |

**Qualifying: ent. Selected: ent.**
