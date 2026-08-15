# Ladder performance analysis — submission `55469512` (Phase 4c, cows + feed top-up)

**Date:** 2026-08-14 · **Submission:** `55469512` ("v1 cow portfolio + feed-gate top-up") ·
**Episodes:** 39 public + 1 validation, all downloaded and parsed · **Analysis only — no
code changed.**

> **CLAUDE.md rule 7 — configuration.** Every episode below was played by the shipped
> Phase 4c agent (`agent/portfolio.py` + `agent/routing.py` incl. `_wheat_topup_order` +
> canary instrumentation) on Kaggle's live environment. `townCenterSellInterval: 24`
> was **verified present in all 40 replays**, not assumed. Local figures quoted for
> comparison state their own configuration inline. Raw data:
> `replays/submission-55469512/` (`manifest.csv`, `replays_raw/`, `logs/`,
> `summaries/`); per-episode extracts in `summaries/summaries.json`.
>
> **Comparison baseline.** "The earlier analysis" throughout means
> `docs/research/ladder-performance-analysis.md` — 20 episodes of submission
> `55434445`, the **geese-era** build, played in the competition's first hours. Two
> things changed between them: our agent (geese → cows → feed top-up) *and* the field
> (see §4). Attributing a delta to one alone is not supported.

---

## 0. Data-integrity correction — read this before any number below

**Our agent played as player index 1 in 15 of the 40 episodes.** The collection task
requested agent logs at index 0 unconditionally; in exactly those 15 episodes that
request asked for the **opponent's** log and correctly returned `403 Forbidden`.

| | |
|---|---|
| Episodes where our index is **1** | **15** |
| Episodes whose log request returned 403 | **15** |
| Are they the same 15? | **Yes — exact 1:1 correspondence, verified** |
| Re-downloaded at index 1 | **15/15 succeeded** |
| Logs now available | **40/40** |
| **Genuine access failures remaining** | **0** |

There is **no data-access problem.** The 403s were entirely self-inflicted by the
fixed-index request.

**The more serious half: 15 of 40 results in the original `manifest.csv` were
mislabeled** — the manifest assigned `rewards[0]` to us in every episode, so in those 15
it reported the opponent's money as ours and inverted win/loss. The corrected figures
differ materially from the naive read:

| | record | our mean | our sd | sd as % of mean |
|---|---|---|---|---|
| **Corrected** (per-episode index) | **20W–19L** | **$50,650** | $9,184 | **18%** |
| Naive (index 0 assumed) | 15W–24L | $48,736 | $18,199 | 37% |

The naive read would have understated our record by 5 wins and **doubled our apparent
variance**, destroying §2's central finding outright. This is exactly the failure rule 6
exists to catch, and it was caught only because the 403 pattern was interrogated instead
of accepted.

**Index resolution was verified two independent ways**, not asserted:

1. `info.TeamNames` in each replay (the method the earlier analysis used).
2. **The canary's own `player=<n>` line** in the agent log — our shipped instrumentation
   prints its player index on first call.

**These agree on 40/40 episodes.** `rewards` also matches the final-step farm money for
our resolved index on 39/39 public episodes. `manifest.csv` now carries
`our_player_index`, `canary_index_crosscheck` and `index_agrees` per row.

> **Standing lesson.** `kaggle competitions logs <ep> 0` is wrong roughly half the time
> by construction. Any future collection must resolve the index per episode first. The
> earlier analysis flagged this same seat-assignment fact; it was recorded but not
> carried into tooling.

---

## 1. Headline

**Record: 20W–19L–0T (51.3%).** All 40 episodes finished `DONE` on both sides — no
crash, timeout or error.

| | mean | sd | sd as % of mean | min | max |
|---|---|---|---|---|---|
| **Our** final money | **$50,650** | $9,184 | **18%** | $21,217 | $69,301 |
| **Opponent** final money | **$53,670** | $22,744 | **42%** | $3,487 | $108,617 |

**Where we actually stand — the number the project has not had before:**

| | value |
|---|---|
| Public score (`55469512`) | **605.3** |
| Leaderboard rank | **2,702 of 4,405** |
| Field median score | 739.8 |
| Score at rank 10 | **3,059.1** |

