import unittest

from jobrun.events import KINDS, Cancelled, Exit, Finished, Heartbeat, Retried, Scheduled, Started
from jobrun.filters import FilterError, select, status_text
from jobrun.labels import label
from jobrun.metrics import counts
from jobrun.retention import compact
from jobrun.severity import severity
from jobrun.timeline import lines


class LabelTests(unittest.TestCase):
    def test_bodies(self):
        self.assertEqual(label(Scheduled("a", 1, 4)), "a: scheduled due 4 @1")
        self.assertEqual(label(Started("a", 2, 3)), "a: started attempt 3 @2")
        self.assertEqual(label(Heartbeat("a", 3)), "a: heartbeat @3")
        self.assertEqual(label(Finished("a", 4, Exit("signal", 9))), "a: finished signal:9 @4")
        self.assertEqual(label(Cancelled("a", 5)), "a: cancelled @5")

    def test_reason_has_no_line_break(self):
        self.assertEqual(label(Retried("a", 6, 2, "line1\r\nline2")), "a: retried attempt 2: line1  line2 @6")


class SeverityTests(unittest.TestCase):
    def test_clean_finish_is_info(self):
        self.assertEqual(severity(Finished("a", 1, Exit("code", 0))), "info")

    def test_failed_finish_is_error(self):
        self.assertEqual(severity(Finished("a", 1, Exit("code", 1))), "error")
        self.assertEqual(severity(Finished("a", 1, Exit("signal", 9))), "error")

    def test_retry_and_cancel_warn(self):
        self.assertEqual(severity(Retried("a", 1, 2, "x")), "warn")
        self.assertEqual(severity(Cancelled("a", 1)), "warn")

    def test_others_are_info(self):
        for event in (Scheduled("a", 1, 2), Started("a", 1, 1), Heartbeat("a", 1)):
            with self.subTest(event=event):
                self.assertEqual(severity(event), "info")


class MetricTests(unittest.TestCase):
    def test_zero_filled_in_kind_order(self):
        items = list(counts([]).items())
        self.assertEqual(
            items[:6],
            [("scheduled", 0), ("started", 0), ("heartbeat", 0), ("finished", 0), ("retried", 0), ("cancelled", 0)],
        )
        self.assertEqual([k for k, _ in items], list(KINDS))

    def test_tallies(self):
        events = [Heartbeat("a", 1), Heartbeat("a", 2), Cancelled("a", 3)]
        self.assertEqual(counts(events)["heartbeat"], 2)
        self.assertEqual(counts(events)["cancelled"], 1)


class FilterTests(unittest.TestCase):
    EVENTS = [
        Started("a", 1, 1),
        Finished("a", 2, Exit("code", 0)),
        Finished("b", 3, Exit("code", 2)),
    ]

    def test_empty_query_selects_all(self):
        self.assertEqual(len(select(self.EVENTS, "")), 3)

    def test_kind_and_job(self):
        self.assertEqual(len(select(self.EVENTS, "kind=finished")), 2)
        self.assertEqual(select(self.EVENTS, "job=b kind=finished")[0].at, 3)

    def test_status_matches_exit_text(self):
        self.assertEqual(select(self.EVENTS, "status=code:0")[0].at, 2)
        self.assertEqual(status_text(Heartbeat("a", 1)), None)

    def test_bad_clauses(self):
        for query in ("kind", "color=red", "job="):
            with self.subTest(query=query):
                with self.assertRaises(FilterError):
                    select(self.EVENTS, query)


class RetentionTests(unittest.TestCase):
    def test_keeps_last_transient_per_job(self):
        events = [Started("a", 1, 1), Heartbeat("a", 2), Heartbeat("a", 3), Scheduled("a", 4, 9)]
        kept = compact(events)
        self.assertEqual(kept, [Heartbeat("a", 3), Scheduled("a", 4, 9)])

    def test_other_jobs_are_independent(self):
        events = [Heartbeat("a", 1), Heartbeat("b", 2)]
        self.assertEqual(compact(events), events)


class TimelineTests(unittest.TestCase):
    def test_order_by_instant_then_job(self):
        events = [Heartbeat("b", 2), Heartbeat("a", 2), Scheduled("a", 1, 3)]
        self.assertEqual(lines(events, "label"), ["a: scheduled due 3 @1", "a: heartbeat @2", "b: heartbeat @2"])


if __name__ == "__main__":
    unittest.main()
