# Is the executor the bottleneck? — measured, and the answer redirects the project

**Created:** 2026-08-27 · **Author:** Claude Code
**Answer: no. Executor quality is real but second-order; each system's schedule ceiling
dominates, and the three systems do not compose by halves. Our adopted route at $167,582
/ 86.9% is close to the practical ceiling of anything buildable in the time left, so the
remaining leverage is in ROUTE SELECTION, not production.**

> ## RETRACTED IN PART, same day -- see
> ## [`strawberry-rejection-invalidated-2026-08-27.md`](strawberry-rejection-invalidated-2026-08-27.md) sec 2
>
> The efficiency figures below (86.9% / 74.2% / 28.6%) are computed against
> `islandga.bound`, which models ONGOING crops as producing continuously. The engine does
> not: a strawberry tile yields 4 units and then dies (confirmed empirically -- 15 tiles
> produce exactly 60 units). The bound overstates strawberry by **3.4x** and tomato by
> **2.6x**, and correcting it puts our own route at **119.2% of an upper bound**, which is
> impossible -- the bound also models neither resold bought wheat nor herd fertilizer (our
> LOW table sells 1,906 fertilizer units).
>
> **The efficiency comparison, and the conclusion "the executor is second-order" that
> rests on it, are withdrawn.** The three banks it was built from are unaffected:
> adopted route $167,582, v1 routing $65,597, islandga reference $56,546. Their ORDERING
> stands; the attribution of the gaps between them does not.

---

## 1. The question

`route-search-feasibility-2026-08-27.md` ended with the margin search saturating at
−$111,319 and the library author's claim that the reference executor is *"the MULTIPLIER
on every schedule this search finds"*. That claim was the entire basis for a multi-week
executor build, so it was priced before building anything.

**Method** (`docs/research/ga_executor_gap.py`): `islandga.bound` computes an
engine-exact revenue upper bound, but only for its own greedy-optimal allocation. This
computes the same integral for an *arbitrary* allocation, so a specific schedule's
ceiling can be divided into what an executor actually banks from it.

## 2. Result — efficiency is real, and it is not what decides the bank

All against `pass`, each against its own schedule's ceiling:

| executor | efficiency | bank | that schedule's ceiling |
|---|---:|---:|---:|
| adopted route (`agent_route`) | **86.9%** | $167,582 | $192,785 |
| v1 routing layer (`agent/`) | 74.2% | $65,597 | **$88,442** |
| islandga reference executor | 28.6% | $56,546 | $197,884 |

**The banks are not ranked by executor quality.** v1's router is decent at 74.2%; it
banks little because the portfolio *it chooses for itself* tops out at $88,442 — wheat,
melon, carrot, and **zero strawberry**, which is the single largest line in the bound at
$95,542. The GA's schedule has more than twice that ceiling and is executed at 28.6%.

> **A correction made before the number was reported.** The first version of
> `route_allocation` charged every planting the whole remaining season, counting our 127
> wheat plantings as 1,543 tile-days against a true ~508. That inflated our bound and
> under-stated our efficiency (72.5% instead of 86.9%) — and the comment I had attached
> to it claimed the bias ran the *other* way. Fixed to charge each crop its own lifetime;
> recorded in the function's docstring because that class of annotation error survives
> review.

## 3. The composition test — and why it failed

If v1's router (74.2%) executed the GA's schedule (ceiling $197,884), the prediction
recorded *before* running was **~$147,000**. Bridge built at the `DayIntent` seam, with
`agent/routing.py` untouched (`docs/research/ga_v1_bridge.py`).

**Measured: $6,096.**

| day | money | hands |
|---:|---:|---:|
| 0 | $1,487 | 10 |
| 7 | $12 | 10 |
| 8 | **$0** | **5** |
| 29 | $8,408 | 10 |

Final board: 4 geese, 2 cows, **zero standing crops**. A textbook cash crater — the same
failure mode `portfolio.py`'s `_land_target` docstring records from W2d.

**Cause, and it is my error rather than a defect in any of the three systems.** The GA
blueprint is not a list of targets; the compiler *"derives the whole market channel from
it — financing derived from scratch: sells, seeds, feed, herd waves, land, the Fibonacci
hire curve."* The bridge took the genome's **targets** and left its **financing plan**
behind. The module docstring I wrote even claimed the bridge was rule-10-safe because it
edits no individual term — but **taking half a jointly-derived spec is editing it**.

`CLAUDE.md` rule 10 has now been demonstrated at three levels: cells inside one table
(eight workstreams), the handoff joint between two tables (−$49,900, 2026-08-26), and now
the boundary between a schedule and the financing derived with it.

## 4. What this bounds

Even granting the best case for the v1 line: raise v1's portfolio ceiling from $88,442 to
the ~$190,000 band and execute it at v1's own 74.2%, and it banks **~$141,000** — still
below the $167,582 we ship today. **The "fix v1's portfolio" path does not clear our own
route either.**

So all three production lines are bounded below our current build:

- stock executor + searched schedule → $56,546 (28.6% of $197,884)
- v1 executor + searched schedule → $6,096 (financing stripped)
- v1 executor + best conceivable portfolio → ~$141,000
- **what we ship → $167,582 (86.9% of $192,785)**

## 5. Where the leverage actually is

Production is close to saturated for the time available (33 days). The measured leverage
is in **selection**, and it is large:

| | live win rate |
|---|---:|
| melon-20 tables vs melon-HEAVY opponents | **62–69%** |
| melon-20 tables vs melon-LIGHT opponents | 12–38% |
| melon-12 tables vs melon-HEAVY opponents | 41% |
| melon-12 tables vs melon-LIGHT opponents | 50% |

A 20–30 point swing decided entirely by which table meets which opponent — against 0–3
points available from further production work. And the field's frontier already ships
this: `boatlee/v21-r1-public-state-route-portfolio` (multi-route portfolio) and
`mugundhjb/v21-multi-route-agent-sell-divergence-guarder` (**ten route variants**) are
public and **not yet pulled**.

The constraint that shaped everything before still holds and now points here: reactive
melon *acreage* is impossible (we commit day 1, the opponent is unreadable until day 12).
But choosing among carried routes is a different decision on a different clock, and the
top of the field makes it.

**Next: route portfolio and selection, not production.**
