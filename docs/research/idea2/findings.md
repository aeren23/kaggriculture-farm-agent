# Idea 2: the price path is forecastable from the board plus the town drain

**Date:** 2026-08-31 · **Script:** [`price_path.py`](price_path.py)
**Input:** [`../idea1/supply_forecast.py`](../idea1/supply_forecast.py) ·
**Data:** 71 replays / 142 seats, engine 1.32.7

---

## 0. Result

**Positive skill in 44 of 48 (product × call-day × horizon) cells, against a persistence
baseline.** Strawberry — our largest premium line at 254 units — is forecastable 3 days out
with **78% less error** than assuming the price holds, and 5 days out with 66%.

| product | d10 +3d | d10 +5d | d10 +8d | worst cell |
|---|---:|---:|---:|---|
| **STRAWBERRY** | **78%** | 66% | 41% | 22% (d18, +8d) |
| WOOL | 55% | **77%** | 44% | 16% |
| MILK | 25% | 27% | 15% | **−12%** (d15, +5d) |
| MELON | 4% | 7% | 21% | **−731%** (d12, +3d) |

Skill = `1 − MAE(model)/MAE(persistence)`. Persistence — "the price stays where it is" — is
the right baseline for a price forecast; beating a sample mean would not be.

## 1. The chain, all of it observable or in the engine

```
inventory(d+1) = inventory(d) + supply_us(d) + supply_them(d) − town_drain(d)
price(d)       = kg.market_price(product, inventory(d))
```

* `inventory` and `town.unlocked_shops` are in the observation every turn.
* `supply_*` is `project_by_day` on **each visible board** — both farms are visible.
* `town_drain` is the engine's own rule: every `townShopSellInterval` (4) steps each unlocked
  shop instance consumes its products, doubled where a shop wants only one (YARN_STORE,
  PET_CAFE); every `townCenterSellInterval` (24) steps the centre takes one of each.
* the price function is **the engine's own**, never re-implemented.

Nothing here is learned. It is arithmetic over state the rules already show us.

## 2. Where it fails, and why that matters for the policy

**MELON at day 12, +3d: −731%.** The real price barely moved (persistence MAE 4) while the
model predicted a crash (MAE 35). **MILK at day 15** fails the same way at −7% / −12%. The
pattern is consistent: *when the true price is flat, the model invents movement.*

That is not a reason to discard it — it is the specification for how to use it. A policy
must act on **large predicted moves only**, and treat a small predicted move as no signal.
The failure cells are all cases where the predicted move was small enough to be noise.

Two approximations are also stated rather than buried:

* production is credited to the market on the day it is **harvested**, which holds because
  the recorded routes sell on harvest — their shed is empty at every hour of every day
  (`w3-p2-timing-lever-2026-08-26.md`);
* **shop unlocks are frozen** at the day-D set, so the projected drain is a lower bound and
  the model is biased slightly toward over-predicting gluts. That is consistent with the
  failure mode above and is the first thing to fix if the policy needs it.

## 3. Why this reopens P-3 rather than repeating it

P-3 — hold stock, release on recovery — measured **−$10,200 to −$13,797** and was closed.
Its control isolated the cause precisely: *the damage was the holding decision itself, not
the machinery*, because withheld supply is headroom the opponent sells into.

But P-3 held on a **fixed price threshold** ("stop selling below $25/$50"). It had no way to
know whether the price was about to recover or about to be flooded. **We now do**, and we
also know the opponent's incoming volume per product per day, so the two failure modes P-3
could not distinguish are now separable:

* price is low **and the opponent's flood is still coming** → sell now, do not hold;
* price is low **and their board is spent** → the town drain will lift it, holding pays.

That is a different rule, not a re-run of the same one, and it is exactly the kind of
*additive* market-order behaviour rule 10 permits: no crew, no tile, no route change, only
which turn a SELL order is issued on.

## 4. What is still unproven

Everything above is a **forecast quality** result. It says nothing yet about money. The open
question is whether acting on it beats not acting, and P-3's history says the honest default
is that it does not until measured. The next step is the smallest possible policy —
hold only on a large predicted rise with the opponent's projected inflow near zero — scored
on the opponent panel, both seats, against the unmodified route.
