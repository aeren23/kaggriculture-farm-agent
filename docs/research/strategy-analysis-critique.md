# Kaggriculture Strategy Analysis — Adversarial Review

> Adversarial review of `docs/research/strategy-analysis.md`, per the debate brief.
>
> **Method note — this review is grounded in the reference engine, not the summary docs.**
> I installed `kaggle-environments` and read
> `kaggle_environments/envs/kaggriculture/kaggriculture.py` (1,063 lines) in full, then
> benchmarked it and unit-tested the yield/market mechanics directly. Several
> load-bearing claims in `docs/game/kaggriculture-how-to-play.md` — and therefore in the
> original analysis, which trusted them — turn out to be wrong or seriously misleading.
> All numbers below are measured or computed from the engine, not inferred from the
> summary tables. Benchmarks ran on this 12-core dev machine; Kaggle-hardware figures are
> extrapolated with an explicit slowdown factor and labelled as such.
>
> Live web research on the competition forum/notebooks remains unavailable (Kaggle pages
> are JS-rendered and return only titles), same limitation the original noted. Precedent
> claims were re-verified against static sources where possible — see §4.9.

---

## 1. Executive Verdict

**The original's v1 recommendation survives as a starting point, but its reasoning is
wrong in two places that matter, and its crop-portfolio advice is actively harmful and
must be replaced.** Build the heuristic v1 — that call was right, for the wrong reasons.
But the claim that search is "structurally blocked" by hidden information is incorrect on
both halves: hidden information is nearly irrelevant here, *and* the engine is fast enough
for real search. I measured the full-board forward model at **0.129 ms/step (7,782
steps/sec)**; even assuming Kaggle's hardware is 8x slower, that is ~973 engine steps
inside a 1-second action budget, or ~41 full-day rollouts per turn. Search is not blocked;
it is cheap, and the escalation to it should come much sooner and cover much more of the
decision space than the original proposed. The deeper structural fact both documents
missed is that **the two players farm physically separate boards** — `interpreter()` only
ever applies player `i`'s actions to `farms[i]`, and the sole shared mutable state is the
market and town. This is not an adversarial game tree at all; it is single-agent planning
against an exogenous price process, which is why minimax/ISMCTS are the wrong tools (not
because they're too expensive). Most importantly, the original's crop guidance is built on
a misreading of the docs: **tomato and strawberry are capped at 4 units of lifetime
production**, **melon has zero shop demand**, and **egg is mathematically un-crashable** —
so the portfolio should center on geese, not on the "premium goods" framing the original
used. Finally, RL should not start now: not primarily for schedule reasons, but because
with a 0.13 ms forward model on an essentially single-agent problem, direct search
dominates learning a policy on both development cost and expected strength.

---

## 2. Question 1 Verdict — Hidden Information and Search Viability

### Verdict

**The original reached the right conclusion ("don't build minimax") from reasoning that is
wrong twice over, and the wrong reasoning caused it to under-recommend search by a wide
margin.** Specifically:

1. **"Computationally unrealistic" is false.** Measured, not assumed — see §2.2.
2. **"Structurally blocked by hidden information" is false.** Hidden information is a
   minor issue here. The real reason minimax is wrong is that **there is no adversarial
   interaction to search over** — see §2.1.
3. **The middle ground is far larger than the original allowed.** Rollout-based planning
   over your own farm is affordable and should be v2's centerpiece, not a narrow
   sell-timing bolt-on — see §2.3.

### 2.1 The decisive structural fact: the farms are physically separate

Neither document states this, and it changes the entire framing. From `interpreter()`:

```python
_apply_unit_action(obs0.farms[i], s.observation.private, 0, _allowed(farmer_action), ...)
```

Player `i`'s unit actions are applied only to `obs0.farms[i]`. There is no action in the
entire engine — I checked every branch of `_apply_unit_action` — that lets one player read
or mutate the other's tiles, units, shed, or money. `_new_farm` is instantiated per player.
The only shared mutable objects in the whole simulation are `obs0.market` (a 9-item
inventory and price vector) and `obs0.town`.

So the opponent is not an adversary in the game-theoretic sense. You cannot block, attack,
race for a contested tile, or deny them anything except *market headroom*. **The opponent
enters your decision problem exclusively as an exogenous influence on nine numbers.**

This is why minimax and ISMCTS are the wrong tools — and it is a much stronger argument
than the original's. Adversarial search exists to answer "what will they do to me?" Here
the answer is structurally "nothing, except move prices." And prices are **directly
observable every turn** in `obs["market"]`, with the opponent's *tile layout* — which is
public, per `farms` being shared — giving a strong forward signal on their future supply.
You do not need to infer a hidden action; you can read the consequence directly.

### 2.2 Determinization / ISMCTS: affordable, but solving a problem that doesn't exist

The brief asks specifically whether determinization or ISMCTS would be computationally
realistic. **Yes, comfortably — and that's not the reason to skip them.**

Measured forward-model cost, calling `interpreter()` directly (bypassing `env.run()`'s
per-step deepcopy and JSON logging, which is what inflates the naive measurement):

| Scenario | ms/step | steps/sec | 24-turn day rollout | 720-turn full game |
|---|---|---|---|---|
| Near-empty board | 0.048 | 20,794 | 1 ms | 0.03 s |
| **Full board** (100 tiles planted, 15 hands, both players) | **0.129** | **7,782** | **3.1 ms** | **0.09 s** |

Extrapolated to Kaggle's 1.6 vCPU with a deliberately pessimistic slowdown:

| Assumed slowdown | steps/sec | Engine steps per 1s action budget | Day-rollouts per turn |
|---|---|---|---|
| 3x | 2,594 | 2,594 | 108 |
| 5x | 1,556 | 1,556 | 65 |
| 8x | 973 | 973 | 41 |

Branching cost is also cheap: `deepcopy` of both fully-populated farms is 0.39 ms.

So even at 8x slowdown you could run a **full 720-turn game rollout in ~0.75 s**, or ~41
one-day rollouts per turn. ISMCTS with a few hundred determinizations per decision is
genuinely affordable here. The original's caution that the engine "is not designed for
repeated fast forward-stepping in an inner loop and should be benchmarked" was the right
instinct — but the benchmark comes back strongly positive, and the original then used the
unbenchmarked worry as grounds to rule search out.

The reason to skip determinization is therefore not cost. It is that **determinization
buys almost nothing**. What is actually hidden is `private`: shed contents, seed counts,
and unit inventories. Sampling plausible values for those tells you almost nothing you
need, because the opponent's effect on you is mediated entirely through prices, and you
observe prices exactly. The one genuine blind spot is endgame shed inventory (§4.4), and
that is better handled by a bounded estimate — the shed holds at most 100 items,
`shedCapacity` — than by a sampling machine.

### 2.3 The middle ground the original underweighted

Because the problem is single-agent with an exogenous price process, the right escalation
is not adversarial search but **stochastic single-agent planning**, and it can cover far
more than sell timing:

- **Whole-day plan rollout.** Enumerate a handful of candidate day-plans (crop mix, hire
  count, sell schedule, unit-to-region assignment), roll each forward 1–3 days through the
  real engine with a frozen or simply-extrapolated price path, and pick the best by
  final-money delta. At ~41–108 day-rollouts per turn on Kaggle hardware, this fits.
- **Unit routing.** The original correctly identified routing as a real optimization
  problem, then filed it under "lightweight algorithm." Given the measured budget you can
  afford to *evaluate* candidate routings by simulation rather than trusting a greedy
  heuristic — worth doing because routing failures are unrecoverable (a missed watering
  kills the plant outright).
- **Hand-hiring timing.** Simulatable directly: roll forward a day with `n` and `n+1`
  hands and compare. No lookahead-vs-heuristic judgement call needed.

One important engineering note that makes all of this practical: the 36x gap between the
`env.run()` figure (4.7 ms/step) and the raw `interpreter()` figure (0.129 ms/step) is
entirely `env.run()`'s bookkeeping. Any search must call `interpreter()` on a copied state
directly. Building the agent so that its own state representation can be fed to the real
engine is a v1 design decision with a v2 payoff — worth doing up front.

---

## 3. Question 2 Verdict — RL Training Feasibility

### Verdict

**Do not start RL now, and probably not at all. Not primarily because of the schedule —
because on this specific problem, search strictly dominates it.** The brief's hypothesis
that the environment would be the throughput bottleneck is **wrong** (measured below), so
GPU access is not wasted for the reason suggested — but the conclusion still holds, for
different and stronger reasons.

### 3.1 Bottleneck (a), wall-clock training time: not a bottleneck

The environment is genuinely fast. At 7,782 steps/sec on a full board, a complete 720-turn
self-play episode costs **0.09 s of pure simulation** on one core. This machine has 12
cores. Ignoring policy inference, that is on the order of **10⁵–10⁶ episodes/hour** of raw
environment throughput. Even derating heavily for a policy network in the loop and for
imperfect parallel scaling, a multi-million-episode training run is days, not weeks. The
environment is not what would stop you, and a CUDA box plus batched inference across
parallel envs would keep it that way.

### 3.2 Bottleneck (b), engineering/design risk: this is the real blocker

The action space is the problem, and it is severe. Every turn the agent must emit:

- one farmer action, from ~15 op types, several of which take arguments (`PLANT <crop>`,
  `PICKUP <item> [n]`, `PLACE <item> [n]`);
- **one action per hired hand**, where the hand count is variable and can reach 10–15;
- an **ordered list** of up to `maxMarketOrdersPerTurn` (10) market orders, each with an
  op, an item, and a quantity.

That is a variable-cardinality, structured, mixed discrete-and-parametric action space with
an ordering-sensitive component. This is the same class of problem that made Lux AI Season
2's RL entries expensive — and the one entry that placed well there (FLG, 4th) needed
imitation learning, architecture search, transfer learning, and dedicated performance
engineering stacked together. That is not a ~7-week project (today is 2026-08-06; the
code-submission deadline is 2026-09-23 [**corrected 2026-08-11**: the actual Final
Submission Deadline is 2026-09-30 — `docs/spec.md` §1 — a week later than assumed here,
which does not change the conclusion]), and it is not a project worth starting when a
cheaper method is available.

### 3.3 The sparring-partner proposal: sound reasoning, wrong bottleneck

The proposal — train against heuristic v1 rather than cold-start self-play — is
**better-founded here than in most games, and I want to give it credit before rejecting
it.** Because the farms are separate (§2.1), the opponent is not a source of
non-stationarity in your own state transitions; it only perturbs a price vector. Training
against a fixed heuristic would therefore transfer to ladder play far better than the
usual self-play-vs-fixed-opponent argument suggests. The idea is correct on its own terms.

**But it fixes the wrong bottleneck.** Cold-start was never the binding constraint;
action-space encoding is, and a sparring partner does nothing about that. Worse, the same
property that makes the sparring-partner idea sound — that the opponent is nearly
irrelevant to your dynamics — is precisely what makes **planning** attractive, because a
near-single-agent problem with a 0.13 ms forward model is one you can simply *search*
rather than learn a policy for.

### 3.4 What would change this verdict

Start RL only if all three hold: (1) a search-based v2 is already submitted and validated;
(2) it demonstrably plateaus below a top-10 rating; and (3) profiling shows the gap is in
*evaluation quality* rather than plan enumeration. Even then the correct move is a
**learned value function** — state features → expected final money, regressed on logged
rollouts, used to truncate rollouts early — not a learned policy. Scalar output, tiny
network, trivially fast on CPU, and it sidesteps the action-space problem completely.

---

## 4. Additional Findings

### 4.1 The crop-portfolio advice is wrong and must be replaced (highest-severity finding)

The original's portfolio reasoning inherits three errors from the summary doc. I verified
all three against the engine.

**(a) "Ongoing" crops are capped at 4 units of *lifetime* production.** The summary table
lists tomato as "Ongoing / every day / Max Yield 4," which reads as 4 per day indefinitely.
In `_daily_refresh_plants`:

```python
production_count = days_since_first // interval + 1
if production_count > cd["max_yield"]:
    continue
```

`max_yield` is a lifetime production counter, not a rate. I simulated both crops always
watered and harvested daily so the held-cap never binds:

| Crop | First yield | Lifetime units | Seed | Gross revenue at base |
|---|---|---|---|---|
| Tomato | day 8 | **4** | $50 | ~$240 |
| Strawberry | day 10 | **4** | $100 | ~$480 |

Tomato occupies a tile for ~12 days to return 4 units. **Both are traps.** The original
recommended treating strawberry as a premium good to be carefully batch-sold; in reality
you can barely produce enough for batching to matter.

**(b) Animals have no lifetime cap, and `CARE` is worth far more than the doc implies.**
`_daily_refresh_animals` has no `production_count` check — animals produce indefinitely
while fed. Measured over 30 days:

| Animal | Fed only | Fed + `CARE` daily | Multiplier |
|---|---|---|---|
| Goose | 27 | **56** | 2.1x |
| Cow | 12 | **39** | 3.3x |
| Sheep | 9 | **38** | 4.2x |

Note also a **documentation error**: `how-to-play.md` states `pending_care_bonus += 2`; the
engine does `+ 1`. The banked bonus is consumed on a fed production day, so longer-interval
animals accumulate more between productions — which is why sheep benefit most.

**(c) Market absorption differs by orders of magnitude, and melon has no shop demand.**
Computed from `SHOPS` and `market_price` directly:

| Product | Shop demand/day (all 8 unlocked) | Units of oversupply to reach the $1 floor |
|---|---|---|
| Wheat | 30 | **Un-crashable** (>20,000,000) |
| Egg | 12 | **Un-crashable** (>20,000,000) |
| Carrot | 18 | 842 |
| Tomato | 12 | 529 |
| Melon | **0 — no shop demands melon** | 158 |
| Milk | 18 | 76 |
| Strawberry | 24 | 62 |
| Wool | 12 | 59 |

Wheat and egg use `above_func: "log"` with `above_target: 0.20`, which makes their glut
curves effectively flat — egg holds ~$38 even after 800 cumulative units sold. Melon
appears in no entry of `SHOPS`; its only sink is the town center (2/day, rising to 4 after
day 10 and 8 after day 20 — roughly 140 units across the whole season) [**corrected
2026-08-11**: those rates are the package default `townCenterSellInterval: 12`; the live
competition runs **24**, halving absorption to **~70 units/season** — see
`agent-design.md` §6.8. The argument below is unaffected in direction; melon is simply a
smaller bounded prize than stated here].

Cumulative revenue from selling N units into an untouched market:

| Product | N=25 | N=50 | N=100 | N=200 | N=400 |
|---|---|---|---|---|---|
| Melon | $6,202 | $12,098 | **$21,721** | $26,527 | $26,727 |
| Egg | $1,151 | $2,244 | $4,371 | $8,510 | **$16,559** |
| Wool | $4,715 | **$7,655** | $7,969 | $8,069 | $8,269 |
| Strawberry | $2,424 | $3,648 | $3,847 | $3,947 | $4,147 |
| Carrot | $782 | $1,482 | $2,738 | $4,832 | $7,853 |
| Wheat | $577 | $1,127 | $2,193 | $4,293 | $8,313 |

**Recommendation — replace the portfolio guidance with:**

- **Geese/eggs are the core engine.** Un-crashable price, uncapped production, 56
  units/animal/season with `CARE`. This is the only product that scales indefinitely.
- **Melon is a bounded prize worth racing for.** The first ~100 units are worth ~$21.7k;
  units 200–400 are worth ~$200 total. Take a *position* (roughly 10–20 tiles), not an
  all-in bet, and harvest-and-sell early.
- **Wool: one or two sheep, opportunistically.** First ~50 units ≈ $7.7k, then nothing.
- **Wheat: grow it, mainly as goose feed.** Each goose eats 1 wheat/day; buying instead
  drains market inventory and pushes wheat's steep scarcity curve (`below_target` 0.80,
  `sqrt`) against you.
