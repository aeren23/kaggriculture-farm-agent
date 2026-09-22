# Step 16 — Stop adopting. Fix the instrument, map the majority, build the counter.

**Written 2026-09-19.** 11 days to the 2026-09-30 code deadline.

This plan exists because the user's reading is correct and the data is now unambiguous:
**we cannot reach top-10 as a spectator, and the last six days of adoption have moved us
backwards.** It also names something worse, which has to be fixed before anything else is
worth building: **our bench gets the sign wrong on the biggest live comparison we own.**

---

## 0. Where we actually are

    leaderboard 2026-09-18 22:07     rank 1143 / 9472      score 2287.8
    top-10 cutoff                    3016.3                gap  ~729 points
    our best live ever               2602.5  (v42, frozen 09-15)

Our last five submissions, in order:

| submission | build | live rating | episodes |
|---|---|---:|---:|
| 56236314 | v42 | **2602.5** | 204 |
| 56251900 | v42 + front_run | 2562.3 | 180 |
| 56263719 | v42 + fr + room_guard | 2139.3 | 106 |
| 56278157 | v45 + fr + room_guard | 2282.2 | 346 |
| 56332213 | v45 plain | ~2180 | 108 |

**Five submissions in six days, every one adoption-driven, and the net is −320 points from
our own best.** Bank health is clean in all of them (p10 $70k-74k, zero crashed episodes), so
this is not a mechanical failure. We are shipping worse agents on purpose, because the
instrument told us to.

---

## 1. The instrument is inverted, and that is the finding

> **SECTION FALSIFIED 2026-09-20 — see §7.** This section's evidence compared v42 (played
> 09-14/15) with v45+layers (played 09-16/18). Live ratings are **not comparable across
> time windows**, so the comparison is void. The bench's *ordering* was right; only its
> magnitude is wrong. §1(a) — that we gate on a quantity which does not move rating —
> survives unchanged, and so does the whole of P1.

The v45 adoption was gated on the strongest evidence this project has ever produced for a
decision:

    v45 vs our live v42          16-0-0      +$8,248
    v45 vs v41 (third party)     +$10,610    where v42 scores only +$704

It passed the head-to-head gate, and it passed the third-party gate added on 09-18. Live, at
the **same opponent band**, it is far worse:

| | band 2400-2600 | record | win% | margin median |
|---|---:|---|---:|---:|
| v42 + front_run | n=74 | 52W-22L | **70.3%** | +$509 |
| v45 + layers | n=166 | 76W-90L | **45.8%** | -$26 |

The two ran at different times, so the field could have drifted. It did not explain this.
Restricted to **the 29 opponent teams both builds actually played**, v42+fr is 51.6% against
v45+layers' 39.4% (n=31 and n=33, margin medians +$151 and -$512). Small samples, same
direction, and the same direction again as the ratings themselves.

> **A bench that cannot reproduce the ordering of our own live submissions is not a
> measurement. Every gate this project currently runs is one of those.**

### Why it is probably wrong — three testable causes

**(a) We have been optimising a quantity that does not move rating.** Across 1,179 teams with
25+ episodes in the public corpus, mean final bank is nearly flat over the entire ladder:

    rating 2900+       mean bank  89,854
    rating 2700-2900              88,805
    rating 2300-2500              87,101
    rating 1500-2000              87,143

**Three percent of bank spans fourteen hundred rating points.** The per-episode band table says
it even more sharply — the 3000+ band's median final money is **86,817**, *below* the
2600-2800 band's 94,584. Rating is margin-indifferent; CLAUDE.md has said so from the start.
Every gate we have run — `+$8,248`, `+$306`, `+$250` — is a **median bank margin**.

**(b) The opponent pool is one author's lineage.** v41/v42/v45/v48 are all `ahmedberatozer`,
sharing route DNA and market timing. A panel of four siblings measures family resemblance, not
field strength.

**(c) The seed set is hand-picked, not drawn.** 16-32 seeds chosen for convenience, against a
live shop-draw distribution we have never matched them to.

