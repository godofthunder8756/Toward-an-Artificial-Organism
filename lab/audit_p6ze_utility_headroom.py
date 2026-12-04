"""Decompose the outcome-informed utility bound in the frozen P6ze replay."""

import json
from statistics import median

import numpy as np

import run_p6ze_early_judgment_witness as protocol


def analyze(errors, current, witness):
    wrong, repaired_wrong = errors.T
    groups = {'repair_recovers': wrong & ~repaired_wrong, 'both_wrong': wrong & repaired_wrong,
              'repair_harms': ~wrong & repaired_wrong, 'both_correct': ~wrong & ~repaired_wrong}
    rows = np.arange(len(errors))
    advantage = np.empty_like(current, dtype=float)
    available = np.empty_like(current, dtype=float)
    for j, (price, credit) in enumerate(protocol.later.SITUATIONS):
        values = np.column_stack((~wrong, (~repaired_wrong) - price, np.full(len(rows), credit)))
        current_value = values[rows, current[:, j]]
        available[:, j] = values.max(axis=1) - current_value
        advantage[:, j] = values[rows, witness[:, j]] - current_value
    return {'bound_gap': float(available.mean()), 'witness_gain': float(advantage.mean()),
            **{f'rate_{key}': float(v.mean()) for key, v in groups.items()},
            **{f'bound_gap_{key}': float((available * v[:, None]).mean()) for key, v in groups.items()}}


def main():
    runs = json.loads((protocol.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    load = protocol.ledger.online.scheduled.live.live.continued.read_file
    results = {}
    for law in ('MATCHED', 'SHIFTED'):
        values = []
        for row in runs:
            data = load(row['archive'])
            errors = data[f'{law}_errors'].astype(bool)
            values.append(analyze(errors, data[f'{law}_LATE_choice'], data[f'{law}_ACQUIRED_choice']))
        results[law] = {key: median(r[key] for r in values) for key in values[0]}
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
