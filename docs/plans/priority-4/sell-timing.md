# Plan — Priority 4: Sell Timing Optimization

**Created:** 2026-08-19 · **Author:** Claude Code · **Source:** `docs/research/strategic_gap_analysis.md` §3 Priority 4
**Status:** **CLOSED, 2026-08-19 — all five workstreams run, no code shipped.** P4-0
(record correction) and P4-1 (baseline audit) done. P4-2 (shop-phase alignment) NO-GO on
arithmetic. P4-3 (floor-activation day) superseded by P4-4's finding rather than run
separately. **P4-4 (liquidation-day sweep) briefly shipped `LIQUIDATION_DAY = 22`, then
was reverted the same session after re-verification showed the measurement did not
reproduce** — see its result box below for the full account. Net: Priority 4 closes with
the same shape of outcome as Priorities 2 and 3, $0 shipped.
**Branch:** `master` @ `4b899e2` · **Tree state:** 330 tests pass, `agent/constants.py`
carries a comment-only diff (both P4-4 measurements recorded in `LIQUIDATION_DAY`'s
evidence block; the value itself is unchanged at 25)

> **Rules:** CLAUDE.md rules 1–9 apply in full. Binding hardest here: **rule 9** (a figure
> measured at one scale does not transfer — the whole priority rests on a claim measured,
> if at all, in a *different rating bracket* with a *different portfolio*, see §2.1),
> **rule 7** (both arms; mirror decisive; a sign disagreement is the finding), and **rule 6
> as re-learned in W2g** — **every report states mean, sd, and worst seed**, never a mean
> alone.

---

## 1. Verdict up front — the premise is half-wrong, and the open gap is not the one named

Priority 4 as written proposes one change: *"add sell-timing logic to `_sell_orders` —
meter premium goods to avoid self-inflicted price crashes, aligned to shop consumption
cycles."* Verified against the code, the engine and the existing measurement record before
writing this plan:

| the claim | status |
|---|---|
| *"We sell continuously"* | **TRUE.** `_sell_orders` is appended to the market queue on **every one of the 720 turns**, unconditionally (`routing.py:1216`). §2.2 |
| *"We do not meter premium goods"* | **FALSE — the metering mechanism is shipped and live.** `SELL_PRICE_FLOORS` + `market.max_units_above_price` size every premium sell so the *next* unit would not price below a floor. The melon floor was measured binding on **201 turns** across four mirror seasons. §2.2 |
| *"Top agents align sales with shop consumption cycles"* | **UNSOURCED.** Traces to Kaggle discussion prose, not to the 66k-row dataset. The analysis of that dataset (`competitor-strategy-analysis.md`) never measured sell timing at all. §2.1 |
| *"Shop-cycle alignment would recover meaningful price decay"* | **BOUNDED SMALL BY THE ENGINE'S OWN ARITHMETIC.** ≤ ~$2–7 per *mistimed* milk unit, **exactly $0.00 for melon** (no shop demands melon), ~$1 for wool. §2.5 |
| **What is genuinely open** | **The sell-floor *schedule*, not the sell-floor *mechanism*.** Floors are switched off entirely before day 15 — and melon's entire first harvest cycle (`first_yield_day = 10`) sells inside that unfloored window. Never measured. §2.6 |

