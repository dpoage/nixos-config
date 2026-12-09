"""Retention: compaction of transient events.

A transient event is one whose kind is in TRANSIENT. For each job only the last transient
event of that job (in input order) is kept. Every other event is kept, in input order.
"""

TRANSIENT = frozenset({"heartbeat", "started", "throttled", "migrated"})


def compact(events) -> list:
    last = {}
    for i, event in enumerate(events):
        if event.kind in TRANSIENT:
            last[event.job] = i
    return [e for i, e in enumerate(events) if e.kind not in TRANSIENT or last[e.job] == i]
