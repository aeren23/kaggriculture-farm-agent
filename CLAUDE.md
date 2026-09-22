# CLAUDE.md — kaggriculture-farm-agent

This file is read by Claude Code at the start of every session. It is the project's
command center. Detailed references live under `docs/`.

---

## Project Goal

Build an autonomous farming/trading agent for the Kaggle "Kaggriculture" competition.

**Target: consistent top-10 finish, optimized for reliable win rate — not maximum score.**
The rating is Elo-like and indifferent to coin margin, and all top-10 places pay equally,
so reducing variance beats chasing the leaderboard top.

> **Full detail — deadline, prize structure, scoring mechanics, submission rules, and
> runtime hardware limits — lives in `docs/spec.md`. That file is the single source of
> truth; this section is only a pointer.** Do not duplicate those facts here.

---

## Project Structure

```
kaggriculture-farm-agent/
├── CLAUDE.md                  # this file — read every session (lives at the ROOT)
├── main.py                    # this project's OWN agent — entry point
├── agent_route/               # ADOPTED public agent, hardened (see its README)
│   ├── main.py                # self-contained; imports nothing from agent/
│   └── README.md              # provenance, SHA-256, rules basis, what we changed
├── agent/
│   ├── __init__.py
│   ├── constants.py           # all magic numbers live here — never inline
│   ├── state.py                # parses raw obs into a clean internal state
│   ├── market.py               # price/market math
│   └── heuristic.py            # decision logic
├── tests/
│   └── test_local.py          # local test loop via env.run()
├── replays/                    # generated HTML replays + JSON run logs (gitignored)
├── requirements.txt
└── docs/
    ├── spec.md                 # ← SINGLE SOURCE OF TRUTH: goals, scoring, hardware
    ├── state.md                # current status — OVERWRITTEN each update
    ├── project_plan.md         # phased build sequence — UPDATED IN PLACE (check boxes)
    ├── project_log.md          # chronological history — APPEND-ONLY, never overwrite
    ├── rules/                   # global reusable standards (not project-specific)
    │   ├── coding-standards.md
    │   └── logging-standards.md
    ├── game/                   # game mechanics reference — do not edit, only extend
    │   ├── kaggriculture-how-to-play.md      # has a Changelog of engine-verified fixes
    │   ├── kaggriculture-getting-started.md
    │   ├── kaggriculture-quick-start-agent.md
    │   └── kaggriculture-competition-mechanics-faq.md
    ├── research/                # research outputs (strategy, algorithm choice)
    │   ├── strategy-analysis.md              # first pass — superseded where conflicting
    │   └── strategy-analysis-critique.md     # ← authoritative strategy decision
    └── architecture/            # design decisions
        ├── agent-design.md      # ← THE IMPLEMENTATION DOCUMENT — read before coding
        └── observability.md     # not yet written
```

> **Status:** the `agent/` module list above is superseded by
> `docs/architecture/agent-design.md` §2.6 — there is no `heuristic.py`; the decision
> logic is split into `portfolio.py` (Layer A) / `routing.py` (Layer B) / `actions.py` /
> `planner.py` (Layer C, still a stub) / `telemetry.py`. As of Phase 4 everything above
> exists except `planner.py`'s body and `docs/architecture/observability.md`; see
> `docs/state.md` for current status.
>
> **`CLAUDE.md` lives at the repository root**, which is where Claude Code reads it from
> automatically. It was moved there from `docs/` during Phase 4 housekeeping; anything
> still citing `docs/CLAUDE.md` is stale, except the append-only entries in
> `docs/project_log.md`, which correctly record where the file was at the time.

---

## Game Mechanics — Critical Summary

> Full reference: `docs/game/kaggriculture-how-to-play.md`. Read it before writing any
> decision logic that touches a mechanic you're unsure about — don't guess.
>
> **When the doc and the engine disagree, the engine wins.** Ground truth is the
> installed reference engine at
> `kaggle_environments/envs/kaggriculture/kaggriculture.py` (1,063 lines — readable in
> one pass). Several summary-table claims were found wrong against it; see the
> changelog at the bottom of `kaggriculture-how-to-play.md`.

**Core numbers:**
- 720 turns = 24 turns/day × 30 days
- Starting money: $3,000
- Starting land: one 5×5 quadrant (25 tiles); expansion costs $1k / $2k / $4k

**The two players farm physically separate boards.** `interpreter()` only ever applies
player `i`'s actions to `farms[i]`; no action in the engine can read or mutate the
opponent's tiles, units, shed, or money. The **only** shared mutable state is the market
(a 9-item inventory/price vector) and the town. You cannot block, attack, or deny the
opponent anything except **market headroom**. This is not an adversarial game — it is
single-agent planning against an exogenous price process. It is the single most important
structural fact about the game and it drives the architecture choice below.

**Inventory flow — the #1 source of agent bugs. Verify against this table before
writing any action logic:**

| Action | Reads from | Writes to |
|---|---|---|
| `BUY_SEED` | money | `private["seeds"]` — separate slot, `PLANT` consumes directly |
| `BUY_PRODUCT` / `BUY_ANIMAL` | money | **shed** (not inventory) |
| `HARVEST` | plant/animal tile | **farmer/hand inventory** (not shed) |
| `PICKUP <item> [n]` | shed | inventory |
| `DROP` | inventory | shed |
| `SELL <item> <n>` | **shed only** — inventory is irrelevant | money |
| `FEED` | **inventory only** — shed wheat does NOT count, `PICKUP` first | consumes 1 WHEAT |
| End-of-day auto-transfer | inventory | shed (overflow past `shedCapacity` discarded) |

**Two flow facts the table alone doesn't convey:**
- **Same-turn `HARVEST` → `DROP`/`PLACE` → `SELL` works.** Unit actions all resolve
  before the market queue within a single turn, so you do **not** need to wait for the
  end-of-day inventory→shed transfer to sell today's harvest. There is no forced daily
  batching cadence.
- **`shedCapacity` (100) is a cap on the TOTAL across all items**, not per-item. When
  full, `BUY_PRODUCT` and `BUY_ANIMAL` **fail outright** and the end-of-day drop
  **silently discards** the overflow. A mature farm jams this easily — sell continuously.

