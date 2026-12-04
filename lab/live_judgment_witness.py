"""P6x streaming carrier with a paid sixth direction for the query witness."""

from itertools import product
from unittest.mock import patch

import numpy as np
import torch
from torch.nn import functional as F

import run_p6zf_coherent_judgment_risk as coherent


early = coherent.early
memory, ledger, later = early.memory, early.ledger, early.later
dual, recurrent, calibration, streaming = memory.dual, memory.recurrent, memory.calibration, memory.streaming
online, paired, prior = memory.online, memory.paired, memory.prior
SETTINGS = np.asarray(tuple(product((.002, .012), (.60, .85))))
LANES = ('HEALTHY', 'STAY', 'PAID', 'LIVE', 'HALT', 'LATE')


def policy_fit(archive):
    def fields(prefix):
        return {k.removeprefix(prefix): v for k, v in archive.items() if k.startswith(prefix)}

    parameters = fields('WITNESS_CACHE_')
    center, scale = (torch.from_numpy(parameters[k]) for k in ('early_mean', 'early_std'))
    encoder = early.Encoder(len(center))
    encoder.load_state_dict({k.removeprefix('encoder.'): torch.from_numpy(v)
                             for k, v in parameters.items() if k.startswith('encoder.')})
    encoder.eval()

    def encode(state, query):
        inputs = torch.column_stack((state, torch.as_tensor(query, dtype=state.dtype)))
        return .55 * encoder((inputs - center) / scale).flatten().tanh()

    return encode, fields('FOCUSED_CACHE_'), fields('FOCUSED_LATE_')


def witness_axes(seed, axes):
    original = torch.column_stack((axes, memory.memory_axis(seed, axes)))
    rng = torch.Generator().manual_seed(seed + 85531)
    candidate = torch.randn(axes.shape[0], generator=rng)
    new = F.normalize(candidate - original @ (original.T @ candidate), dim=0)
    return torch.column_stack((original, new))


def risks(answers, query, faults, residual, group, signal, fit):
    margins = np.column_stack((answers, np.abs(answers - .5), query))
    evidence = np.column_stack((margins, faults, residual))
    z = later.design(later.context(evidence, group)).astype(np.float32)
    if signal is not None:
        z = np.column_stack((z, signal))
    probability = coherent.predict(z, answers[:, 0], fit)
    return coherent.risks(probability, answers > .5)


def decision(risk, settings):
    costs, safe = SETTINGS[settings].T
    value = 1. - risk
    value[:, 1] -= costs
    return np.column_stack((value, safe)).argmax(axis=1)


