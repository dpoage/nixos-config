import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from jobrun.cli import main
from jobrun.events import Cancelled, Exit, Finished, Heartbeat, Scheduled, Started
from jobrun.store import dumps
from jobrun.summary import HEADERS, rows, text
from jobrun.table import render

EVENTS = [
    Scheduled("a", 1, 1),
    Started("a", 2, 1),
    Heartbeat("b", 5),
    Finished("a", 3, Exit("code", 0)),
    Cancelled("c", 4),
]


class SummaryTests(unittest.TestCase):
    def test_rows_sorted_with_counts_last_and_state(self):
        self.assertEqual(
            rows(EVENTS),
            [("a", 3, 3, "succeeded"), ("b", 1, 5, "-"), ("c", 1, 4, "cancelled")],
        )

    def test_empty_log_has_header_only(self):
        self.assertEqual(rows([]), [])
        self.assertEqual(text([]), render(HEADERS, []))

    def test_text_has_header_rule_and_rows(self):
        lines = text(EVENTS).splitlines()
        self.assertEqual(lines[0], "job  events  last  state")
        self.assertEqual(lines[1], "---  ------  ----  ---------")
        self.assertEqual(lines[2], "a    3       3     succeeded")
        self.assertEqual(len(lines), 5)

    def test_cli_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "log.jsonl")
            Path(path).write_text(dumps(EVENTS), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(["summary", path], environ={})
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), text(EVENTS) + "\n")


class TableTests(unittest.TestCase):
    def test_columns_align_to_widest_cell(self):
        self.assertEqual(render(("k", "v"), [("long", 1), ("x", 22)]), "k     v\n----  --\nlong  1\nx     22")

    def test_row_width_must_match_headers(self):
        with self.assertRaisesRegex(ValueError, "row has 1 cells, want 2"):
            render(("k", "v"), [("only",)])

    def test_trailing_spaces_removed(self):
        self.assertEqual(render(("k", "v"), [("a", "")]).splitlines()[-1], "a")


if __name__ == "__main__":
    unittest.main()
