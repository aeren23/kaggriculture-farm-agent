# Step 13 — The floor is the game

**Written 2026-09-05.** 25 days to the 2026-09-30 code deadline. Supersedes the adoption
track. Every number below is from the live board or the 169,652-episode public corpus pulled
today, not from a local bench.

---

## 0. Where we actually stand

    rank 1560 / 7736      score 1544.1 (agent_v48, active)
    top-10 cutoff 2830.7  top-100 cutoff 2591.1  leader 3051.6

| submission | date | live score |
|---|---|---:|
| 55727292 — **our own `agent_route` + 1.32.7 sync** | 08-23 | **1727.1** |
| 55680246 — `agent_route` (first) | 08-22 | 1680.2 |
| 55750947 — W-5 ripeness front-run | 08-24 | 1667.7 |
| 55868012 — `agent_v48` (adopted) | 08-29 | 1544.1 |
| 55803849 — melon-20 revert | 08-26 | 1442.9 |
| 55923346 — `agent_frontier` (adopted) | 08-31 | 1315.1 |

**Our own agent is our best live result, and both adopted packages are worse than it.**

One caveat stands: 1727.1 is **frozen** — that submission's last sampled episode is 2026-08-25,
while `agent_v48` was still playing on 09-03 — so it was earned against an earlier, weaker field.

