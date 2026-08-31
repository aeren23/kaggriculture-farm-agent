# The day-9 seam idea is dead: v48's six routes are identical on melon

**Date:** 2026-09-01 · **Script:** [`../research/v48_route_profiles.py`](../research/v48_route_profiles.py)
**Killed** the proposal to feed our day-8 opponent classifier into `v48.fast_route_router`.

---

## 0. The check, and why it ran before anything was built

The proposal: `v48` carries six routes behind a router that decides at steps
88 / 120 / 153 / 185 / **216 (day 9)** using only `town.unlocked_shops` — the town, never the
opponent. Our classifier reads the opponent's **melon bucket at 99% accuracy on day 8**. The
idea was to add that to the decision.

The precondition was stated with the proposal: *our classifier reports melon, and
`agent_v48/README.md` profiles all six routes at melon 11.* If that holds, the classifier's
output cannot inform this choice. **It holds.**

## 1. The six routes, decoded as data

| route | wheat | carrot | **melon** | straw | **cow** | **sheep** | hires | land days |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| bakery_capital | 134 | 20 | **11** | 38 | **11** | **4** | 282 | 6, 10 |
| default | 134 | 20 | **11** | 41 | **11** | **4** | 282 | 6, 10 |
| farm_fast | 134 | 20 | **11** | 41 | **11** | **4** | 282 | 6, 10 |
| yarn_fast | 132 | 12 | **11** | 32 | **6** | **10** | 253 | 6, 11 |
| yarn_second | 128 | 12 | **11** | 39 | **6** | **10** | 270 | 6, 11 |
| yarn_third | 133 | 12 | **11** | 34 | **9** | **6** | 255 | 6, 11 |

| crop | min | max | verdict |
|---|---:|---:|---|
| **MELON** | 11 | 11 | **IDENTICAL** |
| TOMATO | 0 | 0 | IDENTICAL |
| WHEAT | 128 | 134 | differs by 6 |
| CARROT | 12 | 20 | differs by 8 |
| STRAWBERRY | 32 | 41 | differs by 9 |

**Verdict: the proposal as made is dead.** A melon classifier cannot choose among six routes
that plant identical melon.

## 2. What the check found that was not expected

The routes split hard on the **herd**: three at **11 cow / 4 sheep**, three at **6 cow /
10 sheep**. The axis `fast_route_router` actually selects on is **milk versus wool**, which
the route names say outright (`yarn_*`) and which explains reading `unlocked_shops`: wool's
only shop sink is YARN_STORE.

Step 216 also shows **6 distinct actions among 6 routes** — a genuine decision point, not a
nominal one.

## 3. Why the obvious rescue is also not proposed

Idea 1's forecaster predicts the opponent's **WOOL** and **MILK** supply at +38–71% skill, so
in principle "will the opponent flood wool?" beats "is YARN_STORE open?" as an input to a
milk-versus-wool choice.

Two reasons not to build it:

* **The clock is one day off.** The forecaster becomes reliable at **day 10–12**; the decision
  is at **day 9**. At day 8 its skill was marginal and at day 5 negative — the board simply
  does not exist yet.
* **It still means editing an adopted package**, which `agent_v48/README.md` lists under what
  must not be done to it, and which rule 10 exists for.

## 4. What this cost and what it bought

One script, one hour, no library modified — the routes were decoded as data, nothing executed.
It also required re-fixing two extraction defects `scan_all_routes.py` had already been fixed
for: the payload is **766 string literals** joined by implicit concatenation with an extra `(`
before the first, and reading only the first literal gives zlib a truncated stream.

The alternative was three weeks on an idea whose precondition was false.
