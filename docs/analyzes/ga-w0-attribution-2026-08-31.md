# W-0: the executor is the bottleneck, and the search was working

**Date:** 2026-08-31 · **Script:** [`../research/ga_w0_attribution.py`](../research/ga_w0_attribution.py)
**Plan:** [`../plans/step12-reopen-search.md`](../plans/step12-reopen-search.md) W-0
**Settles** the question `executor-gap-2026-08-27.md` opened and then had to retract.

---

## 0. Result

Our own shipped route's portfolio, encoded as an island-GA genome and run through the
**library's** executor — all figures against an idle opponent, matching how both reference
numbers were measured:

| | bank |
|---|---:|
| `agent_route`, **our** executor | **$167,582** |
| the same portfolio, **library** executor (`peak` encoding) | **$28,800** |
| the same portfolio, **library** executor (`melon` encoding) | **$40,864** |
| the library's own `species_envelope` genome | $33,496 |
| **island-GA's searched best**, library executor | **$56,546** |

**Our portfolio banks less under the library's executor than the GA's own searched genome
does.** The recovery of the $111k gap is *negative* (−14% to −25%).

## 1. What this settles

**The executor is the binding constraint, measured rather than argued.** The same portfolio
yields $167,582 under our route's executor and $28,800–$40,864 under the library's — a **4–6×
multiplier**. And the library's own hand-written species lands in the same band ($33,496), so
the ceiling is set by the executor across portfolios, not by any particular schedule.

**The search was not failing — it was succeeding inside a crippled system.** The GA's best
genome ($56,546) beats all three hand-designed portfolios evaluated under the same executor
($28,800 / $33,496 / $40,864) by 38–96%. The previous reading, "the search closed $50k and
then saturated", understates it: the search was correctly optimising for an executor that
destroys most of any schedule's value, and it beat human-designed genomes at that task.

This reverses the emphasis of `route-search-feasibility-2026-08-27.md` §3 without
contradicting a single number in it.

## 2. Why this attribution is trustworthy where the retracted one was not

`executor-gap-2026-08-27.md` split executor from schedule using `islandga.bound`, and that
bound models ongoing crops as producing continuously when the engine does not — overstating
strawberry 3.4× and tomato 2.6×, and putting our own route at an impossible 119.2% of an
upper bound. Those figures were withdrawn.

**This measurement uses no bound.** It takes a schedule whose value is independently known
($167,582 under our executor) and runs it through the other executor. The only modelling is
the encoding itself, and that is bracketed rather than assumed (below).

## 3. The encoding caveat, measured rather than waved at

The genome allocates one crop per tile for the season; our route **reuses** melon tiles after
harvest (position (2,0) is planted on day 0 and again on day 11). So no encoding is exact.
Two were run:

* **`peak`** — the concurrent peak exactly (day 18: WHEAT 27, STRAWBERRY 33, 14 animal tiles,
  74 of 75 occupied). Faithful to what the genome *can* express. → **$28,800**
* **`melon`** — 12 wheat tiles converted to melon with `melon2=1`, approximating our 20 melon
  plantings at the cost of tiles the genome cannot recycle. → **$40,864**

The bracket is **$12,064 wide and entirely below $56,546**, so the conclusion is robust to
the encoding uncertainty. Had the two straddled the reference points, the encoding would have
been the finding and no attribution would have been claimed.

## 4. What this licenses

**W-1 (fix `executor.py`) is now mandatory and W-2 is pointless before it lands** — exactly
the branch the plan pre-committed to for this outcome. Any search run on the current executor
optimises for a 4–6× handicap.

**What it does not license is extrapolation.** "The executor gets ~20% of ours, so the GA's
genome would bank ~$280k under a good one" is precisely the composition arithmetic that
predicted $147,000 for the v1 bridge and measured **$6,096**. The three systems do not compose
by halves; the multiplier is a diagnosis, not a forecast.

## 5. Next

W-1 as written: instrument the reference executor with the telemetry already trusted for our
own agent — silent no-ops, idle unit-turns and the tile under the idle unit, plants lost
unwatered, animals lost unfed, harvest coverage — and compare against our route's 0.3% no-ops
and 92.4% CARE. The difference is the work list, and it is finite.
