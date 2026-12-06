"""Distinguish better discrimination from a changed disagreement base rate."""

import json
from statistics import median

import numpy as np

import run_p7aj_calibration_integrity_witness as study


def metrics(tape, law, mode, arm):
    def data(part, key):
        return tape[f'{law}_{mode}_{part}_{key}']

    use = data('input', 'use')
    truth = data('input', 'label')[use]
    reading = data(arm, 'risk')[use]
    baseline = tape['forecast_dev_label'][tape['forecast_dev_use']].mean(0)
    positive, negative = reading[truth][:, None], reading[~truth][None, :]
    auc = float((positive > negative).mean() + .5 * (positive == negative).mean()) if positive.size and negative.size else None
    gain = float((np.square(truth - baseline) - np.square(truth - reading)).mean())
    return auc, gain


def main():
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    archives = [study.FILES.read_file(row['archive']) for row in saved['runs']]
    print('# P7aj discrimination of unreliable readings on aged calibration\n')
    print('ROC area is the fraction of positive-negative disagreement pairs ranked correctly, giving half credit to ties.')
    print('The constant forecast uses each contact\'s actual disagreement rate in the matched development data.')
    print('Values are medians on eligible test decisions. ROC area requires both labels in a substrate. This comparison is exploratory.\n')
    print('| Law | Booking | Model | ROC area | Brier gain over development base rate |')
    print('| --- | --- | --- | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for mode in study.parent.MODES:
            for arm in ('INHERITED', 'HISTORY', 'WITNESS'):
                a, b = zip(*(metrics(tape, law, mode, arm) for tape in archives), strict=True)
                area = median(value for value in a if value is not None)
                print(f'| {law} | {mode} | {arm} | {area:.6f} | {median(b):+.6f} |')


if __name__ == '__main__':
    main()
