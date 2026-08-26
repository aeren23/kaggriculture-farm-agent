# Strategy reassessment — where we actually stand, and what the field is doing

**Created:** 2026-08-25 · **Author:** Claude Code
**Trigger:** user request to step back, research the public field, and generate strategy
after step 7's four workstreams all closed.
**Evidence:** the 87-replay `55727292` dataset, the full 6,213-team public leaderboard
(downloaded), and three parallel web/Kaggle research passes
(`docs/web-search/{forum,github,notebooks}-research.md`).

---

## 0. Where we actually stand — measured, not estimated

Downloaded the full public leaderboard (6,213 teams, 2026-08-24 snapshot):

| | |
|---|---|
| **Our rank** | **958 of 6,213** (top **15.4%**) |
| Our score | 1,784.8 |
| Leaderboard #1 | Ryo Hasegawa, 3,089.3 |
| Top-10 threshold | ~2,850 |
| Top-1% cutoff (rank 63) | 2,586 |
| Top-10% cutoff (rank 622) | 1,967 |
| Median team | 767 |

**Gap to top-10: ~1,065 Elo points.** Gap to top-10%: ~180 points.

**Our rating is honest and converged, not noise.** Matching all 85 identifiable live
opponents to their leaderboard scores:

| opponent score band | n | our record | win rate |
|---|---:|---|---:|
| < 1,000 | 5 | 5W–0L | 100% |
| 1,000–1,500 | 7 | 5W–2L | 71.4% |
| 1,500–1,800 | 37 | 25W–10L–2T | 67.6% |
| **1,800–2,100** | **25** | **6W–18L–1T** | **24.0%** |
| 2,100–2,500 | 7 | 4W–3L | 57.1% |
| 2,500–3,200 | 4 | 1W–3L | 25.0% |

Against opponents **above** our score: 15W–26L–3T (34.1%). Against those **below**:
31W–10L (75.6%). Mean opponent score 1,763 vs our 1,785. That is exactly what a
correctly-placed Elo looks like — we are genuinely a ~1,785-strength agent.

---

## 1. The reframe that changes everything: **we adopted a mid-field route, not a top route**

`CLAUDE.md` and every plan since have described `agent_route/` as an adoption of "the
public **3094-score** notebook (above the ~3,050 top-10 threshold)." **That framing is no
longer true of the current field, and the evidence is direct.**

Action-stream hashing found 17 live episodes where the opponent is byte-identical to our
route through turn 200. Matching those opponents to the leaderboard:

| clone opponent | score | | clone opponent | score |
|---|---:|---|---|---:|
| yasu | 2,288.3 | | Ficu∞$ | 1,725.3 |
| Raphdraft | 1,910.7 | | teacherli0 | 1,720.1 |
| sokoranohimazin | 1,843.6 | | Raef Guizani | 1,692.8 |
| Tyooughtul | 1,814.3 | | Sergey Kutepov | 1,670.6 |
| ykhnkf | 1,809.9 | | Mohammed Nomaan | 1,652.9 |
| Fususu | 1,785.1 | | Abnormal Guys | 1,578.9 |
| A. Lavandeira Casais | 1,770.4 | | vladee | 1,467.9 |
| | | | Amer Alkhalili | 1,366.5 |

**Mean 1,749, median 1,770 — statistically indistinguishable from our own 1,784.8.**

Everyone running this route lands in the same 1,650–1,900 band. Independent confirmation
arrived from the notebook research: `salemali7/3094-score-kaggriculture` (our source) and
`boatlee/v16-rc5-…` **reconstruct from the identical three replay episodes**
(92165990/92185587/92223213), and this clade is *the single most-forked base in the
competition*. We are not running a top agent that we broke — **we are running the field's
most common agent, and the field has moved past it.**

The 3094 figure was real when measured; it is not what this route is worth now.

