# Strawberry, FERTILIZE and hire ramp — all three rejected, and two of the three premises were wrong

**Date:** 2026-08-15 · **Script:** `docs/research/sim_strawberry_portfolio.py` ·
**Planning pass — `agent/portfolio.py` and `agent/routing.py` are unmodified.**

> **CLAUDE.md rule 7 — configuration.** Every figure below: `townCenterSellInterval: 24`,
> `episodeSteps: 720`, Layer A = **shipped** `portfolio.decide` with only `crop_targets` /
> `hire_hands` rewritten via `dataclasses.replace`, Layer B = shipped `routing.route_turn`.
> Round 1 = seeds 1–3, round 2 = seeds 1–8. **Both arms reported; mirror is decisive.**
> **All runs use the live shop-unlock patch described in §0** — without it the strawberry
> question cannot be measured honestly at all.

---

## Verdicts

| gap | verdict | headline evidence (mirror, 8 seeds) |
|---|---|---|
| **1. Add strawberry to `_crop_targets`** | **REJECT** as a Layer-A-only change | every allocation loses: **−$8,158 to −$24,204**, best case **1 of 8 seeds**, plant losses **32–240** |
| **2. `FERTILIZE` tier** | **REJECT** (inert as an isolated change) | **byte-identical to baseline, +$0** — no ongoing crops exist to fertilize |
| **3. Hire ramp / raise `_HIRE_HANDS`** | **REJECT**, and the premise was a misreading | `>10` is **structurally unreachable**; every downward ramp lost (−$439 to −$2,761) |

**None of the three is adopted. `agent/portfolio.py` and `agent/routing.py` stay as
shipped.** The market analysis that motivated gap 1 is *not* refuted — strawberry really
does trade at 2.26× base — but our Layer B cannot service the tiles, which is a different
finding and a different fix.

---

## 0. A live-vs-local divergence that had to be fixed before anything could be measured

> **⚠ Read §6.1 with this section.** The conclusion below is **correct and now confirmed at
> source**, but §0 reached it by *inferring* live behaviour from replay data while reading
> the installed engine's contradictory code. §6.1 resolves it properly: the live game runs
> **`kaggle-environments` 1.32.6** and this repo has **1.32.4**; the two builds genuinely
> differ. §6.2 shows that version gap carries **three further divergences**, one of which
> (melon absorption) is portfolio-relevant.

**The installed reference engine unlocks town shops without replacement:**

```python
remaining = [s for s in SHOPS if s not in town["unlocked_shops"]]
if remaining: town["unlocked_shops"].append(rng.choice(sorted(remaining)))
```

so every local season ends with all 8 **distinct** shops and STRAWBERRY — which appears in
4 of them — always gets exactly **4** consuming slots.

**The live competition does not do this.** Across 12 downloaded replays of `55469512`:

| | |
|---|---|
| episodes with **duplicate** entries in `unlocked_shops` | **12 of 12** |
| entries per episode | always 8, drawn **with replacement** |
| strawberry-consuming slots observed | **2, 3, 4, 4, 4, 5, 5, 5, 5, 5, 6, 6** (mean 4.5) |
| local unpatched engine | **always exactly 4** |

**Local simulation therefore cannot produce strawberry's downside case (2 slots = half the
absorption) or its upside (6 slots) — it always measures near the mean.** This is the same
shape as the `townCenterSellInterval` error (§6.8): a local default silently standing in
for a different live regime. `sim_strawberry_portfolio.py::_patch_live_shop_unlock`
replaces the draw with sampling **with replacement**; every number in this document is
taken under that patch, and `--validate` reproduces the live spread (3–6 on the seeds run).

**This is a standing hazard, not a one-off.** Any future measurement touching shop-served
goods (strawberry, wheat, milk, carrot, tomato, egg, wool) is affected. Only melon and
fertilizer are immune — melon has no shop demand and fertilizer has no sink at all.

### Ground-truth self-checks (rule 6), run before any candidate was trusted

