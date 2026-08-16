# Engine Version Migration: 1.32.4 → 1.32.6

**Date:** 2026-08-15 · **Method:** full `kaggriculture.py` diff, function by function ·
**Confirmed live version:** 1.32.6 (from replay `module_version` fields across 40
episodes of submission `55469512`) · **PyPI latest at time of migration:** 1.32.7 —
the live version and PyPI latest **differ**; this project targets the confirmed live
version, not the latest release.

> **Purpose.** This document is the permanent record of every behavioural divergence
> between the version this project developed against (1.32.4) and the version the live
> competition runs (1.32.6). It exists because version drift is a standing risk (the
> first two divergences cost real money on the ladder before being discovered), and
> future migrations should follow the same systematic process — full source diff,
> function-by-function classification, impact assessment on prior decisions — rather than
> reactive spot-fixes.

---

## 0. Summary

The full diff is **57 additions, 47 deletions** across 5 change regions. Four are
**consequential** (change game behaviour); none is purely cosmetic. Every change was
already *partially* documented in `CLAUDE.md` and `docs/state.md` from the prior
session's reactive discovery, but this is the first *systematic* pass confirming no
further divergences exist.

| # | change | classification | prior decisions affected |
|---|---|---|---|
| 1 | `TOWN_CENTER_DEMAND_SCHEDULE` **deleted**; town centre consumes flat **1** per product per interval | **CONSEQUENTIAL** | melon absorption, §1.7 sizing, §6.8 |
| 2 | `townCenterSellInterval` default **12 → 24** | **CONSEQUENTIAL** | all prior local simulations that didn't set it |
| 3 | Shop unlock **with replacement** (new `MAX_SHOP_INSTANCES = 8`) | **CONSEQUENTIAL** | shop-served goods' absorption variance, strawberry analysis |
| 4 | `PLACE` resolves **before** `LOCKED` guard (shed access from locked tiles) | **CONSEQUENTIAL** | animal placement from locked shed-adjacent tiles |
| 5 | `PLACE` and `PICKUP`/`DROP` code reordering (structural consequence of #4) | **structural** (enables #4) | — |

**No additional divergences were found beyond the four already known.** The diff is
complete and there are no hidden changes in `CROPS`, `ANIMALS`, `SHOPS`,
`MARKET_PARAMS`, price functions, yield formulas, action legality beyond PLACE/LOCKED,
or any other game-economic constant. This is the key finding of the systematic pass:
the scope of re-validation is exactly the four items above, not larger.

---

## 1. Change-by-change analysis

### Change 1 (CONSEQUENTIAL): `TOWN_CENTER_DEMAND_SCHEDULE` deleted — flat consumption

**1.32.4 (lines 103–104):**
```python
# Town center demand schedule: (day_threshold, multiplier), highest threshold first.
TOWN_CENTER_DEMAND_SCHEDULE = [(20, 4), (10, 2), (0, 1)]
```

**1.32.6 (lines 103–105):**
```python
# Maximum number of shop instances the town will ever unlock. Shops are drawn
# with replacement, so this caps total count, not variety.
MAX_SHOP_INSTANCES = 8
```

**In `_town_consume` (1.32.4 line ~721 → 1.32.6 line ~732):**
```diff
-    center_mult = next(m for threshold, m in TOWN_CENTER_DEMAND_SCHEDULE if day >= threshold)
     for item in TOWN_CENTER_PRODUCTS:
-        market["inventory"][item] -= center_mult
+        market["inventory"][item] -= 1
```

**Effect:** The town centre now drains **1 unit per product per `townCenterSellInterval`
turns** for the entire season, instead of escalating 1 → 2 (day 10) → 4 (day 20).

**Impact on this project:**
- **Melon absorption is ~30 units/season, not ~70.** Melon's only sink is the town
  centre. At `townCenterSellInterval = 24` (1 drain event/day), the live absorption is
  `1/day × 30 days ≈ 30 units`. The old schedule would have given
  `(10×1 + 10×2 + 10×4) = 70 units`. **§1.7's 15-tile melon position yields ~69 units
  into a ~30-unit market** — oversized by 2.3×.
- **§6.8's documented absorption figures are overstated.** The "~70 units" figure in
  `agent-design.md` §6.8 must be corrected to ~30.
- **Other town-centre-only goods are affected identically.** But melon is the only
  product whose *sole* sink is the town centre (all others also appear in shops), so
  melon is the only product where this change dominates the absorption calculation.
- **`agent/constants.py` line 77 and `agent/market.py` line 116 both reference the
  deleted constant** — these must be updated. `tests/test_constants.py` line 118 will
  fail because `TOWN_CENTER_DEMAND_SCHEDULE` no longer exists in the engine.

**Prior decisions invalidated:**
- §1.7 melon tile count (15 tiles → needs re-derivation against ~30 units)
- §6.8 absorption figures
- `agent/market.py`'s `reconstruct_opponent_volume` town-centre drain calculation

### Change 2 (CONSEQUENTIAL): `townCenterSellInterval` default 12 → 24

**1.32.4 line ~711:**
```python
center_interval = max(1, int(get(cfg, "townCenterSellInterval", 12)))
```

**1.32.6 line ~721:**
```python
center_interval = max(1, int(get(cfg, "townCenterSellInterval", 24)))
```

**Effect:** 1.32.6's default already equals the live competition value. The standing
"local defaults to 12" caveat that this project has carried since §6.8 is
**1.32.4-specific** — with 1.32.6 installed, local simulation will use the correct
interval by default without any harness patching.

**Impact on this project:**
- **Eliminates the standing configuration hazard.** Every research script and test that
  forgot to set `townCenterSellInterval: 24` was running the wrong game under 1.32.4.
  Under 1.32.6, the default is correct.
- **No prior decision is invalidated** — the project already knew the live value was 24
  and patched it manually in all recent experiments.

### Change 3 (CONSEQUENTIAL): Shop unlock with replacement

**1.32.4 (in `_end_of_day`, line ~865):**
```python
remaining = [s for s in SHOPS if s not in town["unlocked_shops"]]
if remaining:
    choice = rng.choice(sorted(remaining))
    town["unlocked_shops"].append(choice)
```

**1.32.6 (in `_end_of_day`, line ~874):**
```python
# Drawn with replacement: the same shop can unlock repeatedly, and each
# copy consumes independently. Variety is not guaranteed; only the total
# instance count is capped.
if len(town["unlocked_shops"]) < MAX_SHOP_INSTANCES:
    town["unlocked_shops"].append(rng.choice(sorted(SHOPS)))
```

**Effect:** Under 1.32.4, each of the 8 shop types unlocked at most once, giving
exactly 8 distinct shops in every episode. Under 1.32.6, shops are drawn with
replacement up to a cap of 8 total instances — the same shop can appear multiple times,
and variety is stochastic. Statistically confirmed across 40 replays: mean distinct
shops **5.225** (against the with-replacement prediction of 5.251); without-replacement
predicts 8 distinct in 100% of episodes and we observe **0/40**.

**Impact on this project:**
- **Shop-served goods have variable absorption.** Strawberry (in 4 of 8 shop types) now
  has **2–6 consuming instances (mean ~4.5)** per episode instead of a deterministic 4.
  This introduces variance that 1.32.4 could not simulate.
- **Local simulation under 1.32.6 now correctly models this.** No further patching is
  needed — the installed engine implements the live behaviour.
- **Only melon (no shop demand) and fertilizer (no sink) are immune.**

**Prior decisions affected:**
- The strawberry absorption analysis (which documented the variance but couldn't
  simulate it locally) is now testable.
- `agent/constants.py` should carry `MAX_SHOP_INSTANCES = 8`.

### Change 4 (CONSEQUENTIAL): `PLACE` resolves before `LOCKED` guard

**1.32.4 (in `_apply_unit_action`, line ~324):**
```python
tile = farm["tiles"][fy][fx]
if tile == "LOCKED":
    return

if op == "DROP":
    # ... shed operations ...
```

**1.32.6 (in `_apply_unit_action`, line ~325):**
```python
tile = farm["tiles"][fy][fx]

# Shed operations resolve before the LOCKED guard. They use the tile only as
# a standing position -- the shed itself is always owned -- and three of the
# four shed-access tiles start LOCKED, so guarding them first would make the
# shed unreachable from those tiles.
if op == "DROP":
    # ... shed operations ...
    return

if op == "PLACE":
    # ... animal placement + shed drop, with return ...
    return

# Everything below mutates the tile the unit stands on, so it requires that
# tile to be owned.
if tile == "LOCKED":
    return
```

**Effect:** `DROP`, `PICKUP`, and `PLACE` operations now work from locked shed-adjacent
tiles. In 1.32.4, all three were blocked by the `LOCKED` guard that fires before
checking the operation type. Since three of the four shed-access tiles start locked (the
player begins with only quadrant 0), this means hands spawning on those tiles can now
interact with the shed immediately.

**Impact on this project:**
- **Minor for the shipped agent.** `_LAND_TARGET_QUADRANTS = 2` means quadrant 1 is
  unlocked early (day 0), giving access to all four shed-adjacent tiles from both
  quadrants. The practical effect is on the very early game (before the second quadrant
  is bought) and on any agent configuration that delays land purchase.
- **Relevant for the competitor-strategy-analysis finding** that the top band defers
  first land to day 7 — under 1.32.6, that deferral costs less because hands can still
  use the shed from locked tiles.

**Prior decisions affected:**
- `agent/actions.py` guard logic — if any guard rejects PLACE/DROP/PICKUP on a LOCKED
  tile, that guard is now wrong for the live game. (The existing guard-table addendum
  already documents the LOCKED-tile behaviour from 1.32.4; it should be re-reviewed.)

### Change 5 (structural): `PLACE` code relocation

The `PLACE` operation's code block was **moved** from its 1.32.4 position (after
`BUILD_PASTURE`, behind the `LOCKED` guard) to a new position before the `LOCKED` guard
(between `PICKUP` and the `LOCKED` check). The code itself is byte-identical — same
animal-placement logic, same shed-drop logic — just relocated to execute before the
tile-ownership check.

