"""Severity of an event, for log filtering: info, warn or error.

A finished run is info only when it exited with code 0. A quarantine is error for a
code of 128 or more, warn below that. Retries, cancels, throttles and migrations warn.
Kinds not listed are info.
"""


def severity(event) -> str:
    kind = event.kind
    if kind == "finished":
        clean = event.exit.kind == "code" and event.exit.value == 0
        return "info" if clean else "error"
    elif kind == "quarantined":
        return "error" if event.reason.code >= 128 else "warn"
    elif kind == "retried" or kind == "cancelled" or kind == "throttled" or kind == "migrated":
        return "warn"
    else:
        return "info"
