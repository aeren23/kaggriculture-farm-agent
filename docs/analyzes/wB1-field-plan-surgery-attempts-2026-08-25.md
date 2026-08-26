# W-B.1 — two independent surgery attempts, both NO-GO, same confirmed root cause

**Created:** 2026-08-25 · **Author:** Claude Code
**Status: NO-GO for the static-trace-edit approach on any of the 8 target tiles,
regardless of destination crop.** Not a refutation of W-B.0's economics — a demonstration
that this execution method cannot safely capture them without a materially bigger build
than scoped for W-B.1.

> ## ⚠ SUPERSEDED NUMBERS — read this first (added later the same day)
>
> **Every dollar figure below was measured on a harness that is confounded for
> tile-touching changes**, and must not be quoted. `_spawn_weeds` consumes one RNG draw
> per *empty* tile from the same stream `_end_of_day` then uses to pick the town's shop
> unlock, so changing tile occupancy silently re-rolls the entire town — worth up to
> **−$95,593** on identical sell volumes, up to 20× the effect under test. Full mechanism
> and fix: [`shop-draw-rng-confound-2026-08-25.md`](shop-draw-rng-confound-2026-08-25.md);
> corrected harness: `docs/research/bench_rng_matched.py`.
>
> **Corrected figures (RNG-matched, shop draws verified identical 12/12):**
>
> | variant | this doc says | **corrected** | sd |
> |---|---:|---:|---:|
> | melon→strawberry (vs `rancher_rita`) | −$17,822 | **−$14,907** | $5,638 |
> | melon delete only (vs `rancher_rita`) | −$17,603 | **−$8,753** | $869 |
> | melon delete only (vs **`clone`**) | not measured | **−$827** | $81 |
>
> **The NO-GO conclusions below all survive** — but they survived by luck, not by method.
> **The mechanical findings (the feed chain, `alost` 8 → 78) are confirmed clean** under
> the corrected harness. And the corrected numbers change the forward story materially:
> freeing the melon land costs only **~$827/episode** against a melon-selling opponent
> (which is what the live field is), so the land was never the expensive part — see
> [`v2-reverse-engineered-carrot-trigger-2026-08-25.md`](v2-reverse-engineered-carrot-trigger-2026-08-25.md) §5b.

---

## 1. What was built

