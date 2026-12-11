"""JSON codec for events.

A document is {"v", "kind", "job", "at", ...kind fields}, written compact with keys sorted.
`v` is the schema version that introduced the kind. SUPPORTED lists the versions a decoder
accepts. Every variant round-trips: decode(encode(e)) == e.
"""

import json

from .checks import is_int
from .events import Cancelled, Exit, Finished, Heartbeat, Migrated, Quarantined, Reason, Retried, Scheduled, Shard, Started, Throttled, Window

SUPPORTED = (2, 3)

# kind -> schema version that introduced it
_VERSION = {
    "scheduled": 2,
    "started": 2,
    "heartbeat": 2,
    "finished": 2,
    "retried": 2,
    "cancelled": 2,
    "throttled": 3,
    "quarantined": 3,
    "migrated": 3,
}

_ENCODERS = {}


class DecodeError(ValueError):
    """A document is not a valid event."""


def encodes(cls):
    """Register the kind-field encoder for one event class."""

    def register(fn):
        _ENCODERS[cls] = fn
        return fn

    return register


@encodes(Scheduled)
def _enc_scheduled(e):
    return {"due": e.due}


@encodes(Started)
def _enc_started(e):
    return {"attempt": e.attempt}


@encodes(Heartbeat)
def _enc_heartbeat(e):
    return {}


@encodes(Finished)
def _enc_finished(e):
    return {"exit": {"kind": e.exit.kind, "value": e.exit.value}}


@encodes(Retried)
def _enc_retried(e):
    return {"attempt": e.attempt, "reason": e.reason}


@encodes(Cancelled)
def _enc_cancelled(e):
    return {}


@encodes(Throttled)
def _enc_throttled(e):
    return {"window": {"open": e.window.open, "close": e.window.close}}


@encodes(Quarantined)
def _enc_quarantined(e):
    return {"reason": {"code": e.reason.code, "note": e.reason.note}}


@encodes(Migrated)
def _enc_migrated(e):
    return {"shard": {"name": e.shard.name, "index": e.shard.index}}


def encode(event) -> str:
    fn = _ENCODERS.get(type(event))
    if fn is None:
        raise TypeError(f"no encoder for {type(event).__name__}")
    doc = {"v": _VERSION[event.kind], "kind": event.kind, "job": event.job, "at": event.at}
    doc.update(fn(event))
    return json.dumps(doc, sort_keys=True, separators=(",", ":"))


_DECODERS = {
    "scheduled": lambda d: Scheduled(d["job"], d["at"], d["due"]),
    "started": lambda d: Started(d["job"], d["at"], d["attempt"]),
    "heartbeat": lambda d: Heartbeat(d["job"], d["at"]),
    "finished": lambda d: Finished(d["job"], d["at"], Exit(d["exit"]["kind"], d["exit"]["value"])),
    "retried": lambda d: Retried(d["job"], d["at"], d["attempt"], d["reason"]),
    "cancelled": lambda d: Cancelled(d["job"], d["at"]),
    "throttled": lambda d: Throttled(d["job"], d["at"], Window(d["window"]["open"], d["window"]["close"])),
    "quarantined": lambda d: Quarantined(d["job"], d["at"], Reason(d["reason"]["code"], d["reason"]["note"])),
    "migrated": lambda d: Migrated(d["job"], d["at"], Shard(d["shard"]["name"], d["shard"]["index"])),
}


def decode(text: str):
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise DecodeError(f"not JSON: {exc}") from exc
    if not isinstance(doc, dict):
        raise DecodeError("document must be a JSON object")
    version, kind = doc.get("v"), doc.get("kind")
    if not is_int(version) or version not in SUPPORTED:
        raise DecodeError(f"unsupported schema version {version!r}")
    if not isinstance(kind, str) or kind not in _VERSION:
        raise DecodeError(f"unknown kind {kind!r}")
    if version < _VERSION[kind]:
        raise DecodeError(f"kind {kind} needs schema version {_VERSION[kind]} or later")
    try:
        return _DECODERS[kind](doc)
    except (KeyError, TypeError, ValueError) as exc:
        raise DecodeError(f"bad {kind} document: {exc}") from exc
