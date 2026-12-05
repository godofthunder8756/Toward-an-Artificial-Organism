"""Test archived pre-read evidence for a reliability estimate specific to world memory."""

import json
from statistics import median

import numpy as np

import run_p7h_live_delayed_world_relay as study
from run_p6w_contextual_witness_correction import predict


FIELDS = (*study.source.OBSERVED, 'issued_delta', 'repaired_body', 'integrity_alarm', 'risk', 'relay_port', 'relay_level')
MODES = ('MARGIN', 'REPORT', 'READBACK')


def trials(record, law):
    load = study.ledger.online.scheduled.live.live.continued.read_file
    archive = load(record['archive'])
    parts = []
    for case in (0, 1):
        own, fresh = (f'{law}_{k}_{case}_' for k in ('RETAINED', 'FRESH'))
        use = (archive[own + 'relay_reads'] == 1) & (archive[own + 'relay_port'] > 0)
        fields = {k: archive[own + k][use] for k in FIELDS}
        fields['retained_miss'] = archive[own + 'relay_accounts'][use].sum(1) == 0
        fields['fresh_miss'] = archive[fresh + 'relay_accounts'][use].sum(1) == 0
        parts.append(fields)
    return study.live.early.concatenate(parts)


def design(data, mode):
    wrote_world = ~data['repaired_body']
    predicted = data['world_prediction'] + wrote_world * data['issued_delta']
    margin = predicted - data['relay_level']
    quiet = data['relay_port'] == 1
    common = (margin, np.abs(margin), np.square(margin), quiet, quiet * np.abs(margin))
    if mode == 'MARGIN':
        return np.column_stack(common)
    if mode == 'REPORT':
        return np.column_stack((*common, data['risk'], data['integrity_alarm']))
    innovation = data['body_adc'] - data['body_prediction']
    displacement = study.source.live_test.predicted_shift(data)
    return np.column_stack((*common, wrote_world, np.abs(innovation), np.abs(displacement),
                            np.abs(innovation + displacement) - np.abs(innovation),
                            wrote_world * np.abs(displacement), np.abs(innovation) * np.abs(margin)))


def analyze(train, held, kind):
    observed = np.column_stack((train['retained_miss'], train['fresh_miss'])).astype(np.float32)
    fitted = study.live.prior.fit(design(train, kind), observed)
    risk = predict(design(held, kind), fitted).clip(0., 1.)
    more_reliable = risk[:, 1] < risk[:, 0]
    outcome = held['retained_miss']
    selected = np.where(more_reliable, held['fresh_miss'], outcome)
    predicted_margin = design(held, 'MARGIN')[:, 1]
    near = predicted_margin < .20
    return (float(np.square(risk[:, 0] - outcome).mean()), float(np.square(risk[near, 0] - outcome[near]).mean()),
            float((~selected).mean()), float(more_reliable.mean()))


def main():
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    carriers = saved['runs']
    train_data = [trials(item, 'MATCHED') for item in carriers]
    print('# Exploratory reliability of a specific postwrite estimate\n')
    print('Fit on matched-law samples from the other seven substrates. Evaluate paired archived observations from the held substrate.')
    print('The first-order predictor uses the observed world forecast, the issued world correction and the later queried threshold.')
    print('The readback fit adds evidence already acquired when the writer discriminated body and world changes. No fit executed a new action.\n')
    print('| Law | Available information | World error Brier | Brier near predicted threshold | Simulated source choice accuracy | Fresh rate |')
    print('| --- | --- | ---: | ---: | ---: | ---: |')
    for law, _ in study.LAWS:
        metrics = {name: [] for name in MODES}
        for i, row in enumerate(carriers):
            train = study.live.early.concatenate(train_data[:i] + train_data[i + 1:])
            held = trials(row, law)
            for name in MODES:
                metrics[name].append(analyze(train, held, name))
        for name, collected in metrics.items():
            cells = [f'{median(scores):.6f}' for scores in zip(*collected, strict=True)]
            print(f'| {law} | {name} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