**Reconnaissance** (`docs/research/wB1_recon/`): ran the shipped agent for real
(seed 7002 vs `rancher_rita`, `.venv`'s pinned 1.32.7 engine), tracked every board
position turn-by-turn, and confirmed `_E279_LOW_ACTIONS[i]` (table index, 0-based) plays
back literally as `env.steps[i+1]['action']` — verified byte-identical across TWO
different seeds (7000, 7002) for all 29 edit cells before trusting the mapping. Picked
the 8 LATE melon plantings (day ~7, table_index 162–190) as the conversion target — the
12 EARLY (day-0) plantings were left untouched.

**Attempt 1 — melon→strawberry** (`wB1_melon_to_strawberry.txt`): 8×
`PLANT MELON`→`PLANT STRAWBERRY`, 6 `BUY_SEED` orders relabeled MELON→STRAWBERRY
(summing to exactly 8 seeds), and the 21 now-orphaned `PLANT WHEAT` cells (STRAWBERRY is
ongoing, never frees the tile, so these would no-op forever) retargeted to `WATER`.

**Attempt 2 — wheat-replant→carrot** (`wB1_wheat_replant_to_carrot.txt`): a different
approach after a real constraint was found. `CROPS`'s `max_lifespan_step` is
`(planted_day + max_yield_day + 1) × 24` for one-time crops — for CARROT
(`max_yield_day=3`) planted day 6, that's step 240, decaying to WEED by step ~248. The
original melon-timed harvest for these tiles is at step ~393 — **145 steps (6 days)
after CARROT would already be a dead weed.** Reusing melon's own schedule for carrot was
therefore not an option without a full custom re-timed schedule (out of scope this
session). Instead left MELON fully untouched (all 20 tiles, no reduction) and retargeted
the SAME 21 wheat-second-life `PLANT WHEAT` cells to `PLANT CARROT` — wheat's own
timing (`first_yield_day=2, max_yield_day=4`) is close enough to carrot's (`2/3`) that
the existing cadence should carry over with ~1 day of margin, not a multi-day mismatch.

Both variants: verified deterministic table-index/slot mapping, registered in
`docs/research/bench_strategy_1327.py`, smoke-tested 4 seeds × 2 seats vs `rancher_rita`.

## 2. Result — both fail the same way

| variant | mean Δmargin/ep | alost (baseline 0) | plost (baseline ~1-8) |
|---|---:|---:|---:|
| melon→strawberry | **−$17,822** | **7** (LOW-branch seeds) | 2 (vs 1) |
| wheat-replant→carrot | **−$25,877** | **12** (LOW-branch seeds) | 2 (vs 1) |

Gate was ≥+$1,500/episode. Both variants lose by an order of magnitude more than that,
in every LOW-branch arm tested (HIGH-branch seed 7001 was ~neutral for strawberry,
byte-identical for carrot since that variant never touched anything HIGH's table uses).
**Different destination crop, different edit mechanism, same failure signature: money
loss driven almost entirely by animal starvation, not by the crop economics themselves.**

## 3. Root cause, confirmed (not guessed)

**Ruled out first, cleanly, before accepting a mechanism:** a "wheat top-up" variant
added +125 units across 5 existing `BUY_PRODUCT WHEAT` orders (quantity only, no new
order slots — can't hit the 10-order/turn cap this project has been burned by before).
**Zero effect** — `alost` stayed exactly 7. Direct inventory tracing during the failure
window (day 21–23) showed both `inventory["WHEAT"]` and `shed["WHEAT"]` sitting at 0
continuously while money climbed steadily (not a cash problem, not a pure supply
problem) — this ruled out "not enough wheat purchased" as the mechanism.

**Confirmed mechanism, by tracing one affected hand's actual scripted route in the
unmodified baseline:**

```
t547  hand1: PLANT WHEAT      <- one of the 8 target tiles
...
t554  farmer + hand1: PICKUP WHEAT 6   (each, from shed)
t555  hand1: FEED
t556  hand1: CARE
t557  hand1: HARVEST
t559  hand1: FEED
```

**The same hands that plant these specific wheat tiles are, a few turns later, the ones
who pick up shed wheat and feed animals with it.** The shed's own wheat buffer runs at
essentially zero margin already in the *unmodified* baseline (confirmed by direct
observation) — the script is tuned tight enough that supply and consumption are nearly
balanced turn-by-turn. Removing these tiles' contribution to that supply (whether by
planting STRAWBERRY or CARROT instead) tips an already-razor-thin buffer negative right
around day 21–23, and multiple animals miss two consecutive feedings simultaneously.
**This is not a shed-level purchase-quantity problem** (proven by the topup null result)
**— it's that the specific hands and turns we edited are load-bearing for the feed
supply chain in a way that isn't visible from the tile-economics numbers alone.**

## 4. Why this is not a refutation of W-B.0

W-B.0's marginal-pricing comparison (X=$33.70 vs Y=$57.90 vs Z=$56.19/tile-day) priced
land use as **sale revenue only**. This finding reveals wheat has a **second value
channel** — feed utility — that a revenue-only tile comparison cannot see, and that only
shows up as a consequence (dead animals, thousands of dollars of lost future
milk/wool) rather than as a line item in the $/tile-day table. **This is the same shape
of error `CLAUDE.md`'s own rule 9 already names four times** (most closely: R1's
all-or-nothing wheat comparison missing the marginal feed-economics direction) — a fifth
instance, this time caught by execution rather than by review.

## 5. What this does and doesn't close

- **Does not reopen carrot as a flat W-B.1 target** — W-E's finding stands independently
  (carrot's field behavior is bimodal/reactive, a different reason to not hardcode it).
  This section tested a *different* question (wheat-replant-slot diversification), which
  failed for a *third* reason (feed-chain coupling) on top of that.
- **Does not close strawberry's core economics** — W-B.0's marginal pricing may still be
  directionally correct; what's closed is *this specific execution*: touching these 8
  tiles' wheat-second-life via a static trace edit, without also solving the feed-chain
  dependency it turns out to carry.
- **Does close the "just swap the trace cells" approach to W-B.1 as originally scoped.**
  A safe version would need to either (a) identify and preserve/reroute the specific
  harvest→shed→pickup→feed chain each edited hand carries, or (b) pick a different,
  non-load-bearing set of tiles/hands to edit, or (c) accept a real market-order-level
  feed-supply increase sized correctly (the +125 attempt was arbitrary, not derived from
  the actual deficit — a properly *sized* topup, or one that lands *inside* the specific
  turns 550-560 rather than day 16-18, was not tried). All three are real, buildable
  follow-ups, not proof the idea is dead.

## 6. Connection to the standing architecture question (step8 §5)

This is the second consecutive instance (after W-A/S-1/S-2/S-3's step7 finding) of the
same pattern: **the recorded route is tuned tight enough that structural edits at the
trace level keep hitting invisible, load-bearing dependencies.** A live/reactive planner
would not have this problem by construction — it would replan FEED logistics around
whatever the current tile allocation is, rather than depending on a fixed sequence
staying exactly as recorded. This adds a third, independent data point (after W-A's
premise refutation and W-F's route-fragmentation finding) to the case that the
static-route architecture's remaining headroom is genuinely execution-limited, not
just under-tuned.