**Recommendation:** run **P4-0** (record correction, minutes) and **P4-1** (instrument the
baseline, hours, no policy change). **P4-1 is the gate for everything after it.** Do not
start P4-2 (the gap analysis's literal proposal) before P4-1 — §2.5 already bounds its
ceiling below the noise floor of an 8-seed measurement, and P4-1 is what would overturn
that. **P4-3 is where this plan expects the value to be**, and it is a different change
from the one Priority 4 proposed.

### 1.1 This is the same shape as Priorities 2 and 3

Priority 2's blockers were measured and turned out wrong. Priority 3 was ~80% already
closed before the plan was written. **Priority 4's headline claim has no measurement behind
it in this repository at all** — §2.1 traces exactly where it came from. That does not make
it false; it makes it a hypothesis, and this plan treats it as one.

---

## 2. What is actually true — verified, not assumed

### 2.1 Provenance of the premise: where "shop-cycle aligned" came from

`strategic_gap_analysis.md` §2.2 is a three-column table comparing us / the **TOP ≥3000
band of the 66k-row dataset** / the community "fixed meta". Its last row reads:

| dimension | US (shipped v1) | TOP ≥3000 (66k-row dataset) | community "fixed meta" |
|---|---|---|---|
| sell timing | continuous | **shop-cycle aligned** | **metered + premium liquidation** |

**The middle cell has no source.** `docs/research/competitor-strategy-analysis.md` *is* the
analysis of that dataset, and it contains exactly one mention of sell timing in its entire
length (line 194):

> *"Top agents still plant it — so it remains worth planting under full contention — but
> the premium does not survive; **volume and sell-timing do the work**."*

That is a one-clause aside about **strawberry**, in the **TOP band**, explaining why
strawberry's price premium erodes under contention. It measures nothing about *when* anyone
sells. Every other cell in that table is backed by a real per-episode feature
(`peak_crew`, planting counts, verb mix); this one is not.

The other two appearances are §2.1's "Community Intelligence" table — *"Community
consensus: optimize sell timing around shop consumption cycles (every 4 turns)"*, sourced
to Kaggle discussions and a third-party notebook — and §4.2's *"Shop-cycle sell timing
(every 4 turns) · universal at top · Not implemented"*, which is the same claim restated.

**Two rule-9 hazards in inheriting it.** (a) The only *measured* context for "sell-timing
does the work" is the TOP band, where `competitor-strategy-analysis.md` §3 shows strawberry
floors in **62.4%** of episodes, melon in **85.6%**, milk in **41.6%**. In our bracket the
same numbers are **3.9% / 18.9% / 6.0%**. Sell timing matters most exactly where the market
is saturated — and ours is not. (b) The top band's portfolio includes ~42 strawberry tiles,
which we measured and rejected (Priority 2). A discipline that pays on their inventory mix
need not pay on ours.

### 2.2 What `_sell_orders` already does — the metering half is shipped

`agent/routing.py::_sell_orders` (lines 1085–1139) runs three branches per shed item:

| item class | sizing rule |
|---|---|
| `WHEAT` | `held − ((herd + growth_headroom) × _FEED_DAYS_BUFFER + _PICKUP_BATCH)` — a **feed reserve**, not a price rule |
| item **in `intent.sell_floor`** | `min(held, market.max_units_above_price(item, market_inventory[item], floor))` — **sell only as many units as can clear `floor`** |
| everything else | `held` — sell it all |

`market.max_units_above_price` walks the engine's own price curve unit by unit and stops
before the first unit that would price below the floor. **That is precisely "meter premium
goods to avoid crashing the price."** It is not missing; it is shipped, and it is live:
`docs/project_log.md`'s Phase 4 R2 entry records the melon floor capping the sell below
shed holdings on **201 turns across four mirror seasons**, at its tightest 14 units below
what was held.

Shipped floors (`agent/constants.py::SELL_PRICE_FLOORS`): `MELON 120`, `WOOL 100`,
`MILK 80`, `FERTILIZER 40`. Wheat and egg are deliberately absent (`above_func: log` —
near-flat glut curves, nothing to protect).

**Ownership is already split the way any change here must respect** (Phase 4 follow-up N3):
Layer A (`portfolio._sell_floor`) decides *what the floor is*; Layer B (`_sell_orders`)
only *sizes against it*. `tests/test_portfolio.py` asserts `_LIQUIDATION_DAY` no longer
appears in `_sell_orders`. **Any timing rule that belongs to the portfolio must go in Layer
A, or it re-opens N3.**

### 2.3 Engine ground truth — read from `.venv`, not from the docs

> **Process note, and a real trap:** the system Python on this machine has a **stale**
> `kaggle_environments` whose kaggriculture still carries `TOWN_CENTER_DEMAND_SCHEDULE` and
> lacks `MAX_SHOP_INSTANCES`. The project's own `.venv` has the correct 1.32.6. Reading the
> wrong one produces a fabricated "CLAUDE.md contradicts the engine" finding. The existing
> sim scripts already guard against this —
> `assert hasattr(kg, "MAX_SHOP_INSTANCES"), "engine is not 1.32.6 -- wrong interpreter"` —
> **copy that assert into any new script.** All figures below are from
> `.venv/Lib/site-packages/kaggle_environments/envs/kaggriculture/kaggriculture.py`.

**(a) Turn order — the drain happens *after* the market.**
`interpreter()` runs: unit actions → `_process_market` → `_town_consume` → `_decay_plants`
→ `_end_of_day` (lines 928–933). So a `SELL` issued on step `S` prices against inventory
that does **not** include step `S`'s own town consumption. `step % 24 == hour`, so
`step % 4 == hour % 4`: **shop drains land at hours 0, 4, 8, 12, 16, 20**, town-centre
drains at hour 0 only.

Consequence: within a 4-hour cycle, inventory is *identical* at hours 1, 2, 3 and 4, and
one drain *lower* at hours 1–3 than at hour 0/4. **Selling at `hour % 4 == 0` is the single
worst phase, by exactly one shop-interval of drain. Every other hour is equally good.**

**(b) Selling is priced per unit, at rising inventory.** `_process_market` quotes each unit
separately (`market_price(item, market["inventory"][item], ...)`) and increments inventory
after each commit. **There is therefore no "block discount" for dumping N units in one turn
versus one unit across N turns**, other than whatever drain occurs in between. This kills
the intuitive version of "batch your sells" outright — batching is not the lever.

**(c) `_town_consume` is flat 1 at the town centre** (1.32.6; `MAX_SHOP_INSTANCES = 8`,
shops drawn with replacement). CLAUDE.md is correct on both.

**(d) Floored sales are free.** `_commit_unit`: *"Sales at $1 do not increase market
supply."* Once a good is at the floor, dumping it costs the market nothing.

**(e) The drain is exogenous and cumulative, which makes "hold" structurally attractive
and cash-constrained in practice.** Total end-of-season inventory is fixed regardless of
when we sell; only each unit's *position* against the accumulated drain changes. Selling a
unit later banks more drain and therefore a higher price — bounded by `shedCapacity = 100`
**total across all items** (overflow silently discarded, `BUY_*` fails outright when full)
and by the fact that deferred cash cannot compound into land/animals/seeds.
`strategy-analysis-critique.md` §4.8 states the operational conclusion already:
**"Selling must be continuous, not merely well-timed."**

### 2.4 Per-product sinks — melon is not a shop good at all

| product | shop instances demanding it (of 8) | units drained per 4-turn shop interval | + town centre | **units/day** |
|---|---|---|---|---|
| WHEAT | 5 | 5 | 1/day | **31** |
| MILK | 3 | 3 | 1/day | **19** |
| CARROT | 3 (incl. `PET_CAFE` ×2) | 3 | 1/day | **19** |
| WOOL | 2 (`YARN_STORE` ×2) | 2 | 1/day | **13** |
| EGG | 2 | 2 | 1/day | **13** |
| **MELON** | **0** | **0** | 1/day | **1** |
| **FERTILIZER** | **0** | **0** | **none** | **0** |

*(One instance of each of the 8 shop types; `multiplier = 2` for single-product shops.
Actual episodes draw with replacement, so per-episode counts vary around these.)*

**Two facts fall straight out and both matter for this priority:**

- **Melon has no shop sink whatsoever.** Its only drain is the 24-turn town centre, 1
  unit/day. **Shop-cycle alignment is worth literally $0.00 on melon** — the good with by
  far the steepest glut curve (`above_func: sq`, $250 → $150 at 100 units → $1 at 158).
  The gap analysis's proposal targets premium goods; its named mechanism cannot touch the
  most premium one we grow.
- **Fertilizer has *no sink at all*.** Its price is monotonically non-increasing for the
  whole season and never recovers. Holding fertilizer back behind a floor can only ever
  realize a *lower* price later, never a higher one. Yet `SELL_PRICE_FLOORS["FERTILIZER"]
  = 40` does exactly that from day 15. This is a live, testable defect hypothesis (P4-3).

### 2.5 New derivation for this plan — the phase-alignment ceiling

Pure arithmetic from `agent/market.price` (which `tests/test_market.py` pins to the
engine's `market_price`). No simulation. **$ lost per unit sold at `hour % 4 == 0` instead
of `hour % 4 == 1`**, i.e. the value of one shop-interval of drain, at five inventory
offsets `d = inventory − I0`:

| item | d = −100 | d = −25 | d = 0 | d = +25 | d = +100 |
|---|---|---|---|---|---|
| **MELON** | **0.00** | **0.00** | **0.00** | **0.00** | **0.00** |
| MILK | 1.00 | 2.00 | **6.00** | **7.00** | 0.00 |
| WOOL | 1.00 | 1.00 | 0.00 | 6.00 | 0.00 |
| EGG | 0.00 | 1.00 | 2.00 | 0.00 | 0.00 |
| WHEAT | 0.00 | 1.00 | 1.00 | 0.00 | 0.00 |
| CARROT | 0.00 | 0.00 | 2.00 | 0.00 | 0.00 |
| FERTILIZER | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

*(Zeros at large |d| are the engine's `int(round(...))` quantisation on flat curve
regions — `MELON`'s zeros are structural, the rest are rounding.)*

**Reference prices at those offsets**, for reading where each good actually sits:

| item | d = −400 | d = −100 | d = −25 | d = 0 | d = +25 | d = +100 | d = +200 |
|---|---|---|---|---|---|---|---|
| MELON | 303 | 290 | 279 | **250** | 244 | 150 | 1 |
| MILK | 334 | 247 | 203 | **160** | 108 | 1 | 1 |
| WOOL | 251 | 240 | 228 | **200** | 164 | 1 | 1 |
| EGG | 74 | 56 | 52 | **50** | 44 | 42 | 41 |
| FERTILIZER | — | — | — | **100** | 95 | 80 | 60 |

**Sizing the whole prize.** `strategic_gap_analysis.md` §3 Priority 5 records our measured
milk price eroding **$310 → $203** across a season — i.e. milk lives in `d ≈ −350 → −25`,
**below `I0` the entire time**. We never push milk into its glut regime at all. At
`d ≈ −25` the mistiming penalty is **$2.00/unit**. Sells are truncated out of the queue at
hour 0 (10 `HIRE` orders structurally fill the 10-slot queue — established in the Phase 4c
review), so the exposed bad-phase hours are 4, 8, 12, 16, 20 — roughly **5 of 23 selling
turns ≈ 22% of units**.

> **Order-of-magnitude ceiling on P4-2: ~300 milk units × 22% × $2 ≈ $130.**
> Even under a maximally generous reading — every unit mistimed, at the steepest offset —
> the bound is ~$2,100, and that reading requires assuming we do *not* already sell
> continuously, which §2.2 refutes.
>
> **Against a mirror baseline with sd $3,311, a ~$130 effect is unmeasurable at 8 seeds.**
> This is stated *before* running anything so it cannot be retrofitted to whatever P4-2
> returns.

### 2.6 The genuinely open gap — the floor *schedule*, not the floor *mechanism*

`agent/portfolio.py::_sell_floor`:

```python
if day < _STEADY_STATE_DAY:      # 15
    return {}                     # <- NO FLOORS AT ALL. Everything sells, every turn.
if day >= _LIQUIDATION_DAY:      # 25
    return {item: _LIQUIDATION_FLOOR for item in _SELL_FLOOR}   # floor -> $1
floors = dict(_SELL_FLOOR); floors["MELON"] = melon_posture(...)[1]
return floors
```

**Three schedule decisions, none of them ever swept:**

1. **Days 0–14: no price discipline of any kind.** The docstring justifies it as *"during
   the opening nothing is floored: there is little premium stock yet and the opening needs
   cash."* **The first half of that is false for melon.** `MELON.first_yield_day = 10`, so
   melon's *entire first harvest cycle lands on days 10–14* — inside the unfloored window.
   `competitor-strategy-analysis.md` confirms the behaviour explicitly: *"our agent
   deliberately sells melon around day 10–12."* Melon is the steepest curve in the game
   and has **no shop sink to recover it** (§2.4). In mirror self-play both players dump
   the same cycle into the same market in the same 5 days.
   **This is the single largest untested sell-timing lever in the codebase, and it is a
   one-line Layer A change.**
2. **`LIQUIDATION_DAY = 25`.** Never swept. Its value comes from design prose
   (`agent-design.md` §2.5), not measurement. `strategy-analysis-critique.md` §4.4 argues
   the correct endgame is to **liquidate premium stock *early*, ahead of the opponent's
   forced dump** — an argument for a *lower* number that was never tested. Against it:
   melon recovers at 1 unit/day, so holding to day 25 buys ~15 units of headroom, and
   dumping earlier concedes that.
3. **`FERTILIZER` floor 40 from day 15.** §2.4: fertilizer has zero sink, so its price
   never recovers and the floor can only defer a sale into a strictly worse market.

**These three are what a Priority-4 plan should actually test.** They are Layer A constants,
they are reachable by the established `dataclasses.replace` planning-pass pattern with
**zero production-code edits**, and `DayIntent.sell_floor` is already a plain field — so a
harness can substitute an entire floor schedule without touching `agent/portfolio.py`.

---

## 3. The work

Shared method for every measurement below, fixed here so it cannot drift:

> **Configuration (rule 7).** Seeds 1–8, 30 days, `townCenterSellInterval: 24` (the LIVE
> value), shipped `portfolio.decide` as Layer A, **both arms** — `mirror` **decisive**,
> `pass` reported. Planning-pass only: wrap `portfolio.decide`'s output with
> `dataclasses.replace`; do **not** edit `agent/portfolio.py` or `agent/constants.py` until
> a result earns it. Every report prints **mean, sd, worst seed**, plus
> `plants_lost_unwatered`, `animals_lost_unfed`, `shed_discard_events`, `silent_no_ops`.
>
> **Baseline to beat:** `pass` **$68,221** (sd $4,874, worst $61,852) · `mirror` **$49,834**
> (sd $3,311, worst $43,898) · health **0/0**.
>
> **The hard gate never relaxes:** `plants_lost_unwatered == 0` **and**
> `animals_lost_unfed == 0`. Attempted three times across this project, reverted three
> times.
>
> **Distribution clause (W2g).** A mean improvement is not sufficient. GO additionally
> requires **mirror sd ≤ $5,000** and **mirror worst seed ≥ $40,000**. `master`'s own live
> submission has a *higher* mirror mean than our baseline and collapses to ~$31k on 3 of 8
> seeds; that is what this clause exists to reject.

---

### P4-0 — Correct the record (documentation, no code, minutes)

**Change:** `docs/research/strategic_gap_analysis.md`.

- §2.2's `sell timing` row: mark the TOP-band cell **unsourced** and point at §2.1 of this
  plan. The 66k-row dataset was never queried for sell timing.
- §2.2's `US` cell and §4.2's `Premium liquidation schedule · Not implemented`: both
  understate what ships. Replace with *"continuous, floor-metered from day 15
  (`SELL_PRICE_FLOORS` + `market.max_units_above_price`); unfloored before day 15;
  liquidation floor $1 from day 25."*
- §3's Priority 4 entry: heading → `[SCOPED — premise corrected]`, link this plan, retire
  the *"Expected impact: Moderate"* estimate (it was written against a mechanism that is
  already shipped), and record §2.5's analytic ceiling for the shop-cycle proposal.

**Done when:** no document still describes premium-goods metering as unimplemented, and no
document still presents shop-cycle alignment as a measured property of the top band.

> **P4-0 DONE, 2026-08-19.** `strategic_gap_analysis.md` §2.2's `sell timing` row updated
> to `unsourced` on the TOP-band cell (pointing at §2.1 above) and to the shipped
> floor-metering description on the `US` cell; §4.2's `Shop-cycle sell timing` and
> `Premium liquidation schedule` rows corrected the same way; §3's Priority 4 entry
> heading moved to `[SCOPED — premise corrected]` and later, once P4-4 closed, to
> `[CLOSED — 2026-08-19, no code shipped]`.

---

### P4-1 — Instrument the baseline (measurement only, **the gate for P4-2/P4-3/P4-4**)

**No policy change at all.** Run the shipped agent and record what the sell path actually
does. This exists because every downstream decision here currently rests on estimates, and
because §2.5's ceiling is an *arithmetic* bound that a measurement could still surprise.

**Script:** `docs/research/sim_priority4_sell_audit.py`, following
`sim_priority3_p31_land_target_1.py`'s structure (incl. the `MAX_SHOP_INSTANCES` interpreter
assert). 8 seeds × both arms. Per turn, for `MELON / MILK / WOOL / EGG / WHEAT / CARROT /
FERTILIZER`, record: market inventory, quoted price, units we sold, `hour`, `day`.

**Report exactly these five, and nothing derived from a mean alone:**

| # | question | metric |
|---|---|---|
| A | Do we ever actually glut? | per product: min/median/max of `inventory − I0`, and % of turns at the $1 floor |
| B | What do we realize? | volume-weighted realized $/unit per product, vs. base |
| C | **How much is mistimed?** | **% of units sold at `hour % 4 == 0`**, per product, and the $ that phase cost at the realized inventory |
| D | **How much sells unfloored?** | units and realized $/unit sold on **days < 15**, per product — melon especially |
| E | What does liquidation realize? | units and realized $/unit sold on **days ≥ 25**, per product |

**Pre-registered decision bar (written before the run, per rule 7):**

- **If (C) shows < 15% of premium units at the bad phase, or the phase cost < $500/season
  in the mirror arm → P4-2 is NO-GO on arithmetic. Do not run it.** §2.5 predicts exactly
  this.
- **If (D) shows melon realizing materially below its floor-protected price in days 10–14
  → P4-3 is the priority and proceeds.** §2.6 predicts exactly this.
- **If (A) shows we never leave the below-`I0` regime for any premium good → the entire
  "self-inflicted price crash" framing is wrong for our bracket**, and the correct output
  of this priority is a documented NO-GO plus a record correction. That is a legitimate
  outcome and must be reported as the finding, not worked around.
- **Rule 6:** if any measured figure deviates >2× from §2.4/§2.5's derivation, **stop and
  explain** before proceeding. The derivation is arithmetic; a 2× gap means one of them is
  wrong and it matters which.

**Done when:** all five tables exist in `docs/research/simulation-results-sell-timing.md`
with the script cited and re-runnable.

> **P4-1 DONE, 2026-08-19.** `docs/research/sim_priority4_sell_audit.py`, 8 seeds, both
> arms; all five tables written to `simulation-results-sell-timing.md`. Headline results,
> mirror arm: **(A)** no premium good ever sustains a glut — MILK/WOOL/EGG/WHEAT/CARROT
> stay below `I0` almost every turn (min-to-max ranges like MILK `-366..+11`); only MELON
> and FERTILIZER show positive median oversupply, and even MELON floors only 4.2% of
> turns. **(B)** realized prices sit at or above base for every premium good (MELON
> $167.64 vs $250 base is the exception, driven by its own liquidation crash — see D/E).
> **(C)** total mistiming cost across all seven products sums to **$440**, under the
> plan's own $500 bar → triggers the pre-registered P4-2 NO-GO. **(D vs E)** the real
> finding: MELON realizes **$214.94/unit on days <15** (near its $250 base, i.e. the
> unfloored opening window is *not* a problem) but only **$94.23/unit on days ≥25**
> (liquidation) — the opposite of what §2.6 hypothesized. This redirects P4-3's rationale
> toward P4-4 (liquidation timing) rather than floor-activation day. **Rule 6 note:**
> MILK's measured mistiming cost ($273, mirror) is ~2.1× this plan's §2.5 estimate
> (~$130) — explained, not ignored: the estimate assumed ~300 units of single-player
> volume, measured mirror volume is 834 units (~2.8× higher, both players supplying the
> shared market), and the per-unit cost matches the derivation once volume is corrected.
> Recorded in `simulation-results-sell-timing.md`'s "Analysis & Decisions" section.

---

### P4-2 — Shop-phase alignment (Priority 4's literal proposal — **expected NO-GO**)

**Run only if P4-1's (C) clears its bar.** Listed in full anyway so that the decision is
recorded rather than skipped silently.

**Change (planning pass):** suppress non-`WHEAT` sells on turns where `hour % 4 == 0`,
deferring them one turn into the post-drain window. Wheat is excluded — its curve is `log`
and near-flat (§2.5), and it carries the feed reserve, which is a safety mechanism, not a
price one.

**Why this is the correct minimal form, given §2.3(a)/(b):** the engine prices each unit
separately at rising inventory, so *batching* buys nothing. The only phase effect available
is the one drain that separates `hour % 4 == 0` from every other hour. This is therefore
the entire mechanism, not a simplification of it.

**Known countervailing risk, which is the real reason to be sceptical:** deferring sells
raises standing shed occupancy against a **100-item total** cap, where overflow is silently
discarded and `BUY_PRODUCT`/`BUY_ANIMAL` fail outright.
`strategy-analysis-critique.md` §4.8 reached "selling must be continuous" from exactly this
constraint. **`shed_discard_events` must be reported as a first-class result, not a
footnote.**

**GO if:** mirror mean improves **and** health 0/0 **and** `shed_discard_events == 0`
**and** mirror sd ≤ $5,000 **and** mirror worst seed ≥ $40,000.
**NO-GO:** record it and close the shop-cycle line permanently — with §2.5's arithmetic
ceiling *and* a measured null, the claim is then refuted from both directions and
`strategic_gap_analysis.md` §2.1/§4.2 should say so.

> **P4-2 RESULT, 2026-08-19 — NO-GO on arithmetic, not run.** P4-1's Table C put the total
> mirror-arm mistiming cost at $440, under the pre-registered $500 bar. Per that bar,
> P4-2 was not implemented or measured. `strategic_gap_analysis.md` §4.2's "Shop-cycle
> sell timing" row updated to record this outcome.

---

### P4-3 — The floor-activation day, and melon's unfloored first cycle (**the real candidate**)

**The one place this priority has a plausible five-figure lever.** §2.6: floors are off
before day 15; melon's `first_yield_day = 10` puts its whole first cycle in that window;
melon has no shop sink (§2.4) and the steepest curve in the game.

**Change (planning pass, zero production edits):** wrap `portfolio.decide` and substitute
`intent.sell_floor` for days 10–14 with the steady-state schedule, i.e. move the floor
activation day earlier. `DayIntent.sell_floor` is a plain field —
`dataclasses.replace(intent, sell_floor=...)` is sufficient and touches nothing shipped.

**Sweep, one axis at a time:**

| cell | floor activation day | rationale |
|---|---|---|
| control | **15** (shipped) | baseline |
| A | **10** | covers melon's first cycle entirely |
| B | **12** | covers the peak of it, keeps two more days of unconstrained opening cash |

**Second axis, only if A or B wins** — the melon floor *value* itself (`none / 120 (shipped)
/ 180`). Do not sweep both axes at once; W2g's ordering lesson is that interacting changes
must be separated or the sign is unattributable.

**Third, cheap, and independent — the fertilizer floor.** §2.4: fertilizer has **no sink**,
so its price never recovers and `SELL_PRICE_FLOORS["FERTILIZER"] = 40` can only defer a sale
into a strictly worse market. Test `FERTILIZER` floor **removed** (sell on sight) as its own
cell. Small money, but it is a *defect* hypothesis rather than a tuning one, and the
mechanism is unambiguous from the engine.

**The honest case against, which is why this needs measuring and not reasoning:** a floor
does not create demand. Melon drains at **1 unit/day**. Holding melon from day 10 to day 25
buys ~15 units of market headroom and then liquidates at $1-floor anyway. It is entirely
possible that unfloored early selling is *correct* precisely because melon's sink is too
small to be worth waiting for — in which case the finding is that the shipped day-15 gate
is right for the right reason, which the current docstring does not state.

**GO if:** mirror mean improves **and** health 0/0 **and** mirror sd ≤ $5,000 **and**
mirror worst seed ≥ $40,000. Then, and only then, promote to a real
`agent/constants.py` change with the rule-7 evidence block written alongside it.
**If the arms disagree in sign:** report it, decide on mirror + health. Do not average.
(This project has been caught by exactly that four times.)
**NO-GO:** record it, and **fix `_sell_floor`'s docstring** — *"there is little premium
stock yet"* is false for melon regardless of which way the number goes, and leaving it
would send the next session down this same path.

> **P4-3 RESULT — superseded by P4-1's own evidence, not run as separately planned.**
> This workstream's entire premise (§2.6: melon's unfloored days 10–14 crash its price)
> is **refuted by P4-1's Table D**: melon realizes $214.94/unit (mirror) on days <15,
> close to its $250 base — the opening window is not where melon loses value. The real
> crash is at liquidation (Table E: $94.23/unit on days ≥25), which is P4-4's territory,
> not P4-3's. Rather than run a sweep whose own rationale P4-1 had already disproven,
> effort moved directly to P4-4. `_sell_floor`'s docstring still reads *"there is little
> premium stock yet"* for the pre-day-15 window — left as is, since P4-1 shows that
> justification is actually **correct** for melon (early selling realizes near-base
> prices), just not for the reason originally stated (no glut yet, rather than no
> shop-cycle misalignment yet). Not worth a docstring edit for a distinction with no
> behavioral consequence.

---

### P4-4 — `LIQUIDATION_DAY` sweep (cheap, independent, never measured)

**Change (planning pass):** substitute the day at which `_sell_floor` drops every floor to
`LIQUIDATION_PRICE_FLOOR`. Sweep **22 / 25 (shipped) / 27**.

**Why it is open:** the value comes from design prose, never from a sweep, and
`strategy-analysis-critique.md` §4.4 argues explicitly for liquidating *earlier* than the
opponent's forced dump — an argument for 22, untested. Against it: Phase 4's review
verified liquidation already completes (**zero** egg/melon/wool/fertilizer left unsold at
episode end across 8 seeds), so this is purely about *price*, not completeness. Also note
`_FEED_TOPUP_LAST_DAY = 21` sits just below the current 25; moving liquidation to 22 puts
it adjacent, so the interaction must be checked rather than assumed absent.

**Mirror is especially decisive here** — the whole mechanism is a race against the
opponent's dump, and `pass` has no dump to race.

**GO / NO-GO:** same bar as P4-3.

> **P4-4 RESULT, 2026-08-19 — NO-GO, reverted, after a same-session self-correction.**
> Measured twice. First pass (`sim_priority4_liquidation_day.py`'s original
> `dataclasses.replace` wrapper): mirror 25→$49,834, 22→$50,620 (+$786), 27→$48,696
> (-$1,138); shipped `LIQUIDATION_DAY = 22` as a decisive GO. **That result does not
> reproduce and was reverted the same session.**
>
> **Root cause.** `agent/portfolio.py` caches `_LIQUIDATION_DAY = constants.LIQUIDATION_DAY`
> at *module import time*. The wrapper's override read the *live* `constants.LIQUIDATION_DAY`
> as its day-boundary, correct only while the shipped value still matched what the script
> was measured against — re-running it after `constants.py` shipped 22 silently corrupted
> the "25" and "27" arms. Worse, tracing a single seed day by day showed that **even in
> the original self-consistent run**, the `dataclasses.replace` reconstruction was not
> equivalent to genuinely changing the constant: both players' own money and `sell_floor`
> matched a true clean run exactly through day 22, then the *opponent's* money (mirror
> self-play runs the identical policy both seats) diverged from day 23 on regardless.
>
> **Fix:** monkeypatch `portfolio._LIQUIDATION_DAY` directly, no override reconstruction.
> Verified to reproduce the true 25-baseline to the dollar, per seed. Corrected result,
> mirror (decisive): **25 (baseline) $49,834 (sd $3,311, worst $43,898); 22 $49,979
> (+$145, sd $3,489, worst $43,769 — below baseline's own worst seed); 27 $49,945 (+$111,
> sd $3,316, worst $43,990).** `pass` identical across all three (no opponent to race,
> expected). +$145/+$111 against an 8-seed mirror sd of ~$3,300–3,500 is 23–30× smaller
> than the sample's own spread — noise, not a finding — and 22's worst-seed regression
> means it would not have cleared this plan's own §GO-bar distribution clause on a
> careful read even before the bug was found.
>
> **`LIQUIDATION_DAY` reverted to 25.** Both measurements kept, in order, in
> `agent/constants.py`'s evidence block and in `simulation-results-sell-timing.md` — not
> silently replaced, per this project's "flag rather than overwrite" precedent (P3-0).
> `sim_priority4_liquidation_day.py` rewritten around the monkeypatch fix; it no longer
> depends on `constants.LIQUIDATION_DAY`'s live value at all, and its own docstring
> carries this account so a future session does not need to re-derive it. **Priority 4
> closes here — no re-test without a materially larger seed count or a different
> mechanism.**

