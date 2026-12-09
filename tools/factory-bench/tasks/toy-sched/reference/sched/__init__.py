"""Room scheduler. See the slice brief."""

from sched.spans import covers, overlaps

MAX_OCCURRENCES = 500


class NoCapacity(Exception):
    def __init__(self, room, at):
        super().__init__(f"no capacity in room {room} at {at}")
        self.room = room
        self.at = at


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _over(occupations, cap):
    """Segments [lo, hi), ascending, where more than `cap` occupations cover the instant."""
    points = sorted({p for s, e in occupations for p in (s, e)})
    segs = []
    for lo, hi in zip(points, points[1:]):
        if sum(1 for s, e in occupations if covers(s, e, lo)) > cap:
            if segs and segs[-1][1] == lo:
                segs[-1] = (segs[-1][0], hi)
            else:
                segs.append((lo, hi))
    return segs


def _victim_key(b):
    return (b.priority, -b.start, -b.id)


class _Booking:
    def __init__(self, bid, room, start, end, priority, series, price, status):
        self.id = bid
        self.room = room
        self.start = start
        self.end = end
        self.priority = priority
        self.series = series
        self.price = price
        self.status = status


class Scheduler:
    def __init__(self, rooms):
        if not isinstance(rooms, dict) or not rooms:
            raise ValueError("rooms must be a non-empty dict")
        for name, spec in rooms.items():
            if not isinstance(name, str) or not name:
                raise ValueError("room name must be a non-empty str")
            if not (isinstance(spec, tuple) and len(spec) == 3 and all(_is_int(x) for x in spec)):
                raise ValueError(f"room {name}: value must be a tuple of three ints")
            capacity, buffer, rate = spec
            if capacity < 1:
                raise ValueError(f"room {name}: capacity must be at least 1")
            if buffer < 0:
                raise ValueError(f"room {name}: buffer must be at least 0")
            if rate < 0:
                raise ValueError(f"room {name}: rate must be at least 0")
        self._rooms = dict(rooms)
        self._bookings = {}
        self._series = {}
        self._keys = {}
        self._events = []

    # -- helpers -----------------------------------------------------------

    def _get(self, bid):
        if bid not in self._bookings:
            raise KeyError(bid)
        return self._bookings[bid]

    def _occ(self, b):
        return b.start, b.end + self._rooms[b.room][1]

    def _active(self, room):
        return [b for b in self._bookings.values() if b.room == room and b.status == "active"]

    def _settle(self):
        waiting = sorted(
            (b for b in self._bookings.values() if b.status == "waiting"),
            key=lambda b: (-b.priority, b.id),
        )
        for b in waiting:
            cap = self._rooms[b.room][0]
            occs = [self._occ(x) for x in self._active(b.room)] + [self._occ(b)]
            if not _over(occs, cap):
                b.status = "active"
                self._events.append(("promoted", b.id))

    def _validate(self, start, end, priority, key, every, count, until, skip, wait, preempt):
        if not _is_int(start):
            raise ValueError("start must be an int")
        if not _is_int(end):
            raise ValueError("end must be an int")
        if start >= end:
            raise ValueError("start must be before end")
        if not _is_int(priority) or not 0 <= priority <= 9:
            raise ValueError("priority must be an int from 0 to 9")
        if not isinstance(wait, bool):
            raise ValueError("wait must be a bool")
        if not isinstance(preempt, bool):
            raise ValueError("preempt must be a bool")
        if key is not None and (not isinstance(key, str) or not key):
            raise ValueError("key must be None or a non-empty str")
        if every is not None and (not _is_int(every) or every < 1):
            raise ValueError("every must be an int of at least 1")
        if count is not None and (not _is_int(count) or not 1 <= count <= MAX_OCCURRENCES):
            raise ValueError("count must be an int from 1 to 500")
        if until is not None and not _is_int(until):
            raise ValueError("until must be an int")
        if not isinstance(skip, (list, tuple)) or not all(_is_int(s) for s in skip):
            raise ValueError("skip must be a list or tuple of ints")
        if every is None:
            if count is not None:
                raise ValueError("count needs every")
            if until is not None:
                raise ValueError("until needs every")
            if skip:
                raise ValueError("skip needs every")
            return [start]
        if wait:
            raise ValueError("wait cannot be used with every")
        if (count is None) == (until is None):
            raise ValueError("every needs exactly one of count and until")
        if count is not None:
            return [start + k * every for k in range(count)]
        starts = []
        s = start
        while s < until:
            starts.append(s)
            if len(starts) > MAX_OCCURRENCES:
                raise ValueError("until gives more than 500 occurrences")
            s += every
        if not starts:
            raise ValueError("until must be after start")
        return starts

    # -- public ------------------------------------------------------------

    def book(self, room, start, end, *, priority=0, key=None, every=None,
             count=None, until=None, skip=(), wait=False, preempt=False):
        if room not in self._rooms:
            raise KeyError(room)
        starts = self._validate(start, end, priority, key, every, count, until, skip, wait, preempt)
        if len(set(skip)) != len(skip):
            raise ValueError("skip repeats an occurrence")
        if any(s not in starts for s in skip):
            raise ValueError("skip entry is not an occurrence start")
        skipped = set(skip)
        kept = [s for s in starts if s not in skipped]
        if not kept:
            raise ValueError("skip removes every occurrence")

        request = (room, start, end, priority, every, count, until, frozenset(skip), wait, preempt)
        if key is not None and key in self._keys:
            old, ids = self._keys[key]
            if old != request:
                raise ValueError("key was used with a different request")
            return list(ids)

        cap, buffer, rate = self._rooms[room]
        length = end - start
        extra = [(s, s + length + buffer) for s in kept]
        active = self._active(room)
        segs = _over([self._occ(b) for b in active] + extra, cap)
        first = segs[0][0] if segs else None

        taken = []
        if segs and preempt:
            gone = []
            cur = segs
            for c in sorted((b for b in active if b.priority < priority), key=_victim_key):
                if not cur:
                    break
                c_lo, c_hi = self._occ(c)
                if any(overlaps(c_lo, c_hi, lo, hi) for lo, hi in cur):
                    gone.append(c)
                    cur = _over([self._occ(b) for b in active if b not in gone] + extra, cap)
            if not cur:
                taken = gone
                segs = []

        if segs:
            if every is None and wait:
                status = "waiting"
            else:
                raise NoCapacity(room, first)
        else:
            status = "active"

        for c in taken:
            c.status = "preempted"
            self._events.append(("preempted", c.id))

        gross = len(kept) * length * rate
        price = gross * 95 // 100 if len(kept) >= 10 else gross
        sid = len(self._series) + 1
        ids = []
        for s in kept:
            bid = len(self._bookings) + 1
            self._bookings[bid] = _Booking(bid, room, s, s + length, priority, sid, price, status)
            self._events.append((status, bid))
            ids.append(bid)
        self._series[sid] = ids
        if key is not None:
            self._keys[key] = (request, tuple(ids))
        if taken:
            self._settle()
        return list(ids)

    def cancel(self, bid):
        b = self._get(bid)
        if b.status not in ("active", "waiting"):
            raise ValueError(f"booking {bid} is {b.status}")
        b.status = "cancelled"
        self._events.append(("cancelled", bid))
        self._settle()

    def cancel_series(self, bid):
        b = self._get(bid)
        live = [i for i in self._series[b.series] if self._bookings[i].status in ("active", "waiting")]
        if not live:
            raise ValueError(f"no live booking in the series of {bid}")
        for i in live:
            self._bookings[i].status = "cancelled"
            self._events.append(("cancelled", i))
        self._settle()

    def status(self, bid):
        return self._get(bid).status

    def occupancy(self, room, at):
        if room not in self._rooms:
            raise KeyError(room)
        if not _is_int(at):
            raise ValueError("at must be an int")
        return sum(1 for b in self._active(room) if covers(*self._occ(b), at))

    def waiting(self):
        return [b.id for b in sorted(
            (b for b in self._bookings.values() if b.status == "waiting"),
            key=lambda b: (-b.priority, b.id),
        )]

    def price(self, bid):
        return self._get(bid).price

    def events(self):
        return list(self._events)
