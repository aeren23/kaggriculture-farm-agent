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
| **4th quadrant + idle-hand planting** | more land, use it | **−$4,889** | clean |
| throughput gap ([findings §0](findings.md)) | — | **no gap exists** | — |

**Not one of these is a rule-10 dependent-term break.** `plost` and `alost` are identical to
baseline in every arm. Each edit did exactly what it was designed to do, and each lost.

## 1. The fourth quadrant, measured precisely

    LOW  : BUY_LAND x2 -> 3 quadrants, 187 plantings
    HIGH : BUY_LAND x3 -> 4 quadrants, 189 plantings

Adding HIGH's third parcel to LOW costs **−$3,987 against a list price of $4,000**. That is
the whole effect: the land is bought and **returns nothing**.

Adding an idle-hand planter on top costs a further ~$900, and `plost` stays at **1** — so it
is not rule 3's same-day-watering trap. The extra loss is exactly the wasted seed orders
(40 orders × 2 wheat × $10 = $800). **The guard planted almost nothing.**

The mechanism is simple once stated: **the route never sends a hand to the new land.** An
idle hand can only plant where it is standing, and it is standing among the occupied tiles of
quadrants 1–3. It also explains HIGH's own behaviour — it pays $4,000 and plants two more
tiles, because its choreography barely reaches there either.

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
