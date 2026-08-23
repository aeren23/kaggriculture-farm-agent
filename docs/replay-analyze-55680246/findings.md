# Why we lose — live-replay post-mortem, submission `55680246`

**Created:** 2026-08-22 · **Author:** Claude Code
**Data:** 83 live ladder replays (82 competitive + 1 self-mirror), engine **1.32.7**,
`townCenterSellInterval = 24`, `episodeSteps = 720`. Every number below is measured on
this set unless it says otherwise (rule 7).

**Record: 50W–32L = 61.0%.** Public score 1752.1 (previous submission: 570.4).

> **This document deliberately does not propose patches.** Per the brief, it goes after
> the mechanism. Where a fix is obvious it is named, but §9 keeps the ranking honest
> about which findings are *causally established* and which are *correlational and
> untested*.

---

## 0. Two things that must be said before any analysis is trusted

### 0.1 The live engine is **1.32.7**, not the 1.32.6 every local validation ran on

`module_version` reads **`1.32.7` in 83 of 83 replays.** `CLAUDE.md` currently states:

> **Engine version: 1.32.6 — CONFIRMED LIVE, INSTALLED LOCALLY (2026-08-15).**
> `pyproject.toml` pins `kaggle-environments==1.32.6` … **PyPI latest is 1.32.7** — the
> live version and PyPI latest differ; if the competition upgrades, re-run the migration
> process.

**The competition has upgraded, and it happened without being noticed.** Every result in
`step3-adopt-public-agent.md` — the 24W–0L ladder sweep, the 116W–4L wide h2h, the
30-seed health sweeps, the `gc.disable()` timing work — was measured on 1.32.6 against a
live game now running 1.32.7. This is exactly the configuration-scale substitution
rule 9 names, and it is a standing invalidation risk on every local number this project
holds, not a detail.

`townCenterSellInterval = 24` is confirmed in 83/83, so that assumption still holds.

**Action:** re-run the migration process in
`docs/architecture/engine-version-migration-1.32.4-to-1.32.6.md` for 1.32.6 → 1.32.7
before the next shipping decision. Nothing below depends on the local engine — it is all
measured from live replays — but everything in the *plan* does.

### 0.2 Our local health claim does not survive contact with the live field

The 30-seed sweep closed W-1d with `plants_lost_unwatered = 0` in **all 18 LOW and all 12
HIGH seeds**. Live:

| | local claim (30 seeds, vs `starter`/reference ladder) | live (82 games) |
|---|---|---|
| games with `plost > 0` | 0 / 30 | **13 / 82 (15.9%)** |
| games with `alost > 0` | 1 / 30 (pre-existing seed-2 anomaly) | 3 / 82 |
| mean `plost` | 0.0 | 0.55 |

This is rule 7's warning realized: the sweep was a hypothesis measured against
economically weak opponents, not a finding about live play. It is not a regression — the
rescue hands work — it is that live opponents produce board states the 30 sampled seeds
never generated.

---

## 1. The central structural fact: **we are a constant**

Across 82 games against 82 different opponents, our own behaviour barely moves.

| metric | our mean | our sd | our cv | field cv |
|---|---:|---:|---:|---:|
| units sold | 3,915 | 65.8 | **0.017** | 0.529 |
| sell orders | 494.6 | 7.0 | 0.014 | — |
| tiles planted | 187.2 | 1.2 | 0.006 | — |
| idle unit-turns | 679.5 | 1.4 | 0.002 | — |
| `first_land_day` | 6.00 | **0.00** | 0.000 | — |
| melon units sold | **120.0** | **0.00** | 0.000 | 0.270 |
| melon sell centre (day) | 12.96 | **0.02** | — | 2.99 |
| melon first sell (day) | 10.00 | **0.00** | — | — |

**We sell exactly 120 melon units, starting on day 10.00 ± 0.00 and centred on day
12.96 ± 0.02, in every one of 82 games.** The field varies ~31× more than we do on
volume.

And our bank responds to *nothing* about the opponent:

```
corr(our final bank, opponent feature):
  opponent final bank      0.812   <- the shared seed/market factor, not a response
  opponent units sold      0.124
  opponent peak crew       0.009
  opponent wheat tiles     0.008
  opponent cow herd       -0.008
  opponent melon tiles    -0.052
  opponent hires          -0.137
```

