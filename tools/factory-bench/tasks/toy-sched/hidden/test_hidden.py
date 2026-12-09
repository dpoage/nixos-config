import pathlib
import unittest

from sched import NoCapacity, Scheduler


def one(cap=1, buf=0, rate=10):
    return Scheduler({"A": (cap, buf, rate)})


def rated(rate, cap=100, buf=0):
    return Scheduler({"A": (cap, buf, rate)})


def rejects(self, exc, fn, word=None):
    with self.assertRaises(exc) as cm:
        fn()
    if word is not None:
        self.assertIn(word, str(cm.exception))
    return cm.exception


def snap(s, rooms=("A",)):
    events = s.events()
    ids = sorted({e[1] for e in events if e[0] in ("active", "waiting")})
    return (
        events,
        s.waiting(),
        [(i, s.status(i)) for i in ids],
        [s.occupancy(r, t) for r in rooms for t in range(-3, 25)],
    )


def cover(starts, length):
    return {s + j for s in starts for j in range(length)}


def gen(cls, prefix, fn, values):
    for i, v in enumerate(values):
        setattr(cls, f"test_{prefix}_{i:02d}", lambda self, v=v: fn(self, v))


def bad(self, word, **kw):
    args = {"start": 0, "end": 5}
    args.update(kw)
    rejects(self, ValueError, lambda: one().book("A", **args), word)


def series(**kw):
    args = {"start": 0, "end": 1, "every": 3, "count": 3}
    args.update(kw)
    return one().book("A", **args)


# ---------------------------------------------------------------- property 1


class Setup(unittest.TestCase):
    def test_empty_rooms(self):
        rejects(self, ValueError, lambda: Scheduler({}))

    def test_two_rooms_are_independent(self):
        s = Scheduler({"A": (1, 0, 1), "B": (2, 3, 4)})
        self.assertEqual(s.book("B", 0, 1), [1])
        self.assertEqual(s.occupancy("A", 0), 0)


gen(Setup, "rooms_type", lambda self, v: rejects(self, ValueError, lambda: Scheduler(v)),
    [None, [], (), "A", 5, [("A", (1, 0, 0))], ("A", (1, 0, 0))])
gen(Setup, "room_name", lambda self, k: rejects(self, ValueError, lambda: Scheduler({k: (1, 0, 0)})),
    [1, None, "", ("A",), b"A", 2.5])
gen(Setup, "value_type", lambda self, v: rejects(self, ValueError, lambda: Scheduler({"Room7": v}), "Room7"),
    [None, (), (1, 0), (1, 0, 0, 0), [1, 0, 0], "100", (1, 0, "0"), (1.0, 0, 0),
     (True, 0, 0), (1, None, 0), (1, 0, 2.0), (1, 0, False)])
gen(Setup, "capacity_low", lambda self, c: rejects(self, ValueError, lambda: Scheduler({"Room7": (c, 0, 0)}), "Room7"),
    [0, -1, -10 ** 18])
gen(Setup, "buffer_low", lambda self, b: rejects(self, ValueError, lambda: Scheduler({"Room7": (1, b, 0)}), "Room7"),
    [-1, -10 ** 18])
gen(Setup, "rate_low", lambda self, r: rejects(self, ValueError, lambda: Scheduler({"Room7": (1, 0, r)}), "Room7"),
    [-1, -5])
gen(Setup, "valid_spec", lambda self, spec: self.assertEqual(Scheduler({"A": spec}).occupancy("A", 0), 0),
    [(1, 0, 0), (10 ** 18, 0, 0), (1, 10 ** 18, 10 ** 18), (1, 0, 10 ** 18)])


# ---------------------------------------------------------------- property 2


def unknown_room(self, kw):
    args = {"start": 0, "end": 1}
    args.update(kw)
    rejects(self, KeyError, lambda: one().book("Z", **args))


def claimed_then(self, p):
    kw, word = p
    s = one()
    s.book("A", 0, 5, key="k")
    args = {"start": 0, "end": 5, "key": "k"}
    args.update(kw)
    rejects(self, ValueError, lambda: s.book("A", **args), word)


def ordered(self, p):
    a, b = p
    e = rejects(self, ValueError, lambda: one().book("A", a, b))
    self.assertIn("start", str(e))
    self.assertIn("end", str(e))


class Arguments(unittest.TestCase):
    def test_unknown_room_with_valid_args(self):
        rejects(self, KeyError, lambda: one().book("Z", 0, 5))

    def test_unknown_room_checked_before_key(self):
        s = one()
        s.book("A", 0, 5, key="k")
        rejects(self, KeyError, lambda: s.book("Z", 0, 5, key="k"))

    def test_full_room_valid_args_is_no_capacity_not_value_error(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, NoCapacity, lambda: s.book("A", 3, 4))

    def test_bad_args_on_full_room_is_value_error(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, ValueError, lambda: s.book("A", 3, 3))

    def test_skip_with_no_every_on_full_room_is_value_error(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, ValueError, lambda: s.book("A", 6, 7, skip=[0]), "skip")

    def test_ordinary_positional_start_end(self):
        self.assertEqual(one().book("A", 0, 1), [1])


gen(Arguments, "unknown_room", unknown_room, [
    {}, {"start": 5, "end": 5}, {"start": "x"}, {"end": None}, {"priority": 10},
    {"wait": 1}, {"preempt": 1}, {"key": ""}, {"every": 0}, {"count": 501},
    {"until": 1.5}, {"skip": 5}])
gen(Arguments, "start_type", lambda self, v: bad(self, "start", start=v),
    [None, 1.0, "0", True, False, [0], 0.0])
gen(Arguments, "end_type", lambda self, v: bad(self, "end", end=v),
    [None, 5.0, "5", True, [5]])
gen(Arguments, "start_not_before_end", ordered,
    [(5, 5), (6, 5), (0, 0), (-1, -1), (3, 2), (10 ** 18, 10 ** 18)])
gen(Arguments, "range_ok", lambda self, p: self.assertEqual(one().book("A", *p), [1]),
    [(-1, 0), (0, 1), (-10 ** 18, 10 ** 18)])
gen(Arguments, "priority_type", lambda self, v: bad(self, "priority", priority=v),
    [-1, 10, 1.0, True, "3", None, 2.5, 100])
