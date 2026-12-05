"""Measure decision agreement of the factored learned-risk and raw-discrepancy controllers."""

import json
from statistics import median

import numpy as np

import run_p7n_factored_confidence as study


def compare(item, law):
    load = study.relay.ledger.online.scheduled.live.live.continued.read_file
    arrays = load(item['archive'])
    funded = arrays[f'{law}_INITIAL_charge'] > 0

    def trial(arm, field):
        return arrays[f'{law}_{arm}_{field}'][funded]

    def difference(field):
        return (trial('RISK', field) != trial('RAW', field)).any(1).mean()

    return (difference('protected'), difference('checked'), difference('actions'),
            float((trial('RISK', 'utility') - trial('RAW', 'utility')).mean()))


def main():
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    for law, _ in study.relay.LAWS:
        summaries = [compare(record, law) for record in saved['runs']]
        protect, fresh, answer, net = (median(column) for column in zip(*summaries, strict=True))
        print(f'{law}: protect {protect:.4%}, fresh {fresh:.4%}, either answer {answer:.4%}, net tokens {net:+.6f}')


if __name__ == '__main__':
    main()
