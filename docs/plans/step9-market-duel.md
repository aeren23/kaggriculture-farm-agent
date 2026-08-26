# Step 9 — The Market Duel: stop optimising our farm, start optimising the gap

**Created:** 2026-08-26 · **Author:** Claude Code
**Status:** planning only — no code written. Supersedes the production-side thrust of
`step8-close-the-field-gap.md` as the primary line of work; step 8's measurement
infrastructure and findings are inputs, not casualties.
**Revised same day** after user correction: the design brief is a **reactive structure**,
not a single universal rule. Specialised, opponent- and situation-keyed strategies are
first-class citizens of the policy library (§1.3), and whether general or specialised
policies win is treated as an open empirical question (§6), not decided in advance.
**Deadline:** 35 days to 2026-09-30.

---

## 0. The reframe, and why it is not a hunch

The current leaderboard #1 states the principle publicly: *optimise win probability
against the bots near your target rating, not mean coin totals.* This project's own
scoring analysis reached the same conclusion independently (`bench_h2h_winrate.py`,
"mean bank inverts h2h ordering").

**We have been agreeing with that in principle and violating it in practice.** Every
experiment in steps 7 and 8 searched the same space: *how do we grow more?* Not one
searched *how do we make them grow less?* — despite the market being the only shared,
mutable state in the game and therefore the only surface where the opponent can be
touched at all.

### 0.1 The number that makes this concrete

Decomposing measurements already taken (2026-08-25, RNG-matched harness) into **our**
bank change and **their** bank change — a decomposition never previously surfaced,
because only the combined margin was ever reported:

| opponent | change | our Δ | **their Δ** |
|---|---|---:|---:|
| `rancher_rita` | melon 20→12 | **−$8,751** | +$2 |
| `rancher_rita` | + reactive carrot | **−$12,006** | +$402 |
| `clone` | melon 20→12 | **−$199** | **+$629** |

Two facts fall out, and both indict the way we have been working:

1. **Against `rancher_rita` the coupling is essentially zero** (+$2 on an $8,751 change).
   That opponent cannot be hurt by anything we do to our own farm. **Every headline
   number in steps 7–8 was measured primarily against opponents like this** — so those
   experiments were structurally incapable of measuring anything but self-harm. We were
   running a duel benchmark in a regime with no duel in it.
2. **Against `clone` the coupling dominates.** Cutting melon costs us $199 and *gifts
   them* $629 — the margin swing is **76% their gain, not our loss**. The lever with the
   most authority over the scoreboard is the one we never pulled.

And the corollary the second row hands us for free: **if reducing our melon supply is
worth +$629 to a clone, then increasing or accelerating it should be worth roughly that
much *against* them.** That is a testable attack, derived from our own data, that no
prior workstream would have generated.

### 0.2 The largest effect this project has ever measured is already a market attack

`_preempt_shift` pulls scheduled sells *forward* so we hit the market before a
mirror-image opponent does. It is gated on `_clone_distance` — it only fires when the
opponent is behaving like us, i.e. exactly when both sides are racing to sell the same
goods into the same finite demand. Recorded effect (step 4, W-1):

> **clone win rate 16.7% → 87.5%**

Nothing on the production side has come within an order of magnitude of that. **We
already have proof that market timing beats farm optimisation, and we responded by
spending two further steps on farm optimisation.**

### 0.3 Why this lane is also the *cheap* lane

Three structural advantages, all measured this project, all pointing the same way:

- **Market orders are RNG-safe.** They never touch `tiles`, so `_spawn_weeds`'s draw
  count is unchanged and the shop-unlock sequence is bit-identical between arms
  (`shop-draw-rng-confound-2026-08-25.md`). **The confound that invalidated the entire
  W-B.1 series cannot occur here.** No patched harness needed, no integrity check to
  fail.
- **It does not touch the crew.** Six consecutive production attempts (W-B.1 strawberry,
  W-B.1 carrot, v2 carrot revs 1–4) all died on the same wall: the recorded route's
  crew and *positions* are saturated and load-bearing. Market orders consume no hand,
  no turn, no position.
- **The order queue has room.** The 10-slot/turn cap is near-full only at day
  boundaries; most turns carry 0–3 orders.

