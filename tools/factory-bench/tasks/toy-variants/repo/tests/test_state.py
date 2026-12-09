import unittest

from jobrun.codec import encode
from jobrun.events import Cancelled, Exit, Finished, Heartbeat, Retried, Scheduled, Started
from jobrun.replay import fold
from jobrun.store import FileError, dumps, loads
from jobrun.validate import problems


class ReplayTests(unittest.TestCase):
    def test_fold_states(self):
        events = [
            Scheduled("a", 1, 2),
            Started("a", 2, 1),
            Finished("a", 3, Exit("code", 0)),
            Started("b", 1, 1),
            Finished("c", 2, Exit("code", 2)),
            Heartbeat("d", 1),
        ]
        self.assertEqual(fold(events), {"a": "succeeded", "b": "running", "c": "failed"})

    def test_retry_and_cancel(self):
        events = [Retried("a", 1, 2, "x"), Cancelled("b", 1)]
        self.assertEqual(fold(events), {"a": "retrying", "b": "cancelled"})

    def test_empty(self):
        self.assertEqual(fold([]), {})


class ValidateTests(unittest.TestCase):
    def test_complete_document(self):
        self.assertEqual(problems({"v": 2, "kind": "scheduled", "job": "a", "at": 1, "due": 2}), [])

    def test_missing_fields(self):
        found = problems({"job": "a", "at": 1, "kind": "retried"})
        self.assertIn("missing attempt for retried", found)
        self.assertIn("missing reason for retried", found)

    def test_unknown_kind(self):
        self.assertEqual(problems({"job": "a", "at": 1, "kind": "zzz"}), ["unknown kind 'zzz'"])

    def test_not_an_object(self):
        self.assertEqual(problems([]), ["document must be a JSON object"])


class StoreTests(unittest.TestCase):
    def test_blank_lines_skipped_and_round_trip(self):
        events = [Heartbeat("a", 1), Cancelled("a", 2)]
        text = "\n" + dumps(events) + "\n"
        self.assertEqual(loads(text), events)

    def test_bad_line_reports_its_number(self):
        text = encode(Heartbeat("a", 1)) + "\n\n{bad\n"
        with self.assertRaisesRegex(FileError, "^line 3:"):
            loads(text)


if __name__ == "__main__":
    unittest.main()
