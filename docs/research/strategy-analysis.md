# Kaggriculture Strategy Analysis

> Research output. Answers the five questions in the research brief. Sources: local
> game docs (`docs/game/kaggriculture-*.md`, `CLAUDE.md`) plus live web research
> where useful. **Research-scope note:** the Kaggriculture Discussion forum and public
> notebooks on kaggle.com are client-rendered (JS SPA) and returned no extractable text
> through available fetch tooling — only page titles came back. Search-engine snippets
> confirmed the competition is genuinely new (launched ~August 2026, deadline September
> 23, 2026 [**corrected 2026-08-11**: September 23 is the Entry Deadline; the Final
> Submission Deadline is September 30, 2026 — `docs/spec.md` §1]) with a $50k total pool,
> so there is not yet a mature discussion/notebook
> corpus to mine even if the pages were fetchable. Precedent research (§2) instead draws
> on Halite, Lux AI Challenge Season 2, Kore Fleets, Hungry Geese, and Rock-Paper-Scissors
> simulation-competition write-ups, which are well documented in static, fetchable form.

---

## Executive Summary

Build the MVP as a layered **heuristic agent with a reactive (not predictive) market
layer** — no search tree, no learned model. The 1.6 vCPU / ~1s-per-action / 720-turn
budget makes classical adversarial search largely inapplicable anyway, because each
player's `private` state (shed, seeds, inventories) is hidden from the opponent — there
is no legal game tree to minimax over without first solving a much harder
opponent-state-estimation problem. Precedent from Halite, Lux AI Season 2, and Kore
Fleets shows pure heuristics reliably reach mid-to-upper leaderboard tiers cheaply,
while the very top spots went to *hybrids* (hand-tuned heuristics with a learned or
imitation-learned component layered on top) — pure end-to-end RL from scratch was rare
at the top and expensive to get there. Because Kaggriculture's top-10 prize band pays
identically ($5,000 each, no tiering) and scoring only cares about win/loss/tie, the
realistic target is "robust top-10," not "beat everyone," which lowers the bar from
"needs a hybrid ML system" to "a well-designed heuristic is plausibly sufficient." The
one place genuine lookahead earns its keep is premium-good sell-timing, where the price
function's asymmetric convexity (`above_target` up to 3.6 vs. `below_target` as low as
0.2) makes naive dumping expensive — but this is addressable with a cheap *reactive*
rule keyed off the live, publicly-visible market state, not a search tree. Explicit
opponent-behavior modeling is low-priority: the shared market price already aggregates
the opponent's actions for free, so a live-price-reactive heuristic is implicitly
opponent-aware without any inference step. Escalate to shallow lookahead only after v1
beats `starter` ≥60% consistently, and to a learned value function only if that
lookahead demonstrably under-performs hand-tuned rules in benchmarks — never as the v1
architecture.

---

## 1. Strategy Space

### Pure heuristic / rule-based (hand-tuned priority system)

**Viability: high, and this should be the v1 architecture.** A priority-ordered
decision loop (water/feed → harvest → plant → sell → hire/expand) costs microseconds
per turn — the `quick-start-agent.md` example is already this pattern, just single-tile.
Extending it to full-farm scale (up to 100 tiles across four quadrants) is a routing
problem, not a search problem — see §3. The real risk with pure-heuristic play isn't
compute, it's **static thresholds failing to track a moving market** (see below);
that's solved with reactive rules that re-read `obs["market"]` every turn, not with
deeper search.

### Search-based (minimax / MCTS)

**Viability: low for full-action-space search, structurally — not just a compute
problem.** Two independent blockers:

1. **Branching factor.** Each turn allows a farmer action, one action per hired hand,
   *and* up to `maxMarketOrdersPerTurn` (default 10) ordered market actions — a combined
   action space far larger than the tile-movement games this genre usually means (Halite,
   Lux). At full land (100 tiles), with several hands hired, the joint action space per
   turn is combinatorially large; even a shallow 2-ply minimax is not obviously tractable
   in ~1s on 1.6 vCPUs without a much narrower, hand-restricted move generator.
2. **Hidden information.** Per the observation format, `private` (shed contents, seed
   counts, farmer/hand inventories) is visible only to the observing player; the
   opponent's `private` state is never in your observation. Classical minimax assumes
   perfect information. You cannot legally search "the opponent's next move" without
   first estimating what they can even afford to do — this turns naive minimax into a
   POMDP, a much harder and more expensive problem than the runtime budget supports.