> **This is the single most important correction in this document.** Every remaining
> plan was implicitly premised on "we hold a top-10-class asset and need to stop leaking
> value from it." The truth is "we hold a rank-~900-class asset," which makes marginal
> guard-layer tuning structurally incapable of reaching top-10 no matter how well it is
> executed.

---

## 2. Why step 7's workstreams all returned exactly $0

S-1 (melon ripeness), S-3 (never-yarn wool dump) and S-2 (late-yarn sheep purchase) each
measured **$0 or closed on prerequisite**, for three different specific reasons that
converge on one fact:

| workstream | measured cause |
|---|---|
| S-1 | Harvest lands in *inventory*, not shed; melon's scripted liquidation sweeps it near-instantly (sell-day sd 0.01) |
| S-3 | `_v17_r5_counter` **and** the shipped ripeness signal already claim/sell the same four products **unconditionally** — no backlog ever exists |
| S-2 | Only 12/39 late-yarn games ever have a spare pasture; mean 0.59 idle structures |

**The route is already tight in exactly the dimensions a guard-layer addition can reach.**
That is not a failure of the ideas — it is a measurement of how little slack a
well-forked recorded route leaves. The sell layer is closed as a source of edge.

---

## 3. What the top of the field actually does — measured from our own replays

We faced six opponents rated ≥2,459. Their full board profiles, against ours:

| metric | Chiranjieev | Suneeth | aisamhottman | SOSyuki | ArX | Napier1550 | **US** |
|---|---:|---:|---:|---:|---:|---:|---:|
| **score** | **2,808** | 2,744 | 2,632 | 2,622 | 2,469 | 2,459 | **1,785** |
| melon tiles | 14 | **12** | **12** | **12** | **12** | 7 | **19.8** |
| wheat tiles | 57 | 41 | 41 | 41 | 41 | 48 | **36.1** |
| strawberry tiles | 33 | 42 | 42 | 42 | 39 | 40 | **33.8** |
| melon units sold | 114 | **72** | **72** | **72** | **72** | **72** | **120** |
| strawberry units | 313 | 274 | 279 | 296 | 285 | 432 | 251.9 |
| idle unit-turns | 1,009 | 540 | 555 | 555 | 557 | 380 | 657 |

**Five of six converge on an almost identical target: 12 melon tiles → exactly 72 melon
units, 41 wheat tiles, 41–42 strawberry tiles.** We run 19.8 / 36.1 / 33.8 → 120 melon
units. **Every single one of the six holds less melon than we do; five of six hold more
wheat and more strawberry.**

Confirmed independently in the seed-purchase orders (a pure market-order signal, so this
is deliberate configuration, not emergent drift):

| market order, per episode | HIGH (≥2300) | MID (1700–1900) | **US** |
|---|---:|---:|---:|
| `BUY_SEED_MELON` | 13.2 | 17.3 | **20.0** |
| `BUY_SEED_STRAWBERRY` | 40.5 | 37.4 | **34.0** |
| `BUY_PRODUCT_WHEAT` | 378.0 | 795.5 | 596.4 |
| `BUY_PRODUCT_FERTILIZER` | 64.8 | 0.0 | 0.0 |

And the melon count is **monotonic with score inside our own route family**: high 12.0 <
mid 16.8 = low 16.8 < **us 19.8**. We hold more melon than anyone measured.

Our own oversupply curve prices exactly this excess:

| our cumulative melon units | realized $/unit | revenue/episode |
|---|---:|---:|
| 0–20 | $259.5 | $6,228 |
| 40–60 | $171.2 | $2,055 |
| 80–100 | $36.5 | $620 |
| **100–140** | **$3.0** | **$57** |

**We plant and water roughly five tiles' worth of melon to earn $57.** Cutting to the
field-consensus 72 units would cost ~$2,460 of melon revenue and free ~8 tiles measured
at **$1,110/tile** in strawberry — a modeled **+$6,400/episode**, against a median loss
deficit of $3,329 with 19 of 30 non-clone losses inside $5,000.

