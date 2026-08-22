# Why twenty experiments produced nothing — a local-optimum analysis, and the way out

**Date:** 2026-08-20 · **Trigger:** the user's observation that *"we keep testing things
separately; maybe several of them only work together — we are trying to patch something
onto an existing optimisation, and that is why we get nowhere. This is an optimisation
competition; maybe something needs to change at the root."* · **Analysis + three new
measurements. No agent behaviour changed.**

> **Verdict up front: the observation is correct, and it is not a matter of opinion —
> our own data carries the mathematical signature of it.**
>
> Over the last ~10 days this project ran **more than twenty single-factor experiments
> across six independent axes, and every single one lost, in both directions where both
> directions were tested.** That is the definition of a local optimum, not a run of bad
> luck. And a local optimum is *precisely* the situation in which one-factor-at-a-time
> testing is guaranteed to return nothing, no matter how many more factors you try.
>
> This document proves that claim with a measured number rather than asserting it (§2),
> shows a concrete structural defect that ten days of single-variable testing could not
> see and one factorial found immediately (§3), corrects a recorded figure that was
> materially wrong (§4), and sets out the path (§6).

---

## 1. The record: what we have actually tested, and how it came out

| axis | values tested | outcome | source |
|---|---|---|---|
| strawberry allocation | 5 (5/8/15/25/40, additive and displacing) | **all lost**, −$8,158 to −$24,204 | `simulation-results-strawberry-portfolio.md` |
| sheep ratio | 4 (2/4/6/8), on two substrates | **all lost** | `priority-5/sheep-allocation.md` |
| cow target | 4 (16/12/10/8) | not promoted | same |
| sell timing / liquidation day | several | **<$500/season**, no move | `priority-4/sell-timing.md` |
| crew ceiling — flat lifts | 3 (12/14/16) | **−60% / −79% / bankrupt** | `priority-3-reopened/crew-ceiling.md` C-1 |
| crew ceiling — day-indexed spikes | 3 placements | **all lost**, three distinct mechanisms | same, C-2 |
| land target | 2 (1 and 3) | **both lost** | `priority-3/opening-sequence.md` P3-1 |
| land deferral | blanket day-7 | implemented, **reverted** (animal deaths) | same §2.2 |
| planting window | 4 (12/15/18/21) | **−11.8% → −67.8%**, monotonic | `contested-market-benchmark.md` §4.3 |
| feed-gate redesigns | 4 flow-based variants | **all lost** | `simulation-results-feed-gate.md` |

