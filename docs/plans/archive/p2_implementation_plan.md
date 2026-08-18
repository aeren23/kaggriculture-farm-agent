# Implementation Plan — Priority 2: Strawberry Portfolio Integration

The `priority-2-strawberry-portfolio.md` document outlines a comprehensive, highly-structured 6-week execution plan. Because the plan is modular and relies on sequential Go/No-Go decision gates, we will execute it strictly in the predefined phases (W0 through W5).

> [!IMPORTANT]
> **Defensive Execution:** Per the document's rules, W1 and W2 (Layer B throughput fixes) must prove themselves independently before W3 (Strawberry allocation) is attempted. If W1 or W2 fails the kill criteria, the Strawberry line will be halted and we will move to Priority 3.

## Open Questions
- You asked to start working immediately. Please hit **Proceed** to approve this breakdown, and I will create the `task.md` and immediately begin executing Phase W0.

## Proposed Execution Phases

### Phase W0: Pre-flight & Baseline (Mandatory)
1. **Engine Assertions:** Inject `assert hasattr(kg, "MAX_SHOP_INSTANCES")` into all simulation scripts to ensure we never accidentally run against engine 1.32.4.
2. **Harness Audit:** Evaluate if `_patch_live_shop_unlock` is still needed in 1.32.6 by running `--validate` with and without it.
3. **Re-baseline:** Run the baseline script on `master` at 8 seeds to establish the exact comparator for all W1-W5 metrics.
4. **Re-measure ANIMAL_FETCHERS:** Re-measure Priority 1's impact at 8 seeds and document the findings.

### Phase W1: Feed Top-up Market Slot (Fixes G3)
1. **Change:** Implement Candidate B: Explicit slot budget for the feed top-up order (`_wheat_topup_order`) inside `_market_orders`, ensuring seeds cannot evict it.
2. **Tests:** Add unit tests to prove a 4th `BUY_SEED` order truncates the queue safely without dropping the feed top-up order.
3. **Measurement:** Run the neutrality arm (3 crops) and stress arm (4 crops). 
4. **Gate G-1:** Proceed if neutrality holds and peak herd remains ≥ 9.5 at 4 crops.

### Phase W2: Watering Throughput (Fixes G1 & G2)
1. **W2a (Urgency Triage):** Reorder the `WATER` tier tasks to prioritize dying plants (`consecutive_unwatered >= 1`) over safe plants. Add discriminating unit tests.
2. **W2b (Water-capacity Gate):** Introduce crop-aware weighting (ongoing crops = 0.5 weight) and a same-day flow cap for new plantings to replace the rigid 4-tile stock cap.
3. **Measurement:** Run baseline and stress configs separately for W2a and W2b, then combined.
4. **Gate G-2:** Proceed to W3 only if baseline is neutral/better and stress config drops `plants_lost_unwatered` to < 10.

### Phase W3: Layer A Strawberry Allocation
*(Gated on W1 and W2 Go)*
1. **Implementation:** Add `STRAWBERRY_TILES` and `STRAWBERRY_LAST_PLANTING_DAY = 13` to constants. Add STRAWBERRY to `_crop_targets` and enforce the day-13 cutoff in `planting_cutoff_passed`.
2. **Sweep:** Evaluate targets of 0, 5, 10, 15, and 25 tiles against Mirror, Pass, and Strong Archetype opponents across 8 seeds.
3. **Gate G-3:** Proceed if mirror mean beats the W0 baseline by > 1 std dev on ≥ 6 of 8 seeds.

### Phase W4 & W5: Fertilization & Sell Discipline
*(Gated on W3 Go)*
1. **W4 (Fertilize):** Add `FERTILIZE` to the tier list for ongoing crops inside a production window. Measure against mirror.
2. **W5 (Sell Discipline):** Add a STRAWBERRY sell floor to `SELL_PRICE_FLOORS` and sweep 0, 80, 120, 160. Measure realized price vs units sold.

## Verification Plan

### Automated Tests
- Every phase requires a strict local test pass (`pytest tests -q`) before committing. The floor is 322 passing tests.
- New unit tests will be added specifically for W1 (market queue truncation) and W2a (water triage urgency).

### Simulation Measurement
- All simulation outcomes must include the health gate check (`plants_lost_unwatered`, `animals_lost_unfed == 0`, `shed_discard_events == 0`, and `turn_ms_max() < 200 ms`).
- Any >2x deviation from baselines will trigger a mandatory halt and explanation.
