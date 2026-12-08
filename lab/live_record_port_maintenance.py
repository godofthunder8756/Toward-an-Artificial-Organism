"""Choose paid record work using the current physical port and stored source."""

import numpy as np

from live_paid_assessment_loop import learned, study
from live_route_conditioned_probe import RouteConditionedProbe


class RecordPortMaintenance(RouteConditionedProbe):
    def __init__(self, base, information_model, scale, rule):
        super().__init__(base, information_model, 0., scale)
        self.rule = rule

    def choose(self, offer, assessment, phase, booked, eligible, *, cue=None):
        fallback = super().choose(offer, assessment, phase, booked, eligible, cue=cue)
        if self.rule == 'POOLED':
            return fallback
        received = offer if cue is None else cue
        presence, _ = study.evaluator.support(learned.addressed.magnitude(received))
        return prefer_record_work(fallback, offer, received, presence, booked, eligible, self.rule)


def prefer_record_work(fallback, offer, received, presence, booked, eligible, rule):
    renew, protect = study.joint.RENEW, study.joint.PROTECT
    supported = (presence > .95) & (offer['elapsed'] <= 4)
    paid = eligible & booked & (offer['balance'] > 0)
    if rule == 'ADDRESS':
        probe = (received['witness'] > 0.) != offer['port'].astype(bool)
    elif rule == 'HISTORY':
        probe = offer['last_switch']
    elif rule == 'RENEW':
        probe = np.ones_like(paid)
    else:
        raise ValueError(f'Unknown record policy {rule}')
    return np.where(supported & paid & (fallback == protect) & probe, renew, fallback)
