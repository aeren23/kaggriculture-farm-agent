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
| sell timing | continuous | **shop-cycle aligned** | **metered + premium liquidation** |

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

### Priority 4 (MEDIUM): Sell Timing Optimization

| aspect | detail |
|---|---|
| **Problem** | We sell continuously. Top agents align sales with shop consumption cycles (every 4 turns for shop, every 24 turns for town center). Community calls this "premium liquidation scheduling." |
| **Change** | Add sell-timing logic to `_sell_orders` in `routing.py` — meter premium goods to avoid self-inflicted price crashes |
| **Expected impact** | Moderate — reduces price decay on our own sales |
| **Risk** | Low |

### Priority 5 (MEDIUM): Sheep Allocation Rebalancing

| aspect | detail |
|---|---|
| **Problem** | We run 8.1 cow + 2.0 sheep. Top opponents run 7+7. Wool holds at $200 (base), while milk eroded $310→$203. |
| **Status** | Noted as "opponent imitation, not measurement" in the ladder analysis. Must be measured, not assumed. |
| **Change** | Sweep cow/sheep ratio: current (16 cow / 2 sheep) vs 12/6, 10/8, 8/8, 7/7 |
| **Risk** | Low — Layer A constant change with established test methodology |

### Priority 6 (LOW): Market Queue Expansion

| aspect | detail |
|---|---|
| **Problem** | The 10-order market queue is a hard architectural constraint. Adding a 4th seed type truncates wheat top-up. |
| **Change** | Restructure `_market_orders` priority system — possibly separate buy-phase from sell-phase across turns |
| **Risk** | Medium — touches critical code path |

### Priority 7 (LOW): Layer C (Planner) Revival

| aspect | detail |
|---|---|
| **Status** | Implemented and tested; lost 6W–44L. Dormant by strategic ruling. |
| **Community signal** | Some teams experiment with 3-day look-ahead NPV, but the meta is dominated by static plans. |
| **Recommendation** | Keep dormant unless Priorities 1–3 plateau and time remains. No community evidence that search is the differentiator. |

---

## 4. Community Insights We Should Act On

### 4.1 Resources to Download and Study

| resource | what it provides | action |
|---|---|---|
| **`raykkretzschmar/kaggriculture-reference-agents`** | Fixed-ladder reference agents for local benchmarking | Download and integrate into test harness |
| **"Findings from Zero to Top Meta" notebook** | Strategy iteration log from a top competitor | Study the production blueprint and sell-timing logic |
| **`market_elasticity.csv`** (from Advanced Simulation Toolkit) | Pre-computed 720-turn price curves | Compare against our `market.py` price model |
| **`georgymamarin/kaggriculture-episodes`** daily updates | Fresh competitive data | Update our feature comparison periodically |

### 4.2 Key Community Strategies We Don't Implement

| strategy | community adoption | our status |
|---|---|---|
| **Fixed asset development plan** (static sequence) | Dominant meta | We use a dynamic heuristic — good, but vulnerable to execution bugs |
| **Shop-cycle sell timing** (every 4 turns) | Universal at top | Not implemented — we sell continuously |
| **Cash-buffer liquidity guard** ($2k+) | Common best practice | Not explicitly implemented |
| **Premium liquidation schedule** | Top-tier | Not implemented |
| **Clone preemption** (detect mirror strategy, shift sales earlier) | Advanced | Not implemented |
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
> writing before the measurement ran, and failed it cleanly. The realistic near-term
> ceiling from this roadmap's own priority list is closer to Priority 1's actual **$750**
> plus whatever Priorities 4 and 5 (sell timing, sheep allocation — neither measured yet)
> turn out to be worth. **Top-quartile via Priorities 1–3 should not be treated as a live
> plan; it was a hypothesis that was tested and did not hold.**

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
