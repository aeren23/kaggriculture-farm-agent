# Idea 3: the throughput gap does not exist. The gap is melon over-production.

**Date:** 2026-08-31 · **Scripts:** [`throughput_gap.py`](throughput_gap.py) ·
[`market_queue_probe.py`](market_queue_probe.py) · [`spend_decomposition.py`](spend_decomposition.py)
**Approved by the user** as the next line after the withholding lines closed, accepting the
rule-10 exposure that production-side work carries.

---

## 0. The premise was my own measurement error

Idea 3 was proposed on this table:

| | top-3 | us |
|---|---|---|
| hires / season | 289-303 | 277 |
| first land day | 5 | 6 |
| **tiles planted** | **199** | **187** |

Those figures came from a script of mine that counted **actions**. [Idea 4](../idea4/findings.md)
had already established that action counting over-states, and I carried the number into the
brainstorm, into `state.md` and into a findings document *after* proving the method wrong.

Re-derived from farm state — `hires_today` for crew, `unlocked_quadrants` for land, the
`(y, x, crop, planted_day)` set for plantings:

| build | hires | peak crew | first land day | **tiles planted** | animals | quadrants |
|---|---:|---:|---:|---:|---:|---:|
| Crop Dusta #1 | 294 | 12 | 5 | **178** | 17 | 3 |
| Subramanya #2 | 303 | 12 | 6 | **173** | 17 | 3 |
| Ryo Hasegawa #3 | 289 | 12 | 5 | **208** | 15 | 3 |
| **ours** | 277 | 12 | 6 | **187** | 14 | 3 |

**We plant more than two of the three.** Crew, quadrants and land spend are identical for
everyone. The hire gap is real (277 against 289-303, verified two independent ways — the
`HIRE` order count and the state counter agree exactly) but it is 4-9%.

## 1. Portfolio is close too

State-derived plantings:

| build | wheat | carrot | melon | strawberry | cow | sheep |
|---|---:|---:|---:|---:|---:|---:|
| Crop Dusta #1 | 114 | 18 | 18 | 32 | 7 | 6 |
| Subramanya #2 | 115 | 7 | 12 | 35 | 7 | 6 |
| Ryo #3 | 160 | 0 | 11 | 32 | 10 | 5 |
| **ours** | 127 | 6 | **20** | 34 | 10 | 4 |

Strawberry is effectively identical. The one clear outlier is **melon: 20 against 11-18.**

## 2. Two candidate explanations tested and closed

**Fertilizer order spam does not crowd the market queue.** We issue 817 fertilizer sell
orders, 20.7% of all market orders — but the 10-order cap binds on only **29 of 1,577 turns
(1.8%)**, and on those turns fertilizer is 5.9% of the orders while HIRE is 47.2%. There is
nothing being crowded out.

**We are not over-spending on crew — we under-spend.** Hire cost, reconstructed exactly with
the engine's own `_hire_cost` from the per-day `hires_today` counter: **ours $5,977** against
$7,441 / $7,558 / $8,207. Land spend is $3,000 for all four.

## 3. What the ledger actually says

Comparing **live with live** (our figures from the 60-episode submission CSV, theirs from
their replays) rather than mixing regimes:

| | inflow | bank | net spend |
|---|---:|---:|---:|
| Ryo #3 | 127,772 | 113,612 | ~17,160 |
| Subramanya #2 | 120,247 | 98,138 | ~25,109 |
| **ours** | **116,092** | **85,345** | ~30,747 |
| Crop Dusta #1 | 179,779 | 109,640 | ~73,139 |

There is no single top style — Crop Dusta churns (inflow 180k, outflow 81k) while Ryo runs
lean (128k / 20k). Both work. **Our inflow is only $11.7k under Ryo's**; the rest of the gap
is outgo.

## 4. The mechanism: we grow melon the market cannot absorb

| | melon tiles | melon units sold |
|---|---:|---:|
| Ryo #3 | 11 | 66 |
| Crop Dusta #1 | 18 | 102 |
| **ours** | **20** | **120** |

Melon has **no shop demand at all** — its only sink is the town centre, and at the live
`townCenterSellInterval` of 24 that is roughly **70 units for the whole season**
(`CLAUDE.md`). We produce **120**. Everything past ~70 clears at or near the $1 floor, and
the tiles that grew it were occupied for a 10-day `first_yield_day` plus harvest.

This costs twice: the units realise nothing, **and** the tile-days are unavailable to
anything else. It is regime-independent — melon's sink is fixed by the engine, not by the
opponent — so unlike the inflow comparison it does not depend on live-versus-local.

It is also exactly what the RPS post-mortem identified from the other direction: melon-20
is the signature of the band below rank 1,000, and melon 11-13 is what the top runs.

## 5. Conclusion, and it is not a guard-layer one

Idea 3 dissolved as posed — there is no throughput deficit to close. What is left is a
**portfolio defect in the recorded route**: 20 melon tiles against a ~70-unit seasonal sink.

Melon acreage is set by the route's own planting schedule, so this is **rule 10 territory,
not the Graft's guard layer**. The rule's answer is to swap the whole package rather than
retarget cells — and we already hold two packages that plant melon 11: `agent_v48` (live now)
and `agent_frontier` (gated, unsubmitted). The head-to-head tournament put both above
`agent_route` (+5,076 and +4,444 median margin, both seats, 24 episodes each), and this
gives that result a mechanism rather than only a scoreline.

**No further production work is proposed here.** The measured recommendation is the one
already on the table: keep v48, and put `agent_frontier` in the second slot.
