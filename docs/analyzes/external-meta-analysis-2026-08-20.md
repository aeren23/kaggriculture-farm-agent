# External meta analysis — the reference ladder, the shared meta line, and what it costs us

**Date:** 2026-08-20 · **Trigger:** `docs/research/strategic_gap_analysis.md` §4.1, the last
open item after §3's numbered priorities were retired
(`docs/plans/roadmap-retrospective-2026-08-20.md` §9) · **Analysis only — no agent code
changed.**

> **Answer up front, and it is not the answer §4.1 anticipated.**
>
> §4.1 proposed downloading four resources to *refine* our feature comparison. What the
> download actually produced is a **runnable opponent stronger than anything this project
> has ever measured against**, and it overturns a structural assumption behind every
> measurement we have taken.
>
> Our agent **beats tiers 0–5 of the reference ladder 8–0 each** and **loses 0–32 to
> tiers 6–9** ($40,751 vs $125,435, 4 seeds × 2 seats). More important than the margin:
> against a do-nothing opponent we bank **$70,078**, against the meta line **$40,751** —
> a **−42% contested penalty on identical production**. Every unit we grow is the same in
> both games. The entire loss is **price**.
>
> Development rule 7 requires two configurations before shipping, and names them `pass`
> and mirror self-play. **Neither of those arms contains an opponent capable of flooding
> the shared market**, so both have been systematically overpricing the exact goods a
> strong opponent destroys. This document is mostly the consequences of that.

---

## 1. What was acquired, and what each thing turned out to be

All four §4.1 resources were downloaded via the Kaggle CLI into `data/external/`
(gitignored — 15 MB, re-downloadable; commands in §12).

| §4.1 said | what it actually is |
|---|---|
| `raykkretzschmar/kaggriculture-reference-agents` — "reference agents for local benchmarking" | **A 10-tier runnable ladder** spanning $3,000 → $164,000 of end-of-season bank, plus `price_curves.csv`, `crop_economics.csv`, a head-to-head league table, and a per-day season timeline. Tiers 0–5 are MIT-licensed original teaching agents; tiers 6–9 embed the shared public meta line (§11). |
| "Findings from Zero to Top Meta" notebook | **A 41,000-word working diary** by a competitor who reached rank 9 (score 3085.4) and then plateaued. Its most valuable content is not the blueprint — it is the record of *what stopped working and why* (§8). |
| `market_elasticity.csv` from an "Advanced Simulation Toolkit" | **Does not exist under that name.** The equivalent is `price_curves.csv` in the reference-agents dataset. Cross-checked against `agent/constants.py` (§9) — our model is correct; the dataset's *derived* columns are not (§9.2). |
| `georgymamarin/kaggriculture-episodes` daily refresh | Live and refreshed 2026-08-19. **79,264 seat-rows** now (was 66,000 at the time of `competitor-strategy-analysis.md`), joinable to per-agent `rating_after`. Re-analysed in §7. |

**Two resources §4.1 did not know about and that changed the answer:**

- The reference ladder's tiers 6–9 are **executable**, which turns "what does the meta do"
  from a table of averages into an opponent we can actually play.
- A second community notebook (`busyaprime/what-actually-wins-on-the-kaggriculture-ladder`)
  measures the ladder's *own trajectory* and reports it has **stopped climbing** (§8).

---

## 2. The headline measurement — our agent against the full ladder

**Configuration (rule 7):** shipped `main.py` at working-tree HEAD, engine
`kaggle-environments 1.32.6` (the confirmed live version), `episodeSteps=720`,
`townCenterSellInterval=24` (live), seeds 7000–7003, **both seats played** (8 episodes per
opponent). Script: `docs/research/bench_reference_ladder.py`.

