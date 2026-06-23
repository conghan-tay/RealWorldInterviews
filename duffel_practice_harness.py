"""
=============================================================================
  DUFFEL-STYLE DATA NORMALIZATION HARNESS  (timed round simulator)
=============================================================================

THE REAL SCENARIO (from your Duffel account):
  Two endpoints return flight data in slightly different formats. Some
  fields are missing in some records, some fields have different types,
  some use different key names. You must:
    - fetch from both sources
    - normalize every record to a single clean schema
    - NOT mutate the original data
    - sort the combined result by price (ascending)

HOW TO USE
----------
1. Run to start your 60-minute timer:
       python3 duffel_practice_harness.py
2. Implement the functions in the SOLUTION ZONE.
3. Re-run after each change. Parts run IN ORDER; later parts stay locked
   until earlier ones fully pass (no-regression discipline).

THE PROGRESSION:
  Part 1 : normalize_record(raw) -> one clean dict, never mutating input
  Part 2 : combine_and_sort(list_a, list_b) -> merged, normalized, sorted
  Part 3 : fetch_all(client) -> pull paginated data from the mock client,
           then normalize + sort (the "run a server / make requests" part)
  Part 4 : robustness -> garbage values (None, "", bad types) must not crash;
           records with no usable price sort last, original data untouched

CANONICAL SCHEMA every record must be normalized to:
    {
        "id":       str   # from "id" or "flight_id" or "ref"; "" if none
        "price":    float # from "price" or "fare" or "amount"; see Part 4
        "carrier":  str   # from "carrier" or "airline"; "" if none
        "stops":    int   # from "stops"; 0 if missing
    }

PRICE RULES (important — this is what they actually test):
    - may arrive as int, float, or numeric string ("199.50")
    - normalize to float
    - if missing / None / non-numeric / "" -> treat as price unavailable:
      use float("inf") so the record sorts to the END but is still returned
    - the original input dict must be byte-for-byte unchanged afterward

=============================================================================
"""

import time
import os
import copy

_TIMER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".duffel_start")
_LIMIT_SECONDS = 60 * 60


def _timer_banner():
    if not os.path.exists(_TIMER_FILE):
        with open(_TIMER_FILE, "w") as f:
            f.write(str(time.time()))
    with open(_TIMER_FILE) as f:
        start = float(f.read().strip())
    remaining = _LIMIT_SECONDS - (time.time() - start)
    mins, secs = divmod(int(abs(remaining)), 60)
    sign = "" if remaining >= 0 else "-"
    state = "TIME REMAINING" if remaining >= 0 else "OVER TIME BY"
    print("=" * 70)
    print(f"  {state}: {sign}{mins:02d}:{secs:02d}   "
          f"(delete .duffel_start to reset the clock)")
    print("=" * 70)


# ---------------------------------------------------------------------------
# MOCK HTTP CLIENT for Part 3. In a real round you'd call requests.get against
# a live URL; here this stand-in returns paginated pages so you can practice
# the fetch loop offline. DO NOT edit — treat it as the "server".
# ---------------------------------------------------------------------------
class MockClient:
    def __init__(self):
        self._pages = {
            1: {"data": [{"flight_id": "A1", "fare": "300", "airline": "Zeta"},
                         {"flight_id": "A2", "price": 150, "carrier": "Mu"}],
                "total_pages": 2},
            2: {"data": [{"id": "B1", "amount": 99.99, "airline": "Nu", "stops": 1},
                         {"ref": "B2", "airline": "Pi"}],   # no price field
                "total_pages": 2},
        }

    def get(self, page):
        """Returns a dict with keys: data (list), total_pages (int)."""
        return copy.deepcopy(self._pages[page])


# ===========================================================================
# ===========================  SOLUTION ZONE  ===============================
# ===========================================================================
# Signatures the tests call (do not rename):
#
#   normalize_record(raw)            -> dict in canonical schema
#   combine_and_sort(list_a, list_b) -> list[dict], normalized, price-sorted
#   fetch_all(client)                -> list[dict], normalized, price-sorted
# ===========================================================================

# CANONICAL SCHEMA every record must be normalized to:
#     {
#         "id":       str   # from "id" or "flight_id" or "ref"; "" if none
#         "price":    float # from "price" or "fare" or "amount"; see Part 4
#         "carrier":  str   # from "carrier" or "airline"; "" if none
#         "stops":    int   # from "stops"; 0 if missing
#     }
def normalize_record(raw):
    id = raw.get("id", raw.get("flight_id", raw.get("ref")))
    if id is None:
        id = ""
    try :
        id = str(id)
    except ValueError:
        id = None

    price = raw.get("price", raw.get("fare", raw.get("amount")))
    if price is None:
        price = float('inf')
    try :
        price = float(price)
    except ValueError:
        price = float('inf')

    carrier = raw.get("carrier", raw.get("airline"))
    if carrier is None:
        carrier = ""
    try :
        carrier = str(carrier)
    except ValueError:
        carrier = ""

    stops = raw.get("stops", 0)
    try:
        stops = int(stops)
    except ValueError:
        stops = 0

    return {"id" : id , "price" : price, "carrier" : carrier, "stops" : stops}


