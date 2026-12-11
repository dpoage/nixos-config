"""The three new kinds: every consumer site, every boundary value, the validation bounds, the
schema-version rule, and the docs and help surfaces.

Only base modules are imported. The new classes are looked up inside the tests, so a tree
without them fails these tests one by one instead of failing at import.
"""

import contextlib
import dataclasses
import io
import json
import re
import tempfile
import typing
import unittest
from pathlib import Path

from jobrun import cli, codec, events, filters, labels, metrics, replay, retention, severity, store, validate

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs" / "reference.md").read_text(encoding="utf-8")

ALL = ("scheduled", "started", "heartbeat", "finished", "retried", "cancelled",
       "throttled", "quarantined", "migrated")
NEW = ("throttled", "quarantined", "migrated")
AT = 5
JOB = {"throttled": "job-t", "quarantined": "job-q", "migrated": "job-m"}
FIELD = {"throttled": "window", "quarantined": "reason", "migrated": "shard"}
CLASS = {
    "scheduled": "Scheduled", "started": "Started", "heartbeat": "Heartbeat",
    "finished": "Finished", "retried": "Retried", "cancelled": "Cancelled",
    "throttled": "Throttled", "quarantined": "Quarantined", "migrated": "Migrated",
}
BOUNDS = {
    "throttled": [(0, 1), (0, 3600), (3600, 7200), (5, 9)],
    "quarantined": [(1, "a"), (255, "x" * 32), (128, "disk"), (127, "n")],
    "migrated": [("a", 0), ("x" * 16, 15), ("eu-west", 3), ("n" * 15, 1)],
}


def build(ev, kind, bound, at=AT):
    if kind == "throttled":
        return ev.Throttled(JOB[kind], at, ev.Window(*bound))
    if kind == "quarantined":
        return ev.Quarantined(JOB[kind], at, ev.Reason(*bound))
    return ev.Migrated(JOB[kind], at, ev.Shard(*bound))


def expected(kind, bound):
    """The JSON fields and every output a consumer must give for one kind and bound."""
    if kind == "throttled":
        o, c = bound
        return {
            "doc": {"window": {"open": o, "close": c}},
            "label": f"{JOB[kind]}: throttled {o}-{c} @{AT}",
            "severity": "warn",
            "status": f"{o}-{c}",
            "state": "throttled",
            "transient": True,
        }
    if kind == "quarantined":
        code, note = bound
        return {
            "doc": {"reason": {"code": code, "note": note}},
            "label": f"{JOB[kind]}: quarantined code {code} ({note}) @{AT}",
            "severity": "error" if code >= 128 else "warn",
            "status": str(code),
            "state": "quarantined",
            "transient": False,
        }
    name, index = bound
    return {
        "doc": {"shard": {"name": name, "index": index}},
        "label": f"{JOB[kind]}: migrated to {name}#{index} @{AT}",
        "severity": "warn",
        "status": name,
        "state": "running",
        "transient": True,
    }


def run_cli(argv, environ=None):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv, environ={} if environ is None else environ)
    return code, out.getvalue(), err.getvalue()


def expect_error(t, prefix, make):
    with t.assertRaises(ValueError) as cm:
        make()
    t.assertTrue(str(cm.exception).startswith(prefix), f"{cm.exception!s} does not start with {prefix!r}")


CASES = [(kind, i) for kind in NEW for i in range(len(BOUNDS[kind]))]
SITES = {}


def site(fn):
    SITES[fn.__name__[len("site_"):]] = fn
    return fn


# Each consumer site, for one new kind and one boundary value.

@site
def site_encode(t, ev, kind, bound):
    e = build(ev, kind, bound)
    want = {"v": 3, "kind": kind, "job": JOB[kind], "at": AT, **expected(kind, bound)["doc"]}
    t.assertEqual(json.loads(codec.encode(e)), want)
    t.assertEqual(codec.encode(e), json.dumps(want, sort_keys=True, separators=(",", ":")))