**Shipped from all of it: one constant** (`ANIMAL_FETCHERS` 1 → 2, ~$750), plus a
variance-reduction bundle that has so far moved the live score **down** (575.0 vs the
previous submission's 600.2).

**Read that table as a whole and the conclusion is forced.** Six axes, every one swept,
several swept in both directions, every result negative. A configuration where *every*
neighbouring point is worse is a local optimum by definition. Further one-factor tests do
not have a bad prior — they have **zero** prior, because we have already established the
gradient is negative in every direction we can step.

Meanwhile the reference meta line banks **$125k–$185k** against our **$47k–$70k**
(`external-meta-analysis-2026-08-20.md` §2) from a configuration that differs from ours in
*at least seven coordinates simultaneously*: 44 strawberry vs 0, 6 sheep vs 2, 967 bought
wheat vs 159, 3 quadrants vs 2, a ramped 4→12 crew vs flat 10, 107 fertilizer applications
vs 0, 0 carrot vs 34. **There is no single-coordinate path from our peak to theirs**, and
this project has now measured that fact seven times without naming it.

---

## 2. The proof that one-factor testing cannot work here — a measured interaction term

Assertion is not enough, so this was measured. `docs/research/sim_j1_wheat_strawberry_factorial.py`
is **the first factorial experiment in this project's history**: instead of moving one
constant, it crosses two — `portfolio._WHEAT_TILES` × a strawberry allocation — and
computes the interaction term directly.

**Configuration (rule 7):** shipped `portfolio.decide` as Layer A, engine 1.32.6,
`episodeSteps=720`, `townCenterSellInterval=24`, 3 seeds (scoping, not merge-grade), both
arms, mirror decisive. Both factors patched as module attributes.

**Mirror, shipped feed substrate, baseline `wheat=16 straw=0` = $47,128:**

| | straw=0 | straw=16 |
|---|---:|---:|
| **wheat=16** | **$47,128** (shipped) | $44,516 |
| wheat=8 | $41,829 | **$19,996** |
| wheat=0 | $12,514 | $17,513 |

| | wheat effect alone | strawberry effect alone | additive prediction | **actual joint** | **interaction** |
|---|---:|---:|---:|---:|---:|
| wheat=8 | −$5,299 | −$2,612 | −$7,911 | −$27,132 | **−$19,221** |
| wheat=0 | −$34,613 | −$2,612 | −$37,225 | −$29,615 | **+$7,610** |

**The interaction term is up to 41% of the entire baseline bank, and it flips sign between
cells.** When the interaction is larger than both main effects combined, single-factor
results are not merely incomplete — **they have no predictive power over the joint
outcome at all.** Every NO-GO in §1's table was measured with the other five axes pinned
at their current values, and this table says that pinning is what produced the answer.

That is the user's thesis, stated as a number: **−$19,221.**

---

## 3. What the factorial found in one run that ten days of sweeps could not: a deadlock

The `wheat=0` row above shows peak herd falling to **exactly 0.0 on every seed**. Rule 6
says an impossibly clean number gets chased, so it was
(`docs/research/sim_j1_feed_supply_trace.py`). The trace shows **zero feed purchases across
the entire season** — not few, zero — and the cause is one guard in
`agent/routing.py::_wheat_topup_order`:

```python
herd = <animals on tiles> + <animals in shed>
if herd == 0:
    return None
```

**The farm may not buy feed until it already owns an animal, and `feedable_herd_growth`
will not approve buying an animal until feed exists.** Grown wheat is the only thing that
breaks the cycle. So `_WHEAT_TILES` is **not a crop allocation** — it is the bootstrap of
the entire animal revenue engine, and every portfolio question that wants those tiles for
something else is blocked behind a feed-pipeline deadlock rather than behind crew
throughput, which is where this project has spent its last two weeks looking.

**This was invisible to twenty single-variable experiments because not one of them moved
wheat.** It took one factorial to surface it.

Relaxing only that guard (`docs/research/sim_j1_topup_bootstrap.py`, a research substrate,
**not shipped**) confirms the diagnosis and bounds it: at `wheat=0` the herd recovers from
0.0 to 2.7–4.3 and the bank from $12,514 to $22,367. **The deadlock is real and the fix
works mechanically** — and it is still far below baseline, because the shipped feed
pipeline is capped at 25% of money per turn and stops entirely at day 21, while the meta
line buys **967 units** of wheat and keeps buying to day 27. The plumbing, not the
portfolio, is what pins us here.

---

## 4. A recorded figure that is materially wrong, found by the same run

`simulation-results-strawberry-portfolio.md` and `CLAUDE.md` both record strawberry as
costing **−$8,158 to −$24,204** in every allocation tested. Measured now, at 16 tiles, same
harness, mirror:

| substrate | strawberry effect alone |
|---|---:|
| shipped feed top-up | **−$2,612** |
| bootstrap-corrected feed top-up | **+$346** |

Three seeds, so this is scoping and not a merge-grade result — but it is **an order of
magnitude away from the recorded range**, and on the corrected substrate the sign flips.
The realized allocation is also smaller than asked (8 of 16 tiles are actually planted),
so this is the *cheap* end of the strawberry question, not a refutation of the large
allocations. What it does establish is that **strawberry's recorded cost was measured
under conditions that inflated it**, and the number that has been used to close the
question five times should not be cited again without re-derivation.

It still costs one animal (`animals_lost_unfed = 1`), so it is not shippable as-is. The
hard gate stands.

---

## 5. What is *not* true, stated so this analysis does not overcorrect

- **The prior NO-GOs were not incompetent.** Each was correctly measured against the
  question it asked. What §2 shows is that the *question* — "what does this one constant
  do, holding the rest fixed?" — has no useful answer at a local optimum.
- **"Change something at the root" is not a licence to rewrite the agent.** §3 shows the
  binding constraints are specific and findable. The root change needed is to the *method*
  (joint moves, measured jointly), not necessarily to the codebase.
- **Copying the meta line remains out of scope** — licensing and strategy both, per
  `external-meta-analysis-2026-08-20.md` §11. The target is its *configuration region*,
  reached by our own search, not its recorded action trace.
- **The bank gap is not the rating gap.** A rank-9 competitor plateaued below 3000 while
  going 83–5 with a +$14,196 mean margin (§8 of the external analysis). Tripling the bank
  is necessary here — we are at 575, not 2900 — but it is not automatically sufficient.

---

## 6. The path out

Three steps, in dependency order. Each is a *coupled* change measured *jointly* — the
method §2 proves is required.

### Step 1 — Unpin the plumbing before touching the portfolio *(highest value, lowest risk)*

The portfolio cannot move while the mechanisms hold it in place. Three specific blockers,
all found or confirmed today, none of them strategy choices:

| blocker | where | why it pins us |
|---|---|---|
| **feed bootstrap deadlock** | `_wheat_topup_order`'s `if herd == 0: return None` | makes wheat tiles load-bearing for the whole animal engine (§3) |
| **feed purchase caps** | `_FEED_TOPUP_MONEY_FRACTION = 0.25`, `_FEED_TOPUP_LAST_DAY = 21` | the meta buys 967 wheat to day 27; we cannot buy at that scale even with cash |
| **10-slot market queue contention** | `_market_orders` order + `MAX_MARKET_ORDERS_PER_TURN` | a 4th `BUY_SEED` truncates the feed top-up — already the documented reason strawberry could not be funded |

**These are not portfolio bets. They are constraints that make an entire region of the
portfolio space unreachable**, and every one of §1's NO-GOs was measured inside the region
they define. Fixing them does not by itself earn a dollar; it changes what the next
measurement is *able* to find. Measure each on the reference ladder as well as `pass` and
mirror (`bench_reference_ladder.py`, the third arm adopted this session).

### Step 2 — Replace one-factor sweeps with a joint search over Layer A

`CLAUDE.md`'s own Runtime Constraints section already establishes that search is
affordable — **0.129 ms/step full board, ~0.75 s for a complete 720-turn rollout even at a
pessimistic 8× derate.** A coordinate-descent or small random search over Layer A's ~8
portfolio constants (`_WHEAT_TILES`, `_MELON_TILES`, strawberry, `_COW_TARGET`,
`_SHEEP_TARGET`, `_HIRE_HANDS`, `_LAND_TARGET_QUADRANTS`, `_STEADY_STATE_DAY`) at 3 seeds
per evaluation is a few thousand episodes — hours, not weeks, and entirely offline.

This is the concrete meaning of "change something at the root": **stop hand-picking one
constant per experiment and let a search move several at once.** It is also the only method
in §2's light that can cross a valley.

> Note this is *not* the rejected Layer C planner. That searched **in-game, per turn**, over
> day-plans, and lost because a short rollout horizon cannot see an investment pay back
> (`main.py`'s `_PLANNER_ENABLED` comment). This searches **offline, over constants**, scored
> on complete seasons. Different object, different cost, different failure mode.

### Step 3 — Validate the winner against a contested market, not just `pass` and mirror

Whatever Step 2 finds must clear the reference ladder before it is trusted:
`broker_bea` + `rancher_rita` routinely, all ten tiers as the submission gate. This session
established that `pass` and mirror structurally cannot contest the market, and that our
own bank falls 42% ($70,078 → $40,751) when a real opponent does.

### What is explicitly *not* on this path

Another single-constant sweep of anything in §1's table. The gradient there is measured and
negative, and §2 measured why re-running those tests with a different value cannot help.

---

## 7. Honest scope

- §2's factorial and §3/§4's figures are **3 seeds**, scoping-grade by this project's own
  convention. They are sufficient to establish *that* the interaction is large and *that*
  the deadlock exists (a herd of exactly 0 on every seed is structural, not statistical).
  They are **not** merge-grade and nothing here may ship on them.
- The `wheat=0` cells introduce animal deaths on the bootstrap substrate
  (`animals_lost_unfed` 8–16). The hard gate is not waived by any argument in this
  document.
- §1's table is a summary of other documents' results, each of which states its own
  configuration. Where they conflict with anything here, they were measured under the
  shipped mechanisms and this document's §3 shows why that matters.
- **No agent behaviour changed.** `sim_j1_topup_bootstrap.py` is a research substrate that
  patches a module attribute and reverts; it is not installed anywhere.

---

## 8. Reproduction

```bash
uv run python docs/research/sim_j1_wheat_strawberry_factorial.py 1,2,3 shipped     # §2
uv run python docs/research/sim_j1_wheat_strawberry_factorial.py 1,2,3 bootstrap   # §3, §4
uv run python docs/research/sim_j1_feed_supply_trace.py                            # §3 deadlock
```

| claim | source |
|---|---|
| the interaction term (−$19,221 / +$7,610) | `docs/research/sim_j1_wheat_strawberry_factorial.py` |
| the `herd == 0` feed deadlock | `docs/research/sim_j1_feed_supply_trace.py`; `agent/routing.py::_wheat_topup_order` |
| the bootstrap substrate | `docs/research/sim_j1_topup_bootstrap.py` (not shipped) |
| the twenty prior NO-GOs | §1's table, each row citing its own plan document |
| search is affordable | `CLAUDE.md` → Runtime Constraints |
| the contested-market arm | `docs/research/bench_reference_ladder.py` |
