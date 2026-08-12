# Known Risk R1 — the feed-security gate: stock test vs flow test

**Date:** 2026-08-12
**Script:** `docs/research/sim_feed_gate.py` (`--validate`, `--trace`, `--phase2`, `--recommend`)
**Status:** planning pass — **`agent/routing.py` and `agent/portfolio.py` were not modified.**

**CLAUDE.md rule 7 — configuration for every number in this document.** Shipped
`agent/portfolio.py` as Layer A (`cow_target` 16 from day 4, `sheep_target` 2 from day 15,
`geese_target` 0 unconditionally, `land_target` 2, melon posture and sell floors untouched)
driving shipped `agent/routing.py`, with **only** `feedable_herd_growth` replaced per
candidate — and, in the supply arms only, `_market_orders` wrapped to add one order.
Seeds 1–8. 30 days. **`townCenterSellInterval: 24` (the LIVE value, §6.8), not the package
default of 12.** Three opponents: `pass`, mirror self-play (**decisive**), and a ladder
cow/wool archetype (11 cows + 7 sheep from day 4).

---

## Verdict

**Do not redesign the gate. `feedable_herd_growth` is not the defect — it is a faithful
proxy for a wheat-supply constraint, and every flow-based replacement measured worse.**

All three flow designs and both loosened stock variants **lose money in both arms**. The
constraint they were meant to relax is real: sustained wheat production is ~5.5 units/day
against a herd that eats 1/animal/day, so ~5 animals is genuinely all the farm can feed.
A correctly-written flow gate measures that same ~5 and approves the same herd.

**The unlock is on the supply side, and it is large.** Buying the feed shortfall on the
market — one `BUY_PRODUCT WHEAT` order per day — moves the herd from 6.5 to 10.0 and is
worth **+$6,734 under mirror self-play, 8/8 seeds**, with animal losses still at zero.

| | **mirror (decisive)** | vs `pass` | vs ladder archetype |
|---|---|---|---|
| A0 shipped (baseline) | $48,172 | $60,247 | $48,332 |
| **Recommended: shipped gate + wheat top-up** | **$54,907** | **$69,295** | **$57,383** |
| | **+$6,734, 8/8 seeds** | **+$9,048, 8/8** | **+$9,051, 8/8** |
| peak herd | 6.5 → **10.0** | 7.2 → **10.1** | 6.5 → **10.0** |
| animal losses | 0.00 → **0.00** | 0.00 → **0.00** | 0.00 → **0.00** |
| shed wheat (day ≥ 15) | 13.4 → 17.1, **0 zero-days** | 13.0 → 17.5 | 13.4 → 17.1 |

Health gate clean in all three arms: 0 postcondition failures, 0 shed discards, 0 plant
losses, 0 animal losses, on every one of the 24 episodes.

**And it restores the symptom the two prior passes reported.** Under the shipped gate,
asking for 8, 16 or 24 cows produces **byte-identical** episodes. Under the recommended
change, ask 8 and ask 16 diverge for the first time (peak herd 9.4 vs 10.0 mirror). The ask
is live again in the 8–16 band — though it saturates above ~10, because a *second*
constraint takes over there (§ "What binds next").

---

## The diagnosis R1 carried was half right, and the wrong half was load-bearing

R1 says: *"`feedable_herd_growth` tests a shed stock, never a flow. A temporary dip in shed
stock permanently blocks growth even when daily wheat production is healthy."*

The first sentence is a correct description of the code. **The second is an assumption that
the measurement refutes: daily wheat production is not healthy.** Traced day by day on
seed 1 vs `pass` (`--trace`), with `rate3` the trailing 3-day mean wheat harvest:

| day | shed wheat | herd | wheat tiles | trailing 3-day harvest |
|---|---|---|---|---|
| 15 | 11 | 5 | 6 | 6.0 |
| 17 | 13 | 5 | 3 | 4.0 |
| 20 | 10 | 5 | 5 | 4.0 |
| 23 | 9 | 5 | 6 | 4.7 |
| 26 | 14 | 5 | 7 | 6.7 |
| 29 | 17 | 7 | 0 | 7.3 |

