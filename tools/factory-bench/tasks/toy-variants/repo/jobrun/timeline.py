"""Display order: by instant, then job, then file position."""

from .codec import encode
from .labels import label


def lines(events, fmt: str) -> list:
    """One line per event: the label, or the JSON document when fmt is "json"."""
    render = encode if fmt == "json" else label
    order = sorted(range(len(events)), key=lambda i: (events[i].at, events[i].job, i))
    return [render(events[i]) for i in order]
