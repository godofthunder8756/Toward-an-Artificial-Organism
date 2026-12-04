"""Fit distinct live readers under the same maintained-state intervention."""

from unittest.mock import patch

import numpy as np

import live_late_observer_fusion as fusion


parent = fusion.physical.parent
coherent = parent.coherent


def fault_context(residual, group):
    return np.column_stack((residual, np.square(residual), np.eye(6)[group]))


def query_context(answers, query, residual, group, signal):
    return np.column_stack((answers, np.abs(answers - .5), query, fault_context(residual, group), signal))


def fit(tape):
    label = tape['lesion'] != 0
    weights = np.ones(len(label))
    fault_fit = coherent.fit(tape['fit_fault'], tape['fault_anchor'], label, weights)
    query_fit = coherent.fit(tape['fit_query'], tape['query_anchor'], tape['target'], weights)
    return {'fault': fault_fit, 'query': query_fit}


def batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, variance, mode, donor, fitted=None):
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    base_trace, base_risks, base_fault = streaming.batch_trace, parent.risks, parent.ledger.probabilities
    current = np.empty(0, dtype=int)
    fault_seen = np.zeros(size, dtype=bool)
    query_seen = np.zeros(size, dtype=bool)
    fault_x = np.zeros((size, 10))
    query_x = np.zeros((size, 16))
    fault_prediction = np.full(size, np.nan)
    fault_anchor = np.full(size, np.nan)
    query_anchor = np.full(size, np.nan)
    query_risk = np.full((size, 2), np.nan)

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Readers(base):
            def decide_late(self, state, rows, first_contacts, early_permission):
                nonlocal current
                current = rows
                result = super().decide_late(state, rows, first_contacts, early_permission)
                current = np.empty(0, dtype=int)
                return result

        with patch.object(streaming, 'Carrier', Readers):
            return base_trace(*args, **kwargs)

    def detector(residual, group, models, scales):
        original, ordinary = base_fault(residual, group, models, scales)
        if len(current) != len(residual) or np.any(fault_seen[current]):
            raise ValueError('Unexpected fault-reader call outside the live decision')
        inputs = fault_context(residual, group)
        risk = original if fitted is None else coherent.predict(inputs, original, fitted['fault'])
        fault_anchor[current] = original
        fault_x[current], fault_prediction[current], fault_seen[current] = inputs, risk, True
        return risk, ordinary

    def risks(answers, query, _faults, residual, group, signal, model):
        if np.all(query_seen[current]):
            return base_risks(answers, query, fault_anchor[current], residual, group, signal, model)
        if len(current) != len(answers) or np.any(query_seen[current]) or not np.all(fault_seen[current]) or signal is None:
            raise ValueError('Unexpected query-reader call outside the live decision')
        inputs = query_context(answers, query, residual, group, signal)
        original = base_risks(answers, query, fault_anchor[current], residual, group, signal, model)
        base_probability = np.where(answers[:, 0] > .5, 1. - original[:, 0], original[:, 0])
        if fitted is None:
            risk = original
        else:
            probability = coherent.predict(inputs, base_probability, fitted['query'])
            risk = coherent.risks(probability, answers > .5)
        query_anchor[current] = base_probability
        query_x[current], query_risk[current], query_seen[current] = inputs, risk, True
        return risk

    with (patch.object(streaming, 'batch_trace', trace), patch.object(parent, 'risks', risks),
          patch.object(parent.ledger, 'probabilities', detector)):
        tape = fusion.batch(seed, offset, config, grouped, detectors, cutoff, reads, shifted, variance, mode, donor)
    if (not fault_seen.all() or not query_seen.all()
            or not np.allclose(tape['fault_probability'], fault_prediction, rtol=0., atol=4e-8)
            or not np.array_equal(tape['risk_live'], query_risk)
            or not np.array_equal(tape['selected'], parent.decision(query_risk, tape['setting']))):
        raise ValueError('Both specialists must deliver their estimates through the actual carrier')
    return tape | {'fit_fault': fault_x, 'fit_query': query_x, 'fault_anchor': fault_anchor, 'query_anchor': query_anchor}