**The one lane with proven leverage is also the one lane with no measurement problem and
no capacity problem. That is not a coincidence to be admired — it is a plan.**

---

## 1. What we are actually building

Two deliverables, in this order. The bench comes first because **we currently cannot see
a win of this type even if we produce one.**

### 1.1 The Duel Bench — an instrument that measures damage, not just yield

The current harness reports our bank and the margin. That is not wrong, but it is not
enough, in three specific ways:

| gap | consequence | fix |
|---|---|---|
| **No decomposition.** Margin is reported as one number. | A −$12k margin move is indistinguishable from "we lost 12k" and "they gained 12k" — which demand opposite responses. | Report `our Δ` and `their Δ` separately on every row. |
| **No damage baseline.** We never measure what the opponent scores when we *aren't* attacking. | Cannot answer "did this hurt them?" at all. | Fix a reference arm per (opponent, seed); report `their_bank − their_reference_bank`. |
| **Wrong opponent population.** 5 of 6 benchmark opponents are decoupled from us. | Experiments run in a regime where the duel does not exist. | Weight the opponent set by *coupling*, measured, not assumed. |

**Design:**

- **Per-product revenue split for both seats.** The duel is fought product by product;
  a mechanism that wins melon and loses wool nets to noise unless we can see both. We
  already extract this (used in the `diag_del` analysis) — it needs to become a
  first-class harness output.
- **Coupling coefficient per opponent**, measured once and recorded: run a fixed
  perturbation (e.g. dump 50 melon on day 12) and record `their Δ`. Opponents with
  near-zero coupling are *retained but reported separately* — they are the
  "don't regress" guard rail, not the target.
- **Opponent set, expanded three ways:**
  1. **`clone`** — already known: 17 byte-identical instances in the live field, our
     single most attributable loss cause, and the highest-coupling opponent we have.
  2. **Replay-derived top-5 opponents.** We hold 71 real replays of the current top 5
     with full action streams. `agent_route` itself is a replay-reconstructed route, so
     the technique is proven in this codebase. **As benchmark opponents only** — the same
     boundary `CLAUDE.md` already draws for the reference-agents dataset: benchmark
     opponents, never a source of shipped behaviour.
  3. **Self-play against the currently-shipped build.** The only question a submission
     actually asks is "does the new one beat the old one?" We have never run it directly.
- **Headline metric stays win rate**, with margin as the tiebreak and `our Δ / their Δ`
  as the diagnostic. Elo does not pay for coins.

**Gate:** the bench is done when it can reproduce the §0.1 decomposition automatically
and rank opponents by measured coupling. Nothing in §1.2 ships on numbers from the old
harness.

### 1.2 The Reactive Core — a structure, not a single rule

> **Corrected 2026-08-26, and the correction matters.** An earlier draft of this section
> framed the brief as *"one general mechanism, not nine special cases."* That was an
> over-reading. **The invariant we actually need is *reactivity*; the policy content is
> deliberately left open.** Specialised strategies — keyed on opponent archetype, on town
> state, on game phase — may well turn out to beat a single universal rule, and we cannot
> know which in advance. **The framework must therefore host both, and let measurement
> decide.** Presupposing generality would be the same class of error as presupposing that
> a field mean is a valid static target (W-E) — assuming the shape of the answer before
> measuring it.

**The real gap is structural, and it has a number.** Our agent makes exactly one
strategic decision all game — the LOW/HIGH expert latch at step 168 (day 7) — and:

| | |
|---|---|
| shop unlocks by day 7 | **2 of 8** |
| information the decision is made on | **25%** |
| unlocks that happen *after* the decision, which it can never see | **6** (days 9, 12, 15, 18, 21, 24) |
| times the latch can be revisited | **0** — `expert` is set once and never re-evaluated |

**That is the whole thesis in one line: we commit permanently, on a quarter of the
evidence, to one of two prebuilt plans.** It is not that our policies are wrong — it is
that we have no structure capable of changing its mind.

**We already have a de-facto policy library; what is missing is the framework around
it.** The shipped agent contains at least four condition-gated behaviours:
`_e279_selected_expert` (keyed on YARN_STORE), `_v17_r5_counter` (keyed on an opponent
herd signature: sheep ≥ 4, cows ≤ 3), `_preempt_shift` (keyed on `_clone_distance`), and
`_v17_md_counter` (keyed on a static archetype table). These are real reactive policies
— but they latch, they never re-check, they share no situation model, and **nothing
arbitrates between them when they want the same scarce resource.**

