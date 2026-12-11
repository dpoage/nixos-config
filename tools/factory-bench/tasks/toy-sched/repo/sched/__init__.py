"""Room scheduler. See the slice brief."""


class NoCapacity(Exception):
    pass


class Scheduler:
    def __init__(self, rooms: dict[str, tuple[int, int, int]]):
        raise NotImplementedError

    def book(self, room: str, start: int, end: int, *, priority: int = 0,
             key: str | None = None, every: int | None = None,
             count: int | None = None, until: int | None = None,
             skip: list[int] | tuple[int, ...] = (), wait: bool = False,
             preempt: bool = False) -> list[int]:
        raise NotImplementedError

    def cancel(self, bid: int) -> None:
        raise NotImplementedError

    def cancel_series(self, bid: int) -> None:
        raise NotImplementedError

    def status(self, bid: int) -> str:
        raise NotImplementedError

    def occupancy(self, room: str, at: int) -> int:
        raise NotImplementedError

    def waiting(self) -> list[int]:
        raise NotImplementedError

    def price(self, bid: int) -> int:
        raise NotImplementedError

    def events(self) -> list[tuple]:
        raise NotImplementedError