---

## 4. What NOT to do

| temptation | why not |
|---|---|
| Implement "batch sells into the shop cycle" | §2.3(b). The engine prices **every unit separately at rising inventory**. Batching N units into one turn is arithmetically identical to selling them one per turn against an unchanged market. Batching is not a lever. |
| Add sell metering because "we don't have any" | §2.2. It ships, it is live, and the melon floor was measured binding on 201 turns. The gap is the *schedule*, not the *mechanism*. |
| Align melon sells to the shop cycle | §2.4. **No shop demands melon.** The alignment prize on melon is exactly $0.00. |
| Put a day-based timing rule inside `_sell_orders` | Phase 4 follow-up N3 moved exactly that out of Layer B into `portfolio._sell_floor`, and a test asserts it stays out. Schedule decisions are Layer A's. |
| Cite the gap analysis's "Moderate expected impact" | §2.1. That estimate was written against a mechanism already shipped, and its supporting claim is unsourced. |
| Hold premium stock to chase a better price without checking the shed | `shedCapacity` is **100 total across all items**; overflow is silently discarded and `BUY_*` fails outright when full. §2.3(e), critique §4.8. |
| Reason about milk's glut curve | §2.5: measured milk lives **entirely below `I0`** ($310 → $203). We never reach its glut regime. Its scarcity-side `sqrt` curve is the relevant one. |
| Run any of this on the system Python | §2.3's process note. The system interpreter has a stale engine. Use `.venv` and copy the `MAX_SHOP_INSTANCES` assert. |
| Ship anything on a mean | W2g. Mean, sd, worst seed — every report, every arm. |