**That last point is not bureaucracy — it is the direct fix for two documented failure
classes:**
- Step 7's S-1 and S-3 both measured **exactly $0** because another mechanism had
  already claimed the wool/melon they wanted. Invisible contention.
- v2's reactive carrot lost money because a hand it walked away was still *idle* but no
  longer *reachable* by `_v17_feed_guard`. Invisible contention, again — this time over
  position rather than product.

**Four components:**

1. **Situation model** (computed once per turn, shared by all policies). Our stock,
   tiles, crew positions, money; the market inventory and exact prices; town demand
   derived from live `unlocked_shops`; and — critically — **per-product `S_us` and
   `S_opp`**, the latter inferred from `farms[opp]["tiles"]` (fully visible: crop,
   `yield_units`, `planted_day`, animals) via the crop timing tables. The opponent's
   shed is *not* visible; §1.3 P-7 addresses that.
2. **Opponent classifier.** Assigns an archetype — clone / melon-racer / herd-heavy /
   decoupled / top-band — from observable tile and market behaviour. Generalises
   `_clone_distance` and `_v17_r5_signature`, which already do primitive versions.
   **This is the hook the user's "specialised per-opponent strategy" idea plugs into.**
3. **Policy library** (§1.3). Each policy declares: preconditions on the situation, the
   actions it proposes, the resources it needs (market slots / specific hands), and an
   expected-value estimate. Policies may be fully general or narrowly specialised — the
   framework does not care, and that is the point.
4. **Arbiter.** Resolves contention for the two genuinely scarce resources — the 10
   market-order slots and idle hand-turns — by expected value, and **never allows a
   policy to take a resource another policy or the recorded route is depending on.**
   Re-evaluated every turn; no latching anywhere.

**Everything re-evaluates continuously. No policy in this framework is allowed to latch
once**, because the 25%-of-the-information number above is precisely what latching costs.

### 1.3 The policy library — general and specialised, deliberately mixed

Every candidate below comes from something this project has already measured or
reverse-engineered. **The general/specialised split is not a hierarchy — it is a variable
we intend to test.** Ordered by (evidence strength × cheapness), not by ambition.

| # | policy | kind | keyed on | evidence it exists / is worth doing |
|---|---|---|---|---|
| **P-1** | **Un-latch the expert decision.** Re-evaluate LOW/HIGH continuously instead of freezing at day 7. | general | live `unlocked_shops` | **25% of information, 6 unlocks unseen, 0 revisits** (above). Loss post-mortem already found 59% of LOW games unlock yarn *after* the day-7 decision. Highest-confidence item in the plan. |
| **P-2** | **Marginal dump/hold rule.** `d(margin)/d(unit) ≈ p(I) − Δp·(S_us_remaining − S_opp_pending)` — dump when their pending supply exceeds our remaining stock, even where bank-negative. | general | per-product `S_us` vs `S_opp` | Explains the §0.1 clone anomaly exactly. Subsumes `_preempt_shift`'s clone-only gate. |
| **P-3** | **Endgame liquidation race.** Order the final-days sell sequence to hit the steep-curve goods before they do. | general | `S_opp` at max observability | `CLAUDE.md` states the principle; `_terminal_liquidation` ships a partial version; the duel framing makes the ordering explicit. |
| **P-4** | **Town-demand portfolio tracking.** Sell/produce toward whatever the live shop set actually demands — the general form of the PET_CAFE→carrot rule. | general | live `unlocked_shops` | The carrot trigger was decoded and validated (0/19 · 54% · 9/9 · 2/2 by PET_CAFE count, usable at decision time). The same logic applies to every shop→product edge. |
| **P-5** | **Melon race vs clone.** Accelerate/increase melon specifically when the opponent is a clone with pending melon. | **specialised** | archetype = clone | The direct corollary of §0.1: cutting our melon *gifted* a clone $629 at a cost to us of $199. The reverse is a live hypothesis. 17 clones in the field. |
| **P-6** | **Wheat corner.** Buy wheat heavily to raise *their* feed cost (`BUY_PRODUCT` removes inventory, raising price). | **specialised** | archetype buys wheat | Untested inverse of the closed W-A. Mechanism is certain; magnitude is not. |
| **P-7** | **Opponent shed inference.** Their shed is hidden, but harvests (tile `yield_units` drops) minus observed sells estimates their stockpile. | general (capability) | tile deltas + their market orders | Feeds `S_opp` in P-2/P-3/P-5 with *held* stock, not just *pending* growth. Turns a blind spot into an edge. |
| **P-8** | **Herd-signature counter.** Extend `_v17_r5_counter`'s sheep/cow archetype gate to a real classifier driving product priorities. | **specialised** | opponent herd composition | The mechanism already ships and already fires; it is gated on a hardcoded signature nobody has revisited. |

