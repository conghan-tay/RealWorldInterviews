"""
=============================================================================
  COINBASE-STYLE INCREMENTAL PRACTICE HARNESS  (90-minute round simulator)
=============================================================================

HOW TO USE
----------
1. Run once to start your 90-minute timer:
       python3 coinbase_practice_harness.py

2. Implement the Store class in the SOLUTION ZONE below.

3. Re-run after each change. The harness runs the parts IN ORDER and will
   NOT show you later parts until earlier ones fully pass — just like the
   real round, where every new feature must pass WITHOUT breaking the old
   tests (no regressions).

THE PROGRESSION (mirrors your real Coinbase account):
   Part 1 : get / set / delete / update           (basic KV store)
   Part 2 : + prefix_search / contains_search       (search layer)
   Part 3 : + TTL on any key, time-aware operations (expiry layer)
   Part 4 : + scan_at(timestamp) snapshot of live keys (the 4th you ran out
            of time for — practice finishing it)

RULES YOU SHOULD IMPOSE ON YOURSELF (these are what the round grades):
   - After implementing a new part, all PRIOR parts must still pass.
   - Narrate your plan out loud before coding (anti-freeze ritual).
   - Route TTL through ONE chokepoint so search/delete don't re-check expiry.

=============================================================================
"""

import time
import os

# ----- timer state persisted to a tiny file so it survives re-runs ----------
_TIMER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".harness_start")
_LIMIT_SECONDS = 90 * 60


def _timer_banner():
    if not os.path.exists(_TIMER_FILE):
        with open(_TIMER_FILE, "w") as f:
            f.write(str(time.time()))
        start = time.time()
    else:
        with open(_TIMER_FILE) as f:
            start = float(f.read().strip())
    elapsed = time.time() - start
    remaining = _LIMIT_SECONDS - elapsed
    mins, secs = divmod(int(abs(remaining)), 60)
    sign = "" if remaining >= 0 else "-"
    state = "TIME REMAINING" if remaining >= 0 else "OVER TIME BY"
    print("=" * 70)
    print(f"  {state}: {sign}{mins:02d}:{secs:02d}   "
          f"(delete .harness_start to reset the clock)")
    print("=" * 70)


# ===========================================================================
# ===========================  SOLUTION ZONE  ===============================
# ===========================================================================
# Implement everything below. Start with Part 1 methods only; add the rest
# as you unlock each part. Delete the `raise NotImplementedError` lines as
# you go.
#
# Method signatures the tests call (DO NOT rename — the tests rely on these):
#
#   Part 1:
#     set(key, value)               -> None
#     get(key)                      -> value or None
#     delete(key)                   -> True if existed & removed, else False
#     update(key, value)            -> True if existed & updated, else False
#
#   Part 2:
#     prefix_search(prefix)         -> sorted list of matching live keys
#     contains_search(substring)    -> sorted list of live keys containing it
#
#   Part 3 (TTL): every method above gains an optional `now` timestamp arg,
#                 and set gains an optional `ttl`:
#     set(key, value, ttl=None, now=None)
#     get(key, now=None)
#     delete(key, now=None)
#     update(key, value, now=None)
#     prefix_search(prefix, now=None)
#     contains_search(substring, now=None)
#       -> a key is "live" at time `now` if it has no ttl, OR now < expiry.
#       -> expiry is computed at set-time as now + ttl.
#
#   Part 4:
#     scan_at(now)                  -> sorted list of all live keys at `now`
# ===========================================================================

class Store:
    def __init__(self):
        # key -> (value, expiry_or_None)
        self.data = {}

    # ---- Part 1 -----------------------------------------------------------
    def set(self, key, value, ttl=None, now=None):
        raise NotImplementedError("Part 1: set")

    def get(self, key, now=None):
        raise NotImplementedError("Part 1: get")

    def delete(self, key, now=None):
        raise NotImplementedError("Part 1: delete")

    def update(self, key, value, now=None):
        raise NotImplementedError("Part 1: update")

    # ---- Part 2 -----------------------------------------------------------
    def prefix_search(self, prefix, now=None):
        raise NotImplementedError("Part 2: prefix_search")

    def contains_search(self, substring, now=None):
        raise NotImplementedError("Part 2: contains_search")

    # ---- Part 4 -----------------------------------------------------------
    def scan_at(self, now):
        raise NotImplementedError("Part 4: scan_at")


