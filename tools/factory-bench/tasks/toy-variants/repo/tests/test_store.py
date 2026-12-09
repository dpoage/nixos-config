import tempfile
import unittest
from pathlib import Path

from jobrun.codec import encode
from jobrun.events import Cancelled, Exit, Finished, Heartbeat, Retried, Scheduled, Started
from jobrun.store import FileError, dumps, load, loads

ALL = [
    Scheduled("a", 1, 2),
    Started("a", 2, 1),
    Heartbeat("a", 3),
    Finished("a", 4, Exit("signal", 15)),
    Retried("a", 5, 2, "net, reset"),
    Cancelled("a", 6),
]


class DumpsTests(unittest.TestCase):
    def test_one_line_per_event(self):
        text = dumps(ALL)
        self.assertEqual(text.count("\n"), len(ALL))
        self.assertTrue(text.endswith("\n"))

    def test_every_kind_round_trips_through_a_file_body(self):
        self.assertEqual(loads(dumps(ALL)), ALL)

    def test_empty_log(self):
        self.assertEqual(dumps([]), "")
        self.assertEqual(loads(""), [])

    def test_whitespace_only_lines_are_blank(self):
        self.assertEqual(loads("   \n\t\n"), [])


class LoadTests(unittest.TestCase):
    def test_reads_utf8_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.jsonl"
            path.write_text(dumps(ALL), encoding="utf-8")
            self.assertEqual(load(path), ALL)

    def test_missing_file_is_file_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(FileError, "no-such"):
                load(Path(tmp) / "no-such.jsonl")

    def test_invalid_utf8_is_file_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_bytes(b"\xff\xfe")
            with self.assertRaises(FileError):
                load(path)

    def test_invalid_line_in_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text(encode(Heartbeat("a", 1)) + '\n{"v":9}\n', encoding="utf-8")
            with self.assertRaisesRegex(FileError, "^line 2: "):
                load(path)


if __name__ == "__main__":
    unittest.main()
