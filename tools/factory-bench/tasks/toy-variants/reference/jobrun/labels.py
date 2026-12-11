"""One-line human labels: "<job>: <body> @<at>".

A label never contains a line break: a carriage return or line feed in a retry reason
becomes one space. Shard names and quarantine notes are already line-free.
"""

from .events import Cancelled, Finished, Heartbeat, Migrated, Quarantined, Retried, Scheduled, Started, Throttled


def label(event) -> str:
    return f"{event.job}: {_body(event)} @{event.at}"


def _body(event) -> str:
    if isinstance(event, Scheduled):
        return f"scheduled due {event.due}"
    if isinstance(event, Started):
        return f"started attempt {event.attempt}"
    if isinstance(event, Heartbeat):
        return "heartbeat"
    if isinstance(event, Finished):
        return f"finished {event.exit.text()}"
    if isinstance(event, Retried):
        reason = event.reason.replace("\r", " ").replace("\n", " ")
        return f"retried attempt {event.attempt}: {reason}"
    if isinstance(event, Cancelled):
        return "cancelled"
    if isinstance(event, Throttled):
        return f"throttled {event.window.text()}"
    if isinstance(event, Quarantined):
        return f"quarantined code {event.reason.code} ({event.reason.note})"
    if isinstance(event, Migrated):
        return f"migrated to {event.shard.name}#{event.shard.index}"
    return "?"