**P-1 is the one to build first**, and it is not a market policy at all — it is the
purest possible test of the framework's central claim, on the largest documented
reactivity gap, at near-zero risk (it changes *which prebuilt table we use*, nothing
else). If continuous re-evaluation cannot beat latching *there*, the framework thesis is
in serious trouble and we will have learned that for one workstream's cost.

### 1.4 The duel inequality, in detail (P-2)

**Information available every turn** (verified against the engine, not assumed):
`farms[opp]["tiles"]` is fully visible — every crop, its `yield_units`, `planted_day`,
every animal and its state. `farms[opp]["money"]` is visible. **The opponent's shed and
inventory are NOT** — so supply must be *inferred from tiles*, which is exactly what the
crop timing tables make possible (and which P-7 extends). The market inventory and the
exact price function are known (`_MARKET_PARAMS`, engine-synced).

**The rule is a single inequality.**

For a product with current market inventory `I`, price function `p(I)`, our sellable
stock `S_us`, and the opponent's estimated pending supply `S_opp`:

Selling one more unit now depresses the price by `Δp` for **everything sold afterwards**.
That cost lands on our remaining stock; it also lands on **their** entire pending supply.
So the marginal effect on the *margin* — the only thing that scores — is:

```
d(margin)/d(unit sold now)  ≈  p(I)  −  Δp · (S_us_remaining  −  S_opp_pending)
```

**When `S_opp_pending > S_us_remaining`, dumping is margin-positive even where it is
bank-negative.** That single line generalises `_preempt_shift`'s clone-only heuristic to
every product and every opponent, and it explains the §0.1 anomaly exactly: cutting our
melon gifted the clone $629 because it *raised* the price they sold their pending melon
into.

**Scope, staged by measured coupling — not all nine at once:**

| tier | products | why first / why later |
|---|---|---|
| 1 | **MELON, WOOL** | Steepest curves in the game (`sq`, above_target 3.60 / 3.20) ⇒ largest `Δp` per unit ⇒ largest weapon. Melon's coupling is already measured (§0.1). |
| 2 | MILK, STRAWBERRY | Deep, continuous shop demand; both sides always hold stock; `_v17_md_counter` already touches them so there is a baseline to beat. |
| 3 | CARROT, TOMATO, EGG | `hinge` curves (1.32.7) — different, sharper shape below `I0`; needs its own calibration. |
| — | WHEAT | **Excluded from dumping**, deliberately: it is feed, and six measurements now show feed disruption is how this agent dies. Wheat gets its own separate, opposite hypothesis (§2.3). |

---

## 2. Workstreams

