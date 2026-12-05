"""Locate changes in source actions when the other recorded inputs match."""

import json
from statistics import median

import numpy as np

import run_p7f_powered_source_attribution as study


MATCHED = ('before_shock', 'difference', 'body_adc', 'world_prediction')
TOLERANCE = 5e-6


def audit(archive, law):
    totals = {k: 0 for k in ('eligible', 'matched', 'changed', 'changed_at_match', 'forecast_delta_001', 'forecast_delta_01')}
    for cause in (0, 1):
        def field(name, arm='POWERED'):
            return archive[f'{law}_{arm}_{cause}_{name}']

        eligible = np.isfinite(field('difference'))
        same = eligible & np.logical_and.reduce([
            np.isclose(field(k), field(k, 'CUT'), rtol=0., atol=TOLERANCE) for k in MATCHED])
        changed = eligible & (field('repaired_body') != field('repaired_body', 'CUT'))
        subset = same & changed
        forecast_delta = np.abs(field('body_prediction') - field('body_prediction', 'CUT'))
        totals['eligible'] += int(eligible.sum())
        totals['matched'] += int(same.sum())
        totals['changed'] += int(changed.sum())
        totals['changed_at_match'] += int(subset.sum())
        totals['forecast_delta_001'] += int(np.sum(subset & (forecast_delta >= .001)))
        totals['forecast_delta_01'] += int(np.sum(subset & (forecast_delta >= .01)))
    return totals


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    read = study.ledger.online.scheduled.live.live.continued.read_file
    archives = [read(row['archive']) for row in rows]
    for law in ('MATCHED', 'SHIFTED'):
        results = [audit(item, law) for item in archives]
        print(law)
        for key in results[0]:
            print(f'{key} {sum(row[key] for row in results)}')
        share = median(row['changed_at_match'] / row['matched'] for row in results if row['matched'])
        print(f'median matched-subset change rate {share:.6f}')


if __name__ == '__main__':
    main()