def batch(seed, offset, cfg, grouped, detectors, threshold, rules, shifted, lane, donor=None):
    args, axes, p, aid, _, _ = cfg
    inputs, model, basis, _, _, _ = args
    state, direction, _, stats, params = inputs
    physical = model.carrier
    n = streaming.CFG.n_envs
    panel = np.full(n, offset)
    stream = 33500 if shifted else 33400
    port, initial, truth, future, lesion, witness_noise, local_noise = dual.mechanisms(seed, panel, stream, shifted)
    fault = paired.previous.events_for(seed, panel, stream + 1)
    permit = paired.previous.reserve.tape_permissions(seed, {'batch': panel})
    query = np.random.default_rng(np.random.SeedSequence([seed, offset, 85107])).integers(0, 2, n)
    rng = np.random.default_rng(np.random.SeedSequence([seed, offset, 85641]))
    setting = rng.permutation(np.arange(n) % len(SETTINGS))
    read_noise = rng.normal(0., .04, n).astype(np.float32)
    ledger_noise = np.random.default_rng(np.random.SeedSequence([seed, offset, stream, 85361])).normal(0., .04, n).astype(np.float32)
    protected = witness_axes(seed, axes)
    internal = protected[:, 2:]
    g = axes[:, 2:]
    ledger_axis, cache_axis = protected[:, -2:].T
    late_axes = basis.T @ axes
    late_g = late_axes[:, 2:]
    healthy, halted = lane == 'HEALTHY', lane == 'HALT'
    encode, cache_fit, late_fit = rules
    t = {'query': query, 'setting': setting, 'lesion': np.zeros(n, dtype=np.int8) if healthy else fault['type'],
         'work': np.zeros((n, 4), dtype=np.int16), 'seen': np.zeros(n, dtype=np.int8)}
    t |= {k: np.full(n, -1, dtype=np.int8) for k in ('upkeep', 'decoded', 'selected', 'latch_action', 'inverted_action')}
    t |= {k: np.zeros(n, dtype=bool) for k in ('reserved', 'remeasured', 'spent')}
    t |= {k: np.full(n, np.nan, dtype=np.float32) for k in ('written', 'held', 'read', 'fault_probability', 'answer')}
    t |= {k: np.full((n, size), np.nan, dtype=np.float32) for k, size in
          (('first', 24), ('installed', 24), ('current', 24), ('calibration', 2), ('raw', 2), ('answers', 2))}
    t |= {k: np.full((n, 2), np.nan) for k in ('risk_live', 'risk_late', 'risk_latch', 'risk_inverted')}
    base = streaming.Carrier

    class Carrier(base):
        def choose_early(self, h, rows):
            old = h @ g
            expected = old + witness_noise[rows]
            usable = torch.ones_like(lesion[rows]) if healthy else ~lesion[rows]
            measured = old * usable + local_noise[rows]
            x = np.column_stack([dual.timing.covariates(expected[:, k].numpy(), measured[:, k].numpy()) for k in range(2)])
            action = online.choose('HEALTHY' if healthy else 'LEARNED', x, port['hint'][rows], aid)
            register = online.reinstate(measured, expected, action)
            old_recurrent = dual.remove(h, protected[:, 2:5])
            code = encode(old_recurrent, query[rows])
            body = dual.remove(old_recurrent, cache_axis[:, None])
            action_code = .55 * torch.from_numpy(action.astype(np.float32) - 1.)
            t['upkeep'][rows], t['reserved'][rows], t['written'][rows] = action, action == 2, code.numpy()
            t['work'][rows, 2] += 3
            t['work'][rows, 3] += action < 2
            return body + register @ g.T + action_code[:, None] * ledger_axis + code[:, None] * cache_axis

        def decide_late(self, h, rows, first, early_permission):
            decoded = memory.decode((h @ ledger_axis).numpy(), ledger_noise[rows], False)
            held = (h @ cache_axis).numpy()
            signal = (held + read_noise[rows]) / (memory.DECAY if halted else 1.)
            here = dual.remove(h, protected[:, -2:])
            possible = permit[rows, 1] & ~first.bool()
            installed = paired.contacts.contacts(physical.logits(physical.second, dual.remove(here, g), possible,
                                                                  early_permission), possible)
            visible = calibration.route_wear(here @ basis, recurrent.payload(installed), late_axes, 16)
            cal = visible @ late_g
            nominal = dual.remove(visible, late_g)
            reserve = t['reserved'][rows]
            received = reserve & port['open'][rows]
            cal[received] = future[rows[received]]
            raw = nominal @ p + truth[rows] + torch.from_numpy(fault['witness_noise'][rows])
            current = recurrent.fault(nominal, fault, rows, donor)
            discrepancy = raw - cal - current @ p
            group = 2 * decoded + received
            score, _ = ledger.probabilities(discrepancy.abs().numpy(), group, detectors, grouped)
            paid = current + discrepancy @ p.T

            def answer(x):
                return model(x, x.new_zeros((len(x), 2)))[0].sigmoid()[np.arange(len(x)), query[rows]].numpy()

            possible_answers = np.column_stack((answer(current), answer(paid)))
            base = (possible_answers, query[rows], score, discrepancy.abs().numpy(), group)
            live = risks(*base, signal, cache_fit)
            late = risks(*base, None, late_fit)
            latch = risks(*base, t['written'][rows] + read_noise[rows], cache_fit)
            inverted = risks(*base, -held + read_noise[rows], cache_fit)
            if lane in ('LIVE', 'HALT', 'LATE'):
                use = decision(late if lane == 'LATE' else live, setting[rows])
            else:
                use = np.full(len(rows), 1 if lane == 'PAID' else 0, dtype=int)
            spend = use == 1
            t['selected'][rows], t['spent'][rows] = use, spend
            t['answer'][rows] = possible_answers[np.arange(len(rows)), spend.astype(int)]
            t['answers'][rows], t['held'][rows], t['read'][rows] = possible_answers, held, signal
            t['latch_action'][rows] = decision(latch, setting[rows])
            t['inverted_action'][rows] = decision(inverted, setting[rows])
            t['risk_live'][rows], t['risk_late'][rows] = live, late
            t['risk_latch'][rows], t['risk_inverted'][rows] = latch, inverted
            t['decoded'][rows], t['remeasured'][rows], t['fault_probability'][rows] = decoded, received, score
            t['installed'][rows], t['current'][rows], t['raw'][rows] = installed.numpy(), current.numpy(), raw.numpy()
            t['calibration'][rows] = cal.numpy()
            t['work'][rows, 1] += installed.sum(1).numpy().astype(np.int16) * 16
            t['work'][rows, 2] += 3
            t['work'][rows, 3] += reserve
            t['seen'][rows] += 1
            return torch.where(torch.from_numpy(spend[:, None]), paid, current) @ basis.T

        @torch.no_grad()
        def observe(self, ids, slots, observations):
            held = ids[(slots == 5) | (slots == 6)]
            for step in (4, 5, 6, 8):
                rows = ids[slots == step]
                if not len(rows):
                    continue
                h = self.h[rows]
                allow = permit[rows, 0]
                if step == 4:
                    first = paired.contacts.contacts(physical.logits(physical.first, h, allow, torch.zeros_like(allow)), allow)
                    t['first'][rows] = first.numpy()
                    h = paired.previous.acquired.wear(h, first, 4)
                else:
                    first = torch.from_numpy(t['first'][rows])
                    if step == 5:
                        h = dual.remove(h, protected[:, 2:5]) + initial[rows] @ g.T
                        h = calibration.route_wear(h, recurrent.payload(first), axes, 4)
                        h = self.choose_early(h, rows)
                    else:
                        h = memory.retained_wear(h, first, protected, halted)
                        if step == 8:
                            h = self.decide_late(h, rows, first, allow)
                t['work'][rows, 0] += first.sum(1).numpy().astype(np.int16) * 4
                self.h[rows] = h
            before = self.h[held].clone()
            self.h[held] = dual.remove(before, internal)
            super().observe(ids, slots, observations)
            self.h[held] = online.scheduled.live.live.dual.retain_pair(before, self.h[held], protected)

    with (patch.object(streaming, 'Carrier', Carrier), patch.object(streaming, 'make_runner', prior.independent_runner),
          patch.object(streaming.live, 'ConsumerWorld', prior.RowLocalWorld), patch.object(torch, 'multinomial', prior.categorical)):
        tape, valid = streaming.batch_trace(seed, state, direction, physical.controller, stats, params, 'CARRY', offset)
    valid_work = (np.all(t['work'] == [96, 96, 6, 1]) and np.all(t['seen'] == 1)
                  and np.array_equal(t['decoded'], t['upkeep']) and not t['first'][~permit[:, 0].numpy()].any()
                  and not t['installed'][(~permit[:, 1].numpy()) | t['first'].astype(bool)].any())
    if not (valid[0] and valid_work):
        raise ValueError('The live judgment carrier failed its physical work audit')
    target = tape['history_audit'][np.arange(n), np.asarray(paired.QUERIES)[query], 3].astype(bool)
    return tape | t | {'target': target}