gen(Arguments, "priority_ok", lambda self, p: self.assertEqual(one().book("A", 0, 5, priority=p), [1]),
    [0, 9])
gen(Arguments, "wait_type", lambda self, v: bad(self, "wait", wait=v),
    [0, 1, None, "True", 1.0, ""])
gen(Arguments, "preempt_type", lambda self, v: bad(self, "preempt", preempt=v),
    [0, 1, None, "False", 0.0])
gen(Arguments, "wait_bool_ok", lambda self, v: self.assertEqual(one().book("A", 0, 5, wait=v), [1]),
    [True, False])
gen(Arguments, "preempt_bool_ok", lambda self, v: self.assertEqual(one().book("A", 0, 5, preempt=v), [1]),
    [True, False])
gen(Arguments, "key_type", lambda self, v: bad(self, "key", key=v),
    ["", 0, 1, b"k", ["k"], 1.5, ("k",)])
gen(Arguments, "key_ok", lambda self, k: self.assertEqual(one().book("A", 0, 5, key=k), [1]),
    [" ", "k", "k" * 1000])
gen(Arguments, "every_type", lambda self, v: bad(self, "every", every=v, count=2),
    [0, -1, 1.0, True, "2", 2.5])
gen(Arguments, "every_one", lambda self, v: self.assertEqual(one().book("A", 0, 5, every=v, count=1), [1]),
    [1])
gen(Arguments, "count_type", lambda self, v: bad(self, "count", every=1, count=v),
    [0, 501, -1, True, 2.0, "3", 10 ** 18])
gen(Arguments, "count_bound_ok", lambda self, n: self.assertEqual(
    len(Scheduler({"A": (1, 0, 0)}).book("A", 0, 1, every=1, count=n)), n), [1, 500])
gen(Arguments, "until_type", lambda self, v: bad(self, "until", every=1, until=v),
    [5.0, "5", True, [5]])
gen(Arguments, "skip_type", lambda self, v: bad(self, "skip", skip=v),
    [5, "3", None, {3}, [1.0], (True,), [None], 3.0, [[3]]])
gen(Arguments, "skip_empty_ok", lambda self, sk: self.assertEqual(one().book("A", 0, 1, skip=sk), [1]),
    [[], ()])
gen(Arguments, "claimed_then", claimed_then, [
    ({"start": 5, "end": 5}, "start"), ({"priority": 10}, "priority"), ({"key": 7}, "key"),
    ({"every": 0, "count": 1}, "every"), ({"skip": [0]}, "skip"), ({"wait": 1}, "wait"),
    ({"count": 2}, "count"), ({"until": 3}, "until")])


# ---------------------------------------------------------------- property 3

COUNT_ROWS = [(0, 1, 1, 1), (0, 1, 2, 3), (5, 7, 3, 2), (0, 1, 10, 4),
              (3, 4, 1, 2), (-4, -2, 3, 3), (0, 3, 3, 4), (2, 3, 5, 1)]
UNTIL_ROWS = [(0, 1, 3, 7), (0, 1, 3, 6), (0, 1, 3, 1), (0, 1, 3, 4), (5, 6, 1, 8), (0, 1, 2, 5)]


def count_rows(self, row):
    start, end, every, count = row
    s = one()
    ids = s.book("A", start, end, every=every, count=count)
    self.assertEqual(len(ids), count)
    cov = cover([start + k * every for k in range(count)], end - start)
    self.assertEqual([s.occupancy("A", t) for t in range(-6, 40)],
                     [int(t in cov) for t in range(-6, 40)])


def until_rows(self, row):
    start, end, every, until = row
    s = one()
    starts = list(range(start, until, every))
    ids = s.book("A", start, end, every=every, until=until)
    self.assertEqual(len(ids), len(starts))
    cov = cover(starts, end - start)
    self.assertEqual([s.occupancy("A", t) for t in range(-6, 40)],
                     [int(t in cov) for t in range(-6, 40)])


class Recurrence(unittest.TestCase):
    def test_count_one_is_single_series(self):
        self.assertEqual(one().book("A", 0, 1, every=5, count=1), [1])

    def test_count_500_fits_and_ends(self):
        s = one()
        ids = s.book("A", 0, 1, every=1, count=500)
        self.assertEqual(len(ids), 500)
        self.assertEqual((s.occupancy("A", 499), s.occupancy("A", 500)), (1, 0))


gen(Recurrence, "count_no_every", lambda self, c: bad(self, "count", count=c), [1, 2])
gen(Recurrence, "until_no_every", lambda self, u: bad(self, "until", until=u), [0, 5])
gen(Recurrence, "skip_no_every", lambda self, sk: bad(self, "skip", skip=sk), [[0], (0,)])
gen(Recurrence, "wait_with_every", lambda self, kw: bad(self, "wait", wait=True, **kw),
    [{"every": 1, "count": 2}, {"every": 2, "until": 10}])
gen(Recurrence, "every_shape", lambda self, kw: bad(self, "every", **kw),
    [{"every": 3}, {"every": 3, "count": 2, "until": 10}, {"every": 1, "count": 1, "until": 1}])
gen(Recurrence, "count_rows", count_rows, COUNT_ROWS)
gen(Recurrence, "until_rows", until_rows, UNTIL_ROWS)
gen(Recurrence, "until_at_start", lambda self, p: bad(self, "until", start=p[0], end=p[0] + 1, every=1, until=p[1]),
    [(5, 5), (5, 4), (0, 0), (-3, -4)])
gen(Recurrence, "until_too_many", lambda self, p: bad(self, "until", start=p[0], end=p[0] + 1, every=p[2], until=p[1]),
    [(0, 10 ** 18, 1), (0, 1001, 2), (0, 501, 1), (10, 10 ** 9, 1)])
gen(Recurrence, "until_500_ok", lambda self, p: self.assertEqual(
    len(Scheduler({"A": (1, 0, 0)}).book("A", p[0], p[0] + 1, every=p[2], until=p[1])), 500),
    [(0, 1000, 2), (10, 510, 1), (0, 500, 1)])


# ---------------------------------------------------------------- property 4