| tier | opponent | our mean bank | their mean bank | W–L | our range |
|---:|---|---:|---:|:---:|---|
| 0 | fallow_finn (does nothing) | **$70,078** | $3,000 | 8–0 | 60.8k – 77.9k |
| 1 | wheat_walter | $62,617 | $6,419 | 8–0 | 55.2k – 69.0k |
| 2 | rotation_rosa | $60,191 | $10,464 | 8–0 | 48.4k – 67.8k |
| 3 | homestead_hana | $65,558 | $14,238 | 8–0 | 61.0k – 68.4k |
| 4 | melon_mateo | $58,903 | $9,286 | 8–0 | 40.3k – 69.3k |
| 5 | rancher_rita | $47,205 | $24,942 | 8–0 | 37.3k – 65.3k |
| **6** | **broker_bea** | **$40,751** | **$125,435** | **0–8** | 23.3k – 57.8k |
| **7** | **ledger_lena** | **$40,803** | **$125,689** | **0–8** | 23.4k – 57.8k |
| **8** | **slotter_silas** | **$40,366** | **$124,696** | **0–8** | 22.3k – 57.7k |
| **9** | **closer_cleo** | **$37,439** | **$115,681** | **0–8** | 22.5k – 47.4k |

**Read three things off this table.**

1. **We sit at tier 5–6 of a 10-tier ladder.** `rancher_rita` — a documented teaching agent
   whose lesson is "hold 16 days of feed reserve" — banks $24,942 against us while we bank
   $47,205. We beat her comfortably. The next rung is a **3.1× wall**.
2. **The wall is flat.** Tiers 6–9 differ from each other *only in their market/SELL layer*
   and all four beat us 8–0. There is no tier we half-beat. This is not a margin to close
   by tuning; it is a different production scale.
3. **Our own bank falls as the opponent strengthens** — $70,078 → $40,751 across the same
   30 days on a physically separate farm. That number is the subject of §4 and §5, and it
   is the most decision-relevant finding in this document.

**Verification against the dataset's own claim (rule 6).** The dataset reports
`broker_bea` at $164,265 vs `starter` under engine 1.32.7. Re-run in our engine at 1.32.6,
package-default config, seed 7000: **$185,289**. `rancher_rita`: claimed $46,211, measured
$41,896. Same order of magnitude, seed- and version-dependent — the claims reproduce.

---

## 3. What the meta line actually is

Tiers 6–9 do **not** contain a heuristic. Each embeds `_TRACE`, a base85/zlib-compressed
**720-step literal action sequence** — a recorded replay, replayed. The dataset's `NOTICE`
documents why it is uncredited: running an identity check over 530 downloaded public
replays finds *identical 712-turn farmer/hand sequences played by unrelated teams* — one
group of 29 teams, another of 15, another of 8, with **104 distinct teams** appearing in
at least one shared plan.

Decoded (`docs/research/bench_meta_trace_profile.py`), the plan is:

| dimension | meta line | **us (shipped)** |
|---|---|---|
| seeds bought | 44 STRAWBERRY, 21 MELON, 66 WHEAT | 44 CARROT, 27 MELON, 87 WHEAT, **0 strawberry** |
| animals | 8 COW + 6 SHEEP (14 pastures) | 8 COW + 2 SHEEP |
| **wheat bought from market** | **967 units** | 159 units |
| land | 2 extra quadrants, bought **day 7 and day 10** | 1 extra quadrant, **day 0** |
| crew | ramp **4→6→8→10→11→12**, hitting 12 on day 10; HIRE spread over **3–4 turns/day** | flat 10 from day 0, HIRE at hour 0 only |
| `FERTILIZE` | **107 applications** | 0 (collected and sold) |
| `PASS` share of unit-actions | **5.1%** | 36.1% (ladder-measured) |

Two structural notes that matter more than the numbers:

- **The crew shape is the opposite of what we tested.** Priority 3-reopened's C-1 measured a
  *flat* ask of 12/14/16 from day 0 and found it craters cash to $0 and kills 112 plants
  (`docs/plans/priority-3-reopened/crew-ceiling.md`). The meta line spends **less** than we
  do on crew for the first six days (4–6 hands vs our 10) and more from day 10 onward. C-1
  and C-2 tested *flat lifts* and *short spikes*; neither tested a **ramp that is cheaper
  than the baseline early**. That axis remains genuinely unmeasured — see §10.
- **They are net-neutral on wheat, not profitable.** They sell 826 units for $35,295 and
  buy 927 for $38,084 — a **−$2,789 round trip**. Wheat is not an arbitrage; it is a feed
  pipeline bought rather than grown. This does not contradict `agent-design.md` §1.5's
  "grow beats buy", but it does show the top of the field treating a $38k feed bill as an
  ordinary cost of running 14 animals at full `CARE`.

