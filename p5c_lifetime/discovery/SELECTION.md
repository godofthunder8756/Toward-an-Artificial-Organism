# P5c discovery: selection (protocol section 5)

Rule: a lever qualifies if LIFE trains (LIFE - RESET >= -0.05) in >= max(6, control + 3) = 6 of 8 seeds and the room (SUPPLIED - RESET) has median >= 0.01 and is positive in >= 6 of 8. Levers considered: ent, ent05.

| variant | LIFE trains (of 8) | median LIFE - RESET | room median | room positive |
| --- | --- | --- | --- | --- |
| ctrl | 1 | -0.2815 | 0.0262 | 7 |
| ent | 3 | -0.1090 | 0.0227 | 7 |
| orig_g | 1 | -0.2268 | 0.0128 | 5 |
| ent05 | 1 | -0.0998 | 0.0193 | 8 |

**Room by target and discount** (median SUPPLIED - RESET, positive of 8):

| | original target | zero continuation |
| --- | --- | --- |
| gamma 0.99 | -0.0529 (2) | -0.0446 (3) |
| gamma 0.998 | 0.0128 (5) | 0.0218 (7) |

**Qualifying: none. Selected: none.**