---

## 2. What the corpus says about the majority — and the trap inside it

**The field is heavily concentrated at the opening and fully divergent late.** Clustering the
top 500 teams by action-stream hash:

    first  24 turns    354 teams ->  62 distinct   largest cluster 185   86% in a cluster
    first 100 turns    354 teams -> 103 distinct   largest cluster 150   75% in a cluster
    first 200 turns    354 teams -> 178 distinct   largest cluster  75   56% in a cluster
    first 400 turns    354 teams -> 336 distinct   largest cluster   6    9% in a cluster
    all   719 turns    354 teams -> 349 distinct   largest cluster   3    3% in a cluster

**Half the top 500 opens identically. By turn 400 nobody does.** And one 200-turn cluster
contains ranks **4 and 5 alongside ranks 194-197** — the same opening, a 600-point spread. The
opening is not the separator. **The late game is.**

### The trap: the corpus tells us what the top band chooses, never what makes it win

Cross-band medians (per-episode features joined to rating, n=131,144):

| | 3000+ | 2600-2800 | us 2200-2400 |
|---|---:|---:|---:|
| tiles planted | 174 | 174 | 187 |
| wheat | 108 | 108 | 127 |
| strawberry | 42 | 41 | 38 |
| melon | 24 | 24 | 20 |
| first land day | 7 | 7 | 6 |

But **within** high-band episodes (n=7,923, both seats, same market, same seed), the seat that
plants *more* wins:

    delta tiles_planted      corr +0.317   wins 61.1%
    delta plants_wheat       corr +0.321   wins 60.8%
    delta plants_strawberry  corr -0.340   wins 30.4%
    delta first_land_day     corr -0.324   wins  3.8%

**These two tables point opposite ways, and both are real.** The resolution is that
within-episode features are mostly *outcomes* — the seat whose economy went well could afford
more land and more seed, so "more tiles" is a symptom of winning, not a cause. Landing later
than your opponent loses 96% of the time because it means you were short of cash.

> **Consequence for this plan: no feature target may be taken from either table.** "Plant 174
> tiles like the top band" and "plant more tiles than the opponent" are both unfounded. The
> corpus is for **identifying who the field is**, not for telling us what to do.

---

## 3. The one differentiation mechanism this field has already proven

v48 beats v45 head to head **16-0-0 at +$902**, and against third parties collapses to +$564
and +$648 where v45 itself scores +$8,248 and +$10,610. We read that on 09-18 as a reason to
reject v48. It is also the opposite: **someone built a targeted counter to the dominant
package and it worked against its target.** The mechanism exists in this game.

v48's mistake is that it pays for the counter *everywhere*. The design that does not:

> **Detect the opponent's cluster from their observable early play, and deploy the counter
> only when it fires.** The opponent's board is fully visible in `obs`; the chassis already has
> an `opponent_plan` hook and a nine-layer interface we have driven twice; and
> `behavioural_identity.py` already answers "is this opponent running package X" without
> their code.

If the dominant cluster is ~40-50% of our matchmaking pool, converting that half from ~50% to
~70% is worth far more than any config flip we have measured, and **it is the one thing
adoption structurally cannot buy** — the packages are the thing to counter, not to copy.

---

## 4. The plan

### P1 — Rebuild the instrument. Blocking. (days 1-3)

Nothing ships on a bench that has not passed this back-test.

* **The back-test.** We hold four submissions with converged live ratings and 838 episodes.
  A candidate bench must reproduce their ordering — specifically it must rank **v42+front_run
  above v45+layers**. The current bench ranks them the other way by $8,248.
* **Change the metric.** Gate on **win rate / simulated Elo over a panel**, never median bank
  margin. §1(a) is the justification and it is not marginal.
* **Change the pool.** A panel of **8+ opponents from distinct stream clusters**, weighted by
  each cluster's measured share of the band we actually get matched into.