**We are below the median of a 4,405-team field, and the top-10 target in `docs/spec.md`
§3 is roughly 5× our current rating away.** The project's rating history
(509.3 → 586.6 → **605.3** across the three submissions) is real improvement, but it is
improvement within the bottom half. This is the single most important context for every
recommendation below, and it is not a number any previous document in this project
carries.

> **Rating caveat, stated rather than glossed.** Kaggle seeds each submission at ~600 and
> converges it over episodes; 40 episodes on a young submission is not a settled rating,
> and teams above us have generally played more. The rank is therefore a **lower bound on
> uncertainty**, not a precise placement. It does not, however, support any reading in
> which we are near top-10.

---

## 2. Money statistics — the earlier analysis's framing, re-run

The earlier analysis's central claim was that **our output is flat and the opponent is
the only variable.** Re-measured post-top-up:

| | earlier (`55434445`, n=20) | **now (`55469512`, n=39)** |
|---|---|---|
| our mean | $30,835 | **$50,650** (+64%) |
| our sd as % of mean | **16%** | **18%** |
| opponent mean | $30,821 | **$53,670** (+74%) |
| opponent sd as % of mean | **61%** | **42%** |
| our money in **wins** | $30,112 | **$53,082** |
| our money in **losses** | $31,427 | **$48,089** |

**Three findings, two of which are reversals.**

1. **The flat-production finding HOLDS — our sd is still less than half the
   opponents'** (18% vs 42%). Our output remains far more predictable than theirs.
   *Agrees with the earlier analysis.*

2. **"We score more in our losses than our wins" is REVERSED.** We now score
   **+$4,993 more in wins** than in losses. Our own play is no longer outcome-neutral.
   *Disagrees with the earlier analysis.*

   But the effect is small next to the opponent's. Decomposing the $36,152 swing between
   a mean win (+$14,592 margin) and a mean loss (−$21,560):

   | contribution to the win/loss swing | |
   |---|---|
   | **ours** ($53,082 − $48,089) | $4,993 — **13.8%** |
   | **opponent's** ($69,649 − $38,490) | $31,159 — **86.2%** |

   **86% of the difference between winning and losing is still which opponent we drew.**
   The earlier analysis's core insight survives; it is just no longer 100%.

3. **The top-up's self-play gain IS visible live, and at the right magnitude.**
   Local acceptance measured $40,065 (Phase 4) → $69,692 (Phase 4b+4c) = **+74%**;
   the ladder shows $30,835 → $50,650 = **+64%**. Different opponent pools, so these are
   not directly comparable — but they are the same order and the same sign, which is what
   rule 6 asks for. **Nothing here looks anomalously clean.**

**Did the top-up raise our variance?** Marginally: 16% → 18% of mean. In absolute terms
sd rose $4,844 → $9,184, but so did the mean. The bigger herd did **not** make us
volatile — the ratio is essentially unchanged, and we remain the low-variance side of
every matchup.

---

## 3. Where games are decided — and the biggest genuine improvement

### Money trajectory (means)

| day | ours (wins) | opp (wins) | ours (losses) | opp (losses) | gap in losses |
|---|---|---|---|---|---|
| 10 | $15,053 | $2,726 | $14,975 | $2,121 | **+$12,855** |
| 15 | $19,134 | $8,789 | $18,888 | $10,246 | +$8,641 |
| 20 | $24,654 | $16,434 | $23,382 | $26,068 | −$2,686 |
| 24 | $37,577 | $24,726 | $34,521 | $45,082 | −$10,562 |
| 29 | $53,082 | $38,490 | $48,089 | $69,649 | **−$21,560** |

**The shape of a loss is unchanged from the earlier analysis: we lead early, cross over
around day 20, and lose late.** The crossover has if anything moved *earlier* (day 20 vs
day 24) and the final deficit is twice as large (−$21,560 vs −$10,704).

### Income rate — the one unambiguous win

| $/day | d0–10 | d10–20 | **d20–29** |
|---|---|---|---|
| **us — earlier analysis** | — | $1,954 | **$1,117** (decelerating) |
| **us — now** | $1,480 | $902 | **$2,957** (accelerating) |
| opponents (all) | $179 | $1,870 | $3,616 |
| opponents who beat us | $165 | $2,395 | $4,842 |
| **strong opponents (≥$65k)** | $218 | $2,357 | **$5,261** |