| check | expected | measured |
|---|---|---|
| STRAWBERRY shop count | 4 of 8 | **4 of 8** ✔ |
| STRAWBERRY crop data | `first_yield_day 10, interval 2, max_yield 4, ongoing` | ✔ |
| price at the live-measured deficit (`I0 − 350`) | live mean end price **$272** | **$277** ✔ (1.8%) |
| shop-slot spread under the patch | live 2–6 | **3–6** ✔ |

---

## 1. Strawberry — REJECT. Not a market failure; a crew-throughput failure

### Round 1 (seeds 1–3): every additive allocation loses, badly

| candidate (mirror) | mean | Δ | seeds better | plants lost | herd |
|---|---|---|---|---|---|
| **baseline (shipped)** | **$53,552** | — | — | 0 | 9.7 |
| S15 keep carrot | $41,380 | −$12,172 | 0/3 | **55** | 8.3 |
| S25 keep carrot | $49,635 | −$3,917 | 0/3 | **39** | 6.0 |
| S40 keep carrot | $43,696 | −$9,856 | 0/3 | **64** | **2.7** |
| S15 no carrot | $46,387 | −$7,165 | 0/3 | 19 | 8.3 |
| S25 no carrot | $46,297 | −$7,254 | 0/3 | 34 | 7.3 |
| S40 no carrot | $47,974 | −$5,578 | 0/3 | **51** | **2.3** |

### Round 2 (seeds 1–8): small and tile-swapping positions fail too

Round 1's failures were all *additive*, so round 2 tested the two ways that could have
been the wrong test — a **small** position, and one that **replaces** tiles rather than
adding them (melon shares strawberry's `first_yield_day` of 10, so the swap is like-for-like
on the planting calendar and adds no net tiles).

| candidate | **mirror (decisive)** | Δ | seeds | vs `pass` | Δ | plants lost |
|---|---|---|---|---|---|---|
| **baseline (shipped)** | **$55,159** | — | — | **$69,831** | — | **0** |
| S5 add | $46,728 | −$8,431 | 1/8 | $60,426 | −$9,406 | 33 |
| S8 add | $43,060 | −$12,099 | 0/8 | $55,094 | −$14,738 | 94 |
| S5 no carrot | $47,001 | −$8,158 | 0/8 | $66,954 | −$2,877 | 32 |
| S8 ← melon(7) | $30,955 | −$24,204 | 0/8 | $32,264 | −$37,568 | **240** |
| S15 ← melon(0) | $40,271 | −$14,889 | 0/8 | $44,145 | −$25,686 | 99 |

**Both arms agree in sign on every candidate.** Per-seed sd is $2,695–$6,731, so the
smallest loss (−$8,158) is still outside noise. There is no allocation, in either
direction, at any size, that is not a loss.

### Diagnosis — two independent gate interactions, both traced to shipping code

**(a) Same-day watering of newly planted tiles is the binding constraint.**
`_new_plant` sets `consecutive_unwatered = 1` on the planting day (CLAUDE.md rule 3), so
**every newly planted tile must be watered the same day or it becomes a `WEED` the next
morning.** Baseline plants at a rate the crew can water same-day and loses **0** plants.
Adding any strawberry target pushes past that rate — and because `_can_plant` confines all
planting to hours 0–9, the extra plantings land in the window the previous ladder analysis
measured at **96.4% crew utilisation**. The 54.6% *afternoon* idle cannot absorb them: by
the time the crew is free, the tile has already missed its planting-day watering.

This also explains the otherwise-odd S5-add row — **strawberry peak 0.0 tiles yet 33 plants
lost.** With CARROT (target 14) and WHEAT (16) present, `_plant_crop` picks the largest
deficit and strawberry's deficit of 5 never wins, so no strawberry is ever planted — but
its **seed order is still issued**, which is mechanism (b).

**(b) The 10-slot market-order queue displaces the Phase 4c wheat top-up.**
`_market_orders` builds, at hour 1, in this order and truncates from the end at
`maxMarketOrdersPerTurn = 10`:

```
land → animals → seeds → wheat top-up → sells
```

Adding STRAWBERRY as a fourth crop adds a `BUY_SEED` order **ahead of the wheat top-up**,
so on a full turn the top-up — the Phase 4c fix that lifted the herd from ~5–6 to ~10 — is
truncated away. The herd falls **10.0 → 7.6–9.0** across every candidate, and animals are
lost in five of them. **A crop-target addition silently disables a feed mechanism**, which
is exactly the shared-resource interaction this pass was told to watch for.

### What this does and does not refute

- **It does NOT refute the market finding.** Strawberry ends at **$308–314** in these runs
  (baseline, where we sell none) and still **$295–312** when we plant up to 25 tiles —
  scarce throughout, exactly as `competitor-strategy-analysis.md` measured live. The prize
  is real. **We cannot currently reach it.**
- **It does refute "add strawberry to `_crop_targets`" as a cheap win.** The top band's ~42
  strawberry tiles sit on top of 3 quadrants and 14-hand peaks. It is the *last* piece of a
  larger farm, not a bolt-on.

### Bonus finding — carrot is not harmful, and the −0.373 correlation was confounded

The control candidate mattered:

| candidate (mirror, seeds 1–3) | mean | Δ |
|---|---|---|
| baseline | $53,552 | — |
| **`no carrot only`** | **$46,636** | **−$6,915, 0/3** |

**Removing carrot costs money.** The competitor analysis's `corr(carrot, rating) = −0.373`
does not mean carrot is bad — the `starter` agent is *a single-tile carrot loop*, so
carrot-planting correlates with being close to the starter template, i.e. with being a weak
agent. **This is a confound, not a causal signal, and the control candidate is the only
reason it was caught.** `_CARROT_TILES_OPENING = 14` stands.

---

## 2. FERTILIZE — REJECT, inert, and the mechanism check passed

| candidate | mirror | Δ | pass | Δ |
|---|---|---|---|---|
| `fertilize only` | $53,552 | **+$0, byte-identical** | $67,794 | **+$0, byte-identical** |

**Predicted before running, and confirmed:** the tier restricts itself to **ongoing** crops
(the only ones where a 3-day window buys anything), our portfolio contains **no ongoing
crops** (tomato and strawberry are both 0), so `scan_tasks` returns an empty FERTILIZE list
on every turn of every episode. The tier is correctly implemented and finds nothing to do.

**This is a passing falsifiable check, not a null measurement** — a nonzero result here
would have meant the patch was firing on tiles it should not touch.

**The economics remain attractive and are recorded for whenever an ongoing crop exists.**
Fertilizer has **no sink at all** — `TOWN_CENTER_PRODUCTS` excludes it and no `SHOPS` entry
demands it (§1.6a) — so it gluts permanently and its *marginal* sale value collapses:

| fertilizer units sold | 0 | 100 | 200 | 300 | 400 | 493 |
|---|---|---|---|---|---|---|
| marginal price | $100 | $80 | $60 | $40 | $20 | **$1** |

A ~10-animal season produces ~300 units; the **last 100 average $50**. One `FERTILIZE`
covers **two** strawberry productions (3-day window, `interval` 2 — the engine's own
comment at `kaggriculture.py:425` says "Active for `day`, `day+1`, `day+2`"), i.e.
**+2 units = $416–554**. That is an **8–11× ratio over the marginal sale**, and it is the
single strongest argument for revisiting strawberry if Layer B ever gains the throughput.

**Untested extension, recorded not measured:** one-time crops also take the bonus, inside
their watering window (`kaggriculture.py:382-387`). Wheat's window is ages 2–4 and its
`max_yield` is 6 against the 4 a fully-watered tile reaches unfertilized, so **fertilizing
wheat is worth ~+2 units/tile (~$98 at the realized $49)** — positive, far below
strawberry, and **not measured here** because the tier was scoped to ongoing crops.

---