* **Change the draw.** Sample seeds to match the live shop-draw distribution
  (`tools/replay/shop_draw_live.py` already reads it) instead of hand-picking.
* **Change the scale.** `fast_eval.py` is 46.6x; the noise floor on 16 seeds is ±12pp and the
  effects we care about are ~5pp. Budget thousands of episodes per gate, not dozens.

**Gate:** the bench reproduces all four live points, or it is not used. If no configuration
reproduces them, that is the finding, and it says our local engine cannot represent the live
market — in which case P4 ships on live A/B alone and we plan for far fewer decisions.

### P2 — Map the majority. (days 2-4, parallel with P1)

* Refresh the episode corpus past the v45 wave; the current snapshot is pre-09-11.
* Re-cluster the **current** top 500 and name the top 3-5 clusters by share of our own
  matchmaking pool — not by share of the leaderboard.
* Pull `ashok205/top10-replay-dataset-archive`. **We have played 1 episode above 2850 and none
  above 2950**; everything we believe about the top is inferred from the 2750-2850 shelf. This
  archive is the first direct look.
* Obtain a playable representative for each major cluster (`build_from_notebook.py`, confirmed
  by `behavioural_identity.py`). Note `guruprasaathas111/kaggriculture-master-engine-v3` (79
  votes, published 09-18) as a likely new wave.

**Gate:** a weighted panel file, each opponent's weight being its measured pool share.

### P3 — Find the late-game separator. (days 4-6)

§2 narrows the question to something answerable: **among agents that opened identically, what
does the winner do after turn 400 that the loser does not?** Inputs are the top-10 archive plus
our own 48 top-band replays; `money_ledger.py` restricted to the second half.

**Gate:** a named, turn-indexed behavioural difference — or an honest "no separator found", in
which case P4 runs the counter track alone. Phase A of step15 already produced one honest
null; a second is acceptable and a forced mechanism is not.

### P4 — Build the differentiator. (days 5-9)

