# W-1: the executor barely trades, and that starves its own planting

**Date:** 2026-08-31 · **Script:** [`../research/ga_w1_executor_diag.py`](../research/ga_w1_executor_diag.py)
**Follows** [`ga-w0-attribution-2026-08-31.md`](ga-w0-attribution-2026-08-31.md), which measured
the 4–6× executor multiplier without explaining it.
**Plan:** [`../plans/step12-reopen-search.md`](../plans/step12-reopen-search.md) W-1

---

## 0. The chain, measured end to end

Both executors run **the same portfolio** (our own shipped route's, encoded as a genome),
against an idle opponent, with identical instrumentation.

**86 of 720 turns trading → 18 `BUY_SEED` orders → 82 plantings instead of 185, and 4
strawberry instead of 33 → $38,532 instead of $173,508.**

| | island-GA executor | `agent_route` (ours) |
|---|---:|---:|
| bank | **$38,532** | **$173,508** |
| gross inflow | $63,778 | **$197,700** |
| **turns issuing market orders** | **86** | **395** |
| **`BUY_SEED` orders** | **18** | **106** |
| **plantings achieved** | **82** | **185** |
| — of which **STRAWBERRY** | **4** | **34** |

The genome allocates **33 strawberry tiles and the executor plants 4.** Strawberry is the
single largest line in the library's own revenue bound.

## 1. W-1's premise was wrong, and that is the useful half

The plan expected the executor to be losing through wasted unit-actions, and pre-committed to
instrumenting no-ops, idle turns and health. **All three came back close to ours:**

| | library | ours |
|---|---:|---:|
| acting unit-actions | 23,017 | 25,037 |
| silent no-ops | **0.9%** (203) | 0.4% (109) |
| idle (PASS) share | **18.6%** | 18.0% |
| plants lost unwatered | 18 | 1 |
| animals lost unfed | 0 | 0 |

None of that explains 4.5×. **The executor is busy and reasonably clean; it is simply not
trading.** And because `SELL`/`BUY_SEED` are *market* orders, they never pass through
`_apply_unit_action` at all — which is precisely why the unit-action instrumentation the plan
specified found nothing. The measurement that mattered was the one the plan did not name.

## 2. Two hypotheses tested and refuted along the way

* **Market-queue starvation.** The executor issues blanket `SELL` orders for every product —
  `EGG=2,997` with no geese, `CARROT=2,997` with no carrot allocated — so the obvious guess
  was that these crowd out `BUY_SEED` past the 10-order cap. **Refuted: zero orders were
  dropped past the cap, in either executor.** It reaches the cap on 31% of its 86 trading
  turns, but it has so few trading turns that the cap never binds in aggregate.
* **Shed overflow.** Both executors peak at 99–100/100 shed occupancy, so bulk-selling into a
  full shed looked like a discard channel. **Refuted: zero units discarded by the end-of-day
  drop, in either.**

## 3. What this makes W-1's fix

Not "make the executor faster" and not "waste fewer turns" — it wastes about as few as we do.
The fix is **make it trade continuously**: issue `BUY_SEED` as tiles come free rather than in
18 bulk orders a season, and sell as production arrives rather than batching into 86 turns.

That is a targeted change to order *scheduling* inside `executor.py`, not a rewrite, and it is
the file the library's author already nominates. Whether it is worth doing inside the
remaining 30 days is the next decision, and it should be taken explicitly: this is a
third-party 339-line file and W-2 stays blocked until it lands.

## 4. A correction this work forced elsewhere

Instrumenting the idle-unit tile revealed that `farm["farmer"]` is a plain `[x, y]` list, not
a dict with a `"position"` key. Reading it as `unit.get("position")` raises on a list, and an
enclosing `except Exception` swallows it.

**The same mistake silently disabled the idle-hand planter in
[`../research/idea3/bench_fourth_quadrant.py`](../research/idea3/bench_fourth_quadrant.py).**
That arm was reported as a negative result — "the guard planted almost nothing because the
route never sends a hand to the new land" — when the guard in fact **never fired once**. It
was a null test, not a measurement. The `land4` arm (−$3,987, land only, no guard) is
unaffected and stands; `land4_plant` is being re-run with the corrected read, and the
conclusion drawn from it in `the-schedule-is-the-constraint.md` §1 is withdrawn pending that
result.
