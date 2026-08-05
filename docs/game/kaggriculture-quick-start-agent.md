# Kaggriculture — Quick Start Agent

> A minimal starter agent implementing a basic single-tile wheat loop. Not competitive on its own — a scaffold demonstrating the core action/observation flow.

```python
def agent(obs):
    player = obs["player"]
    me = obs["farms"][player]
    private = obs["private"]
    fx, fy = me["farmer"]
    tile = me["tiles"][fy][fx]
    market = []

    # Buy a wheat seed if we have none and have enough money
    if private["seeds"].get("WHEAT", 0) == 0 and me["money"] >= 10:
        market.append(["BUY_SEED", "WHEAT", 1])

    # Sell any wheat sitting in the shed
    wheat_in_shed = private["shed"].get("WHEAT", 0)
    if wheat_in_shed > 0:
        market.append(["SELL", "WHEAT", wheat_in_shed])

    # If standing on an empty tile, plant wheat
    if tile is None and private["seeds"].get("WHEAT", 0) > 0:
        return {"farmer": ["PLANT", "WHEAT"], "hands": [], "market": market}

    # If standing on a plant, manage watering and harvesting
    if isinstance(tile, dict) and tile.get("kind") == "PLANT":
        crop_age = obs["day"] - tile["planted_day"]
        if crop_age >= 2:  # Wheat first_yield_day = 2
            return {"farmer": ["HARVEST"], "hands": [], "market": market}
        if not tile["watered_today"]:
            return {"farmer": ["WATER"], "hands": [], "market": market}

    return {"farmer": ["PASS"], "hands": [], "market": market}
```

## What this agent does (and doesn't do)

**Covers:**
- Buys one wheat seed at a time when out of seeds and affordable.
- Sells everything sitting in the shed every turn (direct shed → money, no `PICKUP` needed — consistent with the verified `SELL` behavior).
- Plants wheat when standing on an empty tile with a seed available.
- Waters once per day when standing on its own plant.
- Harvests once `crop_age >= 2` (wheat's `first_yield_day`).

**Does NOT cover (left for the real agent to add):**
- Any movement — it only ever acts on whatever tile the farmer happens to be standing on. With no movement logic, this effectively loops forever on a single tile.
- Hiring hands, buying land, animals, fertilizer, other crops, or any market-timing/pricing strategy.
- Any opponent-awareness or shared-market reasoning.

This is intentionally the simplest possible "does something real" agent — a floor to build up from, not a competitive baseline.
