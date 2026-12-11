# jobrun

A small event log for batch jobs. Each line of a log is one JSON event; `jobrun` decodes,
labels, filters, counts, compacts, replays and summarizes them.

    python -m jobrun summary runs.jsonl
    python -m jobrun show runs.jsonl --format json

Layout:

- `jobrun/events.py`: the event classes and their validation.
- `jobrun/codec.py`: JSON encode and decode.
- `jobrun/labels.py`, `jobrun/timeline.py`: human labels and display order.
- `jobrun/severity.py`, `jobrun/metrics.py`, `jobrun/filters.py`: per-event views.
- `jobrun/retention.py`: compaction of transient events.
- `jobrun/replay.py`, `jobrun/summary.py`: per-job state and the summary table.
- `jobrun/validate.py`: checks on a decoded document before it becomes an event.
- `jobrun/store.py`, `jobrun/config.py`, `jobrun/cli.py`: files, settings, command line.
- `jobrun/checks.py`: shared value checks (frozen).

Run the tests from this directory:

    python3 -m unittest discover -s tests -t .

See `docs/reference.md` for the schema, labels, and command line, and `docs/changelog.md`
for what is frozen.
