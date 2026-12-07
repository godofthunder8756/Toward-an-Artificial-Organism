"""Apply the same maintenance and repair policies at every funded offer."""

import numpy as np

from live_paid_assessment_loop import AssessmentLoop, Round, enact_motor, learned, motor_offer, study


def tagged(monitor, offer):
    return learned.addressed.estimate(offer, monitor, 'TAGGED')


def allocator_features(offer, assessment, phase, arm):
    relative = np.column_stack((offer['port'], 1 - offer['port']))
    rows = np.arange(len(relative))[:, None]
    discrepancy = np.abs(offer['corrected'] - offer['earlier'])[rows, relative]
    history = (offer['last_switch'], offer['last_probe'], (offer['balance'] > 1))
    if arm == 'DIRECT':
        raw = learned.addressed.magnitude(offer)
        direction = np.where(offer['witness'] < 0, 0, 1)
        signed_source = np.where(relative == direction[:, None], 1., -1.)
        strength = learned.addressed.address_features(offer)
        base = study.features(raw, 'DIRECT', None)
        return np.column_stack((base, *history, strength, signed_source * discrepancy * np.abs(offer['witness'])[:, None]))

    base = study.features(offer, 'ASSESS', assessment)
    ordered = assessment[rows, relative]
    gain = ordered[:, :, 0] - ordered[:, :, 1]
    inputs = np.column_stack((base, *history, gain * discrepancy, gain * (offer['balance'] > 1)[:, None]))
    if arm == 'CLOCK':
        # This rival can fit a different linear decision rule in each supplied role.
        role = (phase - study.DECIDE) % 3
        roles = np.broadcast_to(np.eye(3)[role], (len(relative), 3))
        return np.column_stack((inputs, roles, inputs * roles[:, 1:2], inputs * roles[:, 2:3]))
    return inputs


class StationaryAssessment(AssessmentLoop):
    def __init__(self, controller, monitor, allocator, repair_model, arm):
        self.controller = controller
        self.monitor = monitor
        self.allocator = allocator
        self.repair_model = repair_model
        self.arm = arm

    def assess(self, offer):
        return tagged(self.monitor, offer)

    def step(self, life, state, offer, phase, booked, eligible, *, router=None, cue=None, motor=None, pulse=None):
        assessment = self.assess(offer)
        supplied = assessment if router is None else router
        sensed = offer if cue is None else cue
        x = allocator_features(sensed, supplied, phase, self.arm)
        inherited = self.controller.inherited(offer, booked, phase)
        selected = study.joint.best(study.predict(x, self.allocator), offer, booked)
        action = np.where(eligible, selected, inherited)
        funded, payment, quote = motor_offer(life, state, offer, phase, action)
        if pulse is None:
            received = assessment if motor is None else motor
            features = learned.motor.features(quote, 'TAGGED', received, offer)
            pulse = learned.motor.pulse_choice(study.predict(features, self.repair_model))
        after, trace = enact_motor(life, self.controller, state, phase, funded, payment, pulse, eligible)
        np.testing.assert_array_equal(trace['routed'][eligible], quote['motor_lane'][eligible])
        return Round(phase, state, offer, assessment, after, trace)