- **Skip tomato and strawberry** except as marginal tile filler.

### 4.2 `starter` is a near-worthless benchmark, and CLAUDE.md's milestone should change

Measured over 5 episodes each (starting money is $3,000):

| Matchup | Mean final money |
|---|---|
| `starter` vs `pass` | 3,504 / 3,000 |
| `starter` vs `random` | 3,499 / 18 |
| `starter` vs `starter` | 3,502 / 3,502 |

`starter_agent` is a single-tile carrot loop that nets **+$504 across an entire 30-day
season**, and `pass` ends exactly where it started. Per §4.1, a competent agent should
clear several tens of thousands. CLAUDE.md's pre-submission gate — "beats starter at least
60% of the time" — is satisfied by almost anything that farms more than one tile, and is
therefore not evidence of competitiveness.

**Recommendation:** keep the `starter` check as a smoke test, but add an *absolute*
economic gate. Something like "final money ≥ $25,000 against `starter`" is far more
informative than the win rate, and `starter` vs `starter` being a deterministic tie at
3,502 makes it a clean regression baseline.

### 4.3 The v1 priority loop does break down at scale — but hiring is the fix, and it's cheap

The brief asks whether the priority-ordered loop survives scaling. It survives, but only
with aggressive hiring, and the original's treatment of hiring as a routine ROI question
understates how lopsided the economics are.

