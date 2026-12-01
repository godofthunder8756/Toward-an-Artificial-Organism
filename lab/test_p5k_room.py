"""Small exact fixtures only; the real 6+2 certificate waits for design commit."""
from fractions import Fraction as F
import copy
import importlib.util
from pathlib import Path
import unittest

from trackc_swap.rate_room import (K, RATES, age, certificate, conflict, initial,
                                  likelihood, mass, observe_age, repair, verdict,
                                  nodes_after, target_numerator, DYADIC_SCALE)


class RoomTests(unittest.TestCase):
    def test_transition(self):
        before = initial()
        after = age(before)
        self.assertEqual(mass(after), 1)
        for c in range(2):
            self.assertEqual(after[c][0], F(1, 2) * (1 - RATES[c]))
            self.assertEqual(after[c][1], F(1, 2) * RATES[c])
        absorbed = ((F(0),) * K + (F(1, 3),), (F(0),) * K + (F(2, 3),))
        self.assertEqual(age(absorbed), absorbed)

    def test_repair_preserves_class_mass(self):
        joint = observe_age(observe_age(initial(), 0), 1)
        reset = repair(joint)
        for c in range(2):
            self.assertEqual(reset[c][0], sum(joint[c]))
            self.assertEqual(sum(reset[c][1:]), 0)
        self.assertEqual(mass(reset), mass(joint))

    def test_observation_mass_and_conflict_endpoints(self):
        for w in range(K + 1):
            self.assertEqual(sum(likelihood(o, w) for o in range(3)), 1)
        self.assertEqual(sum(mass(observe_age(initial(), o)) for o in range(3)), 1)
        self.assertEqual(conflict(0), 1 - F(249, 250) ** 8)
        self.assertEqual(conflict(K), 1 - F(4, 5) ** 8)

    def test_equal_rate_small_fixture(self):
        null = certificate(pre=2, post=1, rates=(F(1, 50), F(1, 50)))
        self.assertEqual(F(null["intervals"]["room"]["lower"]), 0)
        self.assertEqual(F(null["intervals"]["room"]["upper"]), 0)
        self.assertTrue(all(null["checks"].values()))
        alternative = certificate(pre=2, post=1)
        self.assertTrue(alternative["strictly_positive_exact"])
        self.assertTrue(all(alternative["checks"].values()))
        broken = dict(alternative, checks={"deliberately_false": False})
        self.assertEqual(verdict(broken, null), "UNRESOLVED")

    def test_enclosure_contains_independent_small_exact_sum(self):
        rows = []
        grouped = {}
        for prefix, joint in nodes_after(2, initial(), RATES):
            for suffix, state in nodes_after(1, repair(joint), RATES):
                p, num = mass(state), target_numerator(state)
                rows.append((suffix, p, num / p))
                old_mass, old_num = grouped.get(suffix, (F(0), F(0)))
                grouped[suffix] = (old_mass + p, old_num + num)
        exact = sum((p * (q - grouped[s][1] / grouped[s][0]) ** 2 for s, p, q in rows), F(0))
        cert = certificate(pre=2, post=1)
        interval = cert["intervals"]["room"]
        self.assertLessEqual(F(interval["lower"]), exact)
        self.assertLessEqual(exact, F(interval["upper"]))
        self.assertLessEqual(F(interval["width"]), F(27, DYADIC_SCALE))

    def test_proper_loss_identity(self):
        p, qa, qb = F(1, 3), F(1, 5), F(4, 5)
        rival = p * qa + (1 - p) * qb
        loss = lambda true, pred: true * (1 - pred) ** 2 + (1 - true) * pred ** 2
        full = p * loss(qa, qa) + (1 - p) * loss(qb, qb)
        coarse = p * loss(qa, rival) + (1 - p) * loss(qb, rival)
        squared = p * (qa - rival) ** 2 + (1 - p) * (qb - rival) ** 2
        self.assertEqual(coarse - full, squared)

    def test_rigorous_threshold_decisions(self):
        null = certificate(pre=0, post=0, rates=(F(1, 50), F(1, 50)))
        alt = copy.deepcopy(null)
        interval = alt["intervals"]["room"]
        interval.update(lower="1/10000", upper="1/9999")
        self.assertEqual(verdict(alt, null), "EXACT_PREDICTIVE_ROOM")
        interval.update(lower="0", upper="1/10001")
        self.assertEqual(verdict(alt, null), "NO_PRACTICAL_ROOM_THIS_SCHEDULE")
        interval.update(lower="0", upper="1/10000")
        self.assertEqual(verdict(alt, null), "UNRESOLVED")

    def test_matches_selected_p5d_laws(self):
        spec = importlib.util.spec_from_file_location("p5k_test_p5d", Path(__file__).parent / "p5d_loop/analytic/model.py")
        p5d = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(p5d)
        for c, rate in enumerate(RATES):
            world = p5d.World(float(rate), .004, .2, 1, .8, .02, 1, K)
            for w in range(K + 1):
                self.assertAlmostEqual(float(conflict(w)), world.pc[w], places=14)
                for o in range(3):
                    self.assertAlmostEqual(float(likelihood(o, w)), world.lik[o][w], places=14)
                basis = tuple(tuple(F(int(cc == c and ww == w)) for ww in range(K + 1))
                              for cc in range(2))
                for ww, probability in enumerate(age(basis)[c]):
                    self.assertAlmostEqual(float(probability), world.T[w, ww], places=14)


if __name__ == "__main__":
    unittest.main()
