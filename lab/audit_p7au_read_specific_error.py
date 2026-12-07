"""Compare error discrimination separately for the current and earlier P7au readings."""

import json

import numpy as np

from audit_p7as_witness_signal import auc
import run_p7au_supported_error_forecast as study


def main():
    rows = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    tapes = [study.FILES.read_file(row['archive']) for row in rows]
    for law, contexts in rows[0]['result'].items():
        for context in contexts:
            prefix = f'{law}_{context}_'
            use = [t[prefix + 'eligible'] & t[prefix + 'supported'] for t in tapes]
            fields = ('errors', *study.HEADS)
            data = {k: np.concatenate([t[prefix + k][m] for t, m in zip(tapes, use, strict=True)]).reshape(-1, 2)
                    for k in fields}
            error = data['errors']
            ambiguous = error[:, 0] != error[:, 1]
            target = error[ambiguous, 0]
            print(f'{law} {context} ({len(error)} addresses with a supported recent measurement)')
            for arm in study.HEADS:
                values = data[arm]
                brier = np.square(values - error).mean(axis=0)
                delta = values[ambiguous, 0] - values[ambiguous, 1]
                print(f'{arm} Brier signed {brier[0]:.6f}, earlier {brier[1]:.6f}, relative AUC {auc(delta, target):.4f}.')
            split = data['DIRECT'][ambiguous, 0] - data['SIGNED'][ambiguous, 1]
            print(f'Exploratory direct-witness signed risk and signed-control earlier risk AUC {auc(split, target):.4f}.')


if __name__ == '__main__':
    main()