Two tracks, both **additive layers** on a current chassis (rule 10's guard-layer carve-out),
both gated by P1's instrument:

* **(a) The conditional counter** of §3 — detect, then deploy only on detection.
* **(b) Whatever P3 names**, if it names anything.

**Gate:** improves win rate against the targeted cluster **and** does not regress against the
rest of the panel, both resolved above the panel's measured noise floor.

### P5 — Ship discipline. (continuous)

* **One change per submission.** Four of our last five confounded a base change with a layer
  change, which is why §1 took two days to untangle.
* **Read live at matched band and on common opponents, never on raw rating**, and not before
  ~40 episodes at band.
* **Immediate, independent of everything above: put v42 back in the water.**
  `build/v42_submission.py` is our best live evidence by 320 points and it is currently frozen
  while two weaker builds hold our active slots. Restoring it costs nothing and re-opens
  matchmaking against the 2600-2800 band, which is also where P2's pool measurement has to come
  from.

---

## 5. What this plan is honestly worth

    gap to top-10      ~729 points      days remaining  11
    largest single move this project has ever measured    ~250 points (an adoption)

**Top-10 by 09-30 is unlikely and this plan does not pretend otherwise.** What it does is stop
a measured decline, restore the 2600 band we have already held, and build the one asset that
compounds — an instrument that can tell two builds apart, and a counter aimed at a field we
have measured rather than guessed at. If P1 fails its back-test, that is the most valuable
negative result available to us, because it means every number in this repository's last two
weeks was noise and we should stop generating more of them.

---

## 6. What would falsify this plan

* **P1 succeeds trivially** — the existing bench passes the back-test once the metric changes
  to win rate. Then the pool and the draw were never the problem, §1(b) and §1(c) are dropped,
  and we go straight to P4 with days in hand.
* **No bench configuration reproduces live.** Then local simulation cannot represent the live
  market at this margin, and every remaining decision must be made on live A/B with ~40
  episodes of latency each — roughly four decisions before the deadline, so they must be big
  ones.
* **The field is not concentrated any more.** §2's clustering is from a pre-09-11 snapshot. If
  the current top 500 has no cluster above ~10%, the conditional counter has no target and P4
  collapses to track (b) alone.
* **The counter fires but costs more than it gains.** v48's shape, reproduced by us. The
  conditional gate is designed to prevent exactly this; if it happens anyway, opponent-dependent
  behaviour is closed for this project and the remaining time goes to P3's mechanism.


---

## 7. The comparison was void, and the correction is bigger than the error — 2026-09-20

§1 concluded the bench was inverted. It is not. The evidence that overturns it is the
**same v42 file submitted twice**:

| run | episodes | opponent median | win rate | displayed rating |
|---|---:|---:|---:|---:|
| 56236314, 09-14/15 | 204 | 2701 | 43.1% | **2602.5** |
| 56342024, 09-18/20 | 243 | 1959 | 42.4% | **1873.9** |

Identical bytes, identical win rate, **729 points apart**. The two runs' opponent
distributions do not overlap at all (p10-p90 of 2471-2771 against 1828-2055).

**The mechanism is placement, then decay.** Every submission we own climbs fast for ~20-40
episodes and then decays:

    v42 ORIGINAL   1533 -> 2658 -> 2764 -> ... -> 2617   (deactivated while falling)
    v42 RESTORED   1454 -> 2012 -> 2010 -> ... -> 1864
    v45 plain      1501 -> 2137 -> 2211 -> ... -> 2038

Where the first jump lands — **2658 against 2012 for the same file** — is decided by which
opponents the scheduler hands you in the first twenty episodes, and it is worth ~650 points.
The original v42's last-20 win rate was 22-28%: **2602.5 was the high-water mark of an
unconverged climb, not a measure of strength.**

### What is comparable: concurrent submissions, and nothing else

Same pool, same window (09-18 22:26 - 09-20 15:28), performance rating
`mean(opponent) + 400*(W-L)/n`:

    v42 restored   n=242   perf 1886
    v45 plain      n=204   perf 1977
    common opponent teams (20):   v45 62.5%   v42 17.3%

**v45 beats v42, which is what the bench said.** The bench's error is magnitude — 16-0-0 at
+$8,248 for what is ~90 rating points — not direction.

### What this changes

* **§1's headline is withdrawn.** §1(a) is not: bank margin still does not move rating, and
  P1's metric change stands.
* **P1's back-test is redefined.** "Reproduce the four known live points" is impossible —
  those four points are not on one scale. The back-test is now: **reproduce the ordering of
  submissions that ran concurrently**, starting with v45 plain above v42 restored.
* **The two active slots become a permanent control/candidate pair.** Concurrent A/B is the
  only live instrument that works, so we should never again spend both slots on builds we
  are not comparing.
* **Restoring v42 was a mistake** — it was recommended on the void comparison, and it is now
  our weakest asset at perf 1886. The slot should hold the layer question instead: running
  `v45_layers_submission.py` against the live plain v45 answers, concurrently, what every
  previous layer measurement answered either on a mirror or across time.


---

## 8. The panel has to be current, not merely third-party — 2026-09-21

P1's first component was built (`tools/bench/panel_bench.py`: third-party panel, **win rate**
rather than bank margin, every pairing played on both seats, arms isolated). Its first run
answered nothing, and the way it failed is worth keeping.

Panel `v45 / v42 / aurax7`, candidates the four current public packages plus v45 itself:

    every candidate      100%   (36-0-0)
    v45 itself           100%   (24-0-0 against v42 and aurax7)

**A bench on which everything scores 100% has no resolving power.** The step15 §9 gate said
"at least two third-party packages"; that is necessary and not sufficient. v42 and aurax7 are
a week old and the whole current field crushes them, so the panel measured nothing but the
passage of time.

> **Added to the gate: the panel must be *current* as well as third-party.** At least half of
> it must be packages published or republished within the last few days, and if every
> candidate sweeps the panel, the panel is the thing that failed — not a result about the
> candidates.

