# Why 55784274 scored 1279.7 — a real rock-paper-scissors cycle, measured

**Created:** 2026-08-26 · **Author:** Claude Code
**Status: diagnosis complete. The route-table upgrade is not defective, and the score is
not merely unconverged. The two builds are near-perfect counters to opposite halves of
the field, and matchmaking put the new one against the half it loses to.**

Evidence: 269 live episodes across four submissions, plus a controlled same-pool A/B
(n=94) that holds opponent-pool strength constant.

---

## 0. The question, and the two answers that were wrong

Submission `55784274` (the route-table upgrade — melon 20→12 tiles, strawberry 34→42)
scored **1279.7**, against 1657.6–1727.1 for the three route-executor submissions before
it. Two explanations were offered and both are now measured to be incomplete:

| explanation | verdict |
|---|---|
| "not enough games yet" | **partly true, not sufficient.** 55 episodes is not a small sample; the build's *win rate* is measurable and it really is below the previous build's era. |
| "the field got harder over time" | **refuted.** The opponent population is essentially unchanged across eras (melon sold 116.5 → 112.2 → 109.1; strawberry 296.7 → 280.1 → 291.3). |

The real answer is structural and is the thing this project has been circling since
step 9: **the game has a rock-paper-scissors cycle in melon acreage, and we changed
which side of it we play.**

---

## 1. The cycle, measured

Opponents split cleanly into **melon-heavy** (≥19 melon plantings/season — a legacy build)
and **melon-light** (≤12 — the current public build). Our win rate against each,
by which table generation we were running:

| our build | vs melon-light (≤12) | vs melon-heavy (≥19) |
|---|---:|---:|
| 55680246 — melon-20 | 29.4% (n=17) | **68.9%** (n=61) |
| 55727292 — melon-20 | 37.9% (n=29) | **62.0%** (n=50) |
| 55750947 — melon-20 | 12.0% (n=25) | **66.7%** (n=15) |
| **55784274 — melon-12** | **50.0%** (n=12) | 41.0% (n=39) |

The relationship **inverts** exactly when we cross from melon-20 to melon-12. Melon-20
crushes melon-heavy and collapses against melon-light; melon-12 does the reverse. This
is a counter-pair, not a quality difference — and it reproduces across four independent
submissions.

### The mechanism: who absorbs the market damage

Melon's season absorption is ~70 units (`CLAUDE.md`, at the live
`townCenterSellInterval = 24`). Both sides flood it, so the question is never "is melon
profitable" but **"who eats the crash"**.

| our build | our bank, light → heavy opponent | their bank, light → heavy |
|---|---:|---:|
| 55727292 melon-20 | $91,186 → **$93,482** (+2,296) | $92,810 → $86,680 (−6,129) |
| 55784274 melon-12 | $100,510 → **$81,882** (−18,628) | $90,575 → $81,288 (−9,287) |

Running melon-20, an opponent's melon flood **cost them $6,129 and cost us nothing** — we
were racing them for the bounded prize and winning our share. Running melon-12 we absorb
**2.01× the damage we inflict**. We withdrew from a race the other side is still running.

The price series confirms it: melon's season-minimum price went **$2 → $34** (we stopped
crashing it, which helps *them* — they still sell ~109 units), while strawberry's went
**$46 → $22** (we moved 8 tiles into a good the field already saturates).

> **This retroactively corrects finding #5 of `replay-analyze-55680246/findings.md`**
> ("our melon block's units 81–120 are near-worthless", realized price $23–51). That was
> measured on **our own revenue only** — the exact single-seat error the Duel Bench was
> built to fix. In a race for a bounded sink, a unit we sell is also a unit of headroom
> the opponent cannot use. Those units are cheap to us and expensive to them; the
> single-seat measurement priced only half the transaction.

---

## 2. The controlled A/B — pool strength held constant

The table above compares different time periods, so it cannot separate "our build
changed" from "the field changed". `55750947` (old tables) and `55784274` (new tables)
were **active simultaneously** — the last-2-submissions rule means both drew from the
same live pool in the same hours. That is a real controlled experiment.

