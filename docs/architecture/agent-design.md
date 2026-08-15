# Agent Design — kaggriculture-farm-agent

> **This is the implementation document.** It is the design the code follows, not a
> survey of options. Where a question was already settled by
> `docs/research/strategy-analysis-critique.md` (which independently read and
> benchmarked `kaggle_environments/envs/kaggriculture/kaggriculture.py`), the answer is
> stated here as a decision, with the source finding cited.
>
> **Source precedence, applied throughout:** engine source > critique
> (`strategy-analysis-critique.md`) > corrected mechanics doc
> (`docs/game/kaggriculture-how-to-play.md`) > first-pass research
> (`strategy-analysis.md`). The first-pass analysis is superseded on the crop portfolio
> (§4.1 of the critique), on search feasibility (§2.2), on the sell-latency assumption
> (§4.7), and on the endgame risk dial (§4.4). Those reversals are not presented as open
> options below.
>
> Companion documents: `docs/spec.md` (goals, scoring, hardware — source of truth),
> `CLAUDE.md` (project rules incl. the scoped OCP/DIP exception), `docs/state.md`
> (current status).

---

## 1. Portfolio Strategy

### 1.1 The decision in one paragraph

> **⚠ Corrected 2026-08-11 — "geese are the business" is refuted; cows are.** The
> paragraph below reasons entirely from the *price curve's shape* (egg is un-crashable)
> and never from its *level* (egg's $50 base is the lowest of any animal product) or from
> how fast the town drains each good. Measured: at the same achievable herd size a cow
> returns ~4× a goose, and a cow portfolio beats the geese one by **+$21,759 on 8/8
> seeds** under mirror self-play. The un-crashability argument is *true and irrelevant* —
> egg's price barely falls, but it barely falls from a low base, while milk's supposedly
> fragile 76-unit floor is never reached because its absorption is 7.4× melon's. See
> §1.6's superseded-row note and `docs/research/simulation-results-cow-portfolio.md`.
> The rest of this paragraph — melon, wool, wheat-as-feed, tomato/strawberry — stands.

**Geese are the business.** Eggs are the only product in the game with an
effectively un-crashable price curve *and* uncapped lifetime production, so egg volume
is the one thing that converts extra tiles, extra hands and extra days into linearly
more money. Everything else is a bounded side-bet sized against a fixed market ceiling:
**melon** is a ~158-unit prize worth ~$21.7k that is raced for against the opponent,
**wool** is a ~59-unit prize worth ~$7.7k, and **wheat is not a cash crop at all — it is
goose feed**, grown rather than bought because buying it is catastrophically expensive
(§1.5). **Tomato and strawberry are excluded**: their `max_yield` is a *lifetime*
production cap of 4 units, not a rate (critique §4.1a, verified against
`_daily_refresh_plants`).

### 1.2 Engine constants — mirror these into `agent/constants.py`

Copied from the engine, not from summary tables. These are not configurable per-episode
except via `marketParams` overrides, which the competition does not use.

```
CROPS       seed  first_yield_day  max_yield_day  interval  max_yield  ongoing
WHEAT        10         2                4           0          6       False
CARROT       20         2                3           0          4       False
TOMATO       50         8                8           1          4       True
STRAWBERRY  100        10               10           2          4       True
MELON        80        10               12           0          6       False

ANIMALS     cost  structure  first_yield_day  interval  max_held  product
GOOSE        300  COOP             4             1         4      EGG
COW          400  PASTURE          8             2         6      MILK
SHEEP        500  PASTURE          6             3         6      WOOL

LAND_PRICES = [1000, 2000, 4000]      LAND_ORDER = ["NE", "SW", "SE"]
FARM_HAND_COST_MULT = 1               _fib(0)=1 → hire n costs 1,1,2,3,5,8,13,21,34,55,89,144
shedCapacity = 100 (TOTAL across all items)   maxMarketOrdersPerTurn = 10
```

`BUILD_COOP` and `BUILD_PASTURE` cost **no money** — only one action and an empty tile
(`kaggriculture.py:437-447`). The structure, not the animal, is the cheap part; a coop
can be pre-built long before the $300 goose is affordable.

### 1.3 Market absorption — the number that decides the portfolio

Units of net oversupply required to push each product to the $1 floor, and cumulative
revenue from selling *N* units into an untouched market (computed from `MARKET_PARAMS`
via the engine's own `_shape`/price functions):

| Product | Shop demand/day | Units to $1 floor | N=50 | N=100 | N=200 | N=400 | N=800 |
|---|---|---|---|---|---|---|---|
| **Egg** | 12 | **un-crashable** (>20M) | $2,244 | $4,371 | $8,510 | $16,559 | **$32,199** |
| Wheat | 30 | **un-crashable** (>20M) | $1,127 | $2,193 | $4,293 | $8,313 | $16,243 |
| **Melon** | **0 — no shop demands it** | **158** | $12,098 | **$21,721** | $26,527 | $26,727 | $27,127 |
| **Wool** | 12 | **59** | **$7,655** | $7,969 | $8,069 | $8,269 | $8,669 |
| Milk | 18 | 76 | $5,430 | $6,205 | $6,305 | $6,505 | $6,905 |
| Carrot | 18 | 842 | $1,482 | $2,738 | $4,832 | $7,853 | $10,596 |
| Tomato | 12 | 529 | — | — | — | — | — |
| Strawberry | 24 | 62 | — | — | — | — | — |

> **Re-verified 2026-08-11 under the live configuration, and unchanged.** The Phase 5
> canary found that the live competition runs `townCenterSellInterval: 24` where every
> prior simulation used the package default of 12 (§6.8). **None of the numbers in this
> table move**: `market.price(item, inventory)` is a pure function of inventory with no
> step/day/interval term, so units-to-$1-floor and "cumulative revenue for *N* units into
> an untouched market" are properties of the price curve alone. All figures recomputed
> and reproduced exactly.
>
> What the interval *does* change is a different quantity, and it lives in §1.7: the
> **season-long absorption that offsets your sells**. This table says how far the price
> falls per unit of *standing* oversupply; §1.7 says how fast the town drains that
> oversupply back out. Only melon is materially affected, because it is the only product
> whose sole sink is the town centre. Evidence:
> `docs/research/simulation-results-town-interval.md`.

Marginal price decay tells the same story more sharply:

| Units already sold | 0 | 200 | 400 | 800 | 2000 |
|---|---|---|---|---|---|
| **Egg price** | $50 | $41 | $40 | **$38** | **$37** |

| Units already sold | 0 | 25 | 50 | 75 | 100 | 130 | 158 |
|---|---|---|---|---|---|---|---|
| **Melon price** | $250 | $244 | $225 | $194 | **$150** | $81 | **$1** |

| Units already sold | 0 | 10 | 25 | 40 | 59 |
|---|---|---|---|---|---|
| **Wool price** | $200 | $194 | $164 | $107 | **$1** |

Egg loses 24% of its price across the first 800 units and then essentially stops
falling — `above_func: "log"` with `above_target: 0.20`. Melon loses 40% by unit 100
and everything by unit 158 — `above_func: "sq"` with `above_target: 3.60`. **These two
curves are the entire portfolio argument.**

### 1.4 Animal yields — `CARE` is a 2–4x multiplier, and animals never age out

`_daily_refresh_animals` contains no `production_count` check: a fed animal produces for
the rest of the season. The `max_yield` column in the mechanics table is `max_held`, a
concurrent-holding cap, not a lifetime limit. Measured over 30 days (critique §4.1b):

| Animal | Fed only | Fed + daily `CARE` | Multiplier | Cost | Season revenue at listed prices |
|---|---|---|---|---|---|
| **Goose** | 27 | **56** | 2.1x | $300 | 56 eggs ≈ $2,100–2,800 |
| Cow | 12 | ~~**39**~~ **36 measured** | 3.3x | $400 | 36 milk — *and the "floors at 76 units" gloss is wrong, see §1.6* |
| Sheep | 9 | ~~**38**~~ **34 measured** | 4.2x | $500 | 34 wool — *"floors at 59 units" likewise wrong, see §1.6* |

> **Corrected 2026-08-12 — the `CARE` column was optimistic for both cow and sheep.**
> Traced against the engine's own production events (not re-derived from the critique's
> arithmetic): each event yields `1 + interval` units — base 1 plus one banked
> `pending_care_bonus` per cared day since the last event — except the **first**, which is
> clipped to `max_held = 6`. So **sheep = 6 + 7×4 = 34** over 8 events (days 6, 9, …, 27)
> and **cow = 6 + 10×3 = 36** over 11 events (days 8, 10, …, 28). The goose row was not
> re-measured (geese no longer ship). The cow experiment saw the sheep gap and attributed
> it to its one-action-per-turn driver clipping on `max_held`; that diagnosis was **wrong**
> — the driver is fine and the same ~8–10% gap appears for cows. Evidence:
> `docs/research/simulation-results-sheep-portfolio.md`.

`CARE` banks `pending_care_bonus += 1` per fed-and-cared day and pays the whole bank out
on the next scheduled production, which is why longer-interval animals benefit most.
**`CARE` is mandatory on every animal, every day.** It roughly doubles the return on a
$300 asset for one action.

The `max_held` cap sets the harvest cadence: a goose with daily `CARE` produces
1 base + 1 banked = **2 eggs per day**, so with `max_held = 4` it must be harvested at
least **every other day** or production is silently wasted.

### 1.5 Wheat is feed, and growing it beats buying it by ~$19,000

Each goose eats 1 wheat/day. A 20-goose farm running from day ~5 needs roughly
**500 wheat across the season**.

| Path | Cost of 500 wheat |
|---|---|
| Buy from market (`BUY_PRODUCT WHEAT`) | **$19,958** — marginal price rises $25 → $47 |
| Grow it (~17 tiles, ~5 cycles, $10/seed) | **~$850 in seeds** + action cost |

Buying drains market inventory, and wheat's scarcity side is steep
(`below_func: "sqrt"`, `below_target: 0.80`), so every purchase makes the next one worse.
Growing is not a marginal preference — it is a five-figure decision.

**Corollary worth exploiting:** if the opponent buys feed while we grow it, their buying
pushes wheat's scarcity curve *up*, and our surplus wheat sells into a market they are
personally inflating. Selling surplus wheat is therefore strictly better than it looks in
the base-price table.

> ## ⚠ This section is an ALL-OR-NOTHING comparison. Do not read it as a marginal one.
> *Added 2026-08-12, after it was very nearly read the wrong way — see §6.9.*
>
> The table above compares sourcing an **entire** season's 500 units by purchase against
> growing all 500. Growing wins, decisively, and that conclusion is unchanged: wheat tiles
> stay the primary feed source.
>
> It says nothing about buying the **marginal** shortfall. At the measured 163 units/season
> the curve is still flat — $35–42/unit — so ~$840 feeds one extra cow for 20 days against
> ~$9,700 of milk. Measured, that top-up is worth **+$6,734 under mirror self-play, 8/8
> seeds** (§6.9). Substituting a total-substitution cost for a marginal one is the same
> shape of error as reading standing oversupply as season absorption, which this project
> has now made three separate times (§6.8, §1.6, Open Question 8).

### 1.6 The committed portfolio

Target steady-state allocation at full land (100 tiles). Tile counts are targets for the
economic layer (§2.1), not hard constants.

> ## ⚠ SUPERSEDED 2026-08-11 on the animal row — cows replace geese as the core engine
>
> **The "Goose + coop: ask ~20" and "Cow: 0" rows below are wrong and are retained only
> as the record of what was assumed.** Measured under mirror self-play at the live
> configuration, a cow-based portfolio beats the shipped geese-centric one by
> **+$21,759 (+82%), 8/8 seeds, separated from seed variance**; the same result holds vs
> `pass` (+$22,144) and vs a ladder cow archetype (+$20,933). Evidence:
> `docs/research/simulation-results-cow-portfolio.md`.
>
> | Asset | **Corrected target** | Why |
> |---|---|---|
> | **Cow + pasture** | **~16 asked, expect ~5–6** | Milk base **$160** against egg's $50, and it trades *above* base all season because the town absorbs **~520 milk units/season** against a field that supplies far less. Costs ~⅓ the harvest actions of a goose (interval 2 / `max_held` 6 → harvest every ~6 days, vs the goose's every ~2). Animal losses fall **2.4 → 0.0**. |
> | **Goose + coop** | **0** | 167 eggs at ~$43–55 realised is worth ~$7.2k against 111 milk units at ~$290 ≈ $32k, at the *same* herd size. **The target must be 0, not merely lower** — see the crowding note below. |
>
> **Why the original reasoning failed.** "Milk floors at 76 units" was read as a season
> cap. It is a *standing oversupply* threshold, and milk's absorption drains 7.4× faster
> than melon's — so the floor is never approached: mirror self-play finishes with milk
> **194 units *below* `I0`**, i.e. still scarce with both players running cows. Break-even
> against eggs needs an opponent fielding ~**26 cows**, against a ladder maximum of 11.
> This is the same *standing-oversupply vs flow* conflation that produced the
> `townCenterSellInterval` error (§6.8) — the second time it has caused a wrong portfolio
> conclusion.
>
> **Implementation warning — adding cows alongside geese does not work.**
> `routing._animal_orders` buys species in a fixed order and `feedable_herd_growth`
> approves ~one animal per species per turn, so geese consume the allowance and crowd
> cows out. Candidates holding `geese_target = 20` *and* adding 5 or 12 cows measured
> **inside noise** (−$372, 4/8 seeds). The winning change **replaces** geese, it does not
> supplement them. `agent/portfolio.py` is unchanged pending the scoped follow-up in the
> results doc.

| Asset | Target count | Role | Sizing logic |
|---|---|---|---|
| **Goose + coop** | ~~**ask ~20, expect ~5**~~ **→ 0, superseded above** | ~~Core revenue engine~~ | Uncapped and un-crashable *at the market*, but **~20 is not reachable in v1**: measured 4.3–5.6 steady state across all 32 policy cells, and no pacing policy moves it. Still **ask** for 20 — asking high costs nothing and the feed gate enforces safety — but build nothing that assumes it. The ceiling is a Layer B/C dispatch problem, not a portfolio one. **See §2.1a.** *(The ceiling finding stands and applies equally to cows; what changed is which species fills those ~5–6 slots.)* |
| **Wheat tiles** | **~15–17** | Feed | ~1.2 units/tile/day (6 units per ~5-day cycle). Sized to cover goose feed + a sellable surplus. *(Unchanged: every species eats WHEAT at 1/day, so feed demand is unaffected by the switch.)* |
| **Melon tiles** | **~10–15** | Bounded prize | See §1.7. |
| **Sheep + pasture** | **1–2** ✔ **tested 2026-08-12, stands** | Bounded prize | ~~2 sheep produce ~76 wool against 59 units of headroom *shared with the opponent*. A third sheep sells into the floor.~~ **The count is right; that reasoning is not.** 59 is *standing oversupply*, not a season cap — wool's absorption is **142–394 units/season** and we produce ~13, so the floor is never approached (wool finishes 200–277 units *below* `I0` at ~$246, scarce, even under mirror and against a 7-sheep competitor). What actually caps sheep is the **whole-herd feed gate**, not the wool market. See the note below. |
| **Fertilizer** | byproduct | **Third bounded prize** | Free — 1/animal/day, collected on a visit the unit is already making. ~$20k–$25k/season. See §1.6a. |
| **Cow** | ~~**0**~~ **→ ~16 asked, superseded above** | ~~—~~ **Core revenue engine** | ~~Milk floors at 76 units, costs $400, and yields 39/season — strictly worse than a goose per dollar and per action.~~ **Refuted by measurement 2026-08-11**: the 76-unit figure is standing oversupply, not a season cap, and milk's 520-unit absorption means it never binds. Per animal at realised prices a cow is worth ~4× a goose, for fewer actions. |
| **Tomato / strawberry** | **0** ✔ **tested 2026-08-15, count stands — reasoning replaced** | Excluded **by crew throughput, not by market value** | ~~4 units of *lifetime* production for a 12–16 day tile occupancy.~~ The yield mechanic is right (4 productions, **8 fertilized**) but the *valuation* was at base price and was wrong: strawberry realizes **$272, 2.26× base**, is scarce in 39/39 live episodes, and the entire field above rating 1500 plants ~42 tiles. **Every allocation we tested still lost** (−$8,158 to −$24,204, both arms, 8 seeds) — see §1.6b. |

### 1.6b Strawberry — the market case is real, the crew cannot service it (2026-08-15)

**Decision: `crop_targets` stays WHEAT/CARROT/MELON. Do not add STRAWBERRY as a Layer A
constant.** Full evidence: `docs/research/simulation-results-strawberry-portfolio.md`;
script `docs/research/sim_strawberry_portfolio.py`.

Prompted by `competitor-strategy-analysis.md`: 100% of agents rated ≥1500 plant ≥20
strawberry tiles (~42 mean) and we plant none, because `_crop_targets` never returns it.