The replacement is a **round-robin among the current packages themselves**, which is the only
population whose outcomes are in doubt.

### What the scan established on its own

Six notebooks pulled, six built, and the hashes collapse them:

    9d634946   master-engine-v3   ==  thomastschinkel/metav4-farm-v13 (85 votes)
    fd39dffa   master-engine-v4   ==  haodou092/notebookdb6965aa8e
    827ddf29   tetsutani/demand-preserving-turn-sale-timing
    20fe549d   ahmedberatozer/v53-opening-signature

And the sources collapse them further: `master-engine-v3` and `tetsutani/demand-preserving`
differ by **124 lines out of ~6,500**, and three of the four carry the same base header
("public V39 (Apache-2.0) plus the v9 layers RACEPX, RACE, COURIER, CARROT and HERD").
**This wave is two families, not six notebooks** — the same republication pattern v45 showed
with its three clones, and direct confirmation of §2's concentration finding on the *current*
field rather than a pre-09-11 snapshot.

`v53` ships the same five layers **disabled** (`front_run`, `room_guard`, `budget_guard`,
`clamp_sells`, `dead_stock`, `terminal_liquidation`), now confirmed on v38, v42, v45 and v53.
Its name is not what it sounds like: "Opening Signature" is `_R110_OLD_SHOPS`, a router table
keyed on the town's first two shops — route selection by draw, **not** opponent detection.
P4's conditional counter remains unbuilt by anyone we can see.


---

## 9. P3 result, 2026-09-22 -- a named late-game separator, with a live A/B still owed

Two environment failures had to be fixed before this analysis could run at all, and both are
worth keeping as standing lessons rather than one-off bug fixes:

* **The archive lives inside the OneDrive-synced working directory, and that is not survivable
  for a large sequential scan.** A first attempt stalled **13 hours at 0.05s of total CPU
  time**; the fix (copy to a non-synced scratch directory) took **11 seconds** for the same
  3.2 GB, and the identical scan then ran to completion in 944s with zero stalls. **Any future
  large data pull (replay archives, corpora) goes to a non-OneDrive path before it is scanned,
  full stop.**
* **A tool with no progress output is a tool that hides a stall for however long nobody looks.**
  A heartbeat (every 10s wall-clock) and a periodic `gc.collect()` were added to
  `tools/replay/top10_lategame.py` specifically so a repeat of the first failure is visible in
  seconds, not discovered a day later.

**The strict hash found nothing, and that was itself informative.** Byte-exact matching over
the first 100 turns, across all 1,905 episodes in the archive's most recent 3 days, found
**zero** matched-opening pairs -- not few, zero. Top-10 opponents are too individually distinct
for coordinate-level, hand-order-level, quantity-level agreement to ever occur by chance; the
question needed a coarser signature.

