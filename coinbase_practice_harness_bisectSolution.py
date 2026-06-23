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
from collections import deque
import bisect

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

class TrieNode:
    def __init__(self):
        self.word = None
        self.children: dict[str, "TrieNode"] = {}
        self.end = False

class Trie:
    def __init__(self):
        self.root = TrieNode()

    def remove(self, word) -> bool:
        def _delete(node : TrieNode, word: str, index : int) -> bool:
            if index == len(word):
                if not node.end:
                    return False
                node.end = False
                return len(node.children) == 0
            c = word[index]
            if c not in node.children:
                return False
            should_delete = _delete(node.children[c], word, index + 1)
            if should_delete:
                del node.children[c]
                return not node.end and len(node.children) == 0
            return False

        return _delete(self.root, word, 0)

    def add(self, word):
        node = self.root
        for character in word:
            if character not in node.children:
                new_node = TrieNode()
                new_node.word = character
                node.children[character] = new_node
                node = new_node
            else :
                node = node.children[character]
        node.end = True

    # ["cat", "car", "card", "dog", "scar"]
    # "z"
    def prefix_search(self, word : str) -> list[str]:
        node = self.root
        results : list[str] = []
        for character in word:
            if character not in node.children:
                return []
            node = node.children[character]
        
        if node.end:
            results.append(word)

        def dfs(currentNode : TrieNode, prefix):
            nonlocal results
            if currentNode.end:
                results.append(prefix + currentNode.word)
            for c in currentNode.children.values():
                dfs(c, prefix + currentNode.word)

        for c in node.children.values():  
            dfs(c, word)

        return results

class Node:
    def __init__(self, expiry):
        self.ls = []
        self.expiry = expiry
        self.left = None
        self.right = None

class BST:
    @staticmethod
    def insert(root : Node, expiry, key):

        def __search(node):
            nonlocal expiry
            nonlocal key

            if node.expiry == expiry:
                node.ls.append(key)
                return
            if expiry > node.expiry:
                if not node.right:
                    node.right = Node(expiry)
                    node.right.ls.append(key)
                    return
                __search(node.right)
                return
            if not node.left:
                node.left = Node(expiry)
                node.left.ls.append(key)
                return
            __search(node.left)
            return

        __search(root)
    
    @staticmethod
    def getNodesGreaterThanExpiry(root : Node, expiry) -> list[str]:
        result = []

        def traverse(node : Node):
            nonlocal expiry
            if not node:
                return
            if node.expiry > expiry:
                traverse(node.left)
                result.extend(node.ls)
                traverse(node.right)
            else:
                traverse(node.right)

        traverse(root)
        return result

class Store:
    def __init__(self):
        # key -> (value, expiry_or_None)
        self.data = {}
        self.expiry = {}
        self.expiryTree = None
        self.insortLs = []
        self.trie = Trie()

    # ---- Part 1 -----------------------------------------------------------
    def set(self, key, value, ttl=None, now=None):
        self.data[key] = value
        expiryTime = float('inf')
        if ttl is not None and now is not None:
            expiryTime = now + ttl
            self.expiry[key] = expiryTime

        bisect.insort(self.insortLs, (expiryTime, key), key = lambda x : x[0])

        if not self.expiryTree:
            self.expiryTree = Node(expiryTime)
            self.expiryTree.ls.append(key)
        else:
            BST.insert(self.expiryTree, expiryTime, key)
        self.trie.add(key)

    def get(self, key, now=None):
        d = self.data.get(key, None)
        exp = self.expiry.get(key, None)
        if d is None or (exp is not None and now >= exp):
            return None
        return d

    def delete(self, key, now=None):
        exp = self.expiry.get(key, None)
        if now and exp and now >= exp:
            return False
        self.trie.remove(key)
        if key in self.data:
            del self.data[key]
            return True
        return False


    def update(self, key, value, now=None):
        exp = self.expiry.get(key, None)
        if now and exp and now >= exp:
            return False
        if key in self.data:
            self.data[key] = value
            return True
        return False

    # ---- Part 2 -----------------------------------------------------------
    def prefix_search(self, prefix, now=None):
        ls = self.trie.prefix_search(prefix)
        result = []
        for key in ls:
            exp = self.expiry.get(key, None)
            if now and exp and now >= exp:
                continue
            result.append(key)
        return result

    def contains_search(self, substring, now=None):
        ls = [word for word in self.data if substring in word]
        result = []
        for key in ls:
            exp = self.expiry.get(key, None)
            if now and exp and now >= exp:
                continue
            result.append(key)
        return result

    #_check(s.scan_at(0) == ["a", "b", "c"], "snapshot at set-time")
    # ---- Part 4 -----------------------------------------------------------
    def scan_at(self, now):
        #result = BST.getNodesGreaterThanExpiry(self.expiryTree, now)
        result = []

        start_index = bisect.bisect_right(self.insortLs, now, key = lambda item : item[0])
        for i in range(start_index, len(self.insortLs)) :
            result.append(self.insortLs[i][1])

        print(f"snapshot result {result}")
        return result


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
    if _failures:
        print(f"Failed check:  {_failures[0]}")


if __name__ == "__main__":
    main()
