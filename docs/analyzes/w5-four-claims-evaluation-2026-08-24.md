# W-5 — Evaluation of four proposed strategy claims

**Created:** 2026-08-24 · **Author:** Claude Code
**Data:** the same 83 live replays as `docs/replay-analyze-55680246/findings.md`
(82 competitive + 1 self-mirror), submission `55680246`, engine **1.32.7**,
`townCenterSellInterval = 24`. Every number below is measured on that set unless
it says otherwise (rule 7).

**Scripts (all measurement-only; no source file was modified):**
`docs/research/w5_four_claims_analysis.py`, `docs/research/w5_frontrun_damage.py`,
`docs/research/w5_care_coverage.py`.

---

## 0. Verdicts at a glance

| # | Claim | Premise | Verdict |
|---|---|---|---|
| 1 | Market front-running | **partly true** (milk yes, strawberry no) | **Already half-shipped.** The remaining half is real and is the only one of the four worth engineering — but it cannot be measured locally today. |
| 2 | Movement waste / TSP routing | **inverted** | **NO-GO.** The 41.1% figure is our *retired* agent; the shipped one already beats the field on effective actions per turn. |
| 3 | Beam-searched opening book | **false** | **NO-GO.** We already open earlier and richer than the field, and the opening explains only ~12% of the outcome. |
| 4 | Turn-0 saturation detection | **impossible as stated** | **Strongest of the four once reframed.** Not turn 0 — day 12. But it must be scored on margin, not bank. |

---

## 1. Claim 1 — market front-running

### 1.1 The price-crash premise, checked

The claim states strawberry and milk hit the $1 floor ~62% of the time. Measured
across all 83 episodes:

| product | ends at $1 | **touches** $1 at some point | mean end price | mean season max |
|---|---:|---:|---:|---:|
| MILK | **67.5%** | 71.1% | $43.5 | $209 |
| WOOL | **44.6%** | 67.5% | $87.5 | $226 |
| MELON | 2.4% | 97.6% | $28.1 | $272 |
| **STRAWBERRY** | **0.0%** | 54.2% | **$97.9** | $216 |
| CARROT / EGG / TOMATO / WHEAT | 0.0% | 0.0% | — | — |

**Milk is confirmed** — 67.5%, close to the claimed figure. **Strawberry is not.**
Strawberry dips to the floor in half of all episodes and *recovers every single
time*: it never ends below $1 and its median end price is $66. The mechanism is
the one `CLAUDE.md` already flags as rule 9's recurring trap — shops drain
*continuously*, so a strawberry glut is temporary while a milk glut is not
(milk's drain is 8.7 units/day against strawberry's 12.6, into far larger
volume). **A front-run against strawberry buys a temporary dent; against milk and
wool it buys a permanent one.**

### 1.2 What is actually observable about the opponent

Verified against the installed engine (`kaggriculture.py:952`, `:142`, `:169`):

- **`farms` is shared.** `state[i].observation.farms = obs0.farms` — you see the
  opponent's whole board: every tile's crop, `planted_day`, `yield_units`,
  `watered_today`, every animal's `consecutive_unfed`, their money, their hands,
  their unlocked quadrants.
- **`shed` is NOT.** It lives in `private` (`_new_private()`), which is per-seat.

So the claim's "rakibin tarlasını **ve envanterini** analiz eden bir modül" is
half-buildable. You can compute exactly when their crops mature. You cannot see
what they are holding, and **harvest is not the sale** — goods sit in an
invisible shed for an arbitrary number of turns first. The observable sale signal
is the market inventory jump, which arrives *after* the fact.

### 1.3 The mechanism is already in the shipped agent

`agent_route/main.py:261` — `_preempt_shift()`. It pulls our own next-turn
scheduled SELL orders forward by one turn (`_repay_shift` removes them next
turn), gated on `_clone_distance(obs) <= _PREEMPT_MAX_CLONE_DISTANCE` (6).
`_PREEMPT_ENABLED` was flipped to `True` on 2026-08-23/24.

It is the single largest measured win in this project's recent history: clone win
rate **16.7% → 87.5%**, pooled **86.5% → 97.9%** (8 seeds × both seats × 6
opponents). The claim's core intuition is correct and is already earning money.

Its limitation is precise: it predicts the opponent's sells by assuming *they run
our route*, so it only fires against clones. It does not read their tiles at all.

### 1.4 New measurement — the two halves of a front-run, priced

W-4 already measured **deferral** (sell later): $2,095/episode ceiling, NO-GO
against a $5,000 bar. Nobody has measured **acceleration** (sell earlier), which
is what this claim actually proposes. Both halves, measured now:

**Half A — what we gain.** For each of our premium sells, the price at 1/2/3 days
earlier, constrained to units we actually had in the shed at that turn:

| window | mean/ep | median/ep | max/ep |
|---|---:|---:|---:|
| −24 turns | **$1,307** | $1,294 | $2,649 |
| −48 turns | $1,743 | $1,705 | $5,347 |
| −72 turns | $2,308 | $2,310 | $5,987 |

6,878 of our sell orders could not be moved a day earlier at all — the goods did
not exist yet. **Our own gain is bounded at ~$1.3k, below W-4's bar.** Sell-timing
in *both* directions is now measured and both are small.

**Half B — what the opponent loses. This has never been measured, and it is an
order of magnitude larger.** For each opponent premium sell, the price drop they
would have taken had our sells inside the following window landed before theirs:

| window | damage we **could** inflict | damage we **already take** |
|---|---:|---:|
| 1 day | **$12,342**/ep | $12,379/ep |
| 2 days | $21,542/ep | $21,100/ep |

Per product at the 1-day window: STRAWBERRY $4,556, MILK $4,356, WOOL $1,526,
MELON $1,904.

Two things follow. First, **the exchange is currently an exact wash** — we deal
$12,342 and take $12,379. Neither side is front-running the other; both are
selling continuously into the same market and "who is first today" is a coin
flip. Second, **on an Elo ladder the opponent's loss is worth exactly as much as
our gain**, and our median |margin| is $3,944 with 20 of 32 losses inside $5,000.
A perfect 1-day front-run would swing the margin by ~$24.7k and flips **26 of 32
losses on paper**.

> ⚠ **That $24.7k is an accounting rearrangement, not a simulation.** It assumes
> every one of our sells in the window moves earlier (half A says most cannot),
> that our own price is unaffected (it is — half A's $1,307 is the honest
> number), and that the opponent does not react. Treat it as an upper bound on
> the *prize*, in the same class as rule 9's "300 tomato units × $900" error.

### 1.5 Where we are actually being front-run

Volume-weighted sell timing, ours minus the opponent's, over 82 competitive games
(positive = we sell earlier):

| product | our lead | our $/unit | opp $/unit |
|---|---:|---:|---:|
| MELON | **+2.03 d** | **$171.2** | $125.1 |
| MILK | +0.64 d | $100.2 | $97.3 |
| WOOL | **−0.77 d** | $123.8 | **$127.0** |
| STRAWBERRY | **−0.72 d** | $131.1 | **$144.2** |

We already win the melon race decisively. **We lose the strawberry and wool races
— and those are exactly the two products the field out-earns us on.** Units and
revenue per episode:

| product | our units | opp units | our $ | opp $ |
|---|---:|---:|---:|---:|
| STRAWBERRY | 249.6 | **296.7** | $32,902 | **$42,871** |
| WOOL | 171.6 | 174.6 | $24,055 | $23,461 |
| MELON | 120.0 | 116.5 | **$20,541** | $13,549 |
| WHEAT | **1,217.9** | 789.6 | **$55,727** | $36,015 |

**Strawberry alone is a $9,969/episode gap**, and we sell it later than they do.

### 1.6 Verdict and the honest blocker

**The claim is right, is already half-shipped, and the untested half is the
single most valuable open item in the project.** The narrow next step is a
one-constant experiment that already exists as a harness variant: widen
`_PREEMPT_MAX_CLONE_DISTANCE` (6 → 24; `bench_strategy_1327.py`'s `preempt_wide`
/ `preempt_best_guess`), optionally biased toward STRAWBERRY and WOOL.

**But the local benchmark cannot currently answer it.** The shipped agent is
94–2 pooled: **80–0 against all five ladder opponents**, 14–2 against the clone.
Widening the clone gate changes nothing against a clone (distance ≈ 0) and there
is no headroom left against the ladder. Running that sweep would burn ~5 hours
and return "no difference" for a reason that has nothing to do with whether the
idea works. **Measuring this requires either new, genuinely stronger local
opponents, or a live A/B via submission.** That choice is yours to make — it is
not a technical blocker I can route around by measuring harder.

---

## 2. Claim 2 — movement waste and TSP routing

### 2.1 The 41.1% figure does not describe the shipped agent

It comes from `docs/research/ladder-performance-analysis-55469512.md` §6 and
measures **`main.py` + `agent/`** — this project's own heuristic agent, from
submission `55469512`. That agent is not what ships. `agent_route/` is.

**And even in that table the premise is inverted:** opponents' movement share was
**56.6%**, *higher* than our 41.1%. Our problem there was `PASS` at 36.1% against
their 12.1% — idleness, not walking. "Top-10 players fit more production into
each action by moving less" is contradicted by the very data it was drawn from.

### 2.2 The shipped agent, measured

83 episodes, all 1.15M unit-actions:

| | unit-actions | PASS | MOVE | PRODUCTIVE |
|---|---:|---:|---:|---:|
| **us** (`agent_route`) | 589,420 | **9.7%** | 49.8% | 40.5% |
| opponents | 557,911 | 7.2% | 46.8% | **45.9%** |

The idleness problem is gone — 36.1% → 9.7%. Movement is now slightly *above*
the field, and the productive share sits 5.4pp below it.

### 2.3 That 5.4pp gap is the opponents wasting actions, not us

The verb breakdown pointed at `CARE`: opponents 9.3% of actions, us 4.7%. The
engine no-ops a second `CARE` on an already-cared animal (`cared_today`), so a
raw count cannot distinguish coverage from waste. Resolving every `CARE` to the
tile the acting unit was standing on:

| | animal-days | CARE **coverage** | CARE actions issued | of which effective |
|---|---:|---:|---:|---:|
| **us** | 27,859 | **92.6%** | 330/ep | **315 (95%)** |
| opponents | 25,795 | 91.5% | 632/ep | 288 (46%) |

**We cover more animal-days than the field while issuing half the actions.**
Opponents burn ~344 CARE actions per episode on animals already cared for.
Netting that out, effective productive actions per episode are ~2,876 for us
against ~2,782 for them — **we are ahead, not behind.**

### 2.4 Verdict

**NO-GO, on a refuted premise.** There is no action-economy deficit to convert.
Separately, implementing TSP routing would mean rewriting `agent_route`'s
recorded route, and W-3 measured exactly that class of surgery at **−$5,927
(contested) to −$21,663 (uncontested)** — correctly built, still lost, to crew
contention. The residual idle we do have (≈670 PASS/ep, 149 of them at hour 0's
HIRE turn and the rest in hours 16–23) is worth at most the 25 un-cared
animal-days per episode it could backfill.

---

## 3. Claim 3 — a beam-searched opening book

### 3.1 We already open earlier and richer than the field

82 competitive games:

| metric | us (mean ± sd) | opponents (mean ± sd) |
|---|---:|---:|
| first `BUY_LAND` day | **6.00 ± 0.00** | 6.16 ± 0.74 |
| mean hires/day, d0–14 | **7.38 ± 0.03** | 6.73 ± 0.68 |
| peak hires in one day | 12.00 ± 0.00 | 13.12 ± 1.08 |
| **bank at day 15** | **$18,066** | $14,047 |

The claim's "top-10 buys its first land on day 7 and ramps to 14 hands" is not
what this field does, and we are not behind on either axis. On peak hires,
`CLAUDE.md` already records why chasing 14 is wrong: a flat ask of 12 loses 60%
and craters opening cash to $0, 14 loses 79%, 16 goes bankrupt.

### 3.2 The opening is not where the games are decided

- corr(day-15 bank, final bank) = **+0.345** over 164 agent-episodes (+0.446 for
  opponents alone). The opening explains ~12–20% of final variance.
- **In the 32 games we lose, we are still ahead at day 15**: $16,885 vs $15,824.
  We reach day 15 richer than the opponent and lose anyway.
- Opponents who beat us open *later* (first-land 6.00, hires/day 7.14) than we
  do, and less richly ($15,824 at day 15 vs our $16,885).

### 3.3 The agent already is an opening book — for all 720 turns

`agent_route/main.py` is a recorded route reconstructed from the top-of-field
consensus, executed with adaptive guards. It does not decide the opening with
if-else; it replays a validated one. A 15-day beam search would replace the first
360 turns of a route that scored 1752 Elo with one optimised for **day-15 cash** —
a proxy that correlates +0.345 with the outcome, and precisely the class of
mean-bank objective that `docs/analyzes/top10-strategy-decision-2026-08-20.md`
measured to *invert* head-to-head ordering.

### 3.4 Verdict

**NO-GO.** Wrong premise (we already open earlier and richer), wrong lever (the
opening explains ~12% of the outcome), wrong objective function (day-15 cash is
the proxy this project already proved misleading), and it would splice a searched
prefix onto a recorded route whose later turns assume the prefix's board state —
the same coupling that made W-3's much smaller 8-tile surgery lose.

---

## 4. Claim 4 — turn-0 saturation detection

### 4.1 As stated it is impossible — there are no shops at turn 0

`_new_town()` returns `{"unlocked_shops": []}` (`kaggriculture.py:189`).
Shops unlock in `_end_of_day` at one per `townShopUnlockInterval` (3) days,
**drawn with replacement** from the 8 types, capped at `MAX_SHOP_INSTANCES = 8`.

Measured: **0 shops at turn 0 in 83 of 83 episodes**, and 8 by the end in all 83.
Fraction of the final shop set observable, by day:

| day | 1 | 3 | 6 | 9 | 12 | 15 | 18 | 21 | 24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| known | 0% | 12.5% | 25% | 37.5% | **50%** | 62.5% | 75% | 87.5% | 100% |

