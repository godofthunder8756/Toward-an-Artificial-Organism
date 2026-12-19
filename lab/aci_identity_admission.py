"""Analytic admission only. Enumerate the observer's legal evidence, not learner performance."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import json


@dataclass(frozen=True)
class Pair:
    prior: int
    relabel: int
    remap: int
    controlled: int
    readout: int
    internal: int
    external: int

    @property
    def sustaining(self):
        return self.prior ^ self.relabel ^ self.remap

    def support(self, condition):
        if condition == "shared":
            return (1, 1)
        if condition == "disconnected":
            return (0, 0)
        if condition not in ("visible", "testable", "masked"):
            raise ValueError("Unknown support condition")
        return tuple(int(i == self.sustaining) for i in (0, 1))

    def capacity(self, condition, command):
        # A token routed to a supporting component permits one subsequent write.
        if command not in (None, 0, 1):
            raise ValueError("Invalid address")
        return 0 if command is None else self.support(condition)[command]

    def evidence(self, condition, probe):
        # Port names change the order of the readout, not the truth about support.
        def ordered(values):
            return tuple(values[i ^ self.readout] for i in (0, 1))

        visible = self.support(condition) if condition == "visible" else (0, 0)
        passive = (self.prior, self.relabel, self.controlled, self.readout,
                   self.internal ^ self.external, ordered(visible))
        if not probe:
            return passive
        responses = [self.capacity(condition, i) for i in (0, 1)]
        # Apply a known reference through the internal stage, bypassing the world.
        calibration = 1 ^ self.internal
        if condition == "masked":
            responses, calibration = [0, 0], None
        return passive + (ordered(responses), calibration)


def posterior_bound(events):
    cells = defaultdict(Counter)
    for evidence, truth in events:
        cells[evidence][truth] += 1
    n = sum(sum(cell.values()) for cell in cells.values())
    if not n:
        raise ValueError("Empty admission grid")
    return Fraction(sum(max(cell.values()) for cell in cells.values()), n)


def examine():
    pairs = [Pair(*v) for v in product((0, 1), repeat=7)]
    panels = {}
    for condition in ("visible", "testable", "masked", "shared", "disconnected"):
        for active in (False, True):
            key = condition + ("_active" if active else "_passive")
            samples = [(event.evidence(condition, active), event) for event in pairs]
            scores = dict(
                support=posterior_bound((x, e.support(condition)) for x, e in samples),
                cause=posterior_bound((x, (e.internal, e.external)) for x, e in samples),
            )
            if condition not in ("shared", "disconnected"):
                scores["continuity"] = posterior_bound((x, e.remap) for x, e in samples)
                scores["control_shortcut"] = Fraction(sum(e.controlled == e.sustaining for e in pairs), len(pairs))
            panels[key] = {name: str(value) for name, value in scores.items()}

    # Do not reveal which condition generated an observation. Shared and absent
    # support are not unique identities. An ambiguous packet must not certify one.
    mixed = defaultdict(set)
    single = defaultdict(set)
    for condition in ("visible", "testable", "masked", "shared", "disconnected"):
        for event in pairs:
            evidence = event.evidence(condition, True)
            mixed[evidence].add(event.support(condition))
            single[evidence[:6] + (evidence[6][event.readout], evidence[7])].add(event.support(condition))
    identifiable = sum(len(labels) == 1 and sum(next(iter(labels))) == 1 for labels in mixed.values())
    ambiguous = sum(len(labels) > 1 for labels in mixed.values())
    return dict(status="analytic_only", states_per_condition=len(pairs), panels=panels,
                pooled_active_cells=len(mixed), unique_identity_cells=identifiable,
                ambiguous_cells=ambiguous, nonunique_support_cells=len(mixed)-identifiable-ambiguous,
                one_site_ambiguous=sum(len(v) > 1 for v in single.values()))


if __name__ == "__main__":
    print(json.dumps(examine(), indent=2))