### W-1 — Duel Bench · **DONE 2026-08-26 — premise confirmed**
> Full write-up: [`docs/analyzes/w1-duel-bench-coupling-2026-08-26.md`](../analyzes/w1-duel-bench-coupling-2026-08-26.md).
> Built `docs/research/bench_duel.py` (our Δ / their Δ split, per-product revenue for both
> seats, self-play via `variant:<name>`, coupling mode, RNG integrity check).
>
> **First probe ("sell more") was inert — 1 extra order, ~30 extra units per episode.**
> The route already liquidates everything it produces: an independent confirmation of
> step 7's S-1/S-3 $0 result from a different direction. **The volume axis is saturated;
> only timing is left.**
>
> **Redesigned as a withholding probe** (suppress MELON/WOOL/MILK/STRAWBERRY sells, days
> 8–23) and the coupling is enormous:
>
> | opponent | their Δ | coupling |
> |---|---:|---:|
> | closer_cleo | **+$73,636** | 0.97 |
> | **clone** | **+$60,357** | **0.91** |
> | ledger_lena | +$69,037 | 0.82 |
> | broker_bea | +$68,666 | 0.81 |
> | slotter_silas | +$67,665 | 0.81 |
> | **rancher_rita** | +$16,514 | **0.16** |
>
> **Five of six opponents roughly double their bank when we stop selling.** §5's first
> falsification test is passed — `clone` is at 0.91, not zero.
>
> **The finding underneath:** *we* are the main price-destroyer in these markets, for
> both sides. Our ~113 wool units drive wool ~$740 below equilibrium (`sq`, 3.20, T=105)
> — past the floor. The duel is not "can we hurt them"; it is **whether we can take the
> high prices and leave them the crash**, i.e. ordering, not volume. P-2 must be applied
> to *when*, not *how much*.
>
> **Retro-finding:** `rancher_rita` (0.16) is the opponent used for every W-B.1 smoke
> test, every v2 carrot iteration, and as `bench_rng_matched.py`'s default. Those results
> stand as production measurements, but **no market-side upside could ever have been
> visible in them.** `clone` is now the primary target on both counts — most coupled, and
> hardest by far (baseline 7W-1L, margin **+$789**, vs 8W-0L and +$26k–$105k elsewhere).

**Original scoping (completed as written):**
Extend the harness per §1.1. Decomposition + per-product split + coupling ranking.
**No new agent behaviour.** Re-decompose every step-7/8 result already on record — cheap,
and it tells us whether any past "failure" was actually a small win against a
zero-coupling opponent.
**Gate:** reproduces §0.1 automatically; coupling table published for all 6 current
opponents.

### W-1b — P-1, un-latch the expert decision · **NO-GO 2026-08-26 (and a null test)**
> Full write-up: [`docs/analyzes/w1b-p1-expert-latch-2026-08-26.md`](../analyzes/w1b-p1-expert-latch-2026-08-26.md).
>
> **Reconnaissance:** the two tables are byte-identical for exactly steps 0-167 and first
> diverge at 168 -- the latch sits at the last moment it is free. Both buy an identical
> herd through 168; the first divergent herd purchase is at **216**, making that the last
> herd-free decision point (and it gains the day-9 unlock, 3 of 8 shops). Underneath, the
> branches are a herd decision: LOW = cow/milk (10 COW, 279 MILK), HIGH = sheep/wool
> (12 SHEEP, **271 WOOL**).
>
> **Result (vs `clone`, 6 seeds x 2 seats, RNG-matched, shop integrity 12/12):**
> monotonically worse -- margin delta -996 (step 216), -2,953 (264), **-6,512** (312);
> win rate 100% -> 83.3% in all three.
>
> **But the decision flipped in 0 of 6 seeds**, which makes this a NULL TEST of the
> reactive claim rather than a refutation of it. Isolated per seed type: a LOW game is a
> literal no-op (**exactly $0**), and **100% of the loss comes from HIGH games
> (-$39,133)**, where postponement runs LOW's actions then jumps into HIGH's table
> mid-stream.
>
> **Section 5's kill condition therefore does NOT fire** -- the extra information was
> never decision-relevant, so "same rule, more information" was never exercised. Recorded
> as a flaw in the experiment's design, not as a refutation.
>
> **Durable finding that constrains every future policy:** *revision must not take the
> form of swapping plans.* Switching tables mid-game costs ~$39k because the new table
> assumes a history that did not happen. **A reactive layer must ADD behaviour on top of
> the running plan, never substitute a different one** -- this rules out a whole class of
> designs cheaply.
>
> **Prerequisite before any P-1 successor:** the post-mortem's "59% of LOW games unlock
> yarn after day 7" is a LIVE-replay statistic and **0 of 6 local seeds reproduced it**.
> Enumerate seeds by late-yarn appearance first, or any successor is again measured on
> games where it cannot fire.

**Original scoping (completed as written):**
Re-evaluate LOW/HIGH continuously instead of freezing at day 7 on 25% of the evidence.
Deliberately the **first behaviour built**, ahead of every market policy, because it is
the cleanest possible test of the framework's one non-negotiable claim — *continuous
re-evaluation beats latching* — against the largest documented reactivity gap, while
changing only *which prebuilt table is used* and nothing about the tables themselves.

