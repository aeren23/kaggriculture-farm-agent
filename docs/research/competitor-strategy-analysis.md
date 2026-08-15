# Competitor strategy analysis — what strong agents actually do

**Date:** 2026-08-14 · **Question:** is there a concrete strategic gap between us and the
field, beyond the already-scoped idle-crew/hire experiments? · **Analysis only — no code
changed.**

> **Answer up front: YES, and it is larger and more specific than expected.**
> We do not plant **strawberry**. Every agent rated above ~1500 does — **100% of them,
> ~40 tiles each.** We plant **carrot**, which the top band plants **zero** of and which
> correlates **−0.373** with rating. This is not an efficiency gap; it is a portfolio
> hole, and it has the same shape as the geese→cows error this project already made once.

---

## 0. Sources, and one that changed the picture

| source | what it gave |
|---|---|
| `replays/submission-55469512/replays_raw/` (40 replays) | Full public farm state for every opponent we played. `farms` is public for **both** seats — tiles, money, land, hands. |
| **`georgymamarin/kaggriculture-episodes`** (Kaggle dataset, CLI-accessible) | **`episode_features.csv` — 66,000 seat-rows across the whole competition**, joined to `agents.csv` (`rating_after`) and `teams.csv` (`ladder_score`). |
| `kaggle competitions leaderboard -d` | 4,484-team score distribution. |

**Part 3 (community information) was expected to fail and did not.** The competition
discussion page and dataset pages are still JS-rendered and unreadable by fetch — that
finding is unchanged and re-confirmed. **But the Kaggle CLI reaches dataset *files*
without JS**, and the competition has a public episode-dump ecosystem this project did
not know existed:

- **`kaggle/kaggriculture-episodes-2026-08-XX`** — Kaggle's own daily dumps (~400–500 MB/day).
- **`georgymamarin/kaggriculture-episodes`** — an analysis-ready aggregation: flat CSVs
  plus a 4 GB replay parquet, refreshed daily.
- **`raykkretzschmar/kaggriculture-reference-agents`** — reference agents (147 KB).

**This resolves the single biggest limitation of the previous ladder analysis.** That
document had to say "our 40 matchups are rating-matched to us, so we have no observation
of top-tier play". We now have 66,000 seat-rows spanning every rating band, and the
metric definitions are published (`features.py`), so our own numbers can be computed
**identically** rather than approximately.

> **Method note (rule 7).** All "ours" figures below were recomputed from our 39 public
> replays using `features.py`'s **verbatim** definitions — critically, `plants_*` counts
> **PLANT actions (cumulative plantings)**, not concurrent tiles. Mixing the two would
> have produced a false comparison. Script:
> `replays/submission-55469512/competitor/our_dataset_features.json`.

---

## 1. The headline comparison

Our agent against the top rating band, **same metric definitions, both measured**:

| feature | **OURS** (n=39) | **TOP ≥3000** (n=125) | 2000–3000 (n=35,090) | our band <700 (n=6,948) |
|---|---|---|---|---|
| final money | $50,650 | **$89,222** | $92,514 | $36,498 |
| **strawberry plantings** | **0.0** | **41.7** | ~40 | 16.1 |
| **carrot plantings** | **33.9** | **0.0** | ~0.3 | 25.3 |
| wheat plantings | 82.1 | 107.4 | ~103 | 57.8 |
| melon plantings | 18.4 | 23.8 | ~23 | 29.5 |
| tomato plantings | 0.0 | 0.0 | 0.0 | 7.8 |
| **peak crew** | **10.0** | **14.0** | 13.9 | 7.3 |
| total hires | **297.9** | 263.9 | 271.4 | 169.9 |
| first land day | **0.0** | **7.0** | 6.8 | 6.5 |
| elbow day (money reaches 10% of final) | 9.7 | 10.2 | 11.1 | 6.4 |

**Read the last three rows together — they describe a different opening, not just a
different crop.** The top band hires *fewer times in total* than we do but peaks at 14
concurrent hands: they **ramp** a crew where we hold a flat 10 from day 0. And they defer
their first land purchase to **day 7**, where we buy on **day 0** — spending $1,000 of a
$3,000 opening bank before any income exists, on a quadrant our crew then cannot fill
(the previous analysis measured ~30 tiles standing empty daily).

**Correlation with rating across all 66,000 seat-rows:**

