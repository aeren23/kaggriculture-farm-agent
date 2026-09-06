# P1 — the floor is real, and its cause is the town's shop draw

**Date:** 2026-09-07 · **Closes Phase 1** of
[`step13-the-floor-is-the-game.md`](../plans/step13-the-floor-is-the-game.md) · **Redirects
Phase 3.**

---

## 0. What P1 was for

Step 13's thesis came from a field-wide correlation across 169,652 episodes: the worst bank
decile bottoms strawberry and milk at $1 while the best never goes below $120/$160, on boards
that differ by 7%. Our own row was `n = 10`. P1's job was to test the thesis on **our own live
games** before three weeks were built on someone else's statistic, and it was written so it
could kill the plan.

**It did not kill it. It found the cause, and the cause is not one of the three the plan
listed.**

## 1. The floor happens to us, in every episode

Seven live replays pulled from the episode CDN, seat resolved by `info.TeamNames`:

| episode | our bank | goods that reached $1 (first day) |
|---|---:|---|
| 104638592 | 41,503 | WOOL d14, MILK d19, STRAWBERRY d21, FERTILIZER d29 |
| 102603296 | 49,775 | WOOL d14, MILK d16, STRAWBERRY d23, FERTILIZER d29 |
| 105195389 | 62,002 | MILK d16, STRAWBERRY d20, WOOL d22, FERTILIZER d26 |
| 99411753 | 71,654 | MELON d17, MILK d17, STRAWBERRY d21, FERTILIZER d26 |
| 98047936 | 73,898 | MILK d20, MELON d20, STRAWBERRY d23 |
| 104680933 | 117,912 | WOOL d14, MILK d29 |
| 98068507 | 145,759 | WOOL d17, MELON d17 |

**Seven of seven floor at least two goods.** Our realized average price for the same good swings
by more than an order of magnitude between episodes — milk **$7 → $252**, strawberry
**$15 → $218** — and the swing tracks the bank almost perfectly.

Units we sold *while the price was already $1*: 239 strawberry and 139 milk in the worst
episode; 0 strawberry in the best two.

## 2. It is not our order sizing

The plan's first Phase-3 candidate was our own batching. **Measured, and it is already fine.**

| episode | good | orders | median size | max | units |
|---|---|---:|---:|---:|---:|
| 104638592 | STRAWBERRY | 82 | 4 | 17 | 430 |
| 104638592 | MILK | 97 | 3 | 9 | 335 |
| 105195389 | STRAWBERRY | 37 | 6 | 20 | 243 |

We sell in 3–6 unit orders spread over 37–97 separate turns. **We do not crash the price in one
go; we keep selling after it has already crashed.**

## 3. Nor is stopping enough on its own

The natural fix — hold while the price is at the floor and sell into the recovery — was checked
before being proposed, and it is much weaker than it looks:

* prices **do** recover, but only to **$26–47** for strawberry by day 27–29, against the $272
  the field realizes;
* for strawberry and milk there is **no 24-hour window in any episode where both players stopped
  selling** — both agents dump continuously;
* in the windows that do exist (wool, melon), 24 hours of quiet is worth **+$3–4**.

> **A number in this project's first draft of the finding was wrong and is corrected here.** The
> autopsy's "value lost" column priced floor-sold units at our own *best* realized price ($210
> strawberry, $252 milk) and reported **$112,670** for the worst episode. Those prices come from
> episodes that never floored; they are not available in an episode that already has. Priced at
> the peak actually reached after the floor *in that same episode*, the recoverable amount is
> about **$14,800**. Still material against a $41,503 bank, and 7.6× smaller than first stated.
> This is development rule 9 — a figure measured in one regime does not transfer to a decision in
> another.

## 4. The cause: market inventory caps exactly at CLAUDE.md's own thresholds

