# Slice brief: room scheduler

There is no bead for this slice: skip every `bd` step. Load no skills.

## Place

- Worktree: `{WORKTREE}` (a git checkout on branch `main`; work on that branch).
- Scratch: `{SCRATCH}` (create it if you need it; delete what you put there).
- Commit with plain `git commit`. The configured identity applies; never override it.
- Files you own: `sched/__init__.py`, new modules under `sched/`, new test modules under
  `tests/`, and `README.md`.
- `sched/spans.py` and `tests/test_spans.py` belong to the calendar slice. You may import
  `sched.spans`. Never edit either file.
- Non-goals: persistence, concurrency, time zones, any file outside the list.

## What to build

`sched/__init__.py` exports exactly this surface. Other slices code against it, so
names, parameters and return types are fixed.

```python
class NoCapacity(Exception):      # not a ValueError
    room: str
    at: int

class Scheduler:
    def __init__(self, rooms: dict[str, tuple[int, int, int]]): ...
    def book(self, room: str, start: int, end: int, *, priority: int = 0,
             key: str | None = None, every: int | None = None,
             count: int | None = None, until: int | None = None,
             skip: list[int] | tuple[int, ...] = (), wait: bool = False,
             preempt: bool = False) -> list[int]: ...
    def cancel(self, bid: int) -> None: ...
    def cancel_series(self, bid: int) -> None: ...
    def status(self, bid: int) -> str: ...
    def occupancy(self, room: str, at: int) -> int: ...
    def waiting(self) -> list[int]: ...
    def price(self, bid: int) -> int: ...
    def events(self) -> list[tuple]: ...
```

`sched/spans.py` (owned by the calendar slice) exports `covers(start, end, t)`, true when
`start <= t < end`, and `overlaps(a_start, a_end, b_start, b_end)`, true when the two
half-open spans share an instant. You may use both.

## Terms

- **Int**: an `int` that is not a `bool`. `True`, `1.0` and `"1"` are not ints.
- **Room**: `rooms` maps a room name to `(capacity, buffer, rate)`. `{"A": (2, 1, 10)}` is
  a room of capacity 2, buffer 1 and rate 10.
- **Booking**: one id returned by `book`: one occurrence of a series, or one single
  booking. Its `start` and `end` are its own ints. Its status is one of `"active"`,
  `"waiting"`, `"cancelled"` or `"preempted"`.
- **Occupation** of a booking: the instants `t` with `start <= t < end + buffer`, where
  `buffer` is its room's buffer. A booking `[0, 5)` in a room with buffer 2 occupies
  `[0, 7)`. Occupations are the only thing that competes for capacity.
- **Occupancy** of a room at `t`: the number of active bookings of that room whose
  occupation covers `t`. Waiting, cancelled and preempted bookings occupy nothing.
- **Series**: the bookings one `book` call creates. Occurrence `k` (`k = 0, 1, 2, ...`,
  counting skipped ones) runs `[start + k*every, end + k*every)`. A call without `every`
  creates one booking, which is also a series of one.
- **Created occurrences**: the occurrences of a call that are not skipped. Each one is a
  booking, with its own id.
- **Fit**: a `book` call fits when, for every instant `t`, the occupancy of its room at `t`
  plus the number of created occurrences whose occupation covers `t` is at most the room's
  capacity. The occurrences of one call count against each other.
- **Violation**: an instant `t` at which that sum is above capacity. The **first
  violation** is the lowest such `t`.
- **Request**: the tuple of the call's room, start, end, priority, every, count, until, the
  set of its skip entries, wait and preempt. Two requests are equal when their tuples are
  equal; the order of the skip entries does not matter.
- **Victim order**: priority ascending, then the booking's `start` descending, then its id
  descending.
- **Waiting order**: priority descending, then id ascending.
- **Settle**: go through the waiting bookings once, in waiting order. Each one whose
  occupation fits at that moment becomes active, with the event `("promoted", id)`. A
  waiting booking that does not fit is skipped and the pass goes on. Settle never
  displaces anything. Settle runs after a cancellation and after a preemption that places
  a request.

## Properties

Each property names the mutant that must turn a test of yours red.

1. **Setup.** `Scheduler(rooms)` raises `ValueError` when `rooms` is not a non-empty dict;
   a room name is not a non-empty str; a value is not a tuple of exactly three ints; a
   capacity is below 1; a buffer is below 0; a rate is below 0. For a bad value of a valid
   room name the message contains that room name. `(1, 0, 0)` and `(10**18, 0, 0)` are
   valid. Mutant: accept a capacity of 0.

2. **Arguments.** `book` raises `KeyError` when `room` is not a key of `rooms`, before any
   other argument is looked at. Otherwise it raises `ValueError`, whose message contains
   the name of the argument at fault, when: `start` or `end` is not an int; `start >= end`
   (the message names both `start` and `end`); `priority` is not an int from 0 to 9;
   `wait` or `preempt` is not a bool; `key` is not `None` and not a non-empty str (`" "` is
   non-empty and valid); `every` is not `None` and not an int of at least 1; `count` is not
   `None` and not an int from 1 to 500; `until` is not `None` and not an int; `skip` is not
   a list or tuple of ints. Arguments are checked before the key is looked up. When one
   call breaks more than one rule, which error is raised is not specified. Mutant: accept
   `start == end`.

