"""Replay: fold a log into the state of each job.

fold is total: every event has a handler, and an event that changes nothing returns the state
unchanged. The result maps job -> state, in the order each job first received a state.
A job that has only heartbeats has no entry.
"""

from .events import Cancelled, Finished, Heartbeat, Migrated, Quarantined, Retried, Scheduled, Started, Throttled


def _scheduled(states, e):
    states[e.job] = "scheduled"


def _started(states, e):
    states[e.job] = "running"


def _finished(states, e):
    clean = e.exit.kind == "code" and e.exit.value == 0
    states[e.job] = "succeeded" if clean else "failed"


def _retried(states, e):
    states[e.job] = "retrying"


def _cancelled(states, e):
    states[e.job] = "cancelled"


def _throttled(states, e):
    states[e.job] = "throttled"


def _quarantined(states, e):
    states[e.job] = "quarantined"


def _migrated(states, e):
    states[e.job] = "running"


def _ignore(states, e):
    return None


_HANDLERS = {
    Scheduled: _scheduled,
    Started: _started,
    Heartbeat: _ignore,
    Finished: _finished,
    Retried: _retried,
    Cancelled: _cancelled,
    Throttled: _throttled,
    Quarantined: _quarantined,
    Migrated: _migrated,
}


def fold(events) -> dict:
    states = {}
    for event in events:
        handler = _HANDLERS.get(type(event), _ignore)
        handler(states, event)
    return states