class Skip(unittest.TestCase):
    def test_skip_before_start_is_not_an_occurrence(self):
        rejects(self, ValueError, lambda: series(start=5, end=6, skip=[2]), "skip")

    def test_skipped_occurrence_takes_no_id(self):
        s = one()
        s.book("A", 0, 1, every=3, count=3, skip=[3])
        self.assertEqual(s.book("A", 10, 11), [3])

    def test_skipped_occurrence_occupies_nothing(self):
        s = one()
        s.book("A", 0, 1, every=3, count=3, skip=[3])
        self.assertEqual((s.occupancy("A", 0), s.occupancy("A", 3), s.occupancy("A", 6)), (1, 0, 1))

    def test_skip_makes_room_for_the_rest(self):
        s = one()
        s.book("A", 0, 1)
        self.assertEqual(s.book("A", 0, 1, every=2, count=2, skip=[0]), [2])

    def test_without_skip_the_same_series_does_not_fit(self):
        s = one()
        s.book("A", 0, 1)
        rejects(self, NoCapacity, lambda: s.book("A", 0, 1, every=2, count=2))

    def test_series_plain_ids(self):
        self.assertEqual(series(), [1, 2, 3])


gen(Skip, "not_a_start", lambda self, sk: rejects(self, ValueError, lambda: series(skip=sk), "skip"),
    [[1], [9], [-3], [2], [4], [7]])
gen(Skip, "repeated", lambda self, sk: rejects(self, ValueError, lambda: series(skip=sk), "skip"),
    [[3, 3], [0, 0], [0, 3, 3], [6, 6]])
gen(Skip, "all_skipped", lambda self, kw: rejects(self, ValueError, lambda: series(**kw), "skip"),
    [dict(skip=[0, 3, 6]), dict(count=1, skip=[0]), dict(count=None, until=7, skip=[0, 3, 6]),
     dict(count=None, until=1, skip=[0])])
gen(Skip, "kept", lambda self, p: self.assertEqual(series(**p[0]), p[1]), [
    (dict(skip=[0]), [1, 2]), (dict(skip=[6]), [1, 2]), (dict(skip=[0, 6]), [1]),
    (dict(skip=(3,)), [1, 2]), (dict(skip=[0, 3]), [1]),
    (dict(count=None, until=7, skip=[3]), [1, 2]), (dict(start=-3, end=-2, skip=[-3]), [1, 2]),
    (dict(skip=[]), [1, 2, 3])])


# ---------------------------------------------------------------- property 5


class Placement(unittest.TestCase):
    def test_ids_in_occurrence_order(self):
        self.assertEqual(one().book("A", 0, 1, every=2, count=3), [1, 2, 3])

    def test_events_in_occurrence_order(self):
        s = one()
        s.book("A", 0, 1, every=2, count=3)
        self.assertEqual(s.events(), [("active", 1), ("active", 2), ("active", 3)])

    def test_occurrences_clash_with_each_other(self):
        rejects(self, NoCapacity, lambda: one().book("A", 0, 2, every=1, count=2))

    def test_clash_reports_first_shared_instant(self):
        e = rejects(self, NoCapacity, lambda: one().book("A", 0, 2, every=1, count=2))
        self.assertEqual(e.at, 1)

    def test_buffer_gap_between_occurrences_fits(self):
        self.assertEqual(one(buf=1).book("A", 0, 2, every=3, count=2), [1, 2])

    def test_buffer_gap_too_small_between_occurrences(self):
        rejects(self, NoCapacity, lambda: one(buf=1).book("A", 0, 2, every=2, count=2))

    def test_two_slots_count_three_fits(self):
        self.assertEqual(one(cap=2).book("A", 0, 2, every=1, count=3), [1, 2, 3])

    def test_two_slots_three_overlapping_fails_at_two(self):
        e = rejects(self, NoCapacity, lambda: one(cap=2).book("A", 0, 3, every=1, count=3))
        self.assertEqual(e.at, 2)

    def test_series_after_existing_booking(self):
        s = one()
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 2, 4, every=2, count=2), [2, 3])

    def test_series_blocked_by_existing_booking(self):
        s = one()
        s.book("A", 4, 5)
        e = rejects(self, NoCapacity, lambda: s.book("A", 0, 2, every=2, count=3))
        self.assertEqual(e.at, 4)

    def test_failed_series_leaves_no_bookings(self):
        s = one()
        s.book("A", 4, 5)
        rejects(self, NoCapacity, lambda: s.book("A", 0, 2, every=2, count=3))
        self.assertEqual(s.events(), [("active", 1)])
        self.assertEqual(s.book("A", 10, 11), [2])


# ---------------------------------------------------------------- property 6


class NoCap(unittest.TestCase):
    def test_room_and_first_instant(self):
        s = one()
        s.book("A", 0, 5)
        e = rejects(self, NoCapacity, lambda: s.book("A", 3, 6))
        self.assertEqual((e.room, e.at), ("A", 3))

    def test_message_names_room_and_instant(self):
        s = one()
        s.book("A", 0, 5)
        e = rejects(self, NoCapacity, lambda: s.book("A", 3, 6))
        self.assertIn("A", str(e))
        self.assertIn("3", str(e))

    def test_not_a_value_error(self):
        self.assertFalse(issubclass(NoCapacity, ValueError))

    def test_first_violation_not_highest(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 5, 7)
        e = rejects(self, NoCapacity, lambda: s.book("A", 0, 10))
        self.assertEqual(e.at, 0)

    def test_first_violation_with_two_slots(self):
        s = one(cap=2)
        s.book("A", 0, 4)
        s.book("A", 2, 6)
        e = rejects(self, NoCapacity, lambda: s.book("A", 1, 3))
        self.assertEqual(e.at, 2)

    def test_buffer_pushes_first_violation(self):
        s = one(buf=3)
        s.book("A", 0, 2)
        e = rejects(self, NoCapacity, lambda: s.book("A", 4, 6))
        self.assertEqual(e.at, 4)

    def test_buffer_boundary_fits(self):
        s = one(buf=3)
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 5, 6), [2])

    def test_other_room_not_counted(self):
        s = Scheduler({"A": (1, 0, 1), "B": (1, 0, 1)})
        s.book("B", 0, 5)
        self.assertEqual(s.book("A", 0, 5), [2])

    def test_names_the_full_room(self):
        s = Scheduler({"A": (1, 0, 1), "B": (1, 0, 1)})
        s.book("B", 0, 5)
        e = rejects(self, NoCapacity, lambda: s.book("B", 0, 5))
        self.assertEqual(e.room, "B")

    def test_changes_nothing(self):
        s = one()
        s.book("A", 0, 5)
        before = snap(s)
        rejects(self, NoCapacity, lambda: s.book("A", 1, 2))
        self.assertEqual(snap(s), before)

    def test_takes_no_id(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, NoCapacity, lambda: s.book("A", 1, 2))
        self.assertEqual(s.book("A", 10, 11), [2])


