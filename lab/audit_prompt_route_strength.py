"""Measure the consequences of redirecting a paid repair to the stronger actuator."""

import json
from statistics import median

import numpy as np

import run_p7ac_prompt_repair_rebuild as study


def compare(row, law):
    tape = study.FILES.read_file(row['archive'])

    def data(arm, key):
        return tape[f'{law}_{arm}_0_{key}']

    own, cut = 'QUICK', 'QUICK_CUT'
    live_route = data(own, 'routed')[:, 0]
    changed = live_route != data(cut, 'routed')[:, 0]
    live_strong = live_route[changed] == data(own, 'fast')[changed, 0]
    direction = np.where(live_strong, 1., -1.)
    loss = (data(cut, 'loss')[:, 0] - data(own, 'loss')[:, 0])[changed] * direction
    error = (data(cut, 'registered').mean(2) - data(own, 'registered').mean(2))[changed] * direction[:, None]
    task = (data(own, 'utility')[:, 0] - data(cut, 'utility')[:, 0])[changed] * direction
    return (int(changed.sum()), int(live_strong.sum()), int((error[:, 0] > 0).sum()), int((error[:, 0] < 0).sum()),
            float(loss.mean()), float(error[:, 0].mean()), float(error[:, -1].mean()), float(task.mean()))


def main():
    archive = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    print('# P7ac consequences of routing the same paid repair to the stronger actuator\n')
    print('The pairs share the same earned price, command of the diagnostic probe and initial data.')
    print('Include only runs where the receipt cut changes the actual route on a forced quick purchase.')
    print('Orient the paired contrast toward the stronger actuator identified in simulator telemetry.')
    print('The last four columns are paired substrate medians. This analysis is exploratory.\n')
    print('| Law | Changed routes | Live route stronger | Better same-round integrity | Worse same-round integrity | Physical loss reduction | Same-round error reduction | Final error reduction | Net task tokens |')
    print('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        columns = list(zip(*(compare(row, law) for row in archive['runs']), strict=True))
        cells = [str(sum(values)) for values in columns[:4]]
        cells += [f'{median(values):+.6f}' for values in columns[4:]]
        print(f'| {law} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
