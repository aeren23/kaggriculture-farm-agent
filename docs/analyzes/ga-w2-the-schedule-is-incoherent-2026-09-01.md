# W-2: the island-GA schedule collides with itself — 53% of it targets occupied tiles

**Date:** 2026-09-01 · **Closes** W-1/W-2 of [`step12-reopen-search.md`](../plans/step12-reopen-search.md)
· **Supersedes the cash-crater diagnosis** in
[`ga-w1-cash-crater-2026-08-31.md`](ga-w1-cash-crater-2026-08-31.md) as the *cause*, not as an
observation.

---

## 0. What was approved, and what it found instead

The user approved "the parked compiler-financing work": the island-GA line reaches **$38.5k**
against `agent_route`'s **$173.5k** on the same portfolio, and W-1 had traced that to money —
the compiler emits every sell at hour 0, the farm sits at $0–$37 through days 5–12, its
`BUY_LAND` orders fail, and 29 of 33 strawberry tiles go unplanted.

**Financing was real and fixing it did not fix the agent.** The schedule underneath it is
incoherent by construction, and that is what caps the line.

## 1. Financing, fixed and measured

Three successive repairs, each at the `compile_spec` output seam — nothing under
`scratch/ext/` modified. Median of 4 seeds, `melon` genome, `pass` opponent.

| arm | bank | land bought | plantings | strawberry |
|---|---:|---|---:|---:|
| stock | 38,532 | d15, d17 | 88 | 4 |
| spread + late sells | **55,504** | d15, d17 | 80 | 4 |
| + seed channel rebuilt (`BUY_SEED` 18 → 97) | 51,790 | d15, d17 | **81** | **4** |
| + end-of-day land retry, `w=6` | 45,470 | **d6, d11, d14** | 90 | **5** |
| full market-channel rebuild | 8,506 | d0, d14, d20 | 115 | 16 |

Read the last two rows together. The `w=6` ladder buys NE and SW **on the exact days the
genome schedules them** (`meta["unlock"] = {NW: 0, NE: 6, SW: 11, SE: 99}`) — the financing
defect is gone — and strawberry moves **4 → 5**. The full rebuild does reach 16 strawberry,
but only by buying land on day 0, and it costs **78% of the bank**.

**So: seeds are not the constraint, land timing is not the constraint, and money is not the
constraint.** Each was fixed in turn and the farm did not appear.

## 2. The actual constraint

Every scheduled planting, classified at the start of **its own scheduled day**, on the arm
where financing works (`spread + late sells`, seed 7000):

| status at the scheduled day | count | share | STRAW | WHEAT | MELON |
|---|---:|---:|---:|---:|---:|
| tile free **and** seed in hand | 54 | **10%** | 1 | 48 | 5 |
| tile **occupied by a standing crop** | **274** | **53%** | 7 | 247 | 20 |
| quadrant still locked | 169 | 33% | 87 | 64 | 18 |
| tile free, no seed | 20 | 4% | 4 | 11 | 5 |
| **total scheduled** | **517** | | 99 | 370 | 48 |

**Executed all season: 88** — more than 54 because tiles free up mid-day after a harvest.

`compile_spec` lays out 517 plantings on a 100-tile board without tracking when a tile frees
up. `_new_plant` gives wheat a multi-day lifespan and strawberry ~17 days; the engine's
`PLANT` silently no-ops on an occupied tile. So **more than half the schedule is unexecutable
the moment it is written**, by its own earlier entries.

The compiler is not unaware of workload — `compiler.py:145` computes "workload per day, for
the hire cap (~5 work-tiles per hand)". It uses that only to size the `HIRE` curve. Nothing
clamps the planting schedule against tile occupancy.

## 3. Why this matters more than the bank number

The GA scores genomes by running them through this compiler and this executor. If 90% of a
schedule is unexecutable by construction, **fitness is largely measuring how badly a genome
collides with itself**, not how good the farm it describes would be. Genomes that happen to
self-collide less score higher for a reason unrelated to farming.

That is a search-signal defect. It is the same worry W-3 was written to test from the crop
side ("is the GA's tomato convergence a tool artefact?"), reached here from the schedule side
and with a much larger effect: `peak` schedules **724** plantings, `melon` **517**, on 100
tiles.

> **This also retires "the executor is a 4–6× multiplier."** The executor is dispatching a
> wish list. Its own docstring calls itself "the MULTIPLIER on every schedule … the part you
> should improve"; on this evidence the schedule is the part to improve, and improving the
> executor would raise the fraction of an incoherent plan that gets executed.

## 4. What it would take

Making `compile_spec` lifetime-aware — carry a per-tile free-at day from `CROPS`
(`first_yield_day`, `max_lifespan_step`) and refuse to schedule a replant before it. That is a
change to the library's core rather than a post-process at its output seam, so rule 10's
"replace the package, don't edit one term" applies to the *compiler*, not to a route table.

Estimated ~2 weeks, and the payoff is now **bounded and legible** rather than unknown: it
would make the GA's fitness signal mean what it claims. It would not by itself close the gap
to `agent_route` — nothing measured here says the resulting schedules would be good, only
that they would be scoreable.

**Against a 2026-09-30 deadline with `agent_v48` and `agent_frontier` both live, this is a
research bet, not a submission path.** Recommendation is to stop the island-GA line here with
the diagnosis recorded, rather than spend the remaining month on it.

## 5. Reproduce

    .venv/Scripts/python.exe docs/research/ga_w1_rebuild_market.py     # the arm sweep
    .venv/Scripts/python.exe docs/research/ga_w2_schedule_coherence.py # the table in §2

Both gate on `hasattr(kg, "HINGE_GAIN")` and refuse to run outside engine 1.32.7.

## 6. Errors made and caught, in this session

* **Sold the herd's feed.** The first rebuild emitted a blind `SELL WHEAT` ladder; wheat is
  feed, and the compiler subtracts `herd_by_day[d] + 1` from its own wheat sells for that
  reason. Shed read all-zero by day 14. Protecting wheat then moved the bank **$549** — so the
  hypothesis was both wrong *and* not the cause, which the sweep showed rather than argued.
* **Counted animals on `kind == "ANIMAL"` tiles.** They live on `PASTURE`, and `shed` is not in
  the player-visible farm at all — it is `private["shed"]`. Both reads returned a silent zero,
  the same defect class as four earlier ones in this project. Caught by dumping the structure
  before trusting the probe.
* **Unconditional retries read as "retry until success."** `BUY_LAND` re-emitted over a 12-day
  window buys a *further* quadrant each time it succeeds; the executor has an animal ledger
  that prevents this for `BUY_ANIMAL` (`executor.py:80-88`) and **no equivalent for land**.
  That bought SE for $4,000 the genome never wanted.
