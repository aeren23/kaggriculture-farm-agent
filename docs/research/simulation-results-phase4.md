# Simulation Results — Phase 4 Design Questions

Resolves **herd-growth pacing** (Phase 4 scope) and **Open Question 3** (is a second
melon cycle ever correct?). Companion to `simulation-results.md`, which is Phase 3's
closed record and is not modified here.

Scripts: `sim_phase4_portfolio.py` (main grid), `sim_phase4_wheat_reserve_probe.py`
(diagnostic probe). Both are research tooling — nothing in `agent/` imports them and
pytest does not collect them.

---

## Harness validity

### The harness drives the **shipped** Layer B, not a prototype

Phase 3's `sim_harness.py` contains a prototype router. It has since diverged from the
merged `agent/routing.py` on every point Phase 3's own review fixed:

| | `sim_harness.py` | shipped `agent/routing.py` |
|---|---|---|
| `_PICKUP_BATCH` | 6 | **1** |
| `_FEED_DAYS_BUFFER` | 2 | **3** |
| `_LAST_PLANTING_HOUR` | 18 | **9** |
| `_TIER_ORDER` | no `DELIVER` tier | **has `DELIVER`** (§2.2 step 5) |

Reusing it would have measured a Layer B that is not shipping — the missing `DELIVER`
tier alone was blocker B2, which stranded harvested goods in unit inventories while
animals starved. **Every episode here calls the real `routing.route_turn`**, and the
only thing that varies between candidates is the `DayIntent` handed to it.

That is also why the result transfers directly: `DayIntent` is Layer A's real output
type, so a candidate here is literally a `(day, farm, private, market) -> DayIntent`
function — the `portfolio.py` signature. Unlike Phase 3, the winner is the
implementation spec rather than a discarded prototype. `sim_harness.py` has been given
a staleness header pointing at this; its measurement helpers (`self_check`,
`asset_counts`, `coverage`) are still used and are policy-independent.

### Validity controls

1. **Ground-truth self-check — PASS.** Reproduces §1.4's measured goose yields exactly:
   fed only **27** units/30 days, fed + `CARE` **56**. Runs before every grid; the
   script aborts if it disagrees.
