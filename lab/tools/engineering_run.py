"""Collect and replay an eight-substrate engineering study with a source manifest."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from tools.provenance import record
from trackc_swap.monitor_forecast import sha


def run(name, output, sources, inputs, job, report, load, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--verify', action='store_true')
    if parser.parse_args().verify:
        saved = json.loads((output / 'raw.json').read_text(encoding='utf-8'))
        manifest = saved['sources'] | saved['provenance']['modules_sha256']
        if any(sha(p) != h for p, h in manifest.items()):
            raise ValueError('Source hash mismatch')
        with ProcessPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(job, *data) for data in inputs()]
            for future, item in zip(futures, saved['runs'], strict=True):
                row, arrays = future.result()
                archived = load(item['archive'])
                if (row != {k: v for k, v in item.items() if k != 'archive'} or archived.keys() != arrays.keys()
                        or not all(np.array_equal(archived[k], v, equal_nan=True) for k, v in arrays.items())):
                    raise ValueError(f'Physical trace, learned predictions or scores did not replay for {item["seed"]}')
        if (output / 'REPORT.md').read_text(encoding='utf-8') != report(saved['runs']):
            raise ValueError('Report differs')
        print(f'Replayed {name} across every substrate and design law')
        return
    provenance = record(name)
    if not provenance['tracked_tree_clean']:
        raise SystemExit('Commit the design before evaluating')
    target = output / 'artifacts'
    target.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(job, *data, str(target)) for data in inputs()]
        rows = [future.result()[0] for future in futures]
    raw = {'runs': rows, 'provenance': provenance, 'sources': {p: sha(p) for p in sources}}
    (output / 'raw.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    rendered = report(rows)
    (output / 'REPORT.md').write_bytes(rendered.encode())
    print(rendered)
