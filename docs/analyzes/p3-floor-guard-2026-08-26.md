# P-3 Floor Guard — hold instead of selling into the $1 floor: NO-GO

**Created:** 2026-08-26 · **Author:** Claude Code
**Status: NO-GO, with a clean control that isolates the cause to the holding decision
itself. One sub-effect (a large rise in animal deaths) is NOT explained — flagged rather
than attributed.** Also corrects an overstated opportunity estimate I produced earlier
in the same pass.

Code: `docs/research/p3_floor_guard.txt` · Harness: `docs/research/bench_duel.py`

---

## 1. Motivation, and the market data behind it

W-3 established that pulling sells *forward* is impossible (we never hold stock). The
mirror move remained: **stop selling into the floor, hold, release on recovery.**

Measured market trajectory (seed 7002 vs clone) confirmed the price pattern is real and
large — each premium good collapses mid-season and then recovers as the town drains:

| product | inventory vs equilibrium → price |
|---|---|
| MELON | −10 ($271) at d10 → **+159 ($1) at d18–21** → +149 ($28) by d29 |
| WOOL | +17 ($183) at d7 → **+59 ($1) at d16–18** → +26 (**$161**) by d29 |
| STRAWBERRY | ~0 ($150) to d18 → **+63 ($1) at d22–24** → +46 ($32) by d29 |

The recorded route sells on a fixed schedule that ignores price entirely, so it sells
straight into these floors. **Wool sold at day 16–18 earns $1; the same wool at day 29
earns $161.**

## 2. ⚠ The opportunity was overstated — my own error, corrected

I first sized this as "150–208 units per episode sold at ≤ $5" (worst cases WOOL 154/188
= 82%, MILK 177/346 = 51%). **Those are ORDER quantities, not executed sells.**

Direct check of the baseline's wool orders against stock at decision time:

```
t=358  order = SELL WOOL 14   shed[WOOL]=0   hand-inventory WOOL=6
t=416  order = SELL WOOL 17   shed[WOOL]=0   hand-inventory WOOL=4
```

`SELL` reads **from the shed only**. The route harvests into hand inventory and `DROP`s
in the same turn (unit actions resolve before the market queue), so the shed is non-zero
only *within* the turn — and the engine silently clamps any order larger than what
actually landed. **The route routinely orders more than it holds**, so a large share of
those "floor-priced units" never existed. The real figure is unknown and materially
smaller; suppressing such an order removes nothing.

This also caused a real bug in the first implementation: the release logic read the raw
shed, saw 0, and never released. Fixed to use `_projected_shed` (which folds in
inventories and planned drops — exactly why the shipped `_preempt_shift` uses it).
**The fix changed the outcome by $113 — i.e. it was not the binding problem.**

## 3. Result — 4 variants × 3 opponents × 4 seeds × 2 seats (96 episodes)

Market-orders only ⇒ RNG-safe ⇒ no shop-draw confound possible.

| variant | vs clone | vs closer_cleo | vs rancher_rita | `alost` (clone) |
|---|---|---|---|---:|
| baseline | **7W-1L, +789** | +29,783 | +105,230 | 14 |
| p3_floor_25 | **0W-8L, −10,200** | +24,342 | +104,086 | **36** |
| p3_floor_50 | **0W-8L, −13,797** | +17,417 | +103,264 | **42** |
| **p3_floor_0** (control) | 7W-1L, +583 | +29,943 | +104,727 | 14 |

Decomposed:

| variant | opponent | our Δ | their Δ | margin Δ |
|---|---|---:|---:|---:|
| p3_floor_25 | clone | −5,969 | **+5,020** | −10,989 |
| p3_floor_50 | clone | −7,301 | **+7,286** | −14,586 |
| p3_floor_25 | closer_cleo | −2,851 | +2,590 | −5,441 |
| p3_floor_0 | clone | −284 | −78 | −206 |

**The control does its job.** `p3_floor_0` runs the identical code path — same release
logic, same batching, same order-queue behaviour — with the threshold set below the $1
floor so it can never hold. It reproduces baseline to within noise (−206 margin, win rate
unchanged). **So the damage is caused by the holding decision itself, not by the
machinery around it.** Every deeper threshold makes it worse, monotonically.

**And withholding helps the opponent, exactly as W-1's probe predicted** — their bank
rises $5,020 / $7,286. This is the same mechanism at a smaller scale: supply we withhold
is headroom they sell into.

## 4. What is not explained

`animals_lost_unfed` rises 14 → 36 → 42 with threshold (and 16 → 28 → 47 vs
closer_cleo). **The obvious hypothesis — holding delays revenue, cash runs short, wheat
cannot be bought, herd starves — was tested and NOT confirmed.** On seed 7002 vs clone:

- shed WHEAT is **identical, day by day**, in both arms
- the cash gap peaks at only −$1,350 (day 25) and closes to **+$312 by day 29**

So the deaths are real and consistent but their mechanism is unidentified. The guard
touches only market orders for four non-feed goods and never the wheat or `PICKUP`/`FEED`
paths, so the route is indirect. **Recorded as unexplained rather than attributed to a
cause I did not verify.** It does not change the verdict — the mechanism loses on margin
independently — but it should be understood before any related design is attempted.

## 5. Conclusion

**Selling into the floor is not, in fact, a wasted opportunity we can reclaim.** The
route's schedule ignores price, but the units it appears to waste are largely
phantom orders, and deliberately holding the real ones hands the opponent more headroom
than it saves us — against every coupled opponent, at every threshold tested.

This closes the last market-side lever identified in step 9's §1.3 that did not require
new production capability:

| P-2 pull forward | dead — we never hold stock (W-3) |
|---|---|
| **P-3 hold back** | **dead — holding gifts the opponent more than it saves** |

Both directions of the timing axis are now measured and both are negative. Combined with
the volume axis (saturated) and the crew/position axis (saturated), **the guard layer of
this recorded route has no remaining degree of freedom that we have been able to find.**

## 6. Honest limits

- 4 seeds × 2 seats per cell. Enough for a decisive NO-GO given the monotonicity, the
  0W-8L flip against the primary opponent, and a clean control — not enough to
  characterise the `alost` effect.
- Thresholds tested: 0 (control), 25, 50. A much shallower threshold (e.g. ≤ $3, holding
  only literal-floor sells) was not tested and is the one variant that might avoid the
  headroom gift while still skipping worthless sales. Given the monotonic trend it is
  unlikely to be positive, but it is untested and is the cheapest remaining probe here.
- The corrected opportunity size (§2) was never re-derived on executed sells rather than
  orders. Doing so would need per-turn shed accounting; final margin was used as the only
  trustworthy metric instead.
