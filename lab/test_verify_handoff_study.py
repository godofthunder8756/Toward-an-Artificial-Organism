import unittest
from hashlib import sha256

from tools.verify_handoff_study import matches_line_endings


class HandoffReplaySourceTests(unittest.TestCase):
    def test_clone_line_endings_can_reproduce_the_frozen_hash(self):
        lf = b'train\nscore\n'
        crlf = b'train\r\nscore\r\n'
        self.assertTrue(matches_line_endings(lf, lf, sha256(crlf).hexdigest()))
        self.assertTrue(matches_line_endings(crlf, lf, sha256(lf).hexdigest()))

    def test_content_changes_and_unrelated_hashes_fail(self):
        frozen = b'train\nscore\n'
        expected = sha256(frozen).hexdigest()
        self.assertFalse(matches_line_endings(b'train\r\nskip\r\n', frozen, expected))
        self.assertFalse(matches_line_endings(frozen, frozen, sha256(b'unrelated').hexdigest()))


if __name__ == '__main__':
    unittest.main()
