# Ladder performance analysis — first 20 public episodes

**Date:** 2026-08-11 · **Submission:** `55434445` ("v1 heuristic + canary") ·
**Episodes:** 20 public + 1 validation, all downloaded and parsed · **Analysis only —
no code changed.**

> **CLAUDE.md rule 7 — configuration.** Every episode below was played by the shipped
> Phase 4/5 agent (`agent/portfolio.py` + `agent/routing.py` + canary instrumentation) on
> Kaggle's live environment, which runs `townCenterSellInterval: 24` (§6.8). Local
> figures quoted for comparison were measured at interval **12** unless stated.
> Per-episode summaries: `replays/summaries/*.json`; agent logs: `replays/logs/`. Raw
> replays were deleted after extraction (~15 MB each, disk at 98%); they are
> re-downloadable via `kaggle competitions replay <id>`.

---

## 1. Headline

**Record: 9W–11L–0T (45%).** But the win rate is close to meaningless on its own, because
of the single most important thing in this dataset:

| | mean | sd | sd as % of mean |
|---|---|---|---|
| **Our** final money | $30,835 | $4,844 | **16%** |
| **Opponent** final money | $30,821 | $18,716 | **61%** |

**Our score barely moves. Theirs varies enormously. The outcome of every game is
therefore decided almost entirely by which opponent we drew, not by how we played.**

The clearest expression of that:

| | our money |
|---|---|
| in games we **won** | $30,112 |
| in games we **lost** | $31,427 |

**We score *more* in our losses than in our wins.** Our own curve is statistically
indistinguishable between the two outcomes at every checkpoint (day 10: −$49; day 15:
−$282; day 20: +$218; day 25: −$320). We are not losing games by playing badly on the
day. We are producing a flat ~$30.8k and losing whenever the opponent clears it.

**All 20 episodes finished `DONE` on both sides** — no crash, no timeout, no error status.

---

## 2. Rating trajectory

The Kaggle CLI exposes only the *current* `publicScore`, not per-episode rating, so this
is reconstructed from four observed snapshots rather than 21 — stated plainly rather than
implied to be a full series.

| When | Episodes played | Rating |
|---|---|---|
| On submission | 0 | 600.0 |
| After 91997638 (loss) | 1 | 500.8 |
| After 91998588 (loss) | 2 | **415.4** |
| Current | 20 | **502.2** |

**Trend: a sharp early drop from two opening losses, then a recovery of +87 over the
following 18 episodes.** Net −98 from the provisional starting rating. With 20 episodes
and an unsettled provisional rating this supports *"roughly mid-field, still
converging"* and nothing sharper. It does **not** support a claim that the agent is
improving or declining — the trajectory is dominated by which opponents matchmaking
supplied.

---

## 3. Opponent archetypes — where the record actually comes from

Classified by peak asset counts across the season.

| Archetype | n | W | L | win% | our mean | opp mean |
|---|---|---|---|---|---|---|
| **weak / underdeveloped** (<$15k) | 6 | 6 | 0 | **100%** | $29,701 | $8,530 |
| **animal-heavy** (≥8 cows+sheep) | 6 | 1 | 5 | **17%** | $34,763 | $45,072 |
| **melon-heavy** (≥16 melon tiles) | 4 | 0 | 4 | **0%** | $28,777 | $43,211 |
| balanced / other | 3 | 2 | 1 | 67% | $29,226 | $23,893 |
| wheat-heavy (≥15 wheat tiles) | 1 | 0 | 1 | 0% | $27,141 | $50,286 |

**We beat every underdeveloped bot and lose to almost every competent one: 6–0 against
the weak group, 1–10 against everything else.** The 45% record is a statement about the
ladder's population mix at this stage of the competition, not about parity with the
field's real strategies.

Notably our own mean is *highest* against the archetypes we lose to (animal-heavy:
$34,763) — further confirmation that our score is not the variable.

---

## 4. Where games are decided — the late-game plateau

Money gained per phase, averaged:

| group | d0–10 | d10–20 | d20–25 | d25–29 | total |
|---|---|---|---|---|---|
| **us** (all 20) | −$2,224 | **$19,543** | $6,561 | $3,492 | $27,373 |
| opponents (all) | −$766 | $10,554 | $9,081 | $9,714 | $28,583 |
| opponents who **beat** us | −$458 | $13,799 | $14,391 | **$14,946** | $42,678 |
| **strong opponents** (≥$45k) | −$152 | $14,792 | $18,157 | **$18,436** | $51,232 |

**Our income rate falls as the season progresses; theirs rises.**

- Us: **$1,954/day** mid-season (d10–20) → **$1,117/day** late (d20–29).
- Strong opponents: **$4,066/day** late — **3.6× our late-game rate.**

Read against the head-to-head trajectory, even in games we *lost* we were **ahead at day
20 by +$5,425**, still ahead at day 22, lost the lead at day 24, and finished −$10,704.

**Mechanically:** our economy is a front-loaded one-shot — the melon first cycle cashes
around day 11–12 (the +$15k step visible in every episode), after which we live on a
small egg-and-fertilizer trickle. Strong opponents build animal herds that *compound* and
peak in the final week.

**This matters for prioritisation.** The losses are not caused by a compounding sequence
of slightly-wrong decisions (which a search layer would fix). They are caused by the
economy having no late-game engine. That is a portfolio/Layer-A property.

---

## 5. The largest unexplained finding — the field inverted our portfolio

| | peak geese | peak cows |
|---|---|---|
| **us** | mean 6.6 (range 5–8) | 0 by design (§1.6) |
| **opponents** | **mean 0.7, max 3** | mean 3.4, max 11 |

**Not one opponent in 20 episodes ran 4 or more geese. Nine of 20 ran 4 or more cows.**
The top six opponents by score:

| opp $ | geese | sheep | cow | wheat | melon | opponent |
|---|---|---|---|---|---|---|
| $58,129 | 0 | 7 | **11** | 10 | 0 | juewang1p |
| $57,669 | 0 | 4 | 4 | 25 | 25 | Bogdan Sburlea |
| $52,030 | 0 | 0 | **9** | 0 | 13 | Marco Nasuelli |
| $51,444 | 0 | 0 | 0 | 5 | 22 | VENKY |
| $50,286 | 0 | 2 | **8** | 33 | 12 | HISOKY DEV |
| $49,229 | 0 | **8** | 6 | 0 | 4 | Jacob Hanlon |