**Classification:** This is the structural mechanism enabling Change 4, not an
independent semantic change.

---

## 2. What did NOT change

The following were explicitly verified as identical between 1.32.4 and 1.32.6:

- **`CROPS`** — all 6 crops: seed costs, yield rates, `first_yield_day`, `max_yield`,
  `ongoing` flag, `max_lifespan`, `consecutive_unwatered` death threshold.
- **`ANIMALS`** — all 3 animals: costs, harvest intervals, `max_held`, structures,
  `CARE` multipliers, `consecutive_unfed` escape threshold.
- **`MARKET_PARAMS`** — all 9 products: `I0`, `above_func`/`above_target`,
  `below_func`/`below_target`, `maxPrice`.
- **`SHOPS`** — all 8 shop types and their product lists.
- **`PRODUCTS`** — order and membership.
- **`LAND_PRICES`**, **`LAND_ORDER`** — unchanged.
- **`FARM_HAND_COST_MULT`** — unchanged.
- **Price function** (`market_price`, `_refresh_prices`) — unchanged.
- **Yield formulas** (`_daily_refresh_plants`, `_daily_refresh_animals`) — unchanged.
- **All other action handlers** (`WATER`, `HARVEST`, `FEED`, `CARE`,
  `COLLECT_FERTILIZER`, `DIG`, `PLANT`, `SELL`, `BUY_SEED`, `BUY_PRODUCT`,
  `BUY_ANIMAL`, `BUILD_COOP`, `BUILD_PASTURE`, `HIRE`) — unchanged.
