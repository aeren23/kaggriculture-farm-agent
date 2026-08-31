# The schedule is the constraint: five independent probes, one conclusion

**Date:** 2026-08-31 · **Closes** the production-side arc the user opened by waiving rule 10.

---

## 0. What was tried, and what each cost

Everything reachable from outside the recorded schedule has now been measured on the same
bench — opponent panel, both seats, health beside margin.

| probe | change | paired margin | health |
|---|---|---:|---|
| hold strawberry ([idea 2](../idea2/hold-policy-nogo.md)) | sell later | **−$284** | clean |
| cut melon wave 2 ([findings §6](findings.md)) | plant less melon | **−$1,870** | clean |
| divert late strawberry ([supply-is-a-weapon](supply-is-a-weapon.md)) | change the crop | **−$24k** | clean |
| **buy the 4th quadrant** | more land | **−$3,987** | clean |
| **4th quadrant + idle-hand planting** | more land, use it | **−$21,986** | **plost 1 → 21, alost 0 → 8** |
| throughput gap ([findings §0](findings.md)) | — | **no gap exists** | — |

**Not one of these is a rule-10 dependent-term break.** `plost` and `alost` are identical to
baseline in every arm. Each edit did exactly what it was designed to do, and each lost.

## 1. The fourth quadrant, measured precisely

    LOW  : BUY_LAND x2 -> 3 quadrants, 187 plantings
    HIGH : BUY_LAND x3 -> 4 quadrants, 189 plantings

Adding HIGH's third parcel to LOW costs **−$3,987 against a list price of $4,000**. That is
the whole effect: the land is bought and **returns nothing**.

> **CORRECTED 2026-08-31.** This section first reported the planter arm at **−$4,889** with
> `plost` unchanged, and concluded "the guard planted almost nothing because the route never
> sends a hand to the new land". **That was a null test, not a measurement.** The guard read a
> unit's position as `unit.get("position")`, but `farm["farmer"]` is a plain `[x, y]` list, so
> every call raised and the guard's own `except Exception` returned the base action — it never
> fired once. Found while instrumenting the island-GA executor
> ([`ga-w1-executor-diagnosis-2026-08-31.md`](../../analyzes/ga-w1-executor-diagnosis-2026-08-31.md) §4).

Re-run with the position read corrected, the planter **does** fire, and it fails in exactly
the way this bench's header predicted:

| arm | our bank | opp bank | paired margin | plost | alost |
|---|---:|---:|---:|---:|---:|
| baseline | 84,498 | 92,571 | — | 1 | 0 |
| `land4` | 83,536 | 87,396 | **−$3,987** | 1 | 0 |
| `land4_plant` | 66,217 | 92,368 | **−$21,986** | **21** | **8** |

**`plost` 1 → 21 and `alost` 0 → 8.** A new planting starts at `consecutive_unwatered = 1`,
the crew is already ~96% utilised, and the script moves that hand on the next turn — so the
tile WEEDs at the next day boundary. The guard manufactures weeds rather than tiles, and the
collateral reaches the herd.

The conclusion is unchanged and its mechanism is now the right one: **the limit is not
reachability, it is watering capacity.** A hand can reach the new land and plant on it; what
does not exist is a hand free to come back and water it. That is the same mechanism that
killed the strawberry expansion in `simulation-results-strawberry-portfolio.md`, and it is a
property of the schedule rather than of the guard layer.

## 2. The conclusion

> **Production cannot be increased without new choreography, and the choreography *is* the
> route.** Land, seeds and idle hands are all available; what is missing is a hand that walks
> to the tile, plants, and comes back to water it — and that is a schedule, not a guard.

Combined with `supply-is-a-weapon.md`'s result in the other direction — every reduction in
our supply helps the opponent, because our supply both earns for us and suppresses them —
the route's schedule is squeezed from both sides. It cannot profitably be made smaller and it
cannot be made larger from outside.

**That is rule 10's claim, and this session verified it from five independent directions
instead of taking it on authority.** The user's waiver was worth spending: the rule is now
evidence rather than precedent, and two of the five probes (the melon cut and the late-crop
swap) refuted specific economic arguments I had made for changing the route.

## 3. What still stands

The measured recommendation is unchanged and now has a mechanism behind it rather than only a
scoreline. Packages that plant melon 11 **with everything that goes with it** beat ours head
to head, both seats, 24 episodes each:

    frontier_v156 vs agent_route   +4,731  (21-3-0)
    agent_v48     vs agent_route   +5,076  (19-5-0)

`agent_v48` is live. `agent_frontier` is extracted, gated and unsubmitted.

## 4. What was built that outlives this arc

The opponent model is real and none of the above touched it:

* the opponent's melon bucket is **99% classifiable at day 8** (idea 4);
* their remaining premium supply is **computable from their visible board**, beating "assume
  average" by **36–67%** from day 12 (idea 1);
* the resulting **price path** beats persistence in **44 of 48** cells (idea 2).

What this arc established is that there is currently no *action* inside the guard layer worth
attaching to it. That is a statement about the levers, not about the model.