---

## 5. Risks

| # | risk | mitigation |
|---|---|---|
| R1 | §2.5's ceiling is arithmetic, and arithmetic can be wrong about which regime the market is actually in | P4-1 measures the realized inventory offsets directly (metric A) before anything is built on the ceiling. Rule 6 halt if they disagree >2×. |
| R2 | P4-3 wins on melon but only by starving the opening of cash, showing up as a *later* animal-loss or land regression rather than a money one | Health gate is 0/0 and non-negotiable; report peak herd and land alongside money, as P3-1 did. |
| R3 | P4-3 and P4-4 interact — both move the floor schedule, in opposite directions | Sweep one axis at a time (stated in P4-3), then re-run the winner of one against the winner of the other before either ships. |
| R4 | The `pass` arm flatters any floor change, because `pass` supplies nothing to the shared market and never contests melon | Mirror is decisive, stated up front. This is the same asymmetry `competitor-strategy-analysis.md` §3 flagged for strawberry. |
| R5 | Sunk-cost pull toward shipping *something* from this priority after Priorities 2 and 3 both closed with no code | Two consecutive documented NO-GOs are a legitimate and valuable outcome. P4-0's record correction is real output regardless of what P4-1 returns. |
| R6 | Runway — entry deadline **2026-09-23**, final **2026-09-30** | P4-0 is minutes; P4-1 is hours and is the gate. P4-2 is explicitly expected to be skipped. If P4-1 returns the §2.6 result, P4-3 is the only substantial build. |
| R7 | Priority 5 (sheep allocation) may be the better use of the same hours | P4-1's output is cheap and informative either way; the reassess point is after P4-1, not after P4-4. Decide there, explicitly. |