## 3. Hire ramp — REJECT, and the premise was a peak-vs-mean misreading

### `_HIRE_HANDS > 10` is structurally unreachable

| candidate | mirror | Δ |
|---|---|---|
| `hire flat 12` | $53,552 | **+$0, byte-identical** |
| `hire flat 14` | $53,552 | **+$0, byte-identical** |

**Diagnosed, not just reported.** `_hire_orders` returns `[]` unless `hour == 0`, and at
hour 0 it issues `min(want, MAX_MARKET_ORDERS_PER_TURN)` = **at most 10** orders. Verified
directly:

```
hands_wanted=  8 at hour 0 ->  8 HIRE orders
hands_wanted= 10 at hour 0 -> 10
hands_wanted= 12 at hour 0 -> 10      <- clamped
hands_wanted= 14 at hour 0 -> 10      <- clamped
hour 1 with want=14        ->  0      <- hour != 0 returns []
```

Two candidates (12 and 14) were included specifically so this artifact could not hide as a
single unexplained null — the same byte-identical-candidate failure the cow, sheep and
feed-gate passes each hit.

### The premise itself was wrong

`competitor-strategy-analysis.md` read `peak_crew = 14` from the public dataset and
concluded "they ramp to 14, we sit at 10". **`_end_of_day` clears `farm["hands"] = []`
every night** (`kaggriculture.py:858`) — confirmed in live replay data (day 9 hour 23: 10
hands; day 10 hour 0: 0 hands; hour 1: 10 again). So `peak_crew` is a **single-day
maximum**, not a standing crew, and the comparable quantity is `total_hires / 30`:

| | mean hands hired per day | peak |
|---|---|---|
| top band (≥3000) | **8.8** (264 / 30) | 14 |
| **us** | **9.9** (298 / 30) | 10 |

**We already hire more per day than the top band does.** Their advantage is a *spike* on
the days it pays, not a higher baseline. Reaching a 14-hand day requires issuing HIRE
across more than one turn, which `_hire_orders`' `hour != 0` guard forbids.

### And the cost curve makes the upward direction implausible anyway

| hands | cumulative daily cost | per season |
|---|---|---|
| 10 (shipped) | $143 | $4,290 |
| 12 | $376 | $11,280 |
| **14** | **$986** | **$29,580** |
| 16 | $2,583 | $77,490 |

A 14-hand day costs **$986**; a full season at 14 would cost **58% of our entire $50,650
output**, to be worked by a crew already idling 54.6% of the afternoon.

### Downward ramps lose too

| candidate (mirror, seeds 1–3) | mean | Δ | seeds better |
|---|---|---|---|
| ramp A `6→10→14` | $52,560 | −$992 | 1/3 |
| ramp B `8→12→14` | $50,790 | −$2,761 | 0/3 |
| ramp C `6→8→12→16` | $53,113 | −$439 | 1/3 |

Every schedule that hires fewer than 10 early loses; the "high" ends all clamp to 10, so
these are really tests of *reducing* early hiring. **Flat 10 stands.**

---

## 4. What would have to change for strawberry to become viable

Recorded so this pass is reusable, **not** as authorized work:

1. **Same-day watering capacity for new plantings** — the binding constraint. Either cap
   plantings per day at what the crew can water that day, or reserve waterers for
   just-planted tiles. This is Layer B, and it is the same crew-throughput ceiling §2.4a
   diagnosed and §6.9 hit again from the animal side.
2. **Market-order budget** — `_seed_orders` must not be able to truncate the wheat top-up.
   Either order the queue by value or give feed a reserved slot.
3. **Only then** an allocation sweep, and only then the FERTILIZE tier, which is worth
   8–11× its sale value once ongoing crops exist.

**Ordering note.** Item 1 is the same defect the previously-scoped `_ANIMAL_FETCHERS`
experiment targets from a different angle — both are "the crew cannot service what Layer A
asks for". That experiment should run first; if it moves the throughput ceiling, strawberry
becomes worth re-testing, and this document's candidate set can be re-run unchanged.

