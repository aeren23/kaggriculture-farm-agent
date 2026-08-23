# W-3 analysis — the melon block, and what should actually replace its marginal tiles

**Created:** 2026-08-24 · **Author:** Claude Code
**Updated:** 2026-08-24 — §5's cheap experiment, §9's real wheat trace surgery, and §10's
"sell earlier" feasibility check all ran (measured, not just designed).
**Supersedes:** `docs/plans/step4-beat-the-field.md` §4 and §W-3, wherever they conflict.
**Status: ANALYSIS + THREE MEASUREMENTS COMPLETE. NOTHING SHIPPED.** `agent_route/main.py`
on disk is unchanged — every benchmark here runs its edit only on an in-memory module copy.
This document states plainly which of its conclusions are measured and which are modelled.

> **Headline: every avenue tried for the marginal 8-tile melon block is a NO-GO, for
> three DIFFERENT reasons, not one.** (1) The melon→tomato swap loses because tomato is
> the weakest of the three land uses in both arms (§1–3). (2) A bare deletion of the
> batch's actions loses because a recorded-route agent has no reassignment logic for
> idled hand-turns — they misfire rather than sit unused (§5). (3) **The real, correctly-
> implemented wheat trace surgery — retiming the harvest so WHEAT's shorter lifespan
> doesn't decay it unharvested — was built, verified tile-by-tile to work exactly as
> intended (8/8 tiles harvest cleanly, 22 real WHEAT units), and STILL loses badly**
> (mean bank −$21,663 uncontested, −$5,927 contested; `plants_lost_unwatered` roughly
> quadrupled in both arms) — **not because wheat is worthless, but because the retimed
> harvest lands in days 9–11, exactly where the first melon batch's own day-10 harvest
> already saturates the crew** (§9). A fourth idea — planting the batch earlier instead
> of replacing it (§8) — was checked for feasibility rather than built: the crew has more
> slack in days 0–8 than assumed (15–31% idle, not the ~96% the strawberry finding
> reported for a different window), but the SPECIFIC hands that plant these 8 tiles today
> aren't hired until mid-game, so it needs new hand assignments, not a retiming edit — a
> larger lift than §9's surgery, not attempted here (§10).
>
> **The block should not be touched without deeper surgery than any of these four
> options provide.** The common thread across three real attempts: this block's tiles are
> entangled with the game's single most crew-constrained window (day 9–11, doubled by
> the first batch's own harvest) in a way that swallows whatever the replacement crop is
> worth. Any future attempt should treat crew-scheduling contention as the primary
> constraint to solve, not crop economics.

---

## 1. Two measurement corrections, both found while scoping this

Neither was a small refinement; both changed the sign or the size of W-3's case.

### 1.1 `env.steps[t]`'s observation is POST-action, not pre-action

Verified directly (seed 1, tile `(0,4)`, engine 1.32.7):

| index | tile state | that index's action |
|---|---|---|
| 248 | MELON, `yield_units 5`, `watered_today False` | `WEST` |
| 249 | MELON, `yield_units 6`, `watered_today True` | `WATER` |
| 250 | `None` | `HARVEST` |

The state at index *t* already contains the effect of the action recorded at index *t*.
**Consequence:** `docs/replay-analyze-55680246/melon_marginal.py` read the market price at
each SELL order's own index — i.e. **after** that sale had already pushed the price down.
Melon's glut curve is `sq`/3.60, the steepest in the game, so the bias is largest exactly
at the high-volume turns the "marginal melon units are worthless" conclusion rested on.
Measured size of the correction: **+4.5% on total melon gross**, and up to **+7.7%** in
the 80–100-unit band.

Nothing else in the replay analysis is affected — `extract_features.py` already compared
`steps[t-1]` against `steps[t]` for state transitions, which is correct.

### 1.2 Quoted price ≠ realized revenue, and a melon tile is not freed by its harvest