---

## 4. Exact unit economics — a fully reconciled ledger

**Configuration:** seed 7000, both matchups, tcsi=24, shipped agent as player 0. Script:
`docs/research/bench_money_audit.py`. **Both players reconcile to `resid=$0`** against the
engine's only three money-mutating code paths, so these are exact, not estimates.

### 4.1 Contested — us vs `broker_bea`

| line | **us** | **meta line** |
|---|---:|---:|
| STRAWBERRY | — | **274 u → $71,509** (avg $261) |
| MILK | 135 u → $27,121 | 230 u → $45,546 |
| WHEAT (sold) | 179 u → $6,696 | 826 u → $35,295 |
| FERTILIZER | 144 u → $8,106 | 217 u → $14,999 |
| MELON | 114 u → $17,978 | 120 u → $13,124 |
| WOOL | **22 u → $40** | 168 u → $11,837 |
| CARROT | 68 u → $2,519 | — |
| **gross sales** | **$62,460** | **$192,310** |
| total costs | $19,781 | $61,940 |
| **final bank** | **$45,679** | **$133,370** |

**Strawberry alone ($71,509) exceeds our entire gross.** It is 37% of their revenue and
they realize **$261/unit across 274 units** — 2.2× its $120 base, with no sign of glut.

**Melon is the one line where we are competitive** (114 vs 120 units). Our melon position
is not the problem.

**We under-spend, badly.** $19,781 of costs against their $61,940. We are not being
out-executed on a shared budget; we are running a smaller business.

### 4.2 The contested penalty, isolated

Same seed, same agent, only the opponent changes:

| our line | vs `fallow_finn` (nobody selling) | vs `broker_bea` | delta |
|---|---:|---:|---:|
| MILK (135 u both) | $32,548 | $27,121 | −$5,427 |
| MELON (114 u both) | $25,842 | $17,978 | −$7,864 |
| FERTILIZER (144 u both) | $12,341 | $8,106 | −$4,235 |
| **WOOL (22 u both)** | **$5,287** | **$40** | **−$5,247** |
| WHEAT (179 u both) | $4,081 | $6,696 | **+$2,615** |
| CARROT (68 u both) | $2,593 | $2,519 | −$74 |
| **total** | **$82,692** | **$62,460** | **−$20,232** |

**Our unit production is byte-identical in both games** — 135 milk, 114 melon, 144
fertilizer, 22 wool, 179 wheat, 68 carrot, in both. The farms are physically separate and
our agent does not react to the opponent. **100% of the $20,232 gap is realized price.**

Wheat is the one line that *improves* under contest (+$2,615), because their 927-unit
buying drives wheat's scarcity curve up (market price rises $25 → $54 over the season).

---

## 5. Sell timing under contest — the finding rule 9 predicted

Script: `docs/research/bench_sell_timing_contested.py`, same configuration.

Per-day realized prices for our wool:

| | day 22 | day 24 | day 25 | day 28 | day 29 | total |
|---|---|---|---|---|---|---|
| **uncontested** | 5 u @ $237 | 5 u @ $239 | 4 u @ $240 | 4 u @ $243 | 4 u @ $243 | **$5,287** |
| **contested** | — | — | 14 u @ $2 | 4 u @ $1 | 4 u @ $2 | **$40** |

**Our sheep line produces its first wool around day 22.** Wool's price in the contested
game: $200 on day 0, still $151 on day 15, $102 on day 18, $66 on day 19, **$18 on day 20,
$1 by day 23**. We arrive after the floor. A **99.2% revenue loss on an asset that cost
$1,000 and consumed 2 wheat/day for the whole season.**

The same shape, weaker, on melon: 60 units sold on day 10 at $241 (correct, and our best
single decision in the episode), then **27 units on day 25 at $4**.

**This is development rule 9's exact failure mode, one more time.** Priority 4 measured
sell timing and closed it at **"<$500/season, mirror"** (`docs/plans/priority-4/sell-timing.md`).
That measurement is not wrong — it is *scoped to an arm where nobody crashes anything*.
At a different contest scale the same lever is worth **$5,247 on wool alone**. Rule 9 says
a figure measured at one scale does not transfer to a decision at another; this is the
sixth recorded instance and the first one where the missing scale was *the opponent*, not
a quantity.