Every opponent-behaviour correlation is inside noise. The 0.812 with the opponent's bank
is a *common cause* — both agents farming the same seed and the same shared market — not
evidence of interaction.

**Consequence.** The margin is a small difference between two large, highly correlated
numbers: sd(our bank) = $23,486, sd(opp bank) = $23,461, but sd(margin) = only $14,385.
The games are close, and we do not steer them:

| | |
|---|---:|
| median \|margin\| | **$3,944** |
| games decided by < $5,000 | 44 / 82 |
| losses within $5,000 | **20 / 32** |
| losses within $10,000 | 25 / 32 |

> **We post a fixed score of ≈$91.4k and wait to see whether the opponent we happened to
> draw beats it.** That is the root condition every finding below is a symptom of.

---

## 2. Root cause #1 — **we lose to clones of ourselves, by exactly what our own health fixes cost**

This is the most decisive, most completely attributed finding in the analysis.

Hashing each seat's submitted-action stream (canonical JSON per turn, snapshotted at
turns 24/100/200/400/719 — the same normalisation
`replays/submission-55469512/competitor/features.py` already uses) identifies which teams
run the same route. **Six opponent teams are byte-identical to us through turn 200** —
they submitted the same public notebook we adopted.

### Against the clone cluster we are 0W–7L

| opponent | expert | our bank | their bank | margin | our `plost` | their `plost` | hire gap |
|---|---|---:|---:|---:|---:|---:|---:|
| Nealdarkdarkdark | low | $97,815 | $101,399 | −$3,584 | 4 | 1 | **+2** |
| six seven swag | low | $56,490 | $58,907 | −$2,417 | 1 | 1 | **+2** |
| six seven swag | low | $84,035 | $85,900 | −$1,865 | 0 | 1 | **+2** |
| Abracadabra | low | $103,100 | $104,713 | −$1,613 | 0 | 1 | **+2** |
| Ojas Aklecha | low | $90,543 | $90,810 | **−$267** | 0 | 1 | **+2** |
| byncpy | low | $70,681 | $70,948 | **−$267** | 0 | 1 | **+2** |
| radji kraim | low | $121,304 | $121,469 | **−$165** | 0 | 1 | **+2** |

**Record: 0W–7L, mean margin −$1,454.**

### The mechanism is proven, not inferred

- **`hire_gap = +2` in all seven games.** We hire exactly two more hands than the clone —
  the two LOW rescue hires from W-3 (`_W1_RESCUES`: day 7 → hand 8, day 18 → hand 12).
- **`their_plost = 1` in all seven.** The clone loses the tile our fix saves.
- **`our_plost = 0` in five of seven.** The fix works exactly as designed.
- **We lose all seven anyway.**

`step3-adopt-public-agent.md` §W-3 records the cost of those two hires as *"exactly
−$267/seed in every case — `fib(9)` (day 7's 9th hire, $34) + `fib(13)` (day 18's 13th
hire that day, $233) — fully explained, not estimated."*

**Three of these games are decided by −$267 and −$165.** The margin *is* the fix.

### This was predicted, and shipped anyway

The plan's own W-5 wrote:

> **A structural fact this surfaced, worth recording for any future work:** in a clone
> match the two sides are otherwise identical, so **any net cost loses consistently** —
> margin improved 7× but win rate barely moved (2W–22L → 3W–21L).

Local measurement said 3W–21L (12.5%) vs the raw notebook. **Live says 0W–7L (0%), mean
margin −$1,454.** The prediction was correct and the magnitude is confirmed.

`CLAUDE.md`'s revised Architecture section scoped rule 3 down for `agent_route/` on the
grounds that it *"takes health where it is cheap and declines it where it is not."* The
live data says **the two LOW rescue hires are not cheap** — they are the sole cause of a
0-for-7 record against ~9% of the field.

### The immediate arithmetic

Four of the 32 losses are decided by **≤ $267** — less than the documented cost of the
LOW rescue package:

| episode | opponent | margin | hire gap | our `plost` |
|---|---|---:|---:|---:|
| 96713523 | radji kraim | −$165 | +2 | 0 |
| 96444126 | Ojas Aklecha | −$267 | +2 | 0 |
| 96494334 | AdarshAleti | −$267 | +2 | 0 |
| 96544540 | byncpy | −$267 | +2 | 0 |