> **Modeled, not measured.** Adding 8 strawberry tiles depresses strawberry's own price,
> and the per-tile figures were measured at 33.8 tiles, not 41.8. Treat +$6,400 as an
> upper bound and rule 9's exact shape.

---

## 4. What the research found

Three parallel research passes. Full detail in `docs/web-search/`.

**Confirmed negative (github-research.md).** No third-party GitHub repo, gist, or snippet
implementing a Kaggriculture agent exists — ~13 queries, ~10 direct fetches. The official
`Kaggle/kaggle-environments` repo contains only the environment plus mechanics docs that
this project's `docs/game/` already exceeds. Nothing to import.

**Forum (forum-research.md).** The forum is dominated by "is RL viable" debate, not
strategy writeups. Two useful items:
- **The current #1 (Ryo Hasegawa) states his own principle publicly:** *"Optimize win
  probability against the bots near your target rating, not mean coin totals."* This is
  independent external corroboration of the metric correction this project already made
  (`bench_h2h_winrate.py`, the mean-bank-inverts-h2h finding).
- Forum consensus that pure self-play PPO underperforms rule-based agents here (one
  report: PPO ~20k vs rule-based >150k), corroborating this project's own "do not build
  an RL policy" decision from a different angle (sample efficiency, not action-space).
- ⚠ One fetched "thread" returned obviously fabricated content and was correctly
  discarded as noise by the researching agent. The single most promising thread
  (`discussion/736567`, 24 replies) could not be retrieved and remains unread.

**Notebooks (notebooks-research.md) — the most valuable pass.** 12 public notebooks
downloaded and read:
1. **Provenance confirmed**: our source notebook and its main sibling reconstruct from the
   *same three* replay episodes; this clade is the most-forked base in the competition.
2. **⚠ Time-sensitive, external, and unverified by us** (`destbreso/a-week-four-x-ray-of-the-top-twelve`,
   captured 2026-08-23): **the entire top-5 has reportedly moved off scripted routes onto
   live per-game adaptive re-planning** (plan-band agreement 0.18–0.34 vs ~1.00 for
   scripts), and the route-clone family now occupies ranks **6–12**. It further claims the
   live top-5 harvests **carrot/tomato/egg at their post-1.32.7 convex price knee (up to
   13× base)** — goods our committed portfolio excludes entirely.
3. `jeffmarcecadet/reverse-engineering-rank-5-thunder-thunder`: the one genuinely
   non-clone strategy found — fixed opening skeleton + herd sizing off *realized* mid-game
   prices + an aggressive 14-hands/day hiring cliff once income supports it.
4. `destbreso/island-ga-an-owned-schedule-is-a-moat`: a genetic-algorithm proposal
   claiming an engine-exact bound ~3× above the public route's banked money —
   **unverified pilot, not a result**, but directionally supportive of this project's own
   shelved v2 (rollout-search) bet.

> **On claim 2, honestly:** our own replay data tops out at the 2,808-rated opponent we
> faced, and in that 2,459–2,808 band the carrot/tomato/egg pattern is **weak** (only
> Napier1550 does carrot meaningfully, only ArX touches tomato). We have never faced a
> top-5 agent, so we cannot confirm the claim from our own data. It is a strong external
> lead, not an established fact.

**Convergence worth noting:** this project's own `step4-beat-the-field.md` §"STRATEGY 2 —
exploit the scarcity regime" independently measured that the field starves tomato (−253),
carrot (−290) and egg (−249) while tomato reaches **$721 against a $60 base**, and it was
**designed, ceiling-measured, and never tested**. An external analysis of the actual
top-5 now reports them doing exactly that. Two independent lines pointing at the same
shelved opportunity.

---

## 5. Strategy candidates

Ranked by (evidence strength × reachability), with the honest blocker on each.

### A. Rebalance melon → strawberry/wheat toward the field-consensus target
**Evidence: strongest in this document.** Six independent top agents, monotonic within
our own family, confirmed in seed-purchase orders, and priced by our own oversupply curve.
Target: 20 → ~13 melon seeds, 34 → ~40 strawberry seeds.