> **Do not read this as "Priority 4 was wrong and should be reopened as specified."**
> P4 tested *shifting the sell schedule*. What this measures is different and upstream: our
> sheep **produce too late to sell at all**. The lever is asset timing, not sell timing.

---

## 6. What breaks and what holds under contest

Ranking our revenue lines by how much of their value survives a strong opponent
(seed 7000; the field-wide check is §7):

| good | survives contest | evidence |
|---|---|---|
| **WHEAT** | **improves** (+64%) | opponent buying pushes scarcity price up |
| **MILK** | **83%** | $27,121 of $32,548; price held $181–214 all season while they sold 230 units |
| **STRAWBERRY** | **holds at 2.2× base** | they sold 274 units and the price *rose* to $263 |
| CARROT | 97% (but small) | $2,519 of $2,593 |
| FERTILIZER | 66% | $8,106 of $12,341 |
| MELON | 70% | $17,978 of $25,842 — but the *late* units collapse to $4 |
| **WOOL** | **0.8%** | $40 of $5,287 |

**Milk and strawberry are the contest-proof premium goods.** Both are absorbed by
*continuously consuming* shop instances, which is precisely the mechanic
`CLAUDE.md` warns has been misread five times as a one-shot cap. Wool and melon are
bounded prizes with a race attached — and we arrive late to both races.

---

## 7. The refreshed field data (79,264 seat-rows, 2026-08-19)

Re-derived from `episode_features.csv` joined to `agents.csv`'s `rating_after`.
Previously computed at 66,000 rows in `competitor-strategy-analysis.md`; the shape holds
and two things sharpen.

| metric | <700 | 700–1500 | 1500–2000 | 2000–3000 | ≥3000 |
|---|---:|---:|---:|---:|---:|
| n (seat-rows) | 7,107 | 10,011 | 19,941 | 42,080 | 125 |
| final money | $36,989 | $85,922 | $87,987 | $91,786 | $89,222 |
| peak crew | 7.4 | 11.8 | 13.7 | 13.7 | 14.0 |
| first land day | 6.5 | 7.1 | 6.5 | 6.6 | 7.0 |
| plants — wheat | 58.8 | 67.5 | 117.9 | 113.1 | 107.4 |
| plants — carrot | 24.9 | 11.9 | **0.5** | 0.6 | **0.0** |
| plants — strawberry | 16.4 | 28.5 | 39.2 | 39.5 | **41.7** |
| plants — melon | 29.3 | 24.6 | 21.3 | 22.0 | 23.8 |
| **price_melon_min** | $128.7 | $65.4 | **$12.0** | $12.9 | **$2.4** |
| price_wool_min | $181.4 | $139.3 | $66.7 | $72.6 | $75.5 |
| price_milk_min | $143.5 | $107.2 | $51.7 | $53.3 | $58.0 |
| price_strawberry_max | $291.6 | $260.6 | $214.5 | $217.0 | $219.6 |

**Four readings, in order of how much they should change our behaviour:**

1. **Melon is floored in every competent game.** `price_melon_min` is $12.0 above rating
   1500 and **$2.4** in the top band, against $128.7 in the bottom band. Our own contested
   trace shows melon at $1 from day 26. Melon revenue is a **race prize with a hard deadline
   around day 20**, not a season-long line. We already sell 60 units on day 10 — correct —
   and then hold 27 units into a floored market. That tail is worth nothing.
2. **Milk is contested harder in the real field than by `broker_bea`.** `price_milk_min`
   bottoms at $52–58 above rating 1500, where our contested trace held $181+. Our milk
   engine's 83% survival in §6 is therefore an **optimistic** figure — the true field is
   rougher on our single strongest line.
3. **Carrot is a rating marker, not merely a neutral choice.** 24.9 plantings at <700,
   **0.5 above 1500**. We plant 33.9. It earns us $2,519 — real, small, and shaped exactly
   like the bottom band's profile.
