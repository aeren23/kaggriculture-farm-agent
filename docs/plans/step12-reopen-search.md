# Step 12 — Reopen the schedule search, and make it pay this time

**Opened:** 2026-08-31 · **Deadline:** 2026-09-30 (30 days)
**Prior attempt:** [`route-search-feasibility-2026-08-27.md`](../analyzes/route-search-feasibility-2026-08-27.md)
· [`executor-gap-2026-08-27.md`](../analyzes/executor-gap-2026-08-27.md)
**Tool:** `scratch/ext/kaggliculture-island-ga` (MIT, 1,781 lines, engine-exact on 1.32.7,
verified 126/126 price points). Our integration: `docs/research/ga_*.py`, 1,258 lines.

---

## 0. Why the first run saturated — four causes, and only one of them is settled

| # | cause | status |
|---|---|---|
| 1 | the reference executor banks **$56,546** from a schedule whose ceiling class matches ours, where we bank **$167,582** | **unattributed** — the efficiency figures that would have split this were retracted |
| 2 | `restarts` stayed at **0**: the island-cataclysm escape never fired | **undiagnosed** — "saturated" and "stuck with a broken rescue" are not distinguished |
| 3 | winner's curse: screen −$86,213 → confirm −$111,319 on 8 disjoint seeds | real, and the screen panel was only 12 seeds |
| 4 | the v1-executor shortcut banked **$6,096** against a predicted ~$147,000 | **settled** — the bridge took the genome's targets and left its financing behind, which is rule 10 at a third level |

**Cause 1 is the one that decides whether this line is worth 30 days**, and it has never
been measured cleanly. Everything below is ordered around answering it first.

---

## W-0 — Attribution. Blocks everything else. (~half a day)

**The question:** is the $56,546-vs-$167,582 gap the *executor* or the *schedule*?

**The experiment, and it is cheap because the genome is a declarative spec:** encode our own
shipped route's portfolio as a genome — quadrant unlock days 6/11/none, hire plateau ~10,
wheat 127 / melon 20 / strawberry 34 / carrot 6, herd 10 COW + 4 SHEEP — and run it through
the **library's** executor.

| outcome | reading | next |
|---|---|---|
| banks ~$140k+ | the executor is fine; **the search was the problem** | skip W-1, go to W-2 |
| banks ~$56k | the executor is the multiplier the author says it is | **W-1 first**, and W-2 is pointless until it lands |
| banks in between | both contribute; size each before committing | re-plan |

**Why this is the right first move:** it uses a schedule we *know* is worth $167,582, so it
isolates the executor with no bound, no efficiency model, and none of the machinery that was
retracted. It is also the experiment the previous attempt never ran — it went straight from
"the executor might be a multiplier" to a multi-hour search.

**Kill condition:** if the genome cannot express our portfolio faithfully (e.g. it cannot
represent our replant waves), say so and fall back to comparing on a portfolio *both* systems
can express, rather than reporting a number from a mis-encoded genome.

---

## W-1 — The executor, only if W-0 says so (~3–5 days)

The library author's own advice: *"if you improve one file, improve `executor.py`"* (339
lines). Do not rewrite it blind — **measure where it loses first**, with the telemetry
already trusted for our own agent:

* silent no-ops per episode (`_apply_unit_action` returns bare on every illegal action);
* idle unit-turns, and what tile the idle unit is standing on;
* `plants_lost_unwatered` / `animals_lost_unfed`;
* harvest coverage — scheduled productions that were never collected.

Our own route runs at **0.3% no-ops, 92.4% CARE, full fertilizer capture**. Whatever the
reference executor's numbers are, the difference *is* the work list, and it is finite.

**Gate:** the improved executor must reproduce W-0's genome at a materially higher bank
before any search runs on top of it. An executor improvement that does not show up on a
known-good schedule will not show up on an unknown one.

---

## W-2 — Search hygiene (~2 days, independent of W-0/W-1)

Three defects in the first run, each independently fixable:

**(a) `restarts = 0` is a diagnostic, not a result.** Instrument the cataclysm trigger and
prove it *can* fire — force it once with a lowered threshold. If it never fires because the
condition is unreachable, generations 29–58 were not "saturation", they were a stall with
the rescue disabled. This is one afternoon and it changes how run 2 is read.

**(b) The screen panel was too narrow.** 12 seeds produced a **$25,106** winner's-curse gap.
Widen it, and — the cheaper half — **stop scoring generations on the same seeds throughout**;
rotate the screen panel so a genome cannot overfit to a fixed world set.