> **A second caveat was drafted here and then measured away, on 2026-09-05.** It read
> "`agent_frontier` is five days old; 1315.1 may be an unconverged rating rather than a verdict."
> **That is wrong, and the user's original reading was right.** Calibrated against 528
> submissions with ≥40 sampled episodes
> (`field_scan_2026-09-05/episode_arrival_rate.py`, `rating_convergence.py`):
>
> * every submission starts at exactly **600** — median, p10 and p90 all 600;
> * **49 sampled episodes land in the first 3 hours**, 71 by hour 6, 95 by hour 24;
> * a rating is within **−130** of its converged value by episode 20 and **+3** by episode 40.
>
> So a submission converges in **2–3 hours**, not days. At five days old, `agent_frontier`'s
> 1315.1 is a settled number. It really is worse than `agent_v48`.
>
> **The reading rule this buys us:** a fresh submission can be read at **+6 hours** (median gap
> to converged **+36**), but the p90 gap at that age is still **+485** — so read it as a range,
> and never act on a single early number. Residual wander once converged is ~**60** points
> (median spread across a submission's last 20 episodes), which makes 1727.1 vs 1544.1 a real
> difference and 1727.1 vs 1667.7 not one.

## 1. Adoption is finished, and the reason is measurable

`top100_families.py` clustered the top-100 on `stream_h100` — identical actions to **turn 100,
day 4** — and reported that our packages hold ranks #4/#5. Re-run at every available cut:

| cut | distinct families in top-100 | do any of our four fingerprints appear? |
|---|---:|---|
| t24 | 43 | no |
| **t100 (day 4)** | 54 | **yes — `agent_route` 9 teams, `agent_v48` 6, `agent_frontier` 1; best 2,893** |
| t200 (day 8) | 71 | **no** |
| t400 (day 16) | 90 | **no** |
| t719 (final) | 92 | **no** |

**We share the top's first four days and nothing after.** By day 8 our action stream has
diverged from every single top-100 team. And the top-100 is **92 distinct routes among the 94
teams sampled** — it is not a field of clones, and there is no package left to copy.

> This corrects [`adoption-ceiling-was-wrong-2026-08-31.md`](../analyzes/adoption-ceiling-was-wrong-2026-08-31.md),
> which read a day-4 prefix match as a route match. The correction is in our favour: it explains
> why adoption plateaued at ~1,550 while our own build reached 1,727.

## 2. The portfolio question is solved, universally, and is not the gap

Median board by live rating band, from `episode_features.csv` (n = 169,652 seat-rows):

| band | n | tiles | STRAW | MELON | WHEAT | CARROT | crew | land day | median bank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| top-10 (>2830) | 328 | 198 | 37 | 19 | 133 | 5 | 14 | 6 | 88,285 |
| top-100 (>2591) | 5,022 | 192 | 37 | 19 | 133 | 6 | 13 | 6 | 88,434 |
| 2000–2591 | 35,526 | 194 | 37 | 19 | 134 | 5 | 14 | 6 | 87,119 |
| 1500–2000 | 42,460 | 198 | 38 | 18 | 134 | 5 | 14 | 6 | 86,404 |
| 1000–1500 | 62,797 | 187 | 37 | 18 | 127 | 5 | 14 | 6 | 85,193 |
| **us** (10 sampled episodes) | 10 | 187 | 34 | — | 132 | — | 12 | — | **86,978** |

A team rated 1,500 farms the same board as a team rated 2,900 and banks within 3%. **Stop
spending days on portfolio.** Our own median bank is competitive with the top-10's.

## 3. What does separate the field

Worst and best bank decile across the whole corpus:

| | worst decile | best decile |
|---|---:|---:|
| final bank | 39,583 | 137,042 |
| tiles planted | 174 | 186 |
| strawberry planted | 37 | 41 |
| peak crew | 12 | 14 |
| **strawberry price floor reached** | **$1** | **$120** |
| **milk price floor reached** | **$1** | **$160** |
| melon price ceiling | 272 | 272 |

Correlation of final bank with, across 169,652 episodes:

    price_milk_min        +0.391      <-- strongest single predictor
    peak_crew             +0.303
    price_strawberry_min  +0.264
    plants_strawberry     +0.178
    first_land_day        +0.141
    tiles_planted         +0.047      <-- essentially nothing

**A 3.5x difference in bank sits on a 7% difference in board.** What actually differs is
whether strawberry and milk bottomed at $1. Games are lost by selling into a floor, not by
farming less.

This is structurally forced, and CLAUDE.md's own table says why: strawberry's standing-
oversupply threshold is **62 units** and milk's is **76** — the two smallest of any good the
field farms. Both players plant ~37 strawberry and run a herd. Two boards of identical
production empty into one market with 62 units of headroom.

## 4. Our specific profile: widest distribution in the field

| group | bank p10 | median | p90 | sd |
|---|---:|---:|---:|---:|
| top-10 | 55,762 | 88,285 | 127,611 | 26,708 |
| 1000–1500 | 52,308 | 85,193 | 124,996 | 28,139 |
| **us** | **49,775** | 86,978 | **145,759** | **29,001** |

Our best games beat the top-10's best (145,759 vs 127,611). Our worst games are the worst in
the table. **Elo is lost in the p10.** CLAUDE.md's stated goal — "optimized for reliable win
rate, not maximum score … reducing variance beats chasing the leaderboard top" — is exactly
right, and we have been optimising the wrong end of our own distribution.

`n = 10` for our row. Directional, not conclusive; Phase 1 exists to make it conclusive.

Health is clean and is not a confound: **11 of 11 sampled episodes ran the full 719 turns on
engine 1.32.7**, no timeouts, no crashes.

## 5. The thesis

> This is not a farming competition. It is a **market-timing competition on a solved farm.**
> Both players plant the same board into a market with 62 units of strawberry headroom and 76
> of milk. Whoever sells second sells into $1. Rating is decided in the tail.

We already built the one instrument that speaks to this and pointed it at the wrong lever:

* the opponent's melon bucket is **99% classifiable at day 8**;
* their remaining premium supply is **computable from their visible board**, beating "assume
  average" by **36–67%** from day 12;
* the resulting price path beats persistence in **44 of 48** cells.

Every action we then tested was a **volume** change — plant less melon (−$1,870), divert late
strawberry (−$24k), hold stock (−$284) — and all lost, correctly: in a shared market our supply
both earns for us and suppresses the opponent, so cutting it loses both halves. **The lever is
not how much we produce or how long we hold. It is the order in which the two boards hit the
market.** That is what the forecast predicts and what we never used it for.

---

# The plan

Five phases, each with a gate that can fail and stop the next one. Sequential — a later phase
built on an uncalibrated bench is how the last three weeks were spent.

## Phase 0 — Put our own agent back on the board (1 day)

Both live slots currently run adopted packages that score below our own build. Re-submit the
`agent_route` + 1.32.7 lineage so our best code produces a **moving** number instead of a
frozen one from a weaker field.

* **Do:** ~~rebuild `agent_route` at current HEAD~~ — **not HEAD.** HEAD is `1ee703f`, which
  scored **1442.9**. The 1727.1 build is `396c62f` ("Adopt preemption + no-rescue"), and the two
  differ by +149/−16 lines: the 08-26 "revert to melon-20 tables" commit reverted the tables but
  kept the W-5 ripeness signal added in `ca43157`, whose own submission scored 1667.7. Submit the
  exact source behind the best live score — `git show 396c62f:agent_route/main.py`,
  sha256 `22940852ef7a1ddc…`.
* **Status: DONE 2026-09-05.** Bundle at `build/p0_submission.tar.gz` (40,635 bytes, one
  `main.py` at the root, matching the format of every prior submission). Checklist, 5 seeds each
  against `random` and `starter`: 5/5 clean, 5/5 beat starter, median bank vs starter
  **$179,598** against a $25,000 gate, worst episode **10.6 ms/step** through `env.run()` against
  a 1,000 ms live budget, 720/720 turns every episode, 0.086 MiB against a 100 MiB limit. The
  extracted bundle was re-run and reproduces the pre-bundle banks byte-for-byte.
  *(The user submits — never this agent.)*
* **Read at: +6 hours, as a range.** By then a submission has ~71 episodes and a median gap of
  **+36** to its converged rating — but a p90 gap of **+485**, so a single flattering number
  means nothing. Converged wander is ~60 points, so treat anything inside ±60 of 1727 as "the
  same build performing the same way", and only a move beyond that as information.

## Phase 1 — Autopsy our own worst live games (2–3 days)

We have never looked at a bad game of ours turn by turn. The corpus gives us the episode ids
and the replay CDN gives us the full stream.

* **Do:** pull our lowest-bank live episodes from
  `https://www.kaggleusercontent.com/episodes/{id}.json`; reconstruct the market inventory and
  price for strawberry, milk, wool and melon on every turn; mark each floor event ($1 touch)
  and attribute it — **our sell volume, the opponent's, or cumulative season glut.**
* **Gate:** we can name the mechanism for at least **3** of our worst games, in one sentence
  each, with the turn number. If floor events do not appear in our bad games, the thesis in §5
  is wrong for *us* and this plan stops here rather than proceeding on a field-wide statistic.
* **Why first:** §3 is a field-wide correlation. §4's `n = 10` is not enough to assume it is
  *our* mechanism. This is the cheapest possible test and it can kill the plan.

## Phase 2 — A bench that reproduces the tail (2–3 days)

Our benches are known to overstate — the recorded figure is up to **1.67×**, because no local
opponent floods the shared market. `bench_opponent_panel.py` reproduces the live **median** to
1.6%, which is the wrong statistic: §4 says the money is in p10.

* **Do:** extend the panel until it reproduces our live **p10 (49,775), median (86,978) and sd
  (29,001)** together, by giving panel opponents the field's real production schedule (37
  strawberry / 19 melon / 133 wheat / crew 14 / land day 6 — §2) rather than a weakened mirror.