- **`interpreter()`** — unchanged.
- **`_end_of_day`** — unchanged except the shop-unlock block (Change 3).

---

## 3. Code changes required in this project

| file | change needed | reason |
|---|---|---|
| `agent/constants.py` | Remove `TOWN_CENTER_DEMAND_SCHEDULE`; add `MAX_SHOP_INSTANCES = 8` | Engine removed the constant; added a new one |
| `agent/market.py` line 116 | Remove the `TOWN_CENTER_DEMAND_SCHEDULE` multiplier lookup; use flat `1` | Town centre drain is now flat |
| `tests/test_constants.py` | Update the `TOWN_CENTER_DEMAND_SCHEDULE` assertion; add `MAX_SHOP_INSTANCES` test | Constant removed/added in engine |
| `tests/test_market.py` line 118 | Remove `TOWN_CENTER_DEMAND_SCHEDULE` import from engine | No longer exists |
| `agent/actions.py` | Re-review LOCKED-tile guards for PLACE/DROP/PICKUP | These now work on locked tiles live |

> [!IMPORTANT]
> **These code changes are explicitly OUT OF SCOPE for this task** (per the task
> description: "No `agent/`/`main.py`/`tests/` changes beyond what Part 3 explicitly
> scopes as a documented follow-up"). They are scoped and documented here as a
> follow-up. The tests will fail until they are applied.

---

## 4. Goods affected by the divergences

### Melon (town-centre-only sink)
- **Change 1** reduces season absorption from ~70 to ~30 units.
- **Change 2** is now a non-issue (default is correct).
- **§1.7's 15-tile position overshoots by ~2.3× and must be re-derived** (Part 3).

### Wool (shop + town centre)
- **Change 3** introduces absorption variance from the with-replacement shop unlock.
  Wool is in 1 shop (`YARN_SHOP`), so it has **1–3 shop instances** (mean ~1.5) instead
  of a fixed 1. This *increases* expected demand slightly.
- **Change 1** reduces the town-centre component but this is minor relative to shop
  demand.
- **Net effect: small. The wool decision (1–2 sheep) is not invalidated.**

### Strawberry (shop-dominated)
- **Change 3** is the primary effect. Strawberry appears in 4 shop types, giving
  **~2–6 consuming instances** vs a fixed 4. This was already documented and correctly
  analyzed in `competitor-strategy-analysis.md`.
- **Change 1** is negligible — strawberry's absorption is overwhelmingly from shops.
- **Net: the strawberry gap finding is strengthened, not weakened**, because the variance
  means 1.32.4 couldn't even simulate the downside case.

### Milk (shop + town centre)
- **Change 3**: milk is in 2 shops (`DAIRY_SHOP`, `SMOOTHIE_SHOP`), giving **~2–4 shop
  instances** vs a fixed 2. Slightly more absorption on average.
- **Change 1**: minor reduction in town-centre component.
- **Net: small. The cow decision is not invalidated.**

### All other products
- **Wheat, egg**: un-crashable (`above_func: log`). Changes are immaterial.
- **Carrot, tomato**: affected by shop variance but not by a magnitude that changes
  any decision this project has made.
- **Fertilizer**: no shop demand, no town-centre demand. **Completely immune** to all
  four changes.

---

## 5. Standing risk: future version drift

The live competition is on **1.32.6** while PyPI's latest is **1.32.7**. This project
has now pinned `pyproject.toml` to `==1.32.6`. If the competition updates to 1.32.7 (or
any future version), the process documented here should be repeated:

1. Pull `module_version` from fresh replays to confirm the live version.
2. Archive the current engine source.
3. Upgrade to the confirmed live version.
4. Full source diff, function by function.
5. Classify, assess impact, update.

The `module_version` field in replays is the authoritative source for the live version,
not PyPI.

---

## 6. Reproduction

| artifact | path |
|---|---|
| Archived 1.32.4 engine | `docs/research/kaggriculture_1_32_4.py.bak` |
| Installed 1.32.6 engine | `.venv/Lib/site-packages/kaggle_environments/envs/kaggriculture/kaggriculture.py` |
| Diff script | (inline `difflib.unified_diff` — 57 additions, 47 deletions) |
| Replay version evidence | All 40 episodes in `replays/submission-55469512/replays_raw/` report `module_version: 1.32.6` |