| candidate (mirror, decisive, seeds 1–8) | mean | Δ | seeds better | plants lost | herd |
|---|---|---|---|---|---|
| **baseline (shipped)** | **$55,159** | — | — | **0** | **10.0** |
| S5 add | $46,728 | −$8,431 | 1/8 | 33 | 9.0 |
| S8 add | $43,060 | −$12,099 | 0/8 | 94 | 8.5 |
| S5 no carrot | $47,001 | −$8,158 | 0/8 | 32 | 8.9 |
| S8 ← melon(7) | $30,955 | −$24,204 | 0/8 | **240** | 7.6 |
| S15 ← melon(0) | $40,271 | −$14,889 | 0/8 | 99 | 8.6 |

Round 1 (seeds 1–3) additionally rejected 15/25/40-tile positions with and without carrot,
−$3,917 to −$12,172, **0 of 3 seeds every time**. Both arms agree in sign throughout.

**Two shipping-code gates bind before the market ever does:**

1. **Same-day watering of new plantings.** `_new_plant` sets `consecutive_unwatered = 1` on
   the planting day, so a tile planted and not watered that day is a `WEED` next morning.
   All planting is confined to hours 0–9 (`_can_plant`), which §2.4a/the ladder analysis
   measure at **96.4% crew utilisation**. The 54.6% *afternoon* idle cannot absorb the
   extra tiles — by then the planting-day watering has already been missed.
2. **The 10-slot market queue truncates the feed top-up.** `_market_orders` builds
   `land → animals → seeds → wheat top-up → sells` and truncates from the end. A fourth
   `BUY_SEED` order pushes §6.9's wheat top-up out of the budget, and the herd falls
   **10.0 → 7.6–9.0**. *A crop-target addition silently disables a feed mechanism.*

**Also settled: carrot is not harmful.** `no carrot only` measured **−$6,915 (0/3)**.
The competitor analysis's `corr(carrot, rating) = −0.373` is confounded — `starter` is a
single-tile carrot loop, so carrot-planting proxies for "close to the starter template".
`_CARROT_TILES_OPENING = 14` stands. **The control candidate is the only reason this was
caught**; a sweep without it would have removed carrot on a spurious correlation.

**Reopen when, not if:** items 1–2 above are the same crew-throughput ceiling §2.4a
diagnosed and §6.9 hit from the animal side. If the `_ANIMAL_FETCHERS` experiment moves
that ceiling, re-run `sim_strawberry_portfolio.py` unchanged.

> ## ✔ Open Question 8 CLOSED 2026-08-12 — the sheep row survives testing, its reasoning does not
>
> Sheep got the same scrutiny cows received. **No tested allocation beats the shipped
> 1–2 under mirror self-play** (seeds 1–8, live `townCenterSellInterval: 24`, health gate
> clean; per-seed sd $4,528):
>
> | candidate (mirror — decisive) | mean | Δ | seeds better |
> |---|---|---|---|
> | **2 sheep from d15 (SHIPPED)** | **$48,172** | — | — |
> | 0 sheep | $46,484 | **−$1,688** | 1/8 |
> | 4 / 6 / 8 sheep from d15 | $48,110 | −$62 | 0/8 |
> | 2 sheep from d4 | $48,278 | +$106 *(noise)* | 4/8 |
> | 6 sheep from d4 | $47,464 | −$708 | 4/8 |
>
> **The only separated result is that *removing* sheep is worse.** Dropping them recovers
> the slots (herd goes 5.4 cows + 1.4 sheep → 7.0 cows) but the extra cows are worth less
> than the sheep they replace. The allocation sits at a shallow optimum.
>
> **Raising the target is completely inert, not merely under-delivered.** Traced on seed
> 1, asks of 2/4/6/8 all buy exactly **one sheep, on day 27**. `feedable_herd_growth` is a
> whole-herd cap (`shed_wheat // 3 − herd`, no species term) and its headroom is already
> **negative from day 15 onward** — cows bought since day 4 have consumed the budget. This
> is §2.1a's "no pacing policy changes the herd" extended a second time: the feed gate
> determines herd size *and* composition. Note `_animal_orders` serves **SHEEP before
> COW**, so a raised sheep target crowds cows the same way geese did.
>
> **The stated justification was wrong for the third time in the same way.** "59 units of
> headroom, a third sheep sells into the floor" reads a *standing oversupply* threshold as
> a season cap — after `townCenterSellInterval` (§6.8) and milk (§1.6's superseded row).
> Wool's season absorption is **142–394 units** (mean 254) because
> `SHOPS["YARN_STORE"] = ["WOOL"]` is a **single-product shop draining 2 units/tick**;
> the range is seed-dependent because YARN_STORE's unlock day is a random draw from
> {3,…,24}. Unlike melon, **wool is not town-centre-only and not interval-limited.** This
> time the conflation did not change the decision — but it means the *reason* to cap sheep
> is the feed gate, not the wool floor.
>
> **Do not revisit this as a portfolio question.** Revisit it as a consequence of **Known
> Risk R1** (owner **Phase 4c**, not Phase 6 as this line originally read — R1 turned out
> not to need the planner): if the sustainable herd rises, the sheep-vs-cow split reopens.
> Until then the ask cannot convert. Evidence:
> `docs/research/simulation-results-sheep-portfolio.md`.
>
> **Update 2026-08-12 — R1 is resolved (§6.9) and this condition is now met, so the split
> is formally reopened.** The resolution is *not* the flow gate this note anticipated: the
> gate stays exactly as it is and the wheat *supply* is bought instead, which lifts the
> herd 6.5 → 10.0 under mirror. Above ~10 the ask stays inert because animal *placement*
> throughput takes over. This section's per-slot numbers (34 wool/sheep-season at ~$240 vs
> 36 milk/cow-season at ~$270) are the starting point for that follow-up, and note they
> were measured at a herd of ~5–6 and may not hold at 10.
| **Carrot** | **0–filler** | Filler | 842 units of headroom but only $10.6k at N=800. Low value density; use to fill idle tiles late.|

### 1.6a Fertilizer is a third bounded prize, and it is nearly free

> ## ✔ `FERTILIZE` tested 2026-08-15 — REJECTED as an isolated change, and correctly so
>
> **Decision: no `FERTILIZE` tier. `_TIER_ORDER` stands.** A tier was built and measured
> **byte-identical to baseline (+$0, both arms)** — predicted in advance and confirmed:
> the tier is scoped to **ongoing** crops (the only ones a 3-day window helps) and the
> portfolio contains none, so `scan_tasks` returns an empty list every turn. A nonzero
> result would have meant the patch was firing where it should not.
>
> **The economics are strong and are recorded for whenever an ongoing crop exists.**
> Because fertilizer has **no sink at all**, its *marginal* sale value collapses — a
> ~10-animal season produces ~300 units and the **last 100 average $50**. One `FERTILIZE`
> covers **two** strawberry productions (the engine's own comment at `kaggriculture.py:425`:
> "Active for `day`, `day+1`, `day+2`"; strawberry's `interval` is 2), i.e. **+2 units =
> $416–554** — an **8–11× ratio over the marginal sale.** This is the strongest single
> argument for revisiting §1.6b if Layer B throughput improves.
>
> **Untested extension:** one-time crops also take the bonus inside their watering window
> (`kaggriculture.py:382-387`). Wheat reaches 4 units unfertilized against a `max_yield` of
> 6, so fertilizing wheat is worth **~+2 units/tile (~$98)** — positive, far below
> strawberry, and **not measured**, because the tier was scoped to ongoing crops.
> Evidence: `docs/research/simulation-results-strawberry-portfolio.md` §2.

> ## ✔ MELON fertilization tested 2026-08-15 — REJECT, and free crew capacity would not help
>
> The box above left the one-time-crop case untested. Melon — the one we plant heavily — was
> tested specifically. **The gross benefit is structurally zero, provable before simulating.**
>
> Melon: `first_yield_day 10`, `max_yield_day 12`, `max_yield 6`, bonus window ages **6–12**,
> `_new_plant` seeds `yield_units = 1`.
>
> | | reaches the `max_yield` 6 cap |
> |---|---|
> | unfertilized (+1/watering) | **during day 10** |
> | fertilized (+2/watering) | during day 8 |
>
> **`HARVEST` is illegal until age 10**, so both paths sit at the cap the moment harvesting
> becomes possible. Fertilizer reaches a ceiling earlier that cannot be cashed earlier —
> **+0 units.** Confirmed against live data (6 episodes, 112 melon tiles): at hour 0 of age
> 10 melon holds **4.97 mean (min 4, max 5)**, and that day's watering — which outranks
> `HARVEST` in `_TIER_ORDER` — takes it to 6. We have never fertilized and melon is
> harvested at its cap regardless.
>
> **Measured anyway** (seeds 1–8, `townCenterSellInterval: 24`, live shop-unlock patch):
>
> | candidate | **mirror (decisive)** | Δ | seeds better | vs `pass` | Δ | animals lost |
> |---|---|---|---|---|---|---|
> | baseline | **$55,159** | — | — | **$69,831** | — | 0 |
> | **fertilize MELON** | $48,349 | **−$6,811** | **1/8** | $51,198 | **−$18,634** | **8** |
>
> **Not null — actively harmful.** With zero gross benefit only the cost remains: each
> application is `PICKUP` + walk + `FERTILIZE`, taken from the crew that feeds animals and
> waters plants. **8 animals starved** (baseline 0) and 65 plants died in the `pass` arm.
>
> **Verdict: genuinely not worth it even with free capacity.** The binding constraint is the
> `max_yield` cap relative to `first_yield_day`, **not** the crew — so `_ANIMAL_FETCHERS`
> freeing crew time changes nothing here. This is the opposite of strawberry, where the
> prize is real and only throughput blocks it. Evidence:
> `docs/research/simulation-results-strawberry-portfolio.md` §6.3.

*Added 2026-08-06, after `docs/project_plan.md` was drafted. Verified against the engine.*

`_daily_refresh_animals` sets `tile["fertilizer_available"] = True` **unconditionally for
every surviving animal at the end of every day** (`kaggriculture.py:809`) — no `CARE`
required, contrary to the tile-schema note in `kaggriculture-how-to-play.md`.
`COLLECT_FERTILIZER` moves 1 unit into the **acting unit's inventory** for one action
while that unit is already standing on the animal for `FEED` / `CARE` / `HARVEST`
(`kaggriculture.py:492-499`).

| Units sold | 50 | 100 | 200 | 300 | 400 | 500 |
|---|---|---|---|---|---|---|
| Cumulative revenue | $4,755 | $9,010 | $16,020 | **$21,030** | $24,040 | $25,052 |
| Marginal price | $90 | $80 | $60 | $40 | $20 | **$1** |

A 20-animal farm generates ~20 units/day, ~500 across the season. **493 units reach the
$1 floor**, and **nothing ever drains fertilizer inventory** — `TOWN_CENTER_PRODUCTS`
excludes it and no `SHOPS` entry demands it — so the glut is permanent within a season and
the 493-unit headroom is **shared with the opponent**, exactly like melon.

> **Re-validated 2026-08-11 under the live `townCenterSellInterval: 24` — unaffected, and
> structurally so.** When §6.8's configuration finding landed, fertilizer was the obvious
> second candidate for a town-centre-only sink. It is not one: `TOWN_CENTER_PRODUCTS =
> [p for p in PRODUCTS if p != "FERTILIZER"]` (`kaggriculture.py:101`) excludes it from
> the centre block entirely, so **the parameter has no path to fertilizer at any value** —
> its absorption is 0 at interval 12 and 0 at interval 24. The table above and the
> 493-unit figure were recomputed anyway and reproduce to the dollar.
>
> The claim above that "nothing ever drains fertilizer inventory" is now confirmed
> against live play, not just source: in episode 91997638 the fertilizer market inventory
> is **monotonically non-decreasing across all 720 steps** (10,000 → 10,216). "Sell
> continuously and early" stands unchanged. Evidence:
> `docs/research/simulation-results-town-interval.md` §Q3.

**Treat it as melon's structural twin:** collect on every animal visit, sell continuously
and early, and stop caring once the price nears the floor. The cost is ~20 actions/day out
of the ~240 that 10 hands provide, on visits already being made — roughly a tenth of the
action budget for revenue comparable to the entire melon position.

> **Re-checked 2026-08-11 against the cow experiment — guidance unchanged, and the
> "bounded prize" framing sharpened.** Fertilizer is produced by *every* surviving animal
> regardless of species (`_daily_refresh_animals` does not discriminate), so the switch
> from geese to cows (§1.6) leaves this stream intact.
>
> The experiment did establish that **"bounded headroom" alone does not tell you whether
> a bound matters** — the deciding ratio is season *absorption* to achievable
> *production*:
>
> | product | units to $1 floor | season absorption (live) | achievable output | floor binds? |
> |---|---|---|---|---|
> | Melon | 158 | **70** | ~112/player | **yes** (floored in 4/20 live episodes) |
> | **Fertilizer** | 493 | **0** | ~89/player | eventually — nothing ever drains it |
> | Milk | **76** | **520** | ~111/player | **no** — needs ~26 opposing cows |
> | Wool | 59 | **142–394, mean 254** *(was "286")* | ~13/player | **no** — see §1.6's Open Question 8 note |
>
> **Wool's row refined 2026-08-12** (`sim_wool_absorption.py`). The single "286" figure was
> a point estimate assuming a mid-season shop unlock. Wool's absorption is genuinely a
> *distribution*, not a constant: `SHOPS["YARN_STORE"] = ["WOOL"]` is a **single-product
> shop draining 2 units/tick**, but shops unlock one at a time in random order every 3
> days, so YARN_STORE's unlock day is a draw from {3, 6, …, 24} and absorption ranges
> **142–394 units across seeds**. Wool is the only product whose absorption varies this
> much by seed. It is **not** town-centre-only — that is melon's unique property — so it is
> not exposed to `townCenterSellInterval`.
>
> Fertilizer is the extreme case: its headroom is the *largest* of the four but its
> absorption is **zero**, so it is the one product where the glut is genuinely permanent
> and "sell early" is load-bearing rather than decorative. Milk has the *smallest* floor
> and is the *least* constrained by it. Full reasoning:
> `docs/research/simulation-results-cow-portfolio.md`.

Note the same item is also an input: `FERTILIZE` doubles a plant's per-day yield bonus for
3 days on days the plant is also watered. Whether applying beats selling is unanalysed and
is deferred to a Phase 6 rollout experiment (`docs/project_plan.md` backlog).

### 1.7 Melon sizing — why a bounded position, not an all-in

Melon is a one-time crop: `first_yield_day` 10, `max_yield_day` 12, `max_yield` 6 units
per tile with full watering. So each melon tile returns up to 6 units on a ~12-day cycle,
allowing at most **two cycles** in a 30-day season (plant ~day 1 → harvest ~day 13;
replant → harvest ~day 25).

The market ceiling is the binding constraint, not the tile count:

- Total headroom to the $1 floor is **158 units**, and that headroom is **shared with the
  opponent** — every melon they sell consumes ours.
- Town center absorption is ~~**~70 units across the whole season at the live
  `townCenterSellInterval: 24`** (1/day, 2 after day 10, 4 after day 20)~~ **→ ~30 units;
  corrected again 2026-08-15, see the box below**, and **no shop
  demands melon at all** (`SHOPS` contains no `MELON` entry), so drained inventory
  recovers only slowly. **Corrected 2026-08-11** from ~140, which was this figure at the
  package *default* interval of 12 — the value every simulation in this project used
  before the live configuration was known (§6.8). Melon is the **only** product this
  correction touches, because it is the only one whose sole sink is the town centre.

> ## ⚠ CORRECTED AGAIN 2026-08-15 — melon absorption is **~30 units**, not ~70
>
> **The live game runs `kaggle-environments` 1.32.6; this repo has 1.32.4 installed.**
> Found via the replays' own `module_version` field and confirmed by downloading and
> diffing 1.32.6's source. **1.32.6 deletes `TOWN_CENTER_DEMAND_SCHEDULE` entirely** — the
> town centre now consumes a **flat 1 unit** per product per interval:
>
> | | 1.32.4 (installed) | **1.32.6 (LIVE)** |
> |---|---|---|
> | town-centre consumption | `-= center_mult` (1 → 2 at d10 → 4 at d20) | **`-= 1`, always** |
> | melon season absorption at interval 24 | 10·1 + 10·2 + 10·4 = **70** | **30** |
>
> **So the ~70 figure is overstated 2.3×, and the ~140 before it was overstated 4.7×.**
> This is the *third* correction to the same number and the second caused by a
> live-vs-local configuration gap — but the first caused by an **engine version** gap
> rather than a config default.
>
> **It shows in live results.** Melon is our worst-priced good: **$40 realized against a
> $250 base (0.16×)** with market inventory **+144 above `I0`** — the only product we
> finish *glutted* on. We plant ~11.5 tiles × 6 units ≈ **69 units into a market that
> absorbs ~30**.
>
> **Consequence: §1.7's 15-tile melon position is sized against a number that is 2.3× too
> large and should be re-derived.** Not done here — this pass is verification plus one
> measurement — but it is now the strongest-evidenced open portfolio question, and unlike
> strawberry it points at *cutting* tiles, which frees crew capacity rather than demanding
> it. Full detail: `docs/research/simulation-results-strawberry-portfolio.md` §6.
- **Consequence, worth stating as its own number:** the total melon *both players
  combined* can sell across a season before flooring is `absorption + 158` — **298 units
  at the old assumed interval, but only 228 live.**
- Marginal price is already down to **$150 at unit 100** and **$81 at unit 130**.

**Sizing rule:** target **~90–100 units delivered across the season**, i.e. **~15 tiles
in the first cycle** (15 × 6 = 90 units), and make the second cycle *conditional* on
observed melon depletion (§1.8). Committing 26+ tiles to melon does not double the
return — units 100→200 are worth ~$4,800 total, versus ~$21,721 for units 0→100.

**Sell melon early and continuously.** A first-mover who delivers 60 units before the
opponent's crop matures captures the $250→$194 band; the opponent then sells into
$150→$81. Because melon has a 10–12 day lead time and the opponent's commitment is
visible in `farms[opp]["tiles"]` the moment they plant, this race is both observable and
reactable — see §4.

#### Second cycle — RESOLVED by simulation (2026-08-09). Always replant.
#### RE-VALIDATED 2026-08-11 under the live `townCenterSellInterval: 24`. Decision stands.

~~Is a second melon cycle ever correct?~~ **Open Question 3, resolved.** 256 full seasons
driving the shipped `agent/routing.py`, 4 pacing policies × 4 melon policies × 8 seeds ×
2 opponents. Evidence: `docs/research/simulation-results-phase4.md`.

> **Re-validation (2026-08-11), because the original was measured at the wrong interval.**
> The grid below ran at `townCenterSellInterval: 12`; live is 24, which halves melon's
> season absorption (§6.8). Re-run with `agent/portfolio.py` **as shipped** as the base
> Layer A and only `crop_targets["MELON"]` varying — 8 seeds, both opponents, both
> intervals, health gate clean in all 24 cells. Evidence:
> `docs/research/simulation-results-town-interval.md`.
>
> | opponent | interval | **always (shipped)** | never | half-size |
> |---|---|---|---|---|
> | `pass` | 12 (as originally measured) | **$40,464** | $31,740 | $33,801 |
> | `pass` | **24 (LIVE)** | **$38,103** | $30,481 | $32,140 |
> | mirror | 12 (as originally measured) | **$31,502** | $27,356 | $28,438 |
> | mirror | **24 (LIVE)** | **$26,413** | $25,658 | $25,481 |
>
> **Always-replant still wins every arm, so the decision is unchanged and no code change
> is warranted — but its margin under live contention is now inside the seed spread, and
> that is the honest finding.** Against `pass` the halved absorption costs ~$2,400 and
> changes nothing. Under **mirror × interval 24** the advantage over never-replant falls
> from **+$4,146 to +$755**, against a per-seed sd of **$2,318** (6/8 seeds better) — about
> a third of a standard deviation, i.e. **not separated**. The comfortable +$3,539 margin
> the original finding rested on is specific to the interval-12 configuration it was
> measured under. Always-replant remains the right call because it is never the loser and
> an empty tile still earns nothing; but this is now a weak preference under contention,
> not a strong one.
>
> Mechanism, visible in the end state: at mirror × 24 the melon market finishes at a
> **+147 glut and a $35 price** — effectively floored, matching live episode 91997638's
> +158 / $1 by day 22. Both players' second cycles land in a saturated market.
>
> **First-cycle sizing re-checked in the same pass and holds decisively.** The intuition
> that halved absorption should favour a smaller, earlier position is **refuted in all
> four arms**: 15 tiles beats 10 and 6 everywhere (live `pass`: $38,103 / $28,024 /
> $21,475; live mirror: $26,413 / $22,974 / $19,590). A smaller position does not capture
> more of the reduced headroom — it just produces less, and it *raises* animal losses
> (2.38 → 4.62 → 6.00) because melon revenue funds the rest of the operation.

**Decision: replant a full second melon cycle as soon as the first cycle's tiles free up.
Do not gate it on market headroom, and do not half-size it.**

| Melon policy | Money vs `pass` | Money vs mirror | Melon units delivered |
|---|---|---|---|
| **Always replant (15 tiles)** | **$30,815** | **$24,644** | **71.1 / 71.4** |
| Replant only if headroom remains | $30,815 | $21,168 | 71.1 / 44.4 |
| Replant half-size (7 tiles) | $25,285 | $21,305 | 47.8 / 45.4 |
| Never replant | $24,832 | $21,105 | 44.2 / 43.1 |

Always-replant **wins or ties all 24 pairwise cells** and wins strictly in 20 — worth
**+$5,983 (+24%)** against `pass` and **+$3,539 (+17%)** under mirror contention. The
158-unit ceiling is not the binding constraint it appeared to be: the first cycle
actually delivers ~44 units, not the ~90–100 sized for above, so ample headroom remains.
Half-sizing captures almost none of the gain — the choice is a full second cycle or none.

**Do not add a headroom pre-check.** "Only replant if the market still has room" is the
intuitive rule and it is a trap. Against a `pass` opponent it never trips and is inert;
against a real competing melon grower it trips regularly and **collapses performance to
never-replanting's level, costing $3,476**. It declines replants that are still
profitable, because the $120 floor above is a *sell-sizing* threshold, not a planting
one — melon sold below $120 still beats an empty tile. Headroom checks belong in sell
sizing, where `market.max_units_above_price` already applies them. This trap is invisible
without self-play.

No deadline logic is needed in Layer A: `routing.planting_cutoff_passed` already enforces
melon's day-18 last-plantable day from `CROPS` (§2.5).

### 1.8 Melon-race response (v1 feature, not opponent modeling)

Once per day, count melon plants on `obs["farms"][opp]["tiles"]` and estimate their
delivery window from `planted_day + first_yield_day`.

| Observed opponent melon tiles | Response |
|---|---|
| 0–5 | Hold ~15 tiles. Sell at a normal cadence. |
| 6–15 | Hold ~15 tiles but **front-load selling** — deliver ahead of their `planted_day + 10`. |
| 16+ | **Cut the second cycle.** Do not replant melon; convert those tiles to wheat or coops. Sell the standing crop as it matures. |

This reads public state and applies a table. It is not prediction and it costs
microseconds — see §4.3.

### 1.9 Estimated season economics

Arithmetic from §1.3's revenue curves against the §1.6 allocation, assuming competent but
not perfect execution. **This is a model, not a measurement** — it is here to set the
success thresholds in §5, and should be replaced with measured self-play numbers as soon
as v1 runs.

> **Replaced by measurement (2026-08-11, Phase 4).** The table below is the original
> arithmetic model and is **retained only as a record of what was assumed**. Phase 4's
> acceptance run measured the real thing over **20 episodes vs `starter` and 20 vs
> `random`**, driving `main.py` (`agent/portfolio.py` + `agent/routing.py`) through the
> real submission path -- CLAUDE.md rule 7 configuration disclosure.
>
> | Line | Modelled | **Measured (per episode)** |
> |---|---|---|
> | Eggs | ~900 units, +$36,000 | **~144 units** |
> | Melon | ~90 units, +$15,000-21,700 | **~115 units** |
> | Fertilizer | ~400 units, +$15,000-24,000 | **~89 units** (88% of what the herd made available) |
> | Wool | 2 sheep sold early, +$6,000-7,700 | **~4 units** |
> | **Net final money** | **~$55,000-73,000** | **$40,065 vs `starter`, $40,261 vs `random`** |
>
> **Volume figures corrected 2026-08-11 by the Phase 4 merge review.** They first read
> 110 / 86 / 64 / 2. Those came from `sim_phase4_acceptance._sold_units`, which infers a
> sale from the **shed delta** on turns carrying a `SELL` order -- but §2.2's whole design
> is same-turn `HARVEST -> PLACE -> SELL`, so a delivery lands in the shed inside the same
> state transition and cancels part of that delta. Re-derived by counting units actually
> harvested/collected across 8 seeds vs `starter`, with **zero** of any of these items
> left in the shed or in unit inventories at episode end (so harvested == sold): eggs
> 144, melon 115, fertilizer 89, wool 3.9. The helper understated every line by roughly a
> quarter. The **net money** row was never affected -- it comes from `run_log.jsonl`, not
> from that helper.
>
> **The model's egg line is still the big error -- 900 units assumed against ~144
> measured, roughly 6x.** It assumed ~20 geese; the farm sustains ~5-8 (§2.1a, §2.4a),
> and the herd ceiling is a crew-throughput limit rather than a portfolio one. **Melon
> the model did not "get right" -- it undershot it**, ~90 modelled against ~115
> delivered, which is §1.7's always-replant decision paying off. Wool is effectively
> unrealised at ~4 units, so §1.6's "1-2 sheep" is worth revisiting on its own evidence.
>
> Measured finishes still clear §5.3's $25,000 v1 gate comfortably (20/20 episodes, min
> $35,975), so the *decisions* the model informed hold even though its magnitude did not.
> §5.3's v2/v3 tiers were set from this model and are now flagged there too.

