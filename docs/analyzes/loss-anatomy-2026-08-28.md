# Loss anatomy: we do not lose badly, we lose narrowly — and in one 5-day window

**Created:** 2026-08-28 · **Author:** Claude Code
**Sample:** 268 non-mirror live episodes, the four submissions that ran the melon-20 pair
(`55680246` / `55727292` / `55750947` / `55803849`), from each submission's
`docs/replay-analyze-*/episode_features.csv` and `episode_market.csv`. Latest submission
alone: 60 episodes, 38W–22L (63.3%). Pooled: 148W–117L–3T (55.2%).

> **Headline: the median loss is $3,756 against a ~$91,800 bank — 4.1%.** Sixty percent of
> our losses are inside $5,000 and 83% inside $10,000. A flat +$2,000 in every game would
> take the pooled win rate from **55.2% to 70.1%**; +$5,000 takes it to **82.5%**. This is
> not "the opponent is simply better" in the size the 2026-08-27 reading implied — it is a
> photo finish, and the photo finish happens in **days 15–20**.

---

## 0. How this differs from the 2026-08-27 autopsy

`light-bucket-autopsy-2026-08-27.md` concluded, from the 13-episode melon-light bucket of
one submission, that our bank is uncorrelated with the result and only the opponent's
strength explains it. Pooled over 268 episodes and split by opponent build, that holds for
**one** of four buckets and misleads on the other three.

| | autopsy (n=13, one bucket) | this doc (n=268, all buckets) |
|---|---|---|
| unit of analysis | melon-light only | every opponent family |
| how big is a loss | not measured | **median $3,756 (4.1% of bank)** |
| when does it happen | not measured | **days 15–20, and almost nowhere else** |
| what would fix it | "nothing on our side" | **+$1k–2k flips 8–39pp, bucket-dependent** |

Both readings describe the same games. The autopsy answered "what explains the variance"
(correctly: the opponent) rather than "how much do we need" — the decision-relevant
quantity. That is rule 9's shape again: a figure measured at one scale reused for a
decision at another.

---

## 1. Our output is a constant. Our bank is not.

Across all 268 episodes, running a fixed recording:

| our metric | mean | sd | cv |
|---|---:|---:|---:|
| units offered to market | 3,938 | 63 | **1.6%** |
| tiles planted, season total | 187 | 1 | **0.7%** |
| peak crew | 12 | 1 | 6.7% |
| **final bank** | **$91,802** | **$24,929** | **27.2%** |

**Every dollar of our bank variance is realized price; none of it is quantity.** The four
premium goods reach the $1 floor routinely — melon in 95% of games, milk 65%, strawberry
58%, wool 58% — and how deep that collapse goes decides what a fixed harvest is worth.
Both banks move with it, so the collapse is the backdrop, not the loss.

> **Caveat on one column, so it is not reused wrong.** `sold_units_*` in the feature CSVs
> counts the `n` *requested* in each SELL order, not what executed
> (`extract_features.py:171`). The route spams "sell everything" orders — 1,906 requested
> FERTILIZER units against a physical production of ~420 — so any $/unit computed from it
> is meaningless. `sell_revenue` (money delta on SELL turns) is sound; unit counts are not.

---

## 2. The field is four opponent families and we are not equally matched against them

Opponents fingerprinted by their own planting profile (melon, strawberry, wheat):

| bucket | profile | n | share | our win% | our bank | their bank | margin |
|---|---|---:|---:|---:|---:|---:|---:|
| HEAVY (legacy) | (19, 37, 143) | 95 | 35.4% | **74.7%** | $91,896 | $87,110 | **+$4,785** |
| LIGHT (current public) | (12, 42, 125) | 58 | 21.6% | **19.0%** | $91,437 | $95,634 | **−$4,197** |
| MIRROR (our own profile) | (20, 34, 127) | 46 | 17.2% | **34.8%** | $86,747 | $87,738 | **−$991** |
| other / scattered | 69 fingerprints | 69 | 25.7% | 72.5% | $95,351 | $80,402 | +$14,949 |

Two facts in that table were not previously on record:

1. **17% of our games are against our own planting profile and we lose them 2:1**, on a
   mean bank difference of **$991**. Tiles, herd, crew, hires and season plantings all
   match to within noise. Whatever separates the two sides is not the route.