**Blocker, stated precisely.** This is field-plan surgery — W-3's four failures. But the
target is *different from every one W-3 tried*: it tried melon→tomato (weakest crop
measured), bare deletion (idle hands), wheat retiming (day-9–11 crew collision), and
earlier planting (hands not yet hired). **None tried melon→strawberry**, which is what
the field actually does.

**New technical hazard identified while scoping this, that W-3 never faced:** MELON is a
**one-time** crop (harvest sets the tile to `None`, then the route replants it), while
STRAWBERRY is **ongoing** (tile persists through 4 productions). A naive crop-identity
swap leaves the scripted replant firing at a tile that is still occupied — the downstream
cycle breaks. Both share `first_yield_day = 10`, which helps, but the post-harvest
divergence is real and must be designed for, not discovered mid-benchmark.

### B. Reduce `BUY_PRODUCT_WHEAT` toward the top profile (596 → ~378)
**The one genuinely clean lever left.** Market orders never touch `tiles`, so they are
**RNG-preserving** (§2.2 of step 7) — cleanly measurable, no confound, no trace surgery.
S-1/S-3 only ever tested the *sell* side of the market layer; **the buy side is
completely untested.** We spend ~$25,947/episode on wheat purchases. Top agents buy 378
units against our 596 while planting *more* wheat (41 vs 36 tiles).

**Blocker:** wheat is feed. Buying less without growing more risks starving the herd, and
tile counts are field-plan. Worth measuring as a pure market-order A/B first — it is
cheap and confound-free even if it turns out negative.

### C. Re-open Strategy 2 (carrot/tomato/egg scarcity harvest)
Our own measurement says the field starves these goods and tomato reaches $721 vs $60
base; an external top-12 analysis says the actual top-5 exploits exactly this. **Both
sources agree and neither has been tested by us.**

**Blocker:** biggest field-plan change of all, and our own rule-9 correction already cut
the headline down (300 tomato units realize $22,101 total, ~$74/unit, not 300 × $900).
Per tile-cycle tomato ≈ $347 vs melon's marginal $58 — real but not transformational.

### D. The strategic question underneath all of it: **route-executor vs adaptive planner**
If the external claim is right that the top-5 have moved to live per-game re-planning and
the clone clade now sits at ranks 6–12, then **the ceiling of our entire architecture is
roughly rank 6–12 even if executed perfectly** — and we are at 958 because we execute a
*worse-tuned* copy of it, not because the architecture caps there.

Two sub-questions, which should not be conflated:
- **Reaching the clade's own ceiling** (~2,600, ranks 6–12) is an *execution* problem →
  candidates A and B.
- **Beating the clade** (top-5, ~2,900+) is an *architecture* problem → this project's
  own shelved v2 rollout-search, which `CLAUDE.md`'s Runtime Constraints section already
  established is computationally affordable (~170 day-rollouts/turn at the measured
  derate).

**With 36 days to the deadline, A and B are the realistic targets; D is the honest
answer to "why is there a ceiling above us."**

---

## 6. Recommendation

1. **B first** — it is the only remaining confound-free, no-surgery lever, it is cheap,
   and the buy side has never been tested. Result known within one sweep.
2. **A second, scoped precisely** — melon→strawberry specifically, with the one-time vs
   ongoing crop-cycle hazard designed for up front. This is the strongest evidence in the
   document and the field's own consensus, and it is the only candidate that plausibly
   moves us a meaningful fraction of the ~1,065-point gap.
3. **Re-read `CLAUDE.md`'s framing of `agent_route/` as a "3094-score" asset** — §1 shows
   it is a ~1,750 asset in the current field. Several standing decisions rest on the old
   framing.
4. **Do not** spend the remaining time on further guard-layer sell-side tuning — §2 is
   three independent measurements saying that seam is closed.