**Not risk-free, and the risks are specific:** switching tables mid-game means the new
table's step index assumes a history that did not happen (animals placed, tiles planted,
hires made on the other branch's schedule). Expect the naive version to misfire; the
useful variants are (a) switch only while the two tables still agree closely, (b) switch
only in a bounded early window (days 7–12) before the boards diverge, (c) re-evaluate
continuously but commit at a *later* fixed step (e.g. day 12 or 15) — strictly more
information than day 7 at zero structural risk.
**Gate:** win rate up in the LOW-branch arms (where 59% of games unlock yarn after our
decision), no regression elsewhere, `plost`/`alost` flat.
**Kill:** if even variant (c) — pure "decide later on more information" — cannot beat
day-7 latching, that is strong evidence against the whole reactive thesis and it should
be reported as such, not worked around.
**Note:** this changes no tiles and no market orders, so it is RNG-safe *and* crew-safe.

### W-2 — Replay-derived top-5 opponents
Build trace-replayer opponents from the 71 stored replays (benchmark-only, per §1.1).
**Gate:** each replays its source episode's actions faithfully enough to land within a
few % of that episode's recorded final bank when re-run on the same seed. If it cannot,
say so and fall back to `clone` + self-play rather than shipping a fake opponent.
**Risk to state honestly:** the recorded stream may not survive a different opponent's
market effects (their sells assumed a market we are now changing). A trace-replayer is a
*plausible* opponent, not a faithful one, and must be labelled that way in every result.

### W-3 — The dump/hold rule · **NO-GO 2026-08-26 — cannot fire; we never hold stock**
> Full write-up: [`docs/analyzes/w3-p2-timing-lever-2026-08-26.md`](../analyzes/w3-p2-timing-lever-2026-08-26.md).
>
> Built P-2 exactly as specified: gate generalised to `S_opp_pending > S_us_remaining`,
> kept as an **OR** with the clone gate (never replacing it, per W-1b), `S_opp_pending`
> inferred from the fully-visible opponent tiles, plus the mandatory `p2_control_self`.
> Entry point verified against the real loader after every edit.
>
> **It fires once per 720 turns.** Market orders differ on exactly 2 turns vs baseline
> (one shift, correctly repaid); byte-identical against the clone. The trace offers **65
> opportunities** in the window; the mechanism takes 1.
>
> **Cause, measured directly:** `target = min(our_stock, ...)`, and the shed holds
> **zero STRAWBERRY / MELON / MILK / WOOL at every hour of every day, all season.** The
> route harvests into hand inventory and sells in the same turn; nothing is ever held.
> **You cannot sell earlier than you harvest** -- the pull-forward lever has no inventory
> to act on, by construction.
>
> **This is the third independent saturation finding**, alongside volume (step 7, W-1)
> and crew/position (W-B.1, v2 carrot). Every guard-layer degree of freedom tried so far
> is already spent -- a property of a route recorded from an agent tuned to leave nothing
> idle.
>
> **⚠ Also flagged:** `_PREEMPT_ENABLED` is already `True` in the shipped file and fires
> ~once per episode, which cannot be reconciled with §0.2's quoted "clone win rate 16.7%
> -> 87.5%". That figure likely belongs to the *combination* with rescue removal. **It
> should not be leaned on as motivating evidence until re-derived.**
>
> **What survives on this lane:** the mirror move -- *hold* stock deliberately and release
> it into the opponent's selling window. W-1 proved the market responds enormously to
> withholding (+$60-74k to opponents over 15 days), that probe was deliberately extreme,
> and the shed being empty means ~100 free slots exist for a selective, short, sized
> withhold. Unlike P-2 it is not blocked by any of the three saturations: holding needs
> no free crew, no free tile, no spare order slot.

**Original scoping (superseded by the result above):**
Implement §1.2's inequality for two products. Market-orders only ⇒ RNG-safe ⇒ measurable
on the existing harness without the patch.
Two sub-variants to separate the mechanism from the volume:
- **W-3a**: the rule as derived.
- **W-3b control**: same volume, same products, *ignoring* `S_opp_pending` (dump on our
  own stock only). If W-3b matches W-3a, the opponent-modelling half is inert and we
  have learned that cheaply — this is the same control discipline that caught the
  ripeness signal's lagged/self controls.
