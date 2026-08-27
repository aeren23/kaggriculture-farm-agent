# Two corrections: the strawberry rejection is stale, and the efficiency framing was unsound

**Created:** 2026-08-27 · **Author:** Claude Code
**Both correct standing project knowledge, and one of them retracts a number I reported
earlier the same day.**

---

## 1. The strawberry rejection rested on two mechanisms; one was fixed four days later

`simulation-results-strawberry-portfolio.md` (2026-08-15) rejected adding strawberry to
`_crop_targets` — *every* allocation lost, **−$8,158 to −$24,204**, plant losses 32–240 —
and named two causes:

- **(a) same-day watering.** A newly planted tile weeds next morning if not watered the
  same day, and the crew is ~96.4% utilised in the hours-0–9 planting window.
- **(b) the 10-slot market queue.** `_market_orders` built `land → animals → seeds →
  wheat top-up → sells` and truncated from the end, so a fourth `BUY_SEED` pushed the
  Phase 4c wheat top-up out. The herd fell **10.0 → 7.6–9.0** and animals starved.

**Mechanism (b) was fixed on 2026-08-19**, four days after that experiment, by the W2g
top-up-ordering work. `agent/routing.py::_market_orders` now builds
`HIRE → wheat top-up → land → animals → seeds → sells`, verified in code today. **The
experiment has not been re-run since.**

### Re-measured on today's code

`docs/research/strawberry_remeasure.py`, seed 7000 vs `pass`, Layer B untouched:

| ask | melon | WHEAT | CARROT | MELON | STRAW | **plost** | herd | bank |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | — | 84 | 34 | 19 | 0 | **0** | 10 | $68,880 |
| 15 | — | 72 | 23 | 13 | 5 | **0** | 10 | $55,817 |
| 25 | — | 58 | 21 | 14 | 13 | **0** | 10 | $56,906 |
| 0 | 0 | — | — | 0 | 0 | **0** | 10 | $53,492 |
| 15 | 0 | 66 | 22 | 0 | **15** | **0** | 11 | $52,433 |
| 25 | 0 | 73 | 26 | 0 | 16 | **0** | 13 | $27,684 |

**Both stated mechanisms are gone.** `plost = 0` everywhere — nothing weeds, so (a) is
not firing at these allocations. The herd holds at 10–13 — (b) is fixed. And strawberry
is now actually planted: ask 15 with melon dropped gives **15/15**.

**The result is no longer a rout.** Against the matched baseline (melon 0, strawberry 0 =
$53,492), 15 strawberry tiles cost **−$1,059** — essentially neutral, against the
−$8,158…−$24,204 measured in August.

Harvest confirms the engine's own arithmetic: 15 tiles produce **exactly 60 units**
(15 × `max_yield` 4), sold at a mean of $192.

**So the standing rejection is invalid as written.** What it does not become is a win:
neutral is neutral, and at 25 tiles the bank still collapses to $27,684 with the realised
strawberry price halving to $91 — a mechanism I did not isolate and am not claiming to
understand.

> Scope, stated plainly: this is `agent/` (v1), which we do **not** ship and which banks
> ~$65k against the adopted route's ~$167k. The finding matters for whether an executor
> path is viable, not as a change to the live submission.

## 2. RETRACTION: today's executor-efficiency comparison

`executor-gap-2026-08-27.md` argued the executor is second-order using efficiencies of
**86.9% / 74.2% / 28.6%** against each schedule's "engine-exact bound". **That bound is
not engine-exact for ongoing crops.**

`islandga.bound.per_tile_day` models an ongoing crop as producing continuously:
`(y + (30 - fy)) / 30`. The engine does not:

```python
production_count = days_since_first // interval + 1
if production_count > cd["max_yield"]:   continue        # production stops
tile["yield_units"] = min(cd["max_yield"], ...)          # capped at 4
if production_count == cd["max_yield"]:
    tile["max_lifespan_step"] = (next_day + 1) * turns_per_day   # the tile DIES
```

A strawberry tile yields **4 units and dies**, confirmed empirically above (15 tiles → 60
units).

| crop | bound's units/tile-day | engine's | overstated |
|---|---:|---:|---:|
| STRAWBERRY | 0.800 | 0.235 | **3.4×** |
| TOMATO | 0.867 | 0.333 | **2.6×** |
| wheat / carrot / melon | — | — | 1.0× (correct) |

Correcting it does not simply move the numbers — it breaks the framing. Our adopted route
comes out at **119.2% of the corrected bound**, which is impossible for an upper bound,
because the bound models neither wheat bought cheaply and resold nor the fertilizer the
herd produces (our LOW table sells **1,906 fertilizer units**, more than its 1,138 wheat).

**So the efficiency comparison is withdrawn.** The banks it was built on are unaffected
and stand on their own:

| | bank vs `pass` |
|---|---:|
| adopted route (`agent_route`) | $167,582 |
| v1 routing layer (`agent/`) | $65,597 |
| islandga reference executor, GA schedule | $56,546 |

What is retracted is "the executor realises X% of its ceiling", and with it the specific
claim that the executor is second-order *by that measure*. The ordering of the three
banks is unchanged; the attribution of the gap between them is now unproven.

## 3. What these two corrections change

- **`CLAUDE.md`'s strawberry entry needs amending.** It records the rejection and says
  "re-test only after Layer B crew throughput improves". Layer B throughput did not
  improve; the *market queue* was fixed, and that alone was enough to remove the rout.
- **A standing "measured and rejected" result had a four-day shelf life and stood for
  twelve days.** Worth generalising: when a mechanism named in a rejection is later
  fixed, the rejection needs re-running, and nothing in this project's process flagged
  that automatically.
- **Anything computed against `islandga.bound` where strawberry or tomato appear is
  inflated**, including the "$229,450 corridor" figure quoted from `cli.py bound`.
