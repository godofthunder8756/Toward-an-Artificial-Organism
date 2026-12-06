"""Decompose signed motor forecast error into offset and response terms."""

import json
from statistics import median

import numpy as np

import run_p7af_expected_repair_effect as study


def compare(tape, law, context, name):
    def data(key):
        return tape[f'{law}_{context}_forecast_{key}']

    use = data('booked')
    residual = (data(name)[use] - data('targets')[use]).reshape(-1, 2, 2)
    booking_offset = np.square(residual.mean(2)).mean(1)
    offset = float(booking_offset.mean())
    response = float(np.square((residual[:, :, 1] - residual[:, :, 0]) / 2.).mean())
    total = float(np.square(residual).mean())
    if not np.isclose(total, offset + response, rtol=1e-12, atol=1e-12):
        raise ValueError('The paired sign decomposition lost forecast error')
    tail = np.sort(booking_offset)[-max(1, len(booking_offset) // 20):]
    return offset, response, offset / total, float(tail.sum() / booking_offset.sum())


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    archives = [study.FILES.read_file(row['archive']) for row in rows]
    print('# P7af error common to both signs and error in the signed response\n')
    print('Average the residuals across the two signs to isolate error in the predicted offset.')
    print('Take half their difference to isolate error in the predicted signed response.')
    print('Their squared contributions sum to the exact recorded forecast MSE before aggregating across substrates.')
    print('Only booked repairs enter the paired substrate medians. This analysis is exploratory.\n')
    print('| Law | Booking | Predictor | Offset MSE | Signed response MSE | Share from offset | Share of offset error in worst 5% of bookings |')
    print('| --- | --- | --- | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for context in study.parent.CONTEXTS:
            for name in ('MOTOR', 'CURRENT', 'DIRECT'):
                values = zip(*(compare(tape, law, context, name) for tape in archives), strict=True)
                common, signed, share, tail = [median(sequence) for sequence in values]
                print(f'| {law} | {context} | {name} | {common:.6f} | {signed:.6f} | {share:.2%} | {tail:.2%} |')


if __name__ == '__main__':
    main()
