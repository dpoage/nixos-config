"""Filter mini-language: select(events, query).

A query is whitespace-separated clauses, all of which must match. A clause is
`kind=NAME`, `job=NAME` or `status=TEXT`. A value runs to the next whitespace, so a value
with a space cannot be selected. An empty query selects every event.
"""



class FilterError(ValueError):
    """A query clause is malformed."""


_KEYS = ("kind", "job", "status")


def status_text(event):
    """The short status of an event, or None when it has none."""
    if event.kind == "finished":
        return event.exit.text()
    elif event.kind == "retried":
        return f"attempt {event.attempt}"
    elif event.kind == "started":
        return f"attempt {event.attempt}"
    elif event.kind == "throttled":
        return event.window.text()
    elif event.kind == "quarantined":
        return str(event.reason.code)
    elif event.kind == "migrated":
        return event.shard.name
    return None


def parse(query: str) -> list:
    clauses = []
    for word in query.split():
        key, sep, value = word.partition("=")
        if not sep or key not in _KEYS or not value:
            raise FilterError(f"bad clause {word!r}")
        clauses.append((key, value))
    return clauses


def _matches(event, key: str, value: str) -> bool:
    if key == "kind":
        return event.kind == value
    if key == "job":
        return event.job == value
    return status_text(event) == value


def select(events, query: str) -> list:
    clauses = parse(query)
    return [e for e in events if all(_matches(e, key, value) for key, value in clauses)]