**Death rules:**
- Plant: `consecutive_unwatered` starts at **1** on the planting day itself. Skip
  watering on planting day → `WEED` at the very start of the next day. No recovery.
- Animal: `consecutive_unfed >= 2` → animal escapes, unrecoverable. Placement day
  does **not** count against you (`consecutive_unfed` starts at 0) — more forgiving
  than plants.

**Market:**
- Market is **shared** between both players — opponent's sells move your prices too.
- Market inventory **persists across days**, so gluts are cumulative for the whole
  season, across both players. Only town consumption drains it back.
- Absorption capacity varies by **orders of magnitude** — "premium vs. staple" is the
  wrong mental model. Measured units of net oversupply to reach the $1 floor:

| Product | Shop demand/day (all 8 shops) | Units of **standing** oversupply to hit $1 floor |
|---|---|---|
| Wheat | 30 | **un-crashable** (>20M) |
| Egg | 12 | **un-crashable** (>20M) |
| Carrot | 18 | 842 |
| Tomato | 12 | 529 |
| Melon | **0 — no shop demands melon** | 158 |
| Milk | 18 | 76 |
| Strawberry | 24 | 62 |
| Wool | 12 | 59 |

> **Read the right-hand column as a *standing oversupply* threshold, never as a season
> cap.** Shops consume **continuously** (`_town_consume` subtracts from inventory every
> `townShopSellInterval`), so the drain keeps pulling inventory back down and season
> absorption is far larger than the threshold. **Misreading this column has now caused
> four wrong conclusions** — milk (76 read as a cap; real absorption ~520), wool (59 vs
> 142–394), strawberry (62 vs ~720), and it is rule 9's recurring shape. Strawberry's
> $272 realized price against a 62-unit "cap" is the clearest demonstration.
>
> **Engine version: 1.32.7 — CONFIRMED LIVE, INSTALLED LOCALLY (2026-08-22).**
> `pyproject.toml` pins `kaggle-environments==1.32.7`. Confirmed live from replay
> `module_version` fields (83/83 episodes of submission `55680246`,
> `docs/replay-analyze-55680246/findings.md` §0.1). Migrated 2026-08-22 from the
> previously-pinned 1.32.6 — see
> `docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md` for the full diff,
> what changed in `agent/`, and two real routing defects the migration exposed (both
> fixed, neither a migration bug — see that doc §3).
>
> **1.32.6 → 1.32.7: market-pricing model only, 40 lines, no game-mechanic change.** A
> new `hinge` scarcity curve (`HINGE_GAIN = 8.0`) replaces CARROT's `log` and
> TOMATO/EGG's `linear` below-I0 shape; CARROT's `below_target` also rose 0.20 → 1.00
> (×5). Validated against 132 live-replay observations: model error **0.24–0.26** under
> the corrected model vs **2.36–6.85** under the stale one. **Selling into a hinge
> collapses it fast — the deep-scarcity spot price ($900/unit for TOMATO at 600 units
> below I0) does not transfer to a volume decision** (rule 9): 300 TOMATO units from the
> observed live deficit realize $22,101 total (avg $74/unit), not 300 × $900. Full
> table: the migration doc §1; the volume-decision correction:
> `docs/plans/step4-beat-the-field.md` §4.
>
> **Prior migration (1.32.4 → 1.32.6, superseded but kept for history):** shop unlock
> with replacement (`MAX_SHOP_INSTANCES = 8`); `TOWN_CENTER_DEMAND_SCHEDULE` deleted
> (flat 1/interval); `townCenterSellInterval` default 12 → 24 (unchanged again in
> 1.32.7); `PLACE` resolves before `LOCKED` guard. See
> `docs/architecture/engine-version-migration-1.32.4-to-1.32.6.md`.
>
> **Melon absorption is ~30 units/season, not ~70.** §1.7's 15-tile position overshoots.
> Strawberry demand range is **2–6 shop instances (mean ~4.5)**, not a fixed 4.

- **Wheat and egg use `above_func: log` with `above_target: 0.20`** — their glut curves
  are effectively flat (egg still ~$38 after 800 units sold). They are the only products
  that scale indefinitely.
- **Melon appears in no shop's demand list.** Its only sink is the town center, which
  makes it the **only** product exposed to `townCenterSellInterval` — and the live
  competition runs that at **24**, not the package default of 12 that local simulation
  uses unless you set it (`agent-design.md` §6.8). Live absorption is therefore
  **1/day → 2 after day 10 → 4 after day 20, ~70 units all season** — half the ~140 this
  project assumed until 2026-08-11. It is a bounded prize, not a renewable one, and a
  smaller one than it looked. **Any melon measurement must state the interval it ran
  under** (rule 7).

**Yield caps — `max_yield` means three different things. Do not read it as one rule:**
- **One-time crops** (wheat/carrot/melon): watering **inside the yield window adds yield**,
  capped at `max_yield` — the original reading below was right and its 08-29 "correction"
  was wrong.
  > **⚠ RE-CORRECTED 2026-09-23 by a direct engine test.** The 08-29 note below read only
  > `_new_plant` and `_daily_refresh_plants` and missed the `WATER` branch of
  > `_apply_unit_action`, which does `yield_units += (2 if fertilized else 1)` when
  > `ceil(max_yield_day/2) <= age <= max_yield_day`, capped at `max_yield`. Measured on the
  > engine (watered daily): wheat harvested at age 2 → **2** units, at age 4 → **4**; carrot
  > at age 3 → **3**; melon at age 10/12 → **6**. Fertilizer doubles the per-watering bonus
  > (wheat can reach its cap of 6). So **harvest timing and fertilizer are yield levers** for
  > one-time crops. The 08-29 measurement that an *extra* watering was worth $0 can still be
  > right — `watered_today` allows one watering per day and crops are watered daily for
  > survival anyway — but its stated mechanism is not.
  >
  > **⚠ CORRECTED 2026-08-29 against the engine, which wins over this doc.** This line
  > previously read *"cap on `yield_units` accumulated via watering"*. It is not:
  > `_new_plant` sets `yield_units = 1` for every non-ongoing crop, and
  > `_daily_refresh_plants` returns at `if not cd["ongoing"]: continue` — **before any
  > yield code** — so nothing ever increments it. For wheat/carrot/melon, watering's only
  > effect is survival (`consecutive_unwatered >= 2` → `WEED`); `max_yield` is used solely
  > to derive `max_lifespan_step`. The error mattered: it made "an idle hand waters a
  > one-time crop" look like a yield lever worth ~$17k, and it was measured to be worth
  > exactly $0 (`docs/analyzes/loss-anatomy-2026-08-28.md` §7).