> **Re-measured again (2026-08-12, Phase 4b) after section 1.6's animal-engine reversal.**
> The Phase 4 row above describes a geese-centric portfolio that no longer ships and a
> `townCenterSellInterval` of 12 that the live competition does not run (§6.8). Re-run
> under the corrected configuration -- CLAUDE.md rule 7: shipped `main.py` through
> `env.run(["main.py", opponent])`, 20 episodes each vs `starter`/`random`,
> `townCenterSellInterval: 24` (live), harvested-unit counting throughout (R3's fix,
> not the shed-delta method that needed fixing the first time). Harness:
> `docs/research/sim_phase4b_acceptance.py`.
>
> | Line | Phase 4 (geese, interval 12) | **Phase 4b (cows, interval 24 -- LIVE)** |
> |---|---|---|
> | Eggs | 144 units | **0 units** — geese target is 0 |
> | **Milk** | *(not produced)* | **~94 units** — the new core engine |
> | Melon | 115 units | **~116 units** — unaffected by the portfolio change, as expected |
> | Fertilizer | 89 units (88% capture) | **~104 units (100% capture)** |
> | Wool | ~4 units | **~10-11 units** — sheep target unchanged at 2; more crew time free |
> | **Net final money** | $40,065 vs `starter`, $40,261 vs `random` | **$59,644 vs `starter`, $59,386 vs `random`** |
> | Health | 0 no-ops, 0 plant losses, 0 discards, **57 animal losses (2.85/ep)** | 0 no-ops, 0 plant losses, 0 discards, **0 animal losses, all 40 episodes** |
>
> Net-money detail: vs `starter` min $51,895, max $65,097, 20/20 above the gate; vs
> `random` min $50,535, max $64,046, 20/20. Fertilizer's higher capture rate tracks the
> crowding fix freeing crew time (§1.6a), not a change to the collection mechanism.
>
> **Two effects compound here and are not attributed to a single cause.** The portfolio
> change (cows replacing geese) is the larger one, measured in isolation under mirror
> self-play at +$21,759/+82% (`docs/research/simulation-results-cow-portfolio.md`); the
> interval correction alone costs roughly -$2,400 against `pass` on melon
> (`docs/research/simulation-results-town-interval.md`). The two do not simply add,
> since the earlier Phase 4 figure was measured under neither of the current
> corrections -- this row is the honest combined result, not a decomposition.
>
> **The animal-loss trade Phase 4 reported as "a knowing trade, but a trade" is gone, not
> merely smaller.** Zero animal losses across all 40 episodes, matching the mirror-arm
> finding (2.4 -> 0.0) and now confirmed through the real submission path. This was an
> explicit Phase 4 Done Means item that had **not** been met; it now is.
>
> §5.3's v1 row is updated to this figure below. v2/v3 tiers remain projections from
> §1.9's original arithmetic model and are still flagged as unvalidated.

> **Re-measured a third time (Phase 4c, 2026-08-12, section 6.9 implementation) after the
> feed-gate top-up shipped.** `agent/portfolio.py` is **unchanged** from the Phase 4b row above
> (`cow_target` still 16 from day 4, `geese_target` still 0) — only `agent/routing.py`
> changed, adding `_wheat_topup_order`. Any delta below is attributable to that one
> function, not a portfolio re-tuning. Same discipline: `env.run(["main.py", opponent])`,
> 20 episodes each vs `starter`/`random`, `townCenterSellInterval: 24` (live). Harness:
> `docs/research/sim_feed_topup_acceptance.py`.
>
> | Line | Phase 4b (no top-up) | **With feed top-up (section 6.9)** |
> |---|---|---|
> | Milk | ~94 units | **~124 units** |
> | Melon | ~116 units | **~114 units** — unaffected, as expected |
> | Fertilizer | ~104 units (100% capture) | **~137 units (95% capture)** — more herd, more supply |
> | Wool | ~10-11 units | **~21 units** |
> | Herd (final) | not separately recorded | **cows 8.0 mean (range 7-9), geese 0** |
> | **Net final money** | $59,644 vs `starter`, $59,386 vs `random` | **$69,692 vs `starter`, $69,567 vs `random`** |
> | | | **+$10,048 / +$10,181, +17%** |
> | Health | 0 no-ops, 0 plant losses, 0 discards, 0 animal losses (40 episodes) | **0 no-ops, 0 plant losses, 0 discards, 0 animal losses (40 episodes) — unchanged** |
>
> Net-money detail: vs `starter` min $61,672, max $74,391, 20/20 above the $25,000 gate;
> vs `random` min $60,048, max $74,413, 20/20. Worst single turn 134.5 ms against the
> 1,000 ms `actTimeout` — no violations. **The gain lands almost exactly where
> `docs/research/simulation-results-feed-gate.md` predicted** (+$9,048 vs `pass` under
> the planning pass's research harness; `starter`/`random` are not `pass` but are close
> enough in this agent's opening that the same order of magnitude was expected) — the
> planning pass's estimate and the shipped acceptance run agree, which is what a
> configuration that changed nothing about *how* the estimate was produced should do.
>
> **Zero animal losses holds at the larger herd.** This was the primary safety concern a
> supply-side unlock could have reintroduced (buying feed without limit could overcommit
> the herd), and `_FEED_TOPUP_LAST_DAY`/`_FEED_TOPUP_MONEY_FRACTION` were sized in the
> planning pass specifically to avoid that. Confirmed rather than assumed: 0/40.
>
> §5.3's v1 row is updated to this figure. This is now the shipped baseline; the Phase 4b
> row above is superseded, not merely historical.

| Line | Amount |
|---|---|
| Eggs — 20 geese × ~45 units (placed staggered, not day 0) ≈ 900 units | **+$36,000** |
| Melon — ~90 units, contested | **+$15,000 – $21,700** |
| Wool — 2 sheep, sold early | **+$6,000 – $7,700** |
| **Fertilizer — ~20/day from 20 animals, ~400 units sold, contested (§1.6a)** | **+$15,000 – $24,000** |
| Surplus wheat sales | +$1,000 – $3,000 |
| Geese (20 × $300) | −$6,000 |
| Sheep (2 × $500) | −$1,000 |
| Seeds (melon ~$2,400, wheat ~$850) | −$3,300 |
| Farm hands (~$143/day × ~28 days) | −$4,000 |
| Land (all three quadrants) | −$7,000 |
| Starting money | +$3,000 |
| **Net** | **≈ $55,000 – $73,000** |

For calibration: `starter` finishes a full season at **$3,504** (critique §4.2).

> **The tier targets in §5.3 have deliberately *not* been raised to match.** The $25,000
> v1 gate is recorded in `docs/spec.md` and `CLAUDE.md` and has been the project's stated
> bar since before this model existed; moving a gate upward on the strength of arithmetic
> that has never been checked against a played episode would be moving it on a guess.
> Revisit both the model and the tiers together after `docs/project_plan.md` Phase 4
> produces measured results over ≥20 episodes.

---

## 2. Three-Layer Architecture

```
                        ┌─────────────────────────────────────┐
                        │  Layer C — PLANNING / SEARCH  (v2)  │
                        │  agent/planner.py                   │
                        │  enumerate candidate day-intents,   │
                        │  roll each forward through the REAL │
                        │  interpreter() on a copied state,   │
                        │  score by Δmoney → pick one         │
                        └──────────────┬──────────────────────┘
                                       │ selects a DayIntent
                        ┌──────────────▼──────────────────────┐
                        │  Layer A — ECONOMIC PORTFOLIO       │
                        │  agent/portfolio.py                 │
                        │  slow clock (once/day + events):    │
                        │  target asset counts, land, hires,  │
                        │  melon posture, liquidation schedule│
                        └──────────────┬──────────────────────┘
                                       │ DayIntent
                        ┌──────────────▼──────────────────────┐
                        │  Layer B — ROUTING / EXECUTION      │
                        │  agent/routing.py, agent/actions.py │
                        │  every turn: assign each unit an    │
                        │  action; build the market queue;    │
                        │  enforce every precondition         │
                        └─────────────────────────────────────┘
```

### 2.1 Layer A — economic portfolio (slow clock)

Runs **once per day** (at `hour == 0`) plus on cheap event triggers (money crossed a
purchase threshold, melon posture changed). Reads state; writes a `DayIntent`. Owns:

- Target asset counts from §1.6, adjusted for current money and unlocked tiles.
- `BUY_LAND` decisions. All three quadrants ($7,000 total) pay for themselves — 25 extra
  tiles hosting geese is worth far more — so the real question is only *when*, gated on
  having enough action capacity (hands) to actually care for the new tiles.
- Hire count for the day (§2.4).
- Melon posture from §1.8.
- Endgame liquidation schedule and per-crop planting cutoffs (§2.5).

**Layer A must be a pure function of state.** No accumulated internal history that cannot
be reconstructed from an observation, because Layer C replays it inside rollouts.

### 2.1a Herd pacing — RESOLVED by simulation (2026-08-09)

Phase 3 shipped with the herd settling at 3–8 against §1.6's ~20, and named three
candidate fixes (more wheat earlier / slower ramp / both) without picking one. All three
were tested, plus a capped-target variant: 4 pacing policies × 4 melon policies × 8 seeds
× 2 opponents = 256 full seasons driving the shipped `agent/routing.py`, varying only the
`DayIntent`. Evidence: `docs/research/simulation-results-phase4.md`.

**Decision: ask for 20 geese from day 4 and let `feedable_herd_growth` be the only brake.
Do not pre-commit extra wheat tiles, do not ramp the target gradually, and do not lower
the ask to match what is achievable.**

> **Species superseded 2026-08-11/12; the *pacing rule* stands.** §1.6's correction
> replaced geese with cows, so what ships is "ask 16 **cows** from day 4", not 20 geese —
> `geese_target` is now unconditionally 0. Everything else in this section survives
> unchanged and is what `portfolio.py` still cites: ask high, let `feedable_herd_growth`
> be the only brake, pre-commit no extra wheat, and never lower the ask to something
> "realistic". The money figures in the table below were measured with geese and are
> retained as the pacing factorial's record, not as current performance (§1.9 carries
> the shipped baseline).

