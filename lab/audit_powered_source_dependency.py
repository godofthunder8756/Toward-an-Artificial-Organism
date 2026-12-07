"""Locate changes in source actions when the other recorded inputs match."""

import json
from statistics import median

import numpy as np

import run_p7f_powered_source_attribution as study


MATCHED = ('before_shock', 'difference', 'body_adc', 'world_prediction')
TOLERANCE = 5e-6


def audit(archive, law, fit, threshold):
    totals = {k: 0 for k in ('eligible', 'matched', 'changed', 'changed_at_match', 'forecast_delta_001', 'forecast_delta_01')}
    cases = []
    for cause, label in enumerate(('external', 'own')):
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
        powered = field('repaired_body') == bool(cause)
        cut = field('repaired_body', 'CUT') == bool(cause)
        cases.append((same, powered, cut))
        add_direction(totals, label, same, powered, cut)
    matched, powered, cut = (first & second for first, second in zip(*cases, strict=True))
    add_direction(totals, 'paired', matched, powered, cut)
    for arm in ('POWERED', 'CUT'):
        prefix = f'{law}_{arm}_'
        external, own = (probabilities(archive, f'{prefix}{cause}_', matched, fit) for cause in (0, 1))
        totals[f'{arm.lower()}_ordered_pairs'] = float((own > external).sum() + .5 * (own == external).sum())
        totals[f'{arm.lower()}_balanced_external'] = int((external <= threshold).sum())
        totals[f'{arm.lower()}_balanced_own'] = int((own > threshold).sum())
    totals['order_positive_substrates'] = int(totals['powered_ordered_pairs'] > totals['cut_ordered_pairs'])
    return totals


def add_direction(totals, label, use, powered, cut):
    gains = int((use & powered & ~cut).sum())
    losses = int((use & ~powered & cut).sum())
    totals.update({f'{label}_matched': int(use.sum()), f'{label}_gains': gains, f'{label}_losses': losses,
                   f'{label}_positive_substrates': int(gains > losses)})


def probabilities(archive, prefix, use, fit):
    if not use.any():
        return np.empty(0)
    source = study.source
    data = {key: archive[prefix + key][use] for key in source.OBSERVED}
    score = source.coherent.predict(source.features(data, 'FULL'), np.full(use.sum(), .5), fit)
    np.testing.assert_array_equal(score > .5, archive[prefix + 'repaired_body'][use])
    return score


def balanced_threshold(archive, fit):
    prefixes = ('MATCHED_FULL_0_', 'MATCHED_FULL_1_')
    external, own = (probabilities(archive, p, np.isfinite(archive[p + 'difference']), fit) for p in prefixes)
    if not external.size or not own.size:
        raise ValueError('A balanced threshold requires examples from both disturbance sources')
    points = np.unique(np.concatenate(([0., .5, 1.], external, own)))
    candidates = np.r_[points, (points[:-1] + points[1:]) / 2.]
    external_correct = np.searchsorted(np.sort(external), candidates, side='right') / len(external)
    own_correct = (len(own) - np.searchsorted(np.sort(own), candidates, side='right')) / len(own)
    worst = np.minimum(external_correct, own_correct)
    best = np.lexsort((candidates, np.abs(candidates - .5), -worst))[0]
    return candidates[best]


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    trained = {row['seed']: row for row in json.loads((study.source.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']}
    read = study.ledger.online.scheduled.live.live.continued.read_file
    cases = []
    for row in rows:
        policy = trained[row['seed']]
        if policy['lineage'] != row['lineage']:
            raise ValueError('The source classifier and physical archive have different lineages')
        training = read(policy['archive'])
        fit = {key.removeprefix('FULL_'): value for key, value in training.items() if key.startswith('FULL_')}
        cases.append((read(row['archive']), fit, balanced_threshold(training, fit)))
    for law in ('MATCHED', 'SHIFTED'):
        results = [audit(archive, law, fit, threshold) for archive, fit, threshold in cases]
        print(law)
        for key in results[0]:
            print(f'{key} {sum(row[key] for row in results)}')
        share = median(row['changed_at_match'] / row['matched'] for row in results if row['matched'])
        print(f'median matched-subset change rate {share:.6f}')


if __name__ == '__main__':
    main()