`_hire_cost` is `mult * _fib(n)` with `_fib(0)=1`, resetting daily, so the *n*-th hand of
the day costs 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, …

| Hands hired | Cumulative daily cost | Extra actions/day |
|---|---|---|
| 5 | $12 | 120 |
| 8 | $54 | 192 |
| 10 | $143 | 240 |
| 12 | $376 | 288 |
| 15 | $1,596 | 360 |

Watering 100 tiles costs ~100 `WATER` actions plus ~100 moves for a serpentine walk, so a
fully-planted board needs roughly 200+ actions/day against 24 per unit. Ten hands (240
extra actions for **$143/day**) is overwhelmingly correct; the curve turns sharply against
you past ~12. Two secondary constraints the loop must respect: `HIRE` is a *market order*,
so at most 10 hires fit in one turn (`maxMarketOrdersPerTurn`), and `_spawn_hand` places
hands on the four shed-access tiles at the board centre — including tiles in
**locked quadrants**, which hands must walk out of before doing anything useful. Travel
overhead is real: a hand working a far corner loses ~9 of its 24 actions to walking.

### 4.4 The "endgame risk dial" is unsound as specified — replace it with a liquidation race

This is the original's most confidently-stated opponent-aware mechanism, and I think it is
wrong in three ways.

1. **The money comparison it keys off is a biased signal.** `farms[opp]["money"]` is
   banked money only; the opponent's shed is in `private` and is hidden. An opponent
   holding 100 melons looks poorer than they are. The bias is bounded — `shedCapacity` is
   100 items — but at melon or wool prices that is a five-figure blind spot.