---

## 5. Limitations, stated rather than skipped

- **No strong-opponent arm was constructed.** The task asked for one if practical. It was
  not, within this pass: every candidate lost decisively in *both* the mirror and `pass`
  arms, so a third, harder arm could not have changed a verdict — it would only have made
  the losses larger. If strawberry is ever re-tested after a Layer B throughput fix, the
  strong-opponent arm becomes load-bearing and should be built then, mimicking the
  `cow+sheep+strawberry` archetype in `competitor-strategy-analysis.md` §6.
- **Rating-band dependence is untested here.** The source analysis measured strawberry
  floored in 62.4% of top-band episodes versus 3.9% in ours. These runs are all
  self-play-ish, so they measure our own bracket at best. The premium is **not** assumed to
  persist upward.
- **Round 1 is 3 seeds**, round 2 is 8. Only round 2's verdicts are load-bearing; round 1
  is reported because it is where the candidate set was screened and where the two
  byte-identical artifacts were caught.
- **The FERTILIZE tier was scoped to ongoing crops**, so its wheat case (~+2 units/tile) is
  unmeasured.
- **`planting_cutoff_passed` was left shipped** — for strawberry it permits planting to day
  18, which only captures the first of four productions. A strawberry-aware cutoff (~day
  12) is part of any future adoption and was deliberately not introduced here, so that this
  pass measures the *minimal* Layer A change and nothing else.

---

## 6. Follow-up verification (2026-08-15) — the divergence claim was right, and it is bigger than one mechanism

Two claims from §0 and §2 were challenged and re-checked from source. **One is confirmed
and strengthened; the other was under-scoped and is now corrected.**

### 6.1 Shop unlock — CONFIRMED at source, and the cause is an engine *version* gap

§0 inferred "live draws with replacement" from replay behaviour, having read the installed
engine's without-replacement code. That inference was correct, but inference was the wrong
standard. Resolved properly:

| step | finding |
|---|---|
| installed version | `pip show kaggle-environments` → **1.32.4** |
| 1.32.4 unlock (re-read from source) | `remaining = [s for s in SHOPS if s not in unlocked]` → **duplicates impossible** |
| what the replays record | **`module_version: 1.32.6`** — the live game runs a *different build* |
| 1.32.6 source (downloaded and diffed) | `if len(unlocked) < MAX_SHOP_INSTANCES: unlocked.append(rng.choice(sorted(SHOPS)))` → **with replacement, cap 8** |
| 1.32.6's own comment | *"Drawn with replacement: the same shop can unlock repeatedly, and each copy consumes independently. Variety is not guaranteed; only the total instance count is capped."* |

**The replay evidence was literal, not a proxy signal.** Tracing one episode day by day:
`[YARN_STORE] → +ICE_CREAM_SHOP → +BAKERY → +FARMERS_MARKET → +ICE_CREAM_SHOP →
+BAKERY → +SMOOTHIE_SHOP → +ICE_CREAM_SHOP` — three literal repeats, appended one per
3 days, identical in both seats' observations.

**Statistical confirmation across all 40 episodes:** distinct-shop counts `{4:6, 5:21,
6:11, 7:2}`, mean **5.225**, against a with-replacement prediction of **5.251** and a
Monte-Carlo distribution that matches bin-for-bin. Without replacement predicts 8 distinct
in 100% of episodes; **observed 0/40**.

### 6.2 The version gap is the real finding — **four** divergences, not one

`pip show kaggle-environments` **before trusting any local measurement.** The 1.32.4 →
1.32.6 diff:

| # | change | consequence for local simulation |
|---|---|---|
| 1 | shop unlock **with replacement** (`MAX_SHOP_INSTANCES = 8`) | shop-served goods' absorption *variance* is unmeasurable locally |
| 2 | **`TOWN_CENTER_DEMAND_SCHEDULE` deleted**; centre consumes a flat **1**, not 1→2→4 | **melon season absorption ~30 units, not ~70** |
| 3 | `townCenterSellInterval` default **12 → 24** | 1.32.6's default *is* the live value; the standing "local defaults to 12" caveat is 1.32.4-specific |
| 4 | `PLACE` resolves **before** the `LOCKED` guard | shed access from locked shed-adjacent tiles works live, not in 1.32.4 |