2. **The bucket we lose hardest (LIGHT) is not the bucket where a fix is cheapest** — see
   §4.

Seat is not a factor: seat 0 wins 54.8% (n=135), seat 1 wins 55.6% (n=133).

---

## 3. Where the money changes hands: days 15–20

Net cash gained against the opponent, per 5-day interval:

| bucket | d5–d10 | d10–d15 | **d15–d20** | d20–d25 | d25–d30 | final |
|---|---:|---:|---:|---:|---:|---:|
| MIRROR | +28 | −734 | +33 | +18 | −312 | **−$991** |
| HEAVY | **+9,379** | −3,063 | −1,291 | +2,335 | −2,519 | **+$4,785** |
| LIGHT | +2,039 | +461 | **−4,832** | −1,945 | +298 | **−$4,196** |

And across all 117 losses regardless of bucket: **we are ahead at day 15 in 70% of the
games we lose** (mean +$2,353) and behind by day 20 (mean −$2,046; ahead in only 24%).
The d15–d20 interval alone is −$4,399 of the final −$5,689.

### The mechanism, from the engine's own constants

`CROPS` (engine lines 11–17) makes this exact rather than a matter of opinion:

- **MELON**: `first_yield_day = 10`, one-time. Planted day 1, harvested ~day 11–13.
- **STRAWBERRY**: `first_yield_day = 10`, `interval = 2`, `max_yield = 4` (a lifetime cap
  on productions). Planted day *d*, it yields at *d+10, d+12, d+14, d+16*.

A tile committed to melon on day 1 cannot carry strawberry until ~day 12, so its
strawberry income starts at **day 22**. LIGHT puts its 8 extra tiles (42 vs our 34) into
strawberry on day 1, so their income starts at **day 11–15**. That is exactly the d15–d20
window, and exactly the −$4,832 that appears there.

Strawberry is the good this matters most for: `above_func linear`, four of eight shops
demand it, and it is the only premium good that does not collapse — realized $109 end /
$49 min against LIGHT, against melon's $2 min. Melon has **no shop demand at all**; its
only sink is the town centre at `townCenterSellInterval = 24`, ~70 units/season, and we
push 120 units into it.

**So the "RPS cycle" is one dated trade, not a mystery.** Melon acreage buys day-5–10
melon-race revenue (+$9,379 against HEAVY, who contest melon) and sells day-15–20
strawberry revenue (−$4,832 against LIGHT, who do not). Which side pays is decided by
whether the opponent contests melon — and we commit melon on day 1, twelve days before an
opponent becomes classifiable (measured 2026-08-26).

---

## 4. What a fix has to be worth — the number that should drive the next decision

Win rate if our bank rose by a flat amount in every game, holding the opponent fixed:

| bucket | n | now | +$1k | +$2k | +$3k | +$5k | +$8k |
|---|---:|---:|---:|---:|---:|---:|---:|
| MIRROR | 46 | 34.8% | **58.7%** | **73.9%** | 78.3% | 84.8% | 87.0% |
| HEAVY | 95 | 74.7% | **84.2%** | 90.5% | 94.7% | 96.8% | 97.9% |
| other | 69 | 72.5% | 73.9% | 75.4% | 76.8% | 82.6% | 89.9% |
| LIGHT | 58 | 19.0% | 20.7% | 27.6% | 37.9% | 56.9% | 82.8% |
| **ALL** | **268** | **55.2%** | **63.4%** | **70.1%** | **75.0%** | **82.5%** | **90.7%** |

**This inverts the priority the project has been working to.** Every improvement line
opened on 2026-08-27 aimed at the melon-LIGHT hole, which is the *most expensive* bucket
to move: it needs +$5,000 to reach a coin flip. MIRROR and HEAVY together are 53% of our
games and return **+8pp to +39pp for the first $1,000**.

> **Read this as an upper bound on a unilateral gain, not a forecast.** It holds the
> opponent fixed, and the market is shared — a change that raises our bank may raise
> theirs too.

---

## 5. Lines closed by measurement today

All local runs are RNG-matched with a 100% shop-draw integrity line (rule 10's measurement
corollary). Scripts are in the session scratchpad and named per item.

