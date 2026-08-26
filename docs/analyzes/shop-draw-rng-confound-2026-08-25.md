# The shop-draw RNG confound — why every tile-touching benchmark this project has run is wrong, and the fix

**Created:** 2026-08-25 · **Author:** Claude Code
**Severity: this invalidates the money figures of every W-B.1 measurement taken earlier
the same day, and would have invalidated every future field-plan experiment.** Found
while investigating a rule-6 deviation (a measured −$17,603 against a ~−$4,600
prediction, a 3.8× gap that the project's own rule 6 requires be explained before
building on it). Explaining it, rather than noting it and continuing, is what surfaced
this.

Harness implementing the fix: `docs/research/bench_rng_matched.py`

---

## 1. The mechanism

`kaggriculture.py`'s weed spawner:

```python
def _spawn_weeds(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            if farm["tiles"][y][x] is None and rng.random() < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
```

Python short-circuits `and`, so **`rng.random()` is called only for tiles that are
`None`.** The number of values pulled from `rng` each day therefore equals the number of
empty tiles across both farms.

`_end_of_day` builds **one** `random.Random((seed * 1_000_003) ^ day)`, runs
`_spawn_weeds` for each player from it, and then — from that same, now-advanced stream —
draws the day's shop unlock:

```python
    _spawn_weeds(farm, board_size, weed_chance, rng)   # consumes N draws, N = empty tiles
    ...
    town["unlocked_shops"].append(rng.choice(sorted(SHOPS)))   # <- shifted by N
```

**Consequence: any agent change that alters how many tiles are occupied silently
re-rolls the entire town.** Setting `weedSpawnChance = 0` does *not* help — the draw is
the left-to-right second operand and still fires for every empty tile.

## 2. The magnitude — it dwarfs what we were trying to measure

Baseline vs a variant that only **deletes 8 melon plantings** (nothing else changed):

| seed 1 | shops drawn | strawberry revenue | milk revenue |
|---|---|---:|---:|
| baseline | ICE_CREAM_SHOP ×3, SMOOTHIE_SHOP, FARMERS_MARKET … | **$49,859** | **$80,878** |
| variant | PET_CAFE ×2, FARMERS_MARKET ×2, BAKERY ×2 … | **$15,732** | **$17,960** |

**Identical sell volumes — 254 strawberry units in both arms — and a −$95,593 swing.**
Purely a demand-side price effect from having been given a different town. Seed 7002 shows
the same shape on wool (3 × `YARN_STORE` vs 2 → $45,125 vs $28,003 on 188 vs 189 units).

The land-use effect under test is ~$4–9k. **The confound is up to 20× larger and is not
even centred on zero for a given seed.**

## 3. Why the existing safeguard did not catch it

`step8-close-the-field-gap.md` §2.2 flagged this hazard as risk #1 and required a
**per-seed expert-branch check** with every W-B result. That check was run, and it
passed — because it only detects LOW vs HIGH. **The shop draw changes freely while the
branch stays LOW.** A "branch = ok" result is not evidence of a clean comparison; it
never was. The safeguard was directionally right and operationally insufficient.

## 4. The fix

Patch the *measurement instrument*, not the agent: make the draw count constant.

```python
def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()                     # always drawn
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
```

Identical weed semantics and identical per-tile probability; only the *count* of draws
becomes occupancy-independent, so the shop sequence is byte-identical between arms for a
given seed. `bench_rng_matched.py` applies this, and **prints a mandatory shop-draw
integrity check** (`shops identical in N/N`) that must read 100% before any delta is
reported.

**Absolute banks under this patch are not comparable to live play or to prior numbers.
Paired deltas between two arms measured under it are the point** — and they are clean in
a way the unpatched harness structurally cannot be for any tile-touching change.

## 5. What it changed in practice

Same variants, same seeds, same opponent (`rancher_rita`, 6 seeds × 2 seats):

| variant | confounded harness | **RNG-matched harness** | sd (matched) |
|---|---:|---:|---:|
| `wB1_melon_delete_only` | −$17,603 | **−$8,753** | **$869** |
| `wB1_melon_to_strawberry` | −$17,822 | **−$14,907** | $5,638 |

Shop-draw integrity: **12/12 identical** for both variants.

**The confounded harness overstated the loss ~2× and carried a standard deviation over
twenty times larger.** The −$869-sd figure is a real, reproducible measurement; the
earlier one was mostly town noise. Note both remain clearly negative — the *conclusions*
of W-B.1 survive, but they survived by luck, not by method.

## 6. What survives from earlier work, and what does not

- **Survives — anything market-order-only.** W-A (wheat purchase scaling) and step 7's
  S-1/S-3 (sell-side guards) never touch `tiles`, so their RNG streams were already
  bit-identical between arms. Those results stand.
- **Survives — the mechanical findings of W-B.1.** `animals_lost_unfed` is driven by
  wheat logistics, not by town composition, and the pattern held under the matched
  harness (baseline 8 → melon→strawberry **78** pooled; melon-delete-only stayed at
  baseline's 8). The feed-chain root cause is confirmed, now cleanly.
- **Does NOT survive — every money figure in the W-B.1 write-up.** They are superseded by
  the matched-harness numbers above and must not be quoted.
- **Applies going forward to every field-plan / tile-level experiment**, including the
  entire v2 reactive line, since a reactive planter changes occupancy by construction.

## 7. Standing rule this produces

**Any experiment that can change tile occupancy must be measured on
`bench_rng_matched.py`, and its shop-draw integrity line must read 100%, or the numbers
may not be used to justify a decision.** This supersedes §2.2's branch-only check —
keep the branch check as well (it catches a different failure), but it is no longer
sufficient on its own.
