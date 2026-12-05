"""Measure query decision headroom on archived powered and cut trajectories."""

import argparse
import json
from statistics import median

import numpy as np

import run_p7b_powered_forecast_conjunction as power
import run_p7c_acquired_powered_specialists as acquired
import run_p7d_conflict_routed_query as routed


STUDIES = {'P7b': (power, 'POWERED'), 'P7c': (acquired, 'TRAINED'), 'P7d': (routed, 'ROUTED')}


def values(answers, target, setting):
    correct = (answers > .5) == target[:, None]
    price, safe = power.live.SETTINGS[setting].T
    return np.column_stack((correct[:, 0], correct[:, 1] - price, safe))


def assess(item, law, arm):
    def read(key, lane=arm):
        return item[f'{law}_{lane}_{key}']

    answers = read('answers')
    target, setting = read('target'), read('setting')
    powered = values(answers, target, setting)
    cut = values(read('answers', 'CUT'), target, setting)
    unchanged_values = np.all(powered == cut, axis=1)
    actual = powered[np.arange(len(powered)), read('selected')]
    ideal = powered.max(1)
    conflict = (answers[:, 0] > .5) != (answers[:, 1] > .5)
    eligible = np.isfinite(read('delivered'))
    ambiguous = eligible & conflict
    query_changed = read('selected') != read('selected', 'CUT')
    return {'eligible': int(eligible.sum()), 'eligible_conflicts': int(ambiguous.sum()),
            'case_value_changes': float(np.mean(~unchanged_values[eligible])),
            'change_in_best_action': float(np.mean(powered[eligible].argmax(1) != cut[eligible].argmax(1))),
            'live_action_changes': float(np.mean(query_changed[eligible])),
            'eligible_oracle_room': float(np.mean((ideal - actual)[eligible])),
            'conflict_oracle_room': float(np.mean((ideal - actual)[ambiguous])) if ambiguous.any() else None}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('study', choices=STUDIES)
    source, arm = STUDIES[parser.parse_args().study]
    raw = json.loads((source.OUT / 'raw.json').read_text(encoding='utf-8'))
    read = power.ledger.online.scheduled.live.live.continued.read_file
    archives = [read(r['archive']) for r in raw['runs']]
    for law in ('MATCHED', 'SHIFTED'):
        print(law)
        stats = [assess(item, law, arm) for item in archives]
        for key in stats[0]:
            observed = [r[key] for r in stats if r[key] is not None]
            if observed:
                print(f'{key} {median(observed):.6f}')


if __name__ == '__main__':
    main()