* **Gate:** bench p10 within **10%** of live p10, and bench sd within 20% of live sd, on ≥64
  episodes. Rule 6 applies in both directions — a bench that is suspiciously kind is the failure
  mode we have already paid for twice.
* **Note:** this gate is the single most important line in the plan. Everything after it is
  measured on this bench.

## Phase 3 — Floor avoidance (1 week) — the core work

Whatever Phase 1 names, fixed. The candidate mechanisms, in the order the data suggests:

1. **Our own sell batching.** If we dump into our own crash, the fix is order splitting, and it
   is cheap — the engine's price is a deterministic function of inventory that we can read every
   turn, so the agent can compute the exact realized price of the *next* unit before selling it.
   A marginal-revenue stop ("stop selling this good when the next unit clears below X") is a
   guard-layer change, which §5's history says is the only layer that has ever been safe to
   touch.
2. **Endgame liquidation ordering.** Unsold inventory scores zero, so both players are forced to
   dump. If our p10 games are day-28–30 dumps into a floor, selling the steep goods earlier is
   worth more than the inventory it leaves behind. This is the *opposite* of the hold policy we
   measured at −$284, and it is testable on the same harness.
3. **Herd sizing against milk headroom.** `price_milk_min` is the strongest predictor in the
   whole corpus. Milk's threshold is 76 units and the field runs a herd into it from both sides.