The full composition is known on **day 24 of 30**.

### 4.2 But the underlying idea is the strongest of the four

The draw varies enormously, and it is the dominant determinant of realized price:

| product | shop drain, units/day (min / mean / max) | r(drain, our $/unit) | our $/unit, low tercile → high |
|---|---:|---:|---:|
| STRAWBERRY | 6 / 25.3 / 42 | **+0.855** | $64.5 → **$212.5** |
| MILK | 0 / 17.5 / 42 | +0.807 | $39.5 → $175.9 |
| WOOL | 0 / 10.3 / 36 | +0.848 | $41.9 → $221.8 |
| CARROT | 0 / 16.7 / 48 | +0.769 | $40.4 → $80.0 |
| WHEAT | 12 / 32.9 / 48 | +0.821 | $43.5 → $48.3 |

**Three-fold price swings, driven by a random draw we currently ignore.** And it
is largely knowable in time: r(drain observable at day 12, final drain) = **+0.808**
for strawberry, +0.748 milk, +0.730 wool. Half the information arrives by day 12,
and it predicts 80% of the rest.

Meanwhile **we are a constant**: our strawberry units sold have cv **0.039**
against the field's 0.220; wheat 0.115 against 0.838. We sell the same basket
into a market whose absorption capacity varies by a factor of seven.

**MELON is the exception and this explains its stability:** melon appears in no
shop's demand list, so its only sink is the town center. It is the one product
completely immune to the draw — which is why our melon $/unit is the most stable
number we have, and why the melon position keeps measuring as a real, bounded
prize.

### 4.3 The trap — and it is the metric error this project has already made once

| correlation | value |
|---|---:|
| r(strawberry final drain, **our bank**) | **+0.485** |
| r(milk final drain, **our bank**) | **+0.515** |
| r(strawberry final drain, **our margin**) | **+0.002** |
| r(milk final drain, **our margin**) | **−0.114** |

The shop draw explains a quarter of our *bank* variance and **none of our
margin**, because the opponent farms the same town. It is a shared shock. A rich
draw makes both players rich.

**So adaptation only pays to the extent that we adapt better than the opponent
does** — and any GO bar for this work must be scored on margin or head-to-head
win rate, never on mean bank. That is exactly the substitution
`top10-strategy-decision-2026-08-20.md` §2 documented (mean bank ranks
`ledger_lena` first and `closer_cleo` last; the ladder ranks them the other way
round), and `docs/research/bench_h2h_winrate.py` is the corrected metric.

### 4.4 Verdict

**Reframe and keep.** Not "read shop capacity at turn 0" — that reads an empty
list. The buildable version is **"from day 9–12 onward, weight the sell side
toward the products this draw actually favours."**

The reason to prefer the sell side over the crop mix is cost, not preference:

- **Sell-side is a guard-layer change.** `_impact_score` already ranks which
  sells win the 10 market-order slots and was synced to the correct 1.32.7 model
  in W-2. Making it drain-aware touches no recorded action.
- **Crop-mix is trace surgery**, and W-3 measured four separate attempts at it,
  all NO-GO, the best-built one at −$5,927 to −$21,663.

---

## 5. What this pass found that nobody asked about

1. **We are being front-run on strawberry and wool** (−0.72 and −0.77 days) and
   it costs ~$10k/episode on strawberry alone. Claim 1's mechanism pointed at the
   right lever but the wrong target — melon, which we already win by two days.
2. **The local benchmark suite is saturated.** 94–2 pooled, 80–0 on every ladder
   opponent. No sell-timing, preemption or portfolio change can be *discriminated*
   locally any more. This is now the binding constraint on further work, ahead of
   any particular strategy idea, and it applies to all four claims.
3. **Opponents waste ~344 CARE actions per episode** on already-cared animals —
   ~12% of their entire action budget. Our guard layer is genuinely better than
   the field's at converting actions into effects.

---

## 6. Ranked recommendation

| rank | item | cost | expected value | blocker |
|---|---|---|---|---|
| 1 | Widen preemption past the clone gate, biased to STRAWBERRY/WOOL | 1 constant + a harness run | ceiling $12k/ep margin, realistic fraction unknown | **needs a stronger opponent set or a live A/B** |
| 2 | Build 2–3 harder local opponents (e.g. our own shipped agent with preemption on, at several tunings) | 1 session | unblocks rank 1 and everything after it | none |
| 3 | Shop-drain-aware `_impact_score` (claim 4, reframed) | guard-layer only | unmeasured; must be scored on **margin** | needs rank 2 first |
| — | TSP routing (claim 2) | high | **negative** | premise refuted |
| — | Beam-search opening (claim 3) | very high | **negative** | premise refuted |