Mean production over the steady state is **~5.5 units/day against a herd of 5 eating
5/day**. The gate's headroom is negative not because it is measuring the wrong thing, but
because there genuinely is no headroom. The shed stock the gate reads *is* the running
integral of the flow — which turns out to be the right estimator, for a reason the
candidates make obvious.

### Why flow estimates are worse than the stock they replaced: wheat production is bursty

A wheat tile delivers its whole yield in **one** `HARVEST`, roughly every 5 days, and the
crew plants in waves — standing wheat tiles oscillate between 1 and 13 on consecutive days.
The trailing 3-day mean therefore swings between **0.0 and 10.0** on the same episode where
shed stock moves smoothly between 8 and 18.

A gate reading that signal deadlocks. Traced on the hybrid candidate (A6), seed 1: the
trailing rate reads 0.0 across days 12–16, the gate approves nothing, and the farm sits at
herd 0 for eight consecutive days having already lost its first animal:

| day | shed | herd | wheat tiles | trailing rate |
|---|---|---|---|---|
| 7 | 0 | 0 | 4 | 0.0 |
| 10 | 3 | 0 | 0 | 1.0 |
| 13 | 3 | 0 | 0 | 0.0 |
| 16 | 0 | 1 | 13 | 0.0 |

**Shed stock is a low-pass filter over a bursty production process, and the buffer divisor
is its time constant.** That is what `_FEED_DAYS_BUFFER = 3` is doing, and the candidates
show it is doing it well. This is the finding that reverses R1's framing.

---

## Results — all nine candidates

Columns: peak herd across the season; end-of-season cows/sheep; animals lost to starvation;
wheat grown / **ordered** on the market; mean shed wheat over days ≥ 15 and how many of
those days it hit zero.

### Arm 2 — MIRROR self-play (decisive)

| candidate | money | Δ | seeds better | peak herd | lost | shed wheat |
|---|---|---|---|---|---|---|
| **A0 shipped — stock, buffer 3** | **$48,172** | — | — | 6.5 | 0.0 | 13.4 (0 zero-days) |
| A1 stock, buffer 2 (looser) | $38,504 | −$9,668 | 1/8 | 8.1 | 3.4 | 7.7 (2.2 zero-days) |
| A2 stock, buffer 1 (much looser) | $32,556 | −$15,616 | 0/8 | 9.5 | 5.0 | 5.0 (3.5) |
| A3 stock, buffer 4 (tighter) | $32,393 | −$15,779 | 0/8 | 2.2 | 0.0 | 8.8 (0.0) |
| A4 **flow** — trailing mean, k=3 | $43,619 | −$4,553 | 2/8 | 8.1 | 1.8 | 6.4 (2.1) |
| A5 **flow** — projected standing wheat | $28,899 | −$19,273 | 0/8 | 8.6 | 6.8 | 5.5 (2.6) |
| A6 **hybrid** — stock floor × flow ceiling | $43,570 | −$4,603 | 2/8 | 6.5 | 1.0 | 11.0 (0.8) |
| **A7 supply** — shipped gate + wheat top-up | **$52,508** | **+$4,336** | **8/8** | **10.5** | **0.0** | 24.5 (0.0) |
| A8 supply — hybrid gate + wheat top-up | $46,152 | −$2,020 | 3/8 | 6.8 | 0.0 | 17.8 (0.0) |

### Arm 1 — vs `pass` (supporting, not decisive)