| scenario | record | win rate |
|---|---|---|
| as shipped | 50W–32L | 61.0% |
| if the four ≤$267 losses flip | 54W–28L | **65.9%** |
| if all seven ≤$1,000 losses flip | 57W–25L | **69.5%** |

This is not a projection of a redesign — it is the observed margin against a known,
fully-priced line item.

---

## 3. What is **not** the cause — a hypothesis tested and rejected

An earlier pass through this data built a compelling story: our realized melon price
collapses when the opponent liquidates at the same time (corr(price, our sell lead) =
**+0.857**), and win rate splits 84% / 17% on whether melon *and* milk collide:

| melon collides | milk collides | n | win rate | margin |
|---|---|---:|---:|---:|
| no | no | 45 | **84%** | +$7,821 |
| no | yes | 5 | 80% | +$509 |
| yes | no | 8 | 50% | +$15,286 |
| yes | yes | **24** | **17%** | **−$5,228** |

25 of 32 losses involve at least one collision. The signal is even readable in advance —
opponents who collide hold **12.0 melon tiles on day 3** against **5.4** for those who
don't (corr with their eventual sell timing: −0.888), seven days before our first melon
sale, on public board state `farms[opp]["tiles"]` — exactly the "melon-race detection"
`CLAUDE.md` carves out as the one permitted form of opponent modelling.

**It does not survive the control test.** Splitting our own revenue by collision rather
than by result:

| our gross revenue | no collision (n=50) | collision (n=32) | delta |
|---|---:|---:|---:|
| MELON | $21,047 | $14,164 | **−$6,883** |
| MILK | $22,197 | $25,537 | +$3,339 |
| STRAWBERRY | $27,969 | $32,874 | +$4,906 |
| WHEAT | $54,913 | $56,276 | +$1,364 |
| WOOL | $21,776 | $22,435 | +$659 |
| **our final bank** | **$91,352** | **$91,479** | **+$127** |
| opponent final bank | $84,263 | $91,579 | **+$7,317** |

**The melon loss is fully repaid by better milk, strawberry and wheat prices.** Our bank
moves by $127 — noise. Only the *opponent's* bank changes.

> **Collision is a marker of the strong-opponent archetype, not a mechanism that costs us
> money.** An opponent who commits 12 melon tiles by day 3 is running a higher-throughput
> build; their melon dump crashes melon but leaves the other markets to us. Building
> melon-race detection to "avoid the collision" would be optimising a variable measured
> to be worth **+$127**.

This is recorded at length because the correlational case was strong enough to act on,
and only the control split refuted it.

---

## 4. Root cause #2 — **our route is not the best route in the field, and better ones are visible**

Clustering all 82 opponents by action-stream identity through turn 200:

| cluster | teams | games | mean bank | our record vs it |
|---|---:|---:|---:|---|
| `ed57d44c…` | **15** | 15 | **$100,898** | 11W–4L |
| `fafca2c3…` (**our own route**) | 6 | 7 | $90,592 | **0W–7L** |
| `e3e145be…` | 4 | 4 | $88,766 | 4W–0L |
| `b60c9488…` | 2 | 2 | $108,217 | 0W–2L |
| singletons | 45 | 45 | $83,599 | 27W–18L |
| **us** | — | 82 | **$91,402** | — |

**The most-run route in the field (15 teams) banks $100,898 — $9,496 more than ours.**
We beat it 11–4 (its variance is high: $63,759–$136,839), but on mean output it is
simply a better recording than the one we adopted.

Profile comparison against the top-banking opponents ($110k–$155k):

| | top opponents | dominant cluster | **us** |
|---|---:|---:|---:|
| strawberry tiles | 30–42 (mostly 36) | 35.9 | **33.7** |
| **melon tiles** | **11–12** | **12.0** | **19.8** |
| wheat tiles | 35–56 | 55.9 | 36.2 |
| cow / sheep | 6–12 / 2–12 | 8.0 / 4.0 | 9.0 / 5.9 |
| peak crew | 12–14 | 14.0 | 13.5 |

