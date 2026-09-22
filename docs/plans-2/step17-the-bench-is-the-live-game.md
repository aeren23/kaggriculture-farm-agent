# Step 17 — The bench is finally the live game. Win the band we are in; be honest about the band we are not.

**Written 2026-09-23.** 7.9 days to the 2026-09-30 23:59 UTC code deadline.
**Final ranking:** a Bradley-Terry fit over the ~2 weeks of games played *after* the deadline by
each team's last two submissions (`docs/game/kaggriculture-competition-mechanics-faq.md`). The
live rating we see today is not the prize; the true strength of the two files we leave active is.

> **2026-09-23 status:** the agent-development plan is now `step18-own-agent-strategy.md` (our own
> agent v2). This document remains the reference for the measurement infrastructure and the ranking
> of public packages, which are opponents and analysis material from here on.

Supersedes `step16` as the working plan. step16's P1 ("build an instrument that reproduces live")
is **done** (§3). Its P3 window finding stands; its P4 counter is folded into §5 Track A.

---

## 0. Position (2026-09-22 20:21 leaderboard)

| submission | build | displayed | episodes | trajectory |
|---|---|---:|---:|---|
| 56439183 | tetsu_new (tetsutani, 09-21) | **2462.9**, rank 794 / 9,860 | 179 | placed 2664 by ep 40, **decaying**: last 60 = 13W-43L-4T at opp ~2500 |
| 56439174 | v54 (ahmedberatozer) | 2217.1 | 182 | flat 2200-2240 |