2. **It inverts the actual endgame incentive.** Unsold inventory is worth nothing at the
   end (`reward = farms[player]["money"]`), so *both* players face a forced liquidation
   before the final turn. For any good with a steep `above_target`, whoever sells second
   sells into a crashed market. The correct endgame behaviour is therefore to **liquidate
   premium inventory early, ahead of the opponent's forced dump** — the opposite of
   "hold and bank conservatively."
3. **It conflates risk management with pipeline deadlines.** "Halt speculative plantings
   when leading" is wrong framing: a crop harvested and sold before the end is pure profit
   regardless of who is ahead. What actually binds is the harvest-to-cash pipeline. Stop
   planting anything whose `first_yield_day` cannot complete in time — that is a *deadline*
   rule computable from `CROPS`, not a risk posture.

**Recommendation:** delete the risk dial. Replace with (a) a per-crop planting cutoff
derived from `first_yield_day` and the remaining day count, and (b) a premium-goods
liquidation schedule that front-runs the endgame, informed by the opponent's *public tile
layout* — you can see their standing melon crop and its `yield_units` and estimate when
their supply hits the market.

### 4.5 Melon is the one place opponent modelling genuinely pays

The original concluded opponent modelling is low-value because the shared price already
aggregates it. That is right for steady-state trading and wrong for melon specifically.
Melon has ~158 units of total headroom shared between both players, a 10–12 day lead time,
and a commitment that is **publicly visible in `farms[opp]["tiles"]` the moment they
plant**. If both players commit ~26 tiles, they split ~$26.7k instead of one capturing
~$21.7k. That is a genuine, observable, high-stakes commitment game with a long enough
lead time to react to — the strongest case for opponent-awareness in the game, and it
deserves more than the "portfolio tiebreak, checked once/day" the original allotted.

