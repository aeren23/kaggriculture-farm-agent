# Kaggriculture — How to Play (Reference Doc)

> Compiled reference for building/training an agent for the Kaggle "Kaggriculture" competition.
> Source: official "How to Play" page, compiled from user-provided excerpts.

---

## Overview

- Each player starts with an empty farm and a small amount of starting money.
- Each turn, players can move, buy seeds/livestock, plant, water, harvest, and sell at the market.
- The game runs for a fixed season length.
- **Win condition:** whoever has the most money in the bank at the end of the season wins. Ties are possible.

---

## Object Types

| Type | Yield Type | Seed Cost | Base Market Price | Time to First Yield | Time to Max Yield | Subsequent Yields | Max Yield | Action Cost | Max yield / tile / day |
|---|---|---|---|---|---|---|---|---|---|
| Wheat | One-time | 10 | 25 | 2 days | 4 days | none | 6 | 1 | 1.5 |
| Carrot | One-time | 20 | 35 | 2 days | 3 days | none | 4 | 1 | 1.333 |
| Tomato | Ongoing | 50 | 60 | 8 days | NA | every day | 4 | 1 | 4 |
| Strawberry | Ongoing | 100 | 120 | 10 days | NA | every other day | 4 | 1 | 2 |
| Melon | One-time | 80 | 250 | 10 days | 12 days | none | 6 | 1 | 0.5 |
| Goose/Egg | Ongoing | 300 | 50 | 4 days | NA | every day | 4 | 1 + 1 (build coop) | 2 |
| Cow/Milk | Ongoing | 400 | 160 | 8 days | NA | every two days | 6 | 1 + 1 (build pasture) | 1 |
| Sheep/Wool | Ongoing | 500 | 200 | 6 days | NA | every three days | 6 | 1 + 1 (build pasture) | 0.67 |
| Fertilizer | NA | 100 | X | X | X | X | 1 | — | — |

> **"Max Yield" means three different things depending on the row** — read it in
> context, not as one consistent rule:
> - **One-time crops (wheat, carrot, melon):** cap on the `yield_units` accumulated on
>   a single plant via watering bonuses (see Harvest Yields below). Not time-limited.
> - **Ongoing crops (tomato, strawberry):** a **lifetime cap on the number of
>   scheduled productions** the plant will ever fire, not a per-day or per-cycle rate.
>   Once that many productions have occurred, the plant stops producing and starts
>   decaying (see Harvest Yields → Ongoing crops, and Decay). It does **not** keep
>   producing "4 per day" or "2 every other day" indefinitely — the "Max yield / tile /
>   day" column is a nominal early-game rate only, not a sustained one.
> - **Animals (goose, cow, sheep):** this is `max_held` — a cap on how much unharvested
>   product (`yield_units`) can stack up on the animal before you must harvest it. It is
>   **not** a lifetime cap: a fed animal keeps producing indefinitely for the rest of the
>   season. Don't read animal rows the same way as the ongoing-crop rows above.

**Care rules:**
- All plants must be watered every day. Two successive unwatered days → turns into a weed.
- All animals must be fed every day using wheat. Two successive unfed days → animal escapes (unrecoverable).
- Wheat can also be bought at the market at the current market price.

---

## Actions

- **24 turns per day, 30 days per season → 720 total turns.**
- Each Farmer/Farm Hand can be given one action per turn. Multiple units can occupy the same tile.

### Movement
- `NORTH`, `SOUTH`, `EAST`, `WEST` — move one cell in that direction.

### Shed
- `PICKUP <item> [n]` — move up to `n` (default 1) of `<item>` from the shed into the active unit's inventory (must be orthogonally adjacent to shed). Any shed item is valid (animals, fertilizer, harvested produce, etc). Seeds live in a separate slot and are never picked up — `PLANT` consumes them directly.
- `DROP` — orthogonally adjacent to the shed, dump the active unit's entire inventory into the shed. Overflow past `shedCapacity` is discarded. No-op if not shed-adjacent.

