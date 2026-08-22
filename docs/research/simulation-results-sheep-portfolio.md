# Open Question 8 — sheep/wool re-evaluation

**Date:** 2026-08-12
**Harnesses:** `docs/research/sim_wool_absorption.py`, `docs/research/sim_sheep_portfolio.py`
**Status:** **Open Question 8 is CLOSED. The shipped 1–2 sheep allocation stands.**
**Production code changed:** none — planning pass, per the task boundary.

> ## ⚠ 2026-08-19 — the "inert ask" finding below (§"The byte-identical-candidates
> ## pitfall") has expired; everything else on this page still stands
>
> **This page's headline conclusion ("1–2 sheep stands") was measured at a herd of 5–6,
> and its own reopening box (bottom of this file) already said not to trust the per-slot
> numbers past that herd.** `docs/plans/priority-5/sheep-allocation.md` re-derives them at
> the current herd (~10) rather than reusing this page's figures, per CLAUDE.md rule 9.
>
> **Specifically dead:** the finding that asks of 2, 4, 6 and 8 sheep produced
> **byte-identical** episodes (one sheep bought on day 27 regardless of the ask). At the
> current herd size the ask is fully responsive — 0/2/6 sheep produce genuinely different
> herds, compositions and money (`docs/research/sim_priority5_herd_composition.py`, 2026-08-19
> scoping run). Do not cite the byte-identical result as still true.
>
> **Still standing, verified again at the new herd size:** the wool-market correction
> below (season absorption 142–394 units, not the 59-unit standing-oversupply threshold)
> and the general per-slot method ("is a sheep worth more than the cow it displaces").
> Wool finishes 30–570 units below `I0` even at 6 sheep in the 2026-08-19 rerun — the
> market is not, and was never, the binding constraint.
>
> **New mechanism found in the rerun that this page did not have visibility into:** the
> feed gate (`feedable_herd_growth`) is spent once **per species per turn**, not once per
> turn — `_animal_orders` calls it separately for GOOSE/SHEEP/COW against the same
> unmutated `farm`/`shed`. A larger sheep target can therefore buy extra animals by
> exploiting a second species' draw on the same turn's headroom, growing the herd rather
> than trading cows for sheep one-for-one. This may be a large part of why the 2026-08-19
> scoping run shows sheep=6 looking like a win in mirror — see the new plan's §2.4 before
> reusing any number from that scoping run as a decision.
>
> Original page follows, unedited.

---

## Verdict

**No tested sheep allocation beats the shipped baseline under mirror self-play.** The
existing "1–2 sheep, opportunistic" decision is confirmed correct — but **for a different
reason than §1.6 gives**, and that correction is the most reusable part of this result.

| candidate (mirror, decisive) | mean money | Δ vs baseline | seeds better |
|---|---|---|---|
| **baseline: 2 sheep from d15 (SHIPPED)** | **$48,172** | — | — |
| no sheep: 0 | $46,484 | **−$1,688** | 1/8 |
| modest: 4 sheep from d15 | $48,110 | −$62 | 0/8 |
| larger: 6 sheep from d15 | $48,110 | −$62 | 0/8 |
| large: 8 sheep from d15 | $48,110 | −$62 | 0/8 |
| early: 2 sheep from d4 | $48,278 | +$106 *(inside noise)* | 4/8 |
| early+: 6 sheep from d4 | $47,464 | −$708 | 4/8 |

Per-seed sd is **$4,528** at baseline, so every delta above except "no sheep" is well
inside noise. The one separated result is that **removing sheep is worse**, not that
adding them is better.

CLAUDE.md rule 7 — configuration: shipped `agent/portfolio.py` as base Layer A with only
the sheep (and where stated, cow) target overridden, driving shipped `agent/routing.py`;
seeds 1–8; `townCenterSellInterval: 24` (live, §6.8); health gate clean in every cell
(`postcondition_failures` and `shed_discard_events` 0 throughout; animal losses 0.0 except
0.2–0.5 on the two early-sheep arms).

---

## The reason §1.6 gives is wrong — for the third time, the same conflation

§1.6's sheep row reads: *"2 sheep produce ~76 wool against 59 units of headroom shared
with the opponent. A third sheep sells into the floor."*