@site
def site_decode(t, ev, kind, bound):
    e = build(ev, kind, bound)
    back = codec.decode(codec.encode(e))
    t.assertEqual(back, e)
    t.assertIs(type(back), type(e))
    doc = {"v": 3, "kind": kind, "job": JOB[kind], "at": AT, **expected(kind, bound)["doc"]}
    t.assertEqual(codec.decode(json.dumps(doc)), e)


@site
def site_label(t, ev, kind, bound):
    e = build(ev, kind, bound)
    text = labels.label(e)
    t.assertEqual(text, expected(kind, bound)["label"])
    t.assertNotIn("\n", text)


@site
def site_severity(t, ev, kind, bound):
    e = build(ev, kind, bound)
    t.assertEqual(severity.severity(e), expected(kind, bound)["severity"])


@site
def site_counts(t, ev, kind, bound):
    e = build(ev, kind, bound)
    c = metrics.counts([e])
    t.assertEqual(tuple(c), ALL)
    t.assertEqual(c[kind], 1)
    t.assertEqual(sum(c.values()), 1)


@site
def site_status(t, ev, kind, bound):
    e = build(ev, kind, bound)
    status = expected(kind, bound)["status"]
    t.assertEqual(filters.status_text(e), status)
    t.assertEqual(filters.select([e], f"status={status}"), [e])
    t.assertEqual(filters.select([e], f"kind={kind} job={JOB[kind]}"), [e])
    t.assertEqual(filters.select([e], "status=no-such-status"), [])


@site
def site_compact(t, ev, kind, bound):
    first = build(ev, kind, bound)
    later = build(ev, kind, bound, at=AT + 1)
    want = [later] if expected(kind, bound)["transient"] else [first, later]
    t.assertEqual(retention.compact([first, later]), want)


@site
def site_fold(t, ev, kind, bound):
    e = build(ev, kind, bound)
    t.assertEqual(replay.fold([e]), {JOB[kind]: expected(kind, bound)["state"]})


@site
def site_validate(t, ev, kind, bound):
    doc = json.loads(codec.encode(build(ev, kind, bound)))
    t.assertEqual(validate.problems(doc), [])
    short = dict(doc)
    del short[FIELD[kind]]
    t.assertEqual(validate.problems(short), [f"missing {FIELD[kind]} for {kind}"])


class ConsumerMatrix(unittest.TestCase):
    """Every consumer site x every new kind x every boundary value."""


def _install_matrix():
    for name, fn in SITES.items():
        for kind, i in CASES:
            def test(self, fn=fn, kind=kind, i=i):
                fn(self, events, kind, BOUNDS[kind][i])

            test.__name__ = f"test_{name}_{kind}_{i}"
            setattr(ConsumerMatrix, test.__name__, test)


_install_matrix()