def combine_and_sort(list_a, list_b):
    combined_ls = list_a + list_b
    combined_ls_normalized = []
    for obj in combined_ls:
        combined_ls_normalized.append(normalize_record(obj))
    return sorted(combined_ls_normalized, key = lambda x : x["price"])

    
    
# self._pages = {
#             1: {"data": [{"flight_id": "A1", "fare": "300", "airline": "Zeta"},
#                          {"flight_id": "A2", "price": 150, "carrier": "Mu"}],
#                 "total_pages": 2},
#             2: {"data": [{"id": "B1", "amount": 99.99, "airline": "Nu", "stops": 1},
#                          {"ref": "B2", "airline": "Pi"}],   # no price field
#                 "total_pages": 2},
#         }


def fetch_all(client : MockClient):
    getInitialPage = client.get(1)
    totalPages = int(getInitialPage["total_pages"])
    all_data = []
    for i in range(1, totalPages + 1):
        page = client.get(i)
        data = page["data"]
        all_data = all_data + data
    
    return combine_and_sort(all_data, [])


# ===========================================================================
# ============================  TEST SUITE  =================================
# ===========================================================================

class _Stop(Exception):
    pass

def _check(cond, label):
    if cond:
        print(f"    PASS  {label}")
    else:
        print(f"    FAIL  {label}")
        raise _Stop()


def part1():
    print("\n--- PART 1: normalize_record (schema + no mutation) ---")
    raw = {"flight_id": "X1", "fare": "199.50", "airline": "Acme"}
    original = copy.deepcopy(raw)
    out = normalize_record(raw)
    _check(out["id"] == "X1", "id pulled from flight_id")
    _check(isinstance(out["price"], float) and out["price"] == 199.5,
           "price coerced from numeric string to float")
    _check(out["carrier"] == "Acme", "carrier pulled from airline")
    _check(out["stops"] == 0, "stops defaults to 0 when missing")
    _check(raw == original, "original input NOT mutated")

    raw2 = {"id": "Y1", "price": 50, "carrier": "Beta", "stops": 2}
    out2 = normalize_record(raw2)
    _check(out2["id"] == "Y1", "id pulled from id")
    _check(out2["price"] == 50.0 and isinstance(out2["price"], float),
           "int price -> float")
    _check(out2["stops"] == 2, "stops preserved when present")

    raw3 = {"ref": "Z1", "airline": "Gamma"}    # no price at all
    out3 = normalize_record(raw3)
    _check(out3["id"] == "Z1", "id falls back to ref")
    _check(out3["price"] == float("inf"), "missing price -> inf (sorts last)")


def part2():
    print("\n--- PART 2: combine_and_sort ---")
    a = [{"id": "1", "price": 300, "carrier": "A"},
         {"id": "2", "price": 100, "carrier": "B"}]
    b = [{"flight_id": "3", "fare": "200", "airline": "C"}]
    a_copy, b_copy = copy.deepcopy(a), copy.deepcopy(b)
    out = combine_and_sort(a, b)
    _check([r["id"] for r in out] == ["2", "3", "1"], "merged & sorted by price asc")
    _check(all(isinstance(r["price"], float) for r in out), "all prices float")
    _check(a == a_copy and b == b_copy, "neither input list mutated")


def part3():
    print("\n--- PART 3: fetch_all from mock client ---")
    client = MockClient()
    out = fetch_all(client)
    ids = [r["id"] for r in out]
    _check(len(out) == 4, "all 4 records across 2 pages fetched")
    # prices: A2=150, A1=300, B1=99.99, B2=inf  -> sorted: B1, A2, A1, B2
    _check(ids == ["B1", "A2", "A1", "B2"], "fetched, normalized, sorted by price")
    _check(out[-1]["id"] == "B2" and out[-1]["price"] == float("inf"),
           "priceless record sorts last")


def part4():
    print("\n--- PART 4: robustness against garbage ---")
    garbage = [
        {"id": "G1", "price": None, "carrier": "A"},      # None price
        {"id": "G2", "price": "", "carrier": "B"},        # empty string
        {"id": "G3", "price": "not_a_number", "carrier": "C"},  # junk string
        {"id": "G4", "price": "75.5", "carrier": "D"},    # valid string
        {"id": "G5", "price": 10, "carrier": "E"},        # valid int
    ]
    snapshot = copy.deepcopy(garbage)
    out = combine_and_sort(garbage, [])
    ids = [r["id"] for r in out]
    _check(ids[:2] == ["G5", "G4"], "valid prices sort first (10, 75.5)")
    _check(set(ids[2:]) == {"G1", "G2", "G3"}, "all junk-price records sort last")
    _check(all(r["price"] == float("inf") for r in out if r["id"] in {"G1","G2","G3"}),
           "junk prices normalized to inf, not crashing")
    _check(garbage == snapshot, "garbage input untouched after processing")


def main():
    _timer_banner()
    stages = [("Part 1", part1), ("Part 2", part2),
              ("Part 3", part3), ("Part 4", part4)]
    passed = 0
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
        passed += 1
    else:
        print("\n" + "=" * 70)
        print("  ALL PARTS PASSED WITH NO REGRESSIONS. Clean normalization round.")
        print("=" * 70)
        return
    print(f"Progress: {passed}/4 parts fully passing.")


if __name__ == "__main__":
    main()
