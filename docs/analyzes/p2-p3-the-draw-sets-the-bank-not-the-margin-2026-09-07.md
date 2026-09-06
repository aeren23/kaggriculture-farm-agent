# P2/P3 — the draw sets the bank; the margin is set nine days before the floor

**Date:** 2026-09-07 · Continues
[`p1-the-shop-draw-is-the-variance-2026-09-07.md`](p1-the-shop-draw-is-the-variance-2026-09-07.md)
· **Corrects the step-13 thesis in one important respect.**

---

## 0. The correction, first

Step 13 said: *"Elo is lost in the p10."* P1 then found the p10 is set by the town's shop draw
(+0.661 with bank). Both statements are supported. **The inference joining them is not**, and it
is the load-bearing one.

**The market is shared, so a poor draw is poor for both players.** A low-bank game is not a lost
game — it is a low-bank game for two. Across our seven live replays:

    corr(day-10 strawberry buyers, OUR BANK)  = +0.691     <- reproduces P1's +0.661
    corr(day-10 strawberry buyers, OUR MARGIN)= +0.443     <- much weaker, n=7

| draw | our bank | opp bank | margin | result |
|---:|---:|---:|---:|---|
| 0 | 71,654 | 78,459 | −6,805 | loss |
| 1 | 41,503 | 60,791 | **−19,288** | loss |
| 1 | 49,775 | 40,385 | +9,390 | WIN |
| 1 | 62,002 | 67,174 | −5,172 | loss |
| 1 | 73,898 | 70,393 | +3,505 | WIN |
| 2 | 145,759 | 146,588 | −829 | loss |
| 3 | 117,912 | 109,952 | +7,960 | WIN |

The draw moves both banks together. What it *does* do is set how much room there is between the
players: the two widest margins (−19,288 and +9,390) are both 1-buyer towns, while the richest
draw produced the narrowest margin of all (−829 on 146k banks). **Poor draws are where games are
decided.** That is worth knowing, and it is not the same claim as "the floor loses us games".

## 1. The selling side has a low ceiling, and it was checkable before building anything

Phase 3a was going to clamp our sells to the market headroom under each threshold. Two
measurements taken before trusting it:

**We are not sitting on stock.** Our shed peaks at 30 strawberry, 10 milk, 17 wool and is empty
most days — the route sells continuously as goods arrive. Summed across the season, the value
idling in our shed while the price was still healthy (≥$40) is **$1,536–$2,484** of strawberry
in the bad episodes, **$0** of milk, $298–$1,607 of wool. There is almost nothing to pull
forward.

**Units sold at $1 are worth $1.** P1's headline "239 strawberry units sold at the floor" is a
symptom, not a cost: not selling them yields $0, so the direct loss is ~$239. The loss is that
the price reached $1 at all — which is a supply-and-drain condition, not a timing decision.

**And the two decisive episodes are identical on our side.** 104638592 and 104680933 have the
same shed trace, the same sell schedule, the same production — and price traces of
`99 99 ... 20 1 1 1 5 1 12 12 1 1` versus `99 99 ... 99 99 99 99 99 99`. Same agent, same
actions, different town.

The headroom guard was still built and measured rather than argued away. **It lost, hard** —
24 paired seeds, the unguarded base as opponent in every arm:

    arm                    n      p10     median   vs base    W-L-T
    BASE (self-play)      24   56,899    89,858        --   4-3-17
    p3_route              24   52,033    79,630    -9,920   0-24-0

    poor draw (0-1 buyers)   n=9    median  -5,186   p10 -18,075
    rich draw (2+ buyers)    n=15   median -13,662   p10 -37,937

**It loses in both buckets and wins zero of twenty-four games.** The mechanism is one this
project has already measured from the other direction: in a shared market our supply both earns
for us *and suppresses the opponent*, so withholding is unilateral disarmament — the headroom we
decline to use is headroom the opponent fills at the good price, while our own units pile into a
100-item shed whose overflow is silently discarded at each day's end. **NO-GO, and the ceiling
was known before the run, which is the right order to work in.**

## 1b. The bench that made this measurable

P2's gate passed, and it also explains a standing note in this project's memory — that local
benches overstate our bank by up to 1.67×.