| Pacing policy | Money vs `pass` | Money vs mirror | Herd reached |
|---|---|---|---|
| **Target 20 from day 4, feed gate the only brake** | **$31,465** | **$25,326** | 4.7 / 5.1 |
| 26 wheat tiles first, geese from day 8 | $27,420 | $21,499 | 4.6 / 4.8 |
| 22 wheat + monotone ramp to 20 | $26,433 | $21,191 | 4.8 / 4.7 |
| 18 wheat, capped 12-goose target | $26,429 | $20,205 | 5.1 / 4.6 |

> **Measurement configurations (CLAUDE.md rule 7).** The table above is the 4 × 4
> factorial, 8 seeds, both opponents — 16 policy combinations, so the *ranking* is
> multi-configuration by construction. The herd ceiling below is separately corroborated
> under the shipped `default_intent`: Phase 3's own 15-seed sweep measured a herd of
> **3–8** there, matching the 4.3–5.6 found here. The two disagree on nothing.

**The counter-intuitive part, and the reason to state the rule as "ask high":** none of
these policies changes the herd. It lands at **4.3–5.6 in all 32 cells**. Asking for 20,
asking for 12, and committing 18 / 22 / 26 wheat tiles are indistinguishable in realised
herd size. The winner wins on *money*, not on herd — it wins by **not** spending tiles and
crew-time on wheat that never converts into geese, leaving them for melon (§1.7), which
does pay. Lowering the target to a "realistic" 12 is actively the **worst** option in both
opponents: it buys nothing and forfeits the ask.

**The herd ceiling is real and is not Layer A's to fix.** Four mechanisms have now been
ruled out by direct measurement rather than argument — the first two here, and two more
(raising the planting cutoff; doubling the land to 100 tiles) in **§2.4a**, which traces
the ceiling to crew action throughput and is the fuller treatment:

- *Not the wheat sell-reserve.* `routing.py` reserves `(herd + 1) × _FEED_DAYS_BUFFER`,
  ratcheting one animal at a time. Widening it to eight animals of headroom (probe:
  `sim_phase4_wheat_reserve_probe.py`) moves the herd only 4.4 → 5.7, and money is
  non-monotone and entirely inside the seed spread. **Do not extend `DayIntent` with a
  feed-reserve field — it was tested and it is a null result.**
  > **Strengthened 2026-08-12 (§6.9): it is not merely null, it is negative.** Re-measured
  > under the cow portfolio, widening the reserve by 6 animals costs **−$5,888 mirror /
  > −$14,909 vs `pass`** and drives animal losses to 2.62 / 4.88 per episode — retained
  > stock converts into a herd the flow cannot feed. Buying feed and *retaining* feed are
  > not interchangeable: buying adds supply, retaining only relabels it.
- *Not wheat scarcity.* Shed wheat sits at 7–19 units against a 5-goose demand of 5/day.

What actually binds: `feedable_herd_growth`'s threshold grows as
`_FEED_DAYS_BUFFER × (herd + 1)` — 18 shed wheat to approve the 6th goose — while standing
wheat tiles are simultaneously displaced by the more valuable melon replant, falling to
1–9 tiles over days 15–22. The herd stalls where those curves cross.

