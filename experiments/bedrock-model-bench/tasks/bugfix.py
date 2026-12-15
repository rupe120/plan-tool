"""Implementation task: repair four subtle defects against a written spec. Hidden tests score it."""

PROMPT = ("The modules in this directory do not fully meet SPEC.md. Fix every defect. Change only the "
          "source modules, keep the public signatures, and reply with a one-line summary.")

REPO = {
    "SPEC.md": """# Utilities
## merge(intervals)
Takes (start, end) pairs, half-open [start, end). Returns them merged and sorted. Intervals that
overlap OR touch are merged. Empty intervals (start == end) are dropped. The input is not mutated.
## TTLCache(capacity, ttl, clock)
LRU cache. get() counts as use. An entry is expired once clock() - stored_at >= ttl; get() returns None
for it and removes it. put() of an existing key refreshes value and timestamp. When a put() would
exceed capacity, expired entries are discarded first, and only then the least recently used.
## split_bill(total_cents, weights)
Splits an integer amount in proportion to positive integer weights. Shares are integers that sum exactly
to the total. Leftover cents go to the largest fractional remainders, ties to the earliest index.
## order(deps)
deps maps a task to the tasks it depends on. Returns every task (including ones that appear only as a
dependency), dependencies first; among ready tasks the alphabetically smallest comes first.
Raises ValueError on a cycle.
""",
    "intervals.py": """def merge(intervals):
    intervals.sort()
    out = []
    for start, end in intervals:
        if out and start < out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out
""",
    "cache.py": """from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl, clock):
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self._data = OrderedDict()

    def get(self, key):
        item = self._data.get(key)
        if item is None:
            return None
        value, stored = item
        if self.clock() - stored > self.ttl:
            del self._data[key]
            return None
        return value

    def put(self, key, value):
        self._data[key] = (value, self.clock())
        if len(self._data) > self.capacity:
            self._data.popitem(last=False)
""",
    "money.py": """def split_bill(total_cents, weights):
    whole = sum(weights)
    shares = [round(total_cents * w / whole) for w in weights]
    shares[-1] += total_cents - sum(shares)
    return shares
""",
    "graph.py": """def order(deps):
    out, seen = [], set()

    def visit(node):
        if node in seen:
            return
        seen.add(node)
        for dep in deps.get(node, []):
            visit(dep)
        out.append(node)

    for node in sorted(deps):
        visit(node)
    return out
""",
}

HIDDEN = """import pytest
from intervals import merge
from cache import TTLCache
from money import split_bill
from graph import order

def test_touch(): assert merge([(1, 2), (2, 3)]) == [(1, 3)]
def test_empty(): assert merge([(5, 5), (1, 2)]) == [(1, 2)]
def test_nomutate():
    a = [(3, 4), (1, 2)]; merge(a); assert a == [(3, 4), (1, 2)]
def test_overlap(): assert merge([(1, 5), (2, 3), (4, 8)]) == [(1, 8)]

class C:
    t = 0
    def __call__(self): return self.t

def test_boundary():
    c = C(); x = TTLCache(2, 10, c); x.put("a", 1); c.t = 10; assert x.get("a") is None
def test_lru_get():
    c = C(); x = TTLCache(2, 100, c); x.put("a", 1); x.put("b", 2); x.get("a"); x.put("c", 3)
    assert x.get("a") == 1 and x.get("b") is None
def test_lru_refresh():
    c = C(); x = TTLCache(2, 100, c); x.put("a", 1); x.put("b", 2); x.put("a", 9); x.put("c", 3)
    assert x.get("a") == 9 and x.get("b") is None
def test_expired_first():
    c = C(); x = TTLCache(2, 10, c); x.put("a", 1); c.t = 5; x.put("b", 2); c.t = 9; x.get("a"); c.t = 11; x.put("c", 3)
    assert x.get("b") == 2 and x.get("c") == 3
def test_stored_none_ok():
    c = C(); x = TTLCache(1, 10, c); x.put("a", 0); assert x.get("a") == 0

def test_split_sum(): assert split_bill(100, [1, 1, 1]) == [34, 33, 33]
def test_split_rem(): assert split_bill(10, [1, 1, 1, 1]) == [3, 3, 2, 2]
def test_split_large(): assert split_bill(5, [3, 7]) == [2, 3]
def test_split_huge():
    r = split_bill(10**18 + 1, [1, 1]); assert r == [5 * 10**17 + 1, 5 * 10**17]

def test_order(): assert order({"b": ["a"], "c": []}) == ["a", "b", "c"]
def test_ready_alpha(): assert order({"a": ["z"], "b": []}) == ["b", "z", "a"]
def test_cycle():
    with pytest.raises(ValueError): order({"a": ["b"], "b": ["a"]})
def test_self_cycle():
    with pytest.raises(ValueError): order({"a": ["a"]})
"""