class Constructors(unittest.TestCase):
    """Bounds of the value types: the exact bound passes, one beyond it fails."""

    def test_window_open_ok(self):
        events.Window(0, 1)

    def test_window_open_none(self):
        expect_error(self, "window.open", lambda: events.Window(None, 1))

    def test_window_open_str(self):
        expect_error(self, "window.open", lambda: events.Window("0", 1))

    def test_window_open_minus_one(self):
        expect_error(self, "window.open", lambda: events.Window(-1, 1))

    def test_window_open_bool(self):
        expect_error(self, "window.open", lambda: events.Window(True, 2))

    def test_window_close_equal_open(self):
        expect_error(self, "window.close", lambda: events.Window(3, 3))

    def test_window_close_below_open(self):
        expect_error(self, "window.close", lambda: events.Window(3, 2))

    def test_window_close_none(self):
        expect_error(self, "window.close", lambda: events.Window(0, None))

    def test_window_close_bool(self):
        expect_error(self, "window.close", lambda: events.Window(0, True))

    def test_window_span_exact_ok(self):
        events.Window(0, 3600)

    def test_window_span_one_over(self):
        expect_error(self, "window.close", lambda: events.Window(0, 3601))

    def test_window_span_offset_exact_ok(self):
        events.Window(3600, 7200)

    def test_window_span_offset_one_over(self):
        expect_error(self, "window.close", lambda: events.Window(3601, 7202))

    def test_reason_code_one_ok(self):
        events.Reason(1, "a")

    def test_reason_code_255_ok(self):
        events.Reason(255, "a")

    def test_reason_code_zero(self):
        expect_error(self, "reason.code", lambda: events.Reason(0, "a"))

    def test_reason_code_256(self):
        expect_error(self, "reason.code", lambda: events.Reason(256, "a"))

    def test_reason_code_none(self):
        expect_error(self, "reason.code", lambda: events.Reason(None, "a"))

    def test_reason_code_bool(self):
        expect_error(self, "reason.code", lambda: events.Reason(True, "a"))

    def test_reason_code_str(self):
        expect_error(self, "reason.code", lambda: events.Reason("1", "a"))

    def test_reason_note_one_ok(self):
        events.Reason(1, "a")

    def test_reason_note_32_ok(self):
        events.Reason(1, "x" * 32)

    def test_reason_note_33(self):
        expect_error(self, "reason.note", lambda: events.Reason(1, "x" * 33))

    def test_reason_note_empty(self):
        expect_error(self, "reason.note", lambda: events.Reason(1, ""))

    def test_reason_note_line_feed(self):
        expect_error(self, "reason.note", lambda: events.Reason(1, "a\n"))

    def test_reason_note_carriage_return(self):
        expect_error(self, "reason.note", lambda: events.Reason(1, "a\rb"))

    def test_reason_note_none(self):
        expect_error(self, "reason.note", lambda: events.Reason(1, None))

    def test_shard_name_one_ok(self):
        events.Shard("a", 0)

    def test_shard_name_16_ok(self):
        events.Shard("x" * 16, 0)

    def test_shard_name_17(self):
        expect_error(self, "shard.name", lambda: events.Shard("x" * 17, 0))

    def test_shard_name_empty(self):
        expect_error(self, "shard.name", lambda: events.Shard("", 0))

    def test_shard_name_line_feed(self):
        expect_error(self, "shard.name", lambda: events.Shard("a\n", 0))

    def test_shard_name_none(self):
        expect_error(self, "shard.name", lambda: events.Shard(None, 0))

    def test_shard_index_zero_ok(self):
        events.Shard("a", 0)

    def test_shard_index_15_ok(self):
        events.Shard("a", 15)

    def test_shard_index_16(self):
        expect_error(self, "shard.index", lambda: events.Shard("a", 16))

    def test_shard_index_minus_one(self):
        expect_error(self, "shard.index", lambda: events.Shard("a", -1))

    def test_shard_index_bool(self):
        expect_error(self, "shard.index", lambda: events.Shard("a", True))

    def test_shard_index_str(self):
        expect_error(self, "shard.index", lambda: events.Shard("a", "3"))

    def test_shard_index_none(self):
        expect_error(self, "shard.index", lambda: events.Shard("a", None))

    def test_value_types_are_frozen(self):
        with self.assertRaises(dataclasses.FrozenInstanceError):
            events.Window(0, 1).open = 2
        with self.assertRaises(dataclasses.FrozenInstanceError):
            events.Reason(1, "a").code = 2
        with self.assertRaises(dataclasses.FrozenInstanceError):
            events.Shard("a", 0).index = 2