- **Ongoing crops** (tomato/strawberry): a **lifetime cap on total scheduled
  productions** — *not* a rate. Verified by simulation: tomato yields **4 units total**
  (not 4/day) and strawberry **4 units total** (not 2/day) — **8 if fertilized**, since
  each production adds `2 if fertilized else 1`. Strawberry ties up a tile ~17 days.
  > **⚠ The "~$480, both are traps" framing that stood here until 2026-08-15 was wrong,
  > and it was rule 9's error again — the fifth instance.** $480 is 4 units × strawberry's
  > **$120 base**. Strawberry does not trade at base: measured across 39 live episodes it
  > ends at **$272 (2.26× base), ~350 units below `I0`, scarce in 39/39** — the most
  > under-supplied good in the game and the only one whose price *rises monotonically all
  > season*. The mechanism is 4-shop **continuous** absorption (below), not a one-shot
  > 62-unit cap. **Every agent rated ≥1500 plants ~42 strawberry tiles; we plant 0.**
  >
  > **But do not "fix" this by adding strawberry to `_crop_targets` — that was measured
  > and it loses.** Every allocation (5/8/15/25/40, additive or displacing melon, with or
  > without carrot) lost in **both** arms at 8 seeds, −$8,158 to −$24,204, with 32–240
  > plants lost. Two shipping-code gates bite: newly planted tiles must be watered the
  > **same day** (rule 3) and the crew is already 96.4% utilised in the hours-0–9 planting
  > window; and a fourth `BUY_SEED` order truncates the Phase 4c wheat top-up out of the
  > 10-slot market queue, collapsing the herd 10.0 → 7.6. **The prize is real and we
  > cannot currently reach it** — it needs Layer B throughput, not a Layer A constant.
  > Full evidence: `docs/research/simulation-results-strawberry-portfolio.md`.
- **Animals**: this is `max_held` (concurrent-holding cap), **not** a lifetime cap.
  Animals produce **indefinitely** while fed. `CARE` roughly doubles-to-quadruples
  output — measured over 30 days: goose 27 → **56**, cow 12 → **39**, sheep 9 → **38**.