**§1.6's ~20 goose target should be read as aspirational, not as a v1 spec.** It is
retained as the *ask* because asking high costs nothing and the gate enforces safety, but
Layer A must not be built to assume it will be met, and no downstream arithmetic should
depend on it (see §1.9's flagged egg line). Notably the crew is **31.7% idle** (`PASS`)
across a season with only ~13.6% of actions doing productive work, so the ceiling is a
*policy* artifact rather than an action-budget limit — closing it is a Layer B/C problem
(better dispatch or search), explicitly not a portfolio-targets one.

**Pacing interacts with melon posture — do not tune them separately.** Averaged over melon
policies the pacing order is P2 > P1 > P3 > P4; held at the winning melon policy it is
P2 > P4 > P3 > P1, identically in both opponents. Wheat-first falls from second to last
once melon is replanted, because its 26 wheat tiles crowd out the second cycle.

### 2.2 Layer B — routing and execution (per-turn, owns correctness)

Runs **every turn**. Takes the `DayIntent` and current state; emits
`{"farmer": [...], "hands": [[...], ...], "market": [[...], ...]}`.

Per-unit priority order, evaluated top-down, first satisfiable action wins:

1. **Feed** any animal with `fed_today == False`. `FEED` reads the **acting unit's
   inventory**, never the shed — so a unit servicing the coop block does one
   `PICKUP WHEAT n` and then feeds *n* animals as it walks. Batch the pickup.
2. **Water** any plant with `watered_today == False`. A plant's `consecutive_unwatered`
   starts at **1 on its planting day**, so a newly planted tile that is not watered the
   same day is one missed day from becoming a `WEED`. Never plant a tile a unit cannot
   also water this turn or the next.
3. **`CARE`** every animal (2–4x multiplier, §1.4).
4. **Harvest** any animal at or approaching `max_held`, then any mature plant.
5. **Deliver** — walk shed-adjacent and `DROP`/`PLACE` when inventory is worth banking.
6. **Plant / build** into empty tiles per the `DayIntent`, respecting the planting cutoff.
7. **`DIG`** weeds.
8. `PASS` — and log it as an idle turn, which is a signal, not a non-event.

Ordering rationale: 1–3 are *loss-avoidance* (a missed feed or water destroys an asset);
4–7 are *value capture*. Loss-avoidance always outranks value capture. This is why the
loop is priority-ordered rather than scored — the top three items have effectively
infinite relative weight.

> **Phase 3 implementation note (2026-08-09).** `agent/routing.py`'s `_TIER_ORDER` is
> `FEED, WATER, CARE, HARVEST, COLLECT_FERTILIZER, DELIVER, DIG, BUILD, PLANT`, which
> differs from the list above in two deliberate places. Recorded here so neither reads
> as drift:
> - **`COLLECT_FERTILIZER` is a tier, and the list above predates it.** It comes from
>   §1.6a, which post-dates this section, and sits directly after `HARVEST` because it is
>   collected on a visit the unit is *already* making to feed/care/harvest that animal —
>   one action, no extra walk.
> - **`DIG` runs before plant/build, not after (step 7 vs step 6).** `DIG` turns a `WEED`
>   into `None`, which is precisely the tile state `PLANT` and `BUILD` require, so digging
>   first *supplies* the planting tier rather than competing with it. Reversing them would
>   leave a weed blocking a tile for a full extra turn cycle.
>
> Everything else matches, including step 5 `DELIVER` — which was missing from the
> implementation until the 2026-08-09 review found the module docstring claiming it.

**Layer B owns every defensive check in CLAUDE.md development rule 3.** Each check is a
guard clause in the action builder, and every rejected action increments a named counter.
Concretely, before emitting:

| Action | Must verify |
|---|---|
| `PLANT` | `tile is None` (a `WEED` is `{"kind":"WEED"}`, **not** `None`) · seed present in `private["seeds"]` · unit standing on tile · no other unit issuing `PLANT` for the same seed this turn |
| `WATER` | unit standing on tile · tile is a `PLANT` · **`watered_today == False`** — re-watering an already-watered plant is a silent no-op that burns the turn |
| `FERTILIZE` | unit standing on tile · tile is a `PLANT` · `FERTILIZER` in **this unit's** inventory (not the shed). **No idempotence gate** — unlike `WATER`/`FEED`/`CARE`, re-fertilizing is *not* a no-op: it extends `fertilized_until_day` via `max(current, day + 2)`. Do not add an "already fertilized" check. |
| `HARVEST` | unit standing on tile · tile is `PLANT` or an occupied animal structure · `yield_units > 0` · **for a one-time crop (wheat/carrot/melon), the plant is also mature: `day - planted_day >= first_yield_day`.** `_new_plant` sets `yield_units = 1` on the planting day itself, so `yield_units > 0` alone approves a guaranteed silent no-op for the entire immature window — 10 days for melon. Ongoing crops and animals have no equivalent gate; they start at `yield_units = 0` and only accumulate once actually harvestable. |
| `FEED` | wheat in **this unit's** inventory · tile is an occupied animal structure · **`fed_today == False`** — re-feeding is a silent no-op *and* wastes the wheat check |
| `CARE` | tile is an occupied animal structure · **`cared_today == False`** |
| `COLLECT_FERTILIZER` | tile is an occupied animal structure · **`fertilizer_available == True`** |
| `PLACE` (animal) | unit on a matching **unoccupied** structure · animal in unit inventory |
| `PLACE` (shed drop) / `DROP` | unit is **shed-adjacent** (one of the four centre shed-access tiles) · **the standing tile itself is not `"LOCKED"`** · item present in unit inventory · shed has room. `DROP` additionally: a **full** shed does not just no-op the action — inventory items are unconditionally cleared regardless of whether the room-limited take succeeded, so `DROP` into a full shed **destroys** the held goods, not merely wastes the turn. |
| `PICKUP` | unit is **shed-adjacent** · **the standing tile itself is not `"LOCKED"`** · `shed[item] > 0`. Seeds are **not** pickup-able — they live in `private["seeds"]` and `PLANT` consumes them directly |
| `DIG` | `tile is not None` · **`tile != "LOCKED"`** · tile is **not an occupied animal structure** (`DIG` cannot remove a placed animal, only plants, weeds, and empty coops/pastures) |
| `BUILD_COOP` / `BUILD_PASTURE` | `tile is None` |
| `BUY_PRODUCT` / `BUY_ANIMAL` | `sum(shed.values()) < shedCapacity` — both **fail outright** when full · **`money >= price`** |
| `BUY_SEED` | **`money >= price`** — note this one has **no** shed check; seeds bypass the shed entirely |
| `SELL` | **`shed[item] > 0`** — `SELL` reads the shed only, never unit inventory |
| any market order | queue length < `maxMarketOrdersPerTurn` (10); extras are silently dropped · every `BUY_*`/`SELL` order needs 3 elements and `n > 0`, or `_parse_order` drops it |

> **Every row above was re-derived directly from `_apply_unit_action` and `_commit_unit`
> during the Phase 2 merge-gate review, not transcribed from an earlier summary.** The
> table previously omitted the `HARVEST` maturity gate, the `WATER`/`FEED` idempotence
> gates, the `BUY_*` money check, and the `CARE`/`COLLECT_FERTILIZER`/`DIG`/`PICKUP`/
> `DROP`/`SELL`/`BUY_SEED` rows entirely — and `actions.py` faithfully reproduced those
> omissions. Treat this table as the contract; when in doubt, re-read the engine branch.
>
> **Phase 3 addendum:** re-deriving `PICKUP`/`DROP`/`DIG` while implementing G1–G7 found
> one more instance of the same pattern. `_apply_unit_action` rejects *every*
> non-movement, non-`PASS` action outright when the acting unit's own tile is
> `"LOCKED"` (`if tile == "LOCKED": return`, checked once, before the op dispatch) — and
> a hand can legally be standing on a locked tile: `_spawn_hand` places hands on the four
> shed-access tiles regardless of quadrant lock state. Every guard whose positive check
> already requires `isinstance(tile, dict)` was already safe (a `"LOCKED"` string fails
> that check for free), which is every guard except these three, since none of them
> inspect `tile`'s *type* at all. Added explicitly above rather than left implicit.

Every one of these failure modes is a bare `return` in `_apply_unit_action` — no error,
no log, turn consumed. Per critique §4.10, **leaking production to silent no-ops is the
realistic way this project loses**, not being out-thought.

**Selling is continuous, not batched.** Two corrections from the critique feed this:

- Same-turn `HARVEST` → `DROP`/`PLACE` → `SELL` works, because all unit actions resolve
  before `_process_market()` within a turn (§4.7). There is no forced overnight cadence.
- `shedCapacity` (100) is a cap on `sum(shed.values())` across **all** items, and
  end-of-day overflow is **silently discarded** (§4.8). A 20-goose farm produces ~40 eggs
  a day; the shed jams in under three days if selling is deferred.

Sell sizing is per-product, keyed off distance from `I0` on that product's own glut
curve: unbounded for egg and wheat (flat curves), tightly capped and spread across turns
for melon and wool.

### 2.2a Routing algorithm and tile layout — RESOLVED by simulation (2026-08-08)

§2.2 fixes the *priority order* but not how a unit picks which tile to visit next, and
§2.4 argued for clustering without measuring it. Both were settled in one 2×2 factorial
experiment (layout × router) on a day-15 board carrying the §1.6 portfolio — 20 geese,
2 sheep, 15 wheat, 12 melon, 10 hands + farmer. Full tables:
`docs/research/simulation-results.md`.

| Factor | Level | coverage | walk fraction | router ms/turn |
|---|---|---|---|---|
| **layout** | **clustered (shed-outward)** | **0.896** | **0.657** | 0.1684 |
| layout | spread (interleaved) | 0.740 | 0.739 | 0.1906 |
| router | **greedy nearest** | 0.814 | 0.704 | **0.1721** |
| router | zone (partitioned once/day) | 0.822 | 0.693 | 0.1869 |

**Decision 1 — cluster structures shed-outward. This is the decision that matters.**
Clustering is worth **+15.6 coverage points** (0.740 → 0.896, a 21% relative gain) and
−8.2 points of walking, and keeps **19–21 crop tiles alive against 13–14** on a spread
board. Coverage is the metric that counts: a missed watering is an unrecoverable loss, and
at 0.740 a plant misses roughly every fourth day against a two-miss death rule. Build
coops and pastures on the tiles nearest the four shed-access tiles and let crops fill
outward. §2.4 called shed-adjacency "the single strongest argument for clustering" on
reasoning alone — that is now measured.

**Decision 2 — use greedy nearest-unclaimed. Do not build the zone router.** Zone
assignment bought **+0.8 coverage points** for **+8.6% router time** and materially more
code. That is inside noise beside the layout effect. Greedy wins on simplicity at equal
effect; revisit only if profiling in Phase 6 shows routing quality (not plan enumeration)
is the binding constraint.

**Two implementation requirements the experiment surfaced, both non-optional:**

- **Assignments must persist across turns.** With each unit re-picking the globally
  nearest task every turn, several converge on the same tile and thrash: measured
  **~2/3 of all actions spent walking**. One unit per task, held until the task is done or
  becomes invalid.
- **Cap feeders at the number of unfed animals.** Without the cap every unit stampedes the
  shed whenever any animal is hungry, producing **478 `PICKUP`s for 331 `FEED`s**. Relatedly,
  never `DROP` wheat a unit is still carrying for feeding.

**Router cost is negligible and must stay that way.** Worst arm **0.15–0.19 ms/turn**
across repeat runs (wall-clock varies; the ordering does not) = **~0.02%** of the ~1s
`actTimeout`. Even at a pessimistic 20× Kaggle derate that is **under 0.4%** of one
action's budget. This constraint binds twice: Layer C replays Layer B as its rollout
policy (§2.3), so any router cost multiplies through the entire v2 rollout budget.

> **What this does not settle.** Best measured coverage is **0.896** — one obligation in
> ten still missed, and no arm reaches Phase 3's zero-loss acceptance bar. Clustering and
> router choice are necessary, not sufficient; the batching and pathing work the prototype
> skips is still Phase 3's job.

### 2.3 Layer C — planning / search (v2)

**Why search and not RL, specifically here.** This is not a generic tradeoff. Three
engine facts decide it:

1. **The farms are physically separate.** `interpreter()` only ever applies player `i`'s
   actions to `farms[i]`; no branch of `_apply_unit_action` can read or mutate the
   opponent's tiles, units, shed, or money. The only shared mutable state is
   `obs.market` and `obs.town`. **There is no adversarial game tree.** The problem is
   single-agent planning against an exogenous price process (critique §2.1).
2. **The forward model is cheap.** Calling `interpreter()` directly, measured on the dev
   machine: **0.129 ms/step on a full board** (7,782 steps/sec); a 24-turn day rollout is
   3.1 ms; a full 720-turn game is 0.09 s. `deepcopy` of both full farms is 0.39 ms, so
   branching is nearly free (critique §2.2).
3. **The action space is hostile to a learned policy.** One farmer action from ~15 op
   types with arguments, plus one action per hand where the hand count is *variable* and
   reaches 10–15, plus an **ordered** list of up to 10 parameterized market orders. That
   is a variable-cardinality, structured, mixed discrete/parametric action space with an
   order-sensitive component — a research-grade encoding problem (critique §3.2).

So: the thing RL would have to learn, search can simply evaluate — using the *real* game
rules, with no approximation error, for 0.129 ms a step.

**Performance budget — MEASURED 2026-08-13, not extrapolated (§6.1).** The table below
was assumed; it is superseded, not deleted, so the magnitude of the original guess stays
visible:

| Assumed slowdown | Engine steps per 1s action budget | 24-turn day-rollouts per turn |
|---|---|---|
| 3x | 2,594 | 108 |
| 5x | 1,556 | 65 |
| ~~8x (design assumption)~~ | ~~973~~ | ~~41~~ |

**Measured, both components separately (§6.1: interpreter() 1.46x, deepcopy 3.16x, 80
probes, re-confirmed at 1.27x/2.62x on a second portfolio build):**

```
one 24-turn day-rollout = 24 x (interpreter derate x 0.129 ms) + (deepcopy derate x 0.39 ms)
                         = 24 x (1.46 x 0.129) + (3.16 x 0.39)
                         = 24 x 0.188 + 1.232
                         ≈ 5.75 ms
```

| | value |
|---|---|
| Cost per 24-turn day-rollout | ~~**~5.75 ms**~~ |
| **Day-rollouts per 1s action budget** | ~~**~170**~~ |

> ## ⚠ The arithmetic above is INCOMPLETE and its ~170 figure is wrong by 3–5x
> *Corrected 2026-08-13 by direct end-to-end measurement:
> `docs/research/simulation-results-planner-budget.md`.*
>
> It counts `interpreter()` and one `deepcopy` — and **omits `route_turn`**. Layer B *is*
> the rollout policy (see "What Layer C actually searches over" below), so every one of
> the 24 rolled turns runs a full Layer B decision *in addition to* the engine step. That
> is not a detail; it is most of the cost.
>
> **Measured end to end**, 12 snapshots × 3 seeds × 3 runs, Layer B as rollout policy,
> `PASS` opponent, Kaggle derate applied:
>
> | rollout depth | Kaggle-est **mean** per candidate | Kaggle-est **worst** | candidates in 55% of budget |
> |---|---|---|---|
> | **1 day** | **12–18 ms** | **27 ms** | **~20** |
> | 2 days | 24–34 ms | 51 ms | ~10 |
>
> **Design Layer C to ~14–17 candidates at 1-day depth.** That still clears the ~10–20 the
> design calls for, so the conclusion survives — but the margin is **4x, not 40x**, and
> sizing against ~170 would have been a real `actTimeout` risk rather than a conservative
> one.
>
> **Cost scales with herd size, not tile count.** A 6-plant/10-animal board costs more to
> roll than a 30-plant/0-animal one, and a deliberately-constructed 43-plant dense board is
> *not* the worst case — animals generate daily `FEED`/`CARE`/`HARVEST`/
> `COLLECT_FERTILIZER` chores for every unit where a plant generates one `WATER`. Since
> §6.9 raised the sustainable herd from ~5–6 to ~8–10, rollout cost rose with it.
> **Re-measure this budget if the herd target moves again** (Open Question 9).

> ## ⚠ IMPLEMENTED 2026-08-14 — the machinery works, the objective does not
>
> Layer C is built (`agent/planner.py`), its watchdog is re-verified against the shipped
> module (worst **360.7 ms** of 1,000, zero `actTimeout` violations under 100x injected
> cost inflation), all five guards are proven to discriminate, and it evaluates **14.4
> candidates per decision**. It also **loses to v1: 6W–44L–0T over 50 head-to-head
> episodes, mean −$5,696**, with 68 animal losses against v1's zero.
>
> **It ships disabled** (`main._PLANNER_ENABLED = False`). The cause is the objective, not
> the search: a rollout horizon short enough to fit the budget is shorter than this game's
> 2–10 day production lead times, so the score cannot see an investment pay back and
> systematically prefers cash retention. Crediting capital and standing yield removes most
> of that bias and still loses once a real opponent contests the market — the
> `pass`-arm's +$2,054 did not survive mirror play, the **fourth** time that lesson has
> been recorded here. Full evidence:
> `docs/research/simulation-results-planner-scoring.md`.
>
> Everything below this box is the validated design and remains accurate; it is what a
> v2.1 with a corrected objective would build on.

#### Runtime safety — the `actTimeout` watchdog (validated 2026-08-13, implement exactly)

A budget computed offline can be wrong. This is the layer that protects against that, and
it is a **design requirement, not an implementation detail**. Full stress evidence:
`docs/research/simulation-results-planner-budget.md`.

**Layer 1 — budget bound.** `_PLANNER_BUDGET_MS = 450`, i.e. **45% of the 1,000 ms
`actTimeout`**. The remaining 550 ms is deliberate slack so a single pathological rollout
that overruns the planner's own budget still cannot reach the timeout.

**Layer 2 — three runtime checks.** `worst_candidate_ms` lives in a `PlannerState`
threaded turn-to-turn exactly like `RouterState` (explicit, deep-copyable, never hidden
module state), holding the most expensive candidate seen so far *this episode, on this
hardware*.

| # | check | when | action on trip |
|---|---|---|---|
| 2a | **Cold gate** — `worst_candidate_ms × 1.25 > budget` | before the *first* candidate | skip planning entirely; return Layer A's intent |
| 2b | **Between candidates** — `elapsed + worst_candidate_ms × 1.25 > budget` | after each candidate | stop; return best-so-far |
| 2c | **Intra-rollout deadline** | **every turn** inside the rollout loop (`check_every = 1`) | raise `DeadlineExceeded`; abandon that candidate **unscored**; return best-so-far |

Before any measurement exists, `_COLD_START_CANDIDATE_MS = 40` (worst measured 1-day cost,
rounded up) stands in.

**Layer 3 — failure containment.** The planner catches its own exceptions and returns
Layer A's intent. `main.py`'s `agent()` guard is the outer net, never the first line of
defence — that guard converts a raising turn into `PASS`, forfeiting 240+ unit-actions,
whereas a planner that swallows its own fault gives up only the search.

**The safety property that makes this sound:** `best_intent` is initialised to Layer A's
unmodified intent, and candidate 0 *is* that intent. **Bailing at any point — cold gate,
between candidates, mid-rollout, or on an exception — degrades to exactly v1's shipped,
currently-live behaviour.** There is no state in which the planner returns something
half-formed, and no path by which it returns nothing.

**Measured under deliberate cost inflation** (17 candidates, 1-day depth, 450 ms budget):

| scenario | evaluated | total ms | over `actTimeout`? |
|---|---|---|---|
| normal | 17 | 163–218 | **no** |
| 5x slower than estimated | 7–11 | 359–420 | **no** |
| 30x slower | 1 | 335–457 | **no** |
| 100x (absurd) | **0** — cold gate declines to plan | **0.002** | **no** |
| **worst across all scenarios** | | **445.9 (44.6% of budget)** | **no** |

Watchdog overhead is negligible and was measured, not assumed: 0.21–0.26 µs per
between-candidate check, and **0.061–0.074 µs/turn** for the intra-rollout check —
0.0015 ms per 1-day rollout, or 0.00015% of `actTimeout`. That is what licenses checking
every turn rather than amortising. **An earlier draft checked every 4 turns and produced a
1,171 ms `actTimeout` violation under stress**; `check_every = 1` is a shipped requirement,
not a preference.

**Implementation gotcha, found by the benchmark crashing on it:** the planner's env stub
must carry **`info`** as well as `configuration`. `_end_of_day` reads
`env.info.get("seed", 0)` (`kaggriculture.py:857`) to seed weed-spawn and shop-unlock RNG.
`main.py`'s `_CanaryEnv` lacks `info` and gets away with it only because the canary never
crosses a day boundary — **a planner crosses one on every rollout.**

**Critical implementation constraint:** search must call `interpreter()` on a copied
state **directly**. `env.run()` costs 4.7 ms/step — a **36x** overhead that is entirely
its per-step deepcopy and JSON logging. This is why `agent/state.py` must keep the
agent's working state in (or trivially convertible to) the engine's own dict format. It
is a v1 decision with a v2 payoff, and retrofitting it later is expensive.

**What Layer C actually searches over.** Not raw actions — *day intents*.

> ## ⚠ The struct below is the GEESE-ERA shape and is stale
> *Corrected 2026-08-13.* It lists `n_geese_to_buy`; `geese_target` has been **0
> unconditionally** since Phase 4b (§1.6), so that axis is dead — perturbing it cannot
> change an episode. It also invents fields (`plant_mix`, `buy_land: bool`,
> `sell_schedule`) that do not correspond to anything Layer B reads.
>
> **Search over the real `routing.DayIntent`, which is what Layer B actually consumes:**
>
> ```python
> DayIntent(hire_hands, land_target, geese_target, sheep_target,
>           cow_target, crop_targets: dict[str, int], sell_floor: dict[str, int])
> ```
>
> Candidates are **coordinate-wise neighbours of Layer A's own output** — take
> `portfolio.decide(parsed)` and perturb one field. The axes that actually move under the
> shipped cow-centric portfolio, as enumerated and cost-measured in
> `docs/research/sim_planner_budget.py`'s `candidate_variants`:
>
> | axis | perturbations | why it is live |
> |---|---|---|
> | `cow_target` | −4, +4, +8 | the core revenue engine (§1.6); herd is supply-limited, not ask-limited (§6.9) |
> | `sheep_target` | −1, +1, +2 | shallow optimum at 1–2, reopened by §6.9 (Open Question 9) |
> | `hire_hands` | 8, 12, 14 | fib cost curve turns sharply past 12 (§2.4) |
> | `land_target` | 1, 2, 3 | 3 loses money under both measured configs (§2.4b) — worth re-testing per-state |
> | `crop_targets["MELON"]` | ±5 | bounded prize, contested (§1.7/§1.8) |
> | `crop_targets["WHEAT"]` | ±4 | feed supply, now interacting with the §6.9 top-up |
>
> **`geese_target` is deliberately not an axis.** Do not reintroduce it without
> re-measuring: §1.6's crowding note shows a nonzero goose target starves cows of the feed
> gate's per-turn allowance. `sell_floor` is also left un-perturbed for v2.0 — §1.8's
> posture already adapts it to observed opponent melon, and searching over it duplicates a
> mechanism that is measured and working.
>
> With 1 baseline + 16 perturbations that is **17 candidates**, which the corrected budget
> above accommodates at 1-day depth with ~20 worst-case slots.

~~Each candidate is a small struct: `{n_hands, plant_mix, buy_land: bool, n_geese_to_buy,
melon_posture, sell_schedule}`.~~ For each candidate:

1. `deepcopy` the reconstructed engine state.
2. Overwrite Layer A's output with the candidate intent.
3. Roll forward 1–3 days by calling `interpreter()`, using **Layer B as the rollout
   policy** for our side and `PASS` for the opponent.
4. Apply the exogenous price drift (below).
5. Score by Δ(money + liquidation value of shed at current marginal prices).

Enumerate ~10–20 candidates that differ along one axis each (one more hand, one fewer
melon tile, buy land now vs. tomorrow). This is coordinate-wise improvement over a
sensible default, not exhaustive search, and it fits the budget with room to spare.

**Modelling the opponent's market impact — it is exactly recoverable, not guessed.**
Town consumption is fully deterministic given `step` and `obs["town"]["unlocked_shops"]`,
both public (`_town_consume`, `kaggriculture.py:705-727`); it is never clamped at
realistic inventory levels. Our own orders are known. Therefore, per item per turn:

```
opponent_net_volume = Δmarket_inventory + town_consumption − our_sells + our_buys
```

Track this over a trailing window and inject it into rollouts as a per-day exogenous
drift on `market["inventory"]`. **Caveat:** units sold at the $1 floor are *not* added to
market inventory, so the reconstruction is ambiguous for any product sitting on the
floor. Treat floored products as unrecoverable and fall back to zero drift for them.

### 2.4 Hand hiring — hire ~10, and treat it as near-free

`_hire_cost` is `mult * _fib(n)` with `_fib(0) = 1`, resetting daily.

| Hands | Cumulative daily cost | Extra actions/day |
|---|---|---|
| 5 | $12 | 120 |
| 8 | $54 | 192 |
| **10** | **$143** | **240** |
| 12 | $376 | 288 |
| 15 | $1,596 | 360 |

A 20-goose, 30-crop-tile farm needs ~50 animal actions (feed + care + harvest every other
day), ~30 waterings, plus planting, harvesting, delivery and movement — comfortably
200+ actions/day against 24 per unit. **~10 hands is the default**; the curve turns
sharply past 12. Two constraints Layer B must respect:

- `HIRE` is a **market order**, so at most 10 hires fit in one turn.
- `_spawn_hand` places hands on the four shed-access tiles at board centre — **including
  tiles in locked quadrants**, which they must walk out of. A hand working a far corner
  loses ~9 of its 24 actions to walking, which is the single strongest argument for
  clustering same-type tiles near the shed.

### 2.4c `hire_hands > 10` is unreachable, and the field's "14" is a peak, not a level (2026-08-15)

**Decision: `_HIRE_HANDS = 10` stands, measured in both directions.** Evidence:
`docs/research/simulation-results-strawberry-portfolio.md` §3.

**The upward direction is not tunable — it is structurally blocked.** `_hire_orders`
returns `[]` unless `hour == 0`, and at hour 0 issues `min(want, MAX_MARKET_ORDERS_PER_TURN)`
= at most **10**. Verified directly: `hands_wanted` of 12, 14 and 16 all issue exactly 10
orders, and hour 1 issues 0. Candidates `hire flat 12` and `hire flat 14` were therefore
**byte-identical to baseline (+$0)** — the same artifact the cow, sheep and feed-gate
passes each hit. Two clamped values were included specifically so it could not hide as one
unexplained null.

**The premise behind raising it was a peak-vs-mean misreading, now corrected.**
`competitor-strategy-analysis.md` read `peak_crew = 14` from the public dataset as a
standing crew. **`_end_of_day` sets `farm["hands"] = []` every night**
(`kaggriculture.py:858`) — confirmed in live replays (day 9 h23: 10 hands → day 10 h0: 0 →
h1: 10). `peak_crew` is a single-day maximum; the comparable quantity is `total_hires / 30`:

| | mean hands hired/day | peak |
|---|---|---|
| top band (≥3000) | **8.8** (264/30) | 14 |
| **us** | **9.9** (298/30) | 10 |

**We already hire more per day than the top band.** Their edge is a spike on the days it
pays, which needs HIRE issued across more than one turn — currently forbidden by the
`hour != 0` guard.

**And the cost curve makes the upward direction implausible regardless:** 12 hands is
$376/day, **14 is $986/day = $29,580/season** — 58% of our $50,650 mean output — worked by
a crew already idling 54.6% of the afternoon.

**Downward ramps were measured and all lose:** `6→10→14` −$992, `8→12→14` −$2,761,
`6→8→12→16` −$439 (mirror, seeds 1–3; the "high" ends all clamp to 10, so these really
test reducing early hiring).

### 2.4a Why the crew idles ~40% while the herd is stuck at ~5 — DIAGNOSED (2026-08-10)

Phase 4's pacing grid left an unexplained result: the goose herd sits at **4.3–5.6 across
all 32 policy cells** while the crew idles **31.7% of unit-actions on seed 1 (39.2% mean
across 8 seeds vs `pass`, 41.4% vs mirror)**, with money and wheat both in surplus. That
was flagged as "the most likely route to a materially higher score" and is now traced.
Evidence and reproduction: `docs/research/sim_phase4_idle_diagnosis.py`.

**Three plausible explanations were tested and refuted. All numbers are measured, not
argued.**

| Hypothesis | Verdict | Evidence |
|---|---|---|
| Coop construction / animal placement is the bottleneck | **Refuted** | Geese never accumulate in the shed (0 on all but 3 days). Only **10 geese were bought all season** — the pipeline is starved at the *purchase* gate, not at placement. |
| Dispatch fails to claim available work | **Refuted** | Of all idle unit-actions, only **0.8%** had a claimable PLANT that dispatch declined. Idle is genuinely "the tier order is exhausted". |
| Land scale — the farm is smaller than §1.6 assumes | **Fact, but refuted as the cause** | The farm does cap at **50 tiles, not 100** (see below). But buying land whenever affordable reaches 100 tiles and moves the herd only **4.4 → 4.5**, while *costing* ~$5,000 — the crew cannot work the tiles it already has. |

**What idle time actually is.** Idle is ~1% during hours 0–9 and rises monotonically to
**85.8% at hour 23**. **96.5% of all idle unit-actions** are "an empty tile exists, but
`PLANT` is blocked because the hour is past `_LAST_PLANTING_HOUR` (9)". The farm finishes
its daily chores by roughly midday and then has nothing left that it is permitted to do.

**But the planting cutoff is not the bug, and raising it is actively harmful.** Sweeping
`_LAST_PLANTING_HOUR` from 9 upward cuts idle as expected — and wrecks everything else:

| cutoff | money (`pass`) | herd | idle% | plants lost | silent no-ops |
|---|---|---|---|---|---|
| **9 (shipped)** | **35,552** | **4.4** | 39.2 | **0.00** | **0** |
| 14 | 33,304 | 2.0 | 31.7 | 6.50 | 2 |
| 18 | 35,692 | 1.2 | 23.1 | 23.50 | 19 |
| 22 | 38,219 | 0.7 | 19.8 | 34.12 | 65 |

Plants planted late die unwatered, the health gate breaks, and the herd *falls* because
dead wheat is not feed. **`_LAST_PLANTING_HOUR = 9` is correct as shipped**; the idle time
is the price it pays.

**The real defect: task assignment is ordered by unit index, not by proximity.**
`refresh_assignments` iterates units in index order and marks each claimed tile `taken`.
A unit standing *on* a tile (distance 0, unbeatable) therefore loses that tile to a
distant, lower-indexed unit that happens to be processed first. The clearest instance is
the `PLANT` → `WATER` handoff: a unit that has just planted is already standing on the
tile and could water it next turn with zero walking, but measured over a season **only
44.3% of plants are watered by their own planter**; 55.7% are handed off, with a p90 delay
of **6 turns** and a max of **10**. That handoff cost is exactly what forced
`_LAST_PLANTING_HOUR` down to 9 in Phase 3 — the cutoff is treating a symptom.

**Fixing the handoff is worth ~11% and costs nothing.** Converting a unit's completed
`PLANT` into a `WATER` on the same tile, before any other unit can claim it, with the
cutoff left at 9:

| | money | herd | plants lost | animals lost | silent no-ops | shed discards |
|---|---|---|---|---|---|---|
| Shipped, vs `pass` | 35,552 | 4.4 | 0.00 | 1.88 | 0 | 0 |
| **Handoff fix, vs `pass`** | **39,289** | **5.0** | 0.00 | **1.00** | 0 | 0 |
| Shipped, vs mirror | 27,071 | 4.3 | 0.00 | 3.00 | 0 | 0 |
| **Handoff fix, vs mirror** | **30,225** | **5.2** | 0.00 | **0.88** | 0 | 0 |

**+$3,737 / +$3,154 mean, improving on 12 of 16 seed × opponent cells** (four regress
mildly, −$546 to −$3,031), animal losses roughly halved, and the health gate stays
perfectly clean. Raising the cutoff *on top of* the handoff fix still backfires, so the
two are not a package: **fix the handoff, keep the cutoff.**

**What this does not fix — and the honest conclusion about §1.6's ~20 geese.** The handoff
fix moves the herd only 4.4 → 5.0. Across four independent interventions — pacing policy
(32 cells), widening the wheat sell-reserve, raising the planting cutoff, and doubling the
land to 100 tiles — **nothing moves the steady-state herd out of the 4–6 band.** The
binding constraint is **crew action throughput**: ~11 units × 24 turns = ~264 actions/day,
of which ~48% is movement and only ~14–20% is productive work. §2.4's arithmetic above
("~10 hands is comfortable for a 20-goose, 30-crop-tile farm") assumed a walk fraction the
greedy router does not achieve. **§1.6's ~20-goose target is not serviceable in v1**, and
§2.1a's revision of it stands — now on much stronger evidence than the pacing grid alone.

**A separate Layer A bug this surfaced, for Phase 4.** The farm caps at 50 tiles because
the second `BUY_LAND` is attempted on a fixed day (day 10) when money happens to be $165
against a $2,000 price, and is never retried — money reaches $14,555 one day later.
Land intent must be expressed as *"buy when affordable and capacity justifies it"*, never
as a fixed day-list. Note however that simply buying all the land is a **$5,000 loss** at
current crew efficiency, so this is a correctness fix to how intent is expressed, not a
licence to expand.

### 2.4b The assignment-order fix is real but **conditional on Layer A** (Phase 3.5, 2026-08-10)

§2.4a diagnosed the assignment-order defect and recommended a small corrective phase.
Implementing it produced a result the diagnosis did not predict, recorded here because
it changes *when* the fix should land, not whether it is correct.

**The fix.** `refresh_assignments` assigns in unit-index order, so a unit standing on a
tile (distance 0) loses it to a distant, lower-indexed unit processed first. A two-pass
version — pass 1 accepting only a pick the unit is already standing on, pass 2 doing the
rest — raises plants watered by their own planter from **46.7% to 100.0%**.

**Its sign depends on the `DayIntent` it runs under.** Measured over 8 seeds vs `pass`,
with both the narrow patch used during diagnosis (completed `PLANT` → `WATER` on the same
tile) and the broader distance-0 pre-pass:

| `DayIntent` | unfixed | narrow patch | distance-0 pre-pass |
|---|---|---|---|
| `default_intent` — **what ships today** | **$23,388** (0.50 animals lost) | $18,432, 1/8 seeds | $21,414, 3/8 seeds |
| P2 × M2 — **Phase 4's selected policy, not yet shipped** | $35,552 (1.88) | $39,289, 6/8 seeds | **$40,464, 7/8 seeds** |

Both variants help under the intent Phase 4 chose (§2.1a, §1.7) and both hurt under the
Phase 3 placeholder, so this is not an artefact of how widely the fix was scoped — the
**intent** is the variable. §2.4a's "+11%, a small corrective fix worth taking before
Phase 4" was measured only under P2 × M2 and over-generalised; the honest claim is
**+$4,912 given Phase 4's portfolio, −$1,974 without it**, with animal losses tripling
(0.50 → 3.00) in the latter case.

**Consequence: the fix ships with `portfolio.py`, not before it.** Phase 3.5 therefore
landed only the land-retry correction below; the assignment-order change is built,
measured and covered by a skipped regression test
(`tests/test_routing.py::test_unit_standing_on_a_task_keeps_it_against_a_lower_indexed_distant_unit`),
to be un-skipped when Layer A lands. Applying it to today's agent would make today's
agent worse.

**The land retry (shipped).** Land intent is now a standing `DayIntent.land_target`
quantity rather than a `buy_land` flag raised on fixed days, so an attempt deferred for
lack of funds is retried instead of abandoned — the day-10 failure in §2.4a
($165 against $2,000, never retried, farm capped at 50 tiles) cannot recur. The target
is **2 quadrants, not the 3 §6.5's prose describes**: the retry finally makes the 3rd
reachable, and measuring it shows reaching it *loses* $900 (`pass`) / $862 (mirror) with
plant losses rising 0.00 → 0.50 — the same effect §2.4a measured at full scale. Keeping
2 is not a no-op: the old code reached 2 only because day 0 happens to be affordable, and
a standing target reaches it on whatever day funds allow.

> **Correction to §2.4 above.** Its arithmetic — "~50 animal actions, ~30 waterings…
> comfortably 200+ actions/day against 24 per unit, so ~10 hands is the default" —
> assumes a walk fraction the greedy router does not achieve. Measured over a season:
> **~48% of unit actions are movement, ~31–41% are `PASS`, and only ~14–20% is
> productive work**. The hand *count* stands (the fib curve still turns past 12); what is
> wrong is the implication that 10 hands can service §1.6's full portfolio. They cannot —
> see §2.4a.

### 2.5 Endgame — a liquidation race, not a risk dial

The first-pass analysis proposed comparing `farms[opp]["money"]` and shifting risk
posture. That is deleted (critique §4.4). It keys off a biased signal — banked money
excludes the opponent's hidden shed, up to 100 items, a five-figure blind spot at melon
prices — and it inverts the actual incentive.

Replace with two mechanical rules:

1. **Per-crop planting cutoff.** Stop planting crop *c* after
   `last_day − first_yield_day(c) − delivery_buffer`. This is a deadline computed from
   `CROPS`, not a risk posture: melon stops around day 18, wheat runs until ~day 27.
   A crop that can be harvested and sold before the end is pure profit regardless of who
   is ahead.
2. **Front-run the forced liquidation.** Unsold inventory scores **zero**
   (`reward = farms[player]["money"]`), so *both* players must dump before the final turn.
   For any product with a steep `above_target` — melon (3.60) and wool (3.20) above all —
   whoever sells second sells into a crashed market. Begin scheduled premium liquidation
   from roughly **day 25**, spread across turns, ahead of the opponent's dump. Egg and
   wheat need no such schedule; their curves are flat.

### 2.6 Module layout and dependency direction

Extends the structure in `CLAUDE.md`, preserving its one-way rule:

```
main.py
  └─> agent/
        constants.py    engine mirrors (§1.2) + all thresholds. No logic.
        state.py        raw obs → internal state; ALSO builds engine-format state
                        for rollouts. The only module that touches raw obs.
        market.py       price function replica, marginal/cumulative revenue,
                        sell sizing, opponent-volume reconstruction (§2.3)
        portfolio.py    Layer A
        routing.py      Layer B — unit assignment and pathing
        actions.py      Layer B — action builders + every defensive guard (§2.2)
        planner.py      Layer C (v2 only)
        telemetry.py    no-op counters, run_log.jsonl rows
```

Dependency direction: `main.py → planner → portfolio → routing → actions → market →
state → constants`. No cycles. Per the OCP/DIP exception in `CLAUDE.md`, these are
concrete modules with direct imports — no ABCs, no injection container.

---

## 3. Escalation Path

### 3.1 v1 — heuristic agent, corrected portfolio

**Scope:** Layers A and B. No search.

**Done means:**
- [ ] Runs a full 720-turn episode with zero exceptions and zero `actTimeout` violations.
- [ ] Silent-no-op counter (§2.2) is **< 5 per episode**. This is the acceptance gate that
      actually matters.
- [ ] Zero plants lost to missed watering, zero animals lost to missed feeding, across a
      full episode. Both are directly countable from telemetry.
- [ ] Shed never hits `shedCapacity` at end-of-day (no silent discard events).
- [ ] Runs the §1.6 portfolio: ~20 geese with daily `CARE`, own-grown wheat feed,
      ~15 melon tiles with the §1.8 posture table, 1–2 sheep, ~10 hands/day, all three
      land quadrants purchased.
- [ ] **Final money ≥ $25,000** vs. `starter` (`docs/spec.md` gate, §5 below).

**Evidence to move on:** v1 is submitted, stable, and rated. Move to v2 **on schedule,
not on a trigger** — see §3.2.

### 3.2 v2 — single-agent rollout planning (the intended competitive submission)

**This is promoted from a conditional add-on to the planned deliverable.** The original
gated search behind "v1 beats `starter` ≥60%". That gate is near-vacuous: `starter` is a
single-tile carrot loop netting **+$504 across an entire 30-day season**, and `pass`
finishes exactly where it started at $3,000 (critique §4.2). Almost anything that farms
more than one tile clears it, so passing it is not evidence of competitiveness and
cannot be a decision boundary.

**Scope:** Layer C — candidate day-intent enumeration, rollout through the real
`interpreter()`, exogenous drift model.

**Done means:**
- [ ] Layer C runs within the `actTimeout` **on real Kaggle hardware**, verified by a
      canary submission (§6.1), not by extrapolation.
- [ ] ~~≥40 day-rollouts per decision~~ **≥14 candidate evaluations per decision at 1-day
      depth**, or the candidate set is trimmed until it fits. Corrected 2026-08-13: the
      ~40/~170 figures came from arithmetic that omitted `route_turn`; measured cost is
      12–27 ms per candidate (§2.3).
- [ ] v2 beats v1 head-to-head in **≥60% of 50+ self-play episodes**. This is a
      meaningful gate because v1 is a real opponent, unlike `starter`. **This is the
      primary criterion** — the money target below is a regression floor, not evidence.
- [ ] Final money vs. `starter` improves materially over v1 — ~~**≥ $40,000** per the
      §1.9 model~~ **≥ $76,700 (+10% over v1's measured $69,692)**, re-derived 2026-08-13.
      The old $40,000 bar was set when v1 measured $40,065 and is now **beaten by v1 alone
      by +74%** — it would have certified a planner that made the agent worse. See §5.3.
- [ ] Zero `actTimeout` violations with the §2.3 watchdog active, including its
      cold-gate and intra-rollout paths, verified on real Kaggle hardware.

**Evidence to stop here:** if v2 holds a stable top-10 rating, **stop**. All top-10 places
pay $5,000 identically (`docs/spec.md` §2), and the rating is indifferent to coin margin.
There is no economic return on 1st over 10th, and further work only adds regression risk
to a working submission.

### 3.3 v3 — learned value function (optional, unlikely to be reached)

**Scope:** regress state features → final money on logged rollouts; use it to truncate
Layer C rollouts early, evaluating more candidates in the same budget. Scalar output,
small model, CPU-trivial, no action-space encoding required.

**Only start if all three hold:**
1. v2 is submitted and validated on the live ladder.
2. It demonstrably plateaus **below** a top-10 rating.
3. Profiling attributes the gap to **evaluation quality** — the rollout scoring is wrong —
   rather than to plan enumeration being too narrow. If it is the latter, widen the
   candidate set; that is far cheaper.

---

## 4. Explicit Non-Goals

### 4.1 No minimax, ISMCTS, or determinization

**Not a cost decision.** These are affordable: at 0.129 ms/step, ISMCTS with a few
hundred determinizations per decision fits the budget (critique §2.2). They are excluded
because **there is nothing adversarial to search.** The farms are physically separate; the
opponent cannot block, attack, race for a tile, or deny anything except market headroom
(§2.3, finding 1).

Determinization would sample the opponent's hidden `private` — shed contents, seed counts,
unit inventories. But the opponent's effect on us is mediated *entirely* through nine
prices, and we observe those prices exactly, every turn. Sampling what they hold tells us
almost nothing we need. The one genuine blind spot is their endgame shed inventory, and
that is better handled by a bounded estimate — the shed holds at most 100 items — than by
a sampling machine.

### 4.2 No RL policy over the raw action space

Excluded because search **dominates** it on this problem's structure, not because of the
schedule alone.

Note explicitly: **the environment is not the bottleneck.** A full 720-turn self-play
episode costs 0.09 s of simulation on one core; on 12 cores that is on the order of
10⁵–10⁶ episodes/hour of raw throughput, and a CUDA machine is available. Training
wall-clock was never the problem (critique §3.1). The action space is: variable
cardinality (one action per hand, hand count 10–15 and changing daily), mixed
discrete/parametric ops, and an **ordered** 10-slot market queue. Encoding that is
research-grade work, and the one deep-RL entry that placed well in a comparable
competition (Lux AI Season 2, FLG at 4th) needed imitation learning, architecture search,
transfer learning and dedicated performance engineering stacked together (critique §3.2,
§4.9). Not a 7-week job — and not worth doing when a 0.129 ms exact forward model is
sitting right there.

**The "train against heuristic v1 as a sparring partner" idea is sound and still
rejected.** Because the farms are separate, the opponent is not a source of
non-stationarity in our own state transitions — it only perturbs a price vector — so
training against a fixed heuristic would transfer to ladder play better than usual. The
idea is correct on its own terms. But it fixes the wrong bottleneck: cold-start was never
binding, action-space encoding is, and a sparring partner does nothing about that
(critique §3.3).

### 4.3 No general predictive opponent modeling

The shared market already aggregates the opponent's behaviour for free —
`obs["market"]["prices"]` and `["inventory"]` are public every turn, and per §2.3 the
opponent's per-item net volume is *exactly reconstructible* from public state. A
live-price-reactive agent is already implicitly opponent-aware without an inference step.

**The one exception is melon-race detection (§1.8), and it belongs in v1, not v2.** It is
not opponent modeling in any meaningful sense: it counts melon tiles in
`farms[opp]["tiles"]` — public state — once per day and indexes a three-row table. Melon
has ~158 units of shared headroom, a 10–12 day lead time, and a commitment that becomes
visible the instant the opponent plants. If both players commit ~26 tiles they split
~$26.7k; if one takes the position alone it captures ~$21.7k. That is a genuine,
observable, high-stakes commitment game (critique §4.5), and the response to it costs
microseconds.

### 4.4 No hand-rolled economic forward model

The first-pass analysis proposed a "cheap hand-rolled economic projection" instead of
stepping the real engine, on the assumption that `kaggriculture.py` was too slow for an
inner loop. That assumption was wrong by 30–100x. A hand-rolled model would be slower to
write, would need its own tests, and would introduce approximation error the real engine
does not have. **Use `interpreter()`.**

---

## 5. Success Criteria

### 5.1 The gate

The `starter`-beating threshold is **not** a success criterion — see §3.2 for why. The
gate is absolute and economic:

> **Final money ≥ $25,000 in an episode against `starter`.**

Retain `env.run(["main.py", "starter"])` as a smoke test only. `starter` vs `starter` is a
deterministic tie at **$3,502**, which makes it a clean regression baseline — use it that
way, not as a strength signal.

### 5.2 Full pre-submission checklist (from `CLAUDE.md`)

- [ ] `env.run(["main.py", "random"])` — runs with no errors
- [ ] `env.run(["main.py", "starter"])` — beats starter (smoke test only)
- [ ] **Final money ≥ $25,000** vs. `starter` — the real gate
- [ ] No `actTimeout` violations across a full 720-turn episode
- [ ] Silent-no-op count per episode is near zero (§2.2 telemetry)
- [ ] `main.py` (or bundled `.tar.gz`) under the 100 MiB limit

### 5.3 Milestone targets per tier

Derived from the §1.9 model. **v1's row is now measured three times -- Phase 4 (geese),
Phase 4b (cows, live config), and Phase 4c (the section 6.9 feed top-up) -- and each measurement
replaces the previous, not just supplements it. v2/v3 remain projections from a model that
overshot by ~35% (§1.9), so treat them as unvalidated.**

| Tier | Final money vs. `starter` | Head-to-head gate | Interpretation |
|---|---|---|---|
| Reference: `starter` | $3,504 | — | The floor. Beating it means nothing. |
| **v1** | **≥ $25,000** — **MET: $69,692 mean, 20/20 episodes, min $61,672** (**Phase 4c**, section 6.9, 2026-08-12, cow-centric portfolio + wheat feed top-up at the live `townCenterSellInterval`; supersedes Phase 4b's $59,644 no-top-up figure -- §1.9) | — | Portfolio and care loop are correct; no production leaking; zero animal losses across all 40 acceptance episodes, at a herd of ~8 rather than ~5-6. |
| **v2** | ~~≥ $40,000~~ → **≥ $76,700** (see below) | **≥60% vs. v1 over 50+ episodes — this is the real gate** | Planning is adding real value. **MEASURED 2026-08-14: 6W–44L–0T = 12.0%, mean −$5,696. Gate NOT met; Layer C ships disabled.** The head-to-head gate did exactly its job — it caught a regression that a money-only floor would have missed, since v2's $48,025 mirror mean looks unremarkable in isolation. |
| v3 | ~~≥ $45,000~~ → **re-derive from v2's measured result** | ≥55% vs. v2 over 100+ episodes | Only pursued if v2 plateaus below top-10. The old $45,000 was $5k above a $40,000 v2 bar that no longer exists; setting it now would repeat the error being fixed. |

> ## v2/v3 money targets re-derived 2026-08-13 — the old ones were already beaten by v1
>
> **$40,000 was set when v1 measured $40,065** (Phase 4, geese-centric). v1 now measures
> **$69,692** (Phase 4c, §1.9). A "v2 succeeds at ≥$40,000" bar is one that **v1 clears by
> +74% on its own**, so it would have certified a planner that made the agent *substantially
> worse* as a success. Left unfixed, this was a live risk to Phase 6's review gate, not a
> cosmetic staleness.
>
> **New v2 money target: ≥ $76,700 vs `starter`.** Derived, not guessed:
>
> | input | value | source |
> |---|---|---|
> | v1 baseline (mean vs `starter`) | $69,692 | §1.9, 20 episodes |
> | v1 per-episode sd | ~$3,500 | §1.9 (min $61,672, max $74,391) |
> | required improvement | **+10%, ≈ +$7,000 ≈ 2 sd** | below |
>
> **Why +10%:** it must exceed seed noise by enough that a 20-episode run can separate it
> (2 sd), while staying achievable for a coordinate-wise search over ~17 candidates —
> which is a local improvement over an already-tuned Layer A, not a redesign. Phase 4c's
> feed top-up, a single well-targeted change, was worth +17%; a planner that cannot find
> +10% across every axis at once is not paying for its complexity.
>
> **The money target is secondary. The head-to-head gate is primary.** ≥60% of 50+
> self-play episodes against v1 is the criterion that actually measures whether planning
> adds value, because it holds seeds, opponent and configuration fixed and varies only the
> decision layer. A money threshold is a sanity floor against regression; it is not
> evidence of improvement. **If the two disagree, the head-to-head wins** — and per
> CLAUDE.md rule 7 a disagreement in sign is itself the finding and stops the merge.

### 5.4 Health metrics tracked every run

Logged to `replays/run_log.jsonl` alongside the win/loss row:

- **Silent-no-op count** — the single most important health metric. Target < 5/episode.
- Plants lost to missed watering; animals lost to missed feeding. **Target: 0.**
- End-of-day shed discard events. **Target: 0.**
- Idle (`PASS`) turns per unit per day — high idle means the routing layer is
  under-utilising hands, or too many hands were hired.
- Realized average sell price per product vs. that product's base price — detects
  selling into self-inflicted gluts.
- Peak per-turn wall-clock, and mean; the tail matters more than the mean for
  `actTimeout`.

---

## 6. Known Risks and Unresolved Questions

### 6.1 The hardware derate — RESOLVED 2026-08-13, measured across 96 probes on two builds

~~All search-feasibility numbers in §2.3 come from a 12-core dev machine scaled by an
assumed 8x slowdown to Kaggle's 1.6 vCPU. This has never been measured on real Kaggle
hardware.~~ **Resolved.** Three submissions have played real episodes on Kaggle hardware
(`55434445` geese-centric, `55444516`/`55469512` cow-centric), each carrying Phase 5's
canary instrumentation. The canonical figure, and the one §2.3's budget is now sized
against:

| | value |
|---|---|
| Episodes with logs retrieved | **20 (geese-era) + 4 (Phase 4c) = 24** |
| `CANARY_ENGINE_IMPORT=OK` | **24/24** |
| `interpreter()` derate vs dev machine | **1.46x** mean, n=80 probes, range 0.79–3.05x |
| `deepcopy` derate | **3.16x** mean, range 1.53–6.58x |
| `actTimeout` violations | **0**, across all 24 episodes |
| Worst p95 / worst single turn | **1.13 ms / 102.7 ms** (budget 1,000 ms) |

**This is the 80-probe figure from `docs/research/ladder-performance-analysis.md` §7,
carried forward as canonical rather than re-derived**, per this project's rule 6 practice
of preferring the larger sample. It was measured on the **geese-centric** build
(submission `55434445`, pre-Phase-4b) — every probe available at the time.

**Re-confirmed 2026-08-13 on a structurally different portfolio, not merely re-read.**
The hardware derate should be a physical property of Kaggle's sandbox, independent of
which strategy is running — that is an assumption, not a certainty, so it was checked
rather than presumed. Pulled fresh `CANARY_TIMING`/`CANARY_ENGINE_IMPORT` logs from
submission `55469512` (Phase 4c, cow portfolio + wheat feed top-up — a different animal
mix, different market order pattern, different action distribution than the geese build
the 80-probe figure came from): 4 episodes (1 Validation + 3 public, both player
indices), 16 probes, 160 pooled `interpreter()`/`deepcopy()` calls.

| | 80-probe canonical (geese-era) | **16-probe fresh check (Phase 4c)** | deviation |
|---|---|---|---|
| `interpreter()` derate | 1.46x | **1.27x** | 12.8% |
| `deepcopy` derate | 3.16x | **2.62x** | 17.0% |
| `CANARY_ENGINE_IMPORT` | 20/20 OK | **4/4 OK** | — |
| worst p95 / max (this sample) | 1.13 ms / 102.7 ms | **0.68 ms / 1.91 ms** | — |

**Both deviations are well inside rule 6's >2x (>100%) flag threshold**, so this is
confirmation, not a discrepancy requiring investigation. The two builds' derates land
close enough to support treating the factor as a hardware property rather than a
portfolio-dependent one — exactly what the mitigation below assumed and never verified
until now. **The 80-probe figure remains canonical** (larger sample); the fresh check is
recorded as corroboration, not a replacement.

**Original mitigation, now executed:** submit an early **canary** — v1 with an
instrumented timing loop that runs a fixed number of `interpreter()` steps per turn and
logs wall-clock to the downloadable agent log. Done, three times over, across two
portfolio generations.

**Vendor-or-import decision: import, but vendor anyway.**
`CANARY_ENGINE_IMPORT=OK` on all 24 sampled episodes across both builds — the sandbox
import `from kaggle_environments.envs.kaggriculture.kaggriculture import interpreter`
works live, with zero failures. So Phase 6 is **not blocked** on vendoring; the import
path is confirmed functional. **Vendoring is still the recommended default for Phase 6
regardless** — not because import fails, but for the reason `docs/project_plan.md`'s
Phase 5 scope already stated before this was measured: it pins behaviour against
upstream `kaggle-environments` package updates, and the file is ~50 KB against the 100
MiB submission limit, so the cost of doing it is negligible next to the risk of a
mid-competition engine-package bump silently changing `interpreter()`'s behaviour under
a live submission. Confirmed import success removes the *forcing* reason to vendor, not
the *good-practice* reason.

### 6.2 The §1.9 economics are a model, not a measurement

The $40k–$49k season estimate is arithmetic over the revenue curves, assuming near-perfect
care coverage and uncontested melon. Real routing loses actions to walking, real geese are
placed late as money accumulates, and the opponent will take some melon. Treat §1.9 as an
upper-middle bound and §5.3's tiers as provisional until v1 produces self-play numbers.

### 6.3 Melon-race dynamics have never been observed

The §1.8 posture table and the ~15-tile sizing are derived from the price curve alone. No
game has been played. Specifically unvalidated: whether front-loading melon sales actually
beats a patient opponent, whether 15 tiles is the right position size against a committed
opponent, and whether cutting the second cycle at 16+ observed opponent tiles is the right
threshold. **First self-play experiment once v1 exists.**

### 6.4 No competitive intelligence exists

Kaggle's discussion forum and public notebooks are JS-rendered SPAs and returned only page
titles through available fetch tooling; the competition is also new enough that little
community material exists. **We have no visibility into what the field is doing.** If a
common strategy emerges that we have not anticipated — a melon rush, or heavy wool
contention — we will find out from ladder results, not in advance. Budget time to react.

### 6.5 The Day 0–14 opening — RESOLVED by simulation (2026-08-08)

~~The staggered-startup problem is unmodelled.~~ **Resolved.** Five candidate openings
were run to day 30 across 5 seeds × 2 opponents × 2 harness settings (100 full episodes),
with an identical shared steady-state policy from day 15 so any difference is
attributable to the opening alone. Full tables: `docs/research/simulation-results.md`.

**Decision: buy land on day 0. Expand the board before committing capital to animals.**

`C_land_first` won **all four arms** and was separated from second place in three of them:

| Opening | vs `pass` | vs `mirror` | seed sd | Verdict |
|---|---|---|---|---|
| **C — land first** | **$26,695 / $26,763** | **$18,708 / $18,551** | **$2,403–$3,684** | **Winner, all four arms** |
| A — goose rush (8 geese day 0) | $21,286 / $13,724 | $15,313 / $9,043 | $4,845–$10,967 | 2nd, but wildly unstable |
| D — balanced hybrid | $20,256 / $10,966 | $14,769 / $6,247 | $2,332–$5,166 | Mid |
| B — cash-crop first | $19,429 / $12,192 | $11,670 / $8,377 | $1,440–$3,613 | Mid |
| E — melon first | $17,347 / $20,442 | $7,402 / $10,825 | $627–$1,120 | Last vs `pass` at share 0 |

*(each cell shows grower-share 0.00 / 0.20)*

**The ordered opening:**

1. **Day 0, hour 0:** `HIRE` × 10. At $143/day for 240 extra actions this is never wrong,
   and `HIRE` is a market order capped at 10/turn — hire at hour 0, buy at hour 1.
2. **Day 0, hour 1:** **`BUY_LAND` ($1,000)** — first purchase of the game, before any
   animal. Then ~14 carrot + ~12 wheat seeds (~$400).
3. **Days 0–3:** plant and water the enlarged board. Wheat is feed, carrot is early cash.
4. **Day 4 onward:** first geese, **gated on feed security** (see below), plus melon seed
   once wheat is producing.
5. **Day ~10:** second `BUY_LAND` ($2,000) once egg revenue is running.
6. **Day 15+:** hand off to the steady-state portfolio in §1.6.

**Why the alternatives lost:**

- **A (8 geese on day 0)** buys a herd it cannot feed. It placed 2nd on the mean but with
  a seed standard deviation of **$9,859–$10,967** — nearly half its own mean. It is a
  coin-flip, and §3 of `docs/spec.md` says the rating is indifferent to margin, so a
  high-variance opening is strictly worse than a steady one at equal mean.
- **E (melon first)** posts by far the **highest day-15 cash of any candidate ($23,354,
  5.5× C's $4,238)** and still finishes mid-pack. Melon cashes out once and leaves nothing
  compounding behind it.
- **B and D** are dominated on both mean and stability.

**Two findings from this experiment that outrank the ranking itself:**

- **Early money is actively misleading.** C posts the *lowest* day-15 cash of all five
  candidates and wins the season anyway. Had the comparison stopped at day 10/15, it would
  have ranked C near-last and chosen E. Never evaluate an opening on early cash.
- **Never buy an animal the farm cannot feed.** This single rule reversed the entire
  ranking. Before it, 88 of 100 episodes died of herd starvation and `A_goose_rush` came
  last; after it, animal losses fell from 25–35/episode to 0–3. **Layer A must gate
  `BUY_ANIMAL` on `shed_wheat + standing_wheat_yield >= 2 × (herd + purchase)`.** This is
  a correctness rule, not a tuning knob.

> **Scope of this result.** Absolute finishes ($6k–$27k) sit well below §1.9's modelled
> $55k–$73k, and the prototype router meets no zero-loss bar. The *ranking* is what the
> shared-policy control makes valid; the levels are not offered as a validation of §1.9,
> which still owes a measurement in Phase 4.

> **Phase 3 addendum (2026-08-08, corrected 2026-08-09 after review).**
>
> **The `standing_wheat_yield` term in the formula above is wrong, and Phase 3 dropped
> it.** `shed_wheat + standing_wheat_yield >= 2 × (herd + purchase)` counts a wheat
> tile's accumulated `yield_units` as feed capacity the moment it appears on the plant.
> It is not: `FEED` reads only the acting unit's own inventory, filled by `PICKUP` from
> `shed`, so standing yield becomes feed only after a `HARVEST` *and* a delivery to the
> shed — both competing with every other tile for the crew-time this phase is about. A
> 30-day multi-seed trace found this approving purchases against wheat that existed on a
> plant but had not been carried in, with animals starving before their clock ran out.
> `agent/routing.py`'s `feedable_herd_growth` (which owns this rule provisionally until
> Phase 4's `portfolio.py`) now counts **shed stock only**.
>
> **The multiplier is 3, not 2 — and the original addendum's reasoning for keeping 2 was
> wrong.** That reasoning was: "2 is resolved by §6.5, and a sweep showed every value
> above 2 delays this section's day-4 goose opening." Both halves failed review. The
> sweep only ever tested 4 and 6; **buffer=3 was never measured**, and when it was, it
> left first-goose day byte-identical to buffer=2 across all 15 seeds while cutting
> losses substantially. The "2 is resolved" half was also internally inconsistent:
> dropping `standing_wheat_yield` removes a whole capacity term and makes the gate
> strictly *tighter* than this section specified, so the multiplier is one side of a
> formula whose other side had already changed — it had to be re-measured, not
> inherited. **The resolved decision this section owns is the rule (`capacity >= N ×
> (herd + purchase)`, never buy what you cannot feed); N is an implementation parameter.**
> Tested values: 2 (rejected), **3 (adopted)**, 4 and 6 (rejected — those genuinely do
> push the first goose to day 23+).
>
> **The residual was two populations, not one.** The original addendum blamed it all on
> the buffer-versus-bursty-wheat story. Per-death tracing found:
> - *A routing defect (fixed).* §2.2's step-5 `DELIVER` tier was never implemented;
>   harvested wheat stranded in unit inventories, invisible to the shed that feeders draw
>   from. 68 such turns on seed 3, animals starving beside 20 units of undelivered wheat.
> - *Genuine end-of-season supply exhaustion (accepted).* WHEAT's planting cutoff is day
>   26, so feed production winds down before the season ends. **20 of the 22 remaining
>   animal losses fall on or after day 25**, with no wheat anywhere. Since
>   `reward = farms[player]["money"]` and a live animal scores zero at game end, an
>   animal lost on day 27 forfeits only its last egg or two. This is Phase 4's pacing
>   question — how large a herd to carry into the final week — not a dispatch failure.
>
> Measured after the fixes (15 seeds): `postcondition_failures` **0/15**,
> `shed_discard_events` **0/15**, animal losses **52 → 22**, plant losses **11 → 9**,
> mean money **$15,082 → $20,086**, clean seeds **2/15 → 4/15**, first-goose worst case
> day **9**. Full trail: `docs/project_plan.md`'s Phase 3 section and the 2026-08-09
> `project_log.md` entry.

### 6.6 Precedent has limited transfer

Halite, Lux AI, Kore Fleets and Hungry Geese are all spatially adversarial games where
units contest shared territory. Kaggriculture is not (§2.3, finding 1). The precedent
supports "don't over-invest in RL" — which is how it is used here — but must **not** be
used to reason about search, because the reason search is cheap here is structural to
Kaggriculture and has no analogue in those games (critique §4.9). Also noted there: the
"best ML bot ranked #11" statistic belongs to Halite III (halite.io, 2018), not Kaggle's
Halite IV, and the 1st-place Lux S2 method could not be independently confirmed.

### 6.7 Version control — resolved (this entry was wrong)

~~The project has no git repository.~~ **Corrected 2026-08-06:** the repository does
exist — branch `master`, three commits (`a08838b`, `8712c6c`, `c38caaa`), clean working
tree, GitHub remote at `aeren23/kaggriculture-farm-agent`. No `git init` is needed. What
is genuinely missing is a `.gitignore` (for `replays/`, `.venv/`, `__pycache__/`) and a
branch convention; both are covered by `docs/project_plan.md` Phase 0.

### 6.8 The live competition configuration is not the package default — record it here

*Added 2026-08-11, from the Phase 5 canary. This section exists because the project had
no record of what configuration it was measuring under, and that silence cost a season's
worth of melon evidence.*

**The live competition runs `townCenterSellInterval: 24`. The pip package's schema
default — which every simulation in this project used, because none of them set it — is
`12`.** Confirmed identical across all three downloaded live episodes (91997046,
91997638, 91998588) and against `kaggriculture.json`'s schema. Every other configuration
value matches the default.

| Parameter | Live | Package default | Matters? |
|---|---|---|---|
| `townCenterSellInterval` | **24** | **12** | **Yes — halves melon's season absorption, 140 → 70 (§1.7)** |
| `townShopSellInterval` | 4 | 4 | — |
| `townShopUnlockInterval` | 3 | 3 | — |
| `episodeSteps` | 720 | 720 | — |
| `actTimeout` | 1 | 1 | — |
| `shedCapacity` / `boardSize` / `startingMoney` / `turnsPerDay` / `weedSpawnChance` / `farmHandCostMult` / `maxMarketOrdersPerTurn` | 100 / 10 / 3000 / 24 / 0.005 / 1 / 10 | same | — |

**Scope of the impact — narrow, and verified rather than assumed.** Only **melon** is
materially affected: it is the sole product whose *only* market sink is the town centre
(`SHOPS` contains no `MELON` entry). Fertilizer is **not** affected at all — it is
excluded from `TOWN_CENTER_PRODUCTS` outright, so its absorption is 0 at either interval
(§1.6a). The seven shop-demanded products each lose the same 70 units of centre
absorption, which is 10–20% of their total and economically irrelevant for the two that
matter (wheat and egg ride a near-flat `log` glut curve). §2.1a's herd/geese decisions
have no exposure to this parameter.

**Re-validation outcome: both §1.7 decisions survived** (always-replant, ~15-tile first
cycle), so no code changed. §1.3's and §1.6a's numbers were re-derived and are unaffected,
being pure price-curve properties. Full evidence:
`docs/research/simulation-results-town-interval.md`.

**Standing requirement, added to this project's practice (CLAUDE.md rule 7).** Any future
measurement touching melon must state the `townCenterSellInterval` it ran under. Local
`make("kaggriculture", ...)` still defaults to 12 unless the configuration sets 24
explicitly — **a harness that does not set it is measuring a game the competition is not
running.** More generally: when a live configuration value is discovered, record it here
rather than in a session note.

### 6.9 Known Risk R1 — the feed gate — RESOLVED 2026-08-12, and the diagnosis inverts

*R1's full history lives in `docs/project_plan.md`'s Known Risks section; this is the
architectural entry, and it is where the decision now lives.*

**Status: RESOLVED AND IMPLEMENTED 2026-08-12. The gate was not changed. The wheat supply
was.** `_wheat_topup_order` shipped in `agent/routing.py` exactly per the scope below.
Fresh 20-episode acceptance run (§1.9): **$69,692 vs `starter` / $69,567 vs `random`,
20/20 above gate, 0 animal losses across all 40 episodes** — up from Phase 4b's $59,644 /
$59,386, with the gain landing within a few percent of this section's mirror-arm
prediction (+$6,734). The regression test named below (§ "Test coverage the fix needs")
is in `tests/test_routing.py` and was confirmed to fail on pre-fix `master` before the fix
landed (8/8 seeds byte-identical for `cow_target` 8 vs 16) and to pass after.

R1 said `feedable_herd_growth` tests a shed **stock** (`shed_wheat // 3 − herd`) where it
should test a **flow**, and that a transient dip in stock therefore blocks herd growth even
when production is healthy. Two independent passes — `simulation-results-cow-portfolio.md`
and `-sheep-portfolio.md` — escalated it from a loss-rate concern to "the binding constraint
on the whole animal portfolio", because asks of 12/20 cows and 2/4/6/8 sheep are all
byte-identical.

**Tested with four gate redesigns and two supply changes. Every gate redesign lost money in
both arms; only the supply change won.** Evidence:
`docs/research/simulation-results-feed-gate.md`
(`docs/research/sim_feed_gate.py`; seeds 1–8, `townCenterSellInterval: 24`, shipped
`portfolio.decide` as Layer A, health gate clean).

**The half of R1 that was wrong was the load-bearing half: production is not healthy.**
Measured, not argued — sustained wheat production is **~5.5 units/day** against a herd of 5
eating 5/day. The gate's headroom is negative because there genuinely is none. And wheat
production is **bursty** (one `HARVEST` per tile per ~5 days; standing tiles swing 1↔13), so
a trailing 3-day mean swings 0.0↔10.0 where shed stock moves smoothly 8→18. **Shed stock is
the running integral of the flow, and `_FEED_DAYS_BUFFER` is its time constant** — the
stock test is a well-calibrated low-pass filter, not a category error. A flow gate reading
the raw signal deadlocks: the hybrid candidate sat at herd 0 for eight days on seed 1.

| candidate (mirror, decisive) | money | Δ | seeds better | peak herd | animals lost |
|---|---|---|---|---|---|
| **shipped — stock, buffer 3** | **$48,172** | — | — | 6.5 | 0.0 |
| stock, buffer 2 / 1 (looser) | $38,504 / $32,556 | −$9,668 / −$15,616 | 1/8, 0/8 | 8.1 / 9.5 | 3.4 / 5.0 |
| stock, buffer 4 (tighter) | $32,393 | −$15,779 | 0/8 | 2.2 | 0.0 |
| flow — trailing 3-day mean | $43,619 | −$4,553 | 2/8 | 8.1 | 1.8 |
| flow — projected standing wheat (§6.5's original formula) | $28,899 | −$19,273 | 0/8 | 8.6 | 6.8 |
| hybrid — stock floor × flow ceiling | $43,570 | −$4,603 | 2/8 | 6.5 | 1.0 |
| **supply — shipped gate + market wheat top-up** | **$54,907** | **+$6,734** | **8/8** | **10.0** | **0.0** |

`pass` (+$9,048, 8/8) and a ladder cow/wool archetype (+$9,051, 8/8) rank the candidates
identically. **§6.5's original `shed + standing_wheat_yield` formula should be read as
refuted, not merely "dropped for convenience"** — it is the worst candidate tested.

**§1.5 does not forbid this, and reading it as if it did is the fourth instance of one
error class.** §1.5 compares buying an *entire* season's 500 units against growing all of
it. The top-up is *marginal*: ~163 units/season at $35–42, i.e. ~$840 to feed one extra cow
for 20 days against ~$9,700 of milk. Substituting an aggregate figure for a marginal one is
the same shape as reading standing oversupply as season absorption, which produced the
`townCenterSellInterval` (§6.8), milk (§1.6) and wool (Open Question 8) errors.

**What the fix does and does not fix.** The `cow_target` ask becomes live in the 8–16 band
for the first time (peak herd 9.4 at ask 8, 10.0 at ask 16); above ~10 it stays inert
because a **second** constraint takes over — animal *placement* throughput
(`_fetch_animal_from_shed` is farmer-only and fetches one animal at a time, and each needs
a pasture built), plus the standing-wheat-tile shortfall §2.4a already traces to crew
throughput. Both are Layer B/C problems, consistent with §2.4a's "the herd ceiling is not
Layer A's to fix".

#### Implementation scope — `agent/routing.py` only, additive

1. **Four module constants** beside `_FEED_DAYS_BUFFER`, each carrying its rule-7 record:
   `_FEED_TOPUP_LOOKAHEAD = 4`, `_FEED_TOPUP_LAST_DAY = 21`,
   `_FEED_TOPUP_MONEY_FRACTION = 0.25`, `_FEED_TOPUP_MARGIN = 2`. These stay in
   `routing.py` rather than `constants.py` by the established split: `constants.py` holds
   thresholds **shared with `portfolio.py`**, `routing.py` holds Layer-B execution
   parameters (`_FEED_DAYS_BUFFER`, `_PICKUP_BATCH`, `_GROWER_SHARE`).
2. **One new function**, `_wheat_topup_order(...) -> list[str] | None`: no order past
   `_FEED_TOPUP_LAST_DAY` or when no animal is targeted; otherwise buy up to
   `_FEED_DAYS_BUFFER × min(herd + _FEED_TOPUP_LOOKAHEAD, total_animal_target) +
   _FEED_TOPUP_MARGIN` shed wheat, clamped by shed room and `_FEED_TOPUP_MONEY_FRACTION`
   of cash, issued through the existing `actions.guarded_buy_shed_item` — **no new guard
   is needed**, it already covers shed room and affordability. Quote the unit price at
   `market.price("WHEAT", inventory − 1)`: the engine deliberately quotes `BUY_PRODUCT` at
   post-buy inventory (`kaggriculture.py:576-578`), and an `inventory` quote mis-sizes the
   affordability clamp at the margin.
3. **One insertion in `_market_orders`**, inside the existing `hour == 1` block, **after**
   `_seed_orders` and **before** the sells are appended.

**Explicitly do not change**, all four tested and each worse: `feedable_herd_growth` itself,
`_FEED_DAYS_BUFFER` (now measured at 1, 2, 3 and 4 — 3 wins), `_sell_orders`' wheat reserve
(widening it by 3 or 6 animals costs money in both arms and *reintroduces* starvation —
4.88 losses/episode in the reserve-only `pass` arm, which is R1's original failure mode
returning), and `portfolio.py`/`constants.COW_TARGET`.

`_FEED_TOPUP_LOOKAHEAD` above ~2 is inert on its own: `_sell_orders` resells anything above
`(herd + 1) × 3 + 1` the same turn, and the engine's post-buy quoting makes that round-trip
net zero. 4 is carried because it is where the sweep's plateau sits, not because 4 units of
feed differ from 2.

#### Test coverage the fix needs

The load-bearing one is a **regression test for the exact defect**: run two real episodes on
one seed with `cow_target` 8 and 16 and assert the realized peak herd **differs**. It must
be written so it fails on today's `master`, where those two episodes are byte-identical —
that is the whole point. Alongside it: the top-up is suppressed past the cutoff day,
suppressed when the shed already holds enough, clamped by shed room, priced at post-buy
inventory, ordered ahead of the sells, and still inside `MAX_MARKET_ORDERS_PER_TURN`; plus
an episode-level health assertion (0 animal losses, 0 shed discards) and a characterization
test pinning `feedable_herd_growth`'s formula, so a later session does not "fix" R1 by
rewriting the gate after this pass concluded it should not be rewritten.

**Done.** Fresh 20-episode acceptance run: `docs/research/sim_feed_topup_acceptance.py`.
§1.9/§5.3's baseline moved as expected.

#### Watch item

Buying wheat is a **shared-market** action, and the top-up is the first thing this agent
does that competes for a market input rather than a market sink. Measured safe under mirror
(both players buying) and against the ladder archetype, but wheat's scarcity side is steep
(`below_func: sqrt`, `below_target: 0.80`) and the town drains ~30 units/day on its own. If
the field converges on buying feed, re-measure rather than assume.


---

## Open Questions Requiring a Decision Before v1 Ships

| # | Question | Blocks | Status |
|---|---|---|---|
| 1 | Day 0–10 build order: how much carrot/wheat cash-cropping funds the goose fleet? (§6.5) | v1 opening | **RESOLVED 2026-08-08** — buy land day 0, geese from day 4 gated on feed security. See §6.5. |
| 2 | Tile layout: does clustering coops adjacent to the shed (for wheat pickup) beat spreading them to shorten watering walks? | Layer B routing | **RESOLVED 2026-08-08** — cluster shed-outward (+15.6 coverage pts); greedy router, not zone. See §2.2a. |
| 3 | Is a 2nd melon cycle ever correct, or does the season-long 158-unit ceiling make it dead capital? (§1.7) | Layer A posture | **RESOLVED 2026-08-09** — yes, always replant a full second cycle; do **not** gate it on market headroom. Worth +$5,983 / +$3,539. **RE-VALIDATED 2026-08-11** under the live `townCenterSellInterval: 24` (§6.8): decision stands and wins all four arms, but its margin under mirror contention drops to +$755 against a per-seed sd of $2,318 — inside noise. First-cycle sizing (~15 tiles) holds decisively. See §1.7. |
| 3a | Herd growth pacing against wheat throughput (raised by Phase 3's measured 3–8 vs §1.6's ~20) | Layer A targets | **RESOLVED 2026-08-09** — ask for 20 from day 4, feed gate the only brake; no wheat pre-commitment. The ~5 ceiling is a Layer B/C problem, not a portfolio one. See §2.1a. |
| 4 | Measured `actTimeout` headroom on Kaggle hardware (§6.1) | v2 scope | Open — gated on Phase 5 canary |
| 5 | Does the live configuration differ from the package defaults our simulations use? (§6.8) | every measurement | **RESOLVED 2026-08-11** — yes, in exactly one parameter: `townCenterSellInterval` is **24** live, **12** by default. Only melon is materially affected; both §1.7 decisions re-validated and stand. Live config now recorded in §6.8; melon measurements must state the interval. |
| 6 | Is always-replant still right against a melon-*heavy* opponent (24–25 tiles), as opposed to a mirror capped at 15? (§6.3) | Layer A posture | Open — mirror self-play contests melon only with our own 15-tile posture cap, but live episode 91997638's opponent committed 24–25 tiles and floored the market by day 22. Second independent pointer at §6.3. |
| 7 | Is §1.6's geese-centric portfolio right, given the ladder field runs cows and no geese? | Layer A targets | **RESOLVED 2026-08-11 — no. Cows replace geese.** Mirror self-play (the decisive arm, since it is where a free-rider premium would collapse): **+$21,759, 8/8 seeds, separated**; milk stays under-supplied even with both players running cows, and break-even needs ~26 opposing cows against a ladder max of 11. §1.6's "milk floors at 76 units" read a *standing oversupply* threshold as a season cap. **Requires an `agent/portfolio.py` + `routing.py` change, scoped but not implemented** — see `docs/research/simulation-results-cow-portfolio.md`. |
| 8 | Should sheep/wool get the same treatment cows just did? | Layer A targets | **RESOLVED 2026-08-12 — yes it was tested, and unlike Question 7 the existing decision STANDS.** No allocation beats the shipped 1–2 under mirror (0/8 seeds for 4/6/8 sheep; the only separated result is that *removing* sheep costs **−$1,688**). Raising the target is **inert**: asks of 2/4/6/8 all buy one sheep on day 27, because `feedable_herd_growth`'s headroom is negative from day 15 and `_animal_orders` serves SHEEP before COW. **No production change.** §1.6's stated reason was still wrong — "59 units of headroom" is standing oversupply; wool's absorption is **142–394/season** and it finishes 200–277 units *below* `I0` at ~$246, scarce all season. The real cap is the feed gate (**Known Risk R1**, owner Phase 6), not the wool market. See `docs/research/simulation-results-sheep-portfolio.md`. **Reopened 2026-08-12:** R1 is resolved (§6.9) and lifts the herd 6.5 → 10.0, so the sheep-vs-cow split is a live question again — but not resolved by that pass, which changed the wheat supply and not the mix. |
| 9 | With feed bought rather than rationed, what is the right animal target and sheep/cow split at a herd of ~10? | Layer A targets | **OPEN, raised 2026-08-12 by §6.9.** `cow_target` 8 and 16 are indistinguishable on money once the top-up ships ($12 apart under mirror, sd $3,919), with a marginal safety edge to 16 (0.00 vs 0.25 animals lost). Question 8's per-slot numbers were measured at a herd of 5–6 and may not hold at 10. Needs its own measurement; do not tune either target on the §6.9 data, which varied supply, not allocation. |
