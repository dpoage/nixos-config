"""Event variants of the job log.

Every class validates its fields in __post_init__, so an instance that exists is valid.
Each class names its kind in the ClassVar `kind`. KINDS lists the kinds in display order:
the six base kinds first, then the kinds added later.
A validation error is a ValueError whose message starts with the dotted name of the field at fault.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Union

from .checks import is_int, is_line

KINDS = (
    "scheduled",
    "started",
    "heartbeat",
    "finished",
    "retried",
    "cancelled",
    "throttled",
    "quarantined",
    "migrated",
)

EXIT_KINDS = ("code", "signal")

WINDOW_MAX = 3600


@dataclass(frozen=True)
class Exit:
    """How a run ended: a process code (>= 0) or a signal number (>= 1)."""

    kind: str
    value: int

    def __post_init__(self) -> None:
        if self.kind not in EXIT_KINDS:
            raise ValueError(f"exit.kind must be one of {EXIT_KINDS}, not {self.kind!r}")
        floor = 0 if self.kind == "code" else 1
        if not is_int(self.value) or self.value < floor:
            raise ValueError(f"exit.value must be an int >= {floor} for {self.kind}")

    def text(self) -> str:
        return f"{self.kind}:{self.value}"


@dataclass(frozen=True)
class Window:
    """A throttle interval: 0 <= open < close, and close - open at most WINDOW_MAX."""

    open: int
    close: int

    def __post_init__(self) -> None:
        if not is_int(self.open) or self.open < 0:
            raise ValueError("window.open must be an int >= 0")
        if not is_int(self.close) or self.close <= self.open:
            raise ValueError("window.close must be an int > window.open")
        if self.close - self.open > WINDOW_MAX:
            raise ValueError(f"window.close must be at most {WINDOW_MAX} after window.open")

    def text(self) -> str:
        return f"{self.open}-{self.close}"


@dataclass(frozen=True)
class Reason:
    """Why a job was quarantined: a code from 1 to 255 and a note of 1 to 32 characters."""

    code: int
    note: str

    def __post_init__(self) -> None:
        if not is_int(self.code) or not 1 <= self.code <= 255:
            raise ValueError("reason.code must be an int from 1 to 255")
        if not is_line(self.note, 1, 32):
            raise ValueError("reason.note must be 1 to 32 characters with no line break")


@dataclass(frozen=True)
class Shard:
    """The shard a job moved to: a name of 1 to 16 characters and an index from 0 to 15."""

    name: str
    index: int

    def __post_init__(self) -> None:
        if not is_line(self.name, 1, 16):
            raise ValueError("shard.name must be 1 to 16 characters with no line break")
        if not is_int(self.index) or not 0 <= self.index <= 15:
            raise ValueError("shard.index must be an int from 0 to 15")


@dataclass(frozen=True)
class EventBase:
    """The fields every event carries. Subclasses extend check()."""

    job: str
    at: int

    def __post_init__(self) -> None:
        self.check()

    def check(self) -> None:
        if not is_line(self.job, 1, 64):
            raise ValueError("job must be 1 to 64 characters with no line break")
        if not is_int(self.at) or self.at < 0:
            raise ValueError("at must be an int >= 0")


@dataclass(frozen=True)
class Scheduled(EventBase):
    kind: ClassVar[str] = "scheduled"
    due: int

    def check(self) -> None:
        super().check()
        if not is_int(self.due) or self.due < 0:
            raise ValueError("due must be an int >= 0")


@dataclass(frozen=True)
class Started(EventBase):
    kind: ClassVar[str] = "started"
    attempt: int

    def check(self) -> None:
        super().check()
        if not is_int(self.attempt) or self.attempt < 1:
            raise ValueError("attempt must be an int >= 1")


@dataclass(frozen=True)
class Heartbeat(EventBase):
    kind: ClassVar[str] = "heartbeat"


@dataclass(frozen=True)
class Finished(EventBase):
    kind: ClassVar[str] = "finished"
    exit: Exit

    def check(self) -> None:
        super().check()
        if not isinstance(self.exit, Exit):
            raise ValueError("exit must be an Exit")


@dataclass(frozen=True)
class Retried(EventBase):
    kind: ClassVar[str] = "retried"
    attempt: int
    reason: str

    def check(self) -> None:
        super().check()
        if not is_int(self.attempt) or self.attempt < 2:
            raise ValueError("attempt must be an int >= 2")
        if not isinstance(self.reason, str):
            raise ValueError("reason must be a str")


@dataclass(frozen=True)
class Cancelled(EventBase):
    kind: ClassVar[str] = "cancelled"


@dataclass(frozen=True)
class Throttled(EventBase):
    kind: ClassVar[str] = "throttled"
    window: Window

    def check(self) -> None:
        super().check()
        if not isinstance(self.window, Window):
            raise ValueError("window must be a Window")


@dataclass(frozen=True)
class Quarantined(EventBase):
    kind: ClassVar[str] = "quarantined"
    reason: Reason

    def check(self) -> None:
        super().check()
        if not isinstance(self.reason, Reason):
            raise ValueError("reason must be a Reason")


@dataclass(frozen=True)
class Migrated(EventBase):
    kind: ClassVar[str] = "migrated"
    shard: Shard

    def check(self) -> None:
        super().check()
        if not isinstance(self.shard, Shard):
            raise ValueError("shard must be a Shard")


Event = Union[
    Scheduled,
    Started,
    Heartbeat,
    Finished,
    Retried,
    Cancelled,
    Throttled,
    Quarantined,
    Migrated,
]