### Plants
- `PLANT` — plant a seed purchased from the market. Seeds are automatically available to all Farmers/Farm Hands. If you try to plant more than you have seeds for in a given turn, **none** are planted (e.g. 1 melon seed but two units both issue `PLANT MELON` → neither succeeds). `PLANT` silently no-ops (turn wasted, no error) if the target tile isn't empty — this includes a tile holding a `WEED`, an existing plant, or a coop/pasture. A weed-occupied tile must be cleared with `DIG` before it can be replanted; checking `tile is None` is not sufficient to confirm a tile is plantable if a weed may have spawned there.
- `WATER` — water a plant. Only needs to be done once per day; subsequent waterings same day are a no-op. For a **one-time crop** (wheat/carrot/melon), watering only *grows* `yield_units` when `window_start ≤ age_days ≤ max_yield_day`, where `age_days = current_day − planted_day` and `window_start = (max_yield_day + 1) // 2` — watering outside that window still keeps the plant alive (resets `consecutive_unwatered`) but adds no yield. Unfertilized, the maximum reachable `yield_units` is therefore `1 (planting day) + (max_yield_day − window_start + 1) × 1`, not the crop's `max_yield` cap — e.g. wheat (`max_yield_day=4`, `window_start=2`) tops out at 4 units unfertilized, not its `max_yield=6`; fertilizer's `bonus=2` (instead of 1) closes that gap.
- `HARVEST` — gather produce. If the plant has no subsequent yields, it's removed from the map after harvest. Each harvest yields at least 1 unit, with potential bonus depending on watering/fertilizer (see Harvest Yields). Harvested items go to inventory. **A one-time crop left unharvested past its `max_lifespan_step` decays on its own**: once `step ≥ (planted_day + max_yield_day + 1) × turnsPerDay`, `yield_units` drops by 1 every 2 engine steps, independent of watering, until it hits 0 and the tile silently becomes `WEED` — never harvested. This is a hard deadline set by `max_yield_day` at planting time, not by the crop's actual growth progress: a crop with a short `max_yield_day` (wheat: 4) has far less slack than one with a long one (melon: 12), so a harvest schedule tuned for one crop can silently forfeit another's entire yield if reused without adjustment.
- `FERTILIZE` — fertilize a plant to increase potential yield. Doubles the per-day yield bonus for the next 3 days; bonus only applies on days the plant is also watered (basic needs first).

### Animals
- `PLACE <item> [n]`:
  - **Animal placement:** standing on a matching unoccupied structure (`GOOSE` → coop, `SHEEP`/`COW` → pasture) places one animal from inventory onto the tile. `n` is ignored.
  - **Shed drop:** standing orthogonally adjacent to shed moves up to `n` (default 1) of `<item>` from inventory into shed. Capped by `shedCapacity`; excess stays in inventory.
- `FEED` — feed an animal using wheat (once per day).
- `HARVEST` — collect eggs/milk/wool produced.
- `COLLECT_FERTILIZER` — collect 1 fertilizer from an animal. Each surviving animal makes 1 fertilizer available at end of each day; collecting consumes that day's stock, next becomes available after next end-of-day refresh.
- `CARE` — care for an animal (once per day, no-op if already cared for that day). See Animal Care below.

### Animal Care
`CARE` banks a yield bonus paid out on the animal's **next scheduled production**:
- At end of day: if animal was both fed **and** cared for that day → `pending_care_bonus += 1`. Unfed days do not bank a bonus (basic needs first).
- On a scheduled production day, the **base 1 unit is always produced**, whether or not
  the animal was fed that day — being fed only controls the bonus, not the base yield.
  If the animal was fed, the entire banked bonus is added on top of that base 1, and the
  bank resets to 0. If the animal was unfed, only the base 1 unit is produced, no bonus
  is added, and the bank still resets to 0.
- The one case with no production at all is when the unfed day is the animal's
  **second consecutive** unfed day: the animal escapes before production logic runs (see
  Care rules above), and the tile is no longer an animal. A single (first) unfed day on
  a production day still yields the base 1 unit; only two in a row kills it.
- `pending_care_bonus` is indirectly capped by the per-animal `max_held` cap on `yield_units`.

