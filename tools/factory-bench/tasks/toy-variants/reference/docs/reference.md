# jobrun reference

## Events

Every event has `job` (1 to 64 characters, no line break) and `at` (an integer >= 0).

| kind | class | fields |
|---|---|---|
| `scheduled` | `Scheduled` | `due` (int >= 0) |
| `started` | `Started` | `attempt` (int >= 1) |
| `heartbeat` | `Heartbeat` | none |
| `finished` | `Finished` | `exit` (`Exit`) |
| `retried` | `Retried` | `attempt` (int >= 2), `reason` (str) |
| `cancelled` | `Cancelled` | none |
| `throttled` | `Throttled` | `window` (`Window`) |
| `quarantined` | `Quarantined` | `reason` (`Reason`) |
| `migrated` | `Migrated` | `shard` (`Shard`) |

`Exit` has `kind` (`code` with value >= 0, or `signal` with value >= 1) and `value`.

`Window` has `open` (int >= 0) and `close` (int > `open`), and `close - open` is at most 3600.

`Reason` has `code` (int from 1 to 255) and `note` (1 to 32 characters, no line break).

`Shard` has `name` (1 to 16 characters, no line break) and `index` (int from 0 to 15).

Constructors reject bad fields with a `ValueError` whose message starts with the field name.
Every event that exists is valid.

## JSON

A document is `{"v", "kind", "job", "at", ...}` with the kind's fields, written compact with
keys sorted. `v` is the schema version that introduced the kind. The six base kinds are
version 2. The kinds `throttled`, `quarantined` and `migrated` are version 3.
A decoder accepts the versions in `SUPPORTED`, which are 2 and 3. A document whose `v` is
lower than its kind's version is rejected: a version 2 `throttled` document is an error.
Every event round-trips: `decode(encode(e)) == e`.

Their fields:

- `throttled`: `"window": {"open": int, "close": int}`
- `quarantined`: `"reason": {"code": int, "note": str}`
- `migrated`: `"shard": {"name": str, "index": int}`

Decoding fails with `DecodeError` (a `ValueError`) on bad JSON, a non-object, an unsupported
`v`, an unknown `kind`, a `v` lower than the kind needs, or a field that is missing or invalid.

## Labels

`<job>: <body> @<at>`, for example `build: finished code:0 @8`. A label never contains a
line break: a carriage return or line feed in a retry reason becomes one space.

| kind | body |
|---|---|
| `throttled` | `throttled OPEN-CLOSE`, for example `throttled 3-9` |
| `quarantined` | `quarantined code CODE (NOTE)`, for example `quarantined code 128 (disk)` |
| `migrated` | `migrated to NAME#INDEX`, for example `migrated to eu-west#3` |

## Severity

A finished run with code 0 is `info`; any other finish is `error`. A `retried`, `cancelled`,
`throttled` or `migrated` event is `warn`. A `quarantined` event is `error` for a code of 128
or more and `warn` below 128. Other kinds are `info`.

## Filters

`status=TEXT` matches the status text of an event: `code:0` for a finished run, `attempt N`
for `started` and `retried`, `OPEN-CLOSE` for `throttled`, the code for `quarantined`, and
the shard name for `migrated`. Other kinds have no status.

## Retention

`heartbeat`, `started`, `throttled` and `migrated` are transient: for each job only the last
transient event is kept. Other kinds are always kept.

## Replay

`fold` maps each job to its state: `scheduled`, `running`, `succeeded`, `failed`,
`retrying`, `cancelled`, `throttled` or `quarantined`. A finished run with code 0 is
`succeeded`; any other exit is `failed`. A `migrated` event sets `running`. A job with only
heartbeats has no state. `fold` is total: every event is handled.

## Summary

`summary` prints one row per job: `job`, `events` (count), `last` (greatest `at`), and
`state` (the replayed state, or `-`). Rows are sorted by job name.

## Command line

    python -m jobrun show FILE [--format label|json]
    python -m jobrun count FILE
    python -m jobrun replay FILE
    python -m jobrun summary FILE

`count` prints one `kind: n` line per kind, in the order of the kind list in `--help`.
The kind list in `--help` names every kind in the order of the table above.

Exit status: 0 success, 1 the file cannot be read or a line is invalid, 2 usage or a bad
`JOBRUN_FORMAT`.

`JOBRUN_FORMAT` sets the default format of `show`: `label` (the default when unset or
empty) or `json`. Any other value is an error. `--format` overrides it.