**What *is* feasible:** a narrow, hand-scoped lookahead over a small discrete decision
(e.g., "which of these 3 sell-batch schedules for strawberry over the next 2 days
maximizes expected revenue") using a cheap hand-rolled economic model — not the real
`kaggriculture.py` engine, which is not designed for repeated fast forward-stepping in
an inner loop and should be benchmarked before ever being used as a forward model inside
a per-turn decision. This is scoped and small enough to fit comfortably in the runtime
budget; full-board MCTS is not.

### Learned approaches (self-play RL, or learned value function + shallow search)

**Viability: inference is plausible, training is the real risk — but not for hardware
reasons.** A small MLP or gradient-boosted model is trivially fast at CPU inference
(sub-millisecond), so the FAQ's own risk table ("keep the policy network small") is
solvable in principle. The actual constraint is **schedule and sample-efficiency risk**:
designing a state/action encoding for a heterogeneous board (tiles, coop/pasture,
market vector, town demand, private shed/seed/inventory) and training a policy that
generalizes across a 720-turn economic game, within the September 23, 2026 deadline
[**corrected 2026-08-11**: the actual Final Submission Deadline is September 30, 2026 —
`docs/spec.md` §1 — a week later than assumed here, which does not change the
conclusion], is a much larger undertaking than a heuristic — and precedent (§2) shows
raw self-play RL
rarely wins these competitions outright; the RL entries that did place well (e.g., Lux
AI Season 2, 4th place) required imitation learning, architecture search, and transfer
learning on top of RL, not RL alone. A **learned value function scoring the leaves of a
shallow heuristic-generated lookahead** (regression on logged self-play outcomes, not a
full policy network) is a much lower-risk way to capture the same benefit later, if
benchmarking shows hand-tuned lookahead heuristics are leaving value on the table.

### Hybrid (heuristic macro + local search/execution)

**Viability: highest ceiling for the investment, and matches what actually won in
comparable competitions.** Heuristic rules for macro decisions (what to plant, when to
hire, when to expand land) combined with either a short lookahead or a learned scorer
for the one genuinely path-dependent subproblem (premium-good sell timing) is the
architecture this document recommends scaling toward — see §5.

---

## 2. Precedent from Comparable Competitions

| Competition | What won | Lesson for Kaggriculture |
|---|---|---|
| **Halite (Two Sigma/Kaggle)** | Top ML bot in Halite III ranked only ~#11 overall; top-tier solutions were centralized imitation-learning models for ship actions **with heuristic overrides on key strategic policies** (base spawning, ship converting, base protection) layered on top. A pure naive heuristic (no hunting logic, just dig/steer/deposit with 4-cell lookahead) reached ~top 26 of the field with almost no sophistication. | Pure heuristics reach a real but bounded mid-tier ceiling cheaply. Pure ML alone underperformed hybrids at the very top — the winning pattern was heuristic-with-learned/overridden-components, not either extreme alone. |
| **Lux AI Challenge Season 2** | The top 5 finishers were a mix of rule-based agents (written in C++, TypeScript, and Python) and one deep-RL agent (FLG, 4th place) that required imitation learning, architecture search, transfer learning, *and* performance optimization to get there. | Rule-based agents were fully competitive with, and mostly beat, RL at the top of the leaderboard. The one RL entry that placed well needed disproportionate engineering investment relative to a small-team, deadline-bound project like this one. |
| **Kore Fleets** | Leading solutions used imitation learning trained on **replays from the top 5 leaderboard agents** (~200M state-action tuples), predicting per-fleet command sequences — supervised learning on existing strong play, not RL-from-scratch. | This approach has a bootstrapping problem: it requires already having strong bots to imitate. Not viable as a *starting* strategy for a competition with no mature bot pool yet (see research-scope note above) — more relevant as a possible *later* refinement once your own v1/v2 heuristics generate decent self-play logs. |
| **Hungry Geese** | Community heuristic baselines were a common, credible starting point (functionally the same role `starter` plays here). Stronger finishers layered behavior-cloning + MCTS + a ResNet policy/value net on top. | Confirms the general pattern once more: heuristic as floor, hybrid learned+search as ceiling. |
| **Rock-Paper-Scissors-style opponent-modeling research** | Effective adaptive play against varied opponents came from *mixtures* of simple models (e.g., several Markov chains of different memory lengths) with a meta-selector switching based on recent opponent behavior, rather than either a single static strategy or a single learned predictor. | Relevant to §4: cheap, simple opponent-reactivity (not deep opponent prediction) is where the real value is, and it composes well with an otherwise heuristic base agent. |

**Where the analogy breaks down.** None of Halite, Lux AI, Kore Fleets, or Hungry Geese
have anything resembling Kaggriculture's shared, persistent, price-elastic market with
asymmetric supply/demand curves, town-driven demand growth, or a second live economic
actor co-consuming the same finite-elasticity market. Those games are spatial
resource-collection/combat problems; Kaggriculture bundles a spatial/logistics problem
(§3, tile routing) with a genuine market-microstructure problem that has no close
Kaggle-simulation precedent. Kaggle's "Santa" series (packing/routing optimization) is
closer in spirit to the logistics half, but those are single-agent constrained
optimization with no adversarial economic component at all. The market-timing analysis
in §3–§4 is therefore derived directly from Kaggriculture's own price function and
turn-processing order, not from precedent — precedent's contribution here is mainly:
*don't over-invest in full RL or full search; a well-designed hybrid heuristic is the
historically-winning shape of solution for this genre of competition.*

---

## 3. Decomposing the Decision Problem

### Land/tile allocation — simple rule, no joint optimization needed

`BUY_LAND` costs a strictly increasing $1k → $2k → $4k for each of 3 additional
quadrants. This is a payback-period calculation against your current
profit-per-tile-per-day, recomputed periodically — it doesn't need to be solved jointly
with crop selection or market timing beyond feeding it your current average tile
profitability as an input. A simple ROI-threshold rule suffices.

### Watering/feeding scheduling — simple rule *plus* a real routing problem

The care rules themselves are trivial per-tile: water once/day (idempotent — repeat
waterings are a no-op), feed once/day. But **the farmer and each hired hand get exactly
one action per turn, 24 turns/day**, and every growing tile needs to be visited and
watered *every single day* or it dies. At small scale (25 tiles, one farmer) this is
easy; at full land (100 tiles across 4 quadrants) with several hired hands, covering
every tile's daily watering/feeding requirement within the day's 24-turn budget becomes
a real vehicle-routing problem — this is the one part of "tile management" actually
worth a lightweight search/optimization pass (e.g., greedy nearest-uncared-for-tile
walk, or a cheap TSP heuristic per unit), even inside an otherwise pure-heuristic
architecture. The stakes for getting this wrong are asymmetric and severe: **a plant's
`consecutive_unwatered` counter starts at 1 on the planting day itself**, so missing
water on a newly-planted tile even once already puts it one skipped day away from
becoming a `WEED` at the start of the next day, with no recovery — a routing miss isn't
a delayed harvest, it's a total loss of the seed cost. Animals are more forgiving
(`consecutive_unfed` starts at 0 on placement day) but are also **more expensive in
action-turns**: `FEED` reads only from the acting unit's own inventory, never the shed
directly, so feeding an animal costs at minimum a `PICKUP WHEAT` turn plus a `FEED` turn
(two action-turns), versus one `WATER` turn for a plant. This is a concrete, mechanic-derived
reason to weight the farmer's own limited turns toward plants and assign animal
duty to hired hands once hands are affordable, rather than treating crop and animal
care as interchangeable in a routing plan.

### Crop/animal portfolio selection — needs live market state, not deep lookahead

Portfolio choice should be informed by *current* price/inventory (state-dependent —
e.g., wheat sells for $45 at `I0 − T` scarcity vs. $20 at `I0 + T` glut per the price
table, a 2.25x swing) but this doesn't require search: it requires reading
`obs["market"]["prices"]` and `obs["market"]["inventory"]` each turn (both are public,
unconditionally visible, every turn) and biasing planting decisions toward whichever
crop currently sits on the favorable side of its curve. This is a live-state-reactive
rule, not a lookahead problem.

### Hand-hiring economics — simple, local, decoupled

`HIRE` cost follows `farmHandCostMult * fib(n)` within a day (1, 1, 2, 3, 5, 8, 13, …),
resetting daily; a hired hand disappears at end of day and must be re-hired. This is a
same-day, self-contained ROI comparison: does the marginal hand's 24 turns of
watering/harvesting/planting coverage exceed its fib-scaled cost? Diminishing returns
make the cutoff computable independently of the rest of the strategy — no joint search
needed.

### Market timing / selling — the one subproblem that genuinely needs more than a static rule

This is where the price function's documented asymmetry matters directly:

- **Premium goods crash hard on oversupply.** Melon uses `sq` above target with
  `above_target = 3.60` — from the table, `P(I0) = $250` collapses to `P(I0+T) = $1`
  at just `T = 300` units past equilibrium, and stays at the $1 floor through `I0+2T`.
  Wool (`above_target = 3.20`) and strawberry/milk (`above_target = 1.60`) show the same
  pattern at smaller scale. Dumping a large one-shot harvest of any of these instantly
  destroys most of its value.
- **Wheat and carrot behave oppositely and don't need this care.** Wheat "panics on
  scarcity, absorbs gluts" (`below_func = sqrt` at 0.80, `above_func = log` at only
  0.20) — even `I0+2T` only drops price to $19 from a $25 base. Carrot inverts this
  (mild scarcity reaction, `above_target = 0.70` sqrt). These are safe to sell in bulk
  the moment they're in the shed.