**This reverses the earlier analysis's most important structural criticism.** That
document concluded: *"our economy has no late-game engine … income decays $1,954/day →
$1,117/day."* It now **accelerates 3.3× into the final third** ($902 → $2,957/day). The
cow herd plus the feed top-up built exactly the compounding engine that was missing, and
the front-loaded melon spike is no longer what carries us (mid-season income *halved*,
$1,954 → $902/day, as the portfolio shifted weight from a one-shot harvest to a
compounding herd).

**But we are still only 56% of a strong opponent's late-game rate** ($2,957 vs $5,261).
The engine exists; it is undersized. That is a materially different — and more
tractable — problem than "no engine exists".

---

## 4. Opponent archetypes, and a field that improved faster than we did

| archetype | n | W | L | win% | our mean | opp mean |
|---|---|---|---|---|---|---|
| **animal-heavy** (≥8 animals) | **25** | 8 | 17 | **32%** | $49,987 | $62,633 |
| melon-heavy (≥16 melon tiles) | 6 | 5 | 1 | 83% | $53,561 | $44,705 |
| balanced / other | 4 | 3 | 1 | 75% | $46,490 | $41,686 |
| weak (<$20k) | 3 | 3 | 0 | 100% | $52,197 | $11,560 |
| wheat-heavy (≥15 wheat) | 1 | 1 | 0 | 100% | $61,728 | $57,639 |

**The field has converged on the animal portfolio — 25 of 39 opponents (64%) are
animal-heavy, and that is the group we lose to.** The earlier analysis found the field
running cows while we ran geese and called it "the largest unexplained finding". We
followed them there, and the field is now *ahead of us on the same axis*:

| | our herd | strong opponents' herd |
|---|---|---|
| mean peak animals | **10.1** (8.1 cow + 2.0 sheep) | **13.2** |

**Correlations across all 39 episodes:**

| pair | r |
|---|---|
| opponent animals ↔ opponent money | **+0.645** |
| opponent melon tiles ↔ opponent money | +0.002 |
| opponent melon tiles ↔ opponent animals | −0.158 |

**Herd size is the single strongest predictor of an opponent's score. Melon commitment
predicts nothing at all.**

### Our free wins have evaporated

| | earlier (n=20) | now (n=39) |
|---|---|---|
| opponents under $15k | **6 (30%)** | **1 (2.6%)** |
| record vs opponents ≥$15k | **1W–10L (9%)** | **19W–19L (50%)** |

Two things happened at once, and both matter:

- **The underdeveloped-bot population collapsed** from 30% of matchups to 2.6%. The
  earlier record was inflated by 6 free wins that no longer exist.
- **Against genuinely competent opponents we went from 9% to 50%.** That is a large,
  real improvement in competitiveness.

**But the field's mean output rose +74% while ours rose +64%.** We improved substantially
and still lost ground relative to the field. That, not the 51% record, is the honest
read of this dataset.

### Against the strongest opponents we do not win at all

**Versus the 12 opponents scoring ≥$65,000: 0W–12L.** Their mean herd is 13.2 animals.
Our best episode of the 40 is $69,301; the best opponent episode is $108,617. There is a
tier above us that we have not beaten once.

---

## 5. Melon — the earlier analysis's melon finding no longer holds

| opponent melon commitment | n | our mean | record | our d10 | our d20 | end melon price |
|---|---|---|---|---|---|---|
| **≥16 tiles (contested)** | 15 | **$50,968** | **10W–5L** | $14,881 | $23,994 | **$7** |
| <16 tiles | 24 | $50,451 | 10W–14L | $15,100 | $24,060 | $60 |

The earlier analysis measured contested melon at **−$4,900 and a flipped record (2W–4L
vs 7W–7L)**. That effect is **gone**:

- Our money curve is **identical** in both groups at every checkpoint (d10 differs by
  $219, d20 by $66).
- Melon still crashes when contested (end price $7 vs $60) — the market mechanic is
  unchanged.
- We simply no longer depend on it. Melon is now a smaller share of a much larger
  economy, and we sell the first cycle before the opponent's dump lands (§2.5's
  liquidation discipline working as designed).

**The apparent 83% win rate against melon-heavy opponents is not a melon effect — it is
a selection effect.** Opponents who commit ≥16 tiles to melon field **6.5 animals against
the 10.2 of everyone else**, and animals are what predict their score. A melon-heavy
opponent is simply a weaker opponent. Stated explicitly because the raw archetype table
invites the wrong causal read.

