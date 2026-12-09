"""Validation of a decoded JSON document before it becomes an event.

problems(doc) returns one message per problem; an empty list means the document has every
field its kind requires. Field values are checked later, by the event constructors.
"""

from .events import KINDS

REQUIRED = {
    "scheduled": ("due",),
    "started": ("attempt",),
    "heartbeat": (),
    "finished": ("exit",),
    "retried": ("attempt", "reason"),
    "cancelled": (),
    "throttled": ("window",),
    "quarantined": ("reason",),
    "migrated": ("shard",),
}


def problems(doc) -> list:
    if not isinstance(doc, dict):
        return ["document must be a JSON object"]
    out = [f"missing {key}" for key in ("job", "at") if key not in doc]
    kind = doc.get("kind")
    if kind not in KINDS:
        out.append(f"unknown kind {kind!r}")
        return out
    for field in REQUIRED.get(kind, ()):
        if field not in doc:
            out.append(f"missing {field} for {kind}")
    return out
