# Re-validation under the live `townCenterSellInterval: 24`

**Date:** 2026-08-11 · **Harness:** `docs/research/sim_town_interval_melon.py` ·
**Prompted by:** the Phase 5 canary finding that the live competition runs
`townCenterSellInterval: 24` while every prior simulation in this project silently used
the pip package's default of **12**.

> **CLAUDE.md rule 7 — measurement configuration.** Base Layer A is `agent/portfolio.py`
> **as shipped in Phase 4**, driving the shipped `agent/routing.py`; only
> `crop_targets["MELON"]` varies between candidates. Seeds **1–8**, opponents **`pass`
> and mirror self-play**, `townCenterSellInterval` ∈ **{12, 24}**, `episodeSteps` 720.
> From this document onward, **every melon-related measurement in this project must state
> the `townCenterSellInterval` it ran under** — it is now known to matter and was
> previously an unstated default.

---

## Summary

| Question | Answer |
|---|---|
| Which products does the interval affect? | **Melon only, materially.** It is the sole product whose *only* sink is the town centre. |
| Is fertilizer affected? | **No — not at all.** It is excluded from `TOWN_CENTER_PRODUCTS` entirely, so its absorption is 0 at *both* intervals. |
| Does §1.7's "always replant" still hold? | **Yes — wins all four arms.** But its margin in the contested live arm collapses to inside the seed spread. |
| Does §1.7's ~15-tile first cycle still hold? | **Yes, decisively.** Smaller positions are much worse at both intervals. |
| Do §1.3 / §1.6a's numbers change? | **No.** They are pure price-curve properties, independent of the interval. |
| Code change required? | **None.** `agent/portfolio.py` is already correct. |

---

## Q1 — Which products does `townCenterSellInterval` actually affect?

Re-derived from `kaggriculture.py` source, not from the existing docs:

```
TOWN_CENTER_PRODUCTS = [p for p in PRODUCTS if p != "FERTILIZER"]     # line 101
```

`_town_consume` has two independent blocks: a **shop** block gated on
`townShopSellInterval` (4) that iterates `town["unlocked_shops"]`, and a **town-centre**
block gated on `townCenterSellInterval` that iterates `TOWN_CENTER_PRODUCTS`. Only the
second is affected by this parameter.

| Product | Shops demanding it | In `TOWN_CENTER_PRODUCTS`? | Sink |
|---|---|---|---|
| WHEAT | BAKERY, PIZZA_SHOP, BRUNCH_SPOT, ICE_CREAM_SHOP, FARMERS_MARKET | yes | shops + centre |
| CARROT | PET_CAFE, FARMERS_MARKET | yes | shops + centre |
| TOMATO | PIZZA_SHOP, FARMERS_MARKET | yes | shops + centre |
| STRAWBERRY | BRUNCH_SPOT, ICE_CREAM_SHOP, SMOOTHIE_SHOP, FARMERS_MARKET | yes | shops + centre |
| **MELON** | **(none)** | yes | **town centre ONLY** |
| EGG | BAKERY, BRUNCH_SPOT | yes | shops + centre |
| MILK | PIZZA_SHOP, ICE_CREAM_SHOP, SMOOTHIE_SHOP | yes | shops + centre |
| WOOL | YARN_STORE | yes | shops + centre |
| **FERTILIZER** | **(none)** | **no** | **NO SINK AT ALL** |

**Melon is the only product with a town-centre-only sink**, so it is the only one whose
absorption is *halved*: **140 → 70 units per season**. Computed by replaying
`_town_consume`'s exact logic over 720 steps against `TOWN_CENTER_DEMAND_SCHEDULE`
`[(20,4),(10,2),(0,1)]`: at interval 12, 20 fires × 1 + 20 × 2 + 20 × 4 = 140; at
interval 24, 10 × 1 + 10 × 2 + 10 × 4 = 70.

**Two corrections to the task premise that prompted this work, both reported rather than
quietly worked around:**