*Disagrees with the earlier analysis — and the cause is that we changed, not that melon
did.* Open Question 6 (always-replant vs a melon-heavy opponent) is **weakly resolved in
favour of the status quo**: 15 live episodes against 16+ tile melon opponents cost us
nothing measurable.

---

## 6. The idle-crew question — what the ladder actually shows

This is what Phase 6's review sequenced this analysis to inform. The data is unusually
clear, and it **redirects** the experiment rather than confirming it.

### Aggregate action mix

| | total unit-actions | PASS | movement | productive |
|---|---|---|---|---|
| **us** | **294,927** | **36.1%** | 41.1% | **22.8%** |
| opponents | 227,089 | 12.1% | 56.6% | **31.3%** |

**We take 30% more unit-actions than our opponents and convert them into *fewer*
productive actions** (67,176 vs 71,172). §2.4a's idle-crew finding reproduces on live
data at full scale, and the earlier analysis's 40.2%/18.7% split reproduces almost
exactly.

### But the idle is not where a crew-size argument would put it

| hours | us idle | us productive | opp idle | opp productive |
|---|---|---|---|---|
| **1–10 (morning)** | **3.6%** | 32.0% | 2.7% | 34.7% |
| **11–23 (afternoon)** | **54.6%** | 17.7% | 16.6% | 29.9% |

Hour-by-hour, our idle sits at 3–4% through hour 10, then climbs monotonically to
**90.8% at hour 23**. Opponents rise only to 32%.

| where our idle lives | share of all our idle |
|---|---|
| hours 11–23 | **85.3%** |
| hour 0 (the `HIRE` turn — a known artifact) | 10.8% |
| hours 1–10 | 3.9% |

**The morning crew is saturated and matches the field. The entire gap is the afternoon.**
This reproduces §2.4a's diagnosis (idle ~1% early, rising to 85.8% at hour 23) on real
competitive data, and confirms it was not a self-play artifact.

### Is there afternoon work available? Yes — abundantly

Concurrent tile census at hour 12 (12-episode sample, 6W/6L):

| | measured |
|---|---|
| empty unlocked tiles, day ≥ 10 | **mean 29.6** (min 19, max 40) of 50 |
| growing plants, day 10–20 | **8.4–13.0** |
| **crop-tile cap** (`n_units × _CROP_TILES_PER_UNIT` = 11 × 4 = 44) | **binding on 0 of 312 episode-days** |
| standing **empty pastures**, day 15–29 | **2.4–4.5** |

**Roughly 30 of our 50 unlocked tiles sit empty every day from day 10 on**, exactly
reproducing the earlier analysis's "25–35 tiles sit empty" census. Layer A asks for
16 wheat + 15 melon + 14 carrot ≈ 45 crop tiles; mid-season we hold **8–13**. The crop
cap is *not* what stops us — it never binds.

### The specific bottleneck this analysis found

Measured over 12 episodes, tracking our own shed against our own board:

| | measured |
|---|---|
| turns holding a **bought-but-unplaced animal** | **31.2%** |
| turns holding one **AND** having an empty structure to put it in | **29.1%** |
| mean backlog while backlogged | **1.38 animals** |

**For 29.1% of the season we have already paid for an animal, already built the pasture,
have a crew idling 54.6% of the afternoon — and the animal sits in the shed.**

The cause is in shipping code and is deliberate:
`agent/routing.py:645` — `_fetch_animal_from_shed` returns
`None` for every unit except `unit_index == 0`, so **only the farmer may fetch an
animal, one at a time, and only on a turn it has no other assignment.**