**Gate:** win rate up against `clone` and self-play, `their Δ` clearly negative, no
regression against the zero-coupling opponents.
**Kill:** if W-3b ≥ W-3a, the opponent model is not doing the work — stop and re-derive
before extending to tiers 2–3.

### W-4 — Extend to tiers 2–3
Only after W-3 passes. Same rule, per-product calibration for the `hinge` shapes.

### P-3 Floor Guard (hold instead of selling into the floor) · **NO-GO 2026-08-26**
> Full write-up: [`docs/analyzes/p3-floor-guard-2026-08-26.md`](../analyzes/p3-floor-guard-2026-08-26.md).
>
> The mirror of the dead P-2: stop selling into the $1 floor, hold, release on recovery.
> Motivated by a real measured price pattern (wool $1 at day 16-18 -> **$161** by day 29;
> melon $1 at 18-21 -> $28 by 29).
>
> **Result, 96 episodes, 4 variants x 3 opponents, market-orders-only so RNG-safe:**
> against `clone` it goes **7W-1L (+789) -> 0W-8L (-10,200)** at threshold $25 and
> **-13,797** at $50, monotonically worse. Their bank rises **+$5,020 / +$7,286** --
> withheld supply is headroom they sell into, exactly as W-1's probe predicted.
>
> **The control isolates the cause**: `p3_floor_0` runs the identical code path with the
> threshold below the floor so it can never hold, and reproduces baseline to within noise
> (-206). **The damage is the holding decision itself, not the machinery.**
>
> **Two self-corrections recorded in the write-up:** (1) my opportunity estimate
> ("150-208 units/episode sold at <= $5") counted ORDER quantities -- `SELL` reads the
> shed only, and the route routinely orders more than it holds, so a large share of those
> units never existed; (2) the first implementation read the raw shed and never released,
> fixed to `_projected_shed` (worth only $113 -- not the binding problem).
>
> **Unexplained and flagged, not attributed:** `alost` rises 14 -> 36 -> 42 with
> threshold. The obvious cash-starvation hypothesis was tested and **refuted** (shed WHEAT
> identical day by day; cash gap peaks at -$1,350 and closes to +$312).
>
> **Both directions of the timing axis are now measured and both are negative.** With
> volume and crew/position already saturated, the guard layer of this recorded route has
> no remaining degree of freedom we have been able to find.

### W-5 — Endgame liquidation race
`CLAUDE.md` already states the principle (unsold stock scores zero; whoever sells second
sells into a crash) and the shipped `_terminal_liquidation` implements *a* version. Under
the duel framing it becomes explicit: the last-day ordering is a pure zero-sum race on
the steep-curve goods, and `S_opp_pending` is at its most observable then (their tiles
are full of unharvested stock). Cheap, well-scoped, likely the highest-confidence single
attack in the plan.

### W-6 (hypothesis, not yet scoped) — the wheat corner
`BUY_PRODUCT` *removes* inventory and *raises* the price. Every agent buys wheat for feed.
Buying wheat early and heavily raises **their** feed cost while stocking ours. This is the
inverse of W-A (which tested buying *less*, and was closed) and has never been tested.
Flagged as a hypothesis with a clear mechanism, deliberately not promoted to a workstream
until the bench can measure `their Δ`.

---

## 2.3 What we are explicitly NOT doing, and why

| | why not |
|---|---|
| More production reallocation (carrot/strawberry/melon tiles) | **Six consecutive measured failures**, all on the same wall: the route's crew *and positions* are saturated and load-bearing. The findings are documented; the lane is not productive at this cost. |
| Dumping WHEAT | It is feed. Six measurements show feed disruption is this agent's failure mode. |
| Replacing the recorded route with a full planner | Out of scope in 35 days, and §0.3 shows we do not need to: the highest-leverage lane sits entirely in market orders, which the route leaves largely free. |
| Using replay-derived traces as *shipped* behaviour | Benchmark opponents only — the boundary `CLAUDE.md` already draws for the reference-agents dataset. |

---

## 3. Sequencing

