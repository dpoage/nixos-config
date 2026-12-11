import unittest

from sched.spans import covers, overlaps


class SpansTest(unittest.TestCase):
    def test_covers_is_half_open(self):
        self.assertEqual((covers(0, 5, 0), covers(0, 5, 4), covers(0, 5, 5)), (True, True, False))

    def test_adjacent_spans_share_nothing(self):
        self.assertFalse(overlaps(0, 5, 5, 9))

    def test_one_shared_instant_overlaps(self):
        self.assertTrue(overlaps(0, 5, 4, 9))