1. **Fertilizer is not affected — the hypothesis that it is a second town-centre-only
   product is wrong.** It is excluded from `TOWN_CENTER_PRODUCTS`, so the town centre
   never consumes it at *any* interval. Its absorption is 0 in both configurations;
   halving zero is zero. §1.6a's existing claim that "nothing ever drains fertilizer
   inventory" is **confirmed correct**. Cross-checked against the live episode 91997638:
   fertilizer market inventory is **monotonically non-decreasing across all 720 steps**
   (10,000 → 10,216), i.e. it is never drained by anything.
2. **The seven shop-demanded products are *not* fully unaffected**, contrary to the
   premise that they are "governed by a different parameter". They sit in **both** blocks,
   so each loses the same 70 units of centre absorption — but as a share of their total
   it is minor (wheat −10%, milk −12%, tomato −16%, strawberry −18%, egg −19%, wool −20%),
   and wheat/egg ride a near-flat `above_func: log` curve where 70 units of absorption is
   economically irrelevant. Carrot is the one to watch at −50%, but only because the two
   shops demanding it (PET_CAFE, FARMERS_MARKET) happened not to unlock in the sampled
   episode; structurally it has shop demand, and carrot is a `0–filler` asset in §1.6
   regardless.

**Validity control — ground-truth self-check.** Melon's only sink is the town centre and
its only source is player sells, so `inventory(t) = 10000 − centre_consumed(0..t) +
player_sells(0..t)` must hold exactly. Reconstructing from live episode 91997638 at
interval 24 gives cumulative player melon sells of 126 / 148 / 204 / 221 at days
12 / 18 / 24 / 29 — consistent with our own 66 units plus a competitor holding 24–25
melon tiles, and with the market flooring at the documented +158 glut. The model
reproduces reality.

---

## Q2 — Does this change the melon decisions (§1.7)?

### Grid 1 — second-cycle policy. **"Always replant" holds: wins all four arms.**

Mean final money, 8 seeds. The interval-12 arms are a **reproduction control** and do
recover §1.7's original ranking.

| opponent | interval | **always (shipped)** | never | half-size | melon units (always/never/half) |
|---|---|---|---|---|---|
| `pass` | 12 (prior work) | **$40,464** | $31,740 | $33,801 | 114.8 / 72.0 / 85.5 |
| `pass` | **24 (LIVE)** | **$38,103** | $30,481 | $32,140 | 114.8 / 72.0 / 85.5 |
| mirror | 12 (prior work) | **$31,502** | $27,356 | $28,438 | 116.2 / 72.0 / 87.8 |
| mirror | **24 (LIVE)** | **$26,413** | $25,658 | $25,481 | 116.2 / 72.0 / 87.8 |

Health gate **clean in all 24 cells** (`postcondition_failures` and `shed_discard_events`
0 everywhere); plant losses 0 everywhere.

**The decision holds, but its margin in the contested live arm is now inside noise, and
that is the finding.** Against `pass` the halved absorption costs about $2,400 and
changes nothing about the ranking. Under **mirror contention at the live interval**,
always-replant's advantage over never-replant collapses from **+$4,146 to +$755**.
Per-seed on that tightest cell:

| seed | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | mean | wins |
|---|---|---|---|---|---|---|---|---|---|---|
| always − never | −1,570 | +2,768 | −3,414 | +423 | +171 | +2,953 | +1,920 | +2,789 | **+$755** | **6/8** |

Per-seed sd of the delta is **$2,318**, so +$755 is roughly a third of a standard
deviation — **not a separated result**. Reported as inside-noise rather than dressed up:
always-replant is still never the loser (it wins or ties every arm, and 6 of 8 seeds
here), so there is no evidence to change the decision, but the comfortable margin the
original §1.7 finding rested on is specific to the interval-12 configuration it was
measured under.

The mechanism is visible in the end-state columns: at mirror × interval 24 the melon
market finishes at a **+147 glut and a $35 price** — essentially the floor, matching the
live episode's +158 / $1. Both players' second cycles land in an already-saturated
market. Always-replant still wins because an empty tile earns nothing, which is the same
comparison §1.7's rejected headroom pre-check was missing.