2. **Health gate — clean.** **256/256 episodes** had `postcondition_failures == 0` and
   `shed_discard_events == 0`. No run was excluded. (Phase 3's guards holding up.)
3. **Same 8 seeds in every cell**; only the `DayIntent` varies.
4. **Null results reported as null** — see the reserve probe, which is one.

### Two harness bugs found and fixed before any result was trusted

Both were caught because a result looked *too clean*, the same way Phase 3's 88/100
invalid grid was caught by its health gate.

**Bug 1 — the melon dimension was vacuous.** The first grid returned **byte-identical**
money, melon units and spread for all four melon policies within every pacing row. The
"first cycle done" test was `day >= 13 and melon_tiles == 0`. Melon is a one-time crop,
so the whole first cycle clears its tiles in a single harvest around **day 11** — before
the `day >= 13` test — and by day 12 the router had already replanted, because the target
was still 15. Standing melon therefore never read 0 on or after day 13, the test was
permanently False, and all four policies silently collapsed to "always replant."
Fixed with a day-based boundary (`SECOND_CYCLE_FROM_DAY = 11`) derived from the crop
table rather than from a transient tile count. **Effect on the ranking: total — before
the fix the melon question had no measurable answer at all.**

**Bug 2 — two pacing candidates oscillated.** P1 and P3 keyed their goose target off
*standing* wheat tiles (`planted >= 16`, and `planted - 6`). Wheat is one-time, so the
standing count sawtooths: a live trace showed **16 → 10 → 6 → 16 → 13 → 3** on
consecutive days. The goose target flickered 0 ↔ 20 day to day, and on every day it read
0 `wants_more_animals` went False, collapsing `routing.py`'s wheat sell-reserve to 1 unit
and draining the shed of exactly the wheat the feed gate needed. **P1 — the candidate
committing the most wheat (26 tiles) — finished with the smallest herd because of it.**
Both are now monotone. **Effect on the ranking: P1 moved from last to mid-field.**

---

## Experiment design

Full factorial, **4 pacing × 4 melon × 8 seeds × 2 opponents = 256 episodes** (736 s).

Crossed rather than run sequentially because fertilizer volume scales with herd size and
melon/fertilizer headroom is shared with the opponent — the two questions were not
assumed independent. That turned out to matter (see Finding 3).

**Pacing candidates** (wheat tile target / goose target rule):

| | Rule |
|---|---|
| P1_wheat_first | 26 wheat tiles; no goose before day 8, then 20 |
| P2_gated_ramp | 16 wheat; target 20 from day 4, `feedable_herd_growth` the only brake (**≈ shipped `default_intent`, the control**) |
| P3_hybrid | 22 wheat; monotone ramp `min(20, 2×(day−3))` from day 4 |
| P4_capped_12 | 18 wheat; accept a 12-goose steady state |

**Melon candidates** — all share §1.7's resolved 15-tile *first* cycle; only replant
behaviour varies. `routing.planting_cutoff_passed` already enforces melon's day-18 last
plantable day, so no candidate can cheat the deadline.

| | Rule |
|---|---|
| M1_never | drop melon target to 0 from day 11 |
| M2_always | hold 15 tiles for a full second cycle |
| M3_headroom | replant 15 only if ≥60 units still sell above $120 |
| M4_smaller | replant a half-size (7-tile) second position |

**Opponents:** `pass` (zero contention) and **mirror** self-play (both boards run the
same candidate, so melon and fertilizer headroom is genuinely contested).

---

## Results

Mean over 8 seeds. `herd_ss` = mean herd over days 15–29. Losses split at day 25 to test
Phase 3's hypothesis that better pacing would reduce end-of-season starvation.

### Opponent: `pass`

| pacing | melon | money | sd | herd_ss | peak | lost<25 | lost≥25 | melon_u | fert_u | egg_u | cov |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_wheat_first | M1_never | 27,311 | 1,719 | 5.0 | 7.9 | 1.12 | 4.12 | 48.8 | 48.8 | 82.5 | 0.89 |
| P1_wheat_first | M2_always | 27,769 | 1,800 | 4.3 | 6.8 | 2.25 | 3.62 | 63.8 | 42.0 | 65.9 | 0.88 |
| P1_wheat_first | M3_headroom | 27,769 | 1,800 | 4.3 | 6.8 | 2.25 | 3.62 | 63.8 | 42.0 | 65.9 | 0.88 |
| P1_wheat_first | M4_smaller | 26,831 | 1,719 | 5.0 | 7.9 | 1.12 | 4.12 | 48.8 | 48.8 | 82.5 | 0.89 |
| P2_gated_ramp | M1_never | 26,656 | 2,843 | 5.2 | 7.9 | 0.50 | 5.62 | 53.2 | 54.9 | 107.8 | 0.88 |
| **P2_gated_ramp** | **M2_always** | **35,552** | 3,331 | 4.4 | 6.1 | 1.50 | 0.38 | 85.5 | 60.4 | 114.1 | 0.95 |
| P2_gated_ramp | M3_headroom | 35,552 | 3,331 | 4.4 | 6.1 | 1.50 | 0.38 | 85.5 | 60.4 | 114.1 | 0.95 |
| P2_gated_ramp | M4_smaller | 28,100 | 3,450 | 4.7 | 7.8 | 1.00 | 4.75 | 61.5 | 56.8 | 103.9 | 0.88 |
| P3_hybrid | M1_never | 24,402 | 3,323 | 5.2 | 8.4 | 1.50 | 2.25 | 39.8 | 56.4 | 107.1 | 0.89 |
| P3_hybrid | M2_always | 28,583 | 455 | 4.4 | 7.2 | 3.50 | 1.75 | 68.2 | 45.5 | 81.2 | 0.86 |
| P3_hybrid | M3_headroom | 28,583 | 455 | 4.4 | 7.2 | 3.50 | 1.75 | 68.2 | 45.5 | 81.2 | 0.86 |
| P3_hybrid | M4_smaller | 24,162 | 3,323 | 5.2 | 8.4 | 1.50 | 2.25 | 39.8 | 56.4 | 107.1 | 0.89 |
| P4_capped_12 | M1_never | 20,958 | 2,125 | 4.7 | 7.2 | 2.50 | 4.25 | 35.2 | 53.6 | 99.2 | 0.85 |
| P4_capped_12 | M2_always | 31,356 | 1,056 | 5.5 | 7.6 | 1.25 | 2.75 | 66.8 | 61.6 | 114.2 | 0.91 |
| P4_capped_12 | M3_headroom | 31,356 | 1,056 | 5.5 | 7.6 | 1.25 | 2.75 | 66.8 | 61.6 | 114.2 | 0.91 |
| P4_capped_12 | M4_smaller | 22,045 | 2,774 | 4.7 | 7.6 | 3.25 | 4.38 | 41.2 | 52.9 | 93.8 | 0.85 |

### Opponent: mirror

| pacing | melon | money | sd | herd_ss | peak | lost<25 | lost≥25 | melon_u | fert_u | egg_u | cov |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_wheat_first | M1_never | 21,379 | 2,882 | 4.7 | 7.9 | 0.62 | 4.00 | 51.8 | 48.1 | 84.4 | 0.90 |
| P1_wheat_first | M2_always | 22,340 | 2,681 | 4.9 | 8.0 | 1.88 | 4.75 | 68.2 | 46.6 | 76.0 | 0.88 |
| P1_wheat_first | M3_headroom | 21,379 | 2,882 | 4.7 | 7.9 | 0.62 | 4.00 | 51.8 | 48.1 | 84.4 | 0.90 |
| P1_wheat_first | M4_smaller | 20,899 | 2,882 | 4.7 | 7.9 | 0.62 | 4.00 | 51.8 | 48.1 | 84.4 | 0.90 |
| P2_gated_ramp | M1_never | 24,807 | 4,119 | 5.6 | 7.8 | 1.25 | 2.88 | 47.2 | 60.2 | 116.2 | 0.90 |
| **P2_gated_ramp** | **M2_always** | **27,071** | 2,501 | 4.3 | 6.6 | 1.38 | 1.62 | 84.8 | 54.9 | 100.8 | 0.93 |
| P2_gated_ramp | M3_headroom | 24,807 | 4,119 | 5.6 | 7.8 | 1.25 | 2.88 | 47.2 | 60.2 | 116.2 | 0.90 |
| P2_gated_ramp | M4_smaller | 24,618 | 3,170 | 5.1 | 7.4 | 1.25 | 2.38 | 53.2 | 61.1 | 113.2 | 0.91 |
| P3_hybrid | M1_never | 20,369 | 2,188 | 4.7 | 7.9 | 2.62 | 2.62 | 38.2 | 50.1 | 91.1 | 0.88 |
| P3_hybrid | M2_always | 23,897 | 1,526 | 4.6 | 6.9 | 2.50 | 1.12 | 66.8 | 43.8 | 81.8 | 0.86 |
| P3_hybrid | M3_headroom | 20,369 | 2,188 | 4.7 | 7.9 | 2.62 | 2.62 | 38.2 | 50.1 | 91.1 | 0.88 |
| P3_hybrid | M4_smaller | 20,129 | 2,188 | 4.7 | 7.9 | 2.62 | 2.62 | 38.2 | 50.1 | 91.1 | 0.88 |
| P4_capped_12 | M1_never | 17,864 | 3,247 | 4.3 | 7.1 | 4.00 | 2.75 | 35.2 | 48.0 | 85.1 | 0.83 |
| P4_capped_12 | M2_always | 25,268 | 915 | 5.2 | 8.0 | 1.00 | 4.50 | 66.0 | 54.6 | 104.0 | 0.88 |
| P4_capped_12 | M3_headroom | 18,115 | 4,299 | 4.3 | 7.2 | 4.12 | 4.00 | 40.5 | 44.8 | 81.4 | 0.82 |
| P4_capped_12 | M4_smaller | 19,573 | 2,572 | 4.6 | 7.1 | 3.25 | 2.00 | 38.2 | 52.4 | 95.4 | 0.87 |

### Main effects

| pacing | money (`pass`) | money (mirror) | herd_ss |
|---|---|---|---|
| **P2_gated_ramp** | **31,465** | **25,326** | 4.7 / 5.1 |
| P1_wheat_first | 27,420 | 21,499 | 4.6 / 4.8 |
| P3_hybrid | 26,433 | 21,191 | 4.8 / 4.7 |
| P4_capped_12 | 26,429 | 20,205 | 5.1 / 4.6 |

| melon | money (`pass`) | money (mirror) | melon units |
|---|---|---|---|
| **M2_always** | **30,815** | **24,644** | 71.1 / 71.4 |
| M3_headroom | 30,815 | 21,168 | 71.1 / 44.4 |
| M4_smaller | 25,285 | 21,305 | 47.8 / 45.4 |
| M1_never | 24,832 | 21,105 | 44.2 / 43.1 |

---

## Findings

### 1. Always replant a full second melon cycle. **Open Question 3 resolved: yes.**

`M2_always` **wins or ties 24/24 pairwise cells** against the three alternatives, and
wins strictly in **20/24** (the four ties are `M3 ≡ M2` against `pass`, a designed
equivalence — see Finding 2). Worth **+$5,983 (+24%)** over never replanting against
`pass`, and **+$3,539 (+17%)** under mirror contention. Melon delivered rises from ~44
units to ~71.

The second cycle is *not* dead capital: §1.7 sized the first cycle at ~90–100 units
against a ~158-unit ceiling, and the measured shortfall of the first cycle alone (44
units delivered, not 90) leaves ample room. The half-size second position (`M4_smaller`,
47.8 units) captures almost none of the gain — the choice is a full second cycle or none.

### 2. Do **not** gate the replant on market headroom — the gate fires exactly when it is wrong

`M3_headroom` is the intuitively careful rule ("only replant if the shared market still
has room"), and it is the trap. Against `pass` it is **byte-identical to `M2_always`**:
with no competing seller the headroom test never trips, so the gate is inert. Against a
mirror opponent it trips regularly — and collapses performance to `M1_never`'s level
(21,168 vs 21,105), costing **$3,476** against just replanting unconditionally.

The gate declines a replant that is still profitable. §1.7's $120 floor is far too
conservative as a *planting* trigger: melon sold below $120 is still worth much more than
an unplanted tile. **A headroom check belongs in sell sizing, where `market.py` already
does it — not in the planting decision.** This finding is only visible under self-play; a
`pass`-only experiment would have reported M3 and M2 as equivalent and left the trap in.

### 3. Pacing and melon policy interact — the pacing ranking flips

Averaged over all melon policies the pacing order is **P2 > P1 > P3 > P4**. Held at the
winning melon policy it is **P2 > P4 > P3 > P1** — P1 falls from second to last, P4 rises
from last to second, **identically in both opponents**.

Mechanism: P1 commits 26 wheat tiles, which crowds out the tiles and crew-time the second
melon cycle needs. Its wheat commitment is only rewarded in the (losing) worlds where
melon is not replanted. **A sequential experiment would have resolved pacing first, picked
P1 as runner-up, and been wrong.** This is what the full factorial bought.

### 4. Pacing barely moves the herd at all — and neither does the feed reserve

**`herd_ss` is 4.3–5.6 in every one of the 32 cells.** Asking for 20 geese, 12 geese, or
committing 18 / 22 / 26 wheat tiles all land in the same place. Peak herd never exceeds
8.4. §1.6's ~20-goose target is not reachable through `DayIntent` under v1.

The obvious suspect was `routing.py`'s wheat sell-reserve, which sizes to `(herd + 1)`
and so ratchets one animal at a time. `sim_phase4_wheat_reserve_probe.py` tested that
directly by widening the reserve in the research process only (nothing under `agent/`
modified), P2 × M2, 8 seeds:

| reserve headroom | money (`pass`) | herd_ss | money (mirror) | herd_ss |
|---|---|---|---|---|
| shipped (1 animal) | 35,552 | 4.4 | 27,071 | 4.3 |
| +1 | 34,364 | 4.7 | 26,740 | 4.9 |
| +2 | 36,773 | 5.3 | 27,475 | 5.6 |
| +4 | 30,922 | 5.6 | 22,377 | 5.2 |
| +8 | 33,464 | 5.7 | 25,898 | 5.2 |

**Null result.** Eight animals of extra reserve buys 4.4 → 5.7 geese, and money is
non-monotone and entirely inside the seed spread (sd 3,200–5,900). **Extending
`DayIntent` with a feed-reserve field is not worth doing.**

The actual mechanism, traced on P2 × M2 seed 1: wheat is *not* scarce — shed wheat sits
at 7–19 units against a 5-goose demand of 5/day, with 5–19 units gained per day. What
binds is that `feedable_herd_growth`'s threshold grows as `3 × (herd + 1)` — needing 18
shed wheat to approve the 6th goose — while standing wheat tiles are simultaneously
displaced by the (more valuable) melon replant, dropping to 1–9 tiles across days 15–22.
The herd stalls where those two curves cross, at ~5.

Crucially, the crew is **not** saturated: over the season **31.7% of unit actions are
`PASS`** and 47.7% are movement, against only ~13.6% productive work
(`WATER`/`FEED`/`CARE`/`HARVEST`/`PLANT` combined). **The ~5-goose ceiling is a policy
artifact, not an action-budget limit** — but it is not a *portfolio-targets* artifact
either, which is what this experiment was scoped to test.

### 5. Better pacing does **not** fix Phase 3's day-25+ starvation — melon does

Phase 3 left 20 of 22 residual animal losses as day-25+ starvation and hypothesised that
pacing would reduce it. It does not: `lost≥25` ranges 1.75–5.62 across pacings with no
ordering. The variable that moves it is the **melon** policy — `P2 × M2` records
**0.38** late losses against `P2 × M1`'s **5.62**. Replanting melon keeps tiles and crew
occupied on a crop that pays, instead of expanding a herd into a feed supply that thins
out after wheat's day-26 cutoff. Phase 3's hypothesis is **not supported**; the effect is
real but comes from a different lever.

---

## What this does *not* settle

- **Why the crew is 31.7% idle.** A third of all unit actions are `PASS` while assets sit
  unbuilt. That is a Layer B / Layer C question (better dispatch, or search), not a
  portfolio-targets one, and it is the most likely route to a materially higher score
  than anything measured here. Not investigated.
- **Whether ~5 geese is optimal or merely reachable.** The experiment shows §1.6's ~20 is
  unreachable through `DayIntent` and that the reserve is not the lever. It does not show
  that a 20-goose farm would be *better* if some other mechanism achieved it — §1.9's
  arithmetic says it would, and that arithmetic has now been contradicted on its largest
  line (see below), so it should not be relied on either way.
- **§1.9's season model.** Measured egg volume is **~100–126 units/season**, against
  §1.9's assumed ~900 (20 geese × ~45). The model's largest line is off by roughly 8×.
  §1.9 is flagged, not rewritten — rewriting it needs the ≥20-episode vs-`starter` run in
  Phase 4's implementation Done Means, not this pacing grid.
- **Absolute levels.** Money here ($20k–$36k) comes from a farm with **no Layer A at
  all** — these candidates are hand-written `DayIntent` sequences, not `portfolio.py`.
  The ranking is what the shared-everything-else control makes valid.
- **Sheep, cow, tomato, strawberry** were held at §1.6's committed values throughout and
  were not varied.
