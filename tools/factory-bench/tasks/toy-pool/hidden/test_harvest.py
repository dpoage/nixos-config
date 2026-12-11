import unittest

from pool import NoCapacity, Pool

TREE = {"root": None, "a": "root", "b": "root", "a1": "a", "a2": "a"}
QUOTAS = {"root": 10, "a": 6, "b": 6, "a1": 4, "a2": 4}


def make():
    return Pool(dict(TREE), dict(QUOTAS))


class Quota(unittest.TestCase):
    def test_lowering_parent_below_child_usage_raises(self):
        p = make()
        p.reserve("a1", 3, 3, 7)
        with self.assertRaises(ValueError):
            p.set_quota("root", 2)
        self.assertEqual(p.events(), [("active", 1)])
        self.assertEqual(p.usage("root", 3), 3)

    def test_excess_at_a_far_instant_raises(self):
        p = make()
        p.reserve("a1", 4, 20000, 20005)
        with self.assertRaises(ValueError):
            p.set_quota("a1", 3)
        self.assertEqual(p.events(), [("active", 1)])

    def test_eviction_stops_once_usage_is_within_quota(self):
        p = make()
        p.reserve("a1", 4, 5, 10)
        p.reserve("b", 6, 0, 5)
        p.set_quota("root", 5, evict=True)
        self.assertEqual([p.status(i) for i in (1, 2)], ["active", "evicted"])

    def test_eviction_continues_while_excess_remains(self):
        p = make()
        p.reserve("a1", 4, 5, 10)
        p.reserve("b", 6, 0, 5)
        p.set_quota("root", 3, evict=True)
        self.assertEqual([p.status(i) for i in (1, 2)], ["evicted", "evicted"])


class Preempt(unittest.TestCase):
    def test_pass_stops_once_request_fits(self):
        p = make()
        p.reserve("a1", 2, 0, 5, priority=0)
        p.reserve("a2", 2, 0, 5, priority=1)
        p.reserve("a1", 3, 0, 5, priority=5, preempt=True)
        self.assertEqual([p.status(i) for i in (1, 2, 3)], ["preempted", "active", "active"])

    def test_failed_preemption_keeps_waiting_victim_usage(self):
        p = make()
        p.reserve("a1", 4, 0, 5, wait=True)
        with self.assertRaises(NoCapacity):
            p.reserve("a1", 5, 0, 5, priority=1, preempt=True)
        self.assertEqual(p.status(1), "active")
        self.assertEqual(p.usage("a1", 0), 4)
        self.assertEqual(p.events(), [("active", 1)])

    def test_no_capacity_reports_violation_before_trial_displacement(self):
        p = make()
        p.reserve("a1", 4, 0, 5)
        p.reserve("b", 6, 0, 5, priority=9)
        with self.assertRaises(NoCapacity) as c:
            p.reserve("a1", 5, 0, 5, priority=5, preempt=True)
        self.assertEqual((c.exception.node, c.exception.at), ("a1", 0))
        self.assertEqual(p.status(1), "active")
        self.assertEqual(p.events(), [("active", 1), ("active", 2)])
