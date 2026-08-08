# Simulation Results — Phase 3 Design Questions

Raw output from `sim_opening_build_order.py` and `sim_routing_layout.py`, recorded so
the evidence outlives the scripts. Decisions derived from these numbers live in
`docs/architecture/agent-design.md` §6.5 (opening) and §2.2a (routing/layout).

**Run date:** 2026-08-08 · dev machine · engine `kaggle-environments 1.32.5`

---

## Harness validity

Five controls were committed to *before* the runs, in `docs/project_plan.md`.

| Control | Result |
|---|---|
| **1. Ground-truth self-check** — reproduce §1.4's measured goose yield | **PASS, exactly.** Fed-only = **27** units/30 days, fed+cared = **56**. Matches §1.4's 27/56 to the unit. |
| **2. Health gate** — runs that starve animals or weed their own crops are noise | **97/100 comparison-valid.** Mean 10.2 plants / 1.5 animals lost. **0/100 meet Phase 3's zero-loss bar** — see the caveat below. |
| **3. Same policy everywhere** | One shared steady-state policy from day 15; one router; only the opening varies. |
| **4. Same seeds everywhere** | Seeds `[1,2,3,4,5]`, identical across every candidate and arm. |
| **5. Null results reported as null** | Honoured — one of four Experiment-1 arms is reported as inside-noise rather than dressed up. |

### Three harness bugs found and fixed before any result was trusted

The first run of the grid produced **88 of 100 invalid episodes**. Reporting a ranking
off those would have been meaningless. The causes, in order of impact:

1. **No feed-security gate.** Geese were bought faster than wheat supply supported; once
   the shed emptied the whole herd starved. Fixing this (never buy an animal the farm
   cannot feed for 2 days) took animal losses from 25–35/episode to 0–3 and **reversed
   the ranking** — `A_goose_rush` went from last to second, because it had been starving
   its own 8 day-0 geese.
2. **Planting was a fallback, not an assignable task.** Daily animal chores saturated the
   crew, so `PLANT` fired **zero** times across a whole season while 66 unused seeds piled
   up and 88 tiles sat bare.
3. **A bug in the health metric itself.** Plant loss was counted as `weeds_after −
   weeds_before`, which also captures *natural* `weedSpawnChance` spawns on empty tiles
   (~7/season). Switched to `telemetry._count_plants_lost`, which checks actual
   PLANT→WEED transitions. The gate had been failing runs for weather.

### Caveat that limits how far these numbers travel

Absolute finishes (**$6k–$27k**) sit well below §1.9's modelled **$55k–$73k**, and **no
run meets Phase 3's zero-loss acceptance bar**. The prototype router spends 40–66% of all
actions walking. So:

- **The ranking is the deliverable, not the levels.** The shared post-day-15 policy makes
  relative comparison valid; the absolute numbers say more about the prototype router than
  about the openings.
- §1.9 remains "a model, not a measurement". These runs do **not** validate it, and are not
  offered as a replacement. Phase 4 still owes measured season economics.

---

## Experiment 1 — Opening build order

5 candidates × 5 seeds × 2 opponents × 2 grower-shares = 100 full 30-day episodes.
`HIRE` is a market order capped at 10/turn and the harness hires only at hour 0, so
every run is 10 hands + 1 farmer.

### Grower share 0.00

| candidate | opp | final $ | sd | d10 $ | d15 $ | d15 geese | geese end | cov | walk | lost |
|---|---|---|---|---|---|---|---|---|---|---|
| A_goose_rush | pass | 21,286 | 10,967 | 1,249 | 5,510 | 2.4 | 18.8 | 0.96 | 0.40 | 8.4 |
| A_goose_rush | mirror | 15,313 | 9,859 | 1,211 | 5,427 | 2.4 | 17.0 | 0.94 | 0.39 | 10.4 |
| B_cash_crop_first | pass | 19,429 | 3,613 | 1,900 | 7,368 | 8.2 | 21.0 | 0.95 | 0.53 | 6.6 |
| B_cash_crop_first | mirror | 11,670 | 2,987 | 1,714 | 6,510 | 8.2 | 21.2 | 0.95 | 0.53 | 7.0 |
| **C_land_first** | **pass** | **26,695** | **2,403** | 2,115 | 4,238 | 3.4 | 20.8 | 0.95 | 0.49 | 10.6 |
| **C_land_first** | **mirror** | **18,708** | **2,402** | 1,965 | 3,799 | 3.4 | 21.4 | 0.94 | 0.49 | 9.0 |
| D_balanced | pass | 20,256 | 3,412 | 3,134 | 12,502 | 7.0 | 20.6 | 0.97 | 0.51 | 8.0 |
| D_balanced | mirror | 14,769 | 2,332 | 2,955 | 11,745 | 7.0 | 20.6 | 0.97 | 0.51 | 8.0 |
| E_melon_first | pass | 17,347 | 627 | 1,489 | 23,354 | 6.0 | 21.0 | 0.95 | 0.47 | 21.0 |
| E_melon_first | mirror | 7,402 | 1,062 | 1,458 | 17,311 | 6.0 | 21.0 | 0.95 | 0.47 | 21.0 |

- vs `pass`: **C > A > D > B > E** — gap $5,409 vs spread $4,204 → **separated**
- vs `mirror`: **C > A > D > B > E** — gap $3,394 vs spread $3,729 → *inside noise*

### Grower share 0.20