### Terrain
- `BUILD_COOP` — adds a coop to an unoccupied tile.
- `BUILD_PASTURE` — adds a pasture to an unoccupied tile.
- `DIG` — remove a plant from a tile (frees space, no yield), OR remove a weed (no yield), OR remove a coop/pasture.

### Other
- `PASS` — default action if there's nothing to do (optional).

---

## Market Action

Each turn, up to `maxMarketOrdersPerTurn` (default 10) market actions can be submitted; extras beyond the limit are silently dropped. This is an **ordered list**; market orders are processed in order, simultaneously across players (one order from each player per processing step, while both still have orders).

- `BUY_SEED <item> <n>` — e.g. `BUY_SEED WHEAT 1`
- `BUY_ANIMAL <item> <n>` — e.g. `BUY_ANIMAL GOOSE 1`
- `BUY_PRODUCT <item> <n>` — e.g. `BUY_PRODUCT WHEAT 1`, `BUY_PRODUCT FERTILIZER 1` (only `WHEAT` and `FERTILIZER` can be bought back from market)
- `SELL <item> <n>` — e.g. `SELL WHEAT 1`
- `HIRE` — hire a farm hand for the day. Cost increases per additional hand hired same day.
- `BUY_LAND` — unlock a new 5x5 land segment. Increasing cost: **$1k, $2k, $4k**.

---

## Watering / Animal Feed

- Plants (and animals) must be watered/fed at minimum every other day.
- Watering/feeding only needs to be done once per day; repeats are a no-op.
- 2 consecutive unwatered days → plant becomes a `WEED` at end of day.
- 2 consecutive unfed days → animal escapes (unrecoverable).
- Watering **one-time yield** plants during their yield window results in higher yield. This is **not** true for ongoing yield plants/animals.

---

## Harvest Yields

**One-time crops (wheat, carrot, melon):**
- Starting at half the plant's `max_yield_day` (Time to Max Yield), rounded up, watering during the bonus window adds **+1 unit/day** to total harvestable yield.
- Fertilized plants add **+2/day** instead.

**Ongoing crops (tomato, strawberry):**
- Scheduled production at fixed intervals. Base yield = 1 per scheduled production.
- If fertilized **and** watered that day → yield doubled to 2.
- **The plant only fires `max_yield` scheduled productions in its entire lifetime, then
  stops — this is a lifetime cap, not a sustained per-day/per-cycle rate.** Concretely,
  with `max_yield = 4` for both crops: tomato (`first_yield_day = 8`, produces every day)
  fires on days `planted_day + 8, +9, +10, +11` and then never again — 4 units total,
  not 4/day indefinitely. Strawberry (`first_yield_day = 10`, produces every other day)
  fires on days `planted_day + 10, +12, +14, +16` — 4 units total across the plant's
  life, not 2/day indefinitely. Once the 4th scheduled production fires, decay begins
  the following day (see Decay below) — the plant does not sit idle waiting to be dug up.

**Decay:**
- Once a plant hits max lifespan, total available yield reduces by 1 every other turn until it hits 0, then becomes a weed.
- One-time crops reach max lifespan **1 day after** `max_yield_day`.
- Ongoing crops start decay **1 day after** their cumulative production count reaches `max_yield` (i.e., enough scheduled productions have fired to hit the cap, regardless of whether produce was harvested).

---

## Map Features

### Farm Space
- Each player's farm is a `boardSize` × `boardSize` grid (default 10×10), divided into four 5×5 quadrants.
- Starts covering 1 quadrant (25% of squares). Additional quadrants can be bought for an increasing fee (see `BUY_LAND`) up to 100% coverage.
- Each plant/animal occupies one square.
- No specific limits per crop/animal type — free allocation.
- Weeds have a chance to spawn on empty cells and must be cleared before reuse.
- A square is one of: plant, coop/pasture, weed, or empty.

### Shed (Inventory)
- Acts as inventory for harvested-but-unsold items or unplanted seeds.
- Farmer and hired hands spawn at the shed at start of each day.
- Farmer/hands drop inventory into shed at end of day (if room).
- Limited to **100 items** (excludes seeds). Once full, further additions (via `PLACE` mid-day or end-of-day drop) are discarded — no overflow buffer.