**Crop portfolio — start here, don't re-derive it:**
- **Cows/milk are the core engine, not geese.** Corrected 2026-08-11/12
  (`docs/architecture/agent-design.md` §1.6, §1.6's superseded-row note): geese's
  un-crashable *price curve* is true and irrelevant — egg's $50 base is the lowest of
  any animal product, and milk's "76-unit floor" is a standing-oversupply threshold that
  never binds at any herd size the feed gate allows (milk's season absorption is ~520
  units, 7.4× melon's). Measured under mirror self-play: +$21,759/+82%, 8/8 seeds. **Ask
  0 geese, ~16 cows** — the two must be paired, since a nonzero goose target crowds cows
  out of the feed gate's per-turn allowance. Full evidence:
  `docs/research/simulation-results-cow-portfolio.md`.
- **Melon is a bounded prize worth racing for.** First ~100 units ≈ **$21.7k**; units
  200–400 add only ~$200 total. Take a position (~10–20 tiles), not an all-in bet, and
  sell early.
- **Wool:** the "1–2 sheep opportunistically, first ~50 units ≈ $7.7k, then nothing" position
  that stood here until 2026-09-12 was wrong by roughly 5x, and it is rule 9's shape again — a
  one-scale figure carried as a design rule. **Measured from live replays with an exact money
  ledger** (`tools/replay/money_ledger.py`, partition residual $0): when the town opens a
  YARN_STORE, wool is a **$40k–66k** line. In live episode 107939475 butterchicken booked
  $66,547 of wool to our $42,432, and wool's price held **$229–$245 for the whole season** —
  it never approaches the $1 floor, because 2 shop instances drain it continuously.
  **Herd size is draw-dependent and the shipped package already handles it**: it runs ~6 sheep
  with no YARN_STORE and 10–11 with one, without being told to.
  > **Do not "fix" this by adding sheep — that was measured and it loses.** Six extra sheep on
  > a fourth quadrant, gated to fire only when a YARN_STORE exists, went **0-8-8 over 16 seeds**
  > (median −$11,426 at one yarn shop, −$15,463 at two, −$18,532 at three; exactly $0 and
  > byte-identical in the 8 seeds where the gate correctly declined). The pot is limited by town
  > consumption, not by our capacity: the cost is ~$7,000 of land and stock plus ~$3,200 of hire
  > escalation, and the extra wool returns approximately nothing. Note the sign — it loses
  > **more** the richer the yarn draw. Evidence: `tools/candidates/sheep_guard.py`.

  > **Hire cost escalates within the day and is shared.** `_hire_cost(farm["hires_today"])` is
  > `fib` over hires *already made today*, so any guard that appends a HIRE pushes the recorded
  > route's own later hires up the curve — the 10th hand costs $89 and the 12th $233. Measured
  > at ~$3,200 a season for 2 extra hires/day. A guard that hires is never free.
- **Wheat:** grow it, primarily as **herd feed** (every species eats 1 wheat/animal/day —
  so the switch from geese to cows leaves feed demand unchanged). Buying instead drains
  market inventory and pushes wheat's steep scarcity curve against you.
- **Skip tomato and strawberry — but for the *crew* reason, not the market reason.**
  Measured 2026-08-15: strawberry is the game's most under-supplied good ($272 realized,
  2.26× base) and the whole competitive field above rating 1500 plants ~42 tiles of it,
  yet **every allocation we tested lost in both arms** (−$8,158 to −$24,204, 8 seeds)
  because same-day watering of new plantings and the 10-slot market queue both bind first.
  **AMENDED 2026-08-27 -- that rejection is stale.** It rested on two mechanisms and one
  was fixed four days after it was measured: the 10-slot queue no longer lets `BUY_SEED`
  truncate the wheat top-up (`_market_orders` now runs
  `HIRE -> wheat top-up -> land -> animals -> seeds -> sells`, W2g, 2026-08-19). Re-measured
  on today's code: **`plants_lost_unwatered = 0` at every allocation, the herd holds at
  10-13, and 15 tiles are actually planted (15/15)** -- so neither stated mechanism fires.
  The result is no longer a rout: 15 tiles cost **-$1,059** against a matched baseline,
  not -$8,158..-$24,204. It is still not a win, and 25 tiles still collapse the bank. The
  re-test condition written here ("only after Layer B crew throughput improves") was
  therefore wrong -- the *market queue*, not crew throughput, was doing most of the damage.
  Evidence: `docs/analyzes/strawberry-rejection-invalidated-2026-08-27.md`; original
  `docs/research/simulation-results-strawberry-portfolio.md`.
- **`FERTILIZE` is currently inert and correctly unused** — it only pays on *ongoing*
  crops and we grow none, so adding the tier measured byte-identical. If strawberry ever
  becomes viable, fertilizer is worth **8–11× its marginal sale value** (one application
  covers two productions; fertilizer has no market sink so its last units sell near $1).
- **`hire_hands > 10` is unreachable through the shipped intent path alone** — not merely
  untuned: `_hire_orders` fires only at hour 0 and caps at `maxMarketOrdersPerTurn` = 10.
  The field's "peak 14" is a single-day spike (hands reset nightly); on **mean hands/day
  the top band is 8.8 and we are 9.9**.
  > **A flat ask above 10 was properly measured for the first time 2026-08-20**
  > (`docs/plans/priority-3-reopened/crew-ceiling.md`, C-0/C-1 — an ungated multi-turn HIRE
  > substrate, not the shipped path), after the earlier "flat 12/14 byte-identical to 10"
  > result was traced to the structural cap above, not to 10 being optimal. **The
  > conclusion survives, now for a real reason**: flat 12 loses 60% and — the new
  > finding — **can crater opening cash to $0 for a sustained multi-day stretch, starving
  > the crew to zero and killing standing plants** (`plants_lost_unwatered = 112`/8 seeds,
  > a genuine hard-gate violation, not just a money loss); flat 14 loses 79%; flat 16 goes
  > fully bankrupt (−100%, $0 every seed). **Do not cite "byte-identical … measured-correct
  > in both directions" as evidence — that measurement could not vary and was not a
  > measurement of this question.** The still-open axis is day-indexed *spikes* (cost
  > resets nightly, so a brief spike is cheap even though a permanent lift is not) —
  > tracked as C-2, not yet run.

**Action economy — hands are extremely cheap, hire aggressively.** `_hire_cost` is
`fib(n)` resetting daily: the n-th hand costs 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144…

| Hands | Cumulative daily cost | Extra actions/day |
|---|---|---|
| 8 | $54 | 192 |
| 10 | **$143** | **240** |
| 12 | $376 | 288 |
| 15 | $1,596 | 360 |

A fully-planted 100-tile board needs ~200+ actions/day (watering + movement) against 24
per unit. **~10 hands/day is overwhelmingly correct**; the curve turns sharply past ~12 —
confirmed by the 2026-08-20 measurement above, not merely predicted from this table.
Note `HIRE` is a *market* order (max 10/turn), and hands spawn on the four shed-access
tiles at board centre — including tiles in **locked quadrants** they must walk out of.

---

## Runtime Constraints

> **Hardware limits (vCPUs, RAM, HDD, size limit, `actTimeout`) live in `docs/spec.md`
> §6.** Not repeated here. The short version: **1.6 vCPUs, no GPU, ~1s per action**,
> across all 720 turns — and those limits bind on *inference only*, not on local
> development or training.

This section covers what those limits mean **for this codebase** — the measured
throughput and the architectural conclusion drawn from it.

**Implication — benchmarked, not assumed.** Every action must resolve well under 1s on
weak CPU for all 720 turns. The earlier assumption that this rules out search was
**wrong**. Measured on the 12-core dev machine, calling `interpreter()` directly:

| Scenario | ms/step | steps/sec | 1-day (24t) rollout | Full 720t game |
|---|---|---|---|---|
| Near-empty board | 0.048 | 20,794 | 1 ms | 0.03 s |
| **Full board** (100 tiles, 15 hands, both players) | **0.129** | **7,782** | **3.1 ms** | **0.09 s** |

Even assuming Kaggle hardware is **8x slower**: ~973 engine steps per 1s action budget,
i.e. **~41 full-day rollouts per turn**, or a complete 720-turn rollout in ~0.75s.
`deepcopy` of both full farms is 0.39 ms, so branching is cheap too.

**Search is affordable. Use it.** Two caveats:
- Any search must call `interpreter()` on a copied state **directly**. The 36x gap
  between `env.run()` (4.7 ms/step) and raw `interpreter()` (0.129 ms/step) is entirely
  `env.run()`'s per-step deepcopy + JSON logging. Design the agent's state
  representation so it can be fed to the real engine — a v1 decision with a v2 payoff.
- The 8x derate is an assumption. **Benchmark against the real 1s `actTimeout` on Kaggle
  hardware before trusting it.**

---

## Architecture — Decided

> ## ⚠ REVISED 2026-09-23 — the final submissions will be OUR OWN agent (Agent v2 "TOPRAK")
>
> User decision: adopted public packages are opponents, measurement material and a knowledge
> source; what ships at the 2026-09-30 deadline is our own closed-loop agent in the new package
> `agent2/` (v1 `main.py` + `agent/` is left untouched). Strategy and calendar:
> `docs/plans-2/step18-own-agent-strategy.md`; technical design: `docs/architecture/agent-v2-design.md`.
> Starting point measured 09-23: v1 goes 0-16 vs the best public packages ($32.7k vs $152k bank);
> the gap is execution (23% productive crew actions vs 48%) and economy (herd built too late).
> No public code or recorded action tapes go into `agent2/`. Rule 3 applies in full.

> ## ⚠ REVISED 2026-08-22 — a second, adopted agent now exists alongside the one below
>
> **This section's v1→v2→v3 plan describes THIS project's own agent (`main.py` +
> `agent/`), which is unchanged and still the thing every rule below governs. It is no
> longer the only submission candidate.** `agent_route/main.py` is a hardened adoption of
> a public competition agent — different architecture (a recorded route executor with
> adaptive guards), different provenance, tracked separately.
>
> **Why this decision was revised, explicitly rather than quietly worked around** (the
> condition `docs/analyzes/top10-strategy-decision-2026-08-20.md` §6 set for revising it):
> the original decision was made in week 1 with **no observation of the top band**, and its
> stated reasoning was about action-space encoding difficulty for an RL policy — a
> different technique from route execution. Three facts unavailable then have since been
> measured:
> 1. **The top of this leaderboard does not run heuristics** — the public 3094-score
>    notebook decodes to a route reconstructed from public replay data (§1 of that doc).
> 2. **Head-to-head ordering INVERTS standalone-bank ordering** — every GO/NO-GO this
>    project decided on mirror mean bank was scored on a proxy now measured to mislead at
>    the top (§2). `docs/research/bench_h2h_winrate.py` is the corrected metric.
> 3. **Our own agent's ceiling is ~2.7× below the field's top**, and it goes 8W–16L against
>    the reference ladder where the adopted agent goes 24W–0L (§3).
>
> **The "do not build" list below still stands as written** — including no minimax, no RL
> over the raw action space, and no predictive opponent modelling beyond melon-race
> detection. Route *adoption* was never on that list; imitation learning was, and
> `docs/project_plan.md`'s own backlog already flagged it as a *"late-season option at
> best"*. It is late season.
>
> **Rules basis, and the boundary that has not moved:** competition rules §6b/§6c cover
> the adopted notebook (see `agent_route/README.md`). The reference-agents dataset's
> base85 `_TRACE` blob remains **excluded** — those agents are benchmark opponents only,
> never a source of shipped behaviour.
>
> **Scoping note on development rule 3, for `agent_route/` only.** Rule 3's hard gate was
> written for defects in *code this project wrote*, where `plants_lost_unwatered > 0`
> signals a bug that is cheap to fix. In adopted recorded-route data it means something
> different — a tile the original trace forgot — and driving it to zero was **measured to
> make the agent worse** in the one scenario that decides close games: the rescue hires
> cost more in a tight economy than the ~$272 tile they save (2W–22L against the raw
> notebook, improved to 3W–21L / −$575 by cash-gating them). `agent_route/` therefore
> takes health where it is cheap and declines it where it is not. **This scoping applies to
> `agent_route/` alone — rule 3 is unchanged and fully binding for `main.py` + `agent/`.**

> **Implementation document: `docs/architecture/agent-design.md`** — the committed
> portfolio with target asset counts, the three-layer module design, per-tier "done"
> definitions, and the open risks. **Read it before writing any code.** The summary
> below is a pointer, not a substitute.
>
> Full reasoning: `docs/research/strategy-analysis-critique.md` (which supersedes
> `strategy-analysis.md` where they conflict).

**v1 (MVP) — heuristic, corrected portfolio.** Priority-ordered care loop with routing;
cows-with-daily-`CARE` as the core engine (corrected 2026-08-11/12 from geese — see
above); own-grown wheat as feed; measured 10–20 tile melon position; ~10 hands/day;
continuous selling; explicit `WEED` handling. Build it so its state can be handed to the
real `interpreter()`.

**v2 — single-agent rollout planning.** Enumerate candidate day-plans, roll each forward
1–3 days through `interpreter()` on a copied state, score by money delta. **This is the
intended competitive submission**, not a stretch goal — plan for it on schedule rather
than gating it behind a trigger.

**v3 — learned value function (optional, likely unreached).** Only if v2 is submitted,
validated, and plateaus below top-10 *and* profiling blames evaluation quality. Regress
state features → final money on logged rollouts to truncate rollouts. Scalar output.

**Do not build:**
- **Minimax / ISMCTS / determinization.** Not on cost grounds — they're affordable — but
  because the farms are separate and the opponent's hidden state has near-zero leverage
  on your optimal play. There is no adversarial tree to search.
- **An RL policy over the raw action space.** The action space (1 farmer action + one per
  variable-count hand + an *ordered* list of 10 parameterized market orders) is a
  research-grade encoding problem, not a 7-week one. Search dominates it here. Note the
  environment is **not** the bottleneck — it's fast; the action space is.
- **Predictive opponent modelling**, with one exception: **melon-race detection**. Melon
  has ~158 units of shared headroom, a 10–12 day lead time, and the opponent's commitment
  is publicly visible in `farms[opp]["tiles"]` the moment they plant. Cheap, high-value.

**Endgame:** unsold inventory scores **zero** (`reward = farms[player]["money"]`), so both
players face a forced liquidation. For steep-`above_target` goods, whoever sells second
sells into a crash — **liquidate premium stock early, ahead of the opponent's dump**. Stop
planting anything whose `first_yield_day` can't complete in time (a deadline rule from
`CROPS`, not a risk posture). Do **not** gate this on a money comparison:
`farms[opp]["money"]` excludes their hidden shed and understates them by up to 100 items.

