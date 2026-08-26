# Step 8 — Close the field gap

**Created:** 2026-08-25 · **Author:** Claude Code
**Status (same day):** W-A closed (premise refuted), W-C done (melon reconfirmed by
true top-5 data, carrot surfaced as a new lead, tomato does not hold up), W-B.0 done
(GO on melon+strawberry+carrot as land uses, marginal melon priced at $33.70/tile-day vs
$57.90 strawberry / $56.19 carrot), W-E done (CARROT dropped as a static-hardcode
target — bimodal, opponent-conditioned, not a portable constant; melon/strawberry
survive), **W-F done — 4 of 5 true top-5 teams run genuinely reactive strategies
(near-unique action streams by day 7), not a bigger branch menu; only #3 junseok lee
(2,966.3) matches our own static-route architecture, which resets the realistic
static-route ceiling upward from "~2,600" to "~2,966."** **W-B.1 built and tested — NO-GO for both attempted variants (melon→strawberry AND the
wheat-replant→carrot fallback), root cause confirmed: the edited tiles/hands are
load-bearing for the crew's wheat feed-supply chain, invisible in the tile-economics
numbers. Not a refutation of W-B.0 — see the write-up for real follow-ups.**
**Evidence base:** [`docs/analyzes/strategy-reassessment-2026-08-25.md`](../analyzes/strategy-reassessment-2026-08-25.md),
[`docs/analyzes/loss-post-mortem-55727292-2026-08-24.md`](../analyzes/loss-post-mortem-55727292-2026-08-24.md),
[`docs/analyzes/static-vs-adaptive-field-allocation-2026-08-25.md`](../analyzes/static-vs-adaptive-field-allocation-2026-08-25.md),
[`docs/analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md`](../analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md),
[`docs/web-search/`](../web-search/) (3 research passes, 12 downloaded notebooks, full
leaderboard, 71 true top-5 replays pulled 2026-08-25)
**Deadline:** 36 days to 2026-09-30.

---

## 0. What changed, and why this plan is not step 7 again

Step 7 tested three guard-layer interventions and all three measured **exactly $0**. That
was not bad luck — it was a measurement of a structural fact: the recorded route is
already tight in every dimension a marginal sell-side addition can reach.

Two things are now known that were not known when step 7 was written:

1. **We are running the field's most-forked *mid-field* route, not a top-10 asset.** The
   17 byte-identical clone opponents average **1,749** — indistinguishable from our own
   1,784.8. Micro-tuning it cannot reach top-10 however well executed.
2. **The top of the field runs a specific, measurable, and different land allocation**,
   and it is visible in our own replays against six opponents rated 2,459–2,808.

**So step 8 abandons the guard layer entirely and goes at the field plan** — the thing
W-3 failed at four times — but with a target W-3 never had and a hazard map W-3 never
built.

---

## 1. Objective and success criteria

**Objective: move from rank ~958 (1,785) toward the top 10% (rank 622, ~1,967), with
top-1% (~2,586) as the stretch.** The clone clade's own observed ceiling is ~2,600 —
**that figure describes our specific borrowed route's clone family, not the
static-route architectural class in general; W-F (§5) found a well-built static route
reaches rank #3 at 2,966.3.** Reaching junseok lee's tier is an execution problem;
reaching past it, to where #1/#2 sit, is an architecture problem (§5).

**Primary metric: head-to-head margin and win rate against the reference ladder + clone**,
scored per this project's standing rule that mean bank inverts h2h ordering. Independently
corroborated this week by the current leaderboard #1's own public statement: *"Optimize
win probability against the bots near your target rating, not mean coin totals."*

**Calibration — what a given gain is worth**, from the measured live loss-deficit
distribution (36 losses):

| per-episode margin gain | losses flipped | live record | win rate |
|---|---:|---|---:|
| +$2,000 | 13 of 36 | 60W–23L–3T | **69.8%** |
| +$5,000 | 25 of 36 | 72W–11L–3T | **83.7%** |