4. **The entire field defers land, including the bottom band** (first land day 6.5 at <700).
   We buy on day 0 and are an outlier of all 79,264 rows. **This does not reopen the land
   axis**: `docs/plans/priority-3/opening-sequence.md` §2.2 implemented blanket day-7
   deferral, measured it, and reverted it the same day because it introduced animal deaths
   (0→3 mirror, 0→12 `pass`) the baseline did not have; `LAND_TARGET_QUADRANTS` of both 1
   and 3 lose. What the reference ladder adds is the *reason* it works for them: they defer
   land **and** build their first pastures inside the starting quadrant, buying cows on
   day 0–1. Deferral is not a constant; it is a coupled opening. Recorded, not proposed.

---

## 8. What the field's own top competitors say — the ladder has stopped climbing

Two community notebooks, read in full.

**`raykkretzschmar/kaggriculture-findings-from-zero-to-top-meta`** — the diary of an agent
that reached **rank 9 (score 3085.4)** and then stalled. Its most useful passage is a
failure analysis, not a blueprint:

> *"C70 was not broken. … It finished every game and went **83-5** with a **+14,196 mean
> margin**. … That explains the rating plateau: Kaggle rating rewards wins, not surplus
> coins. C70 already crushed weaker agents, while its rigid route and largely fixed sell
> timing failed to convert the few close games that mattered."*

An agent with an $164k engine, winning 94% of its games by a $14k average margin, **could
not break 3000**. This is a direct, external confirmation of `CLAUDE.md`'s own opening
premise — *"the rating is Elo-like and indifferent to coin margin… reducing variance beats
chasing the leaderboard top"* — and it should temper the reading of §2's 3.1× gap. Closing
the bank gap is not the same problem as closing the rating gap.

The same notebook's cross-play conclusion is also directly usable:

> *"MELON, STRAWBERRY, MILK and WOOL may move ahead of competing market dumps; WHEAT and
> FERTILIZER retain safer timing because opponents can buy them."*

That is the same four-good split §6 measured independently, arrived at from replays rather
than from a ledger.

**`busyaprime/what-actually-wins-on-the-kaggriculture-ladder`** measures the ladder's own
trajectory across daily replay dumps:

> *"The daily median score rose steeply, and this notebook said the target keeps moving. It
> has since **peaked and turned down** … copying the current meta now buys much less than
> it did, and the archetype tables below are more useful for finding what the converged
> field is **NOT** doing than for imitating what it is."*

Combined with the `NOTICE`'s finding that **104 teams share one recorded field plan**, the
competitive picture is: a large, converged, cloned field, no longer improving, in which the
marginal edge has moved entirely into market execution.

---

## 9. Cross-checks

### 9.1 Our price model is correct

`price_curves.csv` restates the engine's `MARKET_PARAMS`. Every base price, anchor
throughput `T`, glut shape and glut target matches `agent/constants.py` exactly (WHEAT
25/400/log 0.20, MELON 250/300/sq 3.60, STRAWBERRY 120/100/linear 1.60, MILK 160/122/linear
1.60, WOOL 200/105/sq 3.20, …). Tiers 6–9 independently restate the same table in their
`_MP` dict, and it matches too. **No correction needed to `agent/market.py`.**

### 9.2 The dataset's *derived* columns make this project's own recurring error

`crop_economics.csv` publishes a `season_revenue_ceiling` column. For strawberry it reads
**$3,809**, computed from `units_until_price_floor = 62`. We measured `broker_bea` earning
**$71,509 from 274 strawberry units at an average of $261** in a live episode — **18.8×**
the published "ceiling".

This is exactly the substitution `CLAUDE.md`'s development rule 9 catalogues: a *standing
oversupply threshold* read as a *season absorption cap*. The same column says COW = $6,181
(measured: $45,546 of milk from 8 cows) and MELON = $26,485 (plausible). **Use
`price_curves.csv`; do not use `crop_economics.csv`'s derived columns.** Recording this
because it is the first time we have found the error in someone else's artifact rather than
our own, and because the number is sitting in a file a future session might cite.

### 9.3 An instrumentation hazard worth knowing about

