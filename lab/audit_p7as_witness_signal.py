"""Check whether the recorded P7as witness retains information about simulator noise."""

from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

import run_p7as_calibration_reliability as study


def simulator_regime(life, seed, shifted):
    offset = int(life.initial.tape['offset'][0])
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 96517]))
    shape = (len(life.bias), life.initial.size)
    unstable = rng.random(shape) < .45
    renewal = rng.random(shape) < (.26 if shifted else .16)
    for phase in range(1, len(unstable)):
        unstable[phase] = np.where(renewal[phase], unstable[phase], unstable[phase - 1])
    return unstable[study.PHASE - 5]


def auc(score, condition):
    low = np.sort(score[~condition])
    left = np.searchsorted(low, score[condition], side='left')
    right = np.searchsorted(low, score[condition], side='right')
    return (left + right).mean() / (2 * len(low))


def job(spec, run):
    args, _, options, _ = study.signed.prepare(*spec[:-2])
    if args[0] != run['seed']:
        raise ValueError('Carrier and recorded trial order differ')
    tape = study.FILES.read_file(run['archive'])
    rows = {}
    for law, shifted in study.relay.LAWS:
        samples = study.samples(args, shifted, study.HELD, *options)
        regime = np.concatenate([simulator_regime(life, args[0], shifted) for life in samples])
        for mode in study.signed.parent.MODES:
            prefix = f'{law}_{mode}_'
            recent = tape[prefix + 'eligible']
            fields = [tape[prefix + name][recent] for name in ('witness', 'SIGNED', 'error')]
            rows[law, mode] = regime[recent], *fields
    return rows


def main():
    runs = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    with ProcessPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(job, spec, run) for spec, run in zip(study.inputs(), runs, strict=True)]
        records = [future.result() for future in pending]
    for law, mode in records[0]:
        fields = zip(*(row[law, mode] for row in records), strict=True)
        regime, witness, signed, error = (np.concatenate(v) for v in fields)
        print(f'{law} {mode} ({len(regime)} cases)')
        print(f'Witness regime AUC {auc(witness, regime):.4f}, signed-score regime AUC {auc(signed.mean(1), regime):.4f}.')
        print(f'Low and high noise mean error rates {error[~regime].mean():.4f}, {error[regime].mean():.4f}.')


if __name__ == '__main__':
    main()