### 4.6 `weedSpawnChance` — real, but correctness-only

Confirmed in `_spawn_weeds`: each **empty** unlocked tile independently rolls 0.005 at
end-of-day. At 100 tiles with ~50 empty, that is ~0.25 weeds/day, order ~7 per season.
Strategically negligible, as the original implicitly assumed. But it is a **correctness**
requirement it never mentions: a `{"kind": "WEED"}` tile is not `None`, so `PLANT` silently
no-ops on it (`if tile is not None: return`), and clearing it costs a `DIG`. An agent that
only checks `tile is None` before planting will quietly leak tiles all game. Note also that
weeds are the failure mode for *both* death paths — unwatered plants and decayed plants
both become weeds — so this code path gets exercised constantly.

### 4.7 Same-turn `DROP` → `SELL` works — the original assumed a latency that doesn't exist

The original states that harvested goods "typically only become sellable after the
automatic end-of-day inventory→shed transfer," and builds a daily batching cadence around
it. But `interpreter()` applies all unit actions *before* `_process_market()`. So a unit
standing shed-adjacent can `DROP` (or `PLACE <item> n`) on turn *t* and the same turn's
market queue can `SELL` those units immediately. There is no forced overnight delay. This
matters: it makes intraday sell-timing genuinely controllable, which is exactly what the
premium-goods batching strategy needs.