`agent-design.md` §1.6 sets **cow = 0** ("strictly worse than a goose per dollar and per
action") and geese ≈ 20. The entire competitive field has independently done the
opposite. That is worth understanding rather than dismissing.

### Ground truth on why: milk and wool are chronically under-supplied

End-of-season market state, measured across all 20 episodes:

| product | base price | **mean end price** | mean end inventory vs `I0` |
|---|---|---|---|
| **MILK** | $160 | **$310** (min $203, max $364) | ≈ **−320** (below `I0` in 20/20) |
| **WOOL** | $200 | **$229** (min $1, max $255) | below `I0` in 18/20 |
| **EGG** | $50 | **$55** (min $42, max $67) | below `I0` in most |

**Milk finishes the season trading at roughly double its base price in every single
episode — including the one where the opponent ran 11 cows.** The town absorbs ~520 milk
units/season (3 shops × `townShopSellInterval` + the town centre) and the field supplies
nowhere near that, so milk sits permanently in *scarcity*, where the price curve pays a
premium.

Per-animal season economics at **realized** ladder prices (§1.4's measured yields):

| animal | cost | units/season | realized $/unit | gross/animal |
|---|---|---|---|---|
| Goose | $300 | 56 EGG | ~$55 | ~$3,080 |
| **Cow** | $400 | 39 MILK | **~$310** | **~$12,090** |
| Sheep | $500 | 38 WOOL | ~$229 | ~$8,700 |

A cow is worth roughly **4× a goose** at prices actually observed on this ladder — and it
costs *fewer* actions (interval 2, `max_held` 6 vs the goose's interval 1, `max_held` 4,
which forces harvesting every other day).

### The strong counter-argument, stated with equal weight

**This is not a recommendation to switch, and the case against is real:**

1. **Milk floors at just +76 units of net oversupply** (§1.3, re-verified). Its glut side
   is brutal — far steeper than egg's. It is lucrative *only* while under-supplied. Two
   players each running 8+ cows would put ~600 units into a market absorbing 520 and
   collapse it. One episode already shows wool at **$1** (92013878, where the opponent
   ran 7 sheep).
2. **The under-supply may be an artifact of an immature ladder.** These are the
   competition's first hours. If the field converges on cows, the premium disappears —
   and our advantage would evaporate exactly when we had committed to it.
3. **Egg's un-crashable log curve is precisely the low-variance property the project
   chose deliberately** (`docs/spec.md` §3: optimise consistency, not peak score). Egg is
   cheap but it cannot be denied. That reasoning has not been refuted.
4. **We have never run a single cow.** This is inference from a price model plus opponent
   imitation, not measurement.

**What the evidence does support:** our *level* is too low, and the asset mix is a
genuine open question that the project has never actually tested. It does **not** yet
support changing §1.6.

---

## 6. Known-issue check at scale

### R1 (herd capped at ~5 vs §1.6's ~20) — confirmed, but **not** what decides games

| | peak geese |
|---|---|
| all 20 episodes | mean **6.6**, range 5–8 |
| in games we won | 6.8 |
| in games we lost | 6.5 |

The cap is real and reproduces exactly as documented. **But herd size does not
distinguish wins from losses** (6.8 vs 6.5). The first analysis's read of R1 as the
headline gap does not survive contact with 20 episodes: it is a *level* constraint that
suppresses our ceiling, not the mechanism that loses individual games. Fixing it would
raise our flat ~$30.8k — worth doing — but it would not change the structure of how we
lose.

### Coop overbuilding — bigger and stranger than the first read, and **bimodal**

Peak coop counts, sorted: `[5, 7, 7, 7, 7, 7, 7, 8, 8, 45, 45, 46, 46, 46, 47, 48, 49, 49, 50, 50]`

**Sharply bimodal: 9 episodes stay at 5–8 coops; 11 episodes cover essentially the entire
50-tile farm in coops**, of which only 5–8 ever hold a goose. Almost nothing in between.
Some trigger flips the BUILD tier into a cascade in ~55% of episodes.

**My earlier hypothesis that this steals crop tiles is refuted.** A tile-level census of
episode 92009035 (a *low*-coop episode) shows **25–35 empty tiles every single day of the
season**, with wheat at 0–9 against its 16-tile target. Tiles are not the binding
constraint in either mode — the crew is. In low-coop episodes the land sits empty; in
high-coop episodes it is covered in coops that will never be filled. Either way the
constraint is crew throughput and the hour-9 planting cutoff (§2.4a), not land.

Outcome correlation is weak (low-coop 4W–5L, high-coop 5W–6L), so this is a behavioural
artifact worth understanding rather than a demonstrated cost.

### Melon posture and the `townCenterSellInterval` correction — **visible in the data**

| opponent melon commitment | n | our mean money | record | mean end melon price |
|---|---|---|---|---|
| ≥16 tiles (contested) | 6 | **$27,372** | 2W–4L | **$8** |
| <16 tiles | 14 | **$32,319** | 7W–7L | $75 |

**The compression predicted by the interval correction is real and measurable: contested
melon costs us ~$4,900 and flips the record.** Melon finished at or near the $1 floor in
**4 of 20** episodes. §1.8's posture row 3 fires in live play (it did not in self-play),
and always-replant's margin collapsing under contention — measured at +$755 against a
$2,318 sd in the re-validation — is consistent with what the ladder shows.

### Health metrics

- **Plant losses: 0.00 per episode across all 20.** The Phase 4 fix holds perfectly live.
- **Animal losses: mean 2.70/episode** — consistent with the 2.85 measured locally, so
  the R1 feed-flow issue reproduces live at the documented rate.
- Melon harvested: mean 112 units/episode, matching the corrected §1.9 figure (~115).

---

## 7. Timing and canary health at scale

| | value |
|---|---|
| Episodes with logs retrieved | **20/20** |
| `CANARY_ENGINE_IMPORT=OK` | **20/20** |
| `actTimeout` violations | **0** across all 20 episodes |
| Worst p95 (any episode) | **1.13 ms** |
| Worst single turn (any episode) | **102.7 ms** (budget 1,000 ms) |
| `interpreter()` derate | **1.46×** mean (n=80 probes, range 0.79–3.05×) |
| `deepcopy` derate | **3.16×** mean (range 1.53–6.58×) |

**Timing safety is confirmed as a pattern, not an assumption.** The two-episode read
(1.79×/5.00×) was pessimistic; across 80 probes the real derate is **1.46× for
`interpreter()` and 3.16× for `deepcopy`**, both far better than the assumed 8×. Worst
single turn is ~10% of budget and is always turn 0 (module import) or a probe turn.

**Implication for Phase 6:** a 24-turn day-rollout costs ≈ 3.16×0.39 + 24×1.46×0.129 ≈
**5.7 ms**, giving on the order of **170 day-rollouts per turn** — roughly 4× §2.3's
assumed ~41.

---

## 8. What this does and does not support

**Well supported (20 episodes, consistent):**
- Our output is opponent-independent at ~$30.8k ±16%, and outcomes are decided by
  opponent strength.
- We beat underdeveloped bots 6–0 and competent ones 1–10.
- Our income decelerates late ($1,954→$1,117/day) while strong opponents accelerate to
  $4,066/day; losses are decided after day 22.
- Timing is safe with large margin; the engine imports live.
- Plant losses are zero live; animal losses ~2.7 as documented.
- Contested melon costs ~$4,900 and correlates with losing.

**Genuinely uncertain at this sample size:**
- Whether the milk/wool premium is durable or an artifact of an immature field. **This is
  the single biggest unknown** and it decides whether §1.6's portfolio is wrong or merely
  under-executed.
- Whether the coop cascade costs anything measurable.
- Whether raising the herd to 12–20 geese would actually close the gap: 20 geese would
  put ~1,120 eggs into a market absorbing ~304, and although egg's log curve degrades
  slowly (~$38 at +800 units), this has never been measured.
- Rating direction. 20 episodes on a provisional rating is not a trend.

**Actively refuted by this data (previously believed):**
- That R1's herd cap is the primary reason we lose. It is a ceiling constraint; herd size
  does not separate wins from losses.
- That coop overbuilding steals crop tiles. Tiles are not the constraint — 25–35 sit
  empty all season.

---

## 9. Recommendation

**Highest value next step: a portfolio re-evaluation experiment — measure a
cow/sheep-inclusive portfolio against the shipped one — *before* starting Phase 6.**

**Why this over Phase 6.** A search layer optimises decisions *within* a portfolio. The
data says our decisions inside the current portfolio are already stable and adequate
(our output varies by only 16% and is essentially unaffected by opponent); what is
missing is a late-game engine. If milk is genuinely worth ~4× egg per animal at
achievable herd sizes, search over the current asset mix would optimise the wrong thing —
and Phase 6 is the project's largest remaining investment. The measurement is cheap
(days, not weeks), reuses the `sim_town_interval_melon.py` harness pattern, and either
outcome is decisive.

**Why this over fixing R1 first.** R1 is real and worth fixing, but the evidence now says
it raises our flat level rather than changing how we lose — and if the portfolio question
resolves toward cows, the feed-flow gate needs re-deriving for a different animal mix
anyway. Fixing R1 first risks doing the work twice.

**What would strengthen this recommendation:** a simulation showing a cow/sheep portfolio
beating the shipped one at the live config under *both* `pass` and mirror self-play, with
the mirror arm specifically testing the two-player milk glut (the +76-unit floor is the
main risk). Also: whether the milk premium persists as more ladder episodes accumulate
over the coming days.

**What would weaken or kill it:** mirror self-play collapsing milk to the floor — which
would show the ladder premium is a free-rider effect that disappears the moment we
compete for it, and would vindicate §1.6's original reasoning. Equally, a rising field
average that erodes the premium before we could exploit it.

**Explicitly not recommended:** changing `agent/portfolio.py` on the strength of this
analysis. Twenty episodes of opponent imitation is not the evidentiary standard this
project has held itself to, and the counter-arguments in §5 are strong enough that the
experiment must come first.

---

## 10. Per-episode detail

| # | episode | result | ours | opponent | margin | opponent name | archetype |
|---|---|---|---|---|---|---|---|
| 1 | 91997638 | loss | $29,857 | $57,669 | −$27,812 | Bogdan Sburlea | melon-heavy |
| 2 | 91998588 | loss | $33,767 | $51,444 | −$17,677 | VENKY | melon-heavy |
| 3 | 91999534 | **win** | $30,478 | $4,692 | +$25,786 | Arnab Mallick | weak |
| 4 | 92000477 | **win** | $23,371 | $20,406 | +$2,965 | SeaEag1e | balanced |
| 5 | 92001401 | loss | $21,604 | $27,585 | −$5,981 | zhaowang | melon-heavy |
| 6 | 92002366 | loss | $29,879 | $36,145 | −$6,266 | Rishabh Gupta | melon-heavy |
| 7 | 92003381 | loss | $32,952 | $52,030 | −$19,078 | Marco Nasuelli | animal-heavy |
| 8 | 92004288 | **win** | $30,677 | $16,693 | +$13,984 | Mert Olgun899 | balanced |
| 9 | 92005228 | **win** | $31,974 | $10,847 | +$21,127 | Rabbiya affan | weak |
| 10 | 92006176 | loss | $27,141 | $50,286 | −$23,145 | HISOKY DEV | wheat-heavy |
| 11 | 92007145 | loss | $30,968 | $34,533 | −$3,565 | Tomas Escobar Rivera | animal-heavy |
| 12 | 92008110 | **win** | $24,745 | $704 | +$24,041 | Hojin Jang | weak |
| 13 | 92009035 | loss | $38,810 | $49,229 | −$10,419 | Jacob Hanlon | animal-heavy |
| 14 | 92009055 | **win** | $29,410 | $12,521 | +$16,889 | Azizii Gill | weak |
| 15 | 92010034 | **win** | $37,214 | $8,268 | +$28,946 | rihiRule | weak |
| 16 | 92010983 | **win** | $38,760 | $37,765 | +$995 | serene ng | animal-heavy |
| 17 | 92011952 | loss | $35,059 | $38,743 | −$3,684 | Tomas Escobar Rivera | animal-heavy |
| 18 | 92012931 | **win** | $24,383 | $14,151 | +$10,232 | Tetsuya Sasaki | weak |
| 19 | 92013878 | loss | $32,028 | $58,129 | −$26,101 | juewang1p | animal-heavy |
| 20 | 92040162 | loss | $33,630 | $34,580 | −$950 | Handry Novianto | balanced |

**Validation episode 91997046** (agent vs a copy of itself): $23,471 / $18,002, both
`DONE`. Notably both sides scored well below the ~$30.8k ladder average — mirror
self-play contests melon and fertilizer with an identical strategy, which is the
contested case §1.7's re-validation also found hardest.

**Aggregate action mix** (151,260 of our unit-actions vs opponents' 96,935):

| | PASS | movement | WATER | HARVEST | FEED/CARE | other productive |
|---|---|---|---|---|---|---|
| **us** | **40.2%** | 39.2% | 7.2% | 2.7% | 2.4% | ~8% |
| **opponents** | **18.7%** | 51.3% | 12.6% | 6.2% | ~3% | ~8% |

We take 1.56× as many unit-actions as our opponents and convert far fewer of them into
work — 40% idle against their 19%. This is §2.4a's idle-crew finding reproducing on the
live ladder at scale.