### Farmer/Farm Hand — Hiring
- Hiring is a market order (`HIRE`). Cost increases with each additional hand hired same day. At end of day, all hands drop inventory and disappear (must be re-hired daily).
- Cost formula: `farmHandCostMult * fib(n)`, where `n` = number of hires already made today (fib sequence starts 1, 1, 2, 3, 5, 8, 13, …).
  - With default `farmHandCostMult = 1`: costs are 1, 1, 2, 3, 5, 8, 13, 21, … (resets each day).
- A hired hand appears orthogonally adjacent to the shed in a free space, following N→W→S→E preference order. If no open spaces, picks the tile with fewest occupants (ties broken by NWSE).

### Inventory
- Harvesting/picking up adds items to inventory.
- Items can be dropped in shed.
- At end of day, all inventory items are added to shed inventory if there's room; anything that doesn't fit is discarded (overflow lost).

---

## Town Buildings

- New shops unlock at regular intervals (`townShopUnlockInterval`, default every 3 days), randomly selected from shops not yet added. Once unlocked, a shop stays active for the rest of the game.
- Total demand grows monotonically as more shops unlock.
- Each unlocked shop consumes **1 of every product it demands** every `townShopSellInterval` turns (default 4 turns → 6 units/day per demanded product). **Single-product shops consume 2x.**
- The **town center** consumes 1 of every product (excluding fertilizer) every `townCenterSellInterval` turns (default 12). After day 10 → 2 of each; after day 20 → 4 of each.
  > **Live-competition note (added 2026-08-11, extension — the default above is stated correctly):** the actual Kaggriculture competition runs `townCenterSellInterval` at **24**, not the package default of 12, confirmed across three downloaded live episodes. Town-center absorption in live play is therefore **half** what the default gives. This matters most for **melon**, the only product with no shop demand and hence no other sink. See `docs/architecture/agent-design.md` §6.8.

| Shop Type | Increases Demand For |
|---|---|
| Bakery | eggs, wheat |
| Pizza Shop | milk, tomatoes, wheat |
| Brunch Spot | eggs, wheat, strawberries |
| Yarn Store | wool (2x) |
| Ice Cream Shop | strawberries, milk, wheat |
| Pet Cafe | carrots (2x) |
| Smoothie Shop | strawberries, milk |
| Farmers Market | wheat, carrots, tomatoes, strawberries |

---

## Market Mechanics

- Market has **unlimited supply** of seeds and animals at fixed prices.
- Sell prices move dynamically per resource and **persist across days**.
- Every product (and fertilizer) starts with market inventory `I0 = 10,000` units (far above realistic single-game production volume, so inventory essentially stays positive).
- Sell price = `base` at `I0`; rises as inventory falls (buying/town consumption drains supply); falls as inventory grows (players selling).

### Selling to the Market
- Players can queue any number of sell/buy orders (any quantity) in the market action list.
- Orders processed **concurrently across players, one unit at a time**. E.g., if both players issue `SELL CARROT 10`: take current carrot price → both players get that price for their first carrot → add 2 carrots to market (1 from each) → price may shift → repeat until both complete.
- If sell price has been driven to the **$1 floor**, the unit is still purchased but **not added** to market inventory (keeps floor responsive to subsequent buys).
- **No overnight latency is required to sell something you harvested today.** Per Turn
  Processing Order below, all farmer/hand actions (including `HARVEST`, `PICKUP`,
  `DROP`, and `PLACE`) resolve before that same turn's market queue is processed. So a
  unit can `HARVEST` (goes to inventory), walk to the shed and `DROP`/`PLACE` it into the
  shed, and a `SELL` order queued in the **same turn** will see it in the shed and
  succeed — you do not need to wait for the automatic end-of-day inventory→shed
  transfer before selling.

### Buying from the Market
- Only `WHEAT` and `FERTILIZER` can be bought back via `BUY_PRODUCT`.
- Two things drain market inventory: town consumption (free) and player `BUY_PRODUCT` orders.
- Buy orders follow the same one-unit-at-a-time concurrent procedure as sells.
- If a player runs out of money mid-order, the order stops.
- **Buy price** is quoted at post-buy inventory; **sell price** is quoted at pre-sell inventory → an immediate buy followed by a sell of the same item (all else unchanged) nets exactly zero.

