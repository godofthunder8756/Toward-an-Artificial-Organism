"""Estimate how much the old report can inform a delayed acquisition decision."""

import json
from statistics import median

import numpy as np

import run_p7i_outcome_trained_relay_acquisition as study


FIELDS = ('relay_level', 'relay_port', 'risk', 'integrity_alarm')
FEATURES = ('public', 'acceptance', 'graded')


def cases(record, law):
    load = study.relay.ledger.online.scheduled.live.live.continued.read_file
    arrays = load(record['archive'])
    portions = []
    for i in (0, 1):
        own = f'{law}_RETAINED_{i}_'
        fresh = f'{law}_FRESH_{i}_'
        opened = (arrays[own + 'relay_port'] > 0) & (arrays[own + 'relay_reads'] == 1)
        info = {k: arrays[own + k][opened] for k in FIELDS}
        info['retained'] = arrays[own + 'relay_accounts'][opened].sum(1)
        info['delta'] = arrays[fresh + 'relay_accounts'][opened].sum(1) - info['retained']
        portions.append(info)
    return study.relay.live.early.concatenate(portions)


def contexts(data, feature):
    public = 3 * (data['relay_port'].astype(int) - 1) + study.locations(data['relay_level'])
    if feature == 'public':
        return public, 6
    if feature == 'acceptance':
        return public * 2 + (data['risk'] < study.relay.relay.power.GATE), 12
    grade = np.digitize(data['risk'], [.10, .20, .35, .50])
    return public * 10 + grade * 2 + data['integrity_alarm'], 60


def gain_by(data, feature, pseudocounts):
    selector, size = contexts(data, feature)
    totals = np.bincount(selector, weights=data['delta'], minlength=size)
    counts = np.bincount(selector, minlength=size)
    return (totals + pseudocounts * data['delta'].mean()) / (counts + pseudocounts)


def evaluate(trials, prior, feature):
    selected, _ = contexts(trials, feature)
    # Paired forced branches make both alternatives observable for the audit.
    supervised = gain_by(prior, feature, 16.)
    fitted = float((trials['retained'] + (supervised[selected] > 0.) * trials['delta']).mean())
    totals = np.bincount(selected, weights=trials['delta'])
    generous = float(trials['retained'].mean() + totals.clip(min=0.).sum() / len(selected))
    return fitted, generous


def main():
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    rows = saved['runs']
    development = [cases(row, 'DEV') for row in rows]
    print('# P7i exploratory information in the earlier report\n')
    print('Median across substrates. Each fitted rule uses only development trials from other substrates.')
    print('The ceiling fits a separate unrestricted lookup rule on the corresponding held outcomes.')
    print('The graded feature uses the prior scalar risk in five fixed bins and the integrity alarm bit.\n')
    print('| Law | Observed feature | Cross-substrate fit | In-sample context ceiling |')
    print('| --- | --- | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        by_feature = {feature: [] for feature in FEATURES}
        for i, row in enumerate(rows):
            held = cases(row, law)
            prior = study.relay.live.early.concatenate(development[:i] + development[i + 1:])
            for feature in FEATURES:
                by_feature[feature].append(evaluate(held, prior, feature))
        for feature, pairs in by_feature.items():
            fitted, generous = (median(col) for col in zip(*pairs, strict=True))
            print(f'| {law} | {feature} | {100. * fitted:.2f}% | {100. * generous:.2f}% |')


if __name__ == '__main__':
    main()