class EventFields(unittest.TestCase):
    """The event classes: field types, base checks, and the union."""

    def test_throttled_window_must_be_window(self):
        expect_error(self, "window must be a Window",
                     lambda: events.Throttled("job-t", AT, (0, 1)))

    def test_throttled_window_none(self):
        expect_error(self, "window must be a Window", lambda: events.Throttled("job-t", AT, None))

    def test_quarantined_reason_must_be_reason(self):
        expect_error(self, "reason must be a Reason", lambda: events.Quarantined("job-q", AT, (1, "a")))

    def test_quarantined_rejects_window(self):
        expect_error(self, "reason must be a Reason",
                     lambda: events.Quarantined("job-q", AT, events.Window(0, 1)))

    def test_migrated_shard_must_be_shard(self):
        expect_error(self, "shard must be a Shard", lambda: events.Migrated("job-m", AT, {"name": "a"}))

    def test_throttled_job_checked(self):
        expect_error(self, "job", lambda: events.Throttled("", AT, events.Window(0, 1)))

    def test_quarantined_at_checked(self):
        expect_error(self, "at", lambda: events.Quarantined("job-q", -1, events.Reason(1, "a")))

    def test_migrated_at_bool(self):
        expect_error(self, "at", lambda: events.Migrated("job-m", True, events.Shard("a", 0)))

    def test_kinds_tuple(self):
        self.assertEqual(events.KINDS, ALL)

    def test_kind_names(self):
        self.assertEqual(events.Throttled.kind, "throttled")
        self.assertEqual(events.Quarantined.kind, "quarantined")
        self.assertEqual(events.Migrated.kind, "migrated")

    def test_union_members(self):
        members = set(typing.get_args(events.Event))
        self.assertEqual(members, {getattr(events, CLASS[k]) for k in ALL})

    def test_new_events_are_frozen(self):
        e = events.Throttled("job-t", AT, events.Window(0, 1))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            e.at = 9

    def test_new_events_extend_event_base(self):
        for kind in NEW:
            self.assertTrue(issubclass(getattr(events, CLASS[kind]), events.EventBase), kind)