**59 is a standing-oversupply threshold, not a season cap.** Wool's actual season
absorption, computed by replaying `_town_consume`'s arithmetic:

| | value |
|---|---|
| Units to the $1 floor (standing oversupply) | **59** |
| **Season absorption (live config)** | **142–394 units, mean 254** |
| Our achievable output at the shipped allocation | **~13 units/player** |

Two source facts, both read from the engine rather than assumed — and **one of them
contradicts the premise in the task brief**:

- **Wool has shop demand.** `SHOPS["YARN_STORE"] = ["WOOL"]`. The brief suggested wool
  might pattern with melon ("wool has no shop demand either"); it does not. Melon is the
  only product appearing in *no* shop's list, which is exactly why melon alone is exposed
  to `townCenterSellInterval`. Wool has both sinks and is not interval-limited the way
  melon is.
- **YARN_STORE is a single-product shop**, and `_town_consume` applies
  `multiplier = 2 if len(products) == 1 else 1` — so wool drains at **2 units per shop
  tick**, double the rate of a product sharing a shop's list.

**Wool's absorption is seed-dependent in a way no other product's is.** Shops unlock one
at a time in random order, one every `townShopUnlockInterval` (3) days, so YARN_STORE's
unlock day is a draw from {3, 6, …, 24}. Absorption ranges 142–394 units across seeds 1–20
purely from that draw. Any single-seed wool measurement inherits this variance.

**This is the third time the standing-oversupply-vs-flow conflation has produced wrong
reasoning in this project** — after `townCenterSellInterval` (§6.8) and milk/cows (§1.6's
superseded animal row). The difference is that this time **it did not change the answer**:
the conclusion "keep sheep at 1–2" survives, but the stated justification does not. The
floor is never approached — end-of-season wool inventory finishes **200–277 units *below*
`I0`** in every arm, including mirror and against a 7-sheep wool competitor, at a price of
**~$246 against a $200 base**. Wool is scarce all season, not glutted.

---

## What actually caps the sheep allocation: the feed gate, not the wool market

`feedable_herd_growth` is a whole-herd cap — `shed_wheat // 3 − herd`, with no species
term — and `_animal_orders` iterates **GOOSE, SHEEP, COW**, serving sheep *ahead* of cows.
So sheep and cows compete for the same slots, exactly as geese and cows did.

Traced on seed 1, hour 1, the days sheep could be bought:

| day | shed wheat | herd | gate headroom (`wheat//3 − herd`) |
|---|---|---|---|
| 14 | 15 | 4 | **1** |
| 15 | 11 | 5 | **−2** |
| 16 | 8 | 5 | **−3** |
| 17 | 13 | 5 | **−1** |
| 20 | 10 | 5 | **−2** |
| 25 | 11 | 5 | **−2** |

By day 15 — the day the shipped policy first asks for sheep — the gate's headroom is
already **negative** and stays there. Cows bought from day 4 have consumed the herd
budget, and wheat throughput cannot support more animals of any species.

### The byte-identical-candidates pitfall, diagnosed rather than reported as three nulls

Asks of 4, 6 and 8 sheep returned **identical** money, herd composition and end-market
state. This is the same shape the cow experiment hit, and the same cause. Dumping the
actual purchase orders on seed 1:

| ask | money | final cows | final sheep | SHEEP purchases |
|---|---|---|---|---|
| 2 | $59,364 | 6 | 1 | `[(day 27, 1)]` |
| 4 | $59,364 | 6 | 1 | `[(day 27, 1)]` |
| 6 | $59,364 | 6 | 1 | `[(day 27, 1)]` |
| 8 | $59,364 | 6 | 1 | `[(day 27, 1)]` |

**One sheep, bought on day 27, regardless of the ask.** The ask is not merely
under-delivered — it is entirely inert. This is §2.1a's "no pacing policy changes the
herd" finding extended a second time: the feed gate, not the target, determines both herd
size *and* composition.

It also means the candidate design was partly poorly chosen — "4 sheep", "6 sheep" and "8
sheep" are not distinguishable given the gate, and that is reported here rather than
presented as three independent nulls.

---

## The per-slot question, and why 2 sheep is near-optimal

Since the herd is capped, the real question is **"is a sheep worth more than the cow it
displaces?"** The measurements answer it from both directions:

- **Removing sheep loses $1,688** (mirror, 1/8 seeds better). The herd shifts from 5.4
  cows + 1.4 sheep to **7.0 cows** — so the slots *are* recovered, and the extra cows are
  worth **less** than the sheep they replaced.
- **Adding sheep earlier costs cows and gains nothing.** "2 sheep from d4" shifts the herd
  to 4.2 cows + 1.9 sheep and lands at +$106 (4/8 seeds — a coin flip); "6 sheep from d4"
  reaches 3.9 cows + 2.5 sheep and **loses $708**.

So the shipped allocation sits at a shallow optimum: the first ~1.5 sheep are worth more
than marginal cows, and beyond that the trade reverses. Consistent with the analytic
per-slot comparison against the engine's price function (engine-measured season yields,
daily FEED + CARE): **34 wool/sheep-season at ~$240/unit realised ≈ $8.2k**, against **36
milk/cow-season at ~$270/unit ≈ $9.7k** — close enough that ordering effects and start-day
decide it, which is precisely what the arms show.

---

## Validity controls

**Control B — baseline reproduction: PASSES to the dollar.** The shipped baseline returns
**$60,247 vs `pass`** and **$48,172 mirror**, byte-matching
`simulation-results-cow-portfolio.md`'s independently-measured figures for this exact
configuration. This is what establishes the harness drives the real shipping stack.

**Control A — per-animal season yields: MISMATCH against §1.4, for both animals, and
§1.4 is the one that is wrong.** Tracing the engine's own production events:

| animal | §1.4 states | engine-measured | production events | per-event yield |
|---|---|---|---|---|
| Sheep | 38 | **34** | 8 (days 6, 9, …, 27) | 6 then 4 × 7 |
| Cow | 39 | **36** | 11 (days 8, 10, …, 28) | 6 then 3 × 10 |

The mechanism is exact, not noise: each production event yields `1 + interval` units (base
1, plus one accumulated `pending_care_bonus` per cared day since the last event), except
the first, which is clipped to `max_held = 6`. Sheep: 6 + 7×4 = 34. Cow: 6 + 10×3 = 36.
The cow experiment attributed its sheep mismatch to its one-action-per-turn driver losing
production to `max_held`; that diagnosis was **wrong** — the driver is fine, and the same
~8–10% gap appears for cows too. §1.4's table is modestly optimistic for both animals.
This does not move any conclusion here (both are overstated by a similar factor, and the
arms measure in-game production directly rather than using the table), but §1.4 should be
corrected.

---

## What would actually unlock more wool

Nothing in the wool *market* blocks a larger sheep position — absorption is 142–394 units
against ~13 produced, and the price never leaves scarcity. The binding constraint is
**wheat throughput feeding a whole-herd gate**, which is already tracked as **Known Risk
R1** ("the feed gate is a stock test, not a flow test"), owner Phase 6.

**Recommendation: do not revisit the sheep target as a portfolio question.** Revisit it as
a *downstream consequence* of R1 — if a flow-based gate raises the sustainable herd, the
sheep-vs-cow split becomes a live question again, and this document's per-slot numbers are
the starting point. Until then the ask is inert and the allocation is correct.

> ## ✔ R1 RESOLVED 2026-08-12 — the condition above is met and the split is reopened
>
> **The resolution is not the flow gate this section anticipated.** Every flow-based gate
> tested lost money in both arms; wheat production is genuinely ~5.5 units/day and the
> stock test was measuring it correctly. What works is buying the shortfall on the market,
> which lifts the herd **6.5 → 10.0 under mirror** for **+$6,734, 8/8 seeds**. Evidence:
> `docs/research/simulation-results-feed-gate.md`, decision in `agent-design.md` §6.9.
>
> So the sheep-vs-cow split is a live question again — but **this document's per-slot
> numbers were measured at a herd of 5–6 and should not be assumed to hold at 10**, and
> the day-4-vs-day-15 sheep start day, explicitly left untested here "under a fixed gate",
> is now testable. Tracked as Open Question 9.

**Not tested, and deliberately out of scope:** whether the sheep start day should move
from `STEADY_STATE_DAY` (15) if the gate is fixed. The d4 arms here test that under the
*current* gate, where it can only crowd cows; under a fixed gate the answer could differ.
