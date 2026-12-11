"""Settings read from the environment.

JOBRUN_FORMAT sets the default format of `show`. Unset or empty means "label". The values
are exact and case-sensitive: "label" or "json". Any other value is a SettingError.
"""

ENV = "JOBRUN_FORMAT"
FORMATS = ("label", "json")


class SettingError(ValueError):
    """An environment setting has a value that is not allowed."""


def output_format(environ) -> str:
    raw = environ.get(ENV, "")
    if raw == "":
        return "label"
    if raw in FORMATS:
        return raw
    raise SettingError(f"{ENV} must be 'label' or 'json', not {raw!r}")