Top-10 cutoff **2956.5** (#1 DSM 3117.1). Gap ~494 displayed points.
Rating mechanics measured on our own converged episodes: **±4.5 per game**, Elo-like fit K≈9.2,
S≈300-400.

---

## 1. Our band is a near-mirror world, and a few hundred dollars decides it

**Evidence.** tetsu_new against opponents rated ≥2200 (n=160) wins **40.9%**; 58 of its last 60
games were decided by less than $1,500 on ~$97k banks, and three were exact ties. Exact ledgers
(`tools/replay/resim_ledger.py`, re-simulation verified to the dollar on every step) of 73 games
vs ≥2300: in **9 of 42 losses and 12 of 27 wins the two farms took identical unit actions for all
719 turns** — the game was decided by market orders alone.

**Sensitivity (the number that sets the whole plan).** Adding a constant relative edge to every
one of those 160 margins:

| systematic edge per game | +$0 | +$50 | +$100 | +$200 | +$300 | +$500 | +$1,000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| win rate vs ≥2200 | 40.9% | 51.9% | 56.2% | 65.6% | 70.6% | 79.4% | 90.0% |

**Where our losses come from** (42 losses vs ≥2300, per-product volume/price split): volumes are
equal to within a unit; the gap is **price on the steep-curve goods** — strawberry −$112/game,
wool −$95, milk −$23 — i.e. *when* each side sold. In identical-farm losses the opponent variant
issued more MILK/WOOL/STRAWBERRY sells (47/39/27 opponent-only order turns against our 26/12/16).

**The field already races on this axis.** The chassis ships `v9 RACE`: it infers the rival's
executed sales exactly from public data and pulls forward planned tape sales within an adaptive
horizon (default 40, max 48, margin 12). Its authors' own note: *"mirrors are the ladder's real
opponent, and the premium books are first-come races, so reserve depth is the whole decision."*
The band is an arms race of sale-timing parameters between near-identical packages.

---

## 2. The top band is a different world

**09-21 official top-band data** (`kaggle/kaggriculture-episodes-2026-09-21`: 638 episodes, both
seats ≥2926, 26 teams):

* **DSM 131-4 (97%)**. The `[BUY_ANIMAL COW 1, BUY_PRODUCT WHEAT 5]` opening is shared by DSM,
  Vadim Vasilenko (#2), Unknown Mother-Goose, QQ, Orbital Terraformer — a private lineage; no
  public notebook we could find opens this way.
* Public-lineage agents appear only as **mtmr_s1 (LB #6) and 吃白饭的大肥鱼 (LB #9): 11-23 and 1-7
  inside that band** — displayed top-10 at a placement peak, not strong enough to stay.
* **The top agents are adaptive.** Their own action streams diverge between their games within
  3 turns (Majkel1337, SpaTaro) to 22-26 turns (DSM, Orbital, Mother-Goose); the public lineage
  diverges at ~152 (route selection by shop draw). Replaying a top agent's recording against a
  different opponent collapses it (bank −$6k to −$26k, harvest halves while purchases stay equal):
  they are closed-loop and cash-tight, which is also why **no offline bench of the top band is
  possible** from replays.
* **What they do differently** (archive 09-17/19, top seat minus neighbour, 114 episodes; and
  09-21 profiles): tomato 5-18 plantings (our lineage: 0; tomato trades at $150-300 in our band),
  second land on day 8-9 (ours: 11), 7-9 cows, more eggs; they are **behind at turn 400 and ahead
  at the end** (heavier early investment), and win 74% of games against their neighbours at a
  +$2.8k median.
* **Most of the price gap between bands is the matchup, not the agent.** mtmr_s1 — our lineage —
  realises strawberry $142 / milk $101 / wool $111 inside the top band, against our $106 / $72 /
  $96 inside ours: near-mirror opponents grow the same goods in the same quantities and glut them.

---

## 3. The instrument: a bench that *is* the live game

`tools/bench/seat_replay.py` puts a candidate into our seat of a **real recorded episode**, with the
opponent replaying its recorded actions, the same seed and the **town pinned** to the recorded
shop list (the engine's shop RNG is advanced once per empty tile on both farms, so an un-pinned
counterfactual draws a different town).

* **Validation: tetsu_new reproduces 103 of its 103 live games against ≥2200 exactly** (0 action
  differences, identical banks). The fast mode (interpreter-direct, ~6 s/episode) reproduces the
  same games exactly.
* **Validity check on every episode:** the replayed opponent's re-simulated harvest must stay
  ≥98% of the real one (it did in 158/158 for every candidate so far).
* **Limit:** the replayed opponent cannot react. It is exact for changes that do not provoke a
  reaction and optimistic for ones that do (the rival's RACE layer adapts to our sale lead), so
  every sale-timing result is re-checked on `tools/bench/duel_fast.py` — closed-loop duels between
  live agent files, verified identical to `env.run` on deterministic agents.

---

## 4. Results (2026-09-23)

### 4.1 Live bench — 157 real games vs ≥2200 opponents, candidate in our seat

| candidate | win% | L→W | W→L | margin median | note |
|---|---:|---:|---:|---:|---|
| **dmitriigluzdov/more-wheat-smarter-sales (09-22)** | **75.2%** | 62 | 1 | +$500 | entry `rescue_agent`; tomato revenue gate (shiiin9 T-B) |
| dmitrii + RACE 48/56 | 75.8% | 1* | 0* | +$499 | *vs dmitrii — plateau, no change |
| dmitrii + RACE 40/48 | 71.3% | 0* | 6* | +$413 | shallower is worse |
| dmitrii + eager | 72.6% | 22* | 26* | +$433 | NO-GO (closed loop: −25pp) |
| ahmedberatozer v57 (09-22) | 70.7% | – | – | +$204 | 8 L→W / 15 W→L vs dmitrii |
| dmitrii herd-safe build (09-22, entry `opening_liquidity_agent`) | 68.4% | 3* | 14* | +$294 | beats more-wheat 12-4 head to head at a +$6 median, loses to it on our real pool and vs nathan/v57 — dmitrii himself kept the rescue build |
| nathanjacob/pipe18 (09-21) | 61.8% | 37 | 0 | +$100 | v56 lineage |
| ahmedberatozer v56 (09-21) | 59.5% | – | – | +$79 | closed loop 43.8% |
| ahmedberatozer v55 (09-21) | 42.2% | – | – | −$47 | barely above tetsu_new |
| lynnsakurai/farmer-john (09-22) | 59.6% | 35 | 0 | +$84 | ≡ nathan in these games |
| shiiin9/order-book (09-21) | 56.7% | – | – | +$73 | dmitrii's direct base |
| tetsu_new + eager | 52.9% | 45 | 19 | +$65 | NO-GO (closed loop: 10.0%) |
| **tetsu_new (live control)** | **38.5%** | – | – | −$85 | reproduces 103/103 of its live games exactly |
| tetsu_new + seedcap | 31.2% | 12 | 20 | −$250 | NO-GO: unplanted seed is a buffer against the engine's atomic PLANT rule |
| v54 (inner layer) / flexonafft | 27.2% | 0 | 19 | −$119 | identical behaviour |
| tetsu_old / master-engine-v4 | 21.2% | 1 | 26 | −$156 | identical behaviour |
| hanif / lynn-v2 / tschinkel-2945 | 8-11% | – | – | −$1,340+ | older lineage, far behind |
| tetsu_new + seedcap from day 24 | 6.3% | 0 | 47 | −$1,453 | confirms the atomic-PLANT mechanism |

L→W / W→L are against tetsu_new unless starred.

### 4.2 Closed-loop duels — both seats, 8 seeds, live agents that react

| candidate | vs dmitrii | vs nathan | vs lynn | vs tetsu_new | vs v54 | overall |
|---|---|---|---|---|---|---:|
| **dmitrii** | 0-0-16 | 12-4 | 12-4 | 16-0 | 16-0 | **80.0%** |
| v57 (panel: dmitrii, nathan, shiiin9, v57, tetsu_new) | 6-10 | 16-0 | – | 16-0 | – | 70.0% |
| dmitrii herd-safe (v57 panel) | 12-4 | 10-6 | – | 16-0 | – | 77.5% (8-8 vs v57) |
| ahmedberatozer v56 (v57 panel) | 4-12 | 0-6-10 | – | 16-0 | – | 43.8% (0-16 vs v57) |
| nathan | 4-12 | 0-0-16 | 6-0-10 | 16-0 | 16-0 | 68.8% |
| dmitrii + eager | 4-12 | 10-6 | 10-6 | 10-6 | 10-6 | 55.0% |
| shiiin9 (v57 panel) | 2-14 | 6-10 | – | 14-2 | – | 45.0% |
| tetsu_new | 0-16 | 0-16 | 0-16 | 0-0-16 | 10-6 | 22.5% |
| tetsu_new + eager | 0-16 | 2-14 | 2-14 | 2-14 | 2-14 | 10.0% |

**The two instruments agree on bases and disagree on timing layers.** Base ordering is identical
on both. The eager layer reads +14pp on the replay bench and −12.5pp in closed loop on tetsu_new
(and −25pp on dmitrii): a recorded rival cannot answer an earlier sale, a live RACE layer does.
**Rule from here on: a sale-timing change is decided by `duel_fast`, never by the replay bench.**

> **A harness defect found and fixed during this run.** Kaggle executes a submission file and runs
> its *last callable*. The benches loaded `module.agent`, which is right for tetsu_new (validated)
> but wrong for **v54 (entry `final_price_guard`) and dmitrii (entry `rescue_agent`)** — both were
> measured without their outermost layers. All loaders now call
> `kaggle_environments.agent.get_last_callable`. The same rule would have shipped a broken file:
> a layer that re-defines a helper *after* the entry point makes the helper the agent. Every
> layer now wraps the real entry point under a new unique name.

### 4.3 Where dmitrii still loses (40 of 157)

Median −$450 against opponents rated ~2485. Three lines: **wheat trading** (−$4,850 revenue /
+$4,003 cost → ~−$850 net: some opponents are not our lineage at all and grow and sell far more
wheat), **tomato** (−$783 when the opponent also runs a tomato program), and **strawberry/wool
price** (our strawberry realises $84 in these losses against $122 in wins — glut). The first two
are route-level differences no market layer can fix; the third is the RACE arms race, where the
plateau (44-48) is already reached.

---

## 5. What this means for the top-10 target — stated plainly

* **Top-10 needs roughly 50% against DSM-class adaptive agents.** Our lineage — at its best inside
  the top band — goes 11-23 (mtmr_s1). Nothing in the public field, and nothing we can build and
  validate in 7 days, closes that gap; an adaptive planner at that level is weeks of work, and the
  top band cannot even be benched offline (§2).
* **What is reachable is the top of the public-lineage world.** Each +$100 of systematic edge is
  worth ~+15 points of win rate against our band (§1); 65-70% there corresponds to a rating around
  2700-2800 (rank ~100-250). That is the realistic ceiling for this deadline.
* **Estimated odds:** top-10 **≤2%**; top-100 ~20-30% if a validated +$250-300 edge survives the
  closed-loop check and the live A/B; top-300 likely if it survives only partially.

The target stays top-10 in the sense that every decision below maximises our final Bradley-Terry
strength; it does not pretend a path exists that the measurements do not show.

---

## 6. Plan, 2026-09-23 → 2026-09-30

### Track A — best base + validated market layers (the core)

1. **Base selection on the live bench** (running): tetsu_new, v54, dmitrii (fixed), and every new
   public package of the week. A base is only compared on the same real games.
2. **Layer screen on the live bench**, market-only, additive, entry-point-safe
   (`tools/candidates/market_layers.py`): eager steep-curve selling, the RACE horizon sweep
   (24…56), per-item variants, the V219 tomato gate (≥2 / ≥1 shops).
3. **Closed-loop confirmation** (`duel_fast.py`) against a panel of the current public packages,
   both seats, ≥8 seeds each. **Gate:** a candidate ships only if it (a) beats the base on the live
   bench by ≥5 net flipped games, (b) does not lose to the base head-to-head in closed loop, and
   (c) does not drop more than 5 points of win rate against any panel package.
4. **Held-out discipline:** any parameter chosen by sweeping is re-measured on episodes it was not
   chosen on (new live replays arrive daily — the next day's games are the natural hold-out).

### Track B — live A/B, one change per submission

* The two active slots are a **control/candidate pair** (step16 §7). **Today (09-23): replace
  v54 (2217) with `build/dmitrii_0922_submission.py`** (sha256 `7ac1a254…`, presubmit 6/6 PASS),
  keep tetsu_new as the concurrent control for ~24 h. The bench predicts +37pp against our band
  and 16-0 head to head; the live pair measures how much of that transfers — the calibration
  every later decision needs. Tomorrow the control slot goes to the next candidate.
* Read at ≥40 episodes, on **common opponents and matched bands only** (cross-time comparison is
  void). Refresh the live bench with the new replays every day — every live game we play becomes a
  bench episode the next morning.

### Track C — daily field scan (15 min/day)

* Pull every public notebook published or republished that day, build it, put it on the live
  bench. The 09-22 dmitrii package appeared overnight and was the best base we measured; the field
  moves daily and the final evaluation freezes whatever is public on 09-30.

### Track D — the production gap (only if it can be done without violating rule 10)

* The top band's structural edge (tomato, earlier land) cannot be hand-edited into a recorded
  route. Two legitimate routes: the chassis's **own** tomato program (V219, gate currently ≥3
  tomato shops — being measured at ≥2/≥1), or a public package that already carries it.

### Final submission policy (09-29 / 09-30)

* Leave active the **two strongest *different* candidates** by live-bench + duel evidence — two
  independent draws at the final Bradley-Terry, not two copies. Submit by 09-30 12:00 UTC so both
  pass validation with margin.

---

## 7. Falsifiers

* **The eager edge is an artefact of opponents that cannot react.** Test: `duel_fast` against live
  RACE-bearing packages. If the closed-loop gain is ≤ half the replay gain, the replay bench is
  optimistic for timing changes and every timing result must be discounted accordingly.
* **The live A/B disagrees with the bench in sign.** Then the bench's opponent pool (09-21/22
  replays) no longer represents who we meet; refresh it before the next decision.
* **dmitrii's edge disappears once its real entry point is measured.** Then base selection stays
  tetsu_new and Track A layers go on it.

---

## 8. Corrections and standing rules from this session

* **CLAUDE.md "watering adds no yield to one-time crops" was wrong** (engine test: wheat 2/4
  units at age 2/4, carrot 3, melon 6; fertilizer doubles the per-watering bonus). Corrected in
  place.
* **A submission's agent is its last callable** — benches must load files with
  `get_last_callable`, and layers must never leave a helper defined after the entry point.
* **`TaskStop` on a background bash loop left the loop running** (twice); two bench instances then
  overwrote each other's files. After stopping, list processes and kill the tree.
* **v54 is not deterministic** (it reproduces only 38 of 55 of its own live games); tetsu_new is
  (103/103). A nondeterministic base cannot be A/B'd exactly on the replay bench.
* **Open-loop replay of an adaptive agent is invalid** — measured, not assumed (§2).

---

## 9. Next candidates for our own edge (ranked by what the measurements leave open)

The market-timing axis is saturated inside the lineage (RACE plateau, eager refuted in closed
loop) and the efficiency axis has been taken by v56/v57 (seed cap by remaining planting,
fertilizer skip). What remains, in order of expected value per day of work:

1. **Base currency.** The lineage ships a better package every day (v53→v57 in three days, and
   dmitrii's 09-22 build beat all of them). Re-rank every new release on both benches each
   morning; this alone was worth +37pp today.
2. **Route-level production the lineage lacks** — earlier second quadrant (top band: day 8-9,
   ours 11) and tomato when it pays. Only via the chassis's own programs or a package that already
   carries them (rule 10); dmitrii's tomato revenue gate is the model of doing it right.
3. **A counter to our actual opponent mix.** `identify_opponents.py` names the package behind
   each opponent in our replays; if the final field concentrates on one or two packages, a
   closed-loop duel against exactly those is the right objective for any tuning.