This is precisely the constraint §6.9 predicted would bind once the feed top-up lifted
supply ("above a herd of ~8–10 the constraint becomes animal *placement* throughput …
a Layer B/C problem"). **The ladder data confirms that prediction directly**, and shows
the queue is not transient — it is standing for nearly a third of the season.

### Does idle time correlate with losing? No — and that matters

| | early | mid | late |
|---|---|---|---|
| idle% in **wins** | 37.2% | 35.3% | 36.8% |
| idle% in **losses** | 37.6% | 35.3% | 38.3% |

**Idle time does not separate wins from losses**, exactly as the earlier analysis found
for herd size. It is a **level constraint on our ceiling**, not the mechanism of any
individual loss. An idle-crew fix should be expected to raise our flat output — which is
what we need against a field whose output rose 74% — and *not* to change the shape of how
we lose.

### On `hire_hands = 8`

We run **10 hands (mean 9.52 concurrent)**; opponents average **7.10** and are three
times more efficient per action. The naive read of that is "hire fewer".
**The data does not support it:**

- The morning — where hands actually work — is **96.4% utilised**. Cutting to 8 removes
  ~20% of the capacity doing the season's critical-path work (watering, feeding).
- At 9 units the crop-tile cap falls to **36**, and observed day-1/2 planting already
  reaches **36.8 tiles**. A cap that currently never binds would start binding.
- The saving is small and boundable: `_hire_cost` is `fib(n)` reset daily, so 10 hands
  cost **$143/day** and 8 cost **$54/day** — **~$89/day, ≈$2,670/season, ~5% of our
  mean**. Real, but an order below the herd gap.

**Phase 6's review was right to weight the planner's `hire_hands=8` preference weakly.**
This data explains it: an objective that cannot see production maturing past a 2-day
horizon sees only the $89/day and none of the morning throughput it buys. It is an
artifact, and the ladder is consistent with that reading.

---

## 7. Known Risks — R1's signature has changed, as designed

**R1 (feed-gate herd cap) is resolved live, and the constraint moved exactly where §6.9
said it would.**

| | earlier analysis (geese) | now (cows + top-up) |
|---|---|---|
| peak herd | 6.6 geese (range 5–8) | **10.1 animals** (8.1 cow + 2.0 sheep) |
| herd in wins vs losses | 6.8 vs 6.5 | **8.2 vs 7.8 cows** |
| binding constraint | wheat **supply** | **animal placement throughput** (§6 above) |

Two things carry forward unchanged:

- **Herd size still does not separate wins from losses** (8.2 vs 7.8). R1's fix raised
  our level, as predicted, and did not change how we lose. *Agrees with the earlier
  analysis.*
- **The coop cascade is gone.** Peak coops are now **0.0** across all 39 episodes
  (geese target is 0 unconditionally since Phase 4b), so the earlier analysis's bimodal
  5–8 / 45–50 coop artifact no longer exists. Pastures peak at 13.4.

### Not previously documented — surfaced by this analysis

1. **The animal-placement queue** (§6) — 29.1% of turns backlogged with space available.
   §6.9 predicted the constraint; nobody had measured its size.
2. **The market is converging, and the milk premium is eroding.** Mean end-of-season
   prices, versus the earlier analysis:

   | product | base | earlier mean end price | **now** |
   |---|---|---|---|
   | MILK | $160 | **$310** | **$203** (min $1, max $339) |
   | WOOL | $200 | $229 | $200 (min $1, max $255) |
   | EGG | $50 | $55 | $64 |
   | MELON | $130 | $75 / $8 split | $40 |

   **Milk's premium has fallen from ~1.9× base to ~1.3× base** as the field piled into
   cows — the free-rider erosion the earlier analysis named as its "single biggest
   unknown", now visibly happening. It has **not** collapsed (still above base, and the
   cow decision remains correct), but the margin that justified the switch is thinner
   than when it was measured, and it is still moving. **Any future animal-allocation
   decision must be re-measured at current prices, not on §1.6's 2026-08-11 figures**
   (rule 9).
3. **Sheep may be under-allocated.** The two highest-scoring opponents in the dataset
   ($108,617 and $103,442) both run **7 cows + 7 sheep**; we run 8.1 + 2.0. Wool has not
   crashed (mean end $200 = base). This is **opponent imitation, not measurement**, and
   the earlier analysis's warning against acting on exactly that reasoning applies with
   full force — recorded as evidence for Open Question 9, not as a recommendation.

---

## 8. Timing and health at scale

| | measured across all 40 episodes |
|---|---|
| Logs retrieved | **40/40** (after the index correction) |
| `CANARY_ENGINE_IMPORT=OK` | **40/40** |
| Turns timed | **28,760** |
| **`actTimeout` violations** | **0** |
| Worst single turn | **108 ms** of a 1,000 ms budget (10.8%) |
| Worst p95 (any episode) | **1.29 ms** |
| Global p50 / p95 / p99 | **0.418 / 0.915 / 1.563 ms** |
| Episodes not finishing `DONE` | **0** |