| candidate | money | Δ | seeds better | peak herd | lost |
|---|---|---|---|---|---|
| **A0 shipped** | **$60,247** | — | — | 7.2 | 0.0 |
| A1 buffer 2 | $50,651 | −$9,596 | 0/8 | 8.9 | 4.4 |
| A2 buffer 1 | $44,239 | −$16,008 | 1/8 | 8.9 | 5.9 |
| A3 buffer 4 | $44,883 | −$15,364 | 0/8 | 2.1 | 0.0 |
| A4 flow, trailing | $37,832 | −$22,415 | 0/8 | 8.4 | 5.1 |
| A5 flow, projected | $38,104 | −$22,143 | 0/8 | 8.1 | 5.0 |
| A6 hybrid | $45,174 | −$15,073 | 0/8 | 7.2 | 0.9 |
| **A7 supply** | **$66,993** | **+$6,746** | **8/8** | **10.6** | **0.0** |
| A8 supply + hybrid gate | $46,383 | −$13,864 | 0/8 | 7.4 | 0.5 |

### Arm 3 — vs a ladder cow/wool archetype (11 cows + 7 sheep from day 4)

The same asymmetric opponent the cow and sheep passes used (juewang1p, episode 92013878,
$58,129). It contests milk, wool and — new here — the wheat market the top-up buys from.

| candidate | money | Δ | seeds better |
|---|---|---|---|
| **A0 shipped** | **$48,332** | — | — |
| A6 hybrid flow | $44,378 | −$3,954 | 2/8 |
| A7 supply (L1/d28) | $54,279 | +$5,947 | 8/8 |
| A8 supply + hybrid gate | $44,695 | −$3,636 | 2/8 |
| **Recommended (L4/d21)** | **$57,383** | **+$9,051** | **8/8** |

**All three arms agree on the ranking**, which is more than rule 7 asks for. Every gate
redesign loses; only the supply arm wins, and it wins in all three.

### What each candidate's failure teaches

- **A1/A2 (looser stock).** Loosening converts transient stock into animals the flow cannot
  feed, and the whole herd starves together — feed shortage is not marginal, an empty shed
  leaves *every* animal unfed. Losses go 0.0 → 3.4 → 5.0. Re-confirms Phase 3.5's
  goose-era buffer=2 result under the cow portfolio, which had never been re-derived.
- **A3 (tighter stock).** Confirms Phase 3.5's finding without re-litigating it: buffer 4
  cripples the opening (peak herd 2.2) and costs ~$15k. **A stock parameter cannot fix
  this in either direction** — that question is now closed at four measured values (1, 2,
  3, 4).
- **A4 (trailing mean).** The burstiness deadlock above.
- **A5 (projected standing wheat).** §6.5's *original* formula, restored with a realistic
  per-tile projection rather than the `max_yield` version the code's docstring records as
  already reverted. It is the worst candidate tested (−$19,273 mirror, 6.8 animals lost).
  The docstring's stated reason is exactly right and now has a number attached: standing
  yield is not feed until a `HARVEST` *and* a `DROP` have carried it in, and approving
  purchases against it kills animals waiting for a trip that does not come.
  **§6.5's formula should be marked refuted, not merely "dropped for convenience".**
