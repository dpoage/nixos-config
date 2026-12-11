"""Log files: one JSON document per line. Blank lines are skipped.

Frozen: see docs/changelog.md.
"""

from pathlib import Path

from .codec import DecodeError, decode, encode


class FileError(Exception):
    """The log cannot be read or a line is not a valid event."""


def loads(text: str) -> list:
    events = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            events.append(decode(line))
        except DecodeError as exc:
            raise FileError(f"line {number}: {exc}") from exc
    return events


def dumps(events) -> str:
    return "".join(encode(e) + "\n" for e in events)


def load(path) -> list:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise FileError(f"{path}: {exc}") from exc
    return loads(text)