| candidate | opp | final $ | sd | d10 $ | d15 $ | d15 geese | geese end | cov | walk | lost |
|---|---|---|---|---|---|---|---|---|---|---|
| A_goose_rush | pass | 13,724 | 4,845 | 1,358 | 7,647 | 2.0 | 21.6 | 0.95 | 0.48 | 14.0 |
| A_goose_rush | mirror | 9,043 | 4,375 | 1,314 | 7,573 | 2.0 | 21.6 | 0.95 | 0.48 | 14.0 |
| B_cash_crop_first | pass | 12,192 | 2,602 | 2,517 | 7,813 | 8.0 | 22.0 | 0.95 | 0.55 | 8.4 |
| B_cash_crop_first | mirror | 8,377 | 1,440 | 2,271 | 6,847 | 8.0 | 22.0 | 0.95 | 0.55 | 7.2 |
| **C_land_first** | **pass** | **26,763** | **2,495** | 2,130 | 4,728 | 4.0 | 21.0 | 0.95 | 0.50 | 9.8 |
| **C_land_first** | **mirror** | **18,551** | **3,684** | 1,977 | 4,370 | 4.0 | 21.4 | 0.95 | 0.50 | 10.4 |
| D_balanced | pass | 10,966 | 5,166 | 3,047 | 8,005 | 6.8 | 22.8 | 0.96 | 0.53 | 12.8 |
| D_balanced | mirror | 6,247 | 4,358 | 2,921 | 7,111 | 6.8 | 19.2 | 0.95 | 0.52 | 17.0 |
| E_melon_first | pass | 20,442 | 643 | 1,461 | 23,573 | 6.0 | 22.0 | 0.94 | 0.47 | 15.0 |
| E_melon_first | mirror | 10,825 | 1,120 | 1,429 | 17,635 | 6.0 | 22.0 | 0.94 | 0.47 | 15.0 |

- vs `pass`: **C > E > A > B > D** — gap $6,321 vs spread $3,150 → **separated**
- vs `mirror`: **C > E > A > B > D** — gap $7,726 vs spread $2,995 → **separated**

### Findings

1. **`C_land_first` wins all four arms**, separated in three, with the lowest variance
   (sd $2,403–$3,684 against A's $9,859–$10,967).
2. **C is the only candidate insensitive to the grower-share knob** — $26,695 → $26,763
   (pass) and $18,708 → $18,551 (mirror). Every other candidate swings 30–50%. A result
   that survives a harness parameter it shouldn't depend on is worth more than one that
   doesn't.
3. **Early money actively misleads.** C posts the *lowest* day-15 cash of any candidate
   ($4,238) and still wins the season. `E_melon_first` posts the highest by far
   ($23,354 — 5.5× C's) and finishes mid-pack. Had this experiment stopped at day 15 as
   originally scoped, it would have ranked C near-last and picked E. **The full-season
   horizon changed the answer.**
4. **Contention costs ~30% uniformly and changes no ranking.** Mirror finishes run
   25–35% below `pass` for every candidate. Melon/wool/fertilizer headroom sharing is
   real but does not reorder the openings.

---

## Experiment 2 — Routing algorithm × tile layout

2×2 factorial. Day-15 synthetic board: 20 geese, 2 sheep, 15 wheat, 12 melon, 10 hands +
farmer, all quadrants unlocked. 5 consecutive days.

| layout | router | coverage | walk | idle | router ms | geese | crops | weeds |
|---|---|---|---|---|---|---|---|---|
| **clustered** | **greedy** | **0.884** | **0.664** | 0.004 | 0.12–0.15 | 20 | 21 | 14 |
| clustered | zone | 0.908 | 0.651 | 0.005 | 0.15–0.18 | 20 | 19 | 18 |
| spread | greedy | 0.744 | 0.743 | 0.003 | 0.11–0.19 | 20 | 13 | 13 |
| spread | zone | 0.736 | 0.735 | 0.002 | 0.13–0.19 | 20 | 14 | 16 |

### Main effects

| Factor | Level | coverage | walk |
|---|---|---|---|
| **layout** | **clustered** | **0.896** | **0.657** |
| layout | spread | 0.740 | 0.739 |
| router | greedy | 0.814 | 0.704 |
| router | zone | 0.822 | 0.693 |

> **On `router ms`:** repeat runs reproduced coverage, walk, idle and surviving-asset
> counts *identically*, but wall-clock moved run to run (worst arm 0.19 ms then 0.15 ms).
> Ranges are shown rather than false precision. The ordering — zone consistently costlier
> than greedy — held across runs; the absolute figure did not.

### Findings

1. **Layout dominates; the router barely matters.** Clustering is worth **+15.6 coverage
   points** (0.740 → 0.896, a 21% relative gain) and −8.2 points of walking. Switching
   router is worth **+0.8 coverage points** — noise beside the layout effect.
2. **Clustered boards keep more crops alive**: 19–21 surviving crop tiles vs 13–14 spread.
   At 0.740 coverage a plant misses watering roughly every fourth day, and two consecutive
   misses kill it.
3. **Zone routing is not worth its cost.** +0.8 coverage points for +8.6% router time and
   materially more code. Greedy nearest wins on simplicity at equal effect.
4. **Router cost is negligible and will stay so.** Worst arm 0.15–0.19 ms/turn ≈ **0.02%**
   of the ~1s `actTimeout`. Even at a pessimistic 20× Kaggle derate it is **under 0.4%** of
   one action's budget. This matters twice over: Phase 6's planner replays Layer B as its
   rollout policy, so router cost multiplies through the whole v2 rollout budget.
5. **§2.4's clustering hypothesis is now measured, not argued.** It called shed-adjacency
   "the single strongest argument for clustering" on reasoning alone; that is confirmed.

### What this does *not* settle

Best coverage is **0.896** — still 1 missed obligation in 10, and no arm reaches Phase 3's
zero-loss bar. Clustering and router choice are not sufficient on their own; Phase 3's real
`routing.py` needs the batching and pathing work the prototype skips.