### Grid 2 — first-cycle sizing. **~15 tiles holds, decisively, at both intervals.**

| opponent | interval | **15 tiles (shipped)** | 10 tiles | 6 tiles |
|---|---|---|---|---|
| `pass` | 12 | **$40,464** | $29,511 | $22,444 |
| `pass` | **24 (LIVE)** | **$38,103** | $28,024 | $21,475 |
| mirror | 12 | **$31,502** | $25,468 | $20,579 |
| mirror | **24 (LIVE)** | **$26,413** | $22,974 | $19,590 |

**A smaller position does not capture more of the reduced headroom — it just produces
less.** The hypothesis that halved absorption should favour a smaller, earlier position
is refuted in all four arms, by wide margins ($10k+ against `pass`, $3.4–6.8k under
mirror). Shrinking melon also *raises* animal losses (2.38 → 4.62 → 6.00 per episode),
since melon revenue is what funds the rest of the operation.

### §1.3's melon numbers — checked, and **not** wrong

The task anticipated that §1.3's units-to-floor and cumulative-revenue figures were
computed under the wrong interval and would need re-deriving. **They do not.**
`market.price(item, inventory)` is a pure function of inventory with no step, day or
interval term (verified by inspection and by signature). Units-to-$1-floor and
"cumulative revenue from selling N units into an untouched market" are therefore
properties of the price curve alone. Recomputed and reproduced exactly:

| N units sold | 25 | 50 | 75 | 100 | 130 | 158 |
|---|---|---|---|---|---|---|
| cumulative revenue | $6,202 | $12,098 | $17,375 | **$21,721** | $25,267 | $26,485 |
| marginal price | $244 | $225 | $194 | **$150** | $81 | **$1** |

158 units to the floor — unchanged. What the interval changes is not these numbers but
the **season-long absorption that offsets them**, which is a §1.7 quantity. The practical
consequence: total melon both players combined can sell across a season before flooring
is `absorption + 158` = **298 units at interval 12, but only 228 live**.

---

## Q3 — Does this change the fertilizer decision (§1.6a)?

**No, and it cannot** — see Q1. Fertilizer is not in `TOWN_CENTER_PRODUCTS`, so the
parameter has no path to it. §1.6a's table was re-derived from the price curve anyway and
reproduces to the dollar:

| Units sold | 50 | 100 | 200 | 300 | 400 | 500 |
|---|---|---|---|---|---|---|
| Cumulative revenue | $4,755 | $9,010 | $16,020 | **$21,030** | $24,040 | $25,052 |
| Marginal price | $90 | $80 | $60 | $40 | $20 | **$1** |

**493 units to the $1 floor** — confirmed unchanged. "Sell continuously and early" stands
on its original reasoning (a permanently-glutted good with no sink and shared headroom),
which the interval does not touch.

---

## What this does and does not settle

- **Settles:** melon is the only materially affected product; both §1.7 decisions survive
  re-validation under the live configuration; §1.3, §1.6a and the fertilizer guidance need
  no numeric correction; **no change to `agent/portfolio.py` is warranted**.
- **Does not settle:** whether always-replant is still *right* against a melon-heavy
  opponent specifically. Mirror self-play contests melon with a copy of our own posture
  table, which caps at 15 tiles; the live opponent in episode 91997638 committed **24–25
  tiles** and floored the market by day 22. §6.3's melon-race question remains open, and
  this is now the second independent line of evidence pointing at it.
- **Not investigated here, deliberately out of scope:** the herd-pacing and geese
  decisions (§2.1a) — eggs have real shop demand and are not town-centre-gated, so the
  parameter has no plausible route to them.
- **Carried forward:** every future melon measurement states its `townCenterSellInterval`.
  Local simulation still defaults to 12 unless the configuration sets 24 explicitly, so
  any harness that does not set it is measuring a game the competition is not running.