| arm | p10 | median | p90 | sd | vs live |
|---|---:|---:|---:|---:|---|
| `agent_route` self-play (n=48) | 54,355 | 89,4xx | — | 25,0xx | p10 **+9.2%**, sd −13.7% |
| `agent_v48` self-play (n=48) | 48,466 | 82,185 | 124,851 | 27,414 | p10 **−2.6%**, sd −5.5% |
| `agent_route` vs `pass` (n=24) | 114,009 | 160,582 | 190,901 | 29,926 | median **+85%** |
| live reference (n=11) | 49,775 | 86,978 | 145,759 | 29,001 | — |

**The `pass` arm overstates the self-play median by 1.80×.** The inflation is not the harness —
it is the missing opponent. One player cannot glut a shared market, so no single-sided bench can
reproduce the condition that decides these games. Self-play reproduces the live p10 to within
2.6–9.2% and the sd to within 5.5–13.7%, and it reproduces the draw distribution too (0/1/2/3
strawberry buyers at 10/38/50/2% for route, 8/42/40/10% for v48).

## 2. Where our worst game was actually lost

Episode 104638592, a 1-buyer town: we banked 41,503, the opponent banked 60,791 **in the same
market**. Whatever separates them is a decision.

**It is not revenue.** Our estimated gross is *higher* than theirs — strawberry +6,514, carrot
+2,231, wool +2,669, total ≈87,500 vs ≈85,400.

**It is not the crew.** Peak 15 vs 12 looks damning, but mean hands/day is 9.4 vs 9.6 and the
whole season's `fib(n)` hire bill differs by **$2,243**, not $19,288.

**It is when the money arrived:**

| day | our bank | their bank |
|---:|---:|---:|
| 9 | 1,474 | 2,348 |
| 12 | 8,754 | **20,522** |
| 18 | 26,807 | 41,875 |
| 29 | 41,503 | 60,791 |

**The gap opens between day 9 and day 12 — nine days before strawberry touches the floor — and
never closes.** Gross through day 12: ours 26,552, theirs 38,101, a **$11,549** difference that
is 60% of the final gap.

What they do in that window and we do not:

    day  8   ours: FERT 7                        theirs: FERT 14, WHEAT 9, MILK 12
    day 10   ours: WOOL 2, FERT 11, MELON 48     theirs: FERT 11, MELON 60, MILK 12, WHEAT 6
    day 11   ours: FERT 13                       theirs: MELON 12, FERT 15, MILK 6, WHEAT 9

**They sell milk from day 8; we start on day 12.** We produce *more* milk over the season
(335 units vs 270) and realize **$33/unit against their $60**. Our shed shows why: it is empty
before day 12, so we are not withholding — **our herd simply starts producing later.**

Across all seven replays and both seats, the paired medians:

| good | our first sell (realized $) | their first sell (realized $) |
|---|---|---|
| MILK | day 12 ($33) | **day 8 ($47)** |
| STRAWBERRY | day 14 ($49) | day 16 ($54) |
| WOOL | day 6 ($86) | day 6 ($90) |
| MELON | day 10 ($179) | day 10 ($201) |

Milk is the consistent one. **"Sell earlier" is not a general rule** — on strawberry the
opponents start *later* and realize more — so this is specifically about how early the herd comes
online, which is a schedule property, not a selling policy.

## 3. What this means for the remaining plan

* **Phase 3a (headroom-gated selling) is a small lever by construction.** Measured anyway; the
  numbers are in the plan's progress log. It is not where the remaining days should go.
* **The real gap is the day 8–12 economy**, and it is a route/schedule property: herd online
  earlier, more market orders per turn in the opening third. That is the same shape as the
  island-GA diagnosis (W-1, "the executor barely trades") reached from live data instead.
* **P1's draw finding is still the best variance explanation we have**, and it still says
  something actionable: poor draws are the wide-margin games. But it is an *allocation* signal,
  not a selling one — and allocation is route territory.

## 4. Reproduce

    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p2_calibrated_bench.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p3_build_headroom_guard.py \
        build/p0_agent_route/main.py build/p3_route 8 28
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p3_measure.py \
        build/p0_agent_route/main.py build/p3_route/main.py --seeds 24