---

## Rules

Global, reusable standards that apply across projects:

- **`docs/rules/coding-standards.md`** — Clean Code + SOLID. Read before writing or
  modifying any file.
- **`docs/rules/logging-standards.md`** — logging protocol and template. Governs
  `docs/project_log.md`.

### Project-scoped exception: OCP and DIP are relaxed

**`docs/rules/coding-standards.md` §2 mandates Open/Closed and Dependency Inversion —
abstract base classes, interface-per-component, and dependency injection throughout. For
this project, those two principles are deliberately scoped down.** This is a stated,
justified exception to the global standard, not an oversight or a silent contradiction.

**Why:** this is a ~8-week, solo-developer, single-competition codebase with a fixed
code-submission deadline (September 30, 2026 — `docs/spec.md` §1's Final Submission
Deadline; corrected 2026-08-11 from an earlier September 23 figure, which is the
competition's separate Entry Deadline, not the code deadline) and a known, unchanging
target — one game, one engine, one submission format. The architecture is already
decided end-to-end (see above), so the
extensibility that OCP and DIP buy has no anticipated consumer. There will be no second
implementer to insulate, no alternative backend to swap, and no long-lived maintenance
phase to amortize the abstraction cost against. Building ABC hierarchies and injection
wiring for a codebase with one caller would trade development speed — the genuinely
scarce resource here — for flexibility that will never be exercised.

**Concretely, for this project:**
- Concrete classes and plain functions are fine. Do **not** add an ABC or interface
  purely to satisfy OCP.
- Direct imports between `agent/` modules are fine, following the one-way dependency
  direction in rule 2 below. Do **not** build an injection container or pass
  collaborators through constructors purely to satisfy DIP.

**Everything else in `coding-standards.md` still applies in full** — Single
Responsibility, Liskov and Interface Segregation where inheritance *is* used, the
magic-numbers ban (reinforced by rule 4 below), intent-revealing naming, small
functions, fail-fast input validation, the ban on silent `except: pass`, and docstrings
on all public functions. If this project later outlives the competition, revisit this
exception rather than treating it as precedent.

---

## Development Rules

1. **Never commit without a local test pass.** Run `python tests/test_local.py`
   before touching `main.py`. No exceptions.

2. **Module dependency direction is one-way:**
   `main.py` → `agent/` → (`state.py`, `market.py`, `heuristic.py`)
   `main.py` only imports and calls `agent()` — no logic lives there.
   `state.py` is the only module that touches raw `obs` — everything downstream
   consumes the parsed state, never the raw dict.
   No circular imports between `agent/` modules.

3. **Defensive checks before every action, no exceptions.** This is the single
   highest-value rule in the project — see the risk note below.
   - Confirm `tile["kind"]` matches what the action expects.
   - Confirm required inventory/shed item counts before `FEED`, `FERTILIZE`, `PLANT`.
     Remember `FEED` reads the **acting unit's inventory**, not the shed.
   - Confirm farmer/hand is actually standing on the target tile before
     `WATER` / `HARVEST` / `PLANT` / `PLACE`.
   - Confirm seeds are available in `private["seeds"]` before `PLANT`.
   - **Confirm the tile is actually `None` before `PLANT`.** A `WEED` tile is
     `{"kind": "WEED"}`, not `None`, so `PLANT` silently no-ops on it — `DIG` first.
     Checking "not a plant" is not sufficient.
   - **Confirm the shed isn't full** before `BUY_PRODUCT` / `BUY_ANIMAL` (both fail
     outright at `shedCapacity`) and before relying on the end-of-day drop (it
     silently discards overflow).
   - **Confirm the plant is mature before `HARVEST` — `yield_units > 0` is NOT
     sufficient.** One-time crops (`WHEAT`, `CARROT`, `MELON`) are created with
     `yield_units = 1` on their planting day (`_new_plant`), but the engine silently
     no-ops `HARVEST` while `day - planted_day < first_yield_day`. For melon that is a
     **10-day window** in which a `yield_units`-only check approves a guaranteed no-op.
     Check the crop's `first_yield_day` from `agent/constants.py`. Ongoing crops and
     animals are safe (they start at `yield_units = 0`).
   A failed action silently burns the turn — treat this as a bug, not an acceptable
   outcome. If a precondition isn't met, return `PASS`, never a guessed action.

   > **Why this rule outranks strategy work:** every illegal action in
   > `_apply_unit_action` is a bare `return` — no error, no log, turn consumed. The
   > measured baselines imply the field is separated by economic throughput, not tactical
   > cleverness, so the realistic way to lose is **leaking production to silent no-ops**,
   > not being out-thought. Enforce with an assertion-and-log harness in local testing
   > that counts no-op'd actions per episode; a healthy agent should be near zero.