**No timing risk pattern exists.** The worst turn across 28,760 live turns uses 10.8% of
budget, and the median turn uses 0.04%. Consistent with the earlier analysis (worst
102.7 ms) on a structurally larger farm — the bigger herd did not move timing.

---

## 9. What this analysis does and does not support

**Well supported (39 public episodes, corrected indices, cross-verified):**

- We are **rank 2,702 of 4,405, below the field median**, and nowhere near top-10.
- Record 20W–19L; **0W–12L against opponents scoring ≥$65k**.
- Our output is still far flatter than opponents' (18% vs 42% sd), and **86% of the
  win/loss swing is the opponent**.
- **Our late game now accelerates** ($902 → $2,957/day), reversing the earlier
  analysis's central structural criticism — but at **56% of a strong opponent's rate**.
- **Opponent herd size predicts opponent score (r = +0.645); melon predicts nothing
  (r = +0.002).**
- The field's output rose **+74%** against our **+64%**.
- **29.1% of turns carry an unplaceable-only-by-the-farmer animal backlog**, with
  ~30 empty tiles and a 54.6%-idle afternoon crew alongside.
- Timing is safe with two orders of magnitude of margin.

**Genuinely uncertain at this sample size:**

- **Rating placement.** 40 episodes on a submission seeded at ~600 is not converged.
- **Whether the milk premium keeps eroding.** It has moved $310 → $203 in three days.
  Direction is clear; endpoint is not.
- **The sheep/cow split.** Two top opponents running 7+7 is suggestive and nothing more.
- **Melon-heavy archetype win rate (5W–1L)** rests on n=6 and is explained by selection,
  not by melon.

**Actively refuted by this data (previously believed):**

- **"Our economy has no late-game engine"** — it does now, and it is the largest single
  improvement the top-up delivered.
- **"Contested melon costs ~$4,900 and flips the record"** — costs nothing measurable
  now.
- **"We score more in our losses than our wins"** — reversed.
- **"The crop-tile cap or land is what limits planting"** — the cap never binds and
  ~30 tiles sit empty daily.

---

## 10. Recommendation — scoping the idle-crew experiment

Phase 6's review sequenced an "idle-crew / `hire_hands` investigation" after this
analysis. **The ladder data supports running it, and redirects its primary target.**

### Primary experiment — animal-placement throughput (Layer B)

**Constant/site:** `agent/routing.py:645` —
`_fetch_animal_from_shed`'s `if unit_index != 0: return None`.

**Change to test:** allow the first *N* unassigned units (not only the farmer) to fetch a
waiting animal — e.g. a new module constant `_ANIMAL_FETCHERS` swept over **1 (shipped)
/ 2 / 3**.

**Why this over `hire_hands`:** four independent measurements converge on it —
29.1% of turns backlogged with a structure free; 2.4–4.5 pastures standing empty;
54.6% afternoon idle; and herd size being the strongest correlate of opponent score
(+0.645) with our herd 3.1 animals below the strong-opponent mean. It converts idle we
have already paid for into the one asset that predicts scoring.

**Preserve, do not regress:** the existing docstring records a real, measured failure —
an earlier version checked fetching *before* the assignment lookup and left animals
**unfed for entire days**. The "no other assignment this turn" condition must stay; only
the `unit_index` restriction is under test. **Animal losses are a hard health gate here**
(shipped agent: 0).

**Expected size — a hypothesis, not a finding.** ~12 animal-days of production are
currently queued away per season; at the measured mean milk price (~$203) that is
plausibly **$2,000–4,000**, but the conversion from backlog-turns to placed-animal-days
is not linear and this figure is **explicitly not measured** (rule 9 — do not reuse it as
if it were).

### Secondary experiment — `_HIRE_HANDS` (Layer A, as originally sequenced)

**Constant:** `agent/portfolio.py:81` — `_HIRE_HANDS = 10`.

**Sweep two-sided: 8 / 10 / 12.** Two-sided specifically because this analysis predicts
**8 will lose** (the morning is 96.4% utilised; the crop cap starts binding at 9 units),
and a one-sided test confirming a predicted loss is worth less than one that could
surprise. Bound the prize before spending on it: the entire saving from 10 → 8 is
**~$89/day ≈ $2,670/season (~5%)**, against a herd gap worth considerably more.

### Method for both — this project's established standard

