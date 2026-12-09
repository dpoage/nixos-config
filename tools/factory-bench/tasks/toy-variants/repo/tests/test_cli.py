import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from jobrun.cli import main
from jobrun.events import Exit, Finished, Heartbeat, Scheduled, Started
from jobrun.store import dumps

EVENTS = [
    Scheduled("build", 1, 2),
    Started("build", 2, 1),
    Finished("build", 3, Exit("code", 0)),
]


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self._tmp.name) / "log.jsonl")
        Path(self.path).write_text(dumps(EVENTS), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, argv, environ=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv, environ={} if environ is None else environ)
        return code, out.getvalue(), err.getvalue()

    def test_show_defaults_to_label(self):
        code, out, _ = self.run_cli(["show", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "build: scheduled due 2 @1")

    def test_env_selects_json(self):
        code, out, _ = self.run_cli(["show", self.path], {"JOBRUN_FORMAT": "json"})
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[0].startswith('{"at":1,'))

    def test_empty_env_is_label(self):
        code, out, _ = self.run_cli(["show", self.path], {"JOBRUN_FORMAT": ""})
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "build: scheduled due 2 @1")

    def test_flag_overrides_env(self):
        code, out, _ = self.run_cli(["show", self.path, "--format", "label"], {"JOBRUN_FORMAT": "json"})
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "build: scheduled due 2 @1")

    def test_invalid_env_exits_2(self):
        code, _, err = self.run_cli(["show", self.path], {"JOBRUN_FORMAT": "xml"})
        self.assertEqual(code, 2)
        self.assertIn("JOBRUN_FORMAT", err)

    def test_count(self):
        code, out, _ = self.run_cli(["count", self.path])
        self.assertEqual(code, 0)
        self.assertIn("scheduled: 1", out.splitlines())
        self.assertIn("heartbeat: 0", out.splitlines())

    def test_replay(self):
        code, out, _ = self.run_cli(["replay", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "build: succeeded")

    def test_missing_file_exits_1(self):
        code, _, err = self.run_cli(["count", str(Path(self._tmp.name) / "missing.jsonl")])
        self.assertEqual(code, 1)
        self.assertIn("missing.jsonl", err)

    def test_help_names_env_and_kinds(self):
        code, out, _ = self.run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("JOBRUN_FORMAT", out)
        self.assertIn("kinds: scheduled, started, heartbeat, finished, retried, cancelled", out)


if __name__ == "__main__":
    unittest.main()