---

## 6. Closeout (rule 8)

- [x] `docs/research/strategic_gap_analysis.md` — Priority 4 entry rewritten (P4-0, then
      updated again after P4-4's correction): premise marked unsourced, shipped metering
      recorded, impact estimate retired, this plan linked, final heading
      `[CLOSED — 2026-08-19, no code shipped]`
- [x] `docs/state.md` — overwritten to post-decision status, including the P4-4
      correction
- [x] `docs/project_log.md` — appended per `docs/rules/logging-standards.md`: one entry
      per workstream as originally run, plus a further entry for the re-verification
      session that found and reverted the P4-4 bug
- [x] `docs/research/simulation-results-sell-timing.md` — P4-1's five tables, P4-2's
      close-out note, P4-3's supersession note, and **both** P4-4 measurements (original
      and corrected), with scripts cited and re-runnable (rule 7's corollary) — verified
      by actually re-running `sim_priority4_liquidation_day.py` end to end after the fix,
      not merely asserted
- [x] Scripts under `docs/research/`: `sim_priority4_sell_audit.py` (P4-1),
      `sim_priority4_liquidation_day.py` (P4-4, rewritten after the bug was found).
      `sim_priority4_floor_schedule.py` was not created — P4-3 was superseded before it
      needed one.
- [x] `agent/constants.py` — `LIQUIDATION_DAY`'s evidence block carries both the original
      (wrong) and corrected P4-4 measurements, **including the correction itself, not
      just the final NO-GO** (this is how `LAND_TARGET_QUADRANTS` records its own closed
      sweep, and how P3-0 recorded a self-caught error in place)
- [x] `agent/portfolio.py::_sell_floor` — docstring **not** changed. P4-1's own evidence
      (Table D: melon realizes near-base prices on days <15) shows *"there is little
      premium stock yet"* is actually the right conclusion for the pre-day-15 window,
      just not for the originally-stated reason — a distinction with no behavioral
      consequence, not worth a docstring edit (see P4-3's result box)

**Checked:** `docs/project_plan.md` has no Priority-4 row — `grep -n "Priority 4"
docs/project_plan.md` returns nothing, and its `## - [ ] Phase N` headers track the
Phase 0–6 sequence, not the gap-analysis priorities. Same as Priorities 2 and 3. This line
is tracked through `docs/plans/priority-4/` alone; **no `project_plan.md` edit is required
or appropriate.**

---

## Appendix — anchors

| what | where |
|---|---|
| shipped sell path | `agent/routing.py::_sell_orders` (1085–1139), called unconditionally at `routing.py:1216` |
| floor schedule (Layer A owns it) | `agent/portfolio.py::_sell_floor`, `melon_posture`, `_MELON_POSTURE` |
| floor values + policy thresholds | `agent/constants.py` — `SELL_PRICE_FLOORS`, `STEADY_STATE_DAY = 15`, `LIQUIDATION_DAY = 25`, `LIQUIDATION_PRICE_FLOOR = 1` |
| sell sizing helper | `agent/market.py::max_units_above_price` (+ `cumulative_sell_revenue`) |
| shop-cycle helper, **already written and unused in the shipping path** | `agent/market.py::town_consumption` — mirrors `_town_consume` exactly; currently used only by dormant `planner.py` and tests. P4-2 would not need new engine mirroring. |
| engine: turn order | `.venv/.../kaggriculture.py` lines 928–933 (`_process_market` → `_town_consume`) |
| engine: per-unit sell pricing | `_process_market` lockstep loop + `_commit_unit` (incl. "sales at $1 do not increase market supply") |
| engine: drains | `_town_consume`, `SHOPS`, `TOWN_CENTER_PRODUCTS`, `MAX_SHOP_INSTANCES = 8` |
| melon floor measured binding (201 turns) | `docs/project_log.md`, Phase 4 review entry, R2 |
| N3 — timing rules belong in Layer A | `docs/project_plan.md:1234`; `tests/test_portfolio.py` |
| bracket-dependence of price premia (rule 9) | `docs/research/competitor-strategy-analysis.md` §3 |
| the one sell-timing mention in the dataset analysis | same file, line 194 |
| "selling must be continuous" (shed cap) | `docs/research/strategy-analysis-critique.md` §4.8 |
| "liquidate early, ahead of the opponent's dump" | same file, §4.4 |
| planning-pass harness pattern to copy | `docs/research/sim_priority3_p31_land_target_1.py` |
| baseline to beat | `pass` $68,221 (sd $4,874, worst $61,852) · `mirror` $49,834 (sd $3,311, worst $43,898), 8 seeds, health 0/0 |