- **The shared, one-unit-at-a-time concurrent order processing** (per
  `kaggriculture-how-to-play.md`, "Selling to the Market") means your realized price for
  a batch depends on what the opponent submits the *same* turn — a source of
  irreducible short-horizon stochasticity that a static per-turn threshold can't fully
  capture, but that a **reactive, re-checked-every-turn batch-size rule** handles well:
  cap sell batch size relative to current distance from `I0` on the steep side of each
  resource's specific curve, and spread premium-good sales across multiple turns/days
  rather than issuing one large `SELL` order. Note also that `SELL` reads from the
  **shed only**, never inventory — harvested premium goods typically only become
  sellable after the automatic end-of-day inventory→shed transfer (or a manual
  `PICKUP`→`DROP` cycle), which already imposes a natural daily batching cadence that
  this reactive rule should lean into rather than fight.
- **Where real lookahead earns its keep** is a narrower question than "when to sell
  anything": specifically, deciding whether to liquidate a maturing premium-crop batch
  now versus let the price partially recover, weighed against that crop's own decay
  clock (`max_lifespan_step` — one-time crops decay starting 1 day after `max_yield_day`,
  losing 1 unit of yield every other turn until gone). This is a genuinely path-dependent,
  few-days-horizon decision worth a small hand-rolled forward projection (§1, §5) — but
  it is a narrow, bounded add-on to an otherwise reactive market layer, not a
  justification for search everywhere.