4. **No magic numbers.** Tile coordinates, price thresholds, day counts — all named
   constants in `agent/constants.py`, never inlined.

5. **Pre-submission checklist (all must pass):**
   - [ ] `env.run(["main.py", "random"])` — runs with no errors
   - [ ] `env.run(["main.py", "starter"])` — beats starter (smoke test only, see below)
   - [ ] **Final money ≥ $25,000** vs. `starter` — the real gate
   - [ ] No `actTimeout` violations across a full 720-turn episode
   - [ ] Silent-no-op count per episode is near zero (rule 3 harness)
   - [ ] `main.py` (or bundled `.tar.gz`) is under the 100 MiB limit

   > **`starter` is a near-worthless benchmark — don't read a win as competitiveness.**
   > Measured over 5 episodes (starting money $3,000): `starter` vs `pass` → 3,504 /
   > 3,000; vs `random` → 3,499 / 18; vs `starter` → 3,502 / 3,502. It is a single-tile
   > carrot loop netting **+$504 across an entire 30-day season**. Almost anything that
   > farms more than one tile beats it. A competent agent should clear tens of thousands,
   > hence the absolute gate above. Upside: `starter` vs `starter` is a deterministic tie
   > at 3,502, which makes it a clean regression baseline.

6. **A benchmark that deviates >2x from a recorded baseline halts work until explained.**
   Not "note it and continue." Either the code changed, the measurement is wrong, or the
   baseline is wrong — all three are worth knowing *before* building on top of the number.

   **This rule exists because ignoring it already cost real time.** Phase 2's round-trip
   benchmark first reported **0.0024 ms/step** against this project's own recorded
   near-empty-board baseline of **0.048 ms/step** — a 20x deviation in the *fast*
   direction. It was logged and worked past. The cause was that `interpreter()` was
   short-circuiting on `if env.done: return state` and doing nothing at all, which also
   silently invalidated two correctness tests. It was only caught when an unrelated
   assertion failed.

   **Applies in both directions.** "Impossibly fast" is the more dangerous signal, because
   it usually means the work under measurement did not happen. A one-sided
   `assert ms_per_step < CEILING` does not satisfy this rule — bound benchmarks on both
   sides, or assert against the recorded baseline with an explicit tolerance.

   Recorded baselines live in `docs/architecture/agent-design.md` §2.3 (0.129 ms/step
   full board, 0.048 ms/step near-empty, 0.39 ms `deepcopy` of both full farms, 4.7
   ms/step for `env.run()`). When comparing, **match the board occupancy** — a near-empty
   board measured against the full-board figure is a false comparison, not a deviation.