### The Price Function

```
price(inv) = base + sign · amp · f(|inv − I0|)
  sign = +1  if inv < I0   (scarcity → price up)
  sign = −1  if inv > I0   (glut    → price down)
  amp  = target · base / f(T)        (derived; not stored)
  f    ∈ { linear, sq, sqrt, log, log10 }   (log uses ln(1+x), so f(0)=0)
```

- Floored at $1, rounded to nearest dollar.
- `T` = production capacity of a single 5x5 field over a 24-day game at optimal watering with no fertilizer (animal totals pre-discounted 30% for wheat-feed overhead).
- `target`: "moving `T` units past `I0` shifts the price by `target × base`."
- Different `f` and `target` per side (below/above equilibrium) let resources with similar production profiles behave very differently strategically:
  - Wheat: panics on scarcity, absorbs gluts.
  - Carrot: opposite of wheat.
  - Melon: barely reacts to scarcity, crashes hard on overproduction.
  - Wool: mirrors melon at smaller scale.
- Premium resources (base > $100: strawberry, melon, milk, wool) use `above_target > 1` → even modest gluts drive price straight to the $1 floor. **Bundling and timing sales matters more for these.**

| Resource | Base | I0 | T | Below func | Below target | Above func | Above target | P(I0−T) | P(I0+T) | P(I0+2T) |
|---|---|---|---|---|---|---|---|---|---|---|
| Wheat | 25 | 10,000 | 400 | sqrt | 0.80 | log | 0.20 | $45 | $20 | $19 |
| Carrot | 35 | 10,000 | 450 | log | 0.20 | sqrt | 0.70 | $42 | $10 | $1 |
| Tomato | 60 | 10,000 | 200 | linear | 0.40 | sqrt | 0.60 | $84 | $24 | $9 |
| Strawberry | 120 | 10,000 | 100 | sqrt | 0.70 | linear | 1.60 | $204 | $1 | $1 |
| Melon | 250 | 10,000 | 300 | log | 0.20 | sq | 3.60 | $300 | $1 | $1 |
| Egg | 50 | 10,000 | 332 | linear | 0.40 | log | 0.20 | $70 | $40 | $39 |
| Milk | 160 | 10,000 | 122 | sqrt | 0.60 | linear | 1.60 | $256 | $1 | $1 |
| Wool | 200 | 10,000 | 105 | log | 0.20 | sq | 3.20 | $240 | $1 | $1 |
| Fertilizer | 100 | 10,000 | 200 | linear | 0.40 | linear | 0.40 | $140 | $60 | $20 |

**Defaults location:** `MARKET_PARAMS` in `kaggriculture.py`.

**Per-resource override** (sparse — any subset of `base`, `I0`, `T`, `below_func`, `below_target`, `above_func`, `above_target`) can be supplied at episode creation via `env.configuration["marketParams"]`, without touching code:

```python
{"WOOL": {"above_target": 0.95}}
```

---

## Turn Processing Order

1. **Action validation** — verify action legality.
2. **Player actions** — record actions taken by each player (simultaneous).
3. **Market actions** — process market queue in order, by player (as described above).
4. **Town buy actions** — town center and shops reduce inventory.
5. **Update observations:**
   - **Day refresh** (if applicable) — update plant/animal condition for new day, reset fed/watered flags to `false`.
   - **Market refresh** — modify item prices based on previous turn's sells.
   - **Income update** — update player's bank based on buys/sells.
   - **Farm update** — clear harvested plants, consumed/sold inventory items, add new plants/animals to farm, etc.

---

## Win Conditions / Reward

- Whoever has the greatest number of coins at end of season wins. Ties possible.
- **Unsold items in inventory do NOT count toward the final total** — only banked money matters.

---

## Observation Format

### Top-level observation (per agent)