The first money audit reported a **−$15,320/season** discrepancy for us and **$0** for the
opponent — a rule 6 halt condition, chased rather than logged. Cause: `agent/planner.py`
calls the real `interpreter()` on deep-copied state, so the engine's market functions run
many extra times per turn, *inside our own agent's decision*, on copies. A naive hook counts
those rollouts as real trades (it reported 195 MILK units where the true figure is 135). A
re-entrancy/depth guard does **not** fix it, because the rollout is a top-level engine call
from the agent, not a nested one. The fix — attribute a commit only when `_process_market`
was entered with the real `env` object — is documented in
`docs/research/bench_money_audit.py`'s header. Every number in §4 is from the corrected run,
with both players reconciling to `$0`.

---

## 10. What this changes

Ordered by (measured evidence × cheapness), not by size of prize. **Nothing here is a
recommendation to ship** — each is a candidate that still owes rule 7 two configurations.

### 10.1 Adopt the reference ladder as a permanent third measurement arm — *do this first*

This is the only item with no open question attached. `pass` and mirror self-play cannot
produce an opponent that floors wool by day 20 or melon by day 22; the ladder can, on
demand, deterministically, in ~6 s/episode. Every prior NO-GO in this project — strawberry
(W2f), sheep ratios (P5-2), sell timing (P4), the crew ceiling (C-1/C-2) — was decided
without ever observing a contested market. **Their verdicts are not thereby overturned, but
none of them was tested against the condition that actually decides our live games**
(we are 0W–12L against opponents ≥$65k on the real ladder).

> **Done, 2026-08-20 — see [`docs/plans/contested-market-benchmark.md`](../plans/contested-market-benchmark.md)
> W-0.** Same session. The ladder script is promoted to a standing arm with a named
> routine pair (`broker_bea` + `rancher_rita`); that plan's W-1 also root-caused the §7
> PASS-rate gap (91–100% "task-starved," clustered in the day's back half, zero silent
> no-ops) and surfaced one new, cost-*reducing* candidate (§4.1 there) — not yet measured.

Concretely: `broker_bea` (strongest standalone) + `rancher_rita` (nearest our level) as a
routine two-opponent arm; the full 10 as a pre-submission gate.

### 10.2 The sheep line is a measured dead asset under contest — quantify before touching

$1,000 of capital and 2 wheat/day of feed returning **$40**. But the honest scope is narrow:
this is one seed, one opponent, and P5-2 already swept sheep ratios to a NO-GO on two
substrates. The specific untested question is not "how many sheep" but **"do sheep placed
late produce anything sellable in a contested game"** — and the field data (§7:
`price_wool_min` $67–76 at top bands, not $1) says `broker_bea` is harsher on wool than the
real field is. **Measure across seeds and against both `broker_bea` and the live-field
distribution before concluding anything.**

### 10.3 The melon tail is worth ~$0 and we hold it to day 25

