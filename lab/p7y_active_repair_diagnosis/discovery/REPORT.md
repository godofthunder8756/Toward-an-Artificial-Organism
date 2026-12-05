# P7y active repair diagnosis

Audited 8 substrates.

## MATCHED

information_gate 8/8.
use_gate 8/8.
value_gate 1/8.

| Arm | Changed, correctly routed | Stable, correctly routed | Reconstruction loss | Net tokens / round | Diagnostic use | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAIN | 0.590859 | 0.529566 | 0.032183 | 2.401456 | 0.000000 | 0.000000 |
| PROBE | 0.823219 | 0.767646 | 0.031912 | 2.389030 | 1.000000 | 0.023151 |
| LEARNED | 0.746005 | 0.692963 | 0.032006 | 2.397021 | 0.659968 | 0.015414 |
| DIVERT | 0.525887 | 0.451619 | 0.032105 | 2.395827 | 0.659968 | 0.015414 |
| RESCUE | 0.746005 | 0.692963 | 0.032006 | 2.397021 | 0.659968 | 0.015414 |

information +0.218093.
alteration +0.375729.
errors +0.040140.
value -0.007154.

## SHIFTED

information_gate 8/8.
use_gate 8/8.
value_gate 0/8.

| Arm | Changed, correctly routed | Stable, correctly routed | Reconstruction loss | Net tokens / round | Diagnostic use | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLAIN | 0.524038 | 0.560577 | 0.056940 | 2.230273 | 0.000000 | 0.000000 |
| PROBE | 0.629979 | 0.608784 | 0.057215 | 2.213890 | 1.000000 | 0.021497 |
| LEARNED | 0.592720 | 0.598717 | 0.057207 | 2.213892 | 0.662727 | 0.014387 |
| DIVERT | 0.500000 | 0.508841 | 0.056519 | 2.213256 | 0.662727 | 0.014387 |
| RESCUE | 0.592720 | 0.598717 | 0.057207 | 2.213892 | 0.662727 | 0.014387 |

information +0.102444.
alteration +0.349786.
errors +0.049041.
value -0.013457.
