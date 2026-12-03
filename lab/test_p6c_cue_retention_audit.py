import unittest

from run_p6c_cue_retention_audit import TAPS, analyze


class CueAuditTests(unittest.TestCase):
    def test_losses_at_recurrence_and_wear_are_distinct(self):
        recurrence = dict(zip(TAPS, [(1., v) for v in (.91, .69, .68, .67, .66)]))
        self.assertEqual(analyze(recurrence, (1., .52)), {"arrival": True, "recurrence_loss": True,
                                                        "wear_loss": False, "unused_late": False})
        wear = dict(zip(TAPS, [(1., v) for v in (.97, .91, .87, .71, .68)]))
        self.assertEqual(analyze(wear, (1., .52)), {"arrival": True, "recurrence_loss": False,
                                                  "wear_loss": True, "unused_late": False})
        unused = dict(zip(TAPS, [(1., .95)] * len(TAPS)))
        self.assertTrue(analyze(unused, (1., .52))["unused_late"])
