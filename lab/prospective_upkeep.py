"""Causal calibration beliefs and finite-horizon planning for the P6z assay."""

from dataclasses import dataclass

import numpy as np


DRIFT = .12
PULSE = .035
WITNESS = .015
HINT = .70
WAIT = 3
WEIGHT = (.15, .25, .60)
SAMPLES = 16
MODES = ('PROSPECTIVE', 'FORGET_PORT', 'CURRENT_TRUTH')


@dataclass(frozen=True)
class Belief:
    offset: np.ndarray
    variance: np.ndarray
    port: np.ndarray

    def select(self, rows):
        return Belief(self.offset[rows], self.variance[rows], self.port[rows])


def observe_port(odds, opened, hint):
    return odds + 2. * hint / HINT**2 + np.where(opened, np.log(4.), -np.log(4.))


def observe_pulse(mean, variance, pulse):
    gain = variance / (variance + PULSE**2)
    return (mean + gain * (pulse - mean)).clip(-.9, .9), variance * (1. - gain)


def present(seen, witness, opened, balance, state):
    """Condition the policy inputs on witness and ledger values visible before acting."""
    choices = np.repeat(seen[:, None, :], 4, axis=1)
    choices[:, 0, 0] = witness[:, 0]
    choices[:, 1, 1] = witness[:, 1]
    immediate = (np.square(choices - state.offset[:, None]) + state.variance[:, None]).mean(axis=2)
    immediate[:, 2] = PULSE**2
    can_pay = balance > 0
    legal = np.column_stack((can_pay, can_pay, can_pay & opened, np.ones(len(balance), dtype=bool)))
    return choices, immediate, legal


class Planner:
    def __init__(self, mode, samples=SAMPLES):
        if mode not in MODES:
            raise ValueError(f'Unknown prospective planner mode {mode}')
        self.forget = mode == 'FORGET_PORT'
        self.privileged = mode == 'CURRENT_TRUTH'
        self.draws = {}
        for step in (1, 2):
            rng = np.random.default_rng(86715 + step)
            self.draws[step] = {k: rng.random(samples) for k in ('regime', 'open', 'credit')}
            self.draws[step]['erased'] = rng.random((samples, 2)) < .40
            for name in ('drift', 'pulse', 'witness', 'read'):
                self.draws[step][name] = rng.normal(size=(samples, 2))
            self.draws[step]['hint'] = rng.normal(size=samples)
        self.samples = samples

    def next_value(self, step, action, stored, balance, state):
        draw = self.draws[step]
        offset = np.broadcast_to(state.offset[:, None, :], (len(balance), self.samples, 2))
        variance = np.broadcast_to(state.variance[:, None, :], offset.shape)
        if action == 2:
            pulse = offset + np.sqrt(variance + PULSE**2) * draw['pulse']
            offset, variance = observe_pulse(offset, variance, pulse)
            stored = pulse
        else:
            stored = stored[:, None, :]

        variance = variance + DRIFT**2
        if self.privileged:
            offset = (offset + np.sqrt(variance) * draw['drift']).clip(-.9, .9)
            variance = np.zeros_like(variance)
        regime_p = 1. / (1. + np.exp(-state.port.clip(-50., 50.)))
        regime = draw['regime'] < regime_p[:, None]
        opened = draw['open'] < .20 + .60 * regime
        hint = 2 * regime - 1 + HINT * draw['hint']
        odds = observe_port(0. if self.forget else state.port[:, None], opened, hint)
        balance = balance[:, None] + (draw['credit'] < .65) * (step == 1)
        seen = stored * ~draw['erased'] + WITNESS * draw['read']
        witness = stored + WITNESS * draw['witness']
        next_state = Belief(offset.reshape(-1, 2), variance.reshape(-1, 2), odds.ravel())
        scores = self.scores(step, seen.reshape(-1, 2), witness.reshape(-1, 2), opened.ravel(),
                             balance.ravel(), next_state)
        return scores.min(axis=1).reshape(-1, self.samples).mean(axis=1)

    def scores(self, step, seen, witness, opened, balance, state):
        choices, immediate, legal = present(seen, witness, opened, balance, state)
        result = np.where(legal, WEIGHT[step] * immediate, np.inf)
        if step < 2:
            for action in range(4):
                rows = np.flatnonzero(legal[:, action])
                if len(rows):
                    future = self.next_value(step + 1, action, choices[rows, action],
                                             balance[rows] - (action != WAIT), state.select(rows))
                    result[rows, action] += future
        return result


def run(world, mode, samples=SAMPLES):
    """Apply the same physical writes and spending as the earlier replay policies."""
    planner = Planner(mode, samples)
    stored = world['saved'].copy()
    n = len(stored)
    row = np.arange(n)
    balance = np.ones(n, dtype=np.int8)
    odds = np.zeros(n)
    variance = np.full_like(stored, PULSE**2 + WITNESS**2)
    actions, states, costs, balances, port_flip, beliefs = [], [], [], [], [], []
    for step in range(3):
        witness = stored + world['witness_noise'][:, step]
        seen = stored * ~world['lesion'][:, step] + world['measurement_noise'][:, step]
        if step == 0:
            mean = witness.copy()
        variance += DRIFT**2
        if step == 1:
            balance += world['replenish']
        opened, hint = world['port'][:, step], world['hint'][:, step]
        local = observe_port(0., opened, hint)
        odds = local if planner.forget else observe_port(odds, opened, hint)
        current_offset = world['truth'][:, step] if planner.privileged else mean
        belief = Belief(current_offset, np.zeros_like(variance) if planner.privileged else variance, odds)
        score = planner.scores(step, seen, witness, opened, balance, belief)
        action = score.argmin(axis=1)
        if mode == 'PROSPECTIVE':
            peer = planner.scores(step, seen, witness, opened, balance, Belief(mean, variance, local))
            port_flip.append(peer.argmin(axis=1) != action)
        choices, _, legal = present(seen, witness, opened, balance, belief)
        if not np.all(legal[row, action]):
            raise ValueError('Prospective policy exceeded the local allowance')
        stored = choices[row, action]
        paid = action == 2
        stored[paid] = world['pulse'][paid, step]
        mean[paid], variance[paid] = observe_pulse(mean[paid], variance[paid], stored[paid])
        costs.append(np.square(stored - world['truth'][:, step]).mean(axis=1))
        balances.append(balance.copy())
        balance -= action != WAIT
        states.append(stored)
        actions.append(action)
        beliefs.append(odds)
    trace = {'action': np.column_stack(actions), 'cost': np.column_stack(costs), 'states': np.stack(states, axis=1),
             'balance': np.column_stack(balances), 'unspent': balance, 'port_odds': np.column_stack(beliefs)}
    if mode == 'PROSPECTIVE':
        trace['port_flip'] = np.column_stack(port_flip)
    return trace