60 units on day 10 at $241 is correct play. 27 units on day 25 at $4 is not. §7 shows melon
floored ($12.0 min) in *every* game above rating 1500, so this generalizes beyond one
opponent. The candidate is a **melon-specific deadline** ("clear melon inventory by ~day
20"), which is materially different from — and much smaller than — P4's general sell-timing
sweep. Cheap to test; bounded upside (~$1–2k).

### 10.4 The crew ramp axis is not closed, contrary to the current record

`docs/plans/priority-3-reopened/crew-ceiling.md` closed the crew ceiling on C-1 (flat 12/14/16
from day 0 → cash crater, 112 plants lost) and C-2 (2–3 day spikes at target 14 → three
distinct failure modes). **The meta line's crew is cheaper than ours for six days and more
expensive after day 10** — 4→6→8→10→11→12, hitting 12 only once income exists, with HIRE
spread over 3–4 turns per day rather than hour 0 alone. Neither C-1 nor C-2 tested a shape
that *starts below* the baseline. C-1's cash crater is exactly what a front-loaded ask
causes and exactly what a ramp avoids. This does not invalidate C-1 or C-2 — it means the
axis they closed is narrower than the note in `CLAUDE.md` now implies, and the correction
belongs in that plan.

### 10.5 Strawberry — the prize is confirmed larger than we recorded, and the blocker is confirmed too

`simulation-results-strawberry-portfolio.md` records every allocation losing $8k–$24k
because same-day watering and the 10-slot market queue bind first. That measurement stands.
What is new is the size of what is on the other side of the blocker: **$71,509, 37% of a
top agent's gross, at $261/unit with the price still rising after 274 units sold.** It is
the single largest number in this document. `CLAUDE.md` already says *"the prize is real and
we cannot currently reach it — it needs Layer B throughput, not a Layer A constant."*
**That sentence is correct and this analysis raises its priority; it does not change its
verdict.** Do not re-add strawberry as a constant.

---

## 11. What this does NOT change, and one hard boundary

- **We do not copy the meta line.** Two independent reasons. (a) Licensing: the dataset's
  `NOTICE` states the MIT grant explicitly excludes the `_TRACE` field plan, which "is not
  the author's to license." (b) Strategy: `strategic_gap_analysis.md` §6 already rejects
  "copy the fixed meta verbatim", and §8's own evidence says the converged field has stopped
  climbing and the edge has left the blueprint. The trace is **analysis material and an
  opponent**, not source.
- **`CLAUDE.md`'s "do not build predictive opponent modelling" stands.** Tiers 6–9 contain a
  clone-detector and a front-run layer; we measured them and they are not what produces the
  $125k — the *field plan* is, and tiers 6–9 differ from each other by only a few thousand
  coins. Nothing here justifies reopening that architecture decision.
- **The retired numbered priority list stays retired.** Nothing in §10 is a resumption of
  Priorities 6/7; the items are newly derived from measurement taken today.
- **Bank gap ≠ rating gap.** §8's plateau evidence (83–5, +$14,196 mean margin, still below
  3000) is the strongest external support this project has ever had for its own founding
  premise. A candidate that raises mean bank but widens variance may not move rating at all.

---

## 12. Reproduction

```bash
# Data (~15 MB, gitignored under data/)
kaggle datasets download -d raykkretzschmar/kaggriculture-reference-agents \
    -p data/external/reference-agents --unzip
for f in episode_features.csv agents.csv teams.csv features.py; do
  kaggle datasets download -d georgymamarin/kaggriculture-episodes -f "$f" \
      -p data/external/episodes --unzip
done
kaggle kernels pull raykkretzschmar/kaggriculture-findings-from-zero-to-top-meta \
    -p data/external/notebooks/rayk_zero_to_top -m

# Measurements (all in this document)
uv run python docs/research/bench_reference_ladder.py 24        # §2  ~15 min
uv run python docs/research/bench_meta_trace_profile.py         # §3  instant
uv run python docs/research/bench_money_audit.py                # §4  ~25 s
uv run python docs/research/bench_sell_timing_contested.py      # §5  ~25 s
```

| claim | source |
|---|---|
| Ladder record, 4 seeds × 2 seats | `docs/research/bench_reference_ladder.py` |
| Exact ledgers, `resid=$0` both players | `docs/research/bench_money_audit.py` |
| Per-day realized premium prices | `docs/research/bench_sell_timing_contested.py` |
| Meta blueprint (seeds, crew ramp, land days) | `docs/research/bench_meta_trace_profile.py` |
| Rating-band table | `data/external/episodes/{episode_features,agents}.csv` |
| Plateau and four-good split quotes | `data/external/notebooks/rayk_zero_to_top/` |
| Convergence / ladder-turn quote | `busyaprime/what-actually-wins-on-the-kaggriculture-ladder` |

---

## 13. Honest scope

- §4, §5 and §6 are **single-seed** (7000), single-opponent measurements. They are exact
  (reconciled ledgers, not estimates) but they are **not** rule-7 compliant evidence for a
  merge. §2 and §7 are the multi-seed / population-scale results.
- `broker_bea` is **one** opponent shape. §7 shows it is harsher than the real field on wool
  and *gentler* on milk. Do not treat it as the field.
- The reference dataset was produced under engine **1.32.7**; our measurements are under the
  confirmed-live **1.32.6**. Claims reproduce within seed noise (§2), but any figure quoted
  from the dataset itself carries the version difference.
- §8's quotes are one competitor's read of the ladder, not an independent measurement by
  this project. They are cited as testimony, and they happen to agree with §6's ledger.
- **No agent code, constant, or test was changed by this analysis.** `pytest` is green at
  330 passed on the working tree it was measured against.