* **Gate:** bench p10 improves by **≥$4,000** with median not worse by more than $1,000, under
  **two** configurations (development rule 7). Ship on that; do not ship on a median gain.

## Phase 4 — Opponent-conditioned sell ordering (1 week, only if Phase 3 leaves headroom)

This is where the opponent model finally does work. From day 8 we know their bucket at 99%; from
day 12 we forecast their remaining premium supply 36–67% better than an average assumption. That
forecast names **the day their strawberry and milk will land**.

* **Do:** shift our own liquidation of the steep goods to clear **before** the forecast landing
  day, sized by the forecast rather than by a fixed schedule. Not a hold, not a volume change —
  a reordering.
* **Gate:** the same p10 gate as Phase 3, and it must beat a **forecast-blind** version of the
  same reordering. If a fixed calendar shift captures the whole gain, the model is not earning
  its place and we ship the simpler thing.
* **Why this is the original contribution:** §1 says there is no package to copy and 92 of the
  top's 94 routes are distinct. Nobody can adopt this, because it is built on an instrument we
  measured ourselves.

## Phase 5 — Ship and monitor (remaining days)

* Submit, then read the live p10 rather than the score for the first three days — the score is a
  lagging Elo and will mislead early, exactly as `agent_frontier`'s 1315.1 currently does.
* Keep one slot on the best-known build at all times. Never run two experiments live at once
  without a fingerprint to tell their episodes apart.

---

## What we stop doing, explicitly

* **Adopting packages.** §1: we hold day 4 of the top and nothing else, and the top is 92
  distinct routes. There is nothing left to take.
* **Portfolio tuning.** §2: identical from rank 1,500 to rank 1.
* **The island-GA line.** Closed 2026-09-01 —
  [`ga-w2-the-schedule-is-incoherent-2026-09-01.md`](../analyzes/ga-w2-the-schedule-is-incoherent-2026-09-01.md).
* **Optimising the median.** §4: our median is already top-10 class. Our p10 is not.

## Honest odds

Top-10 needs **+1,286 rating points in 25 days**, and no single change in this project's history
has been worth more than a few hundred. The plan's realistic target is the **top-100 band
(2,591)**, reached by turning our own distribution from the widest in the field into a narrow
one at the same median. Top-10 stays on the table only if Phase 4's reordering is worth
substantially more than any lever we have measured so far — which is possible precisely because
no one else has the instrument, and unproven because we have never once traded on it.

Phase 1 can kill the whole thesis in three days. That is the point of running it first.

---

## Reproduce every number above

    .venv/Scripts/kaggle.exe competitions leaderboard -c kaggriculture --download
    .venv/Scripts/kaggle.exe competitions submissions -c kaggriculture
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/live_standing.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/family_by_cut.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/band_profiles.py
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/decile_split.py

Corpus snapshot: `data/external/episodes_0901/`, pulled 2026-09-05, 169,652 seat-rows.

---

# Progress log

## P0 — CLOSED 2026-09-05, and its gate returned the answer it was built to detect

Submitted as **56035225**, the exact source behind our best live score (`396c62f`,
sha256 `22940852ef7a1ddc…`). Live after two days: **1330.7**.

The gate read: *"near 1,700 → the base for everything after; near 1,400 → the field moved and
Phase 1 targets that instead."* It landed at 1330.7, and the standing on 2026-09-07 is:

    agent_v48   (adopted)  1548.4
    frontier    (adopted)  1348.0
    agent_route (ours)     1330.7

**§0's headline was wrong and is corrected here.** "Our own agent is our best live result" rested
on 1727.1, which was never converged: that submission's sampled ratings ran
**1820 → 1796 → 1782 → 1746**, monotonically declining, and it stopped playing on 08-25 with the
score frozen mid-fall at 1727.1. Re-run today under identical conditions the same code converges
at **1330.7**. Ladder drift explains at most ~126 points of the difference
(`ladder_drift.py`: daily median 1842 on 08-23, 1968 on 09-05) — the rest was the frozen number
never being real.