**Summary decomposition:** land sizing, hand hiring, and day-to-day watering/feeding are
independent, simple-rule problems. Tile *routing* (not tile care logic itself) is a
genuine local optimization problem worth a lightweight algorithm. Crop/animal portfolio
selection is a reactive-to-live-state rule, not a lookahead problem. Premium-good
sell-timing is the one place a bounded, narrow lookahead is justified by the actual
price function's convexity — and even there, a well-tuned reactive batching rule
captures most of the value before any lookahead is added.

---

## 4. Exploiting the Shared Market and Opponent Modeling

**The market state you observe already aggregates the opponent's behavior — for free.**
`obs["market"]["inventory"]` and `obs["market"]["prices"]` reflect the combined effect
of both players' buy/sell orders and town consumption; a heuristic that reacts to *live*
price/inventory levels is therefore already implicitly opponent-aware without any
explicit inference step. This is the single biggest reason not to over-invest in
opponent modeling for v1: you get most of its value passively, just by reading fields
the observation already hands you every turn.

**Explicit opponent state is also more visible than it might seem, and cheap to use.**
The `farms` array in the observation is described as "public per-player state, indexed
by player id (shared)" — this includes **both players' `money`, `tiles` (crop layout),
`farmer`/`hands` positions, and `unlocked_quadrants`**, unconditionally, every turn. Only
`private` (shed contents, seed counts, unit inventories) is hidden per-player. Two
concrete, cheap uses of this follow directly from the FAQ's scoring rule
("only win/loss/tie matters, coin margin doesn't"):

1. **Portfolio tiebreak.** Reading `obs["farms"][opponent]["tiles"]` once per day and
   mildly down-weighting planting decisions toward whichever premium crop the opponent
   already has heavily planted reduces your exposure to a glut you didn't cause but will
   still suffer from. This matters specifically for premium goods (steep `above_target`)
   and is nearly irrelevant for wheat, which "absorbs gluts" regardless of who's selling.
2. **Endgame risk dial.** Because `obs["farms"][*]["money"]` is a live, public scoreboard
   and only the final win/loss/tie outcome affects rating (not margin), the agent can
   directly compare its own money to the opponent's in the closing turns (e.g., from
   day ~27 onward) and shift posture: if leading, prioritize banking money and halt
   speculative new plantings/land purchases — remembering that **unsold inventory does
   not count toward the final total, only banked money does** — since a leading position
   only needs to be protected, not extended. If trailing, accept more variance (faster
   harvest cycles, larger land bets). This is a cheap, mechanically-grounded way to
   directly optimize the thing the rating system actually rewards (consistent win/loss
   outcome), rather than optimizing raw expected coin total, which the rating system is
   explicitly indifferent to.