### 5.1 W-3 ("widen the HIGH selector") is closed — in both directions

`docs/state.md` called this "the highest-ceiling item". Pooled over the four melon-20
submissions the live gap is real — **HIGH 67.8% (n=59, bank $97,540) vs LOW 51.7%
(n=209, bank $90,183)** — but it is a *world* effect, not a *table* effect.

- **The `dominated` carve-out has almost no reach.** Probing the latch over 40 seeds
  (`probe_expert.py`): HIGH fires in 9/40 (22%), LOW-because-dominated in **2/40 (5%)**,
  LOW-because-no-YARN_STORE in 29/40 (72%). Only two shops are unlocked by the day-7
  latch, so the selector is mostly reading "was YARN_STORE one of the first two draws".
  Removing the carve-out could touch at most 5% of games.
- **Forcing HIGH where the selector says LOW is catastrophic.** Seeds 1–2 (no
  YARN_STORE), vs `clone`, shop integrity 4/4: shipped 4W–0L at +$2,496 / $79,572 bank;
  forced-HIGH **0W–4L at −$40,436 / $62,884**, with `plost` 4 → 36 and `alost` 0 → 12.
  HIGH is a sheep/wool build (271 scheduled WOOL against LOW's 120) and WOOL's only shop
  sink is YARN_STORE; without it the herd it buys cannot be financed.
- **Forcing LOW where the selector says HIGH is expensive too.** Seeds 9/11/12/16, vs
  `clone` + `slotter_silas` + `field_99790023`, 48 episodes, shop integrity 24/24:
  external-only margin **+$27,785 (16W–0L) shipped vs +$16,876 forced-LOW**; our bank
  $107,249 → $93,419.

This is **not** the postponement experiment that failed in
`w1b-p1-expert-latch-2026-08-26.md`: the two tables are byte-identical for steps 0–167, so
forcing the choice at the normal latch point introduces no mid-stream handoff and that
doc's −$39k hazard cannot fire here.

### 5.2 Widening preemption's reach is worth ~$0 — NO-GO

`_PREEMPT_MAX_CLONE_DISTANCE = 6` gates sell-preemption to near-identical opponents. Share
of the preemption window (steps 120–680) in which the gate is open, seed 5
(`probe_clone_distance.py`):

| opponent | gate open | median distance |
|---|---:|---:|
| `clone` | 100.0% | 0 |
| `heavy_legacy_10c4s` (same profile, different table) | 94.1% | 0 |
| `light_current_10c4s` (melon-LIGHT) | **15.7%** | 11 |

So the gate is already open across the MIRROR bucket and shut against LIGHT — which looked
like a free lever. It is not. Raising the limit to 30 and to unbounded, seeds 1/2/5/9/11 ×
`light_current_10c4s`, `light_current_8c6s`, `field_99790023`, both seats, 90 episodes,
shop integrity 30/30:

| candidate | W–L | margin | our bank |
|---|---:|---:|---:|
| shipped (limit 6) | 16–14 | $8,724 | $94,301 |
| limit 30 | 16–14 | $8,708 | $94,300 |
| unbounded | 16–14 | $8,687 | $94,270 |

Identical win/loss, margins inside ±$37, `plost`/`alost` unchanged at 123/45. Preemption
shifts one turn's premium sells forward and repays them the next turn; against a
non-clone that is a rounding error. **Do not spend more on this knob.**

### 5.3 The rule-6 halt — RESOLVED, and it was never a contradiction

`agent_route/README.md` records preemption taking the clone matchup from **16.7% to
87.5%** while the live same-planting-profile bucket runs at **34.8% over 46 episodes**
with the gate open 94–100% of the time. Rule 6 halts work on a >2× deviation until it is
explained. Three measurements explain it, and none of them says the bench is broken.

**(a) The 87.5% was never a claim about preemption.** `step4-beat-the-field.md` §W-2
compared `baseline` (rescue hires **on**, preemption **off**) against `preempt_no_rescue`
(rescue hires **off**, preemption **on**) — two changes at once, and that doc says so
outright: *"neither alone is enough … preemption alone with the cost still paid is worse
than doing nothing."* The mean margin moved **−$882 → +$915**. Today's shipped build
already carries both changes, so 87.5% describes the *current build*, not the value of the
switch.

**(b) Preemption's own marginal value on today's build is ~$0.**
`bench_mirror_handicap.py`, 24 paired episodes per cell, RNG-matched, shop integrity
48/48, health identical (`plost` 68 / `alost` 23 in every cell):

| opponent | margin ON | margin OFF | delta | win% ON | win% OFF |
|---|---:|---:|---:|---:|---:|
| `clone` | $1,455 | $1,217 | **+$238** | 95.8% | 95.8% |
| `heavy_legacy_10c4s` | $910 | $953 | **−$43** | 75.0% | 75.0% |

The two opponents disagree in sign, at a magnitude consistent with noise. **The rescue-hire
removal carried that result; preemption did not.**

**(c) The live/local gap is $1,906 of mean margin, and in this distribution that is worth
~60pp.** Local `clone`: +$1,455 mean margin, 95.8% wins. Live MIRROR: −$991 mean margin,
34.8% wins. Mirror margins cluster inside ±$2,500, so a ~$1,900 shift moves most of the
distribution across zero. **The bench is not wrong — it is playing an opponent about
$1,900 weaker than the live population.** That is a calibration fact, and §5.4 turns it
into an instrument.

### 5.4 The instrument problem — SOLVED: a calibrated handicap curve

`docs/state.md` records "the melon-heavy bucket has no local win-rate proxy". Confirmed:
`field_99790023` is 10W–0L, fully saturated. The LIGHT bucket *does* discriminate and
reproduces the live direction — `light_current_10c4s` beats us 3W–7L (30%) at −$2,520,
`light_current_8c6s` 3W–7L at −$3,661, against a live 19.0%. So the bucket we could measure
was the expensive one, and the two where $1,000 buys 8–39pp were invisible.

**`docs/research/bench_mirror_handicap.py` closes that.** Margin against a deterministic
mirror is exact and paired — RNG-matched, same seed, same seat, so a $50 delta is signal.
What did not resolve was the verdict on top of it. The bench therefore reports the whole
curve, `win_rate(h) = share of episodes with margin > h`:

| opponent | candidate | margin | h=$0 | h=$1k | h=$2k | h=$5k |
|---|---|---:|---:|---:|---:|---:|
| `clone` | shipped | $1,455 | 95.8% | **66.7%** | 29.2% | 0.0% |
| `clone` | preempt off | $1,217 | 95.8% | **54.2%** | 29.2% | 0.0% |
| `heavy_legacy_10c4s` | shipped | $910 | 75.0% | 50.0% | 12.5% | 0.0% |
| `heavy_legacy_10c4s` | preempt off | $953 | 75.0% | 50.0% | 20.8% | 0.0% |

At `h=0` the two candidates are indistinguishable — 95.8% against 95.8%, exactly the
saturation that blocked this work. At `h=$1,000` a **$238** margin difference reads as
**12.5pp**. The bench now discriminates at the ~$250 scale.

**And it calibrates.** The handicap whose local win rate equals the live 34.8% is
**h\* = $1,906** against `clone` and **h\* = $1,707** against `heavy_legacy_10c4s` — two
independent opponents agreeing inside $200, and agreeing with §5.3(c)'s margin gap.
**Screen every future mirror-facing candidate at h ≈ $1,800**, which is the question live
asks, instead of at h=0, which is the question that saturates.

### 5.5 Liquidation and shed leakage are already clean — no money there

Probed on seeds 7000 / 1 / 5 (`probe_leakage.py`): shed **empty** at game end in all
three, zero stranded inventory value, and **1–2 units** discarded to shed overflow across
an entire season. `_terminal_liquidation` is doing its job. Two obvious $1,000-scale leaks
are therefore ruled out before anyone builds a guard for them.

What the same probe does show is where the money is still burning: **milk ends at $1, $1
and $24** across those seeds, while strawberry ends at $163–203 and wool at $77–246. In a
mirror both sides push ~300 milk units through a good whose standing-oversupply threshold
is 76 units — so realized milk price, not stranded stock, is the open item.

---

## 6. What this says to do next

Both blockers are cleared (§5.3, §5.4), so the queue is unobstructed:

1. **Retarget from melon-LIGHT to MIRROR + HEAVY.** 53% of games, +8–39pp per $1,000,
   against LIGHT's +1.7pp per $1,000. Everything opened and closed on 2026-08-27 pointed
   at the expensive bucket.
2. **Screen candidates at h ≈ $1,800 on `bench_mirror_handicap.py`.** Never at h=0 — that
   is the reading that has been saturating, and it rates a $238 change and a $0 change
   identically.
3. **The next candidate is milk sell timing, not preemption depth.** §5.5: liquidation and
   shed overflow are already clean, so nothing is stranded — but milk ends at **$1** in a
   mirror while strawberry ends at $163–203. Milk's `above_target` is `1.60 linear` with
   `T = 122`, i.e. ~$2.10 of price per unit of standing oversupply and a $1 floor 76 units
   in; both sides push ~300 units through it. Selling *n* units of that ahead of the
   opponent is worth up to ~$2.10·*n*, and the whole target is $1,000. Preemption already
   has the right shape but shifts only **one turn** (`_PREEMPT_MAX_BATCH = 30`,
   `_PREEMPT_FRACTION = 2.0`), which is why it is worth $238; a *day*-scale forward shift
   on MILK specifically is the version worth screening.
4. **Only additive guard-layer changes are admissible.** Rule 10 forbids editing the
   recorded tables, and §3 shows the melon/strawberry trade is baked into day-1 plantings
   no guard can revisit.
5. **Closed, do not reopen:** the expert selector (§5.1, both directions, with a
   mechanism), preemption *reach* (§5.2), and terminal liquidation / shed overflow (§5.5).

### Explicitly not established here

- **No specific change is yet shown to be worth $1,000.** §4 states what a fix must be
  worth; §6.3 names the best-supported candidate but does not measure it. The two
  candidates tested so far — preemption reach (§5.2) and preemption on/off (§5.3b) — were
  worth $0 and $238.
- **§4's table is not a win-rate forecast** — see its note.
- **h\* = $1,800 is calibrated on 24 episodes per opponent, two opponents.** They agree
  inside $200, which is why it is usable, but it is a local constant fitted to one live
  bucket and should be re-derived if the shipped tables change.
- **The MIRROR bucket's $991 gap still has no identified cause**, only a measured size
  (§5.3c). Every physical column matches, seat is ruled out, preemption is active and
  worth ~$0 there. The untested explanation is that live mirror opponents run a *later*
  build of the same notebook — checkable by fingerprinting those 46 episodes' action
  streams with the `route_clusters.py` technique, not yet run on them.

---

## 7. Follow-up 2026-08-29 — the guard layer is exhausted

§6 named milk sell timing as the next candidate. It was measured and it has no fuel, and
so does every other guard-layer candidate that could be enumerated. All measurements are
mirror episodes (our shipped build both seats), RNG-matched, seeds 7000 / 1 / 5.

### 7.1 Sell timing has no slack — in any good

`trace_item_flow.py` prints, per day, what is in the shed at dawn against what is sold
that day. For MILK, STRAWBERRY and WOOL alike the shed holds **4–30 units at dawn and the
day's sales track it**. The route sells everything the moment it exists; there is no
backlog to pull forward. Pull-forward, day-scale or otherwise, has nothing to move.

What the same trace does show is that the constraint is **production timing, not sell
timing**. Milk's market oversupply is *negative* (scarce, $160–214) through day 15 while we
sell only ~57 units, and turns positive from day 16 as the price collapses $135 → $11,
which is when ~89% of our milk goes out. That ordering is set by the cow ramp
(`first_yield_day = 8`) written into the recorded table — rule 10 territory, not a guard.

Strawberry is the mirror image and confirms §3 from a second direction: its oversupply
stays **negative all season** (−1 → −205) and its price *rises* $120 → $240. It never
crashes, so every strawberry unit is worth $200+ and we are purely supply-limited.

### 7.2 The remaining health metrics are already clean

| metric | measured | verdict |
|---|---|---|
| silent no-ops (`probe_noops.py`) | **0.3%** — 34 of 12,494 unit-actions across both seats | rule 3's own metric says nothing is leaking |
| CARE coverage (`probe_care_budget.py`) | **92.4%** of 343 animal-days | 26 animal-days available, 12 still uncared at the last hour |
| fertilizer bonus | **244 of 264** strawberry production-days are fertilized *and* watered; **zero** fertilized-but-unwatered | the ×2 bonus is already fully captured |
| stranded inventory / shed overflow (§5.5) | $0 / 1–2 units per season | closed |

The no-op wrapper counts an action as a no-op only if farm and private state are
byte-identical after the engine's own `_apply_unit_action` ran, so it cannot drift from the
engine the way a hand-rolled precondition checker would.

### 7.3 A measurement error of my own, and the guard that caught it

`probe_idle_standing.py` reported a budget for an "idle unit acts without moving" guard:
**HARVEST 291, WATER 37, CARE 21, COLLECT_FERTILIZER 21** idle unit-turns per season. A
candidate was built for the free subset (WATER + CARE) and screened — and came out
**byte-identical to shipped**, which `bench_field.warn_if_could_not_vary` flagged as
"could not have varied" (rule 6).

The probe read `env.steps`, which is not the view a guard has. At **agent-call time** the
tile under an idle unit is `PLANT/watered=True` 484 times, `None` 76, empty `PASTURE` 68,
`LOCKED` 19 — and **unwatered plants or uncared animals: zero**. The budget was an artifact
of reading the wrong state. Recording this because the bench's own rule-6 guard is what
caught it, not a reading of the numbers.

### 7.4 A CLAUDE.md claim that was wrong against the engine — corrected

The WATER half of that candidate had looked worth ~$17k on the strength of CLAUDE.md's
*"One-time crops (wheat/carrot/melon): cap on `yield_units` accumulated via watering."*
**That is not what the engine does.** `_new_plant` sets `yield_units = 1` for every
non-ongoing crop, and `_daily_refresh_plants` returns at `if not cd["ongoing"]: continue`,
**before any yield code**. Watering a one-time crop affects survival only; `max_yield` for
those crops is used solely to derive `max_lifespan_step`. CLAUDE.md is corrected in place
with the engine citation.

### 7.5 Where this leaves the project

Every admissible guard-layer lever has now been enumerated and measured:

| lever | budget | verdict |
|---|---|---|
| premium sell pull-forward | no shed backlog on any good | no fuel (§7.1) |
| idle → WATER | watering adds no yield to one-time crops | $0 (§7.3, §7.4) |
| idle → CARE | 12 uncared animal-days at the last hour | ~$0 |
| idle → HARVEST | 291 turns, but premature harvest forfeits nothing recoverable and the endgame shed is at the 100 cap | rejected on mechanism |
| idle → COLLECT_FERTILIZER | 21 turns; fertilizer realises ~$3 late | rejected |
| fertilizer bonus capture | 244/264 already captured | no fuel |
| preemption reach / on–off | §5.2, §5.3b | $0 / $238 |
| terminal liquidation, shed overflow | §5.5 | $0 |
| expert selector | §5.1 | closed both directions |

**Within rule 10 — do not edit the recorded tables — there is no $1,000 left.** §4 says a
fix must be worth about that to matter; the route is executed at 86.9% of its own
schedule's engine-exact bound, 0.3% no-ops, 92.4% CARE, full fertilizer capture, zero
stranded stock, and sells everything on sight. The remaining gap is in the *schedule*,
which is exactly what rule 10 protects.

That makes the next move a decision rather than a task, and it is the user's to take:

1. **Protect the current submission and stop.** 63.3% live on the latest submission is
   this build's best recorded result.
2. **Swap a whole different route package.** Rule 10 permits replacing a package outright.
   The 2026-08-27 inventory says this is exhausted — 24 notebooks, 9 distinct tables, all
   profiled — so this needs a *new* source, not another pass over the same one.
3. **Re-derive a route end-to-end.** The 2026-08-27 island GA saturated at −$111,319
   (0W–16L) after 24,228 games, so this needs a different method, not more generations.

Option 2's specific target is now precisely stated by §3 and §7.1: a package with
**melon-20's day-10 flood *and* strawberry-42**. No table in our inventory carries both.