**Ship gate for any workstream here:** ≥ **+$1,500/episode** pooled margin against the
6-opponent set, **no** win-rate regression in any arm, and `plost`/`alost` not materially
worse. Anything below that does not justify field-plan risk.

---

## 2. Methodology constraints (carried forward, plus one new)

### 2.1 The experimental unit is (seed, opponent) — unchanged
The engine's shop draw is board-state dependent: `_end_of_day` builds one
`random.Random((seed*1_000_003) ^ day)` and `_spawn_weeds` consumes a draw per **empty
tile on both farms** before the shop unlock. Same seed, different opponent ⇒ different
shops ⇒ possibly a different expert branch (worth 85% vs 45.5% win rate). Verified
directly (seed 7000 → `high` vs broker_bea, `low` vs rancher_rita).

### 2.2 ⚠ **W-A is RNG-safe; W-B is NOT** — and this is the central new constraint
`_spawn_weeds` only draws for tiles that are `None`.

- **Market-order changes (`BUY_PRODUCT`, `BUY_SEED`, `SELL`, `HIRE`) never touch `tiles`
  ⇒ RNG stream bit-identical ⇒ clean A/B.** W-A is in this class.
- **Anything that changes which tiles are occupied shifts the entire downstream RNG
  stream**, changing our own shop draw and possibly our own expert branch. **W-B is in
  this class and its every result must be reported alongside a per-seed check that the
  expert branch did not move.** A W-B variant that "wins" by accidentally landing on more
  `high`-branch draws has measured nothing.

### 2.3 Sub-condition seed thinness
Of the 12 default seeds, ~10 run `low` and ~2 `high` (83%/17% vs live's 77%/23% — close
enough for aggregate results). Any claim about a sub-condition needs its own enumerated
seed set, not the default 12.