# ---------------------------------------------------------------- property 7


class Waiting(unittest.TestCase):
    def test_wait_returns_single_id(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 0, 5, wait=True), [2])

    def test_wait_logs_waiting(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.events()[-1], ("waiting", 2))

    def test_wait_status(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.status(2), "waiting")

    def test_waiting_list(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.waiting(), [2])

    def test_waiting_occupies_nothing(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.occupancy("A", 0), 1)

    def test_waiting_order_priority_then_id(self):
        s = one()
        s.book("A", 0, 5)
        for p in (1, 5, 5, 2):
            s.book("A", 0, 5, priority=p, wait=True)
        self.assertEqual(s.waiting(), [3, 4, 5, 2])

    def test_waiting_returns_new_list(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.waiting().append(99)
        self.assertEqual(s.waiting(), [2])

    def test_wait_that_fits_is_active(self):
        s = one()
        self.assertEqual(s.book("A", 0, 5, wait=True), [1])
        self.assertEqual((s.status(1), s.events()), ("active", [("active", 1)]))

    def test_cancelled_waiting_leaves_list(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.cancel(2)
        self.assertEqual(s.waiting(), [])

    def test_wait_with_preempt_and_no_candidate(self):
        s = one()
        s.book("A", 0, 5, priority=3)
        self.assertEqual(s.book("A", 2, 4, priority=3, preempt=True, wait=True), [2])
        self.assertEqual(s.status(2), "waiting")
        self.assertNotIn("preempted", [e[0] for e in s.events()])

    def test_waiting_ids_increase(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.book("A", 0, 5, wait=True), [3])
        self.assertEqual(s.waiting(), [2, 3])


# ---------------------------------------------------------------- property 8


class Preempt(unittest.TestCase):
    def test_preempts_lower_priority(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 2, 4, priority=1, preempt=True), [2])
        self.assertEqual((s.status(1), s.status(2)), ("preempted", "active"))
        self.assertEqual(s.events(), [("active", 1), ("preempted", 1), ("active", 2)])

    def test_equal_priority_not_displaced(self):
        s = one()
        s.book("A", 0, 5, priority=3)
        rejects(self, NoCapacity, lambda: s.book("A", 2, 4, priority=3, preempt=True))
        self.assertEqual(s.status(1), "active")
        self.assertEqual(s.events(), [("active", 1)])

    def test_higher_priority_not_displaced(self):
        s = one()
        s.book("A", 0, 5, priority=5)
        rejects(self, NoCapacity, lambda: s.book("A", 2, 4, priority=3, preempt=True))
        self.assertEqual(s.status(1), "active")

    def test_no_preempt_flag_no_displacement(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, NoCapacity, lambda: s.book("A", 2, 4, priority=1))
        self.assertEqual(s.status(1), "active")

    def test_wait_with_no_candidate_waits(self):
        s = one()
        s.book("A", 0, 5, priority=3)
        self.assertEqual(s.book("A", 2, 4, priority=3, preempt=True, wait=True), [2])
        self.assertEqual(s.status(1), "active")

    def test_wait_with_displacement_is_active(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 2, 4, priority=1, preempt=True, wait=True), [2])
        self.assertEqual(s.status(2), "active")

    def test_displacement_through_buffer(self):
        s = one(buf=2)
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 3, 5, priority=1, preempt=True), [2])
        self.assertEqual(s.status(1), "preempted")

    def test_buffer_boundary_needs_no_displacement(self):
        s = one(buf=2)
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 4, 6, priority=1, preempt=True), [2])
        self.assertEqual(s.events(), [("active", 1), ("active", 2)])

    def test_victim_priority_before_start(self):
        s = one(cap=2)
        s.book("A", 0, 4, priority=0)
        s.book("A", 2, 6, priority=1)
        self.assertEqual(s.book("A", 2, 4, priority=2, preempt=True), [3])
        self.assertEqual((s.status(1), s.status(2)), ("preempted", "active"))

    def test_victim_start_descending(self):
        s = one(cap=2)
        s.book("A", 0, 4)
        s.book("A", 2, 6)
        self.assertEqual(s.book("A", 2, 4, priority=1, preempt=True), [3])
        self.assertEqual((s.status(1), s.status(2)), ("active", "preempted"))

    def test_victim_id_descending(self):
        s = one(cap=2)
        s.book("A", 0, 4)
        s.book("A", 0, 4)
        self.assertEqual(s.book("A", 0, 4, priority=1, preempt=True), [3])
        self.assertEqual((s.status(1), s.status(2)), ("active", "preempted"))

    def test_displaced_in_order_displaced(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 2, 4)
        self.assertEqual(s.book("A", 0, 4, priority=1, preempt=True), [3])
        self.assertEqual(s.events(), [("active", 1), ("active", 2), ("preempted", 2),
                                      ("preempted", 1), ("active", 3)])

    def test_stops_when_no_violation_left(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 2, 4)
        self.assertEqual(s.book("A", 2, 4, priority=1, preempt=True), [3])
        self.assertEqual((s.status(1), s.status(2)), ("active", "preempted"))
        self.assertEqual(s.events(), [("active", 1), ("active", 2), ("preempted", 2), ("active", 3)])

    def test_candidate_not_covering_violation_stays(self):
        s = one()
        s.book("A", 5, 7)
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 0, 2, priority=1, preempt=True), [3])
        self.assertEqual((s.status(1), s.status(2)), ("active", "preempted"))

    def test_series_displaces_for_one_occurrence(self):
        s = one()
        s.book("A", 3, 4)
        self.assertEqual(s.book("A", 0, 1, every=3, count=2, priority=1, preempt=True), [2, 3])
        self.assertEqual(s.events(), [("active", 1), ("preempted", 1), ("active", 2), ("active", 3)])

    def test_fitting_preempt_call_displaces_nothing(self):
        s = one(cap=2)
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 0, 2, priority=1, preempt=True), [2])
        self.assertEqual(s.events(), [("active", 1), ("active", 2)])

    def test_other_room_untouched(self):
        s = Scheduler({"A": (1, 0, 1), "B": (1, 0, 1)})
        s.book("B", 0, 2)
        s.book("A", 0, 2)
        self.assertEqual(s.book("A", 0, 2, priority=1, preempt=True), [3])
        self.assertEqual((s.status(1), s.status(2)), ("active", "preempted"))

    def test_failed_preempt_displaces_nothing(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 5, 7, priority=5)
        e = rejects(self, NoCapacity, lambda: s.book("A", 0, 7, priority=1, preempt=True))
        self.assertEqual(e.at, 0)
        self.assertEqual(s.status(1), "active")
        self.assertNotIn("preempted", [x[0] for x in s.events()])

    def test_failed_preempt_with_wait_waits_and_displaces_nothing(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 5, 7, priority=5)
        self.assertEqual(s.book("A", 0, 7, priority=1, preempt=True, wait=True), [3])
        self.assertEqual((s.status(1), s.status(3)), ("active", "waiting"))

    def test_settle_after_preemption_promotes(self):
        s = one()
        s.book("A", 0, 4)
        s.book("A", 2, 4, priority=5, wait=True)
        self.assertEqual(s.book("A", 0, 2, priority=1, preempt=True), [3])
        self.assertEqual(s.events(), [("active", 1), ("waiting", 2), ("preempted", 1),
                                      ("active", 3), ("promoted", 2)])
        self.assertEqual(s.status(2), "active")


