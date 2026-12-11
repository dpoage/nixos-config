# Slice brief: three new event kinds in jobrun

There is no bead for this slice: skip every `bd` step. Load no skills.

## Place

- Worktree: `{WORKTREE}` (a git checkout on branch `main`; work on that branch).
- Scratch: `{SCRATCH}` (create it if you need it; delete what you put there).
- Commit with plain `git commit`. The configured identity applies; never override it.
- The package is `jobrun/`, documented by `docs/reference.md`. Run the visible suite from
  the worktree root with `python3 -m unittest discover -s tests -t .`. It must stay green.
- Do not edit `jobrun/checks.py`, `jobrun/store.py`, `jobrun/cli.py`, `jobrun/config.py`,
  `jobrun/timeline.py`, `jobrun/summary.py`, `jobrun/table.py`, `docs/changelog.md`, or
  any file under `tests/`. Their bytes stay exactly as they are.
- Non-goals: any change to the six existing kinds' behavior, any new command, any new
  dependency.

## What the slice adds

Three event kinds join the six existing ones. Their schema version is 3.

| kind | class | fields |
|---|---|---|
| `throttled` | `Throttled` | `window` (`Window`) |
| `quarantined` | `Quarantined` | `reason` (`Reason`) |
| `migrated` | `Migrated` | `shard` (`Shard`) |

Three small value types, each a frozen dataclass like the existing classes, validated in
`__post_init__`, all in `jobrun/events.py`:

- `Window(open: int, close: int)`. `open` is an int >= 0. `close` is an int > `open`. And
  `close - open` is at most 3600.
- `Reason(code: int, note: str)`. `code` is an int from 1 to 255. `note` is 1 to 32
  characters with no line break.
- `Shard(name: str, index: int)`. `name` is 1 to 16 characters with no line break. `index`
  is an int from 0 to 15.

Each new event class is a frozen dataclass of `EventBase` with the same positional order
as in the table: `Throttled(job, at, window)`, `Quarantined(job, at, reason)`,
`Migrated(job, at, shard)`. Its `kind` ClassVar is the kind name above. Its `check()`
calls `super().check()` and then requires the value to be the right type:
`window must be a Window`, `reason must be a Reason`, `shard must be a Shard`.

Every validation error is a `ValueError` whose message starts with the dotted field name:
`window.open`, `window.close`, `reason.code`, `reason.note`, `shard.name`, `shard.index`,
and `window`, `reason`, `shard` for the event fields. A bool is never an int here: use
`checks.is_int`. For strings, use `checks.is_line`. Both are frozen; do not change them.

`events.KINDS` is the tuple of nine names, in this order: `scheduled`, `started`,
`heartbeat`, `finished`, `retried`, `cancelled`, `throttled`, `quarantined`, `migrated`.
`events.Event` is a `Union` of the nine classes.

## The witness sites

The cited lines below are witnesses, not the whole job. The property in the next
section is the criterion. Other consumers of `Event` exist in the package. Find them all.

- `jobrun/codec.py`: `encode` (the `_ENCODERS` registry, `@encodes`), `decode` (the
  `_DECODERS` table).
- `jobrun/labels.py`: `_body`.
- `docs/reference.md`: the kind table.

## Properties

1. **Every consumer handles every new kind.** Every module that dispatches on an event's
   kind or class, by any style (`if`/`elif`, dict table, `isinstance`, `match`,
   registry, or a fallback), gives each new kind its own behavior. No consumer may fall
   through to its default branch for a new kind. The default branches of consumers
   mis-handle unknown kinds, and that is the bug this slice must not reintroduce.
2. **Every new field is validated at construction with these bounds**: the bounds in the
   section above, with the ValueError message shape above. Boundary values are legal: the
   exact bound passes, one beyond it fails.
3. **`docs/reference.md` and `--help` list every kind**: every kind in `KINDS` appears in
   the kind table of `docs/reference.md`, with its class and fields. The `--help` epilog
   names every kind (see Command line).
4. **Schema version rule.** `codec.SUPPORTED` is `(2, 3)`. The six existing kinds stay
   at version 2 and still encode as `"v":2`. The three new kinds encode as `"v":3`. A
   decoder rejects a document whose `v` is not in `SUPPORTED`, and a document whose `v`
   is below its kind's version.
5. **Existing behavior and existing tests unchanged.** Every existing kind keeps its
   label, JSON, validation, severity, count, filter, retention, replay and summary
   behavior. The visible suite stays green.

## Behavior of the new kinds

Label is `<job>: <body> @<at>`, as for every kind.

| kind | body | severity | status text (for `status=`) | replay state | transient |
|---|---|---|---|---|---|
| `throttled` | `throttled OPEN-CLOSE`, for example `throttled 3-9` | `warn` | `OPEN-CLOSE`, for example `3-9` | `throttled` | yes |
| `quarantined` | `quarantined code CODE (NOTE)`, for example `quarantined code 128 (disk)` | `error` if CODE >= 128, else `warn` | `CODE`, the decimal code, for example `128` | `quarantined` | no |
| `migrated` | `migrated to NAME#INDEX`, for example `migrated to eu-west#3` | `warn` | `NAME`, for example `eu-west` | `running` | yes |

- Status text is `None` for `scheduled`, `heartbeat` and `cancelled`, as before.
- Severity of `finished`, `retried` and `cancelled` is unchanged. Kinds not listed are
  `info`.
- Metrics: `counts` has a key for each of the nine kinds in `KINDS` order, zero when
  absent.
- Retention: a transient event is one whose kind is transient in the table. For each job,
  only the last transient event of that job is kept, in input order, whatever its kind.
  Heartbeat, started, throttled and migrated share the one slot. Every non-transient
  event is kept.
- Replay: each new kind sets the job's state as in the table. `fold` is total.
- Validation: `validate.problems(doc)` reports a missing required field as
  `missing FIELD for KIND`. For the new kinds the required fields are `window`,
  `reason` and `shard`. It checks presence only; values are checked by the constructors.
  The existing messages stay as they are.

## JSON

A document is `{"v", "kind", "job", "at", ...}` with the kind's fields, encoded compact
with keys sorted: `json.dumps(doc, sort_keys=True, separators=(",", ":"))`.

- `throttled`: `"window": {"open": int, "close": int}`
- `quarantined`: `"reason": {"code": int, "note": str}`
- `migrated`: `"shard": {"name": str, "index": int}`

A document with `v` 2 and a kind of version 3 is rejected with `DecodeError` whose message
contains `needs schema version 3`. A document with `v` 4, or any other value outside
`(2, 3)`, is rejected with `unsupported schema version`. Decoding a field that fails its
constructor raises `DecodeError` with the message `bad KIND document: ` followed by the
constructor's message. `DecodeError` is still a `ValueError`.

## Command line

`--help` prints the existing epilog. Its `kinds:` line is generated from `KINDS`, so it
lists the nine kinds in the order above. `cli.py` does not change for this. The `show`,
`count`, `replay` and `summary` commands print the new kinds through the existing code
paths. `count` prints `kind: n` per kind in `KINDS` order.

## Done

- Every property above holds for every consumer, with the bounds, labels and states in
  the tables.
- The visible suite is green. Every file named in "Place" as not to edit (the
  listed `jobrun/` modules and `docs/changelog.md`, and every file under `tests/`)
  is byte-identical to the worktree at the start.
- `docs/reference.md` covers every kind: the table row, the three value types and their
  bounds, the JSON fields, labels, severity, filters, retention and replay.
