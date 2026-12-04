"""Select the physical signed correction gain before applying the live write."""

from unittest.mock import patch

import numpy as np

import live_recurrent_observer_upkeep as circuit


memory = circuit.memory
GAINS = np.array([0., .25, .55, .85, 1.], dtype=np.float32)
DEFAULT = 2


def batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, select, donor):
    parent = circuit.physical.parent
    streaming = parent.streaming
    size = streaming.CFG.n_envs
    codes = np.full(size, -1, dtype=np.int8)
    state = {k: np.full(size, np.nan, dtype=np.float32) for k in ('gain_raw', 'gain_ledger')}
    candidates = []
    pending = None
    base_trace, base_fuse = streaming.batch_trace, memory.fuse

    def fuse(carried, raw, scale, precision, mode):
        output = base_fuse(carried, raw, scale, precision, mode)
        candidates.append((carried, raw, scale, precision))
        return output

    def control(estimate, reference):
        nonlocal pending
        if pending is None:
            raise ValueError('The live gain decision missed its sensing opportunity')
        rows, (carried, raw, retained, precision) = pending
        pending = None
        if len(estimate) != len(rows) or np.any(codes[rows] != -1):
            raise ValueError('The live gain was applied to the wrong physical writes')
        evidence = {'estimate': estimate, 'reference': reference, 'raw': raw, 'carried': carried,
                    'scale': retained, 'precision': precision}
        selected = np.broadcast_to(select(evidence), (len(rows),)).astype(np.int8)
        if not np.isin(selected, np.arange(len(GAINS))).all():
            raise ValueError('A learned gain exceeded the physical action set')
        codes[rows] = selected
        state['gain_raw'][rows], state['gain_ledger'][rows] = raw, carried
        return (GAINS[selected] * (reference - estimate)).clip(-circuit.MAX_UPDATE, circuit.MAX_UPDATE)

    def trace(*args, **kwargs):
        base = streaming.Carrier

        class GainControl(base):
            def decide_late(self, state, rows, first_contacts, early_permission):
                nonlocal pending
                outgoing = super().decide_late(state, rows, first_contacts, early_permission)
                if len(candidates) != 1 or pending is not None or self.pending is None:
                    raise ValueError('The measured context did not reach the write decision')
                chosen, *_ = self.pending
                pending = (chosen, candidates.pop())
                return outgoing

        with patch.object(streaming, 'Carrier', GainControl):
            return base_trace(*args, **kwargs)

    with (patch.object(streaming, 'batch_trace', trace), patch.object(memory, 'fuse', fuse),
          patch.object(circuit, 'command', control)):
        tape = circuit.batch(seed, offset, cfg, grouped, detectors, cutoff, reads, shifted, variance, 'FULL', donor)
    if pending is not None or candidates or not np.array_equal(codes >= 0, memory.correction.eligible(tape)):
        raise ValueError('The controller skipped a legal gain decision or exceeded the registered work')
    return tape | state | {'gain_code': codes}