Reading market **inventory** rather than issued orders — a sell into an empty shed silently
shorts, so issued orders are not filled sales — the mechanism is unambiguous. Inventory above
the 10,000 baseline, end of day:

    STRAWBERRY  caps at +62  -> price $1     (CLAUDE.md's standing-oversupply threshold: 62)
    MILK        caps at +76  -> price $1     (threshold: 76)
    WOOL        caps at +59  -> price $1     (threshold: 59)

Our two best episodes are the ones where inventory stays **negative** all season: 104680933 ends
strawberry at −57 ($183), 98068507 at −118 ($211) with milk at −108 ($250).

**And that is not explained by supply.** Episodes 104638592 and 104680933 issue a
**byte-identical** strawberry sell schedule from us (0/20/139/336/430 by day 12/16/20/24/29) and
near-identical from the opponent (295 vs 296 units). One ends at $1, the other at $183.

## 5. What actually differs: the town's shop draw

Each shop demands a fixed basket. **`YARN_STORE` is the only buyer of wool**; strawberry has
four buyers, milk three. The draw is exogenous — and it is **visible in
`obs["town"]["unlocked_shops"]` from day 1.**

Our seven live episodes, sorted by bank:

| bank | STRAWBERRY buyers d10 → final | final $ | WOOL buyers | wool $ |
|---:|---|---:|---|---:|
| 41,503 | 1 → 3 | 1 | 0 → 0 | 1 |
| 49,775 | 1 → 4 | 16 | 0 → 0 | 1 |
| 62,002 | 1 → 3 | 43 | 1 → 1 | 1 |
| 71,654 | 0 → 2 | 37 | 2 → 2 | 234 |
| 73,898 | 1 → 2 | 20 | 0 → 3 | 249 |
| **117,912** | **3 → 5** | **183** | 0 → 2 | 231 |
| **145,759** | **2 → 6** | **211** | 0 → 0 | 1 |

Confirmed under a controlled design — **40 self-play episodes**, both seats running the same
build, so every difference is the draw and nothing else:

| STRAWBERRY buyers at day 10 | n | median bank | mean final price |
|---:|---:|---:|---:|
| 0 | 8 | 62,765 | 42 |
| 1 | 15 | 67,368 | 59 |
| 2 | 13 | 86,989 | 147 |
| 3 | 4 | **109,426** | 157 |

    correlation of bank with STRAWBERRY buyers at day 10 : +0.661
    correlation of bank with STRAWBERRY buyers at the end: +0.611
    correlation of bank with WOOL buyers at the end      : +0.184
    bank across seeds: p10 49,042  median 84,715  p90 121,731

**+0.661 against a $46,661 swing between a 0-buyer and a 3-buyer draw.** For comparison, the
strongest predictor in the entire 169,652-episode corpus was `price_milk_min` at +0.391, and
`tiles_planted` was +0.047.

## 6. Why this is an edge and not just an explanation

Three things have to hold for a variable to be worth trading, and all three do:

1. **It is observable early.** The day-10 count predicts bank *better* than the final count
   (+0.661 vs +0.611) — early buyers drain for longer, so the signal that matters is the one
   available in time to act on.
2. **We currently ignore it completely.** We plant the same 37 strawberry, run the same herd and
   sell the same wool whether or not anyone in town buys them.
3. **So does the field.** `reactivity_by_band.py` measured median first divergence at **turn 136
   in every rating band**, and `family_by_cut.py` found the top-100 sharing openings 86% of the
   time. These are recorded routes; they cannot react to a draw.

This is the first lever this project has found that is large, observable, unexploited by the
field, and reachable from the guard layer — the only layer whose edits have ever survived
measurement.

## 7. What P1 changes in the plan

* **Phase 3 candidate 1 (our own sell batching) is retired** — §2, already fine.
* **Phase 3 candidate 2 (endgame liquidation ordering) is weakened** — §3, worth ~$3–4 per quiet
  day.
* **Phase 3 is redirected** to *draw-conditioned selling and allocation*: read
  `unlocked_shops`, and when the buyer count for a good is low, clear that good before the glut
  forms rather than after.
* **Phase 4 is unchanged but re-ranked.** The opponent model computes the *supply* side; this
  computes the *demand* side. Headroom needs both, and the demand side is both larger and
  cheaper.
* **Phase 2's bench gate now has a second requirement:** the panel must reproduce the *draw
  distribution*, not only the bank distribution. A bench that runs one shop draw cannot measure
  a draw-conditioned policy at all.

## 8. Reproduce

    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p1_floor_autopsy.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p1_market_inventory.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p1_floor_recovery.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p1_shop_draw_live.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p1_shop_draw_selfplay.py

Replays cached in `data/external/our_replays/` (7 episodes, ~31 MB each), re-pullable from
`https://www.kaggleusercontent.com/episodes/{id}.json`.
