"""Measure whether missing paid calibration increases or decreases its renewal."""

import json

import run_p7ai_paid_calibration_retention as study


def compare(archive, law, context):
    def data(arm, key):
        return archive[f'{law}_{context}_{arm}_{key}']

    use = data('lesion', 'diverted')
    original = data('LIVE', 'purchase')[use, -1]
    cut = data('lesion', 'cut_purchase')[use]
    affordable = data('LIVE', 'in_bank')[use, -1] > 0
    more = (original != study.REFRESH) & (cut == study.REFRESH)
    less = (original == study.REFRESH) & (cut != study.REFRESH)
    errors = data('lesion', 'error')[use]
    if ((more | less) & ~affordable).any():
        raise ValueError('A renewal changed with no available earned charge')
    return int(use.sum()), int(affordable.sum()), int(more.sum()), int(less.sum()), int(errors[more].sum()), int(errors[less].sum())


def main():
    frozen = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))
    archives = [study.FILES.read_file(row['archive']) for row in frozen['runs']]
    print('# P7ai direction of the response to a lost calibration\n')
    print('The phase-five calibration write is diverted after actual paid measurement.')
    print('The phase-six decision sees the remaining physical record at the same initial charge.')
    print('All counts are summed over substrates. The direction comparison is exploratory.\n')
    print('| Law | Booking | Diverted writes | Next opportunity funded | Refresh added | Refresh removed | Final errors changed when added | Final errors changed when removed |')
    print('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
    for law, _ in study.relay.LAWS:
        for context in study.MODES:
            columns = zip(*(compare(tape, law, context) for tape in archives), strict=True)
            cells = [str(sum(col)) for col in columns]
            print(f'| {law} | {context} | ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