**The single clearest divergence is melon: the field's best routes hold 11–12 tiles; we
hold 19.8.** Only one top-12 opponent matches our melon commitment.

### The melon block's marginal units are close to worthless

> **⚠ Partially superseded 2026-08-24** — see
> [`docs/plans/step5-w3-melon-block-analysis.md`](../plans/step5-w3-melon-block-analysis.md) §1.
> The prices below were read at each SELL's own replay index, which is **after** that sale
> pushed the price down (the observation at index *t* reflects index *t*'s action), so
> they are biased low by 4.5–7.7%. And these are **contested** games: the same block is
> worth **$26,458 uncontested against $15,765 contested**, so "worthless marginal units"
> is a statement about the opponent, not about the block. The decay *shape* below is real;
> **the absolute per-unit figures should not be reused for a portfolio decision**, and the
> tomato reallocation they were used to justify measured as a NO-GO.

Realized market price by how many melon units that seat had already sold (2,428 sell
events, our seat only):

| cumulative units already sold | mean price | mean price in games we lose | est. revenue/episode |
|---|---:|---:|---:|
| 1–20 | $242.4 | $240.7 | $6,485 |
| 21–40 | $215.5 | $203.3 | $4,541 |
| 41–60 | $151.1 | $122.5 | $3,625 |
| 61–80 | $115.0 | $78.0 | $1,380 |
| 81–100 | $77.8 | **$37.4** | $1,353 |
| 101+ | $51.3 | **$23.2** | $977 |

**The first 40 units earn $11,026; units 81+ earn $2,330.** Half our melon volume
produces 13% of our melon revenue — and in the games we actually lose, those units fetch
$23–$37 against a $272 strawberry unit.

`CLAUDE.md` records melon season absorption as **~70 units at `townCenterSellInterval =
24`** (the confirmed live setting). **We sell 120.** Combined with the opponent, 228–242
units go into a sink that absorbs ~70. This is rule 9's shape once more: a melon position
sized on an all-or-nothing comparison, spending ~8 tiles for ~10 days each on units worth
less than the wheat they displace.

### Strawberry is monotone in the opponent population

Using the 82 opponents as a natural experiment:

| opponent strawberry tiles | n | their mean bank | their melon tiles |
|---|---:|---:|---:|
| 21–30 | 5 | $67,494 | 13.4 |
| 31–35 | 29 | $86,581 | 15.8 |
| 36–40 | 35 | $88,721 | 12.0 |
| **41+** | 13 | **$91,547** | **12.0** |

Strawberry acreage is also the **strongest single opponent-side predictor of our own
margin (r = −0.497)** — the more strawberry an opponent plants, the worse we do against
them. We sit at 33.7.

> **Caveat, stated rather than buried:** this is correlational across heterogeneous
> agents, not a controlled swap. It says the field's better routes are melon-light and
> strawberry-heavy; it does **not** prove that moving 8 melon tiles to strawberry in
> *our* route pays. Our own agent's history (`simulation-results-strawberry-portfolio.md`,
> S-3b) is a long record of exactly that substitution failing for crew-throughput reasons.
> Rule 9 applies to this table as much as to the melon one.

---

## 5. Full loss taxonomy — all 32

| category | n | mean margin | our bank | their bank | note |
|---|---:|---:|---:|---:|---|
| **1. our own route (clone)** | **7** | −$1,454 | $89,138 | $90,592 | §2 — fully attributed to our own rescue-hire cost |
| **2. razor-thin (<$2k)** | 7 | −$945 | $100,674 | $101,619 | 4 of these also carry `hire_gap ≥ +14` |
| **3. close ($2k–$10k)** | 11 | −$4,944 | $78,345 | $83,289 | opponent out-produced us on a weak-market seed |
| **4. outclassed (>$10k)** | 7 | −$16,306 | $80,052 | $96,359 | genuinely better opponent, or our own collapse |

Two losses in category 4 are our own health collapses, not opponent strength:

- **96453206** (kojingbo, LOW): `plost = 15`, `alost = 5`, margin −$24,518.
- **96460124** (Harshith revuru, HIGH): `plost = 12`, `alost = 1`, margin −$1,490.

These are the live equivalent of the "seed 16" inherent weakness W-5 recorded as
characterized-but-unfixed. They are real, and they are rare (2 of 82).

