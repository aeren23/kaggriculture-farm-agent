# W-1b / P-1 — delaying the expert latch: NO-GO, but it does *not* refute the reactive thesis

**Created:** 2026-08-26 · **Author:** Claude Code
**Status: NO-GO, and the experiment turned out to be a null test of the thing it was
supposed to falsify. Reporting that honestly is the main result.**

---

## 1. What was tested

`step9-market-duel.md` P-1: our agent makes exactly one strategic decision all game — the
LOW/HIGH expert latch at step 168 (day 7) — on 2 of 8 shop unlocks (**25% of the
information**), and can never revisit it. The plan's variant (c), chosen as the
zero-structural-risk form, was simply: *decide the same thing, later, on more evidence.*
Implemented as a one-constant override, `_E279_DECISION_STEP = 216 / 264 / 312`.

**The plan named this its own falsification test:** if even "more information, same
decision rule" cannot beat day-7 latching, the reactive premise is in trouble.

## 2. Reconnaissance that set the decision points

Measured directly from the two recorded tables before building anything:

- **They are byte-identical for exactly steps 0–167 and first diverge at step 168** —
  the latch sits at precisely the last moment it is free.
- Both tables buy an **identical herd** through step 168 (4 COW + 2 SHEEP, then 2 COW +
  1 SHEEP at 168), and each buys exactly 1 SHEEP in the window 168–215.
- **The first genuinely divergent herd purchase is at step 216** (LOW: 2 COW, HIGH:
  2 SHEEP). So 216 — not 168 — is the last herd-free decision point, and it gains the
  day-9 unlock (3 of 8 shops instead of 2).

The two branches are, underneath, a **herd-composition** decision: LOW is cow/milk
(10 COW, 4 SHEEP, 279 MILK, 120 WOOL); HIGH is sheep/wool (6 COW, 12 SHEEP, 189 MILK,
**271 WOOL**, and 838 vs 522 bought wheat to feed them).

## 3. Result — monotonically worse, RNG-matched, shop integrity 12/12

Against `clone` (W-1's measured primary target: coupling 0.91, and our hardest opponent),
6 seeds × 2 seats:

| latch step | our Δ | their Δ | margin Δ | win rate |
|---|---:|---:|---:|---:|
| 168 (shipped) | — | — | — | **100%** |
| 216 (day 9) | −126 | +870 | −996 | 83.3% |
| 264 (day 11) | −597 | +2,356 | −2,953 | 83.3% |
| 312 (day 13) | −1,043 | +5,469 | **−6,512** | 83.3% |

Per-product decomposition showed WOOL revenue rising **symmetrically for both sides**
(+3,698 | +3,698 at step 312) — consistent with W-1's finding that our own dumping is
what crashes wool: soften it and both sides gain, but in a mirror matchup the opponent
gains at least as much while we lose the race.

## 4. The diagnostic that changes the interpretation

**The decision flipped in 0 of 6 seeds.** Every variant selected the same expert as the
shipped latch (5 LOW, 1 HIGH).

That makes the whole experiment a **null test of the reactive claim**: the extra
information was never decision-relevant in this sample, so this measures the *cost of
postponement*, not the *value of deciding later*.

Confirmed by isolating the two seed types:

| seed | expert | baseline margin | latch-312 margin | delta |
|---|---|---:|---:|---:|
| 7000 | LOW | 2,346 | 2,346 | **exactly $0** |
| 7003 | HIGH | 1,466 | **−37,667** | **−39,133** |

A LOW game is a **literal no-op** (the agent runs LOW either way, since
`_e279_selected_expert` returns `"low"` before the decision). **100% of the measured loss
comes from HIGH games**, where postponement means executing LOW's actions for 48–144
steps and then jumping into HIGH's table mid-stream — the structural hazard the plan
predicted, now quantified at ~−$39k per affected game.

## 5. What this actually establishes

1. **Delaying the latch is a clear NO-GO.** Not marginal — catastrophic in the games it
   touches, and it never once bought a better decision.
2. **The "25% of the information" framing overstated the problem for this seed set.**
   Day-7 evidence was sufficient in 6/6 seeds. The number is still true; its
   decision-relevance is not established.
3. **The plan's kill condition does NOT fire, because this was not a test of it.**
   §5 said: "if *more information, same decision rule* does not help, the premise is
   wrong." Here the extra information never changed the decision, so the rule was never
   exercised. **Recording this as a design flaw in my own experiment rather than
   claiming a refutation.**
4. **A real constraint for every future reactive policy, and this is the durable
   finding:** *revision must not take the form of swapping plans.* Switching tables
   mid-game costs ~$39k because the new table assumes a history that did not happen.
   **A reactive layer must ADD behaviour on top of the running plan, never substitute a
   different one.** That rules out a whole class of designs cheaply.

## 6. What a real P-1 test would need

Not postponement — **conditional revision**: keep the day-7 commitment, and in a LOW game
where YARN_STORE appears later, capture HIGH's *advantage* without adopting HIGH's table.
Since §5's constraint above forbids table-swapping, that means additively buying sheep
and selling wool — which is a market/production policy, not a latch change.

**Prerequisite before spending anything on it:** find seeds where the decision would
actually flip. The post-mortem's "59% of LOW games unlock yarn after the day-7 decision"
is a live-replay statistic; **0 of 6 local seeds reproduced it**, so the local seed set
may not contain the condition at all. Enumerating seeds by late-yarn appearance is cheap
and must come first — otherwise any P-1 successor is measured, again, on games where it
cannot fire.

## 7. Honest limits

- 6 seeds, one opponent (`clone`). Enough to kill the postponement variant decisively
  (monotonic, and the mechanism is fully explained), not enough to characterise how often
  a late-yarn flip would matter.
- Only variant (c) was built. Variants (a) "switch only while tables still agree" and
  (b) "bounded early window" were not — (a) is now known to be vacuous, since the tables
  agree only up to 168, which is the shipped behaviour already.
