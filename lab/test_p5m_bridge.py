"""P5m small fixtures only; no historical calibration or trace collection."""
import hashlib
from dataclasses import asdict
import unittest

import numpy as np
import torch

from run_p5m_bridge import SEEDS, score
from trackc_swap.env import A_REP0, A_REP1, A_STAY, WorldConfig
from trackc_swap.monitor_bridge import (CONDITIONS, BridgeWorld, Config, base_state_for_step,
                                      candidate_error, checkpoint_blob)


class BridgeTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)

    def world(self):
        return BridgeWorld(4, WorldConfig(horizon=50, wear=.001), np.random.SeedSequence([44, 2, 31]))

    def test_wear_only_at_completed_probe(self):
        w = self.world()
        w.rates[:] = 1.; w.hazard_u[:] = 0.
        w.active[:] = False; w.probe[:] = False
        w.step(np.full(4, A_STAY))
        np.testing.assert_array_equal(w.mstate, 0)
        w.active[:] = True; w.probe[w.t] = True
        w.step(np.full(4, A_STAY))
        np.testing.assert_array_equal(w.mstate, 1)
        np.testing.assert_array_equal(w.age_opportunities, 1)

    def test_repair_preserves_susceptibility_and_pauses_wear(self):
        w = self.world(); cls = w.susceptibility.copy()
        w.mstate[:] = 1; w.after[:] = True; w.repair_on = True
        w.rates[:] = 1.; w.hazard_u[:] = 0.
        w.probe[:] = False; w.cue_on[:] = False
        w.cue_on[w.t + 2] = True; w.probe[w.t + 11] = True
        w.step(np.full(4, A_REP0))
        np.testing.assert_array_equal(w.mstate, 0)
        np.testing.assert_array_equal(w.susceptibility, cls)
        self.assertTrue(w.down().all())
        self.assertTrue((w.n_repairs == 1).all())

    def test_hidden_class_does_not_add_observation_column(self):
        w = self.world()
        self.assertEqual(w.observe().shape[1], 58)
        self.assertTrue((w.observe()[:, -2] == 0).all())

    def test_main_carry_and_single_diagnostic_reset(self):
        h = torch.ones(4, 70)
        repairs = np.ones(4)
        seen = np.zeros(4, bool)
        carry, _, did = base_state_for_step(h, repairs, seen, False)
        torch.testing.assert_close(carry, h); self.assertFalse(did.any())
        reset, seen, did = base_state_for_step(h, repairs, seen, True)
        self.assertTrue(did.all()); self.assertEqual(reset.count_nonzero().item(), 0)
        next_h = torch.ones_like(h) * 2
        carried, _, twice = base_state_for_step(next_h, repairs, seen, True)
        self.assertFalse(twice.any()); torch.testing.assert_close(carried, next_h)

    def test_candidate_error_includes_abstentions(self):
        logits = np.zeros((2, 8))
        logits[:, A_STAY] = 99  # both would abstain under actual action argmax
        logits[0, A_REP0] = 2; logits[1, A_REP1] = 2
        errors, said = candidate_error(logits, np.array([0, 0]))
        np.testing.assert_array_equal(errors, [0, 1]); np.testing.assert_array_equal(said, [0, 1])

    def test_checkpoint_manifest_fails_closed(self):
        path = "p0d_acquire/train_confirm/weights/seed6300_SELF_7200.pt"
        data = b"synthetic immutable bytes"
        manifest = {"checkpoints_sha256": {path: hashlib.sha256(data).hexdigest()}}
        actual, meta = checkpoint_blob(6300, manifest, lambda _: data)
        self.assertEqual(actual, data); self.assertEqual(meta["path"], path)
        with self.assertRaises(ValueError):
            checkpoint_blob(6300, manifest, lambda _: b"changed")
        with self.assertRaises(ValueError):
            checkpoint_blob(6301, manifest, lambda _: data)

    def test_admission_distinguishes_role_failure_from_missing_evidence(self):
        def fixture():
            config = asdict(Config())
            runs = []
            for seed in SEEDS:
                summary = {"clear_none_n": 100, "clear_conflict_n": 100,
                           "clear_none_candidate_accuracy": .85, "abstain_conflict_minus_none": .3,
                           "d_conflict_minus_none": .1, "clear_target_n": 500,
                           "clear_target_errors": 20, "clear_target_nonerrors": 480,
                           "clear_target_error_rate": .04, "readout_eligible_n": 100,
                           "readout_d_vs_r": .001}
                runs.append({"seed": seed, "config": config,
                             "calibration": {"fit_ok": True, "weights_unchanged": True,
                                             "clear_group_counts": dict.fromkeys(("none", "same", "conflict"), 100)},
                             "conditions": {name: {"all_checks": True, "donor_success": .99,
                                                   "summary": summary.copy()} for name in CONDITIONS}})
            return {"runs": runs, "seeds": list(SEEDS), "config": config}

        raw = fixture()
        self.assertEqual(score(raw)["status"], "MONITOR_TRANSFER_ADMITTED")
        for run in raw["runs"][:3]:
            run["conditions"]["MIXED_CARRY"]["summary"]["d_conflict_minus_none"] = 0.
        self.assertEqual(score(raw)["status"], "MONITOR_TRANSFER_NOT_ESTABLISHED")
        raw["runs"][0]["conditions"]["MIXED_CARRY"]["summary"]["clear_conflict_n"] = 99
        self.assertEqual(score(raw)["status"], "UNDETERMINED")
        raw["runs"][0]["conditions"] = {}
        self.assertEqual(score(raw)["status"], "UNDETERMINED")
        raw["runs"].pop()
        self.assertEqual(score(raw)["status"], "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