### 2.4 ⚠ A field-mean tile count is only a valid target if the field's own tile count is
**static** — checked directly, not assumed (W-E)
Every land-use target in §3 (12 melon, 41–42 strawberry, 12.1 carrot) was originally
reported as a **per-team mean across episodes**. That is only a meaningful number to
hardcode into our own **fixed** route if individual teams hold roughly the same tile
count regardless of opponent/seed. **This was checked directly** —
`docs/research/wE_static_vs_adaptive_check.py`, full write-up
[`docs/analyzes/static-vs-adaptive-field-allocation-2026-08-25.md`](../analyzes/static-vs-adaptive-field-allocation-2026-08-25.md).
Verdict: **melon and strawberry are close to the static floor (cv 0.00–0.32, vs our own
known-static agent's cv 0.02–0.03); carrot is not (cv 0.81–1.49) and is bimodal — the
same team plants either ~0 or ~20–43 carrot tiles against the *same* opponent, never
something in between.** Averaging that bimodal distribution produces "12.1," a number
that describes neither real mode and that a static hardcode cannot reproduce either mode
of. **Carrot is dropped as a W-B.1 target as a result — see W-B.1 below.**

---

## 3. The measured target

From six opponents rated 2,459–2,808 that we actually faced, and confirmed in their
**seed-purchase market orders** (so this is deliberate configuration, not drift):

| | melon tiles | wheat tiles | strawberry tiles | melon units sold |
|---|---:|---:|---:|---:|
| five of the six converge on | **12** | **41** | **41–42** | **exactly 72** |
| **us** | **19.8** | 36.1 | 33.8 | **120** |

| market order/episode | HIGH (≥2300) | MID (1700–1900) | **us** |
|---|---:|---:|---:|
| `BUY_SEED_MELON` | 13.2 | 17.3 | **20.0** |
| `BUY_SEED_STRAWBERRY` | 40.5 | 37.4 | **34.0** |
| `BUY_PRODUCT_WHEAT` | 378.0 | 795.5 | 596.4 |

Melon tile count is **monotonic with score inside our own route family**: high 12.0 < mid
16.8 = low 16.8 < **us 19.8**. We hold more melon than any agent measured.

Our own oversupply curve prices the excess: melon units **100–140 realize $3.0/unit
($57/episode)**; units 0–20 realize $259.5.

### 3.1 What the trace actually contains (read from `_E279_*_ACTIONS`)

| | LOW | HIGH |
|---|---:|---:|
| `BUY_SEED` MELON / STRAWBERRY | 20 / 34 | 20 / 34 |
| `PLANT` MELON / STRAWBERRY | 20 / 34 | 20 / 34 |
| `BUY_PRODUCT` WHEAT | **522 units, 71 orders** | **838 units, 88 orders** |

Seeds map 1:1 onto plants. Clean, enumerable edit points.

### 3.2 ⚠ The hazard W-3 never faced, found while scoping this

Traced all 20 melon tiles through a full game (seed 7002): planted **day 0** (steps
9–15), harvested **day 10** (steps ~246–253), and **all 20 are replanted with WHEAT**
within 10–30 steps.

**A melon tile is not a melon tile — it is a melon crop *followed by a wheat tile for the
remaining 20 days*.** Melon is one-time (`HARVEST` sets the tile to `None`); strawberry is
**ongoing** and holds its tile through 4 productions.

So swapping melon → strawberry on a tile costs **both** the melon units **and** that
tile's entire wheat second life (~4 wheat cycles over days 11–30), and the scripted
`PLANT WHEAT` aimed at that tile will fire at an occupied tile and silently no-op.

**This single fact invalidates the naive "+$6,400/episode" estimate in the reassessment
and is the reason W-B leads with a measurement, not a build.**

---

## 4. Workstreams

### W-A — Reduce `BUY_PRODUCT_WHEAT` toward the top profile · **CLOSED — premise refuted (2026-08-25)**

> **Original thesis rested on a biased sample of 6 opponents we happened to face
> (rated 2,459–2,808), not the true top-5.** Pulling the actual current top-5's own
> replays via the Kaggle API (`kaggle competitions team-submissions` + `episodes`,
> 15 episodes/team) refutes it directly:
>
> | | wheat BUY units/ep |
> |---|---:|
> | **#1 Ryo Hasegawa (3,089.3)** | **1,540.1** |
> | #2 Crop Dusta (3,031.1) | 1,085.4 |
> | #3 junseok lee (2,966.3) | 389.0 |
> | #4 Subramanya N (2,965.2) | 420.2 |
> | **#5 Arman Tuganbaev (2,911.8)** | **162.3** |
> | **us** | **596.4** |
>
> **No relationship to rank at all — #1 buys 2.6× more than us; #5 buys 3.7× less.**
> The earlier "378 vs 596" reading was an artifact of the small 6-opponent sample, not
> a field-wide signal. Wheat-purchase volume tracks each agent's own wheat-tile count
> and herd size, not skill.
>
> **Independently, a smoke sweep (`wA_80`/`wA_65`/`wA_late` vs baseline) had already
> triggered this workstream's own kill condition before the top-5 data landed.** At 1
> seed vs `broker_bea`: all three variants lost money (−$7,948 to −$27,594) **and**
> `animals_lost_unfed` rose in every one (8→10–12). Confirmed at 4 seeds × 2 opponents
> (`broker_bea`+`closer_cleo`, 32 games): `wA_80` margin **−$11,433 / −$10,902**,
> `wA_late` **−$5,029 / −$3,895**, `alost` **16→32** (`wA_80`) and **16→24**
> (`wA_late`) — the herd-starvation hazard named in the original thesis, confirmed and
> growing with sample size, not a fluke. Two independent signals, closed for two
> different reasons, same conclusion.
>
> **No further measurement — closed without a full sweep.** Superseded scoping below
> kept for the record.

**Original scoping (superseded by the result above):**
We spend ~$25,947/episode buying wheat. A 6-opponent sample suggested top agents buy
less; the mechanism (scale `BUY_PRODUCT WHEAT` × 0.8/0.65, or only after day 20) is
RNG-safe (§2.2) and was built and smoke-tested before the top-5 pull settled the
question.

---

### W-B — Melon → strawberry rebalance toward 12/41 · **the main event, now reconfirmed by true top-5 data**

**Thesis.** The strongest evidence in this project, and it just got stronger. The plan's
original evidence was 6 opponents we happened to face (2,459–2,808). **W-C (below) pulled
the actual current top-5's own replays and the melon-tile finding reproduces exactly,
independent of that sample:**

| team (rank, score) | melon peak tiles | wheat peak tiles | strawberry peak tiles |
|---|---:|---:|---:|
| #1 Ryo Hasegawa (3,089.3) | 14.4 | 36.6 | 32.4 |
| #2 Crop Dusta (3,031.1) | 12.5 | 34.7 | 31.5 |
| #3 junseok lee (2,966.3) | 10.8 | 41.8 | 31.7 |
| #4 Subramanya N (2,965.2) | 10.5 | 35.4 | 30.8 |
| #5 Arman Tuganbaev (2,911.8) | 14.7 | 45.3 | 29.8 |
| **top-5 mean** | **12.6** | 38.8 | 31.2 |
| **us** | **19.8** | 36.1 | 33.8 |

**Every one of the true top-5 holds less melon than we do — mean 12.6 against our 19.8 —
and strawberry is close to flat (31.2 vs 33.8), not the other lever moving.** Target:
`BUY_SEED` MELON 20→12, STRAWBERRY 34→42 unchanged, with the matching `PLANT` edits.

Confirmed in seed-purchase orders too: top-5 `BUY_SEED_MELON` mean 18.0 vs our 20.0 —
smaller gap than the tile count alone suggests, since seeds ≠ successful plants 1:1 for
every agent, but the direction is unanimous across all 5.

**Why W-3's four failures do not condemn this.** W-3 tried melon→**tomato** (measured the
weakest of the three land uses), **bare deletion** (idle hands destabilised scheduling),
**wheat retiming** (collided with the day-9–11 crew peak), and **earlier planting**
(the hands aren't hired yet). **None tried melon→strawberry**, which is what the field
actually does and which our own per-tile data prices highest.

**But it is genuinely harder than it looks, per §3.2.** The design must handle:
1. the lost wheat second life on every converted tile;
2. the scripted `PLANT WHEAT` that will now fire at an occupied strawberry tile;
3. strawberry's ongoing lifecycle vs melon's one-time (`first_yield_day` is 10 for both —
   the one thing that *is* aligned);
4. the day-0 planting window's crew load, which is not obviously slack.

**W-B.0 — DONE (2026-08-25). GO for both Y and Z, decisively, once priced correctly —
and a real methodological mistake was caught and corrected in the process.**

Script: `docs/research/wB0_tile_season_economics.py`. A single generic tile-lifecycle
tracker (reusing this session's already-verified harvest-detection semantics) walks
every board position through full episodes and emits `(product, start_day, end_day,
units_harvested)` for every planting. X (melon + its wheat second life) is measured
from **our own 19 replays**; Y (strawberry) and Z (carrot) from the **true top-5's own
71 real replays** pulled in W-C — not modeled, ground truth from real competitive
games. Revenue = units harvested × that episode's own realized $/unit.

**First pass, using season-average melon price ($170.9/unit) for the whole chain, said
X wins**: X $60.87/tile-day vs Y $57.90 vs Z $56.19 — a result that would have closed
W-B before a line of surgery code was written, and very nearly was reported as such.

**It was wrong, and this project's own rule 9 says exactly why.** "$170.9/unit" is the
*season average* across all 120 melon units we sell — but we already know, from the
post-mortem's own oversupply table, that the **last** units realize far less
(units 100–140: **$3.0/unit**). Averaging masks exactly the effect this whole
workstream exists to fix. **A per-tile-day figure for "the marginal 8 tiles we'd
convert" needs the *marginal* price those specific tiles' output realizes, not the
average of all 20 tiles' output** — using the average silently answers a different
question (rule 9's exact shape, its fifth occurrence in this project).

**Re-derived on the correct basis**: for each of our 19 episodes, priced melon units
73–120 (the last ~48 units, i.e. what 8 tiles produce at their ~6-unit cap) at the real
market price at the moment of each sale, using the engine-exact `agent.market.price()`:

| land use | $/tile-day | vs marginal X |
|---|---:|---:|
| **Marginal X** (last 8 melon tiles + their wheat 2nd life) | **$33.70** | — |
| Y (strawberry, true top-5, mean) | $57.90 | **+72%** |
| Z (carrot, true top-5, mean) | $56.19 | **+67%** |

**Marginal melon realizes $58.20/unit — a third of the season average.** Both
strawberry and carrot beat the marginal 8 tiles decisively, priced as land uses.

**But W-E (§2.4) found carrot's $56.19/tile-day is the outcome of a reactive, bimodal
field policy (plant ~0 or ~20–43 tiles depending on the game), not of "plant 12 tiles
every episode."** A static hardcode cannot reproduce that policy — it would plant a flat
mediocre amount every game, missing both the field's 0-tile save and its ~30-tile
payoff. **Carrot is dropped as a W-B.1 target.** Building it properly (a live daily
trigger, S-3-style) is a materially different and bigger piece of work than a
trace-table edit and is out of scope here; it's a candidate to revisit only alongside
§5's adaptive-architecture question, not inside this static-route workstream.

**Strawberry passed the same check** (cv 0.10–0.32 across the true top-5, far closer to
our own known-static agent's 0.02–0.03 floor than to carrot's 0.81–1.49) — **W-B.1
proceeds on strawberry alone.**

**W-B.1 — built and smoke-tested. NO-GO for both attempted variants (2026-08-25).**
Full write-up:
[`docs/analyzes/wB1-field-plan-surgery-attempts-2026-08-25.md`](../analyzes/wB1-field-plan-surgery-attempts-2026-08-25.md).

Reconnaissance ran the shipped agent for real (seed 7002 vs `rancher_rita`, `.venv`'s
pinned 1.32.7) and extracted the exact `(table_index, actor_slot)` of every one of the 8
late-melon `PLANT` cells and their 21-cell wheat-second-life, verified byte-identical
across a second seed (7000) before trusting it.

**Attempt 1 (melon→strawberry, as scoped above): −$17,822/ep mean, `alost` 0→7.**
**Attempt 2 (a fallback after discovering CARROT's `max_lifespan_step` makes reusing
melon's day-17 harvest timing fatal — decays to WEED ~6 days before harvest; instead left
MELON untouched and retargeted the 21 wheat-replant cells to CARROT):
−$25,877/ep mean, `alost` 0→12.**

**Both fail the identical way, and the cause is confirmed, not guessed.** A +125-unit
`BUY_PRODUCT WHEAT` topup (quantity-only, no new order slots) had **zero effect** —
ruling out shed-level purchase quantity. Direct trace of one edited hand's baseline route
showed `PLANT WHEAT` (this tile) → a few turns later → `PICKUP WHEAT` (from shed) →
`FEED` → `FEED` again — **the same hands that plant these specific tiles are, turns
later, the ones who feed animals from the shed's own wheat buffer, which already runs at
essentially zero margin in the unmodified baseline.** Removing these tiles' contribution
tips it negative around day 21–23; several animals miss two feedings at once.

**Not a refutation of W-B.0's economics** — wheat has a second value channel (feed
utility) that a sale-revenue-only $/tile-day comparison cannot see, a fifth instance of
this project's own rule 9 shape. **It closes the "just swap the trace cells" execution
approach**, not the underlying thesis. Real follow-ups exist (identify/reroute the
specific harvest→feed chain; pick non-load-bearing tiles; a correctly-*sized*,
correctly-*timed* feed topup) but are bigger builds than this workstream scoped for.

**Test.** 12 seeds × 2 seats × 6 opponents, **plus the §2.2 expert-branch check per seed**
— a W-B result without it is uninterpretable.
**GO:** ≥ +$1,500/episode pooled, no win-rate regression, `plost`/`alost` not materially
worse, **and** expert-branch distribution unchanged vs baseline.
**Kill:** expert branch moves on ≥3 seeds ⇒ the measurement is confounded; re-seed and
re-run before drawing any conclusion.

---

### W-C — Verify the "top-5 have moved to adaptive re-planning" claim · **DONE (2026-08-25) — data pulled, partially confirms, new lead found**

> **Pulled 15 episodes per team for all 5 current leaderboard-top teams directly**
> (`kaggle competitions team-submissions <team_id>` → `episodes <submission_id>` →
> `replay <episode_id>`, 71 replays, 2.1 GB, `docs/web-search/top5_replays/`) — no
> proxy, no guessing, the actual current top-5's own games.
>
> **Melon claim: confirmed, independently of the original 6-opponent sample** (folded
> into W-B above). **Carrot: a real, new, unanticipated signal** — top-5 peak carrot
> tiles: #1 10.5, #2 15.5, #3 15.2, #4 11.0, #5 8.2 (mean **12.1**) against our **2.8**.
> Present in **4 of 5**, at a scale comparable to melon. Tomato stays marginal even in
> the true top-5 (0.9–2.9 tiles) — the external claim's tomato half does not hold up.
> Egg sold varies wildly (0–70/ep) with no clear pattern.
>
> **The "moved to adaptive re-planning" half of the claim was NOT directly tested** —
> that needs `route_clusters.py`'s action-stream hashing against these 71 replays,
> which was not run this pass (time-boxed to the portfolio question that gates W-B).
> Still open, cheap to close with data already on disk.
>
> **Wheat-purchase volume (162–1,540/ep, no relation to rank) already closed W-A above**
> — the one place this pull directly overturned a plan assumption rather than confirming
> one.
>
> **Carrot candidate — surfaced here, priced positively in W-B.0, then dropped in W-E
> (§2.4).** `CARROT` is a one-time crop like melon (`ongoing: False`, `max_yield_day: 3`),
> so it shares melon's harvest-vanishes-the-tile mechanic (§3.2). W-B.0 priced it at
> $56.19/tile-day, competitive with strawberry. **But the per-episode data behind that
> mean turned out to be bimodal and opponent-conditioned** (same team plants ~0 or
> ~20–43 carrot tiles against the *same* opponent — never in between), unlike melon and
> strawberry which are close to a static floor. A flat hardcode cannot reproduce a
> reactive on/off policy. See
> [`docs/analyzes/static-vs-adaptive-field-allocation-2026-08-25.md`](../analyzes/static-vs-adaptive-field-allocation-2026-08-25.md).
> Carrot is not built in W-B.1; it remains a real prize for a future reactive-policy
> workstream, not this one.

**Note the convergence, now on firmer ground:** this project's own `step4-beat-the-field.md`
"Strategy 2" independently measured the field starving carrot (−290) and tomato (−253)
with the field's own scarcity price data; the true top-5 pull now shows carrot — not
tomato — is the one they actually act on.

---

### W-D — Correct `CLAUDE.md`'s framing of `agent_route/`

`CLAUDE.md` describes the adopted route as "the public **3094-score** notebook (above the
~3,050 top-10 threshold)." Measured: everyone running it sits at **~1,749**. Several
standing decisions rest on the old framing (notably the architecture revision that
deprioritised this project's own v2 rollout-search on the grounds that we now held a
top-band asset). **Documentation-only, but it should not wait** — a future session
reading the current text will re-derive the wrong priorities.

---

## 5. The strategic question this plan does not resolve

If W-C confirms the external claim, then **the ceiling of the route-executor architecture
is roughly rank 6–12**, and we are at 958 because we run a worse-tuned copy of it — not
because the architecture caps there. Two different problems, which must not be conflated:

- **Reaching the clade ceiling (~2,600)** = execution → W-A, W-B. Achievable in 36 days.
- **Beating the clade (top-5, ~2,900+)** = architecture → this project's own shelved v2
  rollout planner, which `CLAUDE.md`'s Runtime Constraints already established is
  computationally affordable (~170 day-rollouts/turn at the measured derate), and which
  an external GA notebook independently claims has ~3× headroom over the public route
  (**unverified pilot, not a result**).

**W-E adds a second, independent data point on this exact question (§2.4).** #3 junseok
lee (2,966.3) runs a fully static land allocation — cv 0.00 for both melon and carrot
across 15 games, regardless of opponent — and it is the same *architectural class* as
our own agent. That alone shows the clade ceiling is not artificially low; a route can
reach top-5. But #1, #2, #4, #5 all show real per-game adaptation on carrot specifically
(bimodal, 0 vs ~20–43 tiles), something a static route structurally cannot do. **Both
facts point the same way: W-A/W-B-style execution fixes can plausibly close most of the
gap to junseok's result; closing the remainder — the part four of the top five actually
use — needs live decision-making, not a better-tuned static table.**

**W-F (2026-08-25) makes this precise instead of suggestive** — full write-up
[`docs/analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md`](../analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md).
Hashed the whole action stream (not just tile counts) at fixed turn prefixes and counted
how many distinct "families" exist within each team's own games at day 7 — our own
architecture's exact latch point:

| team | distinct families @ day 7 / episodes | top-2 concentration |
|---|---:|---:|
| **us** | 6 / 86 | **95.3%** |
| #3 junseok lee (2,966.3) | 3 / 15 | **93.3%** |
| #1 Ryo Hasegawa (3,089.3) | 8 / 15 | 53.3% |
| #5 Arman Tuganbaev (2,911.8) | 9 / 13 | 46.2% |
| #2 Crop Dusta (3,031.1) | 14 / 15 | **20.0%** |
| #4 Subramanya N (2,965.2) | 13 / 13 | **15.4%** |

**Only junseok lee matches our own architecture's signature.** Crop Dusta and
Subramanya N are already almost fully unique per episode by day 7 — not a bigger branch
menu, continuous within-game reactivity. Corroborated two more ways: our own
`BUY_ANIMAL` order count takes **exactly two values** across all 86 games (the
clean signature of a 2-branch table); Crop Dusta's and Subramanya's take 6 and 11
distinct values respectively, with no clustering. Our own liquidation-timing dispersion
(sd of late-week sold-share) is ≤0.03 for every product except carrot's degenerate case;
Crop Dusta's and Subramanya's run 0.08–0.12 on the same products. **Three independent
signals agree on the same two teams.**

**Consequence: the realistic target for a static route is junseok lee's tier (~2,966,
rank #3), not the field's very top — and that tier is a real, reachable, and
meaningfully higher ceiling than the "~2,600" figure below, which describes our
specific clone family, not the static-route architectural class in general.** Closing
the remaining gap to #1/#2 looks structurally tied to live reactivity, not further
constant-tuning.

**With 36 days left, W-A + W-B are the realistic targets.** Reopening v2 is a decision for
the user, informed by W-C — not something this plan assumes.

---

## 6. Sequencing

| # | workstream | cost | gate | status |
|---|---|---|---|---|
| 1 | ~~W-A~~ wheat-buy reduction | low, no surgery | +$1,500/ep, `alost` flat | **CLOSED 2026-08-25 — premise refuted by true top-5 (no rank correlation) + own smoke test (money down, `alost` doubled)** |
| 2 | ~~W-C~~ top-5 replay pull | ~1 session, measurement only | — | **DONE 2026-08-25 — 71 replays pulled; melon confirmed, carrot surfaced as new lead, tomato does not hold up, re-planning claim untested** |
| 3 | ~~W-B.0~~ true per-tile-season economics, marginal melon vs carrot vs strawberry | measurement only | which land use(s) win | **DONE 2026-08-25 — GO for both: marginal X $33.70/tile-day vs Y $57.90 vs Z $56.19** |
| 4 | ~~W-E~~ static-vs-adaptive check on the field's own tile counts | measurement only | is a field mean a valid static target? | **DONE 2026-08-25 — melon & strawberry pass (close to static floor), carrot fails (bimodal, opponent-conditioned) → dropped from W-B.1** |
| 5 | ~~W-F~~ action-stream fragmentation, herd-purchase, liquidation-timing check | measurement only | does the field use a branch menu or live reactivity? | **DONE 2026-08-25 — 4 of 5 top teams fragment to near-unique action streams by day 7 (not a bigger branch menu); only junseok lee (#3) matches our own architecture's signature** |
| 6 | ~~W-B.1~~ field-plan build (melon → strawberry; fallback wheat-replant → carrot) | high, trace surgery | +$1,500/ep + branch check | **NO-GO both, 2026-08-25 — feed-chain coupling, root cause confirmed, see §4** |
| 7 | **W-D** doc correction | trivial | — | not started |

**W-A and W-C ran in parallel as planned; both are settled.** W-B.0 caught and corrected
a real methodological mistake mid-analysis (season-average vs marginal melon pricing —
rule 9's shape again) before reporting a result. **W-E then caught a second, different
mistake in the same workstream**: W-B.0 priced carrot as a land use without checking
whether the field's own carrot behavior is even a constant — it isn't, it's a reactive
on/off decision, and W-B.1 now proceeds on strawberry alone. W-D can be done any time.

---

## 7. Deliberately NOT doing

| | why not |
|---|---|
| More guard-layer sell-side tuning | Step 7: three independent measurements, all exactly $0. The seam is closed. |
| Melon → tomato | W-3 measured tomato as the weakest of three land uses ($31.9/tile-day). |
| Bare melon deletion | W-3 measured it as worse than doing nothing (idle hands destabilise scheduling). |
| Chasing health further | In the losing cell we lose 1.0 plant to their 3.9 and lose anyway. |
| Opening / crew / hire tuning | Identical between our wins and losses *and* identical to opponents'. |
| Building an RL policy | Forum consensus (PPO ~20k vs rule-based >150k) corroborates the standing decision from a sample-efficiency angle. |
| Importing third-party agent code | Confirmed: none exists on GitHub (13 queries, 10 fetches). |

---

## 8. Risks

1. **W-B's RNG confound (highest).** A tile-occupancy change moves the shop draw and can
   flip the expert branch, which alone is worth 85% vs 45.5%. Mitigated by the mandatory
   per-seed branch check; **a W-B number without it must not be reported.**
2. ~~W-B.0 may close W-B.~~ **Resolved: it did not — GO on both candidates, once priced
   marginally rather than on the season average.** The near-miss is itself worth keeping
   as a risk entry: the first pass (season-average pricing) *did* say close it, and was
   nearly reported before the marginal re-derivation caught it.
3. **The external top-5 claim is now partly verified, partly still open.** Melon and
   tomato are settled from real data (melon confirmed, tomato refuted). The
   "live re-planning vs scripted route" half was not tested this pass and remains a
   genuine unknown — see W-C's status.
4. **Local benchmark saturation.** Against 5 of 6 local opponents we are ≥95%. Margin,
   worst-seed bank and per-condition arms — not pooled win rate — are the discriminating
   metrics.
5. **36 days.** W-B is the only candidate large enough to matter and also the most likely
   to consume the remaining time. If W-B.0 closes it, the honest answer is that this
   architecture is near its practical ceiling and the remaining time is better spent on
   W-C/v2 than on further variants of the same theme.
6a. **Static trace edits at the field-plan layer can hit invisible, load-bearing
   dependencies even when the target tiles and destination crop are chosen correctly.**
   W-B.1 confirmed this directly (§4 above): the specific hands/turns edited turned out
   to be part of a tight harvest→shed→pickup→feed chain, not visible in any tile-economics
   figure. A future field-plan edit should trace the FULL downstream action chain for
   every edited (turn, actor) cell — not just the immediate PLANT/HARVEST pair — before
   assuming a swap is safe.
6. **Any future field-derived target must pass the W-E check before it's hardcoded.**
   W-B.0 priced carrot as a land use and only W-E (a direct question, not something this
   plan generated on its own) caught that the field's carrot behavior is reactive, not
   constant. The generalizable lesson: a per-team *mean* from replay data is not
   automatically a valid target for a **static** route — check per-episode dispersion
   (cv against our own known-static ~0.02–0.03 floor) before hardcoding any new
   field-derived number, not after.