**Loosened to a verb-set hash (farmer verb, sorted hand verbs, sorted market verb+item pairs,
first 24 turns) it found 32 matched-opening pairs.** Ranked by distance from 50% (`winner>` =
share of differing pairs where the winner's value is larger):

    market_orders        75%   median +54    n=32   <- largest n, strongest signal
    firstsell_EGG         73%   median  +2   n=26
    sell_EGG               70%  median +17   n=30
    sell_units_total       66%  median +122  n=32
    sell_MILK              66%  median +16   n=32
    sell_WOOL              28%  median  -8   n=32   (loser sells more wool late)

**The single-day preview's headline finding did not survive more data**, and this is exactly
the discipline rule 9 exists for: a 1-day sample (n=15) showed `firstsell_MELON` at 87%/+93 --
the full 3-day sample (n=32) shows it at 70%/**+0**. Directionally consistent, but the dollar
signal it looked like at n=15 was noise.

**What survives: winners place more market orders and sell more total units in the back half
of the game.** This is not one product's timing trick -- it is aggregate late-game throughput,
consistent across `market_orders`, `sell_units_total`, `sell_EGG` and `sell_MILK` all pointing
the same direction at the largest available n.

**Causality check, because "more selling" is exactly the kind of thing step16 §2 warned is
usually a symptom of already winning, not a cause.** At turn 400 (the split point), the
eventual winner was already ahead in money in only **62%** of the 32 pairs (median lead
$2,797) -- and the **median final margin is $7,774.5, 2.8x that turn-400 lead**. More tellingly,
**38% of winners were behind at turn 400 and still won.** A pure "the leader had more surplus
to sell" story does not explain a team that was behind at the split point outselling its way to
the win. This is evidence *for* the mechanism being real, not merely decisive proof -- it is a
correlational finding from 32 episodes, and it earns a controlled test, not a ship.

### What this sets up for P4

**Named candidate for the additive layer:** something that increases post-day-17 sell
throughput/order frequency without the two things rule 10 forbids -- no route-data edits, no
unit-action edits. The natural shape is a guard that raises the *priority* or *frequency* of
sell orders in the market-order queue once turn >= ~400, subject to the same shed/inventory
checks every other candidate has honored.

**Gate, restated from step16 §1 and step15 §9:** build it as an additive layer on the current
chassis, bench it against **the current round-robin panel** (not a mirror, not only the
incumbent), require it to hold on **held-out seeds**, and read the live result at matched
opponent band with >=40 episodes before treating a live number as anything but a hypothesis.

**Falsification condition, written before building:** if the layer increases `market_orders`
and `sell_units_total` as designed but produces no bank or win-rate improvement against the
panel, the causal story above is wrong -- the correlation was symptom, not cause, and P4's
remaining budget goes to whatever the next-best P3 candidate is (`sell_EGG`/`sell_MILK`
specifically, rather than aggregate throughput).


---

## 10. P3's window is right and P3's metric was wrong -- 2026-09-22 (later)

§9 named `market_orders` as the separator. A controlled test has now shown that metric is
**decoupled from money**, and the correction matters more than the original finding.

**The test.** `dead_stock` + `clamp_sells` (two layers the chassis ships disabled) were benched
against the current round-robin panel -- v54, flexonafft, master-engine-v4, 10 seeds, both
seats. **Neutral: 82.0% against the base build's 83.3%** (n=50 against 60; one arm was lost to
the harness slowdown `paired_measure.py` documents). Before reading that as a verdict on §9, I
measured whether those layers move §9's quantity at all:

    post-400 orders   base 463/455/435/458      layered 450/431/417/444
    ordered sell units base 3459/3195/1220/1162  layered 1321/1100/1094/1098
    final bank        base 82,120/94,768/116,918/117,899
                      layered 82,081/94,762/116,501/117,919

**Clamping away 62% of ordered sell units moved final bank by under $500.** Ordered units are
not sales: the engine silently clamps a sell to what is in the shed, and this lineage issues
blanket orders. `money_ledger.py`'s own docstring says exactly this -- "orders are an upper
bound ... an order-derived $/unit is meaningless" -- and I built §9's metric without heeding it.

**Re-asked in cash, the window survives and gets stronger:**

    winner out-earned the loser AFTER turn 400      27 / 32   (84%)
    median late gain      winner 74,097   loser 67,979   difference +5,882
    median lead at turn 400                          +2,797
    median final margin                              +7,774
    median share of the final margin made after turn 400        90%

**Ninety percent of the final margin is created after turn 400**, and the winner out-earns
there 84% of the time -- a stronger signal than the order count's 75%, in the only unit that
scores. So §9's *window* is confirmed and its *proxy* is discarded.

**What is now open:** where the $5,882 comes from -- which product, and whether it is price or
volume. That is a `money_ledger`-style per-product attribution restricted to the back half, and
it is running. Until it returns, P4 has no named mechanism, and the honest status of the whole
P3/P4 line is: **the window is located, the lever is not.**

**Standing correction, beyond this plan:** any future separator must be measured in realised
money. Order counts, ordered quantities and issue frequency are all free to emit and are
therefore not evidence of anything on their own.