### 4.8 `shedCapacity` is a hard throughput constraint the original never costs

`shedCapacity` (100) is a cap on the **total** across all items — `sum(shed.values())` — and
it gates more than end-of-day drops: `BUY_PRODUCT` and `BUY_ANIMAL` both **fail outright**
when the shed is full, and `_drop_inventories_to_shed` **silently discards** overflow. A
mature farm producing 30+ units/day with geese and wheat in the shed can jam this, and the
failure is invisible. Selling must be continuous, not merely well-timed.

### 4.9 Precedent claims: substantially accurate, with one conflation

Re-verified where static sources allowed:

- **Lux AI Season 2 — confirmed.** The 4th-place entry is FLG's "Deep Reinforcement
  Learning with a Focus on Performance" (the Kaggle writeup URL and title state both the
  method and the placing). 1st place is `ryandy`, a Python agent. The organizers'
  characterization that the top 5 comprised rule-based agents in C++, TypeScript and Python
  plus one RL agent appeared verbatim in two independent search results. The original's use
  of this precedent is sound.
- **Kore Fleets — corroborated.** Imitation learning on ~200M state-action tuples drawn
  from top-5 leaderboard replays matches the public `khanhvu207/kore2022` description.
- **Halite — conflated, minor.** The original's table is headed "Halite (Two Sigma/Kaggle)"
  but the "best ML bot ranked #11" statistic comes from **Halite III** (halite.io, 2018), a
  different competition from Kaggle's Halite IV ("Halite by Two Sigma", 2020). The
  qualitative lesson is unaffected, but the attribution should be fixed.
- **Not verifiable.** The 1st-place Lux S2 method (rule-based vs. hybrid) — the writeup is
  on a JS-rendered Kaggle discussion page. Treat "top 5 were mostly rule-based" as
  organizer-reported rather than independently confirmed.

