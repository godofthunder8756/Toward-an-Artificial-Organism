"""Calibrate two independent decisions on the physically maintained forecast."""

from unittest.mock import patch

import numpy as np

import live_powered_forecast_conjunction as circuit
from live_shared_state_consumers import coherent, parent, query_context


def integrity_features(data, adc_only):
    raw, scale, precision = data['measurement'], data['scale'], data['precision']
    context = np.column_stack((raw, np.abs(raw), scale, precision, np.abs(raw) * scale))
    if adc_only:
        return context
    forecast = data['forecast']
    innovation = raw - forecast
    return np.column_stack((context, forecast, np.abs(forecast), innovation,
                            np.abs(innovation), data['standardized_residual'], np.abs(innovation) * scale))


def prediction_slip(tape, eligible):
    intended = (tape['encoded_prediction'][eligible] - circuit.memory.SYMBOL * (tape['decoded'][eligible] - 1.)) / circuit.memory.GAIN
    return np.abs(tape['actual_at_read'][eligible] - intended) > .12


def query_readout(answers, original, adjusted):
    return adjusted


def learn(tape):
    eligible = circuit.memory.correction.eligible(tape)
    slipped = prediction_slip(tape, eligible)
    anchor = float(np.mean(slipped).clip(.01, .99))
    result = {'anchor': anchor}
    for head in ('integrity_full', 'integrity_adc'):
        result[head] = coherent.fit(tape[head][eligible], np.full(len(slipped), anchor), slipped, np.ones(len(slipped)))
    disagree = (tape['answers'][:, 0] > .5) != (tape['answers'][:, 1] > .5)
    result['query'] = coherent.fit(tape['fit_query'], tape['query_anchor'], tape['target'], 1. + 4. * disagree)
    return result


def batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, schedule, donor,
          mode, fit_query=None, fit_integrity=None, adc_only=False, restore=None):
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    base_trace, base_risk, base_alarm = streaming.batch_trace, parent.risks, circuit.integrity_decision
    rows = np.empty(0, dtype=int)
    read_rows = np.empty(0, dtype=int)
    eligible = np.zeros(size, dtype=bool)
    dispatched = np.zeros(size, dtype=bool)
    integrity_seen = np.zeros(size, dtype=bool)
    q_context = np.zeros((size, 16))
    i_full, i_adc = np.full((size, 11), np.nan), np.full((size, 5), np.nan)
    q_anchor, i_prob = np.full(size, np.nan), np.full(size, np.nan)
    query_used = np.full((size, 2), np.nan)
    dispatched_alarm = np.zeros(size, dtype=bool)

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class Readers(base):
            def decide_late(self, state, ids, contacts, permission):
                nonlocal rows
                rows = ids
                output = super().decide_late(state, ids, contacts, permission)
                eligible[self.pending[0]] = True
                rows = np.empty(0, dtype=int)
                return output

            def read(self, ids):
                nonlocal read_rows
                read_rows = ids[eligible[ids]]
                result = super().read(ids)
                read_rows = np.empty(0, dtype=int)
                return result

        with patch.object(streaming, 'Carrier', Readers):
            return base_trace(*args, **kwargs)

    def risks(answers, query, faults, residual, group, signal, fit):
        old = base_risk(answers, query, faults, residual, group, signal, fit)
        if np.all(dispatched[rows]):
            return old
        if len(rows) != len(answers) or np.any(dispatched[rows]) or signal is None:
            raise ValueError('The fitted query was not called at its own live decision')
        context = query_context(answers, query, residual, group, signal)
        anchor = np.where(answers[:, 0] > .5, 1. - old[:, 0], old[:, 0])
        if fit_query is None:
            result = old
        else:
            adjusted = coherent.risks(coherent.predict(context, anchor, fit_query), answers > .5)
            result = query_readout(answers, old, adjusted)
        if result.shape != old.shape:
            raise ValueError('The specialist changed the number of available query actions')
        q_context[rows], q_anchor[rows], query_used[rows], dispatched[rows] = context, anchor, result, True
        return result

    def alarm(data):
        if len(data['forecast']) != len(read_rows) or np.any(integrity_seen[read_rows]):
            raise ValueError('The integrity specialist received a duplicate or mismatched physical outcome')
        full, adc = integrity_features(data, False), integrity_features(data, True)
        i_full[read_rows], i_adc[read_rows], integrity_seen[read_rows] = full, adc, True
        if fit_integrity is None:
            decision = base_alarm(data)
        else:
            fit = fit_integrity['integrity_adc' if adc_only else 'integrity_full']
            context = adc if adc_only else full
            probability = coherent.predict(context, np.full(len(context), fit_integrity['anchor']), fit)
            i_prob[read_rows] = probability
            decision = probability > circuit.GATE
        dispatched_alarm[read_rows] = decision
        return decision

    with (patch.object(streaming, 'batch_trace', trace), patch.object(parent, 'risks', risks),
          patch.object(circuit, 'integrity_decision', alarm)):
        tape = circuit.batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, schedule, donor, mode, restore)
    choice = parent.decision(query_used, tape['setting'])
    if (not dispatched.all() or not np.array_equal(integrity_seen, circuit.memory.correction.eligible(tape))
            or not np.array_equal(choice, tape['selected']) or not np.array_equal(dispatched_alarm, tape['integrity_alarm'])):
        raise ValueError('The learned specialist outputs did not reach both distinct decisions')
    return tape | {'fit_query': q_context, 'query_anchor': q_anchor, 'integrity_full': i_full,
                   'integrity_adc': i_adc, 'integrity_probability': i_prob, 'query_risk': query_used}
