# P7aa paid receipt freshness at the next rebuild

Include only a paid rebuild immediately after a paid probe in the same policy trajectory.
Both noisy receipt readouts are scored against the actual stronger actuator at the rebuild.
This exploratory comparison conditions on an actuator reversal between rounds. Rates and paired gains are substrate medians.

| Law | Policy | Gain reversed | Linked cases | Receipt accuracy at probe | Receipt accuracy at rebuild | Paired gain |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| MATCHED | CHECK | No | 215 | 63.82% | 77.71% | +11.24% |
| MATCHED | CHECK | Yes | 64 | 28.89% | 26.67% | -4.55% |
| MATCHED | CYCLE | No | 3327 | 66.99% | 73.64% | +6.85% |
| MATCHED | CYCLE | Yes | 1061 | 34.09% | 27.65% | -7.73% |
| SHIFTED | CHECK | No | 294 | 48.41% | 59.81% | +9.85% |
| SHIFTED | CHECK | Yes | 121 | 40.49% | 35.90% | +0.00% |
| SHIFTED | CYCLE | No | 3136 | 56.27% | 63.89% | +7.20% |
| SHIFTED | CYCLE | Yes | 1327 | 43.94% | 41.22% | -3.76% |
