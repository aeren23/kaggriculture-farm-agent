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

#### [MODIFY] [agent/routing.py](file:///c:/Users/alihe/OneDrive/Masa%C3%BCst%C3%BC/kaggriculture-farm-agent/agent/routing.py)
We will refactor `_market_orders` and the purchase order generating functions to properly respect a shared budget that deducts a cash reserve for tomorrow's hands.

**In `_market_orders`:**
- Compute the required cash reserve: `reserve = sum(constants.FARM_HAND_COST_MULT * _fib(i) for i in range(intent.hire_hands))`
- Create a copy of the farm state to track local budget securely across sequential calls: 
  ```python
  local_farm = farm.copy()
  local_farm["money"] = max(0, local_farm["money"] - reserve)
  ```
- Pass `local_farm` into `_land_orders`, `_animal_orders`, `_seed_orders`, and `_wheat_topup_order`.

**In `_land_orders`, `_animal_orders`, `_seed_orders`, `_wheat_topup_order`:**
- Change the `farm` parameter to `local_farm`.
- When an order is successfully generated and appended to the queue, locally deduct its exact cost from `local_farm["money"]`. For example, in `_seed_orders`:
  ```python
  guarded = actions.guarded_buy_seed(metrics, crop, target - have, local_farm["money"])
  if guarded != ["PASS"]:
      local_farm["money"] -= constants.CROPS[crop]["seed"] * int(guarded[2])
      orders.append(guarded)
  ```
- This ensures that later functions in the sequence (e.g. `_seed_orders` running after `_land_orders` and `_animal_orders`) will see the depleted budget and avoid queueing invalid orders, while strictly protecting the hand reserve.

## Verification Plan

### Automated Tests
- Run `pytest tests -q` to ensure all existing tests pass and the signature changes don't break the harness.

### Simulation Verification
- Run `docs/research/sim_strawberry_portfolio.py` using `S15 no carrot` vs `S15 no carrot`.
- Verify that `plants_lost` due to thirst drops from 19 to 0.
- Check the trace script (`check_money.py`) to confirm Player 0 maintains 11 units and a nonzero cash reserve on Days 7-15.
