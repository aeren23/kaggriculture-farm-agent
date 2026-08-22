# Strategic Gap Analysis & Improvement Roadmap

**Date:** 2026-08-17 · **Scope:** Internal project analysis + external community research ·
**Purpose:** Identify all actionable improvement areas, prioritize by expected impact, and
propose an execution roadmap for the remaining ~6 weeks (deadline: 2026-09-30).

---

## Executive Summary

Our agent is currently **ranked ~2,700 of ~4,500 teams** (score ~605, below the field
median of ~740). The top-10 target requires ~3,050 — a **5× rating gap**. The analysis
below identifies **7 specific improvement areas**, of which **3 are high-priority and
actionable within the remaining timeline**.

The single largest finding: **the competition meta is dominated by a specific production
blueprint** (~8 cows, 4–7 sheep, ~42 strawberry tiles, ~21 melon, zero carrot, 12–14
ramped hands, land deferred to day 7) that our agent structurally cannot execute. The gap
is not execution efficiency — it is a **portfolio and throughput design gap**.

---

## 1. Current Position — Where We Stand

### 1.1 Ladder Performance (40 episodes, submission `55469512`)

| metric | value |
|---|---|
| Record | 20W–19L (51.3%) |
| Our mean final money | **$50,650** (sd 18%) |
| Opponent mean final money | $53,670 (sd 42%) |
| **vs opponents ≥$65k** | **0W–12L** |
| Leaderboard rank | **~2,700 of ~4,500** |
| Score at rank 10 | **~3,050** |
| Late-game income rate | $2,957/day (56% of strong opponents' $5,261/day) |
| Timing safety | 0 `actTimeout` violations, worst turn 108ms of 1,000ms |

### 1.2 What Improved (Phase 4b→4c)

- Output **+64%** ($30,835 → $50,650)
- Late-game engine **now exists** ($902→$2,957/day, was decelerating)
- Win rate vs competent opponents: **9% → 50%**
- Contested melon **no longer costs us** (identical money curves)

### 1.3 What Did NOT Improve

- **Field improved faster (+74% vs our +64%)** — we lost relative ground
- **0 wins against top-tier opponents** (≥$65k, n=12)
- **86% of win/loss swing is still the opponent**, not us
- **36.1% of unit-actions are PASS** (vs opponents' 12.1%)
- **29.1% of turns** carry a bought-but-unplaced animal with empty structures available

---

## 2. The Competition Meta — What Top Agents Actually Do

### 2.1 Community Intelligence (from Kaggle discussions, notebooks, and public datasets)

| source | key insight |
|---|---|
| **"Findings from Zero to Top Meta"** (Rayk Kretzschmar) | Top agents use **fixed asset development plans** — pre-programmed sequences, not dynamic optimization. Static > adaptive in current meta. |
| **Kaggriculture Advanced Simulation Toolkit** | Includes `market_elasticity.csv` (pre-computed price curves), masterclass agent with "cash-buffer liquidity guards" and "market order batching" |
| **Reference Agents Dataset** | Established fixed-ladder benchmarking; top agents converge on ~8 cow / 4–6 sheep |
| **Community consensus** | The meta is "**deterministic mechanics first**" — zero-tolerance on watering/feeding misses, then optimize sell timing around shop consumption cycles (every 4 turns) |
| **Top-tier "blueprint"** | ~8 cows, 4–6 sheep, ~44 strawberry seeds, ~21 melon seeds, 12 hands, 3 quadrants, premium liquidation scheduling |

### 2.2 Our Agent vs The Meta

| dimension | **US (shipped v1)** | **TOP ≥3000** (66k-row dataset) | **community "fixed meta"** |
|---|---|---|---|
| **strawberry** | **0 tiles** | **41.7 plantings (100%)** | **~44 seeds** |
| **carrot** | 33.9 plantings | **0.0** | 0 |
| wheat | 82.1 plantings | 107.4 | ~105 |
| melon | 18.4 plantings | 23.8 | ~21 |
| animals | 8.1 cow + 2.0 sheep ≈ 10 | **~13.2** | ~8 cow + 4–6 sheep |
| **crew** | **flat 10 from day 0** | **peak 14, ramped** | **~12, ramped** |
| **land** | **2 quadrants, day 0** | **first land day 7** | **3 quadrants, deferred** |
| fertilizer | collected, **sold** (never applied) | **applied** (0.96% of actions) | applied to strawberry |
| idle (PASS) | **36.1%** | — | **7.8%** |
| sell timing | continuous, floor-metered from day 15 (`SELL_PRICE_FLOORS` + `market.max_units_above_price`); unfloored before day 15; liquidation floor $1 from day 25. | **unsourced** (see [`sell-timing.md` §2.1](../plans/priority-4/sell-timing.md#21-provenance-of-the-premise-where-shop-cycle-aligned-came-from)) | **metered + premium liquidation** |

### 2.3 The Gap Is Structural, Not Incremental

Our agent does not play the same game as the top tier. The differences are not "10% more
wheat" or "slightly better sell timing" — they are:

1. **A crop we don't grow at all** (strawberry — unanimously adopted above rating 1500)
2. **A crop we grow that top agents don't** (carrot — negative correlation with rating)
3. **A resource we throw away** (fertilizer — $47 sale vs ~$240 applied to strawberry)
4. **A fundamentally different opening** (we spend $1k on day-0 land; they defer to day 7)
5. **A different crew model** (we hire flat; they ramp)
6. **A different sell discipline** (we sell continuously; they meter premium sales)

---

## 3. Identified Improvement Areas — Prioritized

> ## ⚑ 2026-08-20 — THIS NUMBERED LIST IS RETIRED. The evidence above and below it is not.
>
> **Do not continue walking Priorities 6 → 7 in order.** A retrospective
> (`docs/plans/roadmap-retrospective-2026-08-20.md`) traced why five closed priorities
> produced one shipped constant, and the fault is in **this section's decomposition and
> ordering**, not in the analyses it draws from:
>
> - **A coupled bundle was split into independent priorities.**
>   `competitor-strategy-analysis.md` §7 states that land timing is *"part of this
>   experiment, not separate"*, that sell discipline is *"load-bearing"* for it, and that
>   fertilizer is *"only worthwhile **with** Experiment A"*. This list turned those into
>   Priorities 2, 3 and 4 and tested each **alone against a baseline that has none of the
>   others**. Each lost alone.
> - **A prerequisite was ranked below what it gates.** Priority 6 (market-order budget) is
>   item **2** on `simulation-results-strawberry-portfolio.md` §4's own prerequisite list,
>   whose item 3 begins *"Only then an allocation sweep"*. It is ranked `LOW` here.
> - **Priorities 2 and 3 each closed by citing the other's closure** — strawberry closed for
>   want of crew throughput; the crew mechanism (P3-2) was reverted because *"Priority 2 …
>   is closed NO-GO"*.
> - **`hire_hands > 10` was never actually measured.** "Flat 12/14 byte-identical to 10" is
>   not evidence 10 is optimal — `_hire_orders` caps at `MAX_MARKET_ORDERS_PER_TURN = 10`,
>   so both candidates *were* the control. Reopened as
>   `docs/plans/priority-3-reopened/crew-ceiling.md`.
>
> **What is retired:** the numbering, the ranking, and the instruction to work through it
> sequentially. **What is retained and still cited:** §1 (ladder position), §2 (the
> us-vs-top-band feature table and its correlations), and everything sourced from
> `ladder-performance-analysis-55469512.md` and `competitor-strategy-analysis.md`. Those
> measurements were never the problem and remain the best description of where this project
> stands.
>
> **Specifically for the two unrun items:** Priority 6's stated problem ("a 4th seed type
> truncates the wheat top-up") is **stale** — W2g moved the top-up ahead of seeds in the
> market queue. Its live content is the hour-0 `HIRE` monopoly on the 10-slot queue, folded
> into the reopened crew plan. Priority 7 (Layer C) remains dead on its own merits (6W–44L).
>
> Individual priority entries below keep their own closing verdicts, which are accurate for
> what each one tested.

### [IMPLEMENTED] Priority 1 (HIGH): Layer B Crew Throughput — `_ANIMAL_FETCHERS`

**The single most measurable, lowest-risk improvement available.**
*(Update 2026-08-17: Implemented `ANIMAL_FETCHERS=2`, yielding ~$750 lift in simulation. Idle placement backlog dropped from ~212 to ~156 turns. See `simulation-results-animal-fetchers.md` for full details.)*

| aspect | detail |
|---|---|
| **Problem** | Only the farmer (unit 0) can fetch animals from the shed. 29.1% of turns carry unplaced animals with empty pastures and 54.6% afternoon idle. |
| **Change** | Allow first N unassigned units to fetch → sweep `_ANIMAL_FETCHERS` over 1/2/3 |
| **Expected impact** | +$2,000–4,000 (hypothesis, not measured) → **Actual Impact:** ~$750 |
| **Risk** | Low — preserve "no other assignment this turn" condition; animal losses are a hard gate |
| **Why first** | Cheap, measurable, no architectural change. And: it **unblocks** Priority 2 — if the crew ceiling moves, strawberry becomes re-testable |

### [TESTED — NO-GO] Priority 2 (HIGH): Strawberry Portfolio Integration — Requires Crew Throughput First

**The largest potential gain, but blocked by current crew throughput.**
*(Update 2026-08-19: implemented the required Layer B changes (watering-throughput fixes,
market-order-ordering investigation, opening-cash-crater fix, an engine-derived planting-
cutoff correction) and ran the sweep this section calls for. Both blockers below turned out
to be non-issues once actually measured — the real blocker was the opening cash crater, not
crew throughput or the market queue — but the corrected allocation still lost money in both
arms at 8 seeds, health-clean, on the smallest and safest allocation tested. **NO-GO,
decisively measured, not a resource-constraint deferral.** Full account:
`docs/plans/priority-2-w2f-strawberry-sweep.md`'s W2f-2 result, `docs/plans/priority-2-strawberry-portfolio.md`'s
W3 result, `docs/project_log.md`'s `[2026-08-19 08:00:00]` entry. Do not reopen without a
materially different funding mechanism or allocation shape than what was already
eliminated — additive funding and melon-displacement — or, if reopened anyway, budget for a
multi-day investigation, not a quick win: getting the supporting mechanisms merely
health-safe took five separate implement-measure cycles.)*

| aspect | detail |
|---|---|
| **Problem** | We grow 0 strawberry. Every agent ≥1500 rating grows ~42 tiles. Strawberry is the most under-supplied good ($272 realized, 2.26× base), and fertilizer applied to strawberry is worth ~$240 vs $47 sold. |
| **Blockers** | (1) Same-day watering at 96.4% morning utilization → plants die. (2) 10-slot market queue → 4th `BUY_SEED` truncates wheat top-up → herd collapses 10→7.6. **Both disproven as the real constraint** — see the update above; (2) specifically was found not to survive reading `_hire_orders`' own guard (caps the hour-1 queue at 9, not 10). |
| **Required changes** | Multiple Layer B changes: planting-hour scheduling, market-order priority restructuring, `FERTILIZE` tier in `_TIER_ORDER`, and likely the animal-fetcher fix from Priority 1. **Done: watering throughput (W2a/W2b), planting-cutoff correction (W2f-0), opening-cash-crater fix (W2d), market-order-ordering investigation (W2g). Not needed: `FERTILIZE` tier — correctly stayed unbuilt, since it only pays on a nonzero strawberry target, which was never adopted.** |
| **Expected impact** | +$7k to +$25k (arithmetic projection, bracket-dependent — premium erodes as we climb) → **Actual: −$5,045 (mirror) / −$3,261 (pass) at the smallest allocation tested, both arms, 8 seeds.** |
| **Risk** | Medium-high — this is not a constant change, it needs code restructuring |

### [CLOSED — 2026-08-19] Priority 3 (HIGH): Opening Sequence — Land Deferral & Crew Ramp

**A concrete, measurable inefficiency — and, once fully measured, not a real one.**
**Plan:** [`docs/plans/priority-3/opening-sequence.md`](../plans/priority-3/opening-sequence.md)
*(Closed the same day it was opened — P3-0, P3-1, and P3-2 all ran 2026-08-19. This entry
was revised three times that day as each result landed; this is the final version.)*

**Both halves of this priority are now resolved, and neither survives in its original
form.**

**Crew ramp half — DEAD, measured and rejected 2026-08-15** (P3-0 corrected an earlier,
wrong "untouched" note written during the Priority 2 closeout).
`docs/research/simulation-results-strawberry-portfolio.md` §3 is titled "Hire ramp —
REJECT, and the premise was a peak-vs-mean misreading." Both the mechanism and the premise
fail: `hire flat 12`/`14` are **byte-identical** to flat 10 (`_hire_orders` returns `[]`
unless `hour == 0` and caps at 10 orders there); and "top agents ramp to 14" is a
peak-vs-mean misreading — hands reset nightly, and on **mean hands/day the top band is 8.8,
we are 9.9**. Every downward ramp also loses. **Do not re-sweep `hire_hands`.**

**Land deferral half — swept in both directions, shipped value confirmed optimal (P3-1).**
The blanket "defer to day 7" rule this section proposed was implemented and reverted the
same day (W2d): it introduced `animals_lost_unfed` where the baseline had none.
`LAND_TARGET_QUADRANTS = 3` loses in both arms (prior evidence). **`= 1`, the one axis never
tested, was measured 2026-08-19 and loses *decisively*: `animals_lost_unfed = 22` across 8
seeds in BOTH arms**, mirror money −$2,833 with sd more than tripling and worst seed
dropping $18,136, `pass` −$6,660. `peak_used` pins at exactly 25 (one quadrant) vs. `= 2`'s
37 — capping land removes room animal structures need, and animals with nowhere to stand
starve. **`LAND_TARGET_QUADRANTS = 2` (shipped) is the confirmed optimum of the three
values ever measured. No further land-target sweeping is warranted.**

**The "crew throughput is what actually binds" hypothesis — tested directly (P3-2), and
refuted.** A land-utilization measurement (3 seeds) had found peak tiles used pinned at
exactly 37 (not the full 50), suggesting a crew-imposed ceiling. A crew-spike hiring
mechanism was built to test this directly — extra `HIRE` orders, priced correctly as a
single-day marginal spike ($843 for 10→14, not $29,580 for a permanent 14-crew, correcting
a rule-9 error in the 2026-08-15 rejection's own arithmetic — gated on the exact condition
`_can_plant` uses to refuse further planting. **Measured 8 seeds, both arms: byte-identical
to control in every figure. The mechanism never fired once across 16 full seasons.** Traced
why: the trigger came within 1 unit of firing on 1 of 30 days, and even then was blocked by
early-game cash scarcity, not crew scarcity. **`_CROP_TILES_PER_UNIT` was never the
mechanism producing the 37-tile plateau** — that figure (plants + structures) is a natural
equilibrium of crop targets, planting cutoffs, and replant-cycle timing, not a crew ceiling
more hands could relieve. Reverted (unlike W2a/W2b, this mechanism protects no live
scenario — Priority 2 is closed and P3-1 already swept the land axis).

**Net: Priority 3 is closed with no code shipped.** The two changes this priority proposed
(blanket land deferral, crew ramp) were both tried and are both wrong; the two follow-on
hypotheses this project generated while investigating it (land = 1 is better; crew
throughput is the binding constraint) were both tested directly and are both wrong too.
The shipped agent's opening sequence (`LAND_TARGET_QUADRANTS = 2`, flat 10 hands) was
already at a locally-optimal point on every axis this priority identified.

| aspect | detail |
|---|---|
| **Problem** | We buy land day 0 ($1k of $3k bank) on a quadrant our crew can't fill (30 tiles empty daily). Top agents defer to day 7. We hire flat 10 from day 0 ($143/day); top agents ramp. **Idle-tile observation confirmed (~27/50 empty daily) but does not indicate a fixable inefficiency — see below.** "Top agents ramp" is disproven (they hire 8.8/day, we hire 9.9). |
| **Change** | ~~Defer `_LAND_TARGET_QUADRANTS` timing; implement crew ramp schedule~~ → **None. Every proposed and hypothesized change in this priority — blanket land deferral, crew ramp, `LAND_TARGET_QUADRANTS = 1`, crew-spike hiring — was tested and lost or proved inert.** |
| **Expected impact** | ~~+$1k–3k~~ → **$0. Fully closed, nothing shipped.** |
| **Risk** | N/A — no code shipped. |

### Priority 4 [CLOSED — 2026-08-19, no code shipped]: Sell Timing Optimization (see [`sell-timing.md`](../plans/priority-4/sell-timing.md))

| aspect | detail |
|---|---|
| **Problem** | ~~We sell continuously. Top agents align sales with shop consumption cycles~~ — **unsourced** (traces to a one-clause aside about strawberry in the TOP band, not a measured property of sell timing; see `sell-timing.md` §2.1). The mechanism it asked for (metered premium sells against a price floor) **was already shipped and live** — `SELL_PRICE_FLOORS` + `market.max_units_above_price`, measured binding on 201 turns across four mirror seasons (Phase 4 review). |
| **Change** | ~~Add sell-timing logic to `_sell_orders`~~ → **None shipped.** P4-2 (shop-phase alignment) is NO-GO on arithmetic (<$500/season mistiming cost, mirror; engine prices every unit separately so batching is not a lever). **P4-4 (liquidation-day timing) briefly shipped `LIQUIDATION_DAY = 22`, then reverted the same session** — the measurement that justified it did not reproduce (a planning-pass harness that looked self-consistent was not equivalent to genuinely changing the constant in mirror self-play). Corrected: +$145/+$111 against an 8-seed mirror sd of ~$3,300–3,500 — noise, not a finding. Full account in `sell-timing.md` and `simulation-results-sell-timing.md`. |
| **Expected impact** | **$0. Fully closed, nothing shipped** — same shape of outcome as Priorities 2 and 3. |
| **Risk** | N/A — no code shipped. |

### Priority 5 [CLOSED — 2026-08-20, no code shipped]: Sheep Allocation Rebalancing (see [`sheep-allocation.md`](../plans/priority-5/sheep-allocation.md))

| aspect | detail |
|---|---|
| **Problem** | ~~Wool holds at $200 (base), while milk eroded $310→$203~~ — was never the binding constraint; wool realizes $218–246 and finishes 30–570 units *below* `I0` all season, even at 6 sheep. **The real mechanism, found and confirmed:** `feedable_herd_growth`'s headroom is spent once per *species* per turn, not once per turn, inside `_animal_orders`' GOOSE/SHEEP/COW loop — a larger sheep target grows the herd by exploiting a second species' draw on the same turn's allowance rather than winning a genuine cow-vs-sheep trade. |
| **Status** | **Open Question 9 (cow/sheep split at herd ~10, raised 2026-08-12) is answered.** The shipped 2 sheep / 16 cow split is confirmed correct — not merely un-revisited. A ratio sweep (2/4/6/8 sheep, 8 seeds, both arms) run under **both** the real shipped feed gate and a corrected (never-shipped) version disagreed in exactly the way the mechanism above predicts: the shipped gate shows sheep>2 winning in mirror (+$447) but killing 3 animals/season in `pass`, every time — disqualified by the hard gate regardless of the mirror number. The corrected gate shows the hard gate holds throughout but the mirror win evaporates (flat to −$263) — there is no real portfolio benefit once the mechanism producing the apparent one is fixed. |
| **Change** | **None shipped.** P5-1 implemented the gate correction, measured it in both directions (mirror −$2,181, `pass` −$3,310 at shipped targets — the baseline's own herd size leans on the double-spend), found it loses, and reverted it (`git checkout`). P5-2's ratio sweep confirmed the shipped 2/16 split as the winner on both substrates, for different reasons. Phase 2b (cow-target axis) and P5-3 (sheep start day) were both explicitly conditional on the sheep sweep moving, and it did not, so neither ran. |
| **Risk** | N/A — no code shipped. Same outcome shape as Priorities 2, 3 and 4. |

### Priority 6 [FOLDED INTO `docs/plans/priority-3-reopened/crew-ceiling.md`, 2026-08-20]: Market Queue Expansion

| aspect | detail |
|---|---|
| **Problem** | ~~The 10-order market queue is a hard architectural constraint. Adding a 4th seed type truncates wheat top-up.~~ — **stale.** W2g (`docs/plans/priority-2-w2g-topup-ordering-and-variance.md`) already moved the wheat top-up ahead of seeds in the queue (`HIRE → topup → land → animals → seeds → sells`), so that specific truncation no longer occurs. The queue's live pressure point is the **hour-0 `HIRE` monopoly** — up to 10 HIRE orders fill the 10-slot queue by themselves, which is also *why* `hire_hands > 10` was unreachable through the shipped intent path (see the reopened Priority 3). |
| **Change** | **None run as a separate line.** `crew-ceiling.md`'s C-0 built and validated an ungated multi-turn HIRE substrate with mandatory queue-truncation accounting (`sim_priority3r_hire_lift.py`), and C-1's full sweep found **zero** wheat-topup truncation events across all 64 measured episodes — the queue-competition risk this priority worried about did not materialize; the loss it measured instead was cash-cost, not queue displacement. |
| **Risk** | N/A — folded, not run standalone. |

### Priority 7 (LOW): Layer C (Planner) Revival

| aspect | detail |
|---|---|
| **Status** | Implemented and tested; lost 6W–44L. Dormant by strategic ruling. |
| **Community signal** | Some teams experiment with 3-day look-ahead NPV, but the meta is dominated by static plans. |
| **Recommendation** | Keep dormant unless Priorities 1–3 plateau and time remains. No community evidence that search is the differentiator. |

---

## 4. Community Insights We Should Act On

> ## ⚑ 2026-08-20 — §4.2 checked with the same premise-first discipline applied to
> ## Priorities 3–5. Nothing in it is an open, evidence-backed opportunity right now.
>
> Full account: `docs/plans/roadmap-retrospective-2026-08-20.md`. Verdict per row, not
> asserted but checked against code and existing rulings:
>
> - **Fixed asset development plan** — already correctly rejected elsewhere in this same
>   document (§6: *"Copy the fixed meta verbatim — our architecture has advantages in
>   adaptation; copying a static blueprint loses that edge"*). The §4.2 row below
>   contradicted §6 by leaving it looking like an open question. It is not one.
> - **Cash-buffer liquidity guard ($2k+)** — no such mechanism exists, **and no
>   demonstrated defect motivates one on the shipped policy**: health is 0/0 across
>   several hundred episodes measured this session on the shipped `hire_hands=10`. The
>   one place a cash crater caused real harm (`plants_lost_unwatered=112`/8 seeds) was the
>   *rejected* aggressive-hiring candidates in `docs/plans/priority-3-reopened/
>   crew-ceiling.md` (C-1/C-2) — a problem this project already decided not to create,
>   not one the shipped agent has. Building a guard against a self-inflicted risk that was
>   never shipped is the same premise-skipping error this project keeps correcting.
> - **Clone preemption** (detect mirror strategy, shift sales earlier) — **explicitly
>   out of scope by this project's own architecture decision**: *"Do not build: Predictive
>   opponent modelling, with one exception: melon-race detection"* (`CLAUDE.md`). This is
>   not the exception. It also duplicates ground Priority 4 already measured and closed —
>   sell-timing effects in this bracket are worth <$500/season, mirror (`sell-timing.md`).
> - **Weed-as-transaction** — already "partially implemented" per this row's own text;
>   the engine's one-action-per-unit-per-turn model bounds what more a "transaction" can
>   mean here, and no measurement suggests a live gap. Not pursued without one.
> - **Shop-cycle sell timing / Premium liquidation schedule** — already correctly
>   annotated below (tested-NO-GO and shipped-and-live respectively). No change.
>
> **§4.1 is the one item not closed by an existing ruling** — but it is a large,
> open-ended research task (re-mining the same external datasets
> `competitor-strategy-analysis.md` and the ladder analysis already drew from, now ~6
> days stale), not a quick continuation of the numbered list. Worth doing if the project
> wants a fresh strategic pass; not folded into "priority 6/7 continuation."
>
> > **Update, same day — §4.1 was run, and the "re-mining stale data" framing above was
> > wrong.** The reference-agents dataset is not a data refresh; it is a **runnable
> > opponent ladder**, and playing it overturned a structural assumption behind every
> > measurement this project has taken (rule 7's two named arms, `pass` and mirror,
> > structurally cannot contest the market). Full result:
> > [`docs/analyzes/external-meta-analysis-2026-08-20.md`](../analyzes/external-meta-analysis-2026-08-20.md).
> > The §4.1 block below carries the per-resource outcome. **§4 is now closed in full.**

### 4.1 Resources to Download and Study

> ## ⚑ 2026-08-20 — §4.1 IS DONE. All four resources downloaded, run, and analysed.
> ## Full result: [`docs/analyzes/external-meta-analysis-2026-08-20.md`](../analyzes/external-meta-analysis-2026-08-20.md)
>
> §4.1 was written as a *refinement* task ("update our feature comparison periodically").
> It is not one. The reference-agents dataset turned out to contain a **runnable 10-tier
> opponent ladder**, and playing it produced the single largest structural correction this
> project has made since the geese→cows error:
>
> - We **beat tiers 0–5 8–0 each** and **lose 0–32 to tiers 6–9** ($40,751 vs $125,435,
>   4 seeds × 2 seats, tcsi=24, engine 1.32.6).
> - Against a do-nothing opponent we bank **$70,078**; against the meta line **$40,751**.
>   Our unit production is **identical** in both games — **100% of the $20,232 gap is
>   realized price**. Wool: $5,287 → **$40**. Melon's late units: $212 → $4.
> - **Development rule 7's two named arms (`pass`, mirror) both structurally lack an
>   opponent that can flood the market.** Every NO-GO this project has recorded was decided
>   without ever observing a contested one. The ladder is now available as a third arm —
>   `docs/research/bench_reference_ladder.py`.
>
> The analysis doc's §10 carries the candidate list (ladder-as-third-arm first), §11 the
> hard boundaries (we do **not** copy the meta line — licensing *and* strategy), and §13
> the honest scope limits. Nothing was shipped; no constant changed.

| resource | what it provides | status |
|---|---|---|
| **`raykkretzschmar/kaggriculture-reference-agents`** | Fixed-ladder reference agents for local benchmarking | **Done.** 10 runnable tiers, $3k→$164k. Now a third measurement arm; see analysis §2, §10.1 |
| **"Findings from Zero to Top Meta" notebook** | Strategy iteration log from a top competitor | **Done, and the useful content is the opposite of the blueprint.** Its author reached rank 9 then plateaued at **83–5 with a +$14,196 mean margin** — external confirmation that bank gap ≠ rating gap. Analysis §8 |
| **`market_elasticity.csv`** (from Advanced Simulation Toolkit) | Pre-computed 720-turn price curves | **Does not exist under that name.** Equivalent is `price_curves.csv`; cross-checked — **our `market.py` model is exactly correct**. But the sibling `crop_economics.csv` makes *our own rule-9 error* (strawberry "ceiling" $3,809 vs $71,509 measured). Analysis §9 |
| **`georgymamarin/kaggriculture-episodes`** daily updates | Fresh competitive data | **Done, 79,264 seat-rows** (was 66,000). Sharpest new fact: `price_melon_min` is **$12.0** above rating 1500 and **$2.4** in the top band — melon is floored in every competent game. Analysis §7 |

### 4.2 Key Community Strategies We Don't Implement

| strategy | community adoption | our status |
|---|---|---|
| **Fixed asset development plan** (static sequence) | Dominant meta | **Deliberately not adopted** — see §6's own "why not" entry; adopting it trades away the dynamic heuristic's adaptation advantage for an unproven efficiency gain |
| **Shop-cycle sell timing** (every 4 turns) | Universal at top | **Tested (P4-2), NO-GO** — <$500/season mistiming cost at mirror; engine prices every unit separately so batching is not a lever (`sell-timing.md` §2.3(b), §2.5) |
| **Cash-buffer liquidity guard** ($2k+) | Common best practice | **Checked, not pursued** — no demonstrated defect on the shipped policy (health 0/0 throughout); the only cash-crater harm found was in rejected aggressive-hiring candidates, not the shipped agent |
| **Premium liquidation schedule** | Top-tier | continuous, floor-metered from day 15 (`SELL_PRICE_FLOORS` + `market.max_units_above_price`); unfloored before day 15; liquidation floor $1 from day 25. |
| **Clone preemption** (detect mirror strategy, shift sales earlier) | Advanced | **Out of scope** — `CLAUDE.md`'s architecture decision explicitly excludes predictive opponent modelling except melon-race detection; also duplicates Priority 4's already-measured sell-timing ground (<$500/season) |
| **Weed-as-transaction** (DIG → retry → rejoin route) | Basic hygiene | Partially implemented |

---

## 5. Recommended Execution Roadmap

> **Update 2026-08-19 — Priorities 1, 2, and 3 are all now resolved, ahead of this
> roadmap's own schedule, and the outcome is worse than the arithmetic below assumed.**
> Priority 1 shipped for a measured ~$750 (not the estimated $2,000–4,000). **Priority 2
> is NO-GO** (strawberry loses money even on the smallest, safest, health-clean
> allocation, after every one of its own listed blockers was fixed — §3's entry).
> **Priority 3 is closed with nothing shipped** (every proposed and hypothesized change
> tested and lost or proved inert — §3's entry). Of the three priorities this roadmap
> built its "+14%–50% output, top-quartile plausible" case on (§7), **two contributed
> $0**. Read §7's update before treating any figure below as current.

### Timeline: ~6 weeks remaining (deadline 2026-09-30)

```
Week 1-2 (Aug 17-31):
├── PRIORITY 1: _ANIMAL_FETCHERS experiment (1/2/3 sweep)
│   └── If positive: immediate merge + resubmit
├── PRIORITY 3: Opening sequence (land deferral + crew ramp)  
│   └── Can run in parallel with Priority 1
└── Download reference agents + masterclass for study

Week 2-3 (Aug 25 - Sep 7):
├── PRIORITY 2: Strawberry integration (if Priority 1 succeeded)
│   ├── Restructure market queue priorities
│   ├── Add FERTILIZE tier to _TIER_ORDER
│   ├── Add strawberry to _crop_targets
│   └── Planting-hour scheduling fix
├── PRIORITY 4: Sell timing optimization
│   └── Meter premium goods to shop consumption cycles
└── Resubmit and measure on ladder

Week 4-5 (Sep 8-21):
├── PRIORITY 5: Sheep allocation sweep
├── Iterate on whatever moved the needle
├── Fresh ladder analysis with new data
└── Final submission preparation

Week 6 (Sep 22-30):
├── Entry deadline: Sep 23
├── Final validation and regression testing
├── Final submission: Sep 30
└── NO new features after Sep 25
```

---

## 6. What NOT to Do

| temptation | why not |
|---|---|
| **Revive Layer C (planner)** | Lost 6W–44L. Community meta is static plans, not search. No evidence search is the differentiator. |
| **Chase top-10 through constant-tuning alone** | The gap is 5× in rating and categorical. Constants alone won't close it. |
| **Copy the "fixed meta" verbatim** | Our architecture (dynamic heuristic) has advantages in adaptation; copying a static blueprint loses that edge without guaranteeing their efficiency |
| **Add RL/PPO** | Action space encoding is a research problem, not a 6-week task. Community confirms this. |
| **Ignore our test methodology** | Rule 7 (two configurations), mirror-decisive, health-gated — this has caught errors 4 times. Don't shortcut it. |

---

## 7. Honest Assessment

> **Update 2026-08-19 — this section's arithmetic has not survived contact with
> measurement, and the failure is worth stating plainly rather than quietly revising
> the numbers.** The paragraphs below were written 2026-08-17 as a forecast; they are
> kept verbatim, followed by what actually happened.
>
> | | forecast (below) | measured |
> |---|---|---|
> | Priority 1 | +$2,000–4,000 | **+$750** |
> | Priority 2 (strawberry) | +$7,000–25,000 | **NO-GO — $0**, loses money even at the smallest, safest, health-clean allocation (`docs/plans/priority-2-w2f-strawberry-sweep.md`) |
> | Priority 3 (opening sequence) | +$1,000–3,000 | **CLOSED — $0**, every proposed and hypothesized change tested and lost or proved inert (`docs/plans/priority-3/opening-sequence.md`) |
> | "Herd at 12–14 (from 10)" | assumed | **Refuted directly** — `hire flat 12/14` measured byte-identical to flat 10; the engine structurally caps hour-0 hiring at 10 |
> | "30+ fewer idle tiles per day" | assumed | **Refuted directly** — capping land to relieve idle tiles (`LAND_TARGET_QUADRANTS = 1`) caused 22 animal deaths across 8 seeds in both arms; idle tiles are not surplus, they are load-bearing margin |
>
> **Two of the three priorities this section's "+14%–50%, top-quartile plausible" case
> rests on contributed $0**, and did so via *decisive* measurements, not resource
> constraints or running out of time — each was tested against a GO/NO-GO bar fixed in
> writing before the measurement ran, and failed it cleanly. **Priority 4 (sell timing)
> closed the same way** — its one candidate that briefly looked like a win
> (`LIQUIDATION_DAY = 22`) did not survive re-verification and was reverted; see its own
> entry above. **Priority 5 (sheep allocation) makes it four for four** — its own
> apparent win turned out to be a feed-gate defect wearing a portfolio costume, and
> evaporated once measured against a corrected substrate. The realistic near-term
> ceiling from this roadmap's own priority list is Priority 1's actual **$750**, full
> stop. **Top-quartile via Priorities 1–5 should not be treated as a live plan; it was a
> hypothesis that was tested and did not hold.**

**Can we reach top-10?** Unlikely through the improvements above alone. The gap is ~5× in
rating, and even the most optimistic arithmetic on Priorities 1–3 yields +14% to +50% in
output — roughly moving from rank ~2,700 to ~1,500–2,000. Top-10 would require structural
changes to our sell timing, crew scheduling, and production pipeline that are closer to a
rewrite of Layer B than a parameter sweep.

**What can we realistically achieve?** Moving from below-median (rank ~2,700) to
**top-quartile (rank ~1,000–1,500)** is plausible with Priorities 1–3. This would mean:
- Strawberry revenue stream online
- Herd at 12–14 animals (from 10)
- 30+ fewer idle tiles per day
- $65k–75k mean final money (from $50k)

**What should success look like on Sep 30?** An agent that:
1. Grows strawberry alongside melon and wheat
2. Applies fertilizer to strawberry
3. Maintains a 12–14 animal herd
4. Meters premium sales to shop cycles
5. Defers land purchase to fund seed capital
6. Has been validated on 50+ ladder episodes at the new performance level

---

## Appendix: Source Documents Referenced

| document | location |
|---|---|
| Competitor Strategy Analysis | [`competitor-strategy-analysis.md`](file:///c:/Users/alihe/OneDrive/Masaüstü/kaggriculture-farm-agent/docs/research/competitor-strategy-analysis.md) |
| Ladder Performance Analysis | [`ladder-performance-analysis-55469512.md`](file:///c:/Users/alihe/OneDrive/Masaüstü/kaggriculture-farm-agent/docs/research/ladder-performance-analysis-55469512.md) |
| Engine Migration Record | [`engine-version-migration-1.32.4-to-1.32.6.md`](file:///c:/Users/alihe/OneDrive/Masaüstü/kaggriculture-farm-agent/docs/architecture/engine-version-migration-1.32.4-to-1.32.6.md) |
| Project Rules | [`CLAUDE.md`](file:///c:/Users/alihe/OneDrive/Masaüstü/kaggriculture-farm-agent/CLAUDE.md) |
| Current State | [`state.md`](file:///c:/Users/alihe/OneDrive/Masaüstü/kaggriculture-farm-agent/docs/state.md) |
| Strawberry Test Results | [`simulation-results-strawberry-portfolio.md`](file:///c:/Users/alihe/OneDrive/Masaüstü/kaggriculture-farm-agent/docs/research/simulation-results-strawberry-portfolio.md) |