```json
{
  "player": "int (0 or 1)",
  "day": "int, 0-indexed in-game day",
  "hour": "int, 0-indexed turn within the day",
  "farms": ["farm, farm — public per-player state, indexed by player id (shared)"],
  "market": {
    "inventory": {"WHEAT": "int", "CARROT": "int", "...": "..."},
    "prices": {"WHEAT": "int", "CARROT": "int", "...": "..."}
  },
  "town": {
    "unlocked_shops": ["BAKERY", "..."]
  },
  "private": {
    "shed": {"WHEAT": "int", "GOOSE": "int", "FERTILIZER": "int", "...": "..."},
    "seeds": {"WHEAT": "int", "CARROT": "int", "...": "..."},
    "inventories": ["farmer_inv, hand_inv, ... — [0] is the main farmer"]
  }
}
```

> Note: `market` and `town` are shared/visible to both players. `private` is only visible to the observing player — opponent's private state (shed, seeds, inventories) is hidden.

### `farm` dict (public, visible to both players)

```json
{
  "money": "float",
  "tiles": "[[tile, ...], ...]  — tiles[y][x]",
  "farmer": "[x, y]",
  "hands": "[[x, y], ...]  — hired hands for the current day",
  "unlocked_quadrants": "[\"NW\", ...]  — subset of {NW, NE, SW, SE}",
  "hires_today": "int — used to price the next HIRE"
}
```

### `tile` types

A tile is one of:

- `None` — empty unlocked tile
- `"LOCKED"` — tile in a quadrant not yet bought
- **Plant dict:**
  ```json
  {
    "kind": "PLANT",
    "crop": "WHEAT | CARROT | TOMATO | STRAWBERRY | MELON",
    "planted_day": "int",
    "watered_today": "bool — reset to False each end-of-day",
    "consecutive_unwatered": "int — 2+ turns tile into a weed",
    "yield_units": "int — units currently harvestable",
    "max_lifespan_step": "int — step at which decay begins; -1 for ongoing crops",
    "fertilized_until_day": "int — last day fertilizer bonus applies; -1 if none"
  }
  ```
- **Weed dict:** `{"kind": "WEED"}`
- **Animal structure dict** (coop/pasture, optionally occupied):
  ```json
  {
    "kind": "COOP | PASTURE",
    "animal": "GOOSE | COW | SHEEP | None — None until PLACEd",
    "placed_day": "int",
    "yield_units": "int",
    "fed_today": "bool",
    "consecutive_unfed": "int — 2+ animal escapes",
    "cared_today": "bool",
    "fertilizer_available": "bool — set after CARE; cleared by COLLECT_FERTILIZER",
    "pending_care_bonus": "int — banked CARE bonus, applied on next yield tick"
  }
  ```

---

## Quick Start

```python
from kaggle_environments import make


def my_agent(obs):
    # Buy one wheat seed on the very first turn, then PASS forever after.
    if obs.get("step", 0) == 0:
        return {"farmer": ["PASS"], "market": [["BUY_SEED", "WHEAT", 1]]}
    return {"farmer": ["PASS"], "market": []}


env = make("kaggriculture", configuration={"episodeSteps": 200})
env.run([my_agent, "random"])
env.render(mode="ipython", width=800, height=800)
```

---

## Configuration Defaults

> Per-crop seed costs and per-product base prices are **not** configurable — documented in Object Types and Price Function tables above.

| Parameter | Default | Description |
|---|---|---|
| `episodeSteps` | 720 | Total turns in the season (24 turns × 30 days) |
| `boardSize` | 10 | Width/height (tiles) of each player's square farm. 10 = four 5x5 quadrants |
| `startingMoney` | 3000 | Coins each player starts with |
| `maxMarketOrdersPerTurn` | 10 | Max market orders processed per player per turn; extras silently dropped |
| `turnsPerDay` | 24 | Number of turns per in-game day |
| `shedCapacity` | 100 | Max non-seed items shed can hold; overflow at end-of-day drop discarded |
| `weedSpawnChance` | 0.005 | Per-tile probability of a weed spawning on an empty unlocked tile during end-of-day refresh |
| `townShopUnlockInterval` | 3 | Days between successive town shop unlocks |
| `townShopSellInterval` | 4 | Turns between consumption ticks by every unlocked town shop |
| `townCenterSellInterval` | 12 | Turns between consumption ticks by the town center. **The live competition overrides this to 24** — see the live-competition note in the Town Demand section and `agent-design.md` §6.8 |
| `seed` | null | Optional input seed for deterministic episode generation; cleared from config after read so it stays out of agent observations |