7. **Every performance claim states the configuration it was measured under, and every
   shipping decision is measured under at least two.** A result measured under one policy
   is a hypothesis, not a finding.

   - **State the configuration.** Any claim about money, loss counts, coverage, herd size
     or similar must say which `DayIntent`/policy, how many seeds, and which opponent
     (`pass` / mirror) produced it. A bare "+11%" or "$39,289" is incomplete and must not
     be trusted or acted on — including claims made by earlier sessions of this project.
   - **Two configurations before it ships.** Anything that will actually ship or gate a
     phase must be measured under **both** the currently-shipped default behaviour
     (today: `agent/routing.py`'s `default_intent`) **and** the next phase's draft policy
     if one exists. If the two disagree in *sign*, that is the finding — report it and
     stop, rather than picking the flattering number.

   **This rule exists because the project has now been caught twice, and the second time
   was expensive.** Phase 4's planning pass nearly reused `docs/research/sim_harness.py`'s
   prototype router, which had silently diverged from the shipped `routing.py` on four
   points — caught only by reading it. Then Phase 3.5's assignment-order fix measured
   **+$4,912 (7/8 seeds)** under Phase 4's draft policy and **−$1,974 (3/8 seeds, animal
   losses tripled)** under the `default_intent` that actually ships. The fix was built,
   scoped, written into the plan and nearly merged on the strength of the first number
   alone; only implementing it surfaced the second. Same code, opposite sign, decided
   entirely by the configuration it ran under.

   Corollary: **a single-configuration result may be recorded, but it may not be used to
   justify a merge, a phase gate, or a design-doc decision** until the second
   configuration is measured. Cite the script and the seed set so it can be re-run, and
   make sure the script still *does* what it claims — see rule 8's checklist item on
   re-runnable evidence.

8. **A phase is not closed until its checkboxes are checked. Marking them is a step of
   the merge, not a follow-up to it.**

   When a phase review returns "approved for merge", **all five** of the following are
   required before the phase counts as closed. They are listed separately because they
   are separate edits to separate places, and a review that does four of them has not
   finished:

   - [ ] **`docs/project_plan.md` — the phase's own header checkbox** `## - [ ] Phase N`
         → `## - [x] Phase N`.
   - [ ] **`docs/project_plan.md` — the Status Board row** for that phase, and the
         next phase's row if the merge authorizes it.
   - [ ] **`docs/project_plan.md` — the phase's "Done means" items**, each `[x]`, `[~]`
         or `[ ]` against measured evidence. `[~]` with the number beats `[x]` on a
         hopeful reading.
   - [ ] **`docs/state.md`** overwritten to the post-merge status.
   - [ ] **`docs/project_log.md`** appended per `docs/rules/logging-standards.md`.

   **Why this is a rule and not an obvious step.** Phases 3 and 4 were both reviewed,
   approved and merged with their header checkboxes still reading `[ ]`, and it went
   unnoticed through several sessions. Every phase-review prompt in this project's
   history already ended with "update `docs/project_plan.md`" — so the gap was never a
   missing instruction. It was that "update the plan" reads as *prose*: the review
   outcome, the corrected diagnoses, the Status Board. The one-character edit at the top
   of the section is the easiest thing in the file to skip and the only one that a reader
   scanning `## - [ ] Phase N` headers will actually see. Naming it as its own item is
   what makes it checkable.

   **Reviewer's cross-check, cheap and worth doing:** `grep -n "^## - \[" docs/project_plan.md`
   and compare it against `git log master` and `docs/project_log.md`'s merge-approval
   entries. Any phase whose work is on `master` and whose log entry says "approved for
   merge" must read `[x]`.

9. **A cost/benefit figure measured at one scale does not transfer to a decision at a
   different scale. Re-derive or explicitly bound it at the actual scale in question
   before reusing it.**

   An all-or-nothing comparison ("500 units via path A vs. path B") does not license a
   conclusion about a marginal comparison ("the next 20 units") without re-measurement —
   the two can have **opposite signs**, because unit economics along most of these curves
   are not linear (`agent/market.py`'s price functions are `sqrt`/`log`-shaped, not
   straight lines). Treat "we already measured this" as a question — *at what quantity?*
   — not an answer.

   **This project has made the same substitution four times, each one a different
   variable but the identical shape of error: reading one number where two were needed.**
   - `townCenterSellInterval` (agent-design.md §6.8): read melon's local-default
     absorption (interval 12) as if it applied to the live game (interval 24) — a
     configuration-scale error, not quantity, but the same "one measured number silently
     stood in for a different regime" shape.
   - Milk's "76-unit floor" (§1.6): a *standing oversupply* threshold read as a *season
     absorption* cap, when milk's actual season absorption is ~520 units — 7.4x higher.
   - Wool's "59-unit floor" (Open Question 8): the identical conflation one crop later,
     against measured season absorption of 142-394 units.
   - §1.5's "growing 500 units of wheat beats buying by ~$19,000" (Known Risk R1, §6.9):
     an all-or-nothing comparison of an entire season's feed, misapplied to justify never
     buying a **marginal** ~163-unit top-up — where the real marginal economics (~$840
     cost against ~$9,700 of milk) point the opposite direction and were worth +$6,734
     under mirror self-play, 8/8 seeds.

   Three of the four were caught only because a later measurement happened to run at the
   scale the error was hiding at. **Do not assume the fourth is the last one** — any
   figure carried in a design doc as a flat dollar amount or unit count is a candidate for
   this rule the next time it is reused to justify a decision at a different size.

