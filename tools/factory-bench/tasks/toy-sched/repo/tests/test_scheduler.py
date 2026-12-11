import unittest

from sched import NoCapacity, Scheduler


class SchedulerTest(unittest.TestCase):
    def test_single_booking(self):
        s = Scheduler({"A": (1, 0, 10)})
        self.assertEqual(s.book("A", 0, 5), [1])
        self.assertEqual(s.status(1), "active")

    def test_adjacent_bookings_fit(self):
        s = Scheduler({"A": (1, 0, 10)})
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 5, 9), [2])

    def test_overlap_raises_no_capacity(self):
        s = Scheduler({"A": (1, 0, 10)})
        s.book("A", 0, 5)
        with self.assertRaises(NoCapacity) as cm:
            s.book("A", 3, 6)
        self.assertEqual((cm.exception.room, cm.exception.at), ("A", 3))

    def test_buffer_extends_occupation(self):
        s = Scheduler({"A": (1, 1, 10)})
        s.book("A", 0, 5)
        with self.assertRaises(NoCapacity):
            s.book("A", 5, 8)
        self.assertEqual(s.book("A", 6, 8), [2])

    def test_wait_then_cancel_promotes(self):
        s = Scheduler({"A": (1, 0, 10)})
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 0, 5, wait=True), [2])
        self.assertEqual(s.waiting(), [2])
        s.cancel(1)
        self.assertEqual(s.status(2), "active")
        self.assertIn(("promoted", 2), s.events())

    def test_occupancy_counts_active_only(self):
        s = Scheduler({"A": (1, 0, 10)})
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.occupancy("A", 4), 1)

    def test_series_with_skip(self):
        s = Scheduler({"A": (1, 0, 10)})
        self.assertEqual(s.book("A", 0, 2, every=3, count=3, skip=[3]), [1, 2])

    def test_key_replay_returns_same_ids(self):
        s = Scheduler({"A": (1, 0, 10)})
        first = s.book("A", 0, 5, key="k")
        self.assertEqual(s.book("A", 0, 5, key="k"), first)

    def test_key_with_other_request_raises(self):
        s = Scheduler({"A": (1, 0, 10)})
        s.book("A", 0, 5, key="k")
        with self.assertRaises(ValueError):
            s.book("A", 0, 6, key="k")

    def test_price_of_single_booking(self):
        s = Scheduler({"A": (1, 0, 10)})
        s.book("A", 0, 5)
        self.assertEqual(s.price(1), 50)

    def test_equal_start_and_end_is_rejected(self):
        s = Scheduler({"A": (1, 0, 10)})
        with self.assertRaises(ValueError):
            s.book("A", 5, 5)
