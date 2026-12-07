"""A learned estimate of sensing value contributes to an affordable renewal."""

import numpy as np

from live_paid_assessment_loop import Round, enact_motor, learned, motor_offer, study
from live_stationary_paid_assessment import StationaryAssessment, allocator_features


RENEWAL_SCORE = study.joint.RENEW - 1


class RouteConditionedProbe(StationaryAssessment):
    def __init__(self, base, information_model, mean_information, scale):
        super().__init__(base.controller, base.monitor, base.allocator, base.repair_model, 'DIRECT')
        self.information_model = information_model
        self.mean_information = mean_information
        self.scale = scale

    def choose(self, offer, assessment, phase, booked, eligible, *, cue=None):
        sensor = offer if cue is None else cue
        features = allocator_features(sensor, assessment, phase, self.arm)
        scores = study.predict(features, self.allocator)
        after_switch = np.asarray(offer['last_switch'], dtype=bool)
        if after_switch.any():
            information = (self.mean_information if self.information_model is None
                           else study.predict(features, self.information_model)[:, 0])
            scores[:, RENEWAL_SCORE] += self.scale * np.where(after_switch, information, 0.)
        selected = study.joint.best(scores, offer, booked)
        return np.where(eligible, selected, self.controller.inherited(offer, booked, phase))

    def step(self, life, state, offer, phase, booked, eligible, *, router=None, cue=None, motor=None, pulse=None):
        assessment = self.assess(offer)
        supplied = assessment if router is None else router
        action = self.choose(offer, supplied, phase, booked, eligible, cue=cue)
        funded, payment, quote = motor_offer(life, state, offer, phase, action)
        if pulse is None:
            received = assessment if motor is None else motor
            features = learned.motor.features(quote, 'TAGGED', received, offer)
            pulse = learned.motor.pulse_choice(study.predict(features, self.repair_model))
        after, trace = enact_motor(life, self.controller, state, phase, funded, payment, pulse, eligible)
        np.testing.assert_array_equal(trace['routed'][eligible], quote['motor_lane'][eligible])
        return Round(phase, state, offer, assessment, after, trace)


def crossed_balance(loop, frame, balance, booked, eligible):
    quote = frame.offer | {'balance': balance}
    return loop.foundation.choose(quote, frame.assessment, frame.phase, booked, eligible)