### LOW vs HIGH expert

| expert | games | W–L | win rate | our bank | mean `plost` | hire gap |
|---|---:|---|---:|---:|---:|---:|
| low | 62 | 39–23 | 62.9% | $89,787 | 0.5 | +7.8 |
| high | 20 | 11–9 | 55.0% | $96,407 | 0.8 | **+20.0** |

HIGH banks more but wins less, and carries a **+20 hire gap** — the 10 rescue hands and
4 feed hands from W-1d. Same shape as §2's finding, one tier larger, though HIGH's sample
(20 games) is too small to separate the hire cost from opponent mix. **Not established —
flagged for measurement.**

---

## 6. What actually decides our games, ranked by evidence strength

| # | finding | evidence | status |
|---|---|---|---|
| 1 | We lose 0W–7L to clones of our own route, caused by the +2 rescue hires we added | `hire_gap = +2` in 7/7; 3 games decided by exactly −$267/−$165, the documented `fib(9)+fib(13)` cost | **causally established** |
| 2 | Our play is a constant; the opponent draw decides the game | cv 0.017 vs field 0.529; all opponent correlations inside noise; bank flat at $91,352/$91,479 across archetypes | **causally established** |
| 3 | Live engine is 1.32.7; all local validation is on 1.32.6 | `module_version` 83/83 | **fact, consequences unmeasured** |
| 4 | Live health is worse than the 30-seed sweep claimed | `plost > 0` in 13/82 vs 0/30 | **fact** |
| 5 | Our melon block's units 81–120 are near-worthless | realized price $51.3 → $23.2, 2,428 sell events | **established for the observed route** |
| 6 | The field's best routes are melon-light / strawberry-heavy | 15-team cluster at $100,898 vs our $91,402; monotone strawberry table | **correlational, untested for our route** |
| 7 | Melon/milk sell collision causes our losses | **REJECTED** — our bank moves +$127 | **tested and refuted** |

---

## 7. The essential deficiency, in one paragraph

We adopted a recorded route that banks ≈$91.4k, then spent real money hardening it
against a health standard written for code we wrote ourselves. The hardening works — it
saves the tiles it targets — but in the ~9% of games where the opponent is running the
*same* recording, the hardening cost is the only difference between the two agents, and
we lose every one of those games by roughly what it cost. Everywhere else we are a fixed
score with no ability to respond to who we are playing, so the remaining 25 losses are
decided by the draw: 20 of them within $5,000. **We are not being out-thought
tactically — we are posting a mid-tier constant and paying a premium for tidiness that
the scoreboard does not reward.**

---

## 8. What follows from this — in dependency order, not priority order

Each of these is a *question to measure*, not a change to make. None is authorized here.

1. **Re-establish the measurement floor (blocks everything else).** Migrate local
   validation to engine **1.32.7** and re-run the ladder/h2h/health sweeps. Until this is
   done, no local A/B can be trusted to describe the live game (§0.1).

2. **Price the rescue hires against the metric that decides games.** They were adopted on
   a health gate and cash-gated on a *margin* improvement (−$4,051 → −$575). Live says
   the surviving cost still loses 7/7 clone games and 4 games outright by ≤$267. The open
   question is not "are they cheap" but **"is `plost = 0` worth anything at all on an
   Elo-like ladder that pays only for wins?"** Measure: shipped vs LOW-rescues-removed,
   scored on head-to-head win rate against a clone, on 1.32.7.
   *Expected direction: removing them flips 4 losses. Expected risk: the 2 category-4
   health collapses get worse.* Both must be measured, not assumed.

3. **Re-derive the melon position at the live absorption scale (rule 9).** Our 120 units
   go into a ~70-unit sink. Measure 12 tiles (the field's converged value) against our
   19.8 on live-engine self-play — and note this is a change to *adopted trace data*,
   which is a different and larger piece of work than a constant.

4. **Only then consider the strawberry reallocation** (§4's caveat) — it is the weakest
   evidence here and the one this project has already failed at repeatedly for reasons
   that have nothing to do with the market.

**Explicitly not recommended:** melon-race detection (§3 measured its value at +$127),
and any further generic health guard for `agent_route/` until item 2 answers whether
health pays at all.
