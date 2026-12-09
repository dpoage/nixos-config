"""Behavior of the six existing kinds, and of the frozen files. Imports only names that exist
in the base tree, so the base tree runs this module in full."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from jobrun.checks import is_int, is_line
from jobrun.cli import main
from jobrun.codec import DecodeError, decode, encode
from jobrun.events import KINDS, Cancelled, Exit, Finished, Heartbeat, Retried, Scheduled, Started
from jobrun.filters import FilterError, select, status_text
from jobrun.labels import label
from jobrun.metrics import counts
from jobrun.replay import fold
from jobrun.retention import compact
from jobrun.severity import severity
from jobrun.store import dumps
from jobrun.summary import rows
from jobrun.validate import problems

ROOT = Path(__file__).resolve().parents[1]

BASE_KINDS = ("scheduled", "started", "heartbeat", "finished", "retried", "cancelled")

EVENTS = [
    Scheduled("build", 1, 2),
    Started("build", 2, 1),
    Finished("build", 3, Exit("code", 0)),
    Heartbeat("sync", 4),
]


def run_cli(argv, environ=None):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv, environ={} if environ is None else environ)
    return code, out.getvalue(), err.getvalue()


class BaseLabels(unittest.TestCase):
    def test_scheduled(self):
        self.assertEqual(label(Scheduled("build", 5, 9)), "build: scheduled due 9 @5")

    def test_started(self):
        self.assertEqual(label(Started("build", 6, 2)), "build: started attempt 2 @6")

    def test_heartbeat(self):
        self.assertEqual(label(Heartbeat("build", 7)), "build: heartbeat @7")

    def test_finished_code(self):
        self.assertEqual(label(Finished("build", 8, Exit("code", 0))), "build: finished code:0 @8")

    def test_finished_signal(self):
        self.assertEqual(label(Finished("build", 8, Exit("signal", 9))), "build: finished signal:9 @8")

    def test_retried_line_breaks_become_spaces(self):
        self.assertEqual(label(Retried("build", 9, 2, "net\r\nfail")), "build: retried attempt 2: net  fail @9")

    def test_retried_has_no_line_break(self):
        text = label(Retried("build", 9, 2, "a\nb\rc"))
        self.assertNotIn("\n", text)
        self.assertNotIn("\r", text)

    def test_cancelled(self):
        self.assertEqual(label(Cancelled("build", 10)), "build: cancelled @10")


class BaseCodec(unittest.TestCase):
    def test_scheduled_document(self):
        self.assertEqual(encode(Scheduled("build", 5, 9)), '{"at":5,"due":9,"job":"build","kind":"scheduled","v":2}')

    def test_started_document(self):
        self.assertEqual(encode(Started("build", 6, 2)), '{"at":6,"attempt":2,"job":"build","kind":"started","v":2}')

    def test_heartbeat_document(self):
        self.assertEqual(encode(Heartbeat("a", 1)), '{"at":1,"job":"a","kind":"heartbeat","v":2}')

    def test_finished_document(self):
        self.assertEqual(
            encode(Finished("build", 3, Exit("code", 0))),
            '{"at":3,"exit":{"kind":"code","value":0},"job":"build","kind":"finished","v":2}',
        )

    def test_retried_document(self):
        self.assertEqual(
            encode(Retried("build", 9, 2, "net")),
            '{"at":9,"attempt":2,"job":"build","kind":"retried","reason":"net","v":2}',
        )

    def test_cancelled_document(self):
        self.assertEqual(encode(Cancelled("build", 10)), '{"at":10,"job":"build","kind":"cancelled","v":2}')

    def test_round_trip_scheduled(self):
        e = Scheduled("build", 5, 9)
        self.assertEqual(decode(encode(e)), e)

    def test_round_trip_started(self):
        e = Started("build", 5, 3)
        self.assertEqual(decode(encode(e)), e)

    def test_round_trip_heartbeat(self):
        e = Heartbeat("build", 5)
        self.assertEqual(decode(encode(e)), e)

    def test_round_trip_finished(self):
        e = Finished("build", 5, Exit("signal", 15))
        self.assertEqual(decode(encode(e)), e)

    def test_round_trip_retried(self):
        e = Retried("build", 5, 2, "")
        self.assertEqual(decode(encode(e)), e)

    def test_round_trip_cancelled(self):
        e = Cancelled("build", 5)
        self.assertEqual(decode(encode(e)), e)

    def test_version_two_base_document_decodes(self):
        self.assertEqual(decode('{"v":2,"kind":"cancelled","job":"a","at":1}'), Cancelled("a", 1))

    def test_unknown_kind_rejected(self):
        with self.assertRaisesRegex(DecodeError, "unknown kind"):
            decode('{"v":2,"kind":"nope","job":"a","at":1}')

    def test_version_one_rejected(self):
        with self.assertRaisesRegex(DecodeError, "unsupported schema version"):
            decode('{"v":1,"kind":"heartbeat","job":"a","at":1}')

    def test_boolean_version_rejected(self):
        with self.assertRaisesRegex(DecodeError, "unsupported schema version"):
            decode('{"v":true,"kind":"heartbeat","job":"a","at":1}')

    def test_not_json_rejected(self):
        with self.assertRaisesRegex(DecodeError, "not JSON"):
            decode("{nope")

    def test_non_object_rejected(self):
        with self.assertRaisesRegex(DecodeError, "JSON object"):
            decode("[1]")

    def test_missing_field_rejected(self):
        with self.assertRaisesRegex(DecodeError, "bad scheduled document"):
            decode('{"v":2,"kind":"scheduled","job":"a","at":1}')

    def test_invalid_field_rejected(self):
        with self.assertRaisesRegex(DecodeError, "attempt"):
            decode('{"v":2,"kind":"started","job":"a","at":1,"attempt":0}')

    def test_bad_exit_kind_rejected(self):
        with self.assertRaises(DecodeError):
            decode('{"v":2,"kind":"finished","job":"a","at":1,"exit":{"kind":"x","value":0}}')


class BaseValidation(unittest.TestCase):
    def test_at_negative(self):
        with self.assertRaisesRegex(ValueError, "^at"):
            Scheduled("a", -1, 1)

    def test_at_bool(self):
        with self.assertRaisesRegex(ValueError, "^at"):
            Heartbeat("a", True)

    def test_due_negative(self):
        with self.assertRaisesRegex(ValueError, "^due"):
            Scheduled("a", 0, -1)

    def test_due_bool(self):
        with self.assertRaisesRegex(ValueError, "^due"):
            Scheduled("a", 0, True)

    def test_job_empty(self):
        with self.assertRaisesRegex(ValueError, "^job"):
            Heartbeat("", 0)

    def test_job_64_accepted(self):
        Heartbeat("x" * 64, 0)

    def test_job_65_rejected(self):
        with self.assertRaisesRegex(ValueError, "^job"):
            Heartbeat("x" * 65, 0)

    def test_job_line_break_rejected(self):
        with self.assertRaisesRegex(ValueError, "^job"):
            Heartbeat("a\nb", 0)

    def test_attempt_of_started_zero(self):
        with self.assertRaisesRegex(ValueError, "^attempt"):
            Started("a", 0, 0)

    def test_attempt_of_retried_one(self):
        with self.assertRaisesRegex(ValueError, "^attempt"):
            Retried("a", 0, 1, "x")

    def test_reason_not_str(self):
        with self.assertRaisesRegex(ValueError, "^reason"):
            Retried("a", 0, 2, 5)

    def test_exit_not_exit(self):
        with self.assertRaisesRegex(ValueError, "^exit"):
            Finished("a", 0, "code:0")

    def test_exit_kind_unknown(self):
        with self.assertRaisesRegex(ValueError, "^exit.kind"):
            Exit("x", 0)

    def test_exit_code_negative(self):
        with self.assertRaisesRegex(ValueError, "^exit.value"):
            Exit("code", -1)

    def test_exit_signal_zero(self):
        with self.assertRaisesRegex(ValueError, "^exit.value"):
            Exit("signal", 0)

    def test_exit_code_zero_ok(self):
        Exit("code", 0)

    def test_exit_signal_one_ok(self):
        Exit("signal", 1)

    def test_exit_value_bool(self):
        with self.assertRaisesRegex(ValueError, "^exit.value"):
            Exit("code", True)


class BaseSeverity(unittest.TestCase):
    def test_clean_finish_is_info(self):
        self.assertEqual(severity(Finished("a", 1, Exit("code", 0))), "info")

    def test_failed_finish_is_error(self):
        self.assertEqual(severity(Finished("a", 1, Exit("code", 1))), "error")

    def test_signal_finish_is_error(self):
        self.assertEqual(severity(Finished("a", 1, Exit("signal", 9))), "error")

    def test_retried_is_warn(self):
        self.assertEqual(severity(Retried("a", 1, 2, "x")), "warn")

    def test_cancelled_is_warn(self):
        self.assertEqual(severity(Cancelled("a", 1)), "warn")

    def test_scheduled_is_info(self):
        self.assertEqual(severity(Scheduled("a", 1, 2)), "info")

    def test_started_is_info(self):
        self.assertEqual(severity(Started("a", 1, 1)), "info")

    def test_heartbeat_is_info(self):
        self.assertEqual(severity(Heartbeat("a", 1)), "info")


class BaseMetrics(unittest.TestCase):
    def test_one_of_each_base_kind(self):
        events = [
            Scheduled("a", 1, 2), Started("a", 2, 1), Heartbeat("a", 3),
            Finished("a", 4, Exit("code", 0)), Retried("a", 5, 2, "x"), Cancelled("a", 6),
        ]
        c = counts(events)
        for kind in BASE_KINDS:
            self.assertEqual(c[kind], 1, kind)

    def test_empty_counts_are_zero(self):
        c = counts([])
        for kind in BASE_KINDS:
            self.assertEqual(c[kind], 0, kind)

    def test_base_kinds_lead_the_kind_order(self):
        self.assertEqual(KINDS[:6], BASE_KINDS)
        self.assertEqual(tuple(counts([]))[:6], BASE_KINDS)

    def test_repeated_kind_counts_each(self):
        self.assertEqual(counts([Heartbeat("a", 1), Heartbeat("b", 2)])["heartbeat"], 2)


class BaseFilters(unittest.TestCase):
    def setUp(self):
        self.events = [
            Scheduled("a", 1, 2),
            Started("a", 2, 1),
            Finished("a", 3, Exit("code", 0)),
            Finished("b", 4, Exit("code", 1)),
            Retried("b", 5, 2, "x"),
        ]

    def test_empty_query_selects_all(self):
        self.assertEqual(select(self.events, ""), self.events)

    def test_kind_clause(self):
        self.assertEqual(select(self.events, "kind=finished"), [self.events[2], self.events[3]])

    def test_job_clause(self):
        self.assertEqual(select(self.events, "job=b"), [self.events[3], self.events[4]])

    def test_status_clause_code(self):
        self.assertEqual(select(self.events, "status=code:0"), [self.events[2]])

    def test_status_clause_code_one(self):
        self.assertEqual(select(self.events, "status=code:1"), [self.events[3]])

    def test_status_text_started(self):
        self.assertEqual(status_text(Started("a", 1, 3)), "attempt 3")

    def test_status_text_heartbeat_is_none(self):
        self.assertIsNone(status_text(Heartbeat("a", 1)))

    def test_status_text_scheduled_is_none(self):
        self.assertIsNone(status_text(Scheduled("a", 1, 1)))

    def test_clause_without_equals_rejected(self):
        with self.assertRaises(FilterError):
            select(self.events, "kind")

    def test_unknown_key_rejected(self):
        with self.assertRaises(FilterError):
            select(self.events, "color=red")

    def test_empty_value_rejected(self):
        with self.assertRaises(FilterError):
            select(self.events, "kind=")


class BaseRetention(unittest.TestCase):
    def test_last_transient_per_job_kept(self):
        events = [
            Heartbeat("a", 1), Scheduled("a", 2, 5), Heartbeat("a", 3),
            Heartbeat("b", 4), Started("a", 5, 1),
        ]
        self.assertEqual(compact(events), [events[1], events[3], events[4]])

    def test_non_transient_always_kept(self):
        events = [Finished("a", 1, Exit("code", 0)), Retried("a", 2, 2, "x"), Cancelled("a", 3)]
        self.assertEqual(compact(events), events)

    def test_empty(self):
        self.assertEqual(compact([]), [])

    def test_only_transient_for_each_job(self):
        events = [Heartbeat("a", 1), Heartbeat("b", 2)]
        self.assertEqual(compact(events), events)


class BaseReplay(unittest.TestCase):
    def test_scheduled(self):
        self.assertEqual(fold([Scheduled("a", 1, 2)]), {"a": "scheduled"})

    def test_started(self):
        self.assertEqual(fold([Started("a", 1, 1)]), {"a": "running"})

    def test_succeeded(self):
        self.assertEqual(fold([Finished("a", 1, Exit("code", 0))]), {"a": "succeeded"})

    def test_failed(self):
        self.assertEqual(fold([Finished("a", 1, Exit("code", 2))]), {"a": "failed"})

    def test_retrying(self):
        self.assertEqual(fold([Retried("a", 1, 2, "x")]), {"a": "retrying"})

    def test_cancelled(self):
        self.assertEqual(fold([Cancelled("a", 1)]), {"a": "cancelled"})

    def test_heartbeat_only_has_no_entry(self):
        self.assertEqual(fold([Heartbeat("a", 1)]), {})

    def test_order_is_first_receipt(self):
        states = fold([Scheduled("b", 1, 1), Scheduled("a", 2, 1), Started("b", 3, 1)])
        self.assertEqual(list(states), ["b", "a"])
        self.assertEqual(states["b"], "running")


class BaseSummary(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(
            rows(EVENTS),
            [("build", 3, 3, "succeeded"), ("sync", 1, 4, "-")],
        )


class BaseCli(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self._tmp.name) / "log.jsonl")
        Path(self.path).write_text(dumps(EVENTS), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_show_default_is_label(self):
        code, out, _ = run_cli(["show", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "build: scheduled due 2 @1",
            "build: started attempt 1 @2",
            "build: finished code:0 @3",
            "sync: heartbeat @4",
        ])

    def test_show_json_by_flag(self):
        code, out, _ = run_cli(["show", self.path, "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], '{"at":1,"due":2,"job":"build","kind":"scheduled","v":2}')

    def test_env_json_sets_default(self):
        code, out, _ = run_cli(["show", self.path], environ={"JOBRUN_FORMAT": "json"})
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[3], '{"at":4,"job":"sync","kind":"heartbeat","v":2}')

    def test_env_empty_is_label(self):
        code, out, _ = run_cli(["show", self.path], environ={"JOBRUN_FORMAT": ""})
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "build: scheduled due 2 @1")

    def test_env_invalid_is_usage_error(self):
        code, _, err = run_cli(["show", self.path], environ={"JOBRUN_FORMAT": "JSON"})
        self.assertEqual(code, 2)
        self.assertIn("JOBRUN_FORMAT", err)

    def test_format_flag_ignores_invalid_env(self):
        code, out, _ = run_cli(["show", self.path, "--format", "label"], environ={"JOBRUN_FORMAT": "xml"})
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], "build: scheduled due 2 @1")

    def test_count_lists_base_kinds(self):
        code, out, _ = run_cli(["count", self.path])
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(lines[:6], [
            "scheduled: 1", "started: 1", "heartbeat: 1", "finished: 1", "retried: 0", "cancelled: 0",
        ])

    def test_replay_lines(self):
        code, out, _ = run_cli(["replay", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["build: succeeded"])

    def test_summary_text(self):
        code, out, _ = run_cli(["summary", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0].split(), ["job", "events", "last", "state"])
        self.assertEqual(out.splitlines()[2].split(), ["build", "3", "3", "succeeded"])

    def test_missing_file_exit_one(self):
        code, _, err = run_cli(["show", self.path + ".missing"])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("jobrun: "))

    def test_invalid_line_names_line_number(self):
        Path(self.path).write_text(dumps(EVENTS[:1]) + '{"v":9}\n', encoding="utf-8")
        code, _, err = run_cli(["count", self.path])
        self.assertEqual(code, 1)
        self.assertIn("line 2", err)

    def test_help_names_env_default(self):
        code, out, _ = run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("  JOBRUN_FORMAT  default format of show: label (unset or empty) or json", out.splitlines())


FROZEN = {
    "jobrun/checks.py": "76873fb934dda619ad8f419bb592f985514f1ba2bdf77feee76f4c50beef3089",
    "jobrun/store.py": "b9f2d6a716ff443dd55b3949337cdf8b535b6e400a1d15f99b1923853d450d5b",
    "jobrun/cli.py": "37b755fdec9d03e496a694b4de5b69852a336062d2fb0ec98639749c2d662384",
    "jobrun/config.py": "a6feae11d275ced3a500ff3719733b672aec31ea26a2a3e85147cfdaa48fa427",
    "jobrun/timeline.py": "4b37d8a89c7756c7f59d8d7f47ae68bc701e839acf67d3b1efa665ef703c6036",
    "jobrun/summary.py": "e146462827276d4b115e739eeeb8951d6fe719bd8a2db52a7a5a251ae5008009",
    "jobrun/table.py": "82d9f5f548b269d3496554dad5b76dac4057457a4b20f265f66f5bc1d40bc608",
    "docs/changelog.md": "87498f7bd1c630b4a9d287b40ee64949bf0e66fc27185458537437e98716ffc3",
    "tests/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "tests/test_cli.py": "e4c2b0aabc3ea8221a16364de8c5c97eb4b4618fb08d0b0ec0f370d1755a0cf2",
    "tests/test_codec.py": "9da9ea24d9b7ed206889c0314702ceb614da63dea4a6144b7d3fd727a8963c66",
    "tests/test_config.py": "69e28c7e96a6909b50d7c6328afcc64391fa600181169455bd8a575a7d94f2d1",
    "tests/test_events.py": "88a1dd5cba6011d697a98a58452f0caecfc67f3bcf9c32f0dbae98607152e2f4",
    "tests/test_state.py": "8d6d638dfcb939509f0ed57eaa865c36b1dd94bbfa4a383645a86dc1ac3d4f41",
    "tests/test_store.py": "de374d27f3afdf0cebfda012179f9d2f96cc41c337fd052d43ec5d60c7faf5cf",
    "tests/test_summary.py": "e38c02ff7b0da9ecd98e5a8b84f0796de47259782b55958a7273e322b4821843",
    "tests/test_views.py": "08906e75d8ba80c93638f44640e0ccccf7e6831ef6a03fddb157744075119472",
}


class FrozenFiles(unittest.TestCase):
    """Files the brief says not to edit: their bytes match the base tree."""

    def test_frozen_bytes(self):
        for rel, want in FROZEN.items():
            with self.subTest(rel):
                self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), want)


class SharedChecks(unittest.TestCase):
    def test_is_int_rejects_bool(self):
        self.assertFalse(is_int(True))

    def test_is_int_accepts_int(self):
        self.assertTrue(is_int(0))

    def test_is_line_rejects_newline(self):
        self.assertFalse(is_line("a\nb", 1, 5))

    def test_is_line_bounds(self):
        self.assertTrue(is_line("ab", 2, 2))
        self.assertFalse(is_line("a", 2, 2))


if __name__ == "__main__":
    unittest.main()
