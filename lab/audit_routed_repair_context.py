"""Locate whether early evidence, latent susceptibility or actual outcome limits the routing rule."""

import json
from statistics import median

import numpy as np

import run_p7r_routed_state_repair as study


def examine(row, law):
    archive = study.FILES.read_file(row['archive'])

    def read(name):
        return archive[f'{law}_{name}']

    prone = read('probe_prone')
    routes = read('LEARNED_routed')[:, 0]
    body = read('BODY_utility').mean(1)
    world = read('WORLD_utility').mean(1)
    fixed = max(body.mean(), world.mean())
    preferred_risk = read('probe_risk').argmax(1)
    preferred_gap = read('probe_gap').argmax(1)
    high = np.where(prone == 1, world, body)
    low = np.where(prone == 0, world, body)

    # An in-sample oracle can choose the better fixed map within each latent class.
    contextual = sum(max(body[prone == side].sum(), world[prone == side].sum()) for side in range(2)) / len(prone)
    return {'Earlier risk names prone register': float((preferred_risk == prone).mean()),
            'Earlier gap names prone register': float((preferred_gap == prone).mean()),
            'Learned map names prone register': float((routes == prone).mean()),
            'Force prone register, net minus fixed': float(high.mean() - fixed),
            'Force less prone register, net minus fixed': float(low.mean() - fixed),
            'Best in-sample hazard-conditioned map, net minus fixed': float(contextual - fixed),
            'Better actual branch in hindsight, net minus fixed': float(np.maximum(body, world).mean() - fixed)}


def main():
    saved = json.loads((study.OUT / 'raw.json').read_text(encoding='utf-8'))['runs']
    laws = [[examine(row, law) for row in saved] for law, _ in study.relay.LAWS]
    print('# P7r exploratory routing context\n')
    print('The first three rows are accuracies. The remainder are paired gains in net tokens over the stronger fixed map.')
    print('The hidden hazard and the future branch outcomes are only available to this audit.\n')
    print('| Measure | Matched | Shifted |')
    print('| --- | ---: | ---: |')
    for name in laws[0][0]:
        vals = [f'{median(r[name] for r in law):+.6f}' for law in laws]
        print(f'| {name} | ' + ' | '.join(vals) + ' |')


if __name__ == '__main__':
    main()
