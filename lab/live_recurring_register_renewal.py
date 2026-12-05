"""Continue a physical register, its power account and its write receipt across rounds."""

import numpy as np
import torch

import live_register_reliability as live


ARMS = ('LOOP', 'READ_ONLY', 'STALE', 'RESCUE', 'PUBLIC', 'RAW')
ROUNDS = 3


class Schedule:
    def __init__(self, first, seed, offset, shifted, phase):
        rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 86269, phase]))
        size = first.size
        shape = (size, 2)
        read_sd = .035 if shifted else .020
        hit = rng.random(shape) < (.46 if shifted else .37)
        sign = 2 * rng.integers(0, 2, shape) - 1
        lower, upper = (.10, .53) if shifted else (.14, .38)
        self.drift = hit * sign * rng.uniform(lower, upper, shape) + rng.normal(0., read_sd, shape)
        self.threat = rng.integers(0, 2, size, dtype=np.int8)
        self.priority = rng.integers(0, 2, size, dtype=np.int8)
        self.thresholds = rng.uniform(-.45, .45, shape).astype(np.float32)
        self.ports = rng.random(shape) < .8
        self.fee = np.asarray([.08, .22], dtype=np.float32)[rng.integers(0, 2, size)]
        self.current = rng.normal(0., read_sd, shape)
        self.checksum = rng.normal(0., .065 if shifted else .04, shape)
        self.memory = rng.normal(0., .17 if shifted else .12, shape)
        self.fresh = first.tape['targets'] + rng.normal(0., .21 if shifted else .13, shape)
        self.receipt = rng.normal(0., read_sd, shape)


class Round(live.Trial):
    def __init__(self, initial, current, schedule):
        self.size, self.contacts = initial.size, initial.contacts
        self.nominal, self.scale = initial.scale, current['scale']
        self.encoded = current['state']
        self.written = live.projection(self.encoded, self.contacts).numpy()[:, 2:4]
        self.port, self.fee = schedule.ports, schedule.fee
        self.tape = initial.tape | {'charge': current['paid'], 'threat': schedule.threat,
                                   'priority': schedule.priority, 'thresholds': schedule.thresholds}
        ratio = self.nominal / self.scale
        self.current_noise = schedule.current * ratio
        self.checksum_noise = schedule.checksum
        self.memory_noise = schedule.memory * ratio
        self.reference_adc, self.drift = schedule.fresh, schedule.drift
        self._damage()


def inputs(trial, gap):
    features = {k: trial.tape[k] for k in ('threat', 'priority', 'thresholds', 'accept', 'charge')}
    feasible = np.column_stack([np.ones(trial.size, dtype=bool) if fresh < 0 else trial.port[:, fresh]
                                for _, fresh in live.ACTIONS])
    return features | {'gap': gap, 'port': trial.port, 'fee': trial.fee, 'feasible': feasible}


def renew(trial, result, arm, noise, nominal):
    contacts = trial.contacts
    before = torch.from_numpy(result['held'])
    levels = live.projection(before, contacts).numpy()
    selected = result['checked']
    wear = 1 + (trial.tape['threat'][:, None] == live.BANK)
    attenuation = np.where(result['protected'], 1., live.STEP**wear).astype(np.float32)
    gain = trial.scale * attenuation
    drive = result['fresh_adc'] * nominal
    if arm == 'READ_ONLY':
        alternate = np.where(selected, drive, levels[:, 4:6])
        next_state = live.write(before, contacts[:, 4:6], alternate)
    else:
        next_state = live.write(before, contacts[:, :2], np.where(selected, drive, levels[:, :2]))
        gain = np.where(selected, nominal, gain)

    actual = live.projection(next_state, contacts).numpy()
    local = np.zeros_like(actual[:, :2])
    local[selected] = (actual[:, :2] / gain + noise)[selected]
    checksum = live.checksum(local)
    receipt_slice = slice(4, 6) if arm in ('STALE', 'RESCUE') else slice(2, 4)
    sent = np.where(selected, checksum, actual[:, receipt_slice])
    next_state = live.write(next_state, contacts[:, receipt_slice], sent)
    renewed = live.projection(next_state, contacts).numpy()

    data = levels[:, :2] if arm == 'READ_ONLY' else np.where(selected, drive, levels[:, :2])
    if (not np.allclose(data, renewed[:, :2], rtol=0., atol=1e-9)
            or not np.allclose(sent, renewed[:, receipt_slice], rtol=0., atol=1e-9)):
        raise ValueError('The sensed value or its actual write receipt failed to reach the selected contact')
    if arm in ('STALE', 'RESCUE') and not np.allclose(renewed[:, 2:4], levels[:, 2:4], rtol=0., atol=1e-9):
        raise ValueError('The diverted receipt updated the active continuity check')
    paid = result['earned'][:, 1].astype(np.int8)
    return {'state': next_state, 'scale': gain, 'paid': paid, 'receipt': local,
            'renewed_projection': renewed, 'pulses': 2 * selected.sum(1)}
