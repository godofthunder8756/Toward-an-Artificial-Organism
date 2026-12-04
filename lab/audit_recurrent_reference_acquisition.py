"""Estimate two-stage acquisition room on the archived P6zx physical pairs."""

import json
from statistics import median

import numpy as np

import run_p6zx_recurrent_observer_upkeep as source


ACQUISITION_COSTS = (.0005, .001, .002, .004, .006)
WRITE_COST = .006


def ridge(train, outcome, held):
    center = train.mean(0)
    scale = train.std(0).clip(.05)
    x = (train - center) / scale
    mean = outcome.mean()
    weights = np.linalg.solve(x.T @ x + 15 * np.eye(x.shape[1]), x.T @ (outcome - mean))
    return (held - center) / scale @ weights + mean


def contexts(fused, adc, forecast, scale, precision, reference):
    pre = np.column_stack((fused, adc, forecast, scale, precision, np.abs(fused), np.abs(adc - forecast)))
    innovation = reference - fused
    observed = np.column_stack((pre, reference, innovation, np.abs(innovation), np.square(innovation),
                                innovation * (adc - forecast)))
    return pre, observed


def assess(archive, law):
    def read(k, arm='FULL'):
        return archive[f'{law}_{arm}_{k}']

    use = np.isfinite(read('slot8_estimate'))
    batch = read('batch')[use]
    fused = read('slot8_estimate')[use]
    pre, observed = contexts(fused, read('raw_adc')[use], read('forecast_read')[use], read('read_scale')[use],
                             read('precision')[use], read('new_reference')[use])
    truth = read('true')[np.flatnonzero(use), read('component')[use]]
    loss_skip = np.square(read('actual_at_read', 'NO_ACTION')[use] - truth)
    loss_write = np.square(read('actual_at_read')[use] - truth)
    advantage = loss_skip - loss_write - WRITE_COST
    decisions = {fee: np.zeros((len(fused), 3)) for fee in ACQUISITION_COSTS}
    for offset in np.unique(batch):
        held = batch == offset
        train = ~held
        acquired_return = np.zeros(len(fused))
        for inner in np.unique(batch[train]):
            sub = train & (batch != inner)
            predict_inner = batch == inner
            spend = ridge(observed[sub], advantage[sub], observed[predict_inner]) > 0.
            acquired_return[predict_inner] = np.where(spend, advantage[predict_inner], 0.)
        predicted_return = ridge(pre[train], acquired_return[train], pre[held])
        spend = ridge(observed[train], advantage[train], observed[held]) > 0.
        realized_return = np.where(spend, advantage[held], 0.)
        for fee, rows in decisions.items():
            acquire = predicted_return > fee
            rows[held] = np.column_stack((np.where(acquire, realized_return - fee, 0.), realized_return - fee, acquire))
    results = {}
    for fee, rows in decisions.items():
        selective, always, rate = rows.mean(0)
        results[fee] = selective - max(always, 0.), rate
    return results


def main():
    records = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    read = source.ledger.online.scheduled.live.live.continued.read_file
    archives = [read(row['archive']) for row in records]
    for law in ('MATCHED', 'SHIFTED'):
        print(law)
        results = [assess(item, law) for item in archives]
        for fee in ACQUISITION_COSTS:
            gain, rate = zip(*(r[fee] for r in results), strict=True)
            print(f'{fee:.4f}  net vs static acquisition {median(gain):+.6f}  '
                  f'acquired {median(rate):.3f}  positive {sum(value > 0. for value in gain)}/{len(results)}')


if __name__ == '__main__':
    main()
