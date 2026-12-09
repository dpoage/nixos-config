"""Severity of an event, for log filtering: info, warn or error.

A finished run is info only when it exited with code 0. Kinds not listed are info.
"""


def severity(event) -> str:
    kind = event.kind
    if kind == "finished":
        clean = event.exit.kind == "code" and event.exit.value == 0
        return "info" if clean else "error"
    elif kind == "retried" or kind == "cancelled":
        return "warn"
    else:
        return "info"
