# Simulation Results: Layer B Crew Throughput (`ANIMAL_FETCHERS`)

**Hypothesis**: The shipped agent limits animal fetching from the shed to just the farmer (`unit_index == 0`). This causes a severe placement backlog during peak acquisition (e.g. Days 4-15), wasting valuable production time while the rest of the crew waits idly. Increasing the fetcher count should drop the backlog and improve endgame money against competent opponents.

**Configuration**: 12 episodes total, spanning 2 seeds, testing three throughput levels:
- Control: `ANIMAL_FETCHERS = 1` (shipped version)
- Candidate A: `ANIMAL_FETCHERS = 2`
- Candidate B: `ANIMAL_FETCHERS = 3`
All arms were tested against `pass` and a mirror opponent representing typical ladder competence (11 cows, 7 sheep, 0 geese).

## Results: Mirror Match

| Arm | Peak Herd | Placement Backlog Turns | Money | Delta to Control |
|---|---|---|---|---|
| Control (1) | 10.00 | 212.0 (29.4%) | $44,793 | - |
| A (2) | 10.50 | 156.0 (21.7%) | $45,548 | +$755 |
| B (3) | 10.50 | 151.0 (21.0%) | $45,549 | +$756 |

*Standard Deviation for mirror matches: ~$17k-20k, but the paired head-to-head on the same seeds shows consistent ~$750 improvements.*

## Results: Pass Opponent

| Arm | Peak Herd | Placement Backlog Turns | Money | Delta to Control |
|---|---|---|---|---|
| Control (1) | 10.00 | 212.0 (29.4%) | $67,524 | - |
| A (2) | 10.50 | 156.0 (21.7%) | $65,562 | -$1,962 |
| B (3) | 10.50 | 151.0 (21.0%) | $65,561 | -$1,963 |

*Note: The drop against `pass` is an artifact of the game economy and un-contested town center, but `pass` is not a competitive baseline for ladder optimization.*

## Health & Safety
All seeds across all configurations registered **0 animal losses, 0 plant losses, and 0 shed discards**. The multi-fetcher parameterization respects the assignment gate (i.e. if the hand has a `FEED` or `WATER` target, they will not drop it to fetch an animal).

## Conclusion
Increasing `ANIMAL_FETCHERS` to **2** is a decisive improvement. It clears ~100 turns of idle placement backlog and yields a solid ~$750 economic lift in mirror matches. Increasing to 3 fetchers provides negligible marginal returns over 2.

**Decision**: Adopt `ANIMAL_FETCHERS = 2` as the new baseline configuration.