class SchemaRule(unittest.TestCase):
    """SUPPORTED is (2, 3); each kind needs its own version; v4 and v1 are unsupported."""

    def test_supported(self):
        self.assertEqual(codec.SUPPORTED, (2, 3))

    def test_base_kinds_accepted_at_v3(self):
        docs = {
            "scheduled": '{"v":3,"kind":"scheduled","job":"a","at":1,"due":2}',
            "started": '{"v":3,"kind":"started","job":"a","at":1,"attempt":1}',
            "heartbeat": '{"v":3,"kind":"heartbeat","job":"a","at":1}',
            "finished": '{"v":3,"kind":"finished","job":"a","at":1,"exit":{"kind":"code","value":0}}',
            "retried": '{"v":3,"kind":"retried","job":"a","at":1,"attempt":2,"reason":"x"}',
            "cancelled": '{"v":3,"kind":"cancelled","job":"a","at":1}',
        }
        for kind, text in docs.items():
            with self.subTest(kind):
                self.assertEqual(codec.decode(text).kind, kind)

    def test_v1_rejected(self):
        with self.assertRaisesRegex(codec.DecodeError, "unsupported schema version 1"):
            codec.decode('{"v":1,"kind":"throttled","job":"a","at":1,"window":{"open":0,"close":1}}')

    def test_v3_bool_rejected(self):
        with self.assertRaisesRegex(codec.DecodeError, "unsupported schema version"):
            codec.decode('{"v":true,"kind":"cancelled","job":"a","at":1}')

    def test_v3_string_rejected(self):
        with self.assertRaisesRegex(codec.DecodeError, "unsupported schema version"):
            codec.decode('{"v":"3","kind":"cancelled","job":"a","at":1}')

    def test_v2_new_kind_mentions_needed_version(self):
        with self.assertRaisesRegex(codec.DecodeError, "needs schema version 3"):
            codec.decode('{"v":2,"kind":"quarantined","job":"a","at":1,"reason":{"code":1,"note":"x"}}')

    def test_v2_throttled_is_rejected(self):
        with self.assertRaisesRegex(codec.DecodeError, "needs schema version 3"):
            codec.decode('{"v":2,"kind":"throttled","job":"a","at":1,"window":{"open":0,"close":1}}')

    def test_v2_migrated_is_rejected(self):
        with self.assertRaisesRegex(codec.DecodeError, "needs schema version 3"):
            codec.decode('{"v":2,"kind":"migrated","job":"a","at":1,"shard":{"name":"a","index":0}}')

    def test_v4_for_all_kinds_rejected(self):
        for kind in ALL:
            with self.subTest(kind):
                with self.assertRaisesRegex(codec.DecodeError, "unsupported schema version 4"):
                    codec.decode(json.dumps({"v": 4, "kind": kind, "job": "a", "at": 1}))

    def test_bad_window_open_wrapped(self):
        text = '{"v":3,"kind":"throttled","job":"a","at":1,"window":{"open":-1,"close":1}}'
        with self.assertRaisesRegex(codec.DecodeError, "^bad throttled document: window.open"):
            codec.decode(text)

    def test_bad_reason_code_wrapped(self):
        text = '{"v":3,"kind":"quarantined","job":"a","at":1,"reason":{"code":0,"note":"x"}}'
        with self.assertRaisesRegex(codec.DecodeError, "^bad quarantined document: reason.code"):
            codec.decode(text)

    def test_bad_shard_index_wrapped(self):
        text = '{"v":3,"kind":"migrated","job":"a","at":1,"shard":{"name":"a","index":16}}'
        with self.assertRaisesRegex(codec.DecodeError, "^bad migrated document: shard.index"):
            codec.decode(text)

    def test_missing_window_wrapped(self):
        with self.assertRaisesRegex(codec.DecodeError, "^bad throttled document: "):
            codec.decode('{"v":3,"kind":"throttled","job":"a","at":1}')

    def test_window_not_object_wrapped(self):
        with self.assertRaisesRegex(codec.DecodeError, "^bad throttled document: "):
            codec.decode('{"v":3,"kind":"throttled","job":"a","at":1,"window":[0,1]}')

    def test_decode_error_is_value_error(self):
        self.assertTrue(issubclass(codec.DecodeError, ValueError))


class DocsTable(unittest.TestCase):
    """docs/reference.md: one kind-table row per kind, with its class and fields."""

    ROW = re.compile(r"^\| `(\w+)` \| `(\w+)` \| (.*) \|$", re.M)

    def rows(self):
        return {m[0]: (m[1], m[2]) for m in self.ROW.findall(DOC)}

    def test_row_count(self):
        self.assertEqual(sorted(self.rows()), sorted(ALL))

    def test_row_for_every_kind(self):
        rows = self.rows()
        for kind in ALL:
            with self.subTest(kind):
                self.assertIn(kind, rows)
                self.assertEqual(rows[kind][0], CLASS[kind])

    def test_row_fields_for_new_kinds(self):
        rows = self.rows()
        for kind in NEW:
            with self.subTest(kind):
                self.assertIn(f"`{FIELD[kind]}`", rows[kind][1])

    def test_value_types_named(self):
        for name in ("Window", "Reason", "Shard"):
            with self.subTest(name):
                self.assertIn(f"`{name}`", DOC)

    def test_bounds_documented(self):
        for text in ("3600", "1 to 255", "1 to 32 characters", "1 to 16 characters", "0 to 15"):
            with self.subTest(text):
                self.assertIn(text, DOC)

    def test_label_examples_documented(self):
        for text in ("throttled 3-9", "quarantined code 128 (disk)", "migrated to eu-west#3"):
            with self.subTest(text):
                self.assertIn(text, DOC)

    def test_schema_version_documented(self):
        self.assertIn("version 3", DOC)


