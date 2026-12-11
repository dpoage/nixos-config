"""One row per job: its event count, the last instant it was seen, and its replayed state.

Rows are sorted by job name. A job whose events leave no state (only heartbeats) shows "-".
"""

from collections import Counter

from .replay import fold
from .table import render

HEADERS = ("job", "events", "last", "state")


def rows(events) -> list:
    seen = Counter(e.job for e in events)
    last = {}
    for e in events:
        last[e.job] = max(last.get(e.job, e.at), e.at)
    states = fold(events)
    return [(job, seen[job], last[job], states.get(job, "-")) for job in sorted(seen)]


def text(events) -> str:
    return render(HEADERS, rows(events))
