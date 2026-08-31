# Idea 1: the opponent's remaining supply is computable from their visible board

**Date:** 2026-08-31 · **Script:** [`supply_forecast.py`](supply_forecast.py)
**Data:** 71 replays / 142 seats from `docs/web-search/top5_replays/`, engine 1.32.7
**Approved architecture:** Graft — adopted route for production, our own opponent-aware
liquidation layer on top ([brainstorm](../../brain-storm/2026-08-31-beyond-adoption.md)).

---

## 0. Result

**From day 10 the opponent's remaining premium supply can be forecast from their board
alone, and by day 12 it beats "assume they are average" by 36–67%.** Correlations run
0.78–0.92. The forecast is **deterministic plus one scale factor per product** — a board
scan, not a learned model — so it costs microseconds inside an agent.

| product | d10 | **d12** | d15 | d20 | corr @ d12 |
|---|---:|---:|---:|---:|---:|
| STRAWBERRY | +19% | **+36%** | +35% | +41% | 0.78 |
| MELON | +46% | **+67%** | +54% | +55% | 0.92 |
| MILK | +43% | **+53%** | +70% | +56% | 0.88 |
| WOOL | +52% | **+38%** | +46% | +71% | 0.84 |

Skill = `1 − MAE/baseline_MAE`, where the baseline predicts the sample mean. Day 5 is
negative for every product and day 8 is marginal — the board simply does not exist yet,
which is exactly what should happen and is why the number is reported rather than hidden.

## 1. Why this is computable rather than predictable

Both farms are visible to both players every turn, and the tiles carry what the engine needs
to resolve production:

* `PLANT` → `crop`, `planted_day`, `yield_units`, `max_lifespan_step`
* `PASTURE`/`COOP` → `animal`, `placed_day`, `pending_care_bonus`, `yield_units`

Against the engine's own `CROPS` / `ANIMALS` tables (`first_yield_day`, `interval`,
`max_yield`, `ongoing`, `product`) the standing board determines what it will still yield.
`yield_units` is read off the tile rather than re-derived, so the accumulation rules never
have to be re-implemented.

This matters because **the market is the only state the two players share**, and roughly 100
units of standing oversupply moves strawberry from $188 to $52.

## 2. Three bugs the validation caught, all mine

The first run produced **STRAWBERRY 0.0 units at every horizon** against an actual 259 —
obviously wrong, and the reason to score a forecaster before wiring it anywhere.

1. **`max_lifespan_step` is `-1` on ongoing crops** — a sentinel meaning *no limit*. Reading
   it as a step number gave `lifespan_day = -1`, so the projection loop for STRAWBERRY and
   TOMATO never executed once. Fixed by treating negative as unbounded.
2. **`max_yield` is a lifetime cap on productions**, so productions whose scheduled day has
   already passed must be subtracted. Without this the projection double-counts spent tiles.
3. **Animals were projected at one unit per production.** They produce indefinitely while
   fed, and CARE multiplies output (measured 12 → 39 for a cow over 30 days). The tile
   exposes `pending_care_bonus`; using it closed a ~3× under-projection on MILK.

## 3. Calibration, and why it is honest

The board **ranks** opponents well before it gets their **level** right — correlation was
already 0.93 on MILK while the projection read 62 units against an actual 209. A single
scale factor per product fixes that, and it is fitted **leave-one-out**: each seat's error
is computed from a scale fitted on the other 141. That keeps the reported skill from being a
score against itself.

## 4. Limits to state whenever this is cited

* **The target over-counts.** `SELL` order volume is used as "actual selling", and orders can
  exceed what the shed holds — the same defect as the corpus's `plants_*` columns
  ([idea 4](../idea4/findings.md)). It is a sound *relative* target across seats; it is not a
  revenue figure.
* **The sample is not the ladder.** 142 seats from 71 replays of five top teams, whose own
  seats recur many times.
* **The projection cannot see future plantings**, which is precisely why days 5–8 fail. It is
  a lower bound that tightens with D.
* **A deployed version needs its scale fixed from a training set**, not fitted on the episode
  it is playing.

## 5. What this unlocks, concretely

The horizon lines up with the problem. The melon race runs **days 10–20**; our own premium
selling concentrates **days 15–30**; and [idea 4](../idea4/findings.md) showed the opponent's
melon bucket is 99% readable at **day 8**. So by day 10–12 we can hold, for each premium
product, an estimate of *how much more the opponent will push into the shared market* — which
is the one input a liquidation policy needs and the one thing a recorded route can never use.

**Next:** turn the forecast into a decision. Combine projected opponent inflow with the
town's drain rate to get a projected price path per product, then schedule our own selling
into the gaps ahead of their floods. That is Idea 2, and it now has its input.