---

## Changelog

All corrections below were verified directly against the installed reference engine,
`kaggle_environments/envs/kaggriculture/kaggriculture.py`, not inferred from other docs.

- **2026-08-06** — Fixed `CARE` bonus increment: doc said `pending_care_bonus += 2`;
  engine does `+= 1`. Source: `_daily_refresh_animals`, the line
  `tile["pending_care_bonus"] = tile.get("pending_care_bonus", 0) + 1`.
- **2026-08-06** — Fixed unfed-on-production-day behavior: doc said no yield is
  produced if the animal is unfed on a scheduled production day. The engine always
  adds the base 1 unit on a production day regardless of `fed_today`; only the banked
  care bonus is forfeited when unfed. (No yield at all only happens when the animal
  escapes on its *second* consecutive unfed day, before production logic runs.)
  Source: `_daily_refresh_animals`, `base = 1` is unconditional, while
  `bonus = tile.pop("pending_care_bonus", 0) if tile["fed_today"] else 0` is the only
  fed-gated term.
- **2026-08-06** — Clarified that `max_yield` for **ongoing crops** (tomato,
  strawberry) is a **lifetime cap on the number of scheduled productions**, not a
  sustained per-day/per-cycle rate as the Object Types table's "Max yield / tile / day"
  column could be misread to imply. Added a table-wide note explaining "Max Yield" means
  three different things across one-time crops, ongoing crops, and animals — the
  animal-row values (4/6/6) are `max_held` (concurrent-holding caps), not lifetime
  production limits; animals produce indefinitely while fed. Source:
  `_daily_refresh_plants`, `if production_count > cd["max_yield"]: continue` (crops
  only); `ANIMALS` dict has no equivalent counter, and its `max_held` values match the
  table's animal-row "Max Yield" entries exactly.
- **2026-08-06** — Added a note that same-turn `HARVEST` → `DROP`/`PLACE` → `SELL` is
  valid and does not require waiting for the automatic end-of-day inventory→shed
  transfer, since unit actions resolve before market actions within a single turn.
  Source: `interpreter()`, `_apply_unit_action(...)` for all farmer/hand actions runs
  before `_process_market(state, env)` is called, both within the same turn.
- **2026-08-06** — Added a gotcha to the `PLANT` action: it silently no-ops on any
  non-empty tile, including one occupied by a `WEED`, so `tile is None` must be checked
  before planting (a weed tile must be `DIG`'d first). Source: `_apply_unit_action`,
  `PLANT` branch: `if tile is not None: return`, and a weed tile is represented as
  `{"kind": "WEED"}`, which is not `None`.
- **2026-08-24** — Added two previously-undocumented one-time-crop mechanics, found while
  building a WHEAT-for-MELON tile swap for `agent_route/main.py` (a crop swap that
  reused MELON's watering/harvest schedule silently produced zero yield until these were
  found). (1) **`max_lifespan_step` decay**: an unharvested one-time crop past
  `(planted_day + max_yield_day + 1) × turnsPerDay` loses 1 `yield_units` every 2 engine
  steps, independent of watering, until it becomes `WEED` — a hard deadline set by
  `max_yield_day` at planting time, unrelated to whether the crop is actually mature.
  Source: `_decay_plants`. (2) **The watering yield-growth window**: `WATER` only grows
  `yield_units` on a one-time crop when `window_start ≤ age_days ≤ max_yield_day`
  (`window_start = (max_yield_day + 1) // 2`); watering outside that window keeps the
  plant alive but adds nothing, so the unfertilized yield ceiling is below `max_yield` for
  crops with a short `max_yield_day`. Source: `_apply_unit_action`, `WATER` branch. Full
  investigation and the swap this was found while building:
  `docs/plans/step5-w3-melon-block-analysis.md` §9.
