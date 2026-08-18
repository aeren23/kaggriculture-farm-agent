# Priority 2 W2b: Eliminate Thirst-Based Plant Loss

## Root Cause Analysis
The agent's heuristics currently do not properly budget for tomorrow's farm hands, leading to a catastrophic chain reaction that causes all thirst-related plant deaths:

1. **Daily Rents**: The Kaggriculture engine clears farm hands (`farm["hands"]`) at the end of each day. The agent is forced to rehire them every morning at Hour 0.
2. **Reckless Spending**: At Hour 1, the agent's `_market_orders` allows `_land_orders`, `_animal_orders`, and `_seed_orders` to spend up to `farm["money"]` entirely, down to $0.
3. **Bankruptcy**: If the agent's seed and animal targets are high enough, it exhausts its bankroll entirely. The next morning (e.g. Day 7), the agent has $0 and **cannot afford to rehire its hands**.
4. **Catastrophic Cap Drop**: The number of units drops from 11 (farmer + 10 hands) down to 1 (just the farmer). The safety cap `_can_plant` drops to `1 * 1.5 = 1.5`.
5. **Thirst Deaths**: The dozens of crops that the agent planted on previous days remain on the board. The 1 remaining unit cannot possibly water 36 crops. The `unwatered` count skyrockets, and the crops die of thirst at the end of the day.

The 1.5x `unwatered` planting cap heuristic is fundamentally sound. The deaths occur because the agent's capacity (`n_units`) vanishes *after* the crops are already in the ground.

## Proposed Changes

We must ensure the agent *always* reserves enough money to hire its desired number of hands tomorrow, preventing bankruptcy-driven capacity collapse. 

### `agent/routing.py`

#### [MODIFY] `agent/routing.py`

**1. Define Reserve Cost Formula**
- Add a helper `_cost_to_hire(n_hands: int) -> float` right after `_fib` to strictly define the cost calculation used both for actual hiring and for reserving:
  ```python
  def _cost_to_hire(n_hands: int) -> float:
      return sum(constants.FARM_HAND_COST_MULT * _fib(i) for i in range(n_hands))
  ```

**2. Implement Simple Independent Budget Cap (Option 1b)**
- In `_market_orders`, calculate the reserve for tomorrow's hands.
- Pass a `capped_farm` dictionary to ALL purchase functions (`_land_orders`, `_animal_orders`, `_seed_orders`, `_wheat_topup_order`) independently. 
- Do **not** manually deduct the costs sequentially between functions. This avoids dangerous mis-estimation of engine pricing logic (such as the rising unit price curve for animals/products) and upholds the single-responsibility principle. While it theoretically permits the queue to slightly overextend if multiple categories fire in the same hour, the engine naturally rejects overdrawn orders, and the core goal—shielding the hire reserve from being spent—is perfectly satisfied.

```python
    orders = _hire_orders(farm, hour, intent.hire_hands)
    if hour == 1:
        # Reserve money for tomorrow's hands (e.g. ~$143 for 10 hands)
        reserve = _cost_to_hire(intent.hire_hands)
        
        # Simple independent cap: pass the same restricted budget to all.
        capped_farm = farm.copy()
        capped_farm["money"] = max(0, farm["money"] - reserve)

        orders += _land_orders(capped_farm, intent)
        orders += _animal_orders(metrics, capped_farm, private, intent)
        orders += _seed_orders(metrics, capped_farm, private, intent, day)
        topup = _wheat_topup_order(metrics, capped_farm, private, market_state, intent, day)
        if topup is not None:
            orders.append(topup)
```

**Interaction with `_FEED_TOPUP_MONEY_FRACTION`:**
`_wheat_topup_order` applies its own clamp (`_FEED_TOPUP_MONEY_FRACTION = 0.25 * money`). By passing `capped_farm["money"]`, the top-up order calculates 25% of the *post-reserve* money. The two mechanisms compound safely and independently; the top-up order cannot accidentally eat into the hire reserve.

## Verification Plan

Because reserving ~$143 unconditionally every day acts as a portfolio restraint, this is a Layer B behavioral change that must be measured for financial side effects.

### Rule 7 Benchmark
We will run `sim_strawberry_portfolio.py` with 8 seeds (e.g., seeds 1-8).
- **Arms**: `pass` and `mirror`.
- **Baseline**: Current branch (without the reserve fix).
- **Test**: With the reserve fix.
- **Metrics to capture**:
  - `final money` (delta vs baseline)
  - `plants_lost_unwatered` (Target: G-2 requires < 10)
  - `animals_lost_unfed` (Target: Must remain 0; the restricted budget for `_animal_orders` risks starvation if the agent cannot buy cows/feed when needed).

### Automated Tests
- `pytest tests -q` must remain fully green (326 passing) before moving to measurement.
