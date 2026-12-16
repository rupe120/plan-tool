"""A correct solution must pass every hidden test, so a model miss is the model's miss."""

import heapq
import pathlib
import tempfile

import sandbox
from tasks import bugfix

FIXED = {
    "intervals.py": """def merge(intervals):
    out = []
    for s, e in sorted(i for i in intervals if i[0] < i[1]):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out
""",
    "cache.py": """from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl, clock):
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self._data = OrderedDict()

    def get(self, key):
        if key not in self._data:
            return None
        value, stored = self._data[key]
        if self.clock() - stored >= self.ttl:
            del self._data[key]
            return None
        self._data.move_to_end(key)
        return value

    def put(self, key, value):
        now = self.clock()
        self._data[key] = (value, now)
        self._data.move_to_end(key)
        if len(self._data) > self.capacity:
            for k in [k for k, (_, t) in self._data.items() if now - t >= self.ttl]:
                del self._data[k]
        while len(self._data) > self.capacity:
            self._data.popitem(last=False)
""",
    "money.py": """def split_bill(total_cents, weights):
    whole = sum(weights)
    parts = [divmod(total_cents * w, whole) for w in weights]
    shares = [q for q, _ in parts]
    for i in sorted(range(len(parts)), key=lambda i: (-parts[i][1], i))[:total_cents - sum(shares)]:
        shares[i] += 1
    return shares
""",
    "graph.py": """import heapq


def order(deps):
    nodes = set(deps) | {d for v in deps.values() for d in v}
    waiting = {n: set(deps.get(n, [])) for n in nodes}
    ready = [n for n in nodes if not waiting[n]]
    heapq.heapify(ready)
    out = []
    while ready:
        n = heapq.heappop(ready)
        out.append(n)
        for m in nodes:
            if n in waiting[m]:
                waiting[m].remove(n)
                if not waiting[m]:
                    heapq.heappush(ready, m)
    if len(out) != len(nodes):
        raise ValueError("cycle")
    return out
""",
}

work = pathlib.Path(tempfile.mkdtemp()).resolve()
for name, text in {**bugfix.REPO, **FIXED, "hidden_test.py": bugfix.HIDDEN}.items():
    (work / name).write_text(text)
print(sandbox.run("python -m pytest hidden_test.py -q -p no:cacheprovider", str(work))[1][-900:])
