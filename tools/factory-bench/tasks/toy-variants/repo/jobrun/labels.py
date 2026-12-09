"""One-line human labels: "<job>: <body> @<at>".

A label never contains a line break: a carriage return or line feed in a retry reason
becomes one space.
"""

from .events import Cancelled, Finished, Heartbeat, Retried, Scheduled, Started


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
    return "?"