# ===========================================================================
# ============================  TEST SUITE  =================================
# ===========================================================================
# You generally do NOT edit below this line. Read it to understand the spec.

class _Stop(Exception):
    pass

_failures = []

def _check(cond, label):
    if cond:
        print(f"    PASS  {label}")
    else:
        print(f"    FAIL  {label}")
        _failures.append(label)
        raise _Stop()


def part1():
    print("\n--- PART 1: basic get / set / delete / update ---")
    s = Store()
    s.set("apple", 1)
    _check(s.get("apple") == 1, "get returns set value")
    _check(s.get("missing") is None, "get missing key -> None")
    _check(s.update("apple", 2) is True, "update existing -> True")
    _check(s.get("apple") == 2, "value reflects update")
    _check(s.update("ghost", 9) is False, "update missing -> False")
    _check(s.get("ghost") is None, "failed update did not insert")
    _check(s.delete("apple") is True, "delete existing -> True")
    _check(s.get("apple") is None, "deleted key gone")
    _check(s.delete("apple") is False, "delete missing -> False")


def part2():
    print("\n--- PART 2: + prefix_search / contains_search ---")
    s = Store()
    for k in ["cat", "car", "card", "dog", "scar"]:
        s.set(k, 1)
    _check(s.prefix_search("car") == ["car", "card"], "prefix_search basic")
    _check(s.prefix_search("z") == [], "prefix_search no match -> []")
    _check(s.contains_search("car") == ["car", "card", "scar"],
           "contains_search finds substring anywhere")
    _check(s.contains_search("cat") == ["cat"], "contains_search single")
    s.delete("card")
    _check(s.prefix_search("car") == ["car"], "search reflects deletes")


def part3():
    print("\n--- PART 3: + TTL / time-aware operations ---")
    s = Store()
    s.set("temp", 1, ttl=10, now=100)      # expires at 110
    s.set("perm", 2)                        # no ttl, never expires
    _check(s.get("temp", now=105) == 1, "live before expiry")
    _check(s.get("temp", now=110) is None, "expired exactly at expiry (now>=expiry)")
    _check(s.get("temp", now=200) is None, "expired long after")
    _check(s.get("perm", now=10_000) == 2, "no-ttl key never expires")
    # search must respect TTL too (the regression trap):
    s2 = Store()
    s2.set("aa", 1, ttl=5, now=0)           # expires at 5
    s2.set("ab", 1)                          # permanent
    _check(s2.prefix_search("a", now=3) == ["aa", "ab"], "prefix sees live ttl key")
    _check(s2.prefix_search("a", now=5) == ["ab"], "prefix hides expired key")
    _check(s2.contains_search("a", now=5) == ["ab"], "contains hides expired key")
    # delete/update should also respect liveness:
    s3 = Store()
    s3.set("x", 1, ttl=5, now=0)
    _check(s3.update("x", 9, now=10) is False, "cannot update expired key")
    _check(s3.delete("x", now=10) is False, "cannot delete expired key")


def part4():
    print("\n--- PART 4: + scan_at(timestamp) snapshot ---")
    # NOTE: queried in ascending time order so that lazy expiry (if your
    # implementation deletes on read) does not affect correctness.
    s = Store()
    s.set("a", 1, ttl=10, now=0)            # expires 10
    s.set("b", 2, ttl=20, now=0)            # expires 20
    s.set("c", 3)                            # permanent
    _check(s.scan_at(0) == ["a", "b", "c"], "snapshot at set-time")
    _check(s.scan_at(5) == ["a", "b", "c"], "all live early")
    _check(s.scan_at(10) == ["b", "c"], "a expired")
    _check(s.scan_at(20) == ["c"], "a and b expired")


def main():
    _timer_banner()
    stages = [("Part 1", part1), ("Part 2", part2),
              ("Part 3", part3), ("Part 4", part4)]
    unlocked_through = 0
    for name, fn in stages:
        try:
            fn()
        except _Stop:
            print(f"\n>>> {name} has a failing test. Fix it before the next "
                  f"part unlocks.\n")
            break
        except NotImplementedError as e:
            print(f"\n>>> {name} not implemented yet ({e}). "
                  f"Implement it to continue.\n")
            break
        unlocked_through += 1
    else:
        print("\n" + "=" * 70)
        print("  ALL PARTS PASSED WITH NO REGRESSIONS. That is a clean round.")
        print("=" * 70)
        return

    print(f"Progress: {unlocked_through}/4 parts fully passing.")


if __name__ == "__main__":
    main()