- **~8 seeds**, `townCenterSellInterval: 24`, shipped `portfolio.decide` as Layer A.
- **Mirror-decisive.** Report the `pass` arm if useful, but **gate on mirror** — rule 7,
  and this project has now had **four** `pass`-arm results fail to survive contention.
- **Health-gated:** animal losses, plant losses, shed discards, silent no-ops all 0.
- If the two arms disagree in sign, **that is the finding** — report and stop.

### What this analysis does *not* recommend

- **No portfolio change on the strength of opponent imitation.** The 7-cow/7-sheep
  observation and the eroding milk premium are inputs to Open Question 9, not licence to
  move `COW_TARGET` or `_SHEEP_TARGET`. The earlier analysis held this line and was
  vindicated by requiring a measurement first; hold it again.
- **No revival of Layer C.** Nothing here identifies a gap that search uniquely
  addresses. The gap is throughput and allocation — Layer A/B properties. The strategic
  ruling stands.
- **No reading of 51.3% as parity.** It is 50% against competent opponents plus a
  vanishing supply of free wins, at rank 2,702 of 4,405.

### The honest strategic framing

The feed-gate top-up worked: **+64% output, a genuine late-game engine, and a 9% → 50%
win rate against competent opponents.** In the same window the field improved **+74%**,
and we remain below median and 0–12 against the top tier. Both experiments above are
worth running — they are cheap, low-risk, and target measured defects — but together they
plausibly address **single-digit percentages**, against a gap to the top tier of roughly
**2×** in output and **5×** in rating.

**`docs/spec.md` §3's top-10 target is not reachable by constant-tuning from here.**
That is not an argument for resuming Layer C, which lost 6W–44L on its own merits. It is
an argument for saying plainly what the remaining runway (deadline 2026-09-30, ~6.5
weeks) can and cannot buy, so that the choice between "defend a working submission" and
"attempt a structural change" is made deliberately rather than by default.

---

## 11. Per-episode detail

`idx` = our player index in that episode. `cow`/`shp`/`mel` are the **opponent's** peak
counts.