This does not reopen adoption (§1 stands: we match zero top-100 teams past day 4, and the top is
92 distinct routes). It does mean **`agent_v48` is our strongest current base**, and that the
Phase 3/4 work — being guard-layer selling logic — sits on top of whichever base we choose.

## P1 — CLOSED 2026-09-07. The thesis survives; the cause is a fourth mechanism.

Full evidence:
[`p1-the-shop-draw-is-the-variance-2026-09-07.md`](../analyzes/p1-the-shop-draw-is-the-variance-2026-09-07.md).

**Gate met:** the mechanism is named for all seven of our live episodes, with turn numbers.
Seven of seven floor at least two goods; our realized price for the same good swings
$7 → $252 (milk) and $15 → $218 (strawberry).

**The cause is none of the three the plan listed.** Market inventory caps at exactly CLAUDE.md's
own standing-oversupply thresholds (+62 strawberry, +76 milk, +59 wool → $1), and two episodes
with **byte-identical sell schedules from both players** end at $1 and $183. What differs is the
**town's shop draw** — `YARN_STORE` is wool's only buyer; strawberry has four, milk three —
which is exogenous but **visible in `obs["town"]["unlocked_shops"]` from day 1**.

Confirmed on 40 self-play episodes, both seats identical, so the draw is the only variable:
bank correlates **+0.661** with the strawberry-buyer count at day 10, a **$46,661** swing between
a 0-buyer and a 3-buyer draw. The strongest predictor in the whole 169,652-episode corpus was
+0.391.

**Plan changes:** Phase 3 candidate 1 (sell batching) retired — we already sell in 3–6 unit
orders across 37–97 turns. Candidate 2 (endgame ordering) weakened — a quiet day is worth $3–4.
**Phase 3 is redirected to draw-conditioned selling and allocation.** Phase 2's bench gate gains
a requirement: the panel must reproduce the *draw distribution*, since a bench on one shop draw
cannot measure a draw-conditioned policy at all.

## P2 — CLOSED 2026-09-07. Gate passes, and it explains the 1.67x memory.

`p2_calibrated_bench.py`, 120 episodes. Self-play reproduces the live tail:

| arm | p10 | median | sd | vs live |
|---|---:|---:|---:|---|
| `agent_route` self-play (n=48) | 54,355 | 89,4xx | 25,0xx | p10 **+9.2%**, sd −13.7% |
| `agent_v48` self-play (n=48) | 48,466 | 82,185 | 27,414 | p10 **−2.6%**, sd −5.5% |
| `agent_route` vs `pass` (n=24) | 114,009 | 160,582 | 29,926 | median **+85%** |
| live (n=11) | 49,775 | 86,978 | 29,001 | — |

Gate: p10 within 10% and sd within 20% — **both self-play arms pass**. The draw distribution is
reproduced as well, so a draw-conditioned policy can be measured per bucket.

**The `pass` arm overstates the self-play median by 1.80x.** That is the recorded "benches
overstate up to 1.67x" note, now reproduced *and attributed*: the inflation is the missing
opponent, not the harness. One player cannot glut a shared market.

## P3a — NO-GO 2026-09-07. Withholding is unilateral disarmament.

Full evidence:
[`p2-p3-the-draw-sets-the-bank-not-the-margin-2026-09-07.md`](../analyzes/p2-p3-the-draw-sets-the-bank-not-the-margin-2026-09-07.md).

The headroom guard clamps our SELL orders to the room left under each good's threshold, releasing
at the endgame and when the shed nears capacity. 24 paired seeds, unguarded base as opponent:

    BASE (self-play)   p10 56,899   median 89,858       --     4-3-17
    p3_route           p10 52,033   median 79,630   -9,920     0-24-0
      poor draw (n=9)   median -5,186    p10 -18,075
      rich draw (n=15)  median -13,662   p10 -37,937

