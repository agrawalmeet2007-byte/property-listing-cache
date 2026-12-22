"""Single-process cache for immutable response bodies."""
from collections import OrderedDict
from threading import Event, Lock
from time import monotonic


class Cache:
    def __init__(self, capacity=256, clock=monotonic, enabled=True):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.clock = clock
        self.enabled = enabled
        self.entries = OrderedDict()
        self.loading = {}
        self.lock = Lock()
        self.counts = dict(hits=0, misses=0, waits=0, evictions=0,
                           expired=0, invalidations=0, discarded=0, bypass=0)

    def read(self, key, ttl, load):
        if not self.enabled:
            with self.lock:
                self.counts["bypass"] += 1
            return load(), "BYPASS"
        while True:
            with self.lock:
                if key in self.entries:
                    deadline, body = self.entries[key]
                    if self.clock() < deadline:
                        self.entries.move_to_end(key)
                        self.counts["hits"] += 1
                        return body, "HIT"
                    del self.entries[key]
                    self.counts["expired"] += 1

                flight = self.loading.get(key)
                if flight is None:
                    flight = self.loading[key] = Event()
                    self.counts["misses"] += 1
                    leader = True
                else:
                    self.counts["waits"] += 1
                    leader = False
            if not leader:
                flight.wait()
                continue

            try:
                body = load()
            except BaseException:
                with self.lock:
                    if self.loading.get(key) is flight:
                        del self.loading[key]
                    flight.set()
                raise

            with self.lock:
                if self.loading.get(key) is not flight:
                    self.counts["discarded"] += 1
                    continue
                del self.loading[key]
                self.entries[key] = (self.clock() + ttl, body)
                if len(self.entries) > self.capacity:
                    self.entries.popitem(last=False)
                    self.counts["evictions"] += 1
                flight.set()
                return body, "MISS"

    def write(self, listing_id, commit):
        with self.lock:
            result = commit()
            for key in set(self.entries) | set(self.loading):
                if key[0] == "detail" and key[1] != listing_id:
                    continue
                self.entries.pop(key, None)
                pending = self.loading.pop(key, None)
                if pending:
                    pending.set()
                self.counts["invalidations"] += 1
            return result

    def stats(self):
        with self.lock:
            return dict(self.counts, entries=len(self.entries), pending=len(self.loading))