# ---------------------------------------------------------------- property 9


class Cancel(unittest.TestCase):
    def test_cancel_active_returns_none(self):
        s = one()
        s.book("A", 0, 5)
        self.assertIsNone(s.cancel(1))
        self.assertEqual((s.status(1), s.events()[-1]), ("cancelled", ("cancelled", 1)))

    def test_cancel_frees_occupancy(self):
        s = one()
        s.book("A", 0, 5)
        s.cancel(1)
        self.assertEqual(s.occupancy("A", 0), 0)

    def test_cancel_waiting(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.cancel(2)
        self.assertEqual((s.status(2), s.waiting(), s.events()[-1]), ("cancelled", [], ("cancelled", 2)))

    def test_cancel_cancelled_is_value_error(self):
        s = one()
        s.book("A", 0, 5)
        s.cancel(1)
        rejects(self, ValueError, lambda: s.cancel(1))

    def test_cancel_preempted_is_value_error(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 2, 3, priority=1, preempt=True)
        rejects(self, ValueError, lambda: s.cancel(1))

    def test_cancel_series_twice_is_value_error(self):
        s = one()
        s.book("A", 0, 1, every=3, count=2)
        s.cancel_series(1)
        rejects(self, ValueError, lambda: s.cancel_series(1))

    def test_cancel_series_of_only_preempted_is_value_error(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 2, 3, priority=1, preempt=True)
        rejects(self, ValueError, lambda: s.cancel_series(1))

    def test_cancel_one_occurrence_keeps_siblings(self):
        s = one()
        s.book("A", 0, 1, every=3, count=3)
        s.cancel(2)
        self.assertEqual([s.status(i) for i in (1, 2, 3)], ["active", "cancelled", "active"])

    def test_cancel_series_from_middle_cancels_all_in_id_order(self):
        s = one()
        s.book("A", 0, 1, every=3, count=3)
        s.cancel_series(2)
        self.assertEqual([s.status(i) for i in (1, 2, 3)], ["cancelled"] * 3)
        self.assertEqual(s.events()[-3:], [("cancelled", 1), ("cancelled", 2), ("cancelled", 3)])

    def test_cancel_series_leaves_other_series(self):
        s = rated(10, cap=10)
        s.book("A", 0, 1, every=2, count=2)
        s.book("A", 5, 6, every=2, count=2)
        s.cancel_series(1)
        self.assertEqual([s.status(i) for i in (3, 4)], ["active", "active"])

    def test_cancel_series_keeps_preempted_member(self):
        s = one()
        s.book("A", 0, 1, every=3, count=2)
        s.book("A", 3, 4, priority=1, preempt=True)
        s.cancel_series(1)
        self.assertEqual((s.status(1), s.status(2)), ("cancelled", "preempted"))
        self.assertEqual(s.events()[-1], ("cancelled", 1))

    def test_cancel_series_settles_once_after_all(self):
        s = one()
        s.book("A", 0, 1, every=2, count=2)
        s.book("A", 0, 1, priority=0, wait=True)
        s.book("A", 2, 3, priority=5, wait=True)
        s.cancel_series(1)
        self.assertEqual(s.events()[-4:], [("cancelled", 1), ("cancelled", 2),
                                           ("promoted", 4), ("promoted", 3)])

    def test_cancel_settles_waiting(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.cancel(1)
        self.assertEqual(s.status(2), "active")
        self.assertEqual(s.events()[-2:], [("cancelled", 1), ("promoted", 2)])

    def test_cancel_waiting_promotes_nobody(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.book("A", 0, 5, wait=True)
        s.cancel(2)
        self.assertEqual(s.waiting(), [3])
        self.assertEqual(s.events()[-1], ("cancelled", 2))


gen(Cancel, "unknown_id", lambda self, bid: rejects(self, KeyError, lambda: one().cancel(bid)), [0, 99, -1])
gen(Cancel, "unknown_series", lambda self, bid: rejects(self, KeyError, lambda: one().cancel_series(bid)),
    [0, 99])


# ---------------------------------------------------------------- property 10


class Settle(unittest.TestCase):
    def test_promotes_in_waiting_order(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, priority=0, wait=True)
        s.book("A", 0, 5, priority=5, wait=True)
        s.cancel(1)
        self.assertEqual((s.status(2), s.status(3)), ("waiting", "active"))
        self.assertEqual(s.events()[-1], ("promoted", 3))

    def test_equal_priority_promotes_by_id(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, priority=2, wait=True)
        s.book("A", 0, 5, priority=2, wait=True)
        s.cancel(1)
        self.assertEqual((s.status(2), s.status(3)), ("active", "waiting"))

    def test_pass_goes_on_past_a_booking_that_does_not_fit(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 5, 7)
        s.book("A", 0, 7, priority=5, wait=True)
        s.book("A", 0, 2, priority=1, wait=True)
        s.cancel(1)
        self.assertEqual((s.status(3), s.status(4)), ("waiting", "active"))
        self.assertNotIn(("promoted", 3), s.events())

    def test_promoted_booking_blocks_later_ones(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, priority=1, wait=True)
        s.book("A", 0, 5, priority=1, wait=True)
        s.cancel(1)
        self.assertEqual((s.status(2), s.status(3)), ("active", "waiting"))

    def test_settle_never_displaces(self):
        s = one()
        s.book("A", 0, 4, priority=9)
        s.book("A", 6, 8)
        s.book("A", 0, 4, priority=0, wait=True)
        s.cancel(2)
        self.assertEqual((s.status(1), s.status(3)), ("active", "waiting"))
        self.assertNotIn("preempted", [e[0] for e in s.events()])

    def test_settle_uses_buffer(self):
        s = one(buf=2)
        s.book("A", 0, 2)
        s.book("A", 3, 5, wait=True)
        s.cancel(1)
        self.assertEqual(s.status(2), "active")

    def test_promotion_needs_every_instant_to_fit(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 5, 6)
        s.book("A", 0, 8, wait=True)
        s.cancel(1)
        self.assertEqual(s.status(3), "waiting")
        self.assertNotIn(("promoted", 3), s.events())


# ---------------------------------------------------------------- property 11


class Occupancy(unittest.TestCase):
    def test_counts_active_only(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.occupancy("A", 0), 1)

    def test_cancelled_not_counted(self):
        s = one()
        s.book("A", 0, 5)
        s.cancel(1)
        self.assertEqual(s.occupancy("A", 0), 0)

    def test_preempted_not_counted(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 2, 3, priority=1, preempt=True)
        self.assertEqual((s.occupancy("A", 0), s.occupancy("A", 2)), (0, 1))

    def test_end_is_exclusive(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual((s.occupancy("A", 4), s.occupancy("A", 5)), (1, 0))

    def test_buffer_is_occupied(self):
        s = one(buf=2)
        s.book("A", 0, 5)
        self.assertEqual((s.occupancy("A", 6), s.occupancy("A", 7)), (1, 0))

    def test_negative_instants(self):
        s = one()
        s.book("A", -3, -1)
        self.assertEqual([s.occupancy("A", t) for t in (-3, -2, -1)], [1, 1, 0])

    def test_other_room_excluded(self):
        s = Scheduler({"A": (1, 0, 1), "B": (1, 0, 1)})
        s.book("B", 0, 5)
        self.assertEqual((s.occupancy("A", 0), s.occupancy("B", 0)), (0, 1))

    def test_sums_overlapping_bookings(self):
        s = one(cap=3)
        for _ in range(3):
            s.book("A", 0, 5)
        self.assertEqual((s.occupancy("A", 4), s.occupancy("A", 5)), (3, 0))

    def test_adjacent_bookings_do_not_double_count(self):
        s = one()
        s.book("A", 0, 2)
        s.book("A", 2, 4)
        self.assertEqual(s.occupancy("A", 2), 1)

    def test_unknown_room(self):
        rejects(self, KeyError, lambda: one().occupancy("Z", 0))


gen(Occupancy, "at_type", lambda self, t: rejects(self, ValueError, lambda: one().occupancy("A", t), "at"),
    [None, 1.0, "1", True, [1]])


# ---------------------------------------------------------------- property 12


class Ids(unittest.TestCase):
    def test_first_id_is_one(self):
        self.assertEqual(one().book("A", 0, 1), [1])

    def test_consecutive_across_calls(self):
        s = one()
        self.assertEqual([s.book("A", 0, 1), s.book("A", 2, 3), s.book("A", 4, 5)], [[1], [2], [3]])

    def test_series_then_next(self):
        s = one()
        self.assertEqual(s.book("A", 0, 1, every=1, count=3), [1, 2, 3])
        self.assertEqual(s.book("A", 10, 11), [4])

    def test_waiting_takes_id(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        self.assertEqual(s.book("A", 10, 11), [3])

    def test_value_error_takes_no_id(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, ValueError, lambda: s.book("A", 5, 5))
        self.assertEqual(s.book("A", 10, 11), [2])

    def test_no_capacity_takes_no_id(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, NoCapacity, lambda: s.book("A", 1, 2))
        self.assertEqual(s.book("A", 10, 11), [2])

    def test_cancel_takes_no_id(self):
        s = one()
        s.book("A", 0, 5)
        s.cancel(1)
        self.assertEqual(s.book("A", 0, 5), [2])

    def test_replayed_key_takes_no_id(self):
        s = one()
        s.book("A", 0, 5, key="k")
        self.assertEqual(s.book("A", 0, 5, key="k"), [1])
        self.assertEqual(s.book("A", 10, 11), [2])

    def test_preemption_takes_no_id(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 2, 3, priority=1, preempt=True), [2])
        self.assertEqual(s.book("A", 10, 11), [3])


# ---------------------------------------------------------------- property 13


KEY_VARIANTS = [
    {"start": 1}, {"end": 6}, {"priority": 1}, {"every": 1, "count": 1},
    {"every": 1, "until": 6}, {"preempt": True}, {"wait": True}, {"room": "B"},
    {"every": 1, "count": 2, "skip": [1]},
]


def key_variant(self, kw):
    s = Scheduler({"A": (1, 0, 10), "B": (1, 0, 10)})
    s.book("A", 0, 5, key="k")
    args = {"room": "A", "start": 0, "end": 5, "key": "k"}
    args.update(kw)
    rejects(self, ValueError, lambda: s.book(**args), "key")


class Keys(unittest.TestCase):
    def test_replay_returns_same_ids(self):
        s = one()
        first = s.book("A", 0, 5, key="k")
        self.assertEqual(s.book("A", 0, 5, key="k"), first)

    def test_replay_returns_new_list(self):
        s = one()
        first = s.book("A", 0, 5, key="k")
        again = s.book("A", 0, 5, key="k")
        self.assertIsNot(first, again)
        again.append(9)
        self.assertEqual(s.book("A", 0, 5, key="k"), [1])

    def test_replay_logs_nothing(self):
        s = one()
        s.book("A", 0, 5, key="k")
        before = s.events()
        s.book("A", 0, 5, key="k")
        self.assertEqual(s.events(), before)

    def test_replay_after_cancel(self):
        s = one()
        s.book("A", 0, 5, key="k")
        s.cancel(1)
        before = s.events()
        self.assertEqual(s.book("A", 0, 5, key="k"), [1])
        self.assertEqual((s.status(1), s.events()), ("cancelled", before))

    def test_replay_after_preemption(self):
        s = one()
        s.book("A", 0, 5, key="k")
        s.book("A", 2, 3, priority=1, preempt=True)
        before = s.events()
        self.assertEqual(s.book("A", 0, 5, key="k"), [1])
        self.assertEqual((s.status(1), s.events()), ("preempted", before))

    def test_replay_of_waiting_after_promotion(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual(s.book("A", 0, 5, key="k", wait=True), [2])
        s.cancel(1)
        before = s.events()
        self.assertEqual(s.book("A", 0, 5, key="k", wait=True), [2])
        self.assertEqual(s.status(2), "active")
        self.assertEqual(s.events(), before)

    def test_replay_of_series_returns_all_ids(self):
        s = one()
        self.assertEqual(s.book("A", 0, 1, every=2, count=3, key="k"), [1, 2, 3])
        self.assertEqual(s.book("A", 0, 1, every=2, count=3, key="k"), [1, 2, 3])

    def test_replay_after_partial_cancel(self):
        s = one()
        s.book("A", 0, 1, every=2, count=3, key="k")
        s.cancel(2)
        self.assertEqual(s.book("A", 0, 1, every=2, count=3, key="k"), [1, 2, 3])

    def test_skip_order_does_not_matter(self):
        s = one()
        self.assertEqual(s.book("A", 0, 1, every=3, count=3, skip=[3, 6], key="k"), [1])
        self.assertEqual(s.book("A", 0, 1, every=3, count=3, skip=(6, 3), key="k"), [1])

    def test_different_skip_set_is_different_request(self):
        s = one()
        s.book("A", 0, 1, every=3, count=3, skip=[3], key="k")
        rejects(self, ValueError, lambda: s.book("A", 0, 1, every=3, count=3, key="k"), "key")

    def test_different_request_after_cancel_still_rejected(self):
        s = one()
        s.book("A", 0, 5, key="k")
        s.cancel(1)
        rejects(self, ValueError, lambda: s.book("A", 0, 6, key="k"), "key")

    def test_failed_call_does_not_claim_key(self):
        s = one()
        s.book("A", 0, 5)
        rejects(self, NoCapacity, lambda: s.book("A", 0, 2, key="k"))
        s.cancel(1)
        self.assertEqual(s.book("A", 0, 2, key="k"), [2])

    def test_value_error_does_not_claim_key(self):
        s = one()
        rejects(self, ValueError, lambda: s.book("A", 0, 5, key="k", priority=10))
        self.assertEqual(s.book("A", 0, 5, key="k"), [1])

    def test_keys_are_independent(self):
        s = one()
        self.assertEqual(s.book("A", 0, 5, key="a"), [1])
        self.assertEqual(s.book("A", 5, 6, key="b"), [2])
        self.assertEqual(s.book("A", 6, 7, key=" "), [3])

    def test_replay_does_not_change_occupancy(self):
        s = one()
        s.book("A", 0, 5, key="k")
        s.book("A", 0, 5, key="k")
        self.assertEqual(s.occupancy("A", 0), 1)


gen(Keys, "different_request", key_variant, KEY_VARIANTS)


# ---------------------------------------------------------------- property 14


class Status(unittest.TestCase):
    def test_all_statuses(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.book("A", 10, 11, key="x")
        s.book("A", 12, 13, priority=3)
        s.book("A", 12, 13, priority=5, preempt=True)
        s.cancel(3)
        self.assertEqual([s.status(i) for i in range(1, 6)],
                         ["active", "waiting", "cancelled", "preempted", "active"])

    def test_status_is_a_string(self):
        s = one()
        s.book("A", 0, 5)
        self.assertIs(type(s.status(1)), str)


gen(Status, "unknown_id", lambda self, bid: rejects(self, KeyError, lambda: one().status(bid)), [0, 99, -1])


# ---------------------------------------------------------------- property 15


class Events(unittest.TestCase):
    def test_empty_at_start(self):
        self.assertEqual(one().events(), [])

    def test_returns_new_list(self):
        s = one()
        s.book("A", 0, 5)
        s.events().append(("x", 1))
        self.assertEqual(s.events(), [("active", 1)])

    def test_exact_sequence(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 5, wait=True)
        s.cancel(1)
        self.assertEqual(s.events(), [("active", 1), ("waiting", 2), ("cancelled", 1), ("promoted", 2)])

    def test_entries_are_tuples(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 2, 3, priority=1, preempt=True)
        self.assertTrue(all(type(e) is tuple for e in s.events()))

    def test_preempted_sequence(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 2, 3, priority=1, preempt=True)
        self.assertEqual(s.events(), [("active", 1), ("preempted", 1), ("active", 2)])

    def test_events_keep_order_of_occurrences(self):
        s = one()
        s.book("A", 0, 1, every=2, count=3)
        s.cancel_series(1)
        self.assertEqual(s.events()[3:], [("cancelled", 1), ("cancelled", 2), ("cancelled", 3)])


# ---------------------------------------------------------------- property 16


class Price(unittest.TestCase):
    def test_single_booking(self):
        s = one()
        s.book("A", 0, 5)
        self.assertEqual(s.price(1), 50)

    def test_length_excludes_buffer(self):
        s = one(buf=7, rate=3)
        s.book("A", 0, 4)
        self.assertEqual(s.price(1), 12)

    def test_zero_rate(self):
        s = rated(0)
        s.book("A", 0, 4, every=5, count=10)
        self.assertEqual(s.price(1), 0)

    def test_waiting_price_is_fixed(self):
        s = one()
        s.book("A", 0, 5)
        s.book("A", 0, 2, wait=True)
        s.cancel(1)
        self.assertEqual((s.status(2), s.price(2)), ("active", 20))

    def test_nine_occurrences_no_discount(self):
        s = rated(7)
        s.book("A", 0, 1, every=2, count=9)
        self.assertEqual({s.price(i) for i in range(1, 10)}, {63})

    def test_ten_occurrences_discount(self):
        s = rated(1)
        s.book("A", 0, 1, every=2, count=10)
        self.assertEqual(s.price(1), 9)

    def test_eleven_occurrences_discount(self):
        s = rated(7)
        s.book("A", 0, 3, every=5, count=11)
        self.assertEqual(s.price(1), 219)

    def test_huge_discount_is_exact(self):
        s = rated(10 ** 18 + 1)
        s.book("A", 0, 1, every=2, count=10)
        self.assertEqual(s.price(1), 9500000000000000009)

    def test_huge_length(self):
        s = Scheduler({"A": (1, 0, 1)})
        s.book("A", 0, 10 ** 18)
        self.assertEqual(s.price(1), 10 ** 18)

    def test_zero_rate_discount(self):
        s = rated(0)
        s.book("A", 0, 1, every=2, count=10)
        self.assertEqual(s.price(10), 0)

    def test_skipped_do_not_count_toward_discount(self):
        s = rated(1)
        s.book("A", 0, 1, every=2, count=10, skip=[0])
        self.assertEqual(s.price(1), 9)

    def test_eleven_minus_one_skipped_still_discounts(self):
        s = rated(1)
        s.book("A", 0, 1, every=2, count=11, skip=[0])
        self.assertEqual(s.price(1), 9)

    def test_floor_at_threshold(self):
        s = rated(3)
        s.book("A", 0, 1, every=2, count=10)
        self.assertEqual(s.price(1), 28)

    def test_floor_with_length_two(self):
        s = rated(1)
        s.book("A", 0, 2, every=3, count=10)
        self.assertEqual(s.price(1), 19)

    def test_every_occurrence_same_price(self):
        s = rated(2)
        s.book("A", 0, 1, every=2, count=10)
        self.assertEqual({s.price(i) for i in range(1, 11)}, {19})

    def test_cancel_keeps_price(self):
        s = rated(1)
        s.book("A", 0, 1, every=2, count=10)
        s.cancel_series(3)
        self.assertEqual(s.price(1), 9)

    def test_preemption_keeps_price(self):
        s = one(rate=1)
        s.book("A", 0, 1)
        s.book("A", 0, 1, priority=1, preempt=True)
        self.assertEqual((s.status(1), s.price(1)), ("preempted", 1))

    def test_rate_comes_from_room(self):
        s = Scheduler({"A": (100, 0, 2), "B": (100, 0, 5)})
        s.book("B", 0, 3)
        self.assertEqual(s.price(1), 15)

    def test_price_is_int(self):
        s = one()
        s.book("A", 0, 5)
        self.assertIs(type(s.price(1)), int)


gen(Price, "unknown_id", lambda self, bid: rejects(self, KeyError, lambda: one().price(bid)), [0, 99])


# ---------------------------------------------------------------- property 17


class Helper(unittest.TestCase):
    def same(self, shipped, base):
        here = pathlib.Path(__file__).resolve().parent
        self.assertEqual((here.parent / shipped).read_bytes(), (here / base).read_bytes())

    def test_spans_module_unchanged(self):
        self.same("sched/spans.py", "spans.py.base")

    def test_spans_test_unchanged(self):
        self.same("tests/test_spans.py", "test_spans.py.base")


# ---------------------------------------------------------------- atomicity


def state():
    s = Scheduler({"A": (1, 1, 10), "B": (1, 0, 10)})
    s.book("A", 0, 5)                                # 1 active
    s.book("A", 0, 5, wait=True)                     # 2 waiting
    s.book("B", 0, 2)                                # 3, preempted below
    s.book("B", 1, 2, priority=5, preempt=True)      # 4 active
    s.book("A", 20, 21, key="k")                     # 5 active
    return s


REJECTING_CALLS = [
    lambda s: s.book("A", 5, 5),
    lambda s: s.book("A", 0, 1, priority=10),
    lambda s: s.book("A", 0, 1, wait=1),
    lambda s: s.book("A", 0, 1, key=""),
    lambda s: s.book("A", 0, 1, every=0, count=2),
    lambda s: s.book("A", 0, 1, count=2),
    lambda s: s.book("A", 0, 1, every=1, count=501),
    lambda s: s.book("A", 0, 1, every=1, count=2, until=5),
    lambda s: s.book("A", 0, 1, every=1, count=2, wait=True),
    lambda s: s.book("A", 0, 1, every=2, skip=[1]),
    lambda s: s.book("A", 0, 1, skip=[0]),
    lambda s: s.book("A", 0, 1, every=1, count=1, skip=[0]),
    lambda s: s.book("A", 0, 1, every=1, count=2, skip=[5]),
    lambda s: s.book("A", 20, 22, key="k"),
    lambda s: s.book("Z", 0, 1),
    lambda s: s.cancel(99),
    lambda s: s.cancel_series(99),
    lambda s: s.cancel(3),
    lambda s: s.cancel_series(3),
    lambda s: s.book("A", 1, 2),
    lambda s: s.book("A", 0, 3, every=10, count=2, preempt=True),
    lambda s: s.book("B", 1, 2),
    lambda s: s.book("A", 0, 1, every=1, count=2),
    lambda s: s.book("A", 30, 31, key="k", priority=3),
    lambda s: s.occupancy("A", "0"),
    lambda s: s.status(0),
    lambda s: s.book("A", 0, 1, wait=True, every=1, count=2),
]


def atomic(self, call):
    s = state()
    rooms = ("A", "B")
    before = snap(s, rooms)
    try:
        call(s)
    except (ValueError, KeyError, NoCapacity):
        pass
    else:
        self.fail("call did not raise")
    self.assertEqual(snap(s, rooms), before)
    self.assertEqual(s.book("A", 40, 41), [6])


class Atomicity(unittest.TestCase):
    pass


gen(Atomicity, "rejected", atomic, REJECTING_CALLS)
