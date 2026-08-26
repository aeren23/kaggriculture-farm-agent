# W-3 / P-2 — the duel inequality is correct and cannot fire: we never hold stock

**Created:** 2026-08-26 · **Author:** Claude Code
**Status: NO-GO for pulling sells forward. The mechanism was built correctly, the gate
generalises as designed, and it is structurally unable to act — for a reason that is the
third independent saturation finding about the recorded route.**

---

## 1. What was built

P-2 generalises `_preempt_shift`. The shipped mechanism pulls a scheduled sell one turn
forward, but only when `_clone_distance ≤ 6` says the opponent is a near-mirror. W-1
showed that gate is far too narrow: 5 of 6 opponents are strongly coupled (they roughly
double their bank when we stop selling).

New gate, per product, added as an **OR** and never replacing the clone gate — per
W-1b's finding that a reactive layer must add to the running plan, never substitute:

```
racing = S_opp_pending(item) > S_us_remaining(item)
fire if (near_clone or racing)
```

`S_opp_pending` is inferred from `farms[opp]["tiles"]` — standing `yield_units` on their
crops and animals, i.e. supply about to reach market. Their shed is not visible.
Market-orders only ⇒ RNG-safe. Control variant `p2_control_self` reads **our own** tiles
instead: identical computation, zero opponent information.

Entry point verified against the real `get_last_callable` after every edit.

## 2. It fires once per episode

| | premium SELL orders | margin |
|---|---:|---:|
| baseline vs clone | 120 | +987 |
| **p2_duel** vs clone | 120 | **+987** |
| baseline vs closer_cleo | 128 | +20,058 |
| **p2_duel** vs closer_cleo | 128 | **+20,038** |

Diffing the two action streams turn by turn: **the market orders differ on exactly 2
turns of 720** (t=481 gains a `SELL MILK 5`, t=482 loses it — one shift, correctly
repaid). Against the clone the streams are byte-identical, as expected, since the clone
gate was already firing there.

Meanwhile the trace offers **65 opportunities** inside the preempt window (turns whose
*next* turn schedules a premium sell of ≥ 4 units). The mechanism took 1 of 65.

## 3. Why — and this is the finding

`target = min(our_stock, future_quantity, …)`, and `our_stock` is what remains after the
turn's own scheduled sells. Measured directly, every hour of every day, seat 0:

| day 5 … day 29 | STRAWBERRY | MELON | MILK | WOOL |
|---|---:|---:|---:|---:|
| shed stock, hourly max | **0** | **0** | **0** | **0** |

**The shed holds zero premium stock at every hour of the entire season.** The route
harvests into hand inventory and sells within the same turn (a legal same-turn
`HARVEST → DROP → SELL`, which `CLAUDE.md` documents). Nothing is ever *held*.

**You cannot sell earlier than you harvest.** The pull-forward lever has no inventory to
act on, by construction.

## 4. The third saturation

This completes a consistent structural picture of the recorded route, from three
independent directions:

| axis | finding | where measured |
|---|---|---|
| **Volume** | the route already liquidates everything it produces | step 7 (S-1/S-3 = $0); W-1's dump probe (+1 order, +30 units) |
| **Crew / position** | hands and their positions are saturated and load-bearing | W-B.1 (feed chain), v2 carrot revs 1–4 (reachability) |
| **Timing** | premium stock is never held, so sells cannot be re-ordered earlier | **this document** |

Every guard-layer degree of freedom we have tried to use turns out to be already spent.
That is not a run of bad luck; it is a property of a route recorded from an agent that
was itself tuned to leave nothing idle.

## 5. A discrepancy worth recording, not chased

`_PREEMPT_ENABLED` is already `True` in the shipped file, and the mechanism fires ~once
per episode — yet a recorded step-4 measurement credits preemption with taking clone win
rate **16.7% → 87.5%**. Those cannot both describe the same thing. The likely
explanation is that the recorded figure came from the *combination* with rescue removal
(that is how the variant is defined), and the preemption half contributed little. Not
investigated further here; flagged because that number is quoted in `step9`'s §0.2 as
motivating evidence and should not be leaned on until it is re-derived.

## 6. What is left on the market lane

Pulling sells **forward** is dead. The mirror move is still open and is the one W-1's
data actually points at: **hold stock deliberately, then release it into the opponent's
own selling window.**

- W-1's probe already proved the market responds enormously to withholding (opponents
  gained $60–74k when we stopped for 15 days).
- That probe was deliberately extreme — it withheld four products for 15 days, overflowed
  the shed, and collapsed our own economy (`plost` 40 → 259).
- **But the shed is empty**: there are ~100 free slots, so a *selective, short* withhold
  (one product, a few days, sized under the cap) is a different and untested proposition.

That is the natural next experiment on this lane, and unlike P-2 it is not blocked by the
saturation above — holding requires no free crew, no free tile, and no spare order slot.

## 7. Honest limits

- Firing analysis is one seed (7002) against two opponents; the shed census is one seat
  of one episode. The signal is categorical (zero, all season) rather than marginal, so a
  wider sweep was judged unnecessary to establish it — but it has not been done.
- `_projected_shed` also folds in hand inventories, which the shed census above does not
  measure separately. The one-fire-per-episode result bounds the combined availability
  regardless.
- The control variant `p2_control_self` was built but is uninformative while the
  mechanism cannot fire; it should be re-used if a working version is ever found.
