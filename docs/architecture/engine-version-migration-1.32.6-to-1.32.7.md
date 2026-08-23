# Engine Version Migration: 1.32.6 → 1.32.7

**Date:** 2026-08-22 · **Method:** full `kaggriculture.py` diff, function by function ·
**Confirmed live version:** 1.32.7 (from replay `module_version` fields, 83/83 episodes
of submission `55680246`, `docs/replay-analyze-55680246/findings.md` §0.1).

> **Purpose.** Same as the prior migration doc — the permanent record of every
> behavioural divergence between the version this project developed against (1.32.6) and
> the version the live competition runs (1.32.7), reached by full source diff rather than
> reactive spot-fixes.

---

## 0. Summary

The full diff is **40 lines, market-pricing model only.** No game-mechanic change: unit
actions, death rules, yield formulas, shed/hire costs, town-consumption schedule, and
`townCenterSellInterval`'s default (24, unchanged from the 1.32.4→1.32.6 migration) are
all identical.

| # | change | classification |
|---|---|---|
| 1 | New `hinge` price shape added to `_shape` (`HINGE_GAIN = 8.0`) | **CONSEQUENTIAL** |
| 2 | `CARROT` scarcity side: `log`/0.20 → `hinge`/**1.00** (below_target ×5) | **CONSEQUENTIAL** |
| 3 | `TOMATO` scarcity side: `linear`/0.40 → `hinge`/0.40 | **CONSEQUENTIAL** |
| 4 | `EGG` scarcity side: `linear`/0.40 → `hinge`/0.40 | **CONSEQUENTIAL** |
| 5 | `_shape` signature gains a `T` parameter (only `hinge` reads it) | structural (enables 1–4) |

The glut (above-I0) side of every product, and every other `MARKET_PARAMS` field for
every other product, is byte-identical. Validated against 132 live-replay observations
across 12 episodes (`docs/replay-analyze-55680246/engine_1327_impact.py`): mean
`|observed − model|` is **0.24–0.26** under the corrected (1.32.7) model against
**2.36–6.85** under the old (1.32.6) one — the live engine is definitively 1.32.7, and
the corrected model is a faithful reproduction, not an approximation.

```python
# hinge: f(x, T) = x/T + HINGE_GAIN * max(0, x/T - 1)**2
# Calm and roughly linear up to scale T; a quadratic term takes over past it, so price
# stays flat right up until the resource is genuinely scarce and then runs away.
HINGE_GAIN = 8.0
```

---

## 1. What actually happened to prices, at the scale live games reach

| units below I0 | CARROT (1.32.6 → 1.32.7) | TOMATO | EGG |
|---:|---|---|---|
| 200 | $41 → $51 | $84 → $84 | $62 → $62 |
| 400 | $42 → $66 | $108 → $300 | $74 → $81 |
| 600 | $42 → $113 | $132 → $900 | $86 → $190 |
| 800 | $43 → $267 | $156 → $1,884 | $98 → $416 |

Live games reach exactly this range: `docs/replay-analyze-55680246/findings.md` §4
reports **83-episode mean end deficits** of TOMATO −253, CARROT −290, EGG −249 units
below I0 (nobody in the observed field grows TOMATO at all, and CARROT/EGG production is
thin), with TOMATO hitting **$721** and CARROT **$314** in observed replays.

**⚠ Rule 9 warning, already made once against this exact number and corrected:** the
deep-scarcity spot price does not transfer to a volume decision. Selling *into* a hinge
collapses it — 300 TOMATO units from the observed live deficit realize **$22,101 total
(avg $74/unit), not 300 × $900** (`docs/plans/step4-beat-the-field.md` §4). Any future
use of this table for a portfolio decision must re-derive at the actual quantity in
question, not read the spot price as a per-unit constant.

---

## 2. What this project changed to match

### `agent/constants.py`

Added `HINGE_GAIN = 8.0`; updated `MARKET_PARAMS["CARROT"|"TOMATO"|"EGG"]`'s
`below_func`/`below_target` to the values above. Extracted directly from the installed
engine (`kg.MARKET_PARAMS`), not hand-transcribed, then diffed to confirm an exact match.

### `agent/market.py`

`_shape(func, x)` → `_shape(func, x, t=None)`, with a `hinge` branch identical to the
engine's. `price()` now passes `t` through on both the below- and above-I0 paths (the
above-I0 path never uses it today, since no product's `above_func` is `hinge`, but the
signature matches the engine's own `_shape(func, x, T)` exactly rather than special-
casing).

### `tests/test_constants.py`

Added `test_hinge_gain_matches_engine` (mirrors `test_market_i0_and_price_floor_match_
engine`'s style) and registered `HINGE_GAIN` in `test_no_constants_module_value_is_
unverified`'s tracked set.

**Result:** 9 of the migration's 11 initial test failures were pure market-model
mismatches, fixed by the above. Re-run: `9 failed → 0` on that class.

---

## 3. Two real defects the migration exposed — neither is a migration bug

Both are pre-existing structural gaps in `agent/routing.py` that no seed among this
project's own 8-seed test sample had ever triggered before. The corrected CARROT price
model shifted seed 8's cash trajectory (and, downstream, exactly how much WHEAT sits in
the shed on days 27–29) enough to walk into both for the first time. **Neither is a
consequence of writing the market-model fix above** — both reproduce identically on bare
1.32.7 with the *stale* (1.32.6-shaped) `agent/constants.py`, confirming the trigger is
the real engine's price behaviour, not this project's correction of it.

### 3.1 Wheat-pickup race — a genuine silent no-op, fixed

**Symptom, traced live (`docs/research/trace_1327_seed8_animal_loss.py`):** seed 8, a
SHEEP at tile (3,3) starves at turn 696 (day 29). One hand (index 10) is assigned to
`FEED` that tile from turn 649 onward and never once succeeds — 48 turns stuck at
distance 2, submitting `PICKUP WHEAT 1` repeatedly, always ending the turn with 0 wheat.

**Root cause.** `agent/routing.py`'s `_restock_wheat_for_feeding` reads
`private["shed"].get("WHEAT", 0)` fresh each unit's decision — but multiple hands
simultaneously assigned to `FEED` (a routine state when the herd's `fed_today` flags
clear at the same day boundary) all read the **same pre-turn snapshot** and can each
decide "shed has wheat, submit `PICKUP`." The engine processes `PICKUP` **sequentially,
not atomically** (`n = min(n, available)`, confirmed by reading the installed engine's
`_apply_unit_action` directly, not assumed) — the first N requesters (by farmer-then-
hand processing order) succeed and drain the shed; every later request that turn
silently fails, indistinguishable from a legal no-op action to this project's own
`postcondition_failures`/`guard_trips` telemetry, since the *order submitted* was valid
at decision time. Confirmed directly: 6 of 719 turns in seed 8 show more simultaneous
`PICKUP WHEAT` requests than the shed can satisfy.

**Fix.** `_restock_wheat_for_feeding` now takes a `wheat_reserved: dict[str, int]`
counter, threaded through the same per-turn unit-action loop as `_plant_crop`'s existing
`plant_reserved` (an established pattern in this exact module for exactly this class of
same-turn shared-resource contention — `_plant_crop`'s own docstring documents an
identical defect for `PLANT`/seeds, found and fixed earlier in the project's history).
Each granted `PICKUP` increments the reservation; a unit sees
`shed_wheat − already_reserved_this_turn`, not the raw shed figure, so it can no longer
be told wheat exists that an earlier unit this same turn already claimed.

**Verified:** the same 719-turn seed-8 trace shows **0 races after the fix** (was 6). Does
**not** by itself fix the animal loss — see §3.2, a separate, deeper cause.

### 3.2 `_FEED_TOPUP_LAST_DAY`: 21 → 24 — the herd-survival gap the day-21 cutoff never covered

Fixing §3.1 alone reproduces seed 8's exact prior outcome (`$70,791`, 1 animal lost) —
proof the race wasn't the whole story. Tracing further: `_wheat_topup_order` (the
shipped market top-up that relaxes feed supply) stops buying entirely once
`day > _FEED_TOPUP_LAST_DAY = 21`. From day 22 onward the herd survives on grown wheat
alone; for seed 8 under 1.32.7's corrected cash trajectory, that ran dry on day 27–29.

**The day-21 cutoff's own documented reasoning was never wrong — it just answers a
narrower question than the code used it for.** Its docstring: *"feed bought after day 21
for a new animal cannot produce before day 30 and is pure cost."* That is true for a
*new* animal. It is not true for a cow or sheep already standing and still producing —
losing one on day 29 forfeits real remaining output, not a hypothetical one. One knob
governed both cases.

**Re-measured clean** (`docs/research/sweep_feed_topup_last_day.py` — monkeypatches only
the real `routing._FEED_TOPUP_LAST_DAY` constant, drives the exact unmodified
`route_turn`/`portfolio.decide` path, no wrapper duplication), 8 seeds, both arms
(CLAUDE.md rule 7):

| `last_day` | vs `pass` | mirror | seeds lost (of 8) |
|---:|---:|---:|---:|
| 21 (was shipped) | $67,714 | $49,234 | 1 (seed 8) |
| **24 — SHIPPED** | **$67,896** (+$182) | **$48,630** (−$604) | **0** |
| 26 | $67,243 (−$471) | $47,965 (−$1,270) | 0 |
| 28 | $66,387 (−$1,327) | $47,147 (−$2,087) | 0 |

**24 is the first value that clears the health gate, and both arms agree in sign versus
21.** The mirror-arm cost (−$604) is inside this exact function's own recorded noise
floor (mirror sd $3,900–$9,700 across its measurement history) while 26/28 keep costing
money past the point the health gate is already clean — the identical "diminishing past
the fix" shape that originally justified stopping at 21 in the first place, now shifted
three days later by the corrected market model.

**A pre-existing research script could not be reused for this measurement, and using it
anyway would have produced a wrong answer.** `docs/research/sim_feed_gate.py`'s
`topup_sweep()` wraps `routing._market_orders` with an *additional* `_wheat_topup_order`
call layered on top of the one already embedded in the real, shipped `_market_orders` —
almost certainly a leftover from before that function was merged into production, when
the wrapper was the only source of top-up behaviour. Running it now double-applies the
purchase for every "with top-up" candidate. Caught by a direct discrepancy check (rule
6): the sweep's own labeled-shipped baseline claimed `lost 0.1a` on 8 seeds while a
from-scratch direct trace of the identical seed showed `lost = 1` for seed 8 alone —
correct arithmetically (1/8 = 0.125 ≈ "0.1a"), but the *other* rows in that same sweep
that claimed `lost 0.0a` for `last_day=21` variants turned out to be measuring a
different (double-applied) intervention than the constant they were labeled with. The
clean re-measurement above bypasses the contaminated harness entirely.

**Both defects fixed in `agent/routing.py`, not `agent_route/`** — this is the project's
own agent, governed by CLAUDE.md rule 3 without the `agent_route/`-only scoping
exception.

---

## 4. Verification

```
./.venv/Scripts/python.exe -m pytest tests/ -q
331 passed  (was 330; +1 for the new HINGE_GAIN engine-mirror test)
```

Confirmed stable across two consecutive full runs. `agent_route/main.py` (the adopted
route-executor submission) is untouched by this migration — it carries its own,
still-1.32.6-shaped `_MARKET_PARAMS`/`_shape`, a **separate, known prerequisite** for
Strategy 2 of `docs/plans/step4-beat-the-field.md` §4 (its own market-model sync,
measured there at a modest +$20 on its own, not yet shipped).

---

## 5. What remains open

- **Timing re-baseline not re-measured to the same standard as the original figures.**
  `agent-design.md` §2.3's `0.129 ms/step` (full board) and `0.39 ms` (`deepcopy` of both
  full farms) were measured on a narrower object than `env.state` in this project's
  timing tooling today; a quick same-session check found no reusable prior script to
  reproduce the original methodology exactly, and a mismatched comparison would itself
  violate rule 6. **Not treated as blocking**, on reasoned (not measured) grounds: the
  1.32.6→1.32.7 diff touches only the market-pricing formula (§0), not `interpreter()`'s
  simulation loop, tile/unit iteration, or any other engine hot path, so step cost cannot
  plausibly have moved. Recorded as an open item, the same standing gap `CLAUDE.md`'s own
  Research Status already carries for real Kaggle-hardware `actTimeout` headroom.
- **`bench_3094_wide_h2h.py`'s 116W–4L not yet re-run under 1.32.7.** Rolls into
  `step4-beat-the-field.md`'s W-1, which already requires a full re-run of the wide
  head-to-head validation post-migration rather than duplicating the run here.
