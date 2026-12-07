"""Let the world policy use the same reliability assessment as upkeep and repair."""

from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import patch

import numpy as np

from live_paid_assessment_loop import AssessmentLoop, learned, study


WEIGHTS = study.reliance.WEIGHTS


def characteristics(offer, assessment, arm):
    raw = learned.addressed.magnitude(offer)
    primary = study.features(raw, 'SIGNED', None)
    direct = np.column_stack((primary, study.evaluator.additions(raw, 'DIRECT'),
                              learned.addressed.address_features(offer)))
    if arm == 'DIRECT':
        return direct
    first, earlier = assessment[:, :, 0], assessment[:, :, 1]
    return np.column_stack((direct, first, earlier, study.evaluator.reliance(assessment),
                            (first - earlier) * np.abs(offer['corrected'] - offer['earlier'])))


def blend(gains):
    values = np.column_stack((np.zeros(len(gains)), gains))
    return WEIGHTS[np.where(np.abs(values) > 1e-6, values, 0.).argmax(1)]


@contextmanager
def world_read(earlier, weights, eligible):
    mapping = study.signed.world.base.evidence.mapping
    ordinary = mapping.execute
    captured = {}

    def execute(trial, state, data, risk, model):
        current = data['content']
        use = np.where(eligible[:, None], weights, 0.)
        mixed = (1. - use) * current + use * earlier
        captured.update(world_input=mixed, world_weight=use)
        return ordinary(trial, state, data | {'content': mixed}, risk, model)

    with patch.object(mapping, 'execute', execute):
        yield captured
    if not captured:
        raise ValueError('The world policy did not receive the learned reading')


class SharedWorldReliance(AssessmentLoop):
    def __init__(self, foundation, model, arm):
        self.foundation = foundation
        self.controller = foundation.controller
        self.monitor = foundation.monitor
        self.fit = model
        self.arm = arm

    def assess(self, offer):
        return self.foundation.assess(offer)

    def step(self, life, state, offer, phase, booked, eligible, *, world=None, world_cue=None, override_weights=None, **internal):
        if override_weights is not None:
            weights = override_weights
        elif self.arm == 'FIXED':
            weights = np.zeros_like(offer['earlier'])
        else:
            risk = self.assess(offer) if world is None else world
            viewed = offer if world_cue is None else world_cue
            weights = blend(study.predict(characteristics(viewed, risk, self.arm), self.fit))
        with world_read(offer['earlier'], weights, eligible) as trace:
            frame = self.foundation.step(life, state, offer, phase, booked, eligible, **internal)
        return replace(frame, payment=frame.payment | trace)