**Zero wins in twenty-four games, losing in both draw buckets.** The headroom we decline to use
is headroom the opponent fills at the good price, and our withheld units pile into a 100-item
shed whose overflow is discarded nightly.

**Two prior measurements made the ceiling knowable before the run, and they were taken first:**
our shed is empty most days (peak 30 strawberry / 10 milk), so there is nothing to pull forward —
only $1,536–$2,484 of strawberry idles at a healthy price all season; and units sold at $1 are
worth $1, so P1's "239 units at the floor" is a symptom worth ~$239, not a cost.

## Where the margin actually goes — the finding that outlives P3a

Step 13 said "Elo is lost in the p10". P1 found the p10 is the draw. **The market is shared, so
a poor draw is poor for both players** — `corr(draw, our bank) = +0.691` but
`corr(draw, our margin) = +0.443` (n=7). A low-bank game is not a lost game.

In our worst live game (104638592, a 1-buyer town, −$19,288) the opponent did **not** out-earn
us: our estimated gross is *higher* (≈87,500 vs ≈85,400), and the season's hire bill differs by
only $2,243 against a mean crew of 9.4 vs 9.6. What differs is **when the money arrived**:

    day    ours    theirs
      9   1,474    2,348
     12   8,754   20,522     <- the gap opens here and never closes
     29  41,503   60,791

Gross through day 12: ours 26,552, theirs 38,101 — **60% of the final gap, nine days before
strawberry touches the floor.** They sell milk from day 8 and we start on day 12; we produce
*more* milk over the season (335 vs 270 units) and realize **$33/unit against their $60**. Our
shed is empty before day 12, so we are not withholding — **our herd comes online later.**

That is a schedule property, not a selling policy, and it is the same shape as the island-GA
diagnosis ("the executor barely trades") reached from live data instead of simulation.

## P4 — NO-GO 2026-09-07, and the diagnosis it was built on was mis-attributed

**The correction first, because it invalidates the premise.** The four replays the day-8-to-12
diagnosis rests on — 104638592, 102603296, 105195389, 104680933 — are all **`agent_v48`**
episodes, not `agent_route`. Checked against `episodes.csv`, our three `agent_route` episodes are
98047936 (73,898), 99411753 (71,654) and 98068507 (**145,759**, our best game).

Run side by side on the same seed, the two builds open completely differently:

    agent_route  d0: BUY_ANIMAL COW 2, SHEEP 2, HIRE 5, SELL WHEAT 3   first MILK sale: day 8
                 COW on pasture d2..d12:  2  3  3  4  4  6  6  8  8 10 10

    agent_v48    d0: BUY_ANIMAL SHEEP 4, HIRE 2   (no cows)            first MILK sale: day 12
                 COW on pasture d2..d12:  0  0  1  1  2  6  8  9 11 11 11

**The "$2,000 on four sheep, first cow on day 4, milk from day 12" opening is `agent_v48`'s.
`agent_route` already does the thing the winning opponent did** — two cows on day 0, milk from
day 8. The mechanism found in §"Where the margin actually goes" is real, and it is a gap between
*v48* and its opponents, which our own route already closes.

**And it does not explain the ladder anyway.** `agent_route` converged at 1330.7 and `agent_v48`
at 1548.4 despite the worse opening, so whatever separates them on the ladder is not this.

### The arms, measured anyway, 16 paired seeds

| arm | p10 | median | vs base | W-L-T |
|---|---:|---:|---:|---|
| BASE (self-play) | 56,899 | 91,314 | — | 1-3-12 |
| `p4_feed` (+20 wheat, days 0-1) | 56,899 | 91,314 | **+$0** | 1-3-12 |
| `p4_sell` (SELL WHEAT from day 0) | 54,698 | 96,174 | **+$274** | **0-16-0** |
| `p4_swap2` (2 day-0 SHEEP → COW) | 16,048 | 36,246 | **−$56,304** | **0-16-0** |

* **`feed` never fired** — byte-identical to base, 12 ties of 16. The cash gate blocks it, which
  is the finding: **the guard layer cannot reach the opening at all.** The route commits the
  entire $3,000 at day 0 hour 1 and then holds **$106 / $23 / $169 / $10** at the target hour on
  days 0–3. No appended purchase can ever afford a $400 cow.