| feature | r with rating | r with final money |
|---|---|---|
| **peak crew** | **+0.679** | +0.485 |
| total hires | +0.446 | +0.518 |
| wheat plantings | +0.385 | +0.094 |
| **strawberry plantings** | **+0.358** | +0.260 |
| final money | +0.397 | — |
| melon plantings | −0.112 | −0.077 |
| tomato plantings | −0.180 | −0.154 |
| **carrot plantings** | **−0.373** | **−0.260** |

**Crew size predicts rating better than money does** (+0.679 vs +0.397).

---

## 2. Strawberry — the portfolio hole

### Adoption is not a trend, it is unanimity

| rating band | plants ≥5 strawberry | plants ≥20 strawberry |
|---|---|---|
| **TOP ≥3000** | **100.0%** | **100.0%** |
| 2500–3000 | 100.0% | 100.0% |
| 2000–2500 | 100.0% | 99.8% |
| 1500–2000 | 100.0% | 99.6% |
| 1000–1500 | 85.9% | 79.8% |
| 700–1000 | 69.5% | 50.5% |
| **<700 (our band)** | 40.8% | 23.4% |
| **us** | **0%** | **0%** |

**Every single agent rated ≥1500 in a 66,000-row sample plants a substantial strawberry
position. We plant none, and cannot: `agent/portfolio.py`'s `_crop_targets` returns only
`WHEAT`, `CARROT` and `MELON` — strawberry is structurally absent from Layer A.**

### Why the project excluded it, and why that reasoning was wrong

`CLAUDE.md` states: *"strawberry **4 units total** (not 2/day)… Both are traps —
strawberry ties up a tile 16+ days for ~$480."*

**The mechanic is right; the valuation is wrong.** Verified against the engine
(`kaggriculture.py:15`, `:765–780`): `STRAWBERRY` is `first_yield_day 10, interval 2,
max_yield 4, ongoing`. Production fires at `days_since_first` 0, 2, 4, 6 — **4 events**,
each adding **1 unit, or 2 if fertilized** — then the tile dies. So 4 units unfertilized,
**up to 8 fertilized**, over ~17 tile-days. The "4 units total" claim is correct.

**The `~$480` is 4 × $120, the *base* price. Strawberry does not trade at base.**
Measured across our own 39 live episodes:

| product | base | **realized end price** | ratio | end inventory vs `I0` |
|---|---|---|---|---|
| **STRAWBERRY** | $120 | **$272** | **2.26×** | **−350 (scarce in 39/39)** |
| WHEAT | $25 | $49 | 1.97× | −608 |
| MILK | $160 | $203 | 1.27× | −101 |
| CARROT | $35 | $39 | 1.12× | −209 |
| WOOL | $200 | $200 | 1.00× | −170 |
| FERTILIZER | $100 | $47 | 0.47× | **+266 (glutted)** |
| **MELON** | $250 | **$40** | **0.16×** | **+144 (glutted)** |

**Strawberry is the most under-supplied good in the game, and the only one whose price
rises monotonically all season** — $128 on day 0 to $278 on day 29, never dipping. Melon,
by contrast, peaks at $271 on day 9 and collapses to $31 by day 26.

**The error is rule 9's exact shape, for the fifth time.** `CLAUDE.md`'s table lists
strawberry at "62 units to hit the $1 floor" — which is a **standing oversupply**
threshold, not a season cap. Strawberry appears in **4 of 8 shops** (joint-most with
wheat), giving **~24 units/day × 30 days ≈ 720 units of season absorption** plus the town
centre. Reading 62 as the cap understates absorption by roughly **12×**. This is the
identical conflation already recorded for `townCenterSellInterval`, milk's 76-unit floor,
and wool's 59-unit floor — rule 9 explicitly warns *"do not assume the fourth is the
last one."* It was not.

### Per-tile economics at realized prices

Normalised to a 17-day tile occupancy so recycling crops are not penalised:

| crop | seed | units | gross | **net per tile-day** | PLANT actions per 17 days |
|---|---|---|---|---|---|
| **STRAWBERRY** | $100 | 4 (8 fertilized) | $1,087 | **$58** | **1** |
| WHEAT | $10 | 6 × ~3 cycles | $886 | $50 | 3 |
| CARROT | $20 | 4 × ~4 cycles | $629 | $32 | 4 |
| MELON | $80 | 6 | $238 (end price) | $12 | 1 |

**Strawberry is ~1.8× carrot per tile-day and needs one quarter of the planting
actions** — and planting actions are precisely our scarcest resource, since
`_LAST_PLANTING_HOUR = 9` confines all planting to the morning, which the previous
analysis measured at **96.4% utilisation**.