**Verdict:** full predictive opponent modeling (trying to forecast the opponent's
*future* moves, à la classical game-theoretic exploitation) is not worth building for
v1 — the reactive-to-live-market-state heuristic already captures most of its value for
free, and the precedent in §2 (RPS opponent-modeling research) suggests the payoff from
simple reactivity dominates the payoff from deep prediction anyway. The two mechanisms
above (portfolio tiebreak, endgame risk dial) are cheap enough — a handful of comparisons
against already-public fields — that they belong in v1 regardless, not deferred as a
"v2 opponent-modeling feature."

---

## 5. Concrete Recommendation

### v1 (MVP): pure heuristic, five layers, no search, no ML

1. **Per-tile/per-unit care loop with routing.** Greedy nearest-uncared-for-tile walk
   for the farmer and any hired hands each turn; water/feed anything not yet done today;
   harvest anything past its yield threshold; plant when standing on an empty tile with
   seed available. Remember: a missed watering on a plant is unrecoverable from planting
   day 1 onward — routing correctness here is not optional polish, it's the difference
   between a live crop and a dead one.
2. **Reactive market layer.** Every turn, read `obs["market"]["prices"]` and
   `["inventory"]`; cap sell-batch size per resource relative to its own `T`/`above_target`
   from the price table (tight caps for melon/wool/strawberry/milk, loose caps for
   wheat/carrot/tomato/egg); prefer selling on the favorable side of each resource's
   curve when choosing what to plant next.
3. **ROI-threshold rules** for `HIRE` (marginal fib-scaled cost vs. marginal daily
   coverage value) and `BUY_LAND` (payback period from current profit/tile/day).
4. **Portfolio tiebreak** against `obs["farms"][opponent]["tiles"]`, checked ~once/day.
5. **Endgame risk dial** from roughly day 27 onward, comparing `obs["farms"][me]["money"]`
   vs. `obs["farms"][opponent]["money"]` (both public) to decide between banking
   conservatively or taking on variance.

This architecture is cheap enough that per-turn latency is not a realistic risk —
verify it empirically against the pre-submission checklist (`env.run` full 720-turn
episode, no `actTimeout` violations) but do not expect it to be close to the 1s budget.

### Decision boundary → escalate to shallow search

**Trigger:** v1 is beating `starter` ≥60% of the time consistently (per `CLAUDE.md`'s
own checklist) but losing value specifically on premium-good sell timing — verify this
by comparing realized average sell price per resource against the theoretical `I0`-price
in replay logs. **Then**, add a narrow, bounded lookahead (1–3 day horizon, a handful
of candidate sell schedules for the specific maturing batch) using a small hand-rolled
economic projection — *not* the real `kaggriculture.py` engine stepped repeatedly
in-loop; benchmark that engine's per-step cost first if you're ever tempted to use it
as a forward model, since it's not designed for that access pattern. This stays scoped
to the sell-timing decision only — do not generalize it into full-board search; §1 and
§3 both argue the rest of the decision space doesn't need it.

### Decision boundary → escalate to a learned component

**Trigger:** only after the v2 lookahead is implemented and benchmarked, if logged
self-play (v2 vs. v1 vs. `starter` vs. `random`) shows the hand-tuned lookahead is
demonstrably leaving value on the table that a smarter leaf-scoring function would
capture. **Then**, train a small regression model (state features → realized
final-money-delta or win probability) on those logs and use it only to *score the
leaves* of the same shallow lookahead from v2 — not as a standalone policy, not via
self-play RL from scratch. This mirrors the pattern that actually won Halite, Lux AI
Season 2, and Kore Fleets (§2): heuristic scaffolding with a learned component bolted
onto the one place it earns its keep, never a learned system replacing the scaffolding
outright. Given the top-10 prize band pays identically, this tier is a stretch goal for
extra rating headroom, not a requirement — do not treat it as blocking a first
competitive submission.

### Explicitly do not build, for v1 or v2

- **Full minimax/MCTS over the raw action space.** Structurally blocked by hidden
  opponent `private` state (§1), independent of compute budget.
- **Self-play RL from scratch as the primary architecture.** Precedent (§2) shows this
  path is expensive and rarely wins outright without heavy auxiliary engineering
  (imitation learning, architecture search) that isn't schedule-compatible with a
  September 23, 2026 deadline [**corrected 2026-08-11**: the actual Final Submission
  Deadline is September 30, 2026 — `docs/spec.md` §1 — which does not change this
  conclusion] for a project starting from zero bots to imitate.
- **Predictive opponent-behavior modeling.** The live shared market already gives most
  of this value for free (§4); the two opponent-aware mechanisms worth building (portfolio
  tiebreak, endgame risk dial) are cheap enough to fold directly into v1.