| # | workstream | policy | cost | gate |
|---|---|---|---|---|
| 1 | ~~W-1 Duel Bench~~ | — | low, measurement only | **DONE 2026-08-26 — premise confirmed; clone 0.91, rancher_rita 0.16; volume axis found saturated** |
| 2 | ~~W-1b un-latch the expert~~ | P-1 | low | **NO-GO 2026-08-26 — monotonically worse; decision flipped 0/6 so it was a null test; kill condition did NOT fire** |
| 3 | **W-2 replay opponents** | — | medium | faithful replay, or honest fallback |
| 4 | ~~W-3 dump/hold tier 1~~ | P-2 | medium | **NO-GO 2026-08-26 — fires 1x/720 turns; shed holds zero premium stock all season** |
| 5 | **W-5 endgame race** | P-3 | low | can run in parallel with W-3 |
| 6 | **W-4 tiers 2–3** | P-2 | medium | only after W-3 |
| 7 | **W-6 wheat corner** | P-6 | unscoped | needs W-1 first |
| — | P-4 / P-5 / P-7 / P-8 | — | unscoped | promoted only as W-1's coupling data justifies |

**W-1 blocks everything; W-1b is the first behaviour and the framework's own gate.**
W-2 can run in parallel with W-3 (W-3 has `clone` + self-play already). The remaining
policies in §1.3 are deliberately left unscoped until the bench can rank them by measured
coupling — promoting them earlier would repeat exactly the mistake this plan exists to
correct.

---

## 4. Risks, stated plainly

1. **The mechanism may be inert against non-clones.** `_preempt_shift`'s 16.7%→87.5% is a
   *clone* number. Against a differently-timed opponent, `S_opp_pending` is still
   observable, but the race may not be close enough to matter. **W-3b is the control that
   detects this**, and the honest outcome is that the win is clone-specific — which is
   still worth having, since 17 clones sit in the live field.
2. **Zero-sum on price is not zero-sum on bank.** Dumping costs us real money. The
   inequality says when the trade is worth it, but it is a *marginal* rule and this
   project has been burned four times by marginal-vs-total confusion (rule 9). Every
   volume decision must be re-derived at its own scale, not scaled from a unit figure.
3. **Trace-replayer opponents are plausible, not faithful** (see W-2). Results against
   them are directional evidence, never a ship gate on their own.
4. **The 10-order/turn queue.** Aggressive dumping competes with the route's own orders,
   and this project has already been burned once by a truncated queue collapsing the herd.
   Any dump must append within remaining slots, never displace — the discipline
   `_preempt_shift` already follows (`if len(market) >= 10: return`).
5. **Damage measured is not rating gained.** The live ladder pairs us with a wide range;
   a mechanism tuned hard against clones could be neutral elsewhere. Keep the
   zero-coupling opponents in the set as a regression guard, precisely because they
   cannot be gamed.

---

## 5. What would make this plan wrong

Stated up front so it can be checked rather than defended:

- If W-1's coupling table shows **every** opponent including `clone` has near-zero
  coupling, then §0.1's clone row was an artifact and the entire premise collapses. The
  plan should be abandoned, not patched.
- If W-3b (no opponent model) matches W-3a, the "duel" is really just "sell earlier",
  which is a much smaller and already partly-captured idea.
- If per-product decomposition shows our margin swings are dominated by **our own**
  production after all, then step 8's framing was right and this one is the detour.
- **If W-1b's variant (c) — "decide the same thing, just later, on more information" —
  cannot beat day-7 latching, the reactive thesis itself is in trouble.** That variant
  carries no structural risk and strictly more evidence; if *more information, same
  decision rule* does not help, then the problem is not our lack of reactivity and this
  plan's central premise is wrong.

**All four are cheap to check and all four are checked before any behaviour ships.**

---

## 6. What this plan deliberately leaves open

**Whether the winning policies turn out to be general or specialised is treated as an
empirical question, not a design commitment.** §1.3 seeds the library with four of each
on purpose. It is entirely possible that the answer is "a small set of opponent-keyed
special cases beats every universal rule we can write" — the framework is built so that
outcome costs nothing extra to discover, and so that a specialised policy is no harder to
add than a general one. The only thing asserted up front is the *structure*: a shared
situation model, continuous re-evaluation, explicit resource arbitration, and no latching
anywhere.