| # | episode | idx | result | ours | opponent | margin | opponent name | cow | shp | mel |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 92474606 | 1 | **win** | $45,621 | $39,549 | +$6,072 | Narayan Sharan | 5 | 0 | 20 |
| 2 | 92475534 | 1 | **win** | $53,308 | $43,689 | +$9,619 | Gleb Naumkin | 4 | 8 | 12 |
| 3 | 92476452 | 0 | loss | $57,941 | $108,617 | −$50,676 | Gryffin Wang | 7 | 7 | 12 |
| 4 | 92477400 | 0 | loss | $59,044 | $62,331 | −$3,287 | whitelok | 8 | 3 | 15 |
| 5 | 92478337 | 0 | **win** | $60,649 | $60,205 | +$444 | Vansh Gupta | 0 | 5 | 23 |
| 6 | 92479266 | 0 | loss | $35,745 | $65,631 | −$29,886 | tyz123456 | 7 | 6 | 18 |
| 7 | 92480198 | 1 | **win** | $46,044 | $16,060 | +$29,984 | Guseinov Elvin | 0 | 0 | 16 |
| 8 | 92481136 | 1 | loss | $21,217 | $34,081 | −$12,864 | RAVI KUMAR696996 | 5 | 1 | 14 |
| 9 | 92482082 | 0 | **win** | $57,425 | $55,238 | +$2,187 | fakyyy | 2 | 3 | 4 |
| 10 | 92483004 | 0 | loss | $47,805 | $58,074 | −$10,269 | dentalsoup | 8 | 5 | 15 |
| 11 | 92483972 | 0 | loss | $62,538 | $66,572 | −$4,034 | Dapp | 7 | 8 | 8 |
| 12 | 92484913 | 0 | **win** | $57,468 | $41,045 | +$16,423 | Mohamed Judi | 4 | 0 | 16 |
| 13 | 92485842 | 0 | **win** | $61,728 | $57,639 | +$4,089 | sky233 | 2 | 2 | 6 |
| 14 | 92486913 | 0 | **win** | $55,267 | $39,469 | +$15,798 | ADITYA CHAVAN | 2 | 0 | 28 |
| 15 | 92487731 | 0 | **win** | $63,373 | $62,680 | +$693 | goksel yesiller | 4 | 2 | 3 |
| 16 | 92488662 | 1 | **win** | $57,892 | $36,543 | +$21,349 | wangyang denis | 7 | 0 | 14 |
| 17 | 92489601 | 0 | loss | $50,502 | $74,423 | −$23,921 | (non-ASCII name) | 9 | 0 | 23 |
| 18 | 92490557 | 0 | **win** | $47,338 | $38,275 | +$9,063 | Thomas De Sousa | 6 | 2 | 19 |
| 19 | 92491491 | 0 | loss | $50,426 | $62,965 | −$12,539 | Pratik Priyanshu | 7 | 2 | 12 |
| 20 | 92492443 | 1 | loss | $54,460 | $86,111 | −$31,651 | Tim McGarvey | 6 | 6 | 29 |
| 21 | 92493373 | 0 | **win** | $49,957 | $27,095 | +$22,862 | Artyom Sayapin | 7 | 4 | 11 |
| 22 | 92494313 | 0 | loss | $36,374 | $55,497 | −$19,123 | GanadorPlusUltra | 8 | 4 | 10 |
| 23 | 92495252 | 0 | loss | $52,864 | $72,171 | −$19,307 | Homii_N | 7 | 1 | 10 |
| 24 | 92496203 | 0 | loss | $52,883 | $65,329 | −$12,446 | KK | 10 | 8 | 6 |
| 25 | 92503692 | 1 | **win** | $37,257 | $33,979 | +$3,278 | Aditya Bharadwaj | 6 | 2 | 1 |
| 26 | 92531603 | 0 | loss | $43,482 | $49,704 | −$6,222 | TonightIsOver | 8 | 3 | 2 |
| 27 | 92541474 | 1 | **win** | $69,301 | $3,487 | +$65,814 | Riyaz Ur Rehman | 0 | 0 | 0 |
| 28 | 92580908 | 1 | loss | $46,767 | $66,703 | −$19,936 | LeonDuue | 8 | 4 | 9 |
| 29 | 92603079 | 0 | **win** | $61,598 | $57,527 | +$4,071 | Mark Holloway | 10 | 2 | 22 |
| 30 | 92626535 | 1 | loss | $47,280 | $103,442 | −$56,162 | Apil Khadka | 8 | 7 | 8 |
| 31 | 92668517 | 0 | loss | $49,595 | $75,193 | −$25,598 | (non-ASCII name) | 8 | 6 | 6 |
| 32 | 92685130 | 0 | loss | $46,349 | $80,643 | −$34,294 | Akshay V | 7 | 5 | 8 |
| 33 | 92739343 | 1 | **win** | $53,412 | $25,156 | +$28,256 | PradipBanerjee | 0 | 0 | 25 |
| 34 | 92790025 | 1 | **win** | $43,477 | $33,442 | +$10,035 | Cedoque BAGBONON | 3 | 2 | 5 |
| 35 | 92824509 | 0 | loss | $49,476 | $73,042 | −$23,566 | SirShifu | 16 | 0 | 23 |
| 36 | 92879247 | 0 | **win** | $56,743 | $49,621 | +$7,122 | Moo Point | 1 | 3 | 20 |
| 37 | 92938038 | 1 | loss | $48,951 | $62,807 | −$13,856 | aefinityaiinc | 4 | 3 | 23 |
| 38 | 92942747 | 1 | **win** | $41,246 | $15,133 | +$26,113 | BloomBerry | 0 | 0 | 22 |
| 39 | 92952665 | 1 | **win** | $42,530 | $33,960 | +$8,570 | André-Marie BEHANZIN | 8 | 9 | 15 |

**Validation episode 92474024** (agent vs a copy of itself): **$55,204 / $49,444**, both
`DONE`. Unlike the earlier analysis's validation episode — where both sides finished
*below* the ladder average because mirror play contests melon — both sides here land
**near** the ladder mean, consistent with §5: the portfolio no longer depends on the
contested resource.

### Reproduction

| artifact | path |
|---|---|
| Corrected manifest (per-episode index + cross-check) | `replays/submission-55469512/manifest.csv` |
| Manifest builder (resolves index, cross-checks canary) | `replays/submission-55469512/build_manifest.py` |
| Per-episode extracts | `replays/submission-55469512/summaries/summaries.json` |
| Raw replays / agent logs | `replays/submission-55469512/replays_raw/`, `logs/` |