**Change 2 matters most and is portfolio-relevant.** Melon's only sink is the town centre,
so live absorption is `1/day × 30 = ~30 units` against the **~70** `agent-design.md` §6.8
documented. **Overstated 2.3×** (and the pre-2026-08-11 figure of ~140 was overstated
4.7×). It shows in live results: melon is our worst-priced good at **$40 realized against
a $250 base (0.16×)**, inventory **+144 above `I0`** — the only product we finish glutted
on — because we plant ~11.5 tiles × 6 units ≈ **69 units into a ~30-unit market**.

**§1.7's 15-tile melon position is therefore sized against a 2.3×-inflated number and
should be re-derived.** Unlike strawberry, that points at *cutting* tiles — which
**frees** crew capacity instead of demanding it, and is the only portfolio change found so
far that does.

### 6.3 Melon fertilization — REJECT, and free crew capacity would not change it

§2's `FERTILIZE` tier was scoped to *ongoing* crops, leaving the one-time-crop case
untested. Melon is the one we plant heavily, so it was tested specifically.

**The gross benefit is structurally zero, provable before any simulation.** Melon:
`first_yield_day 10`, `max_yield_day 12`, `max_yield 6`, watering-bonus window ages
**6–12**, `_new_plant` seeds `yield_units = 1`.

| | yield_units by tile age |
|---|---|
| unfertilized (+1/watering) | reaches the **6 cap during day 10** |
| fertilized (+2/watering) | reaches the **6 cap during day 8** |

**`HARVEST` is illegal until age 10.** Both paths are at the cap when harvesting first
becomes possible, so fertilizer buys **+0 units** — it only reaches a ceiling earlier that
cannot be cashed earlier. Verified against live data (6 episodes, 112 melon tiles): at
hour 0 of age 10 melon holds **4.97 mean (min 4, max 5)**, then that day's watering — which
outranks `HARVEST` in `_TIER_ORDER` — takes it to 6. We have never fertilized, and melon is
harvested at its cap regardless.

**Measured anyway, to the project's standard** (seeds 1–8, `townCenterSellInterval: 24`,
live shop-unlock patch, both arms):

| candidate | **mirror (decisive)** | Δ | seeds better | vs `pass` | Δ | animals lost | plants lost |
|---|---|---|---|---|---|---|---|
| baseline (shipped) | **$55,159** | — | — | **$69,831** | — | 0 | 0 |
| **fertilize MELON** | $48,349 | **−$6,811** | **1/8** | $51,198 | **−$18,634** | **8** | 65 (pass arm) |

**Not merely null — actively harmful.** With zero gross benefit, all that remains is the
cost: each application is a `PICKUP` + walk + `FERTILIZE`, taken from the same crew that
feeds animals and waters plants. **8 animals starved** in the mirror arm and 65 plants died
in the `pass` arm, against a baseline of 0 and 0. This is the crew-capacity accounting done
honestly — the net effect measured, not the gross yield benefit assumed free.

**Verdict: genuinely not worth it, even with free capacity.** The binding constraint is the
`max_yield` cap relative to `first_yield_day`, **not** the crew. `_ANIMAL_FETCHERS`
freeing crew time would therefore change nothing here — there is no benefit waiting on
capacity. This is a different verdict from strawberry, where the prize is real and only
throughput blocks it.

**The wheat case remains untested and is the only one left with a plausible gross gain:**
wheat's window is ages 2–4 and it reaches **4 units** unfertilized against a `max_yield` of
**6**, so unlike melon it has genuine headroom (~+2 units/tile, ~$98 at the realized $49).
It was not tested here. Note the same action cost applies, and melon's result shows that
cost is not small.
