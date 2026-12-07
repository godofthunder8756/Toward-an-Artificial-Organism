"""Run the learned allocator, motor and renewal policies across successive cycles."""

from dataclasses import dataclass
from unittest.mock import patch

import numpy as np

import run_p7bb_maintenance_information_value as learned


study, shared = learned.study, learned.shared


@dataclass(frozen=True)
class Round:
    phase: int
    state: dict
    offer: dict
    assessment: np.ndarray | None
    after: dict
    payment: dict


def motor_offer(life, state, offer, phase, action):
    funded, payment = shared.fund(life, state, phase, action)
    elapsed = np.where(payment['bought'], 0, offer['elapsed'])
    quote = study.inspect(life, funded, phase, elapsed)
    prepared, _ = life.quote(funded, phase)
    voltage = study.acquired.routed.project(prepared, life.contacts).numpy()[:, 0]
    lane = (.8 * voltage + life.map_noise[phase] > 0.).astype(np.int8)
    return funded, payment, quote | {'motor_lane': lane, 'last_work': action, 'fresh': payment['bought']}


def enact_motor(life, controller, state, phase, funded, payment, command, eligible):
    plant = study.signed.world.base.evidence.parent
    ordinary = life.step

    def step(*args, **kwargs):
        endogenous = plant.commands

        def enact(observation, mode, fit):
            return np.where(eligible, command, endogenous(observation, mode, fit))

        with patch.object(plant, 'commands', enact):
            return ordinary(*args, **kwargs)

    with patch.object(life, 'step', step):
        end, trace = shared.world.world_step(life, funded, phase, payment, controller.repair, controller.motor)
    np.testing.assert_array_equal(trace['command'][eligible], command[eligible])
    study.signed.continuation.balance_check(state, end, [trace])
    return end, trace


class AssessmentLoop:
    def __init__(self, controller, monitor, models, arm):
        self.controller = controller
        self.monitor = monitor
        self.terminal, self.late, self.motors, self.early = models
        self.arm = arm

    def assess(self, offer):
        source = learned.evidence(self.arm)
        return None if source == 'DIRECT' else learned.addressed.estimate(offer, self.monitor, source)

    def step(self, life, state, offer, phase, booked, eligible, *, router=None, motor=None, pulse=None):
        if phase < study.DECIDE:
            raise ValueError('A trained cycle starts at the first assessment offer or later')
        role = (phase - study.DECIDE) % 3
        assessment = self.assess(offer)
        controller, arm = self.controller, self.arm
        role_phase = (study.DECIDE, study.MEASURE, study.REEVALUATE)[role]
        fit = (self.early[arm], self.late[arm], self.terminal[learned.evidence(arm)])[role]
        risk = assessment if router is None else router
        action = learned.decide(role_phase, offer, booked, eligible, controller, self.monitor, fit, arm, override=risk)
        if role == 0:
            funded, payment, quote = motor_offer(life, state, offer, phase, action)
            risk = assessment if motor is None else motor
            command = learned.command(quote, offer, self.monitor, self.motors, arm, override=risk) if pulse is None else pulse
            after, trace = enact_motor(life, controller, state, phase, funded, payment, command, eligible)
            np.testing.assert_array_equal(trace['routed'][eligible], quote['motor_lane'][eligible])
        else:
            after, trace = controller.step(life, state, phase, action)
        return Round(phase, state, offer, assessment, after, trace)

    def rollout(self, life, state, initial, booked, eligible, phases):
        previous = None
        history = []
        for phase in phases:
            if previous is not None:
                if phase != previous.phase + 1:
                    raise ValueError('Continuing the carrier requires every intervening round')
                ready, quote = learned.inspect_next(life, previous.after, previous.payment, previous.offer, phase)
            else:
                ready, quote = state, initial
            previous = self.step(life, ready, quote, phase, booked, eligible)
            history.append(previous)
        if history:
            study.signed.continuation.balance_check(state, history[-1].after, [r.payment for r in history])
        return history