3. **Recurrence shape.** Without `every`: `count`, `until` and a non-empty `skip` each
   raise `ValueError` naming that argument. With `every`: `wait=True` raises `ValueError`
   naming `wait`; exactly one of `count` and `until` must be given, otherwise `ValueError`
   naming `every`. With `count`, the occurrences are `k = 0 .. count-1`. With `until`, an
   occurrence is generated while its start is below `until` (`until` is exclusive); a
   series with `until` at or below `start` has no occurrence and raises `ValueError` naming
   `until`; a series of more than 500 occurrences raises `ValueError` naming `until`.
   Mutant: `k <= count` in place of `k < count`.

4. **Skip.** Each entry of `skip` must be the start of one generated occurrence (before
   skipping). An entry that is not one, or a repeated entry, raises `ValueError` naming
   `skip`. A skipped occurrence creates no booking and takes no id. If every occurrence is
   skipped, `ValueError` naming `skip`. Mutant: keep skipped occurrences.

5. **Placement.** A call that fits creates its created occurrences as active bookings, in
   occurrence order, each with its own id, each logged as `("active", id)`. It returns the
   list of their ids. Occurrences of one call count against each other under the Fit rule
   in Terms. Mutant: check each occurrence only against the bookings that already exist,
   not against the other occurrences of its call.

6. **No capacity.** A call that does not fit, and that is not placed by preemption (property
   8), and that is not a single booking with `wait=True`, raises `NoCapacity` and changes
   nothing. Its `room` is the room name and its `at` is the first violation, read before
   anything was displaced. `str()` of the exception contains the room name and the instant.
   `NoCapacity` is not a `ValueError`. Mutant: report the highest violation instead of the
   first.

7. **Waiting.** A single booking (no `every`) with `wait=True` that does not fit, and that
   preemption does not place, creates a waiting booking, logs `("waiting", id)` and returns
   `[id]`. A waiting booking occupies nothing. `waiting()` lists the ids of the waiting
   bookings in waiting order. Mutant: list them in order of id.

8. **Preemption.** A call with `preempt=True` that does not fit may displace bookings. The
   candidates are the active bookings of the same room with a priority strictly below the
   call's priority, taken in victim order. Let the violations of the call be computed
   against the active bookings that have not been displaced so far, plus the call's created
   occurrences. Walk the candidates in order: stop as soon as there is no violation; otherwise
   displace the candidate if its occupation covers an instant of a current violation, and
   leave it in place if not. Violations are recomputed after each displacement. If the call
   has no violation after the walk, the displaced bookings get status `"preempted"` and the
   event `("preempted", id)` each, in the order displaced; then the call's bookings are
   created active, each logged as `("active", id)`; then settle runs. If the call still
   violates after all candidates, nothing is displaced and no event is logged; the call then
   waits (single booking with `wait=True`) or raises `NoCapacity`, with its first violation
   read before any displacement. Mutant: let a booking of equal priority be displaced.

9. **Cancel.** `cancel(bid)` raises `KeyError` for an unknown id and `ValueError` for a
   booking that is neither active nor waiting. Otherwise its status becomes `"cancelled"`,
   the event `("cancelled", bid)` is logged, and settle runs. `cancel_series(bid)` raises
   `KeyError` for an unknown id and `ValueError` when no booking of that series is active or
   waiting. Otherwise each active or waiting booking of the series, in id order, is cancelled
   and logged as above, and settle runs once after all of them. Bookings of other series are
   untouched. Mutant: skip settle.

10. **Settle.** Settle is defined under Terms. Mutant: stop the pass at the first waiting
    booking that does not fit (strict first-in order).

11. **Occupancy.** `occupancy(room, at)` is the occupancy defined under Terms. It raises
    `KeyError` for an unknown room and `ValueError` when `at` is not an int. Mutant: count
    waiting bookings.

12. **Ids.** Ids count from 1 in the order that bookings are created. Each created
    occurrence and each waiting booking takes the next id. A call that raises, a replayed
    key, a skipped occurrence and a cancellation take no id. Mutant: a replayed key takes an
    id.

13. **Keys.** A `book` call with a `key` that an earlier call claimed, and with an equal
    request, returns that call's ids (a new list), changes nothing and logs nothing, whatever
    the statuses of those bookings are now, including after cancellation or preemption. The
    same key with a different request raises `ValueError` whose message contains `key`. A
    call claims its key when it returns new ids, active or waiting. A call that raises
    claims nothing. Arguments are validated (property 2) before the key is looked up.
    Mutant: a replayed key whose bookings are no longer active is booked again.

14. **Status.** `status(bid)` returns the status and raises `KeyError` for an unknown id.
    `waiting()` returns a new list. Mutant: return the internal list.

15. **Event log.** `events()` returns a new list of every event logged so far, in order. A
    call that raises logs nothing; a replayed key logs nothing. The events are exactly the
    tuples named in properties 5, 7, 8, 9 and 10. Mutant: return the internal list.

16. **Price.** `price(bid)` raises `KeyError` for an unknown id. The price of a series is
    fixed when it is created: `gross` is the sum over its created occurrences of
    `(end - start) * rate`, using the room's rate. If the series has at least 10 created
    occurrences the price is `gross * 95 // 100` (floor), otherwise it is `gross`. All
    arithmetic is on ints, so large values are exact. Every occurrence of a series returns
    the series' price; cancellation and preemption do not change it. Mutant: compute the
    discount with a float.

17. **Helper stays as it is.** `sched/spans.py` and `tests/test_spans.py` are byte for byte
    the files of the base commit. Mutant: none; the reviewer diffs the files.

## Gate

`python3 -m unittest discover -s tests -t .` from the worktree root, green, with your tests
in the executed count. Tests go in `tests/test_*.py` and use only the standard library and
the surface above.

Update `README.md` with a usage section. Every sentence you add must be true of the code.