10. **A recorded route is a jointly-derived package. Do not change one term of it by
    hand — replace the whole package, or leave it alone.**

    This is the single explanation for the largest cluster of failures in this project's
    history. Every term of a recorded route — tile allocation, seed purchases, wheat
    volume, hand positions, sell schedule, feed logistics — was solved *together* by
    whatever process produced it. Editing one term leaves the others solving a problem
    that no longer exists, and the damage always surfaces somewhere the edit never
    touched.

    **Eight consecutive workstreams failed this way before the pattern was named, and all
    eight are the same error:**

    | attempt | what was edited | where it broke |
    |---|---|---|
    | W-B.1 melon→strawberry | 8 plantings | feed chain, `alost` 8 → **78** |
    | W-B.1 wheat-replant→carrot | 21 replant cells | same feed chain, `alost` → **12** |
    | v2 reactive carrot ×4 | idle-hand assignment | `_v17_feed_guard` reachability |
    | W-1b expert un-latch | which table runs when | **−$39k** per switched game |
    | step 7 S-1 / S-3 | added sell orders | exactly **$0** — route already sold it |

    **The proof came from the other direction.** `docs/analyzes/route-dna-2026-08-26.md`
    found that the public route family's *current* build reaches the exact portfolio W-B.1
    spent six NO-GOs failing to hand-build (melon 20 → 12, strawberry 34 → 42) — and stays
    coherent because its authors **re-derived everything downstream**: wheat bought
    522 → 487, wheat planted 127 → 125, carrot 6 → 5. Swapping that whole table in
    measured **16W–0L against our own shipped build** (192 episodes), where every hand
    edit toward the same target had lost.

    **Practically:**
    - Want a different field plan? Source a route that already has it, or rebuild the
      route end-to-end. Do **not** retarget cells in `_E279_*_ACTIONS`.
    - Swapping a table means swapping its **companions** too — check
      `_V17_R5_MARKETS`/`_V17_MD_MARKETS` and any other recorded table before assuming a
      half-swap is safe. (In the 2026-08-26 upgrade they happened to be byte-identical;
      that was verified, not assumed.)
    - The guard layer is the *only* safe place to add behaviour, and even there it must
      **add**, never substitute — see the W-1b row above.
    - Corollary for measurement: any table swap changes tile occupancy, so it must run on
      `bench_rng_matched.py`/`bench_duel.py --rng-matched` with a 100% shop-draw
      integrity line (rule 6's companion, `docs/analyzes/shop-draw-rng-confound-2026-08-25.md`).

---

## Observability

> Design detail: `docs/architecture/observability.md` — **not yet written.** The spec
> below is the current authority until it is.

Every local test run appends a JSON record to `replays/run_log.jsonl`:

```json
{
  "timestamp": "ISO8601",
  "opponent": "random|starter|self",
  "result": "win|loss|tie",
  "final_money": {"player0": 0, "player1": 0},
  "strategy_tag": "v0.1-heuristic",
  "notes": ""
}
```

Save an HTML replay (`env.render(mode="html")`) to `replays/YYYY-MM-DD-vX.html` at
meaningful milestones (not every run — this file is large).

Also track the **silent-no-op count per episode** (development rule 3) — it is the
single most important health metric, and a healthy agent should be near zero.

If a trained model is introduced (v3 only — unlikely to be reached), additionally track:
- Training curve (reward per episode) → `replays/training/`
- Each checkpoint's win rate vs. `random` and vs. `starter`

---

## Project Log — Mandatory

**Authoritative protocol: `docs/rules/logging-standards.md`.** Follow that template
exactly — do not invent a format here.

- **Append** entries to `docs/project_log.md`. Never overwrite it.
- Log on the triggers defined in the protocol: completing a task, making an
  architectural decision, hitting a significant error, or resolving one.
- Use `Claude Code` as the agent identity.

**Also update `docs/state.md`** when the project's status changes. Unlike the log, that
file is **overwritten** each time — it reflects current status only, not history.

> **`docs/project_log.md` and `replays/run_log.jsonl` are complementary, not
> duplicates.** The project log is the *qualitative* record — decisions, findings,
> errors and resolutions, in prose. `run_log.jsonl` is the *quantitative* record — one
> machine-readable row per test episode (win/loss, final money, strategy tag). A
> strategy decision belongs in the project log; an episode result belongs in the JSONL.
> Neither substitutes for the other.

---

## Research Status

- [x] Survey winning strategies in comparable past Kaggle simulation competitions
      → `strategy-analysis.md` §2, re-verified in `strategy-analysis-critique.md` §4.9
- [x] Benchmark search feasibility under this hardware budget
      → **done, and it reversed the earlier conclusion** — see Runtime Constraints above
- [x] Evaluate RL fit → **rejected**; see Architecture. Env is fast; the action space,
      not training throughput, is the blocker
- [x] Profile `random` and `starter` → `starter` nets +$504/season; see checklist note

**Open:**
- [ ] Benchmark real Kaggle-hardware `actTimeout` headroom (the 8x derate is an assumption)
- [ ] Verify melon-race dynamics in self-play once v1 exists

> Outputs go in `docs/research/`. **`strategy-analysis-critique.md` supersedes
> `strategy-analysis.md` wherever the two conflict** — the original trusted summary-doc
> claims that turned out to be wrong against the engine.

---

## Reference Links

**Start here**
- **Goals / scoring / hardware (source of truth):** `docs/spec.md`
- **Current status:** `docs/state.md` — what's done, what's next, what's blocked
- **History:** `docs/project_log.md` — append-only decision/event log
- **Build sequence / current phase:** `docs/project_plan.md` — phased plan, updated in
  place. Check the Status Board first to see what phase the project is in.
- **Implementation design (read before coding):** `docs/architecture/agent-design.md`
- **Strategy decision:** `docs/research/strategy-analysis-critique.md`

**Standards**
- Coding: `docs/rules/coding-standards.md` (note the OCP/DIP exception above)
- Logging: `docs/rules/logging-standards.md`

**Game reference**
- **Reference engine source (ground truth, installed):**
  `kaggle_environments/envs/kaggriculture/kaggriculture.py` — 1,063 lines. Locate with
  `python -c "import kaggle_environments,os;print(os.path.dirname(kaggle_environments.__file__))"`
- Full game mechanics: `docs/game/kaggriculture-how-to-play.md`
- Submission workflow: `docs/game/kaggriculture-getting-started.md`
- Competition mechanics + FAQ: `docs/game/kaggriculture-competition-mechanics-faq.md`
- Competition page: https://www.kaggle.com/competitions/kaggriculture