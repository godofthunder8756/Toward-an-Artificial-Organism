"""Meter a single extra observation across two stages of the frozen live carrier."""

from unittest.mock import patch

import numpy as np

import live_signed_observer_amendment as amendment
import run_p6zq_physical_postwrite_model as model


parent, contest, midpoint = amendment.parent, amendment.contest, amendment.midpoint
READ, REFERENCE, OMIT = 0, 1, 2
PRICE = .001


def signed_response(inputs, variances, extra_reference, funded):
    noisy = model.nominal_pulse_noise(inputs)**2
    prior = inputs['prior']
    variance = variances[model.group(inputs).astype(int)]
    observation = inputs['pulse'].copy()
    observation[funded] = (observation[funded] + extra_reference) / 2.
    noise_variance = noisy * np.where(funded, .5, 1.)
    target = (prior + (variance / (variance + noise_variance)) * (observation - prior)).clip(-.85, .85)
    current, _ = model.estimated_state(inputs['command'], inputs['confirmation'], np.ones(len(prior), bool))
    return (target - current).clip(-amendment.MAX_INCREMENT, amendment.MAX_INCREMENT)


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, variances, allocate, donor):
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    rows = np.arange(size)
    panel = np.full(size, offset)
    component, precision, late_noise = contest.manifest(seed, offset, size, shifted)
    first_cache, offered, _, _ = midpoint.midpoint_manifest(seed, offset, precision, shifted)
    stream = 33500 if shifted else 33400
    port, _, truth, _, _, _, _ = parent.dual.mechanisms(seed, panel, stream, shifted)
    axis = parent.witness_axes(seed, config[1])[:, 4]
    query = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, size)
    settings = np.random.default_rng(np.random.SeedSequence([seed, offset, 85641])).permutation(np.arange(size) % len(parent.SETTINGS))
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85785]))
    ref_sigma = np.where(precision, .35 if shifted else .28, .13 if shifted else .10)
    read_sigma = np.where(precision, .17 if shifted else .14, .035 if shifted else .025)
    second_reference = truth[rows, component].numpy() + rng.normal(0., ref_sigma).astype(np.float32)
    second_read = rng.normal(0., read_sigma).astype(np.float32)
    selected = np.full(size, OMIT, dtype=np.int8)
    recorded = np.zeros(size, dtype=np.int8)
    pending = np.empty(0, dtype=int)
    base_trace, base_manifest = streaming.batch_trace, contest.manifest

    def read_manifest(s, off, count, shift):
        if (s, off, count, shift) != (seed, offset, size, shifted):
            return base_manifest(s, off, count, shift)
        return component, precision, late_noise

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Metered(base):
            def handle_midpoint(self, state, ids):
                nonlocal pending
                reserved = (state @ axis).numpy() > .275
                pending = ids[offered[ids] & ~(reserved & port['open'][ids])]
                revised = super().handle_midpoint(state, ids)
                pending = np.empty(0, dtype=int)
                return revised

            def decide_late(self, state, ids, first_contacts, early_permission):
                funded = ids[selected[ids] == READ]
                column = component[funded]
                late_noise[funded, column] = .5 * (late_noise[funded, column] + second_read[funded])
                recorded[funded] += 1
                return super().decide_late(state, ids, first_contacts, early_permission)

        with patch.object(streaming, 'Carrier', Metered):
            return base_trace(*args, **kwargs)

    def amend(data):
        if (len(pending) != len(data['prior']) or not np.array_equal(precision[pending], data['precision'])
                or not np.array_equal(first_cache[pending], data['first_cache'])):
            raise ValueError('The allocation no longer corresponds to the live midpoint rows')
        early = data | {'query': query[pending], 'setting': settings[pending], 'component': component[pending]}
        route = np.broadcast_to(allocate(early), (len(pending),)).astype(np.int8)
        if not np.isin(route, (READ, REFERENCE, OMIT)).all():
            raise ValueError('A sensing choice requested resources outside the registry')
        selected[pending] = route
        funded = route == REFERENCE
        recorded[pending[funded]] += 1
        return signed_response(data, variances, second_reference[pending[funded]], funded)

    with patch.object(streaming, 'batch_trace', trace), patch.object(contest, 'manifest', read_manifest):
        result = amendment.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, amend, donor)
    eligible = result['mid_write'] & ~result['remeasured']
    if not np.array_equal(recorded, selected != OMIT) or np.any((selected != OMIT) & ~eligible):
        raise ValueError('A supplementary measurement exceeded the physical eligibility and budget')
    if not np.array_equal(result['first_cache'], first_cache):
        raise ValueError('The supplemental read changed the inherited protection order')
    return result | {'measurement_route': selected, 'extra_reads': recorded}