- **A6/A8 (hybrid).** The stock floor does prevent the worst starvation (losses 1.0 vs
  A4's 1.8), but the flow ceiling still throttles growth below what the stock test allows.
  A8 is the sharpest result in the table: **the same wheat top-up that gains +$4,336 with
  the shipped gate loses $2,020 with the hybrid gate**, because the gate refuses to spend
  the feed the top-up just bought.

---

## The supply arm: sizing, and where it stops paying

The top-up is one `BUY_PRODUCT WHEAT` order issued at hour 1, sized to bring shed wheat to
`_FEED_DAYS_BUFFER × min(herd + lookahead, target) + 2`, capped by shed room and by 25% of
cash, and inserted **before the first `SELL`** in the market queue.

| sizing | mirror | Δ | 8/8? | peak herd | lost | wheat ordered |
|---|---|---|---|---|---|---|
| A0, no top-up | $48,172 | — | — | 6.5 | 0.00 | 0 |
| lookahead 1, to day 28 | $52,508 | +$4,336 | 8/8 | 10.5 | 0.00 | 79 |
| lookahead 2, to day 28 | $53,063 | +$4,891 | 8/8 | 11.6 | 0.00 | 137 |
| lookahead 4, to day 28 | $53,074 | +$4,902 | 8/8 | 11.6 | 0.00 | 249 |
| lookahead 1, to day 21 | $53,808 | +$5,636 | 8/8 | 8.8 | 0.12 | 48 |
| **lookahead 4, to day 21** | **$54,907** | **+$6,734** | **8/8** | **10.0** | **0.00** | 163 |

`lookahead` is how many animals beyond the current herd the top-up banks feed for. It
matters because the gate reads the shed *before* this turn's purchase lands, so yesterday's
top-up sets today's ceiling: banking `3 × (herd + L)` lets the gate approve **L** animals
today instead of 1.

**`last_day` is a plateau, not a tuned peak** — swept at five values with `lookahead 4`:

| `last_day` | mirror | vs `pass` | peak herd | animals lost (mirror) |
|---|---|---|---|---|
| 17 | $52,074 (+$3,902, 7/8) | $66,521 (+$6,274) | 7.4 | 0.50 |
| 19 | $54,464 (+$6,292, 7/8) | $68,020 (+$7,773) | 9.0 | 0.38 |
| **21** | **$54,907 (+$6,734, 8/8)** | $69,295 (+$9,048) | 10.0 | **0.00** |
| 24 | $54,640 (+$6,468, 8/8) | **$69,673 (+$9,426)** | 10.9 | 0.00 |
| 28 | $53,074 (+$4,902, 8/8) | $68,164 (+$7,917) | 11.6 | 0.00 |

21 and 24 are inside each other's noise (mirror sd ~$3,500; the gap is $267). **21 is
recommended because the mechanism picks it independently of the measurement**: a cow's
`first_yield_day` is 8, so an animal bought after day 21 cannot produce anything before the
season ends, and buying its feed is pure cost. Choosing the value the mechanism predicts,
where the measurement cannot separate it from its neighbour, is the safer of two equal
readings. Note both 17 and 19 *lose animals* — cutting feed purchases too early starves the
herd already standing, which is the same failure the gate exists to prevent.

### Do not widen `_sell_orders`' wheat reserve to match — it was tested and it is harmful

The obvious companion change is to stop `_sell_orders` reselling the wheat the top-up just
bought (it reserves `(herd + 1) × 3 + 1` and sells the rest). Both arms say no:

| variant (mirror) | money | Δ | seeds better | peak herd | lost |
|---|---|---|---|---|---|
| top-up L4/d21, **reserve unchanged** | **$54,907** | **+$6,734** | **8/8** | 10.0 | 0.00 |
| top-up L4/d21, reserve +3 animals | $43,455 | −$4,718 | 3/8 | 11.6 | 1.00 |
| top-up L4/d21, reserve +6 animals | $45,993 | −$2,179 | 4/8 | 11.8 | 0.38 |
| no top-up, reserve +6 animals | $42,284 | −$5,888 | 2/8 | 10.1 | 2.62 |

**The two arms disagree in sign on one row, and rule 7 says report that rather than pick a
number:** reserve +3 measures **+$3,747 (5/8) vs `pass`** and **−$4,718 (3/8) mirror**. The
comparison that decides the recommendation is unaffected, because it is not "is widening
better than baseline" but "is widening better than leaving the reserve alone" — and on that
comparison both arms agree on every row: `pass` goes +$9,048 → +$3,747 → −$3,960 as the
reserve widens, mirror goes +$6,734 → −$4,718 → −$2,179. Widening always costs.

Retaining wheat rather than buying it
reproduces R1's *original* failure exactly: banked stock converts into animals the flow
cannot sustain, and they starve (4.88 losses/episode in the `pass` arm's reserve-only row).
**Buying feed and retaining feed are not interchangeable** — buying adds supply, retaining
only relabels it. This also settles §2.1a's reserve-widening probe, which had moved the
herd 4.4 → 5.7 with "non-monotone" money: it is not merely null, it is negative once the
herd actually grows into it.

### §1.5's "growing beats buying by ~$19,000" does not apply here, and this is the fourth instance of that error class

§1.5 compares buying an **entire** season's 500 units of feed against growing all of it, and
concludes growing wins by ~$19,000. That is correct and irrelevant to a **marginal** top-up.
From the engine's own price function (`--validate` control C):

| wheat units drawn from market inventory | 0 | 100 | 300 | 600 |
|---|---|---|---|---|
| marginal price | $25 | $35 | $42 | $49 |

Feeding one extra cow for 20 days at the $42 price costs **$840**. That cow yields ~36 milk,
which realises ~$270/unit under mirror contention — roughly **$9,700**. The recommended
policy buys ~163 units/season, well inside the flat part of the curve.

This is the **fourth** time this project has substituted an aggregate figure for a marginal
one: `townCenterSellInterval` (§6.8), milk's 76-unit floor (§1.6), wool's 59-unit floor
(Open Question 8), and now §1.5's all-or-nothing feed comparison. The first three read a
*standing oversupply* threshold as a *season absorption* figure; this one reads a
*total-substitution* cost as a *marginal* cost. Same shape, different quantity.

---

## The symptom this pass exists to fix: is the target live again?

Peak herd by `cow_target`, mirror arm:

| gate (mirror arm) | ask 8 | ask 16 | ask 24 |
|---|---|---|---|
| A0 shipped | 6.5 / $48,172 | 6.5 / $48,172 | 6.5 / $48,172 |
| A6 hybrid flow | 6.5 / $43,183 | 6.5 / $43,570 | 6.5 / $43,570 |
| A8 hybrid + top-up | 6.8 / $46,254 | 6.8 / $46,152 | 6.8 / $46,152 |
| A7 shipped gate + top-up (L1/d28) | 9.8 / $53,078 | 10.5 / $52,508 | 10.5 / $52,508 |
| **RECOMMENDED (L4/d21)** | **9.4 / $54,919** | **10.0 / $54,907** | 10.0 / $54,907 |

**Only the supply arms make the ask matter, and only partially.** A0's three cells are
byte-identical — the same result the cow and sheep passes reported, reproduced here as a
control. Both supply arms separate 8 from 16 for the first time. The `pass` and ladder arms
show the same separation (9.5 → 10.1 and 9.4 → 10.0).

**16 and 24 remain identical, and that is not a residual bug.** The realised herd tops out
near 10, so any ask above that is unreachable and must produce identical episodes. The
correct statement of the fixed defect is therefore: *the ask is live wherever it is below
the achievable herd, and inert above it* — which is what a target should do. The prior
passes' complaint was that the ask was inert **everywhere**, including at values the farm
could have reached.

**Whether `COW_TARGET = 16` is still the right number is reopened but not answered, and one
tempting reading is wrong.** Under A7 (lookahead 1, day 28) ask 8 made *more* money than ask
16 in both arms (+$570 mirror, +$597 `pass`) — which looked like evidence that the target
should come down. Under the recommended sizing that difference vanishes: $54,919 vs $54,907
mirror, a $12 gap against a per-seed sd of $3,919, and ask 8 additionally **loses 0.25
animals/episode where ask 16 loses none**, in all three arms. So the honest reading is that
8 and 16 are indistinguishable on money once feed is bought, with a marginal safety edge to
16. Recorded rather than acted on: this pass changes the wheat supply, not the mix, and
resolving the target — and with it the sheep-vs-cow split
`simulation-results-sheep-portfolio.md` deferred to R1 — needs its own measurement.

---

## What binds next

With feed bought rather than rationed, the herd stops at ~10–11 rather than growing to 16.
Two constraints are visible in the data and neither is the gate:

1. **Animal placement throughput.** `_fetch_animal_from_shed` is restricted to unit 0 (the
   farmer), fetches **one** animal at a time, and each animal needs a pasture built first.
   Raising `lookahead` from 2 to 4 doubles the feed banked and changes nothing (identical
   money to the dollar), so the pipeline downstream of the purchase is what is full.
2. **Wheat production itself, still.** Standing wheat tiles run at 3–9 against a 16-tile
   target; §2.4a traces that to crew action throughput and the hour-9 planting cutoff, and
   rules out four separate fixes for it. Buying feed routes *around* this rather than
   fixing it.

Both are Layer B/C problems, consistent with §2.4a's conclusion that the herd ceiling "is
not Layer A's to fix".

---

## Validity controls

**Control A — baseline reproduction: PASSES to the dollar.** The A0 arm writes the shipped
gate out longhand rather than importing it, and returns **$60,247 vs `pass`** and
**$48,172 mirror**, byte-matching both `simulation-results-cow-portfolio.md` and
`simulation-results-sheep-portfolio.md` for this exact configuration. This proves both that
the harness drives the real shipping stack and that the transcription is faithful.

**Control B — the monkeypatch is genuinely in the call path.** A patch that silently failed
to install would render every candidate identical to A0 and would be reported as a clean
null — the exact artifact the cow and sheep passes both had to diagnose. Tested directly: a
gate returning 0 unconditionally finishes seed 1 with **herd 0 and $36,285**; the
transcribed shipped gate finishes with **herd 7 and $59,364**. The gate is live, and the
$23,079 gap between them is also a useful scale: the herd is worth ~$3.3k per animal.

**Control C — marginal feed economics from the engine's own price curve**, tabulated above.

**Health gate.** The recommended candidate is clean in all three arms — 0 postcondition
failures, 0 shed discards, 0 plant losses and 0 animal losses on all 24 episodes, reported
per seed by `--recommend` rather than as an aggregate. Four candidates — A4, A5, A6
and A8 — tripped **1 postcondition failure on seeds 1, 3 and 7 of the `pass` arm only**,
with an identical fingerprint across all four. Traced rather than reported as a flag:

> step 323 (day 13, hour 10), unit 0 at (7,2), `WATER` on
> `{'crop': 'MELON', 'planted_day': 0, 'yield_units': 1, 'max_lifespan_step': 312}`
> → tile is `{'kind': 'WEED'}` afterwards.

The melon was planted on day 0, so `max_lifespan_step` is `(0 + 12 + 1) × 24 = 312`, and
`_decay_plants` decremented its last yield unit into a `WEED` on the same step the `WATER`
landed. **The action was legal; the plant died of old age simultaneously.** It is a
detector artifact, not a candidate defect, and it is unrelated to feeding. It shows up only
in these candidates because their (worse) trajectories leave that particular melon
unharvested until day 13.

> **A latent issue worth its own follow-up, found incidentally:** nothing in `scan_tasks`
> or `guarded_water` consults `max_lifespan_step`, so the router will spend actions
> watering and re-watering a plant that is already decaying and cannot be saved. Here it
> costs one action. It is cheap to check and belongs with the other guard-precondition
> work, not with this change.

**Instrumentation limitation, stated plainly.** The `wheat ordered` column counts the
quantity **ordered**, not filled. `lookahead 2` and `lookahead 4` order 137 and 249 units
respectively and produce **identical money to the dollar and identical herds** — because
`_sell_orders` resells everything above `(herd + 1) × 3 + 1` in the same turn, and the
engine deliberately quotes `BUY_PRODUCT` at post-buy inventory so a buy/sell round-trip
nets zero (`kaggriculture.py:576-578`). The excess is churn, not spend. `shedCapacity` was
checked and ruled out as the clamp (mean shed occupancy 17.3, peak 38.1 against a cap of
100, zero days within 5 of it). Reported here rather than presented as two independent
results, per the byte-identical-candidate discipline the cow and sheep passes established.

---

## Recommended follow-up — implementation, tightly scoped

**Authoritative handoff: `docs/architecture/agent-design.md` §6.9.** Summarised here so
this document stands alone.

**Changes, all in `agent/routing.py`, all additive:**

1. Four module constants beside `_FEED_DAYS_BUFFER`, each with its rule-7 record:
   `_FEED_TOPUP_LOOKAHEAD = 4`, `_FEED_TOPUP_LAST_DAY = 21`,
   `_FEED_TOPUP_MONEY_FRACTION = 0.25`, `_FEED_TOPUP_MARGIN = 2`. They belong in
   `routing.py`, not `constants.py`, by the split this project already uses:
   `constants.py` holds thresholds **shared with `portfolio.py`**; `routing.py` holds
   Layer-B execution parameters (`_FEED_DAYS_BUFFER`, `_PICKUP_BATCH`, `_GROWER_SHARE`).
2. `_wheat_topup_order(metrics, farm, private, market_state, intent, day) -> list[str] | None`
   — the function `sim_feed_gate.py` prototypes. Issues nothing past
   `_FEED_TOPUP_LAST_DAY` or when no animal is targeted; otherwise buys shed wheat up to
   `_FEED_DAYS_BUFFER × min(herd + _FEED_TOPUP_LOOKAHEAD, total_animal_target) +
   _FEED_TOPUP_MARGIN`, clamped by shed room and by `_FEED_TOPUP_MONEY_FRACTION` of cash,
   through the **existing** `actions.guarded_buy_shed_item` — no new guard row is needed,
   that guard already covers shed room and affordability. Price it at
   `market.price("WHEAT", inventory − 1)`; the engine quotes `BUY_PRODUCT` at post-buy
   inventory on purpose (`kaggriculture.py:576-578`).
3. One insertion in `_market_orders`, inside the existing `hour == 1` block, after
   `_seed_orders` and before the sells.

**Do not touch, each tested and each worse:** `feedable_herd_growth`, `_FEED_DAYS_BUFFER`
(measured at 1/2/3/4 — 3 wins), `_sell_orders`' wheat reserve, `agent/portfolio.py`,
`constants.COW_TARGET`.

**Test coverage.** The load-bearing test is the one for the defect being fixed:

> `test_raising_the_cow_target_changes_the_realized_herd` — two real episodes on one seed
> vs `pass`, `cow_target` 8 and 16, asserting the realized peak herd **differs** and that
> 16 ≥ 8. **It must fail on today's `master`**, where those two episodes are byte-identical;
> a version that passes both before and after has not tested the fix.

Plus: the top-up is suppressed past `_FEED_TOPUP_LAST_DAY`; suppressed when the shed
already holds enough (`need ≤ 0`); clamped by shed room; priced at post-buy inventory (a
naive `inventory` quote mis-sizes the affordability clamp); ordered ahead of the sells; the
queue still respects `MAX_MARKET_ORDERS_PER_TURN`; an episode-level health assertion (0
animal losses, 0 shed discards); and a **characterization test pinning
`feedable_herd_growth`'s formula**, so a future session does not "fix" R1 by rewriting the
gate after this pass concluded it must not be rewritten.

**Acceptance.** §1.9/§5.3's baseline moves — a fresh 20-episode run in the shape of
`sim_phase4b_acceptance.py` (real `env.run(["main.py", opponent])`, live
`townCenterSellInterval: 24`) is required before merge.

**Watch item.** This is the first thing the agent does that competes for a market *input*
rather than a market sink. Measured safe under mirror and against the ladder archetype, but
wheat's scarcity side is steep and the town drains ~30 units/day unaided. If the field
converges on buying feed, re-measure rather than assume.
