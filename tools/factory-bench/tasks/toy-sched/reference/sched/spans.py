"""Half-open integer spans. Owned by the calendar slice."""


def covers(start, end, t):
    """True when start <= t < end."""
    return start <= t < end


def overlaps(a_start, a_end, b_start, b_end):
    """True when the half-open spans [a_start, a_end) and [b_start, b_end) share an instant."""
    return a_start < b_end and b_start < a_end