> **Melon's $12 is understated and should not be used to condemn melon.** It prices the
> crop at end-of-season, and our agent deliberately sells melon around day 10–12 when it
> still trades near $250–270. Melon's early-sale economics are genuinely strong. The
> defensible comparison is **strawberry vs carrot**, where both are held to end-of-season
> and strawberry wins nearly 2:1.

---

## 3. The rule-6 check — where strawberry's premium does *not* hold

**A finding this favourable demanded interrogation, and the interrogation changed it.**

`price_strawberry_min` across the 66,000-row sample, by band:

| band | strawberry hits **$1** | min < $30 | median min | median max |
|---|---|---|---|---|
| **TOP ≥3000** | **62.4%** | 84.0% | **$1** | $224 |
| 2000–3000 | 54.8% | 75.5% | $1 | $222 |
| 1000–2000 | 49.9% | 66.7% | $3 | $224 |
| **<700 (our band)** | **3.9%** | 5.9% | **$120** | $304 |

**At the top of the ladder strawberry is fully contested and floors in ~62% of episodes.
In our bracket it floors in 3.9%.** The same holds for melon (85.6% floored at top vs
18.9% in our band) and milk (41.6% vs 6.0%).

**So the $272 premium is a property of the bracket we currently play in, not of the
game.** That is rule 9 again, and this time it cuts *against* the finding — which is
exactly why it is stated here rather than buried:

- **In our current bracket** (rating ~625, opponents' median rank 2,682), strawberry is
  reliably scarce and the gain should be real and large.
- **At the top**, everyone runs ~42 tiles and the market is saturated. Top agents still
  plant it — so it remains worth planting under full contention — but the *premium*
  does not survive; volume and sell-timing do the work.

**Practical consequence:** adopting strawberry is expected to help **now**, and the size
of the help will shrink as we climb. It is not a shortcut to 3,000. It is, however, the
difference between playing the game the field plays and playing a different one.

---

## 4. Two smaller gaps found alongside it

### 4.1 We manufacture fertilizer and sell it at a 53% discount instead of using it

Verb mix across our 39 episodes vs the strong opponents in those same episodes:

| verb | us | strong opponents |
|---|---|---|
| `COLLECT_FERTILIZER` | 1.76% | 4.18% |
| **`FERTILIZE`** | **0.00%** | **0.96%** |
| `DROP` | 0.00% | 1.41% |
| `PASS` | 36.42% | 7.83% |

**`agent/routing.py`'s `_TIER_ORDER` contains `COLLECT_FERTILIZER` but no `FERTILIZE`
tier.** We harvest fertilizer from the herd and sell it — into the one market we
personally glut, realizing **$47 against a $100 base (0.47×)**.

Applied instead, one fertilizer doubles a production event (`kaggriculture.py:778`:
`yield_units + (2 if fertilized else 1)`), lasting 2 days — which exactly matches
strawberry's 2-day production interval. **One fertilizer on a strawberry tile is worth
one extra unit; in our bracket that is ~$240 against the ~$47 we get for selling it.**
The two findings compound: strawberry is also what makes our fertilizer worth keeping.

### 4.2 Crew size — the previously-scoped experiment points the wrong way

The prior ladder analysis scoped `_HIRE_HANDS` as a two-sided 8/10/12 sweep and predicted
8 would lose. **This dataset says the answer is higher than 12, and ramped:**

| band | peak crew | total hires |
|---|---|---|
| TOP ≥3000 | **14.0** | 264 |
| 2000–3000 | 13.9 | 271 |
| 1000–2000 | 13.5 | 275 |
| **us** | **10.0** | **298** |

`peak_crew` is the **strongest single correlate of rating in the entire feature set
(+0.679)**. We hire *more times* than the top band (298 vs 264) yet peak *lower* — a flat
10 every day where they start smaller and build to 14. Given `_hire_cost` is `fib(n)`
reset daily, a flat-10 policy pays $143/day from day 0, including days when the work does
not exist; a ramp spends less early and more when there is a farm to work.

**The 8/10/12 sweep should become 10/12/14/16 with a ramp schedule as a second axis.**

---

## 5. Part 2 — how far is top-10, really?

Leaderboard snapshot 2026-08-14 22:51 UTC, 4,484 teams:

| | value |
|---|---|
| **Our score / rank** | **625.0 — rank 2,659 of 4,484** (top 59.3%) |
| Field median | 739.1 |
| Rank 10 | **3,049.0** |
| Rank 1 | 3,264.3 |
| Teams ≥3,000 | 20 |
| Teams ≥2,000 | 851 |

**Gap to 10th: +2,424 points, a 4.88× multiple.**

### Is that gap the same *kind* as the one we already lose to? No — and this is the key finding of Part 2

**All 39 of our opponents were matched to the leaderboard. Not one is top-100.**

| | our 39 opponents |
|---|---|
| median rank | **2,682** (ours: 2,659) |
| median score | 618 (ours: 625) |
| in the **top 10** | **0** |
| in the **top 100** | **0** |
| scoring ≥2,000 | **1** |

**The opponents that beat us $108,617 and $103,442 are ranked 2,151 and 2,273.** Out-earning
us more than 2:1 left them ~150 rating points above us. The Elo-like rating is indifferent
to coin margin (`docs/spec.md` §3), so a blowout scores exactly as a narrow win — coin
output within a bracket is nearly uncorrelated with standing.

**We have exactly one direct observation of near-top play in 40 episodes:** `92479266`
vs **tyz123456** (rank 136, score 2,795.4) — a loss, $35,745 to $65,631, our second-worst
episode. They ran 47 strawberry tiles, 7 cows, 6 sheep, 14 hands.

**Therefore: the gap to 10th is categorically larger, not merely further.** The previous
analysis's "~5× in rating" extrapolation was numerically right but rested on an
inference; it is now measured, and its *character* is clearer — beating every opponent we
have ever faced would leave us far short of 3,000, because those opponents are our peers.

**What changes the picture:** the 66,000-row dataset means the top tier is no longer
unobservable. We could not previously say what a 3,000-rated agent does. We can now, and
the answer is concrete and imitable: **~42 strawberry, ~107 wheat, ~24 melon, zero
carrot, 14 hands, first land day 7.**

---

## 6. Comparison table — us vs the archetypes found

| dimension | **US (shipped v1)** | **"cow+sheep+strawberry"** (our strong opponents, $65k–$109k) | **TOP BAND ≥3000** (66k-row dataset) |
|---|---|---|---|
| animals | 8.1 cow + 2.0 sheep ≈ **10** | 6–8 cow + 5–7 sheep ≈ **13** | not in feature set; our sample says ~13 |
| **strawberry** | **0** | **30–47 tiles**, peaking d15–20 | **41.7 plantings, 100% adoption** |
| carrot | 10.4 tiles / 33.9 plantings | ~0 | **0.0** |
| wheat | 15 tiles / 82 plantings | 9–15 tiles | 107.4 plantings |
| melon | 11.5 tiles, sold early | 8–12, abandoned by d25 | 23.8 plantings |
| land | **2 quadrants, bought day 0** | **3 quadrants** by d15 | first land **day 7** |
| crew | **flat 10** | 12–14, ramped | **peak 14**, 264 hires |
| fertilizer | collected, **sold** (never applied) | **applied** (0.96% of actions) | — |
| idle (PASS) | **36.1%** | 7.8% | — |
| money shape | melon spike d10, then compounding herd | near-zero to d10, **explodes from d15** | elbow day 10.2 |

**The strong-opponent money curve is the tell.** Gryffin Wang: $996 at day 10 → $13,329
at d15 → $31,633 at d20 → $108,617 at d29. They hold almost no cash through day 10 —
everything is in seeds, animals and land — and their income inflects exactly when
strawberry begins producing (`first_yield_day` 10, planted ~day 5). We take a melon spike
at day 10 and grow steadily. **They defer income to build a larger productive base.**

---

## 7. Synthesis — direct answers

### Does Part 1 reveal a concrete, actionable gap, or just better execution at scale?

**A concrete portfolio gap, unambiguously.** Strong opponents are *not* running our
strategy better. They run a crop we do not plant at all, skip a crop we spend 25% of our
planting budget on, use a resource we throw away, and staff 40% more crew. Efficiency
differences exist (7.8% idle vs our 36.1%) but they are downstream of a farm that has
more worth doing.

### Does Part 2 change reachability?

**It sharpens it in both directions.** The gap to 10th is confirmed at 4.88× and is
*categorically* larger than anything we have played — none of our 39 opponents is top-100,
so "beat the opponents who beat us" is not a path to top-10. **But the previous analysis's
conclusion — "top-10 is not reachable by constant-tuning" — was drawn without knowing what
top-10 does.** We now know, and the distance is a *specific list of differences*, not an
opaque skill gap. That does not make top-10 likely. It does make the previous conclusion
premature as stated: it was an extrapolation, and the thing it extrapolated from is now
measurable.

### Is there a concrete strategic change worth pursuing beyond the idle-crew/hire work?

**Yes — and it should outrank both previously-scoped experiments.**

**Experiment A (primary): add strawberry to Layer A.**
- `agent/portfolio.py` `_crop_targets` — add `STRAWBERRY`, swept at **0 (control) / 15 /
  25 / 40 tiles**, funded by cutting `_CARROT_TILES_OPENING` (14 → 0) which the top band
  plants none of and which correlates −0.373 with rating.
- Planting cutoff matters: `first_yield_day` 10 + 3 further productions means the last
  useful planting is ~**day 12**; `routing.planting_cutoff_passed` must know this.
- Seed cost is real: 40 tiles × $100 = **$4,000** against a $3,000 opening bank. The top
  band funds it by deferring first land to day 7 — so **`_LAND_TARGET_QUADRANTS` timing
  is part of this experiment, not separate.**
- **Sell discipline is load-bearing.** Strawberry's standing-oversupply threshold really
  is 62 units; a 40-tile position yields ~160. It must be dribbled out, not dumped —
  `_sell_orders` sizing and a strawberry entry in `SELL_PRICE_FLOORS` are in scope.

**Experiment B: apply fertilizer instead of selling it.** Add a `FERTILIZE` tier to
`_TIER_ORDER`, targeting ongoing crops. Only worthwhile *with* Experiment A — it is
strawberry that makes fertilizer worth more than its $47 sale price. Run it as a second
arm, not first.

**Experiment C (revised): `_HIRE_HANDS` 10/12/14/16 with a ramp**, replacing the
previously-scoped 8/10/12. The prediction that 8 would lose is now strongly corroborated
(`peak_crew` r=+0.679); the open question is how far *up* to go.

**Method, unchanged:** ~8 seeds, `townCenterSellInterval: 24`, **mirror-decisive**,
health-gated (0 no-ops / plant losses / animal losses / shed discards). **Mirror matters
more than usual here** — §3 shows strawberry's premium is bracket-dependent, so the
`pass` arm will flatter it. If the two arms disagree in sign, that is the finding.

**Expected size — bounded, not measured.** Swapping our ~10.4 carrot tiles to strawberry
is worth roughly **+$7k** at measured per-tile-day rates; also filling the ~30 daily-empty
tiles could reach **+$25k** but is gated on planting throughput. Against a $50,650 mean
that is **+14% to +50%**. **These are arithmetic projections from realized prices, not
simulation results, and rule 9 applies to every one of them** — in particular they assume
our bracket's scarcity, which §3 shows does not hold at the top.

### What this does not support

- **Not a claim that strawberry reaches top-10.** §3 shows the premium erodes under
  contention. It closes a portfolio hole; it does not close a 4.88× rating gap.
- **Not a reason to revive Layer C.** Nothing here is a search problem. Every gap found
  is a Layer A allocation constant or a Layer B tier.
- **Not opponent imitation for its own sake.** The strawberry case is backed by the
  engine's own yield code, the shop demand table, and 39 episodes of realized prices —
  the imitation observation is what prompted the check, not the evidence for it.
- **One unexcluded confound:** top agents may share a common public notebook lineage, in
  which case 100% adoption is one strategy replicated rather than independent
  convergence. `stream_hashes.csv` in the same dataset could settle this and was not
  pulled. It does not change whether the strategy works — it is at the top of the ladder
  either way — but it would change how much *independent* evidence the unanimity
  represents.

---

## 8. Reproduction

| artifact | path |
|---|---|
| Per-day both-seat series (40 episodes) | `replays/submission-55469512/competitor/competitor_series.json` |
| Our features under `features.py` definitions | `replays/submission-55469512/competitor/our_dataset_features.json` |
| Public dataset | `kaggle datasets download georgymamarin/kaggriculture-episodes -f episode_features.csv` (also `agents.csv`, `teams.csv`, `features.py`) |
| Leaderboard snapshot | `kaggle competitions leaderboard kaggriculture -d` |
| Engine ground truth | `kaggle_environments/envs/kaggriculture/kaggriculture.py` lines 15, 45, 93–98, 765–780 |