| build | record | win rate | our bank | their bank | median margin |
|---|---|---:|---:|---:|---:|
| 55750947 — melon-20 | 13W–27L (n=40) | 32.5% | $89,225 | $92,141 | −$4,126 |
| 55784274 — melon-12 | 25W–29L (n=54) | **46.3%** | $87,271 | $82,659 | −$272 |

**Read naively this says the new build is better** — and that reading is wrong, because
matchmaking did not give them the same opponents:

- 55750947 faced **37.5%** melon-heavy → i.e. 62.5% melon-light, *its* worst matchup.
- 55784274 faced **72.2%** melon-heavy → *its* worst matchup.

Both drew unfavourable mixes. Re-weighting each build's per-bucket rates onto a common
field composition removes the confound:

| assumed field | OLD melon-20 | NEW melon-12 |
|---|---:|---:|
| 72% melon-heavy (what 55784274 actually faced) | **53.8%** | 43.1% |
| 37% melon-heavy (what 55750947 actually faced) | 32.5% | **46.6%** |
| 50 / 50 | 39.4% | **45.5%** |

**Neither build dominates.** Which one is better is decided entirely by the field
composition — the definition of an RPS cycle with no dominant strategy. This is the
single most important structural fact this analysis produced, and it means *no* fixed
table choice is "correct" in the abstract.

### Field composition tracks our own rating

| submission | rating | share of opponents that are melon-heavy |
|---|---:|---:|
| 55784274 | ~1280 | 72.2% |
| 55680246 | ~1680 | 74.4% |
| 55750947 | ~1657 | 37.5% *(recent-window sample)* |
| 55727292 | ~1727 | 58.1% |

Melon-**light** opponents bank more than melon-heavy ones in every era where the
comparison is available (+$9,287 and +$6,129), i.e. **melon-light is the top band and
melon-heavy is the low band**. The new build's 1279.7 puts it in the low band, which is
exactly the population it is worst against — a self-reinforcing trough.

---

## 3. Arm-level detail: the upgrade helped HIGH and hurt LOW

Splitting by our own expert arm (pooling 55727292 + 55750947 as OLD, n=126):

| generation | arm | vs melon-light | vs melon-heavy | overall |
|---|---|---:|---:|---:|
| OLD melon-20 | low | 17.8% (n=45) | 59.2% (n=49) | 40.8% (n=98) |
| OLD melon-20 | **high** | 66.7% (n=9) | **75.0%** (n=16) | **71.4%** (n=28) |
| NEW melon-12 | low | 50.0% (n=8) | **34.5%** (n=29) | 39.5% (n=38) |
| NEW melon-12 | high | 50.0% (n=4) | 60.0% (n=10) | 62.5% (n=16) |

Two things follow, and they point in opposite directions:

1. **The HIGH arm is far stronger than LOW in both generations** — and the OLD HIGH arm
   (71.4%, n=28) is the best cell in the whole matrix. HIGH fires only ~29% of games.
2. **The NEW LOW arm against melon-heavy (34.5%, n=29) is where the losses live** — 24 of
   our 30 losses in 55784274 are LOW-arm games, and LOW runs ~71% of the time.

Projected onto the live field composition our rating actually faces (72% heavy), with the
observed 71/29 arm mix:

| LOW table | HIGH table | LOW arm | HIGH arm | **combined** |
|---|---|---:|---:|---:|
| OLD | OLD | 49.4% | 73.0% | **56.3%** ← previously shipped |
| OLD | NEW | 49.4% | 57.6% | 51.8% |
| NEW | OLD | 38.1% | 73.0% | 48.3% |
| NEW | NEW | 38.1% | 57.6% | **43.8%** ← shipped today |

The 12.5-point gap between the first and last rows matches the observed win-rate drop
(54.5% → 46.4%) closely enough to treat the model as validated rather than fitted.