The engine walks the price down **unit by unit inside one SELL order**, so
`units × quoted_price` is an upper bound pre-sale and a lower bound post-sale — neither
is realized revenue. Every figure below instead replays each order through the engine's
own per-unit price walk (`agent/market.py::cumulative_sell_revenue`, which reproduces
`market_price()` exactly and is covered by this project's own engine-parity tests).

And the structural fact §4 of the prior plan never checked: **each of the 20 melon tiles
is replanted with WHEAT within a day of its harvest, then runs 2–5 further wheat cycles**
(seed 1: 10 tiles run `MELON→WHEAT→WHEAT→WHEAT`, 6 run four wheat cycles, 2 run five).
Pricing melon's units against tomato's units answers the wrong question. The right unit is
**value per tile-day**, because the tile — not the crop — is the scarce resource.

---

## 2. The core measurement — value per tile-day

4 seeds, engine 1.32.7, `townCenterSellInterval = 24`, shipped `agent_route/main.py`.
Two arms: `random` (sells nothing → uncontested market) and the raw public notebook
(**a clone → maximum melon collision**, and the opponent archetype live replays found in
6 of 82 games).

| land use | uncontested | contested | notes |
|---|---:|---:|---|
| **WHEAT** | **$119.8** | **$115.4** | `above_func: log` — un-crashable, so contest barely moves it |
| MELON, whole block | $132.3 | $78.8 | 20 tiles × ~10 tile-days |
| MELON, **marginal 8 tiles** (units 73–120) | $112.8 | **$11.8** | the tiles W-3 proposed to convert |
| **TOMATO** | **$31.9** | **$31.9** | uncontested in both arms — nobody in the field grows it |

Absolute figures behind the melon rows (exact, per-unit price walk, mean of 4 seeds):

| | uncontested | contested |
|---|---:|---:|
| melon total | $26,458 (120u, $220/u) | $15,765 (120u, $131/u) |
| melon first 72u (12 tiles) | $17,440 | $14,825 |
| melon **last 48u (8 tiles)** | **$9,020** | **$940** |

**The finding in one line: melon's marginal 8 tiles are worth $9,020 when uncontested and
$940 when contested — a 9.6× swing — while wheat delivers ~$115/tile-day either way.**

### Why the earlier "$58/unit vs tomato's $87/unit" comparison misled

It compared melon measured in **contested live games** (and biased ~4.5% low by §1.1)
against tomato modelled in an **uncontested** market. Both halves of that comparison
favoured tomato. Corrected and put on the same footing, tomato is the weakest of the three
options in both arms.

---

## 3. Verdict on W-3 as scoped

**NO-GO.** Converting 8 melon tiles to tomato is:

| arm | melon (as shipped) | tomato | delta |
|---|---:|---:|---:|
| contested | $940 | $3,062 | **+$2,122** |
| uncontested | $9,020 | $3,062 | **−$5,958** |

The two arms **disagree in sign** — CLAUDE.md rule 7's explicit stop condition. And the
arm where it wins is the one where a better option wins by far more.

**Wheat on those same 8 tiles**, at the measured $115.4/tile-day contested over the ~10
tile-days melon holds them: ≈ **$9,230**, against melon's $940 contested and $9,020
uncontested. That is *no worse* in the good case and roughly **+$8,300** in the bad one.

> **⚠ That $8,300 is modelled, not measured** — it applies a measured per-tile-day rate to
> tiles that rate was not measured on, which is precisely the rule-9 substitution this
> project has now made five times. **It is a hypothesis worth testing, not a result.** The
> binding uncertainty is crew throughput: 8 more wheat tiles need watering and harvest
> visits from a crew this project has repeatedly measured as saturated, and wheat's
> 4-day cycle demands *more* visits per tile-day than melon's single day-10 harvest.

---

## 4. Feasibility — why this is trace surgery either way

`agent_route/main.py` is a recorded action script (`_E279_LOW_ACTIONS` /
`_E279_HIGH_ACTIONS`, 719 steps each; the outer `agent()` swaps `_ACTIONS` to one of them
at step 168). Both experts plant **exactly 20 melon and sell exactly 120 units**, so a
change must be applied to both.

The melon block, from the raw trace and confirmed in live episodes:

| batch | tiles | `BUY_SEED` | planted | harvested | sold |
|---|---|---|---|---|---|
| first | 12 | turn 1 (`MELON 12`) | day 0 (turns 9–21) | day 10 | days 10–11, 72u |
| **second** | **8** | turns 122–152 (`2+1+1+2+1+1`) | **days 6–7** (turns 163–191) | **days 16–17** | **days 16–18, 48u** |

**The second batch is the whole of the marginal 8 tiles**, cleanly separated in time from
the first — which makes it a well-isolated surgical target.

**The crop-swap cost differs sharply between the two candidates:**

| | MELON (current) | TOMATO | WHEAT |
|---|---|---|---|
| `first_yield_day` | 10 | 8 | 2 |
| harvest visits per tile | **1** | **4** (d8,9,10,11 — `interval 1`, `max_yield 4` lifetime) | 1 per cycle |
| tile-days held | ~10 | ~12 | ~4–5 per cycle |

- **→ TOMATO** needs **3 additional timed harvest visits per tile = 24 new unit-actions**,
  each requiring a free unit at the right tile at the right turn, in a saturated schedule.
- **→ WHEAT** keeps the one-harvest-per-cycle shape, but its harvest must **move from
  day ~16 to day ~10** (planted day 6 + `max_yield_day` 4), and each tile then wants
  ~2 further cycles inside the same window. Fewer new actions than tomato, but not zero.

**Neither is a constant edit.** Both require adding and retiming unit actions inside a
recorded script — the same class of work as the LOW/HIGH rescue-hand surgery in
`step3-adopt-public-agent.md`, which took several iterations to get right.

---

## 5. The cheap experiment — RUN 2026-08-24, result: NO-GO on bare deletion

> **Status: MEASURED.** `docs/research/bench_w3_marginal_melon_deletion.py`, 8 seeds ×
> 2 seats × 2 arms = 32 episodes per variant, engine 1.32.7. **No code shipped** — the
> variant exists only as an in-memory `importlib`-loaded copy of `agent_route/main.py`;
> the file on disk was never touched (`git status` confirms zero diff from this run).

Before any surgery, one much smaller change was proposed to test most of the thesis:
**delete the second melon batch and see whether the existing `_weed_repair_action`
runtime guard backfills the tiles with wheat**, with no new action authoring at all.

**Reading the guard first, before running anything, already answered the question**:
`_weed_repair_action` (agent_route/main.py:321–361) only intercepts an intended
`PLANT`/`BUILD_PASTURE` action aimed at a tile whose *current* kind is `"WEED"` — a
tile that was planted and then died. A tile that was never planted is never `WEED`, so
deleting the PLANT action means the guard's own trigger condition can never fire for it.
Confirmed by measurement (`melon@d20` and `wheat@d20` identical to baseline within noise
in both arms) — **the tiles are simply left idle, exactly the second of §5's three
predicted outcomes.**

**But idle was not free, and the loss was not confined to the eight tiles:**

| arm | Δ mean bank | Δ worst-seed bank | Δ margin | Δ plost | Δ alost |
|---|---:|---:|---:|---:|---:|
| uncontested | **−$5,421** | **−$19,759** | −$5,396 | +14 | +8 |
| contested | +$387 | +$1,649 | −$455 | +2 | +3 |

**The arms disagree in sign on mean bank** (rule 7's stop condition, again) — but unlike
§3's tomato comparison, this is not ambiguous: `plost` (plants lost unwatered) and `alost`
(animals lost unfed) — the hard-gate health metrics — **got worse in both arms**, and the
uncontested worst-seed bank fell by nearly $20k, an order of magnitude more than the
~$9,020 the marginal melon block is worth on its own (§2). **A deletion this simple has
ripple effects beyond the deleted tiles.**

**The mechanism, read from the numbers, not yet traced turn-by-turn:** `agent_route/
main.py` is a *recorded* route — deleting a unit's scheduled `PLANT` does not free that
unit for other work; the trace has no reassignment logic for turns it never anticipated
being idle. A hand that would have spent the day-6–18 window planting, watering, and
harvesting melon instead does nothing (`PASS`/no-op `WATER` on an empty tile) for that
whole window, and some interaction with the guard layer (`_weed_repair_action`'s active-
transaction tracking, or `_orphan_guard`'s reassignment logic — not yet isolated) appears
to destabilize scheduling elsewhere, showing up as *more* plants and animals lost than
baseline, not fewer.

**Conclusion for §6 and beyond:** a bare deletion is a **NO-GO** — it is worse than doing
nothing, not merely neutral. This does not revive tomato or validate wheat; it forecloses
the *cheapest* path only. **Any real change to this block now requires the trace surgery
§4 already scoped** (retimed PLANT/HARVEST actions, not a deletion), specifically because
a plain removal demonstrably does not leave the freed hand-turns unused — it lets them
actively misfire. §6's test design should treat "no regression in plost/alost vs.
baseline" as a gate on the *replacement* variant too, not just on the deletion.

---

## 6. Test design (whichever variant is chosen)

Reuse `docs/research/bench_strategy_1327.py`'s variant mechanism — module-global overrides
appended to a copy of the shipped file, so the shipped file is never edited during
measurement.

**Arms (rule 7 — at least two, and here they are known to disagree in sign, so both are
mandatory):**
- **clone** (the raw notebook) — the contested-melon case, where the thesis wins
- **`random`** or a ladder opponent — the uncontested case, where it can lose
- plus the standing ladder set for regression

**Cells:** `melon ∈ {20 (control), 12}` × `replacement ∈ {none, wheat, tomato}`.
Tomato is included **only** to confirm §3's NO-GO on a real run rather than on the
per-tile-day model alone — not because it is expected to win.

**Telemetry gates (S-1b's lesson: seeds were bought and never planted for an entire
investigation, and nobody noticed).** Every cell must report and be checked:
- `peak_melon_tiles` — must actually fall to 12, or the cell measured nothing
- `peak_wheat_tiles` / `peak_tomato_tiles` — must actually rise
- units sold per product, and revenue per product via the per-unit price walk
- `plants_lost_unwatered` / `animals_lost_unfed` — the crew-saturation failure mode
- worst-seed bank and bank sd, not just the mean

**GO bar:**
- both arms agree in sign, and neither loses;
- worst-seed bank ≥ control's;
- no new health collapse (`plost` max not worse than control's);
- head-to-head win rate against the standing 6-opponent set not below the current
  **94–2 / 97.9%**.

---

## 7. What NOT to do

| temptation | why not |
|---|---|
| Convert melon → tomato because the field leaves tomato unplanted | Measured: **$31.9/tile-day**, the worst of the three. The field leaves it unplanted because it is weak, not because it is overlooked. |
| Reuse the "$58/unit marginal melon vs $87/unit tomato" comparison | Both halves were biased toward tomato (§1.1, §2). Superseded. |
| Trust §3's +$8,300 wheat figure as a result | It is a per-tile-day rate applied to tiles it was not measured on — rule 9's exact shape. Still untested. |
| **Delete the second batch's actions and stop there** | **Measured 2026-08-24, §5: NO-GO.** No wheat backfill (predictable from `_weed_repair_action`'s own trigger condition), tiles left idle, AND `plost`/`alost` rose in both arms — the freed hand-turns misfire rather than sit unused. Worse than doing nothing. |
| Skip the retimed-action trace surgery because the deletion "mostly tests the thesis" | It doesn't — §5 showed a bare deletion has its own negative failure mode unrelated to the tiles' value. §4's real surgery is the only path left. |
| Trim melon's **first** batch (12 tiles, days 0–10) | Those units are worth **$14,825 even contested** — they sell on day 10, before the opponent's melon reaches market. The value is concentrated there and must not be disturbed. |

---

## 8. Standing note on the real melon problem

Melon revenue falls **$26,458 → $15,765 (−40%)** purely from opponent contest, with our
own behaviour byte-identical. The second batch absorbs almost all of that loss
($9,020 → $940) because it sells on **days 16–18**, five to seven days after the opponent's
melon has flooded the market — while the first batch sells on day 10 and keeps most of its
value.

**Trimming the block treats the symptom.** The mechanism is that we sell 40% of our melon
a week too late. Whether that batch can instead be *planted and sold earlier* — rather than
replaced — is a distinct question this analysis did not test, and is likely cheaper than
either swap. Recorded here so it is not lost.

**§5's result reinforces this note rather than replacing it.** A bare deletion cannot
plant anything earlier either — it has no mechanism to move a harvest date, only to
remove an action. Retiming (§4's real surgery, or this standing note's earlier-sale idea)
is now the only avenue left; both require actually authoring new trace actions.

**Both retiming avenues have now been tried. Both are NO-GO.** §9 (the real wheat trace
surgery) and §10 (the earlier-sale feasibility check) below.

---

## 9. The real wheat trace surgery — RUN 2026-08-24, result: NO-GO

> **Status: MEASURED.** `docs/research/bench_w3_wheat_swap.py`, 8 seeds × 2 seats ×
> 2 arms = 32 episodes per variant, engine 1.32.7. No code shipped (in-memory
> `importlib` copy only).

This retimes the harvest instead of leaving it where MELON needed it — the actual "§4
trace surgery," not a shortcut.

**Engine mechanic found while building this, previously undocumented anywhere in this
project:** `_decay_plants`/`max_lifespan_step` (`(planted_day + max_yield_day + 1) × 24`).
Past this step, an unharvested plant loses 1 `yield_units` every 2 steps until it hits
zero and becomes `WEED` — independent of watering. MELON's `max_yield_day=12` gives ~9
days of margin past its `first_yield_day`, so the original melon-tuned harvest (day
16–17) never collides with it. **WHEAT's `max_yield_day=4` puts its lifespan cap around
day 11–12 — before the unmoved melon-tuned harvest turn.** A first attempt that swapped
only the crop identity (`BUY_SEED`/`PLANT` MELON→WHEAT, touching nothing else) let all 8
tiles decay to WEED unharvested, verified directly by tracing tile state: yield climbed
to 2–4, then fell back to 0 and converted to WEED, never harvested. Zero yield for the
cost of 8 (cheaper, $10 vs $80) wheat seeds.

**Second mechanic found in the same pass:** `WATER`'s yield-growth effect on a one-time
crop only applies when `window_start ≤ age_days ≤ max_yield_day`,
`window_start = (max_yield_day + 1) // 2` — for WHEAT, age-days 2–4 only. Watering
outside that window keeps the plant alive but adds no yield. Unfertilized ceiling is
`1 (planting) + 3 (one bonus/day, 3 in-window days) = 4` units, not the `max_yield=6` cap.

**The corrected surgery**: for each of the 8 tiles, the LAST already-scripted `WATER`
visit strictly before that tile's `max_lifespan_step` is converted to `HARVEST` — chosen
because a scripted WATER there already proves the unit is standing on the tile that turn,
so no new position has to be trusted. Verified directly: all 8 tiles now harvest cleanly
(`WHEAT(N) → None`, never WEED), yielding 2–4 units each (22 units total across 8 tiles
in the traced seed) — a real, non-zero result this time.

**One methodological finding along the way, independent of this experiment's outcome:
the engine's `seed` configuration is NOT reproducible.** The same seed, run three times
in three separate fresh processes, produced three different games (different expert
selection, different final money). This does not appear to have invalidated this
project's large-sample (8–12 seed) benchmarks — those aggregate win rates and mean
margins, which stay meaningful under per-episode noise regardless of its source — but it
does mean no procedure in this codebase should assume a specific seed reproduces a
specific game exactly. The (turn, actor) targets below were derived from directly traced
simulated positions per expert branch (LOW, HIGH), not from "the same seed" reproducing
across scripts.

**But it loses money — badly, and not for the reason the block itself is weak:**

| arm | Δ mean bank | Δ worst-seed bank | Δ margin | Δ plost | Δ alost |
|---|---:|---:|---:|---:|---:|
| uncontested | **−$21,663** | **−$34,245** | −$21,645 | +141 | +24 |
| contested | **−$5,927** | **−$12,419** | −$15,538 | +145 | +30 |

`plost` roughly quadrupled in both arms (44→185, 48→193) — far larger than anything the
8 target tiles alone could cause (they all harvest cleanly; none of them is among the
tiles that die). Tracing WEED events across the *whole board*, not just the 8 target
tiles, found a cluster of unrelated tiles dying in the same turns as the retimed
harvests (turn 264 for the first 2 tiles' `max_lifespan_step`, turn 288 for the other 6),
absent from the baseline's own WEED-event trace at the same seed. **The retimed harvests
land in days 9–11 — exactly the window the first melon batch's own day-10 harvest (12
tiles) already occupies**, roughly doubling the crew's simultaneous workload in the
single busiest stretch of the game (this project has already established this crew runs
close to saturated during early-game planting — the strawberry-portfolio finding,
`docs/research/simulation-results-strawberry-portfolio.md`). The extra `HARVEST` calls,
plus the burst of new `SELL WHEAT`/shed-overflow liquidation they trigger, appear to pull
hands away from unrelated tiles' watering at the exact moment they can least afford it.
**Not yet isolated to a single guard function** (`_weed_repair_action`'s active-
transaction bookkeeping and the shed-overflow seller at `agent_route/main.py`
~line 895–939 are both plausible contributors) — this is a scheduling-contention
diagnosis from the evidence pattern, not a traced root cause at the code-line level.

**Verdict: NO-GO, and for a different, more specific reason than §3's tomato NO-GO.** The
wheat itself works — 8 tiles, 22 units, cleanly harvested, no decay. But retiming a
harvest into an already-saturated day costs far more elsewhere on the board than the
wheat is worth. **The real constraint is not "melon vs. wheat," it is "day 9–11 crew
capacity vs. any additional harvest event landing there."**

---

## 10. The "sell earlier" idea (§8) — feasibility checked, NOT implemented: structurally harder than it looked

`_E279_LOW_ACTIONS`'s hire schedule shows the crew is not literally saturated during days
0–8 the way CLAUDE.md's oft-cited "96.4%" figure suggests for the strawberry finding — a
direct count of `PASS` actions per hand across turns 0–215 (day 0–8) found real slack:
15–31% idle turns per hand (`farmer` 18.5%, hand 2/3 ~25%, hand 4 31.3%). **The window
itself is not the obstacle §9's crew-contention finding might suggest it would be.**

**The actual obstacle is structural, not a capacity question:** the 8 marginal tiles are
planted (in the current trace) by hands 3, 5, 7, 1, and the farmer — and hands 5 and 7 are
not hired until roughly turn 172 (mid-game), well after the day-0-8 window this idea would
need to plant into. **The same hands that plant these 8 tiles today cannot plant them
earlier — they do not exist yet as hired units at that point in the game.** Moving the
planting earlier is therefore not a retiming edit (as WHEAT's harvest-swap was); it needs
either newly-authored early-game hand assignments (competing with the first batch's own
12 tiles for the same, only-modestly-slack day-0-8 window) or a different crew-allocation
redesign entirely — a materially larger lift than §9's surgery, which only had to move
one already-scripted action per tile.

**Not run.** Given §9's actual measured result (real trace surgery, correctly implemented,
still a clear NO-GO from schedule contention) and this idea's larger structural cost,
building and measuring it was not undertaken in this pass. If revisited, the crew-slack
numbers above suggest it is not obviously doomed the way a naive reading of "96.4%
utilised" would imply — but proving that needs the same class of surgical effort §9 just
spent, on a harder target.

---

## Appendix — scripts

| what | where |
|---|---|
| melon tile lifecycles, seed/sell schedule | `docs/research/trace_w3_melon_lifecycle.py` |
| the POST-action index correction + tile-season chains | `docs/research/trace_w3_economics.py` |
| exact revenue by money delta, contested vs uncontested | `docs/research/trace_w3_tile_value.py` |
| §5's deletion experiment (RUN, result: NO-GO) | `docs/research/bench_w3_marginal_melon_deletion.py` |
| §9's wheat-swap trace surgery (RUN, result: NO-GO) | `docs/research/bench_w3_wheat_swap.py` |
| variant benchmark to reuse for §6 | `docs/research/bench_strategy_1327.py` |