The bigger issue is not accuracy but **relevance**. Every one of these precedents is a
spatially adversarial game where units contest shared territory. Kaggriculture is not
(§2.1). The precedent supports "don't over-invest in RL," which the original used it for
correctly — but it should not be used to reason about search, because the reason search is
cheap here is structural to Kaggriculture and has no analogue in Halite or Lux.

### 4.10 One further risk to a top-10 finish

The measured baselines (§4.2) and the revenue ceilings (§4.1) together imply the field will
be separated primarily by **economic throughput**, not by tactical cleverness — at least
early. An agent that correctly runs ~10 geese with daily `CARE`, grows its own feed wheat,
and takes a measured melon position should clear tens of thousands while `starter` clears
$504. The competitive risk is therefore not being out-thought; it is **losing production to
silent no-ops** — a failed `FEED` because wheat was in the shed rather than the acting
unit's inventory, a `PLANT` onto a weed, a full shed discarding a day's harvest. Every
illegal action in `_apply_unit_action` is a silent `return`. CLAUDE.md's defensive-checks
rule is the single highest-value rule in the project; it should be enforced with an
assertion-and-log harness in local testing, not just followed by convention.

---

## 5. Revised Architecture Recommendation

The escalation path changes. v1 stands with a corrected portfolio; v2 is promoted from
"narrow sell-timing lookahead" to genuine single-agent planning; the learned tier is
demoted further.

### v1 (MVP) — heuristic, corrected portfolio

Same five-layer shape as the original, with these changes:

1. **Care loop with routing** — unchanged, and correctly identified as the highest-stakes
   correctness surface. Add explicit `WEED` handling (§4.6).
2. **Portfolio, replaced (§4.1):** geese-with-daily-`CARE` as the core engine; own-grown
   wheat as feed; a measured 10–20 tile melon position; 1–2 sheep opportunistically; skip
   tomato and strawberry.
3. **Continuous selling, not just batched (§4.8)** — shed pressure forces it. Exploit
   same-turn `DROP`→`SELL` (§4.7) for intraday timing on melon and wool.
4. **Aggressive hiring to ~10 hands/day (§4.3)** — $143/day for 240 extra actions.
5. **Melon-race detection** from `farms[opp]["tiles"]` (§4.5), replacing the generic
   portfolio tiebreak.
6. **Endgame liquidation schedule + per-crop planting cutoff (§4.4)**, replacing the
   endgame risk dial.

Build v1 so its state can be handed to the real `interpreter()` — that is what makes v2
cheap.

### v2 — single-agent rollout planning (promoted; escalate on schedule, not on a trigger)

The original gated search behind "v1 beats starter ≥60% and is demonstrably losing value on
sell timing." Given that the starter gate is nearly vacuous (§4.2) and the forward model is
30–100x cheaper than assumed (§2.2), **that trigger should be dropped**. Plan for v2 as the
intended competitive submission: enumerate candidate day-plans, roll each forward 1–3 days
through `interpreter()` on a copied state, score by money delta. Budget ~40 day-rollouts
per turn at a pessimistic 8x hardware derate. Benchmark against the 1s `actTimeout` on real
Kaggle hardware before trusting the derate.

### v3 — learned value function (optional, unlikely to be reached)

Only if v2 is submitted, validated, and plateaus below top-10, and profiling attributes the
gap to evaluation quality. Regress state features → final money on logged rollouts; use it
to truncate rollouts. Scalar output, small model, CPU-trivial.

### Do not build

- **Minimax / ISMCTS / determinization.** Not for cost — they are affordable (§2.2) — but
  because the farms are separate and the opponent's hidden state has almost no leverage on
  your optimal play (§2.1).
- **An RL policy over the raw action space.** Dominated by search on this problem
  structure, and the action-space encoding is not a 7-week job (§3).
- **Predictive opponent modelling in general** — with the single exception of melon-race
  detection (§4.5), which is cheap and reads public state.
