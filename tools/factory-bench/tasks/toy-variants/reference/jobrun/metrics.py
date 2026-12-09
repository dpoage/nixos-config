"""Counts of events by kind."""

from .events import Cancelled, Finished, Heartbeat, KINDS, Migrated, Quarantined, Retried, Scheduled, Started, Throttled


def counts(events) -> dict:
    """A count for every kind in KINDS, in KINDS order; zero when absent."""
    out = {kind: 0 for kind in KINDS}
    for event in events:
        match event:
            case Scheduled():
                out["scheduled"] += 1
            case Started():
                out["started"] += 1
            case Heartbeat():
                out["heartbeat"] += 1
            case Finished():
                out["finished"] += 1
            case Retried():
                out["retried"] += 1
            case Cancelled():
                out["cancelled"] += 1
            case Throttled():
                out["throttled"] += 1
            case Quarantined():
                out["quarantined"] += 1
            case Migrated():
                out["migrated"] += 1
            case _:
                pass
    return out