**(c) Fitness should use the calibrated opponent panel, not a single opponent.** The previous
fitness was margin against `agent_route` alone. We now hold a panel (mirror + `agent_v48`)
that reproduces the live final bank to **1.6%** and the live opponent bank to **3.4%**
([`bench_opponent_panel.py`](../research/bench_opponent_panel.py)). Optimising against one
opponent is how a build gets tuned into one corner of the RPS triangle — which is exactly the
55784274 failure.

---

## W-3 — Re-check the tomato conviction before building on it (~half a day)

The previous run's headline secondary finding was that **all four islands converged on
TOMATO 19–21**, treated as independent evidence that the tomato hinge is untapped.

**Two reasons to re-check it before it shapes a portfolio:**

1. **The compiler is not neutral about tomato.** `CROP_FILL_ORDER` begins with `TOMATO`, and
   tiles are handed out sorted by distance from the shed — so tomato systematically receives
   the **shortest-walk tiles**. Four islands converging on the crop the compiler favours
   structurally is much weaker evidence than four islands converging freely.
2. **Measured 2026-08-31: tomato's market is thinner than the bound suggests.** Its `hinge`
   curve stays flat until roughly 300 units below `I0`, and in our own games the town drains
   only **219 units across the whole season**, taking the price from $60 to **$88** — not the
   deep-scarcity pool it appears to be. Diverting 23 tiles to tomato was measured directly
   and lost **−$24k** ([`supply-is-a-weapon.md`](../research/idea3/supply-is-a-weapon.md)).

**Test:** re-run a short search with `CROP_FILL_ORDER` permuted (tomato last). If the islands
still converge on tomato, the finding is real and worth building on. If they follow the fill
order, the "untapped tomato" conclusion is an artefact of the tool and must be withdrawn.

---

## Budget, and the honest odds

**Compute is not the constraint.** Direct-`interpreter()` evaluation measured 7.4–8.5× over
`env.step()`, margin fitness costs 2.0× per episode, and the previous run did 24,228 games on
~9 of 12 cores. A second run of the same size is affordable inside a day of wall-clock.

**The constraint is that this has failed once and the deadline is 30 days.** So:

* **W-0 is a half-day and decides whether the other three are worth starting.** If it says the
  executor is fine and the search is the problem, the remaining work is W-2 + W-3 (~3 days)
  and one more search — a reasonable bet.
* If it says the executor is the multiplier, W-1 is 3–5 days *before* any search, and the
  honest read is that the line needs ~2 weeks with no guarantee. That is a real decision, not
  a formality, and it should be taken explicitly rather than drifted into.

**Standing kill condition for the whole step:** a searched genome does not ship unless it
beats `agent_frontier` on the calibrated panel, both seats, on a confirm panel disjoint from
the screen panel. The previous run's −$111,319 / 0W–16L is the bar it failed; nothing weaker
than a clean win on disjoint seeds counts.

---

## What this step does NOT do

It does not touch `agent_frontier` or `agent_v48`, which stay in the two submission slots
throughout. Search is an additive line: if it produces nothing, the live position is
unchanged.

---

# CLOSED 2026-09-01 — the line stops at W-1/W-2, with the cause identified

Full evidence:
[`docs/analyzes/ga-w2-the-schedule-is-incoherent-2026-09-01.md`](../analyzes/ga-w2-the-schedule-is-incoherent-2026-09-01.md).

| workstream | status | outcome |
|---|---|---|
| W-0 attribution | **done** | banks ~$38.5k → the table above routes to "W-1 first" |
| W-1 executor | **done, and the diagnosis it produced was wrong** | financing repaired; agent did not improve |
| W-2 search hygiene | **done — and it answered a bigger question than it asked** | the fitness signal is measuring schedule self-collision |
| W-3 tomato prior | **not run, and no longer needed** | W-2 answers the same worry from a stronger direction |

**W-1's cash-crater diagnosis was correct as an observation and wrong as a cause.** Sells were
repaired off hour 0 (+44%), the seed channel rebuilt (`BUY_SEED` 18 → 97), and land bought on
the genome's own unlock days (6 / 11 instead of 15 / 17). Strawberry plantings went **4 → 5**.
Money, seeds and land were each removed as constraints and the farm still did not appear.

**W-2's finding:** of 517 scheduled plantings, **274 (53%) target a tile still holding a
standing crop the schedule itself planted**, 169 (33%) sit in a locked quadrant, and only
**54 (10%)** are plantable on their scheduled day. `compile_spec` sizes the `HIRE` curve from a
workload model but never clamps the planting schedule against tile occupancy. So GA fitness
largely measures how badly a genome collides with itself.

**Recommendation, taken:** stop here rather than spend the remaining month before the
2026-09-30 deadline making `compile_spec` lifetime-aware (~2 weeks, payoff bounded but
unknown). `agent_v48` and `agent_frontier` are both live; this line was never a submission
path and is now a recorded negative result with a mechanism.
