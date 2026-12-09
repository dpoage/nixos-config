"""Value checks shared by every constructor in the package.

Frozen: the rules here are relied on across modules. See docs/changelog.md.
"""


def is_int(value) -> bool:
    """True for an int that is not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_line(value, lo: int, hi: int) -> bool:
    """True for a str of lo to hi characters with no carriage return and no line feed."""
    return isinstance(value, str) and lo <= len(value) <= hi and "\n" not in value and "\r" not in value
