# P7ae immediate versus later repair value

Compare actual just-repaired voltage to the earlier noisy reading and final register error to simulator truth.
The physically forced outcomes share the same booked probe and price.
Both hindsight selectors have access to outcomes the live route chooser cannot observe.
The last two columns give paired median reductions in final error relative to the better fixed route.
This analysis is exploratory.

| Law | Booking | Cases | Both endpoints differ | Same preferred route | Agreement | Choose by immediate restoration | Choose by final outcome |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MATCHED | SCHEDULED | 2940 | 647 | 306 | 47.30% | -0.008751 | +0.053523 |
| MATCHED | ACQUIRED | 460 | 103 | 42 | 40.78% | -0.022923 | +0.037202 |
| SHIFTED | SCHEDULED | 2877 | 594 | 282 | 47.47% | -0.003369 | +0.052427 |
| SHIFTED | ACQUIRED | 411 | 93 | 45 | 48.39% | -0.011453 | +0.047538 |