* **`sell` gained $274 of bank and lost all sixteen games.** A textbook demonstration of why bank
  is the wrong gate: our early wheat sales lifted our own bank a little and the opponent's more.
* **`swap` is rule 10's ninth confirmation.** Converting two day-0 SHEEP purchases into COW
  purchases — same `PASTURE` structure, $500 → $400 — made the herd *smaller* (8 cows by day 10
  → 4) and cost 62% of the bank, worse in both draw buckets. The damage landed on the herd, which
  the edit never touched.

**Conclusion: the opening is a route-package property and is not reachable additively.** Rule 10's
escape hatch — replace the package, don't edit a term — is the only door, and it is the door this
project already measured at ~2 weeks when the island-GA line was closed.

> **A build bug worth recording.** The first swap arm measured byte-identical to base and read as
> "no effect". It was "never ran": the `room <= 0` early return fired before the swap, and the
> one turn the swap must reach — day 0 hour 1 — is exactly the turn whose 10-order queue is
> already full. A substitution needs no room; checking for room first silently disabled it. Same
> defect class as four earlier ones in this project.

## P5 — the one rule-10-legal lever, checked and found already correct

`v48_route_profiles.py` re-read for animals rather than melon shows the six recorded routes are
**not** interchangeable, and they differ on exactly P1's axis:

    default / farm_fast   134 wheat  20 carrot  41 straw   11 COW    4 SHEEP
    yarn_fast             132 wheat  12 carrot  32 straw    6 COW   10 SHEEP
    yarn_second           128 wheat  12 carrot  39 straw    6 COW   10 SHEEP
    yarn_third            133 wheat  12 carrot  34 straw    9 COW    6 SHEEP

`yarn` is YARN_STORE, wool's only buyer — worth $231–249 a unit where it unlocks and **$1** where
it does not. **v48 already carries a draw-conditioned allocation lever**, and changing which whole
recorded table runs is the one edit rule 10 permits: the tables stay byte-identical, only the
decision function moves.

Its rule, decoded from the bundled `v48.fast_route_router`:

    shops[0] == YARN_STORE     step >= 88   -> yarn_fast
    shops[0] == FARMERS_MARKET step >= 120  -> farm_fast
    shops[1] == YARN_STORE     step >= 153  -> yarn_second
    shops[2] == YARN_STORE     step >= 216  -> yarn_third (two whitelisted prefixes only)
    otherwise                               -> default

Forced-route arms, 20 paired seeds, bucketed by whether the town ever opens a YARN_STORE:

| arm | p10 | median | vs base | W-L-T |
|---|---:|---:|---:|---|
| BASE (stock v48) | 50,835 | 86,148 | — | 2-2-16 |
| `p5_default` — never switch | 53,059 | 79,571 | **+$0** | 8-8-4 |
| `p5_yarn_fast` — always switch | 58,308 | 82,321 | −$3,440 | 2-18-0 |

    p5_default    no YARN_STORE (n=10)   +$0        <- the router chose default anyway
                  YARN_STORE x1 (n=8)    +$0        <- and here too
                  YARN_STORE x2 (n=2)    -$19,912   <- here it switched, and it was right
    p5_yarn_fast  YARN_STORE x1 (n=8)    -$6,904    <- switching here would have lost

**The router fires in 2 of 20 towns and is worth ~$20,000 when it does; switching
indiscriminately loses $3,440 and 18 of 20 games.** Its selectivity is correct and our opponent
model has nothing to add to it. **No gap — the question is closed, not exploited.**

## Which build should be live: settled

`agent_route` vs `agent_v48`, 20 paired seeds on the calibrated bench:

    p0_agent_route   p10 51,424   median 75,361   -$690   2-18-0

**v48 wins 18–2.** The bank difference is only −$690, but the games go to v48 — which reproduces
the ladder ordering (1548.4 vs 1330.7) on an instrument that was gated before it was trusted.
`agent_route` is *better banked in poor draws* (+$8,092 median) and still loses, one more instance
of bank being the wrong gate.

**`agent_v48` is our strongest build, confirmed independently by the ladder and by head-to-head.**