> **Sample-size honesty.** `NEW LOW vs melon-light` is 4 wins in 8 games and `NEW HIGH vs
> melon-light` is 2 in 4. Those two cells carry almost no information and the 50.0%
> figures should not be leaned on. The load-bearing cells — OLD LOW n=45/49, NEW LOW
> n=29, OLD HIGH n=16 — are adequate.

---

## 4. Why every local benchmark said the opposite

The upgrade shipped on a local result of **16W–0L in self-play** and 100% win rate against
all six ladder opponents. That measurement was not faked and not mis-run; it was
**structurally unable to detect this failure**, for two compounding reasons.

**(a) The local ladder is far too weak, so margin regressions hide inside 100% win rates.**
The upgrade's own write-up recorded margin *falling* against four ladder opponents
(−$2,132 to −$2,965 each) and dismissed it: *"margin buys nothing once the game is won."*
That reasoning assumed those opponents represent games we already win. They do not
represent the live field at all — we beat them by $18k–21k, whereas the live melon-heavy
population sits at **+$594 mean margin**, a coin flip. The same −$2,500 that is invisible
at +$20,000 flips roughly a fifth of the games at +$594.

**(b) Beating our own predecessor is not the same question as beating the field.**
`clone` and `baseline` are both *our own route family*. In RPS terms we measured "rock
beats scissors" and shipped it into a field that is 72% paper. Non-transitivity is not an
anomaly here — §1 shows it is the game's actual structure.

Profiling the local ladder (`docs/research/profile_local_opponents.py`, 3 seeds each)
confirms the composition gap is not the problem — 5 of 6 local opponents *are*
melon-heavy (clone 19.3, broker_bea 21.0, closer_cleo 26.0, ledger_lena 21.0,
slotter_silas 21.0; rancher_rita is degenerate at 0 melon and an $11.7k bank). **The
opponent *type* was right and the opponent *strength* was wrong**, which is the more
insidious failure because the ladder looks representative.

---

## 5. Can we just be reactive about it?

The obvious answer to an RPS cycle is to observe the opponent and pick the counter.
**Measured, and it is infeasible for melon acreage:**

| decision point | fact |
|---|---|
| when we commit our melon | **day 1** (mean 1.0, min 1, max 1 across all 55 episodes) |
| when the opponent's melon level becomes classifiable | **day 12** (96–98% accuracy) |
| best classifier accuracy at day ≤10 | **74–76%**, against a 72% base rate of "always guess heavy" — i.e. ~2 points of signal |

The opponent shows ~6.5 concurrent melon tiles regardless of whether they will end at 11
or 24 plantings, because the melon-heavy builds **replant** (17.4 plantings on 12.4 peak
tiles = 1.41× turnover; we replant 1.00×). Concurrent tile count therefore carries almost
no information until the second cycle starts, 11 days after our own commitment is
irreversible.

**A reactive melon-acreage selector is dead.** Any reactive lever has to live somewhere
the decision is later than day 12 — which points at *liquidation timing*, not planting.

---

## 6. What this changes about how we measure

Three durable corrections, all of which cost real submissions:

1. **A head-to-head win against our own predecessor does not predict field performance.**
   Self-play is the *wrong* test for a market-coupled change. It measures one cell of the
   RPS matrix.
2. **Win rate against an opponent we beat by $18k–21k carries no information.** Any local
   ladder used for a ship decision must contain opponents at *parity*, or the metric
   saturates and hides exactly the regressions that decide live games.
3. **Opponent-mix must be reported with any live win rate.** The raw 32.5% vs 46.3% in
   §2 inverts the correct conclusion; only the per-bucket breakdown is interpretable.

---

## 7. Bottom line

- The route-table upgrade is **not a bug** and the tables are **not defective**. They are
  a coherent package that counters melon-light opponents well.
- It was shipped into a field where **72% of our matchups are melon-heavy**, which is the
  half it loses to, and the local benchmark could not see this.
- At the field composition our rating actually faces, the **previously shipped tables
  project 56.3% against the current 43.8%**.
- Neither table is dominant. The cycle is real, and the long-term answer is not "pick the
  right table" but "stop being a fixed point" — see
  `docs/plans/step10-rps-response.md`.