class HelpText(unittest.TestCase):
    """--help names every kind, in KINDS order, on the kinds line."""

    def setUp(self):
        self.code, self.out, _ = run_cli(["--help"])

    def test_exit_zero(self):
        self.assertEqual(self.code, 0)

    def test_kinds_line_exact(self):
        self.assertIn("  kinds: " + ", ".join(ALL), self.out.splitlines())

    def test_kinds_line_in_help_order(self):
        line = next(x for x in self.out.splitlines() if x.startswith("  kinds: "))
        self.assertEqual(line[len("  kinds: "):].split(", "), list(ALL))

    def test_every_kind_named(self):
        for kind in ALL:
            with self.subTest(kind):
                self.assertIn(kind, self.out)


class NewKindsOnTheCommandLine(unittest.TestCase):
    """show, count, replay and summary print the new kinds through the existing paths."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self._tmp.name) / "log.jsonl")
        ev = events
        self.new = [
            ev.Throttled("job-t", 1, ev.Window(3, 9)),
            ev.Quarantined("job-q", 2, ev.Reason(128, "disk")),
            ev.Migrated("job-m", 3, ev.Shard("eu-west", 3)),
        ]
        Path(self.path).write_text(store.dumps(self.new), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_show_label(self):
        code, out, _ = run_cli(["show", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "job-t: throttled 3-9 @1",
            "job-q: quarantined code 128 (disk) @2",
            "job-m: migrated to eu-west#3 @3",
        ])

    def test_show_json_first_line(self):
        code, out, _ = run_cli(["show", self.path, "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0],
                         '{"at":1,"job":"job-t","kind":"throttled","v":3,"window":{"close":9,"open":3}}')

    def test_show_json_all_v3(self):
        code, out, _ = run_cli(["show", self.path], environ={"JOBRUN_FORMAT": "json"})
        self.assertEqual(code, 0)
        self.assertEqual([json.loads(x)["v"] for x in out.splitlines()], [3, 3, 3])

    def test_count_lists_nine_kinds(self):
        code, out, _ = run_cli(["count", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "scheduled: 0", "started: 0", "heartbeat: 0", "finished: 0", "retried: 0",
            "cancelled: 0", "throttled: 1", "quarantined: 1", "migrated: 1",
        ])

    def test_replay_states(self):
        code, out, _ = run_cli(["replay", self.path])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["job-t: throttled", "job-q: quarantined", "job-m: running"])

    def test_summary_rows(self):
        code, out, _ = run_cli(["summary", self.path])
        self.assertEqual(code, 0)
        self.assertEqual([line.split() for line in out.splitlines()[2:]], [
            ["job-m", "1", "3", "running"],
            ["job-q", "1", "2", "quarantined"],
            ["job-t", "1", "1", "throttled"],
        ])

    def test_v2_throttled_file_is_invalid(self):
        Path(self.path).write_text(
            '{"v":2,"kind":"throttled","job":"a","at":1,"window":{"open":0,"close":1}}\n',
            encoding="utf-8")
        code, _, err = run_cli(["count", self.path])
        self.assertEqual(code, 1)
        self.assertIn("line 1", err)
        self.assertIn("needs schema version 3", err)


def _kind_doc(kind):
    """A version-3 document for each kind, built from the boundary values."""
    return json.loads(codec.encode(build(events, kind, BOUNDS[kind][0])))


class MissingFieldProblems(unittest.TestCase):
    """validate.problems reports the new kinds' required field when it is absent."""

    def test_problems_for_every_new_kind(self):
        for kind in NEW:
            with self.subTest(kind):
                doc = _kind_doc(kind)
                self.assertEqual(validate.problems(doc), [])
                del doc[FIELD[kind]]
                self.assertEqual(validate.problems(doc), [f"missing {FIELD[kind]} for {kind}"])

    def test_unknown_kind_still_reported(self):
        self.assertEqual(validate.problems({"job": "a", "at": 1, "kind": "nope"}), ["unknown kind 'nope'"])



if __name__ == "__main__":
    unittest.main()
