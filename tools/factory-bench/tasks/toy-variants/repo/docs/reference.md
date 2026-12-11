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

`Exit` has `kind` (`code` with value >= 0, or `signal` with value >= 1) and `value`.

Constructors reject bad fields with a `ValueError` whose message starts with the field name.
Every event that exists is valid.

## JSON

A document is `{"v", "kind", "job", "at", ...}` with the kind's fields, written compact with
keys sorted. `v` is the schema version that introduced the kind; every kind here is version 2.
A decoder accepts the versions in `SUPPORTED`. Every event round-trips: `decode(encode(e)) == e`.

Decoding fails with `DecodeError` (a `ValueError`) on bad JSON, a non-object, an unsupported
`v`, an unknown `kind`, or a field that is missing or invalid.

## Labels

`<job>: <body> @<at>`, for example `build: finished code:0 @8`. A label never contains a
line break: a carriage return or line feed in a retry reason becomes one space.

## Replay

`fold` maps each job to its state: `scheduled`, `running`, `succeeded`, `failed`,
`retrying` or `cancelled`. A finished run with code 0 is `succeeded`; any other exit is
`failed`. A job with only heartbeats has no state. `fold` is total: every event is handled.

## Summary

`summary` prints one row per job: `job`, `events` (count), `last` (greatest `at`), and
`state` (the replayed state, or `-`). Rows are sorted by job name.

## Command line

    python -m jobrun show FILE [--format label|json]
    python -m jobrun count FILE
    python -m jobrun replay FILE
    python -m jobrun summary FILE

`count` prints one `kind: n` line per kind, in the order of the kind list in `--help`.

Exit status: 0 success, 1 the file cannot be read or a line is invalid, 2 usage or a bad
`JOBRUN_FORMAT`.

`JOBRUN_FORMAT` sets the default format of `show`: `label` (the default when unset or
empty) or `json`. Any other value is an error. `--format` overrides it.
