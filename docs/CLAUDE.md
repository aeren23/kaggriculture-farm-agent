# CLAUDE.md — kaggriculture-farm-agent

This file is read by Claude Code at the start of every session. It is the project's
command center. Detailed references live under `docs/`.

---

## Project Goal

Build an autonomous farming/trading agent for the Kaggle "Kaggriculture" competition.

**Target:** Top 10 finish ($5,000 prize — all top-10 places pay equally, not tiered).
The ranking is Elo-like: only win/loss/tie outcome matters, coin margin is irrelevant.
**Optimize for consistent win rate, not blowout margins.**

**Deadline:** September 23, 2026
**Submission budget:** 5/day. Only the latest 2 submissions are active in matchmaking
and count toward final evaluation.

---

## Project Structure

```
kaggriculture-farm-agent/
├── main.py                    # single entry point submitted to Kaggle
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
    ├── CLAUDE.md               # this file — read every session (lives HERE, not root)
    ├── game/                   # game mechanics reference — do not edit, only extend
    │   ├── kaggriculture-how-to-play.md      # has a Changelog of engine-verified fixes
    │   ├── kaggriculture-getting-started.md
    │   ├── kaggriculture-quick-start-agent.md
    │   └── kaggriculture-competition-mechanics-faq.md
    ├── research/                # research outputs (strategy, algorithm choice)
    │   ├── strategy-analysis.md              # first pass — superseded where conflicting
    │   └── strategy-analysis-critique.md     # ← authoritative strategy decision
    ├── architecture/            # design decisions
    │   ├── agent-design.md
    │   └── observability.md
    └── logs/                    # project log, one file per session
        └── YYYY-MM-DD.md
```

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

| Product | Shop demand/day (all 8 shops) | Units to hit $1 floor |
|---|---|---|
| Wheat | 30 | **un-crashable** (>20M) |
| Egg | 12 | **un-crashable** (>20M) |
| Carrot | 18 | 842 |
| Tomato | 12 | 529 |
| Melon | **0 — no shop demands melon** | 158 |
| Milk | 18 | 76 |
| Strawberry | 24 | 62 |
| Wool | 12 | 59 |

- **Wheat and egg use `above_func: log` with `above_target: 0.20`** — their glut curves
  are effectively flat (egg still ~$38 after 800 units sold). They are the only products
  that scale indefinitely.
- **Melon appears in no shop's demand list.** Its only sink is the town center
  (2/day → 4 after day 10 → 8 after day 20; ~140 units all season). It is a bounded
  prize, not a renewable one.

**Yield caps — `max_yield` means three different things. Do not read it as one rule:**
- **One-time crops** (wheat/carrot/melon): cap on `yield_units` accumulated via watering.
- **Ongoing crops** (tomato/strawberry): a **lifetime cap on total scheduled
  productions** — *not* a rate. Verified by simulation: tomato yields **4 units total**
  (not 4/day) and strawberry **4 units total** (not 2/day). Both are traps — strawberry
  ties up a tile 16+ days for ~$480.
- **Animals**: this is `max_held` (concurrent-holding cap), **not** a lifetime cap.
  Animals produce **indefinitely** while fed. `CARE` roughly doubles-to-quadruples
  output — measured over 30 days: goose 27 → **56**, cow 12 → **39**, sheep 9 → **38**.

**Crop portfolio — start here, don't re-derive it:**
- **Geese/eggs are the core engine.** Un-crashable price, uncapped production, 56
  units/animal/season with daily `CARE`. The only product that scales indefinitely.
- **Melon is a bounded prize worth racing for.** First ~100 units ≈ **$21.7k**; units
  200–400 add only ~$200 total. Take a position (~10–20 tiles), not an all-in bet, and
  sell early.
- **Wool:** 1–2 sheep opportunistically. First ~50 units ≈ $7.7k, then nothing.
- **Wheat:** grow it, primarily as goose feed (1 wheat/goose/day). Buying instead drains
  market inventory and pushes wheat's steep scarcity curve against you.
- **Skip tomato and strawberry** except as marginal tile filler.

**Action economy — hands are extremely cheap, hire aggressively.** `_hire_cost` is
`fib(n)` resetting daily: the n-th hand costs 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144…

| Hands | Cumulative daily cost | Extra actions/day |
|---|---|---|
| 8 | $54 | 192 |
| 10 | **$143** | **240** |
| 12 | $376 | 288 |
| 15 | $1,596 | 360 |

A fully-planted 100-tile board needs ~200+ actions/day (watering + movement) against 24
per unit. **~10 hands/day is overwhelmingly correct**; the curve turns sharply past ~12.
Note `HIRE` is a *market* order (max 10/turn), and hands spawn on the four shed-access
tiles at board centre — including tiles in **locked quadrants** they must walk out of.

---

## Runtime Constraints

```
vCPUs:      1.6   (no GPU)
RAM:        6.5 GiB
HDD:        8 GiB
Size limit: 100 MiB per submission
actTimeout: ~1 second per action
```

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

> Full reasoning: `docs/research/strategy-analysis-critique.md` (which supersedes
> `strategy-analysis.md` where they conflict).

**v1 (MVP) — heuristic, corrected portfolio.** Priority-ordered care loop with routing;
geese-with-daily-`CARE` as the core engine; own-grown wheat as feed; measured 10–20 tile
melon position; ~10 hands/day; continuous selling; explicit `WEED` handling. Build it so
its state can be handed to the real `interpreter()`.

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

---

## Observability

> Design detail: `docs/architecture/observability.md`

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

If a trained model is introduced, additionally track:
- Training curve (reward per episode) → `docs/logs/training/`
- Each checkpoint's win rate vs. `random` and vs. `starter`

---

## Project Log — Mandatory

At the end of every work session, append to `docs/logs/YYYY-MM-DD.md`:

```markdown
## [YYYY-MM-DD] — [short title]

### What we did
- ...

### What we resolved
- ...

### Open questions / next steps
- ...

### Test results
| Opponent | Result | Final money (us/them) | Notes |
|---|---|---|---|
| random | win | 8,420 / 3,210 | |
```

Do not end a session without completing this log.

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

- Competition page: https://www.kaggle.com/competitions/kaggriculture
- **Reference engine source (ground truth, installed):**
  `kaggle_environments/envs/kaggriculture/kaggriculture.py` — 1,063 lines. Locate with
  `python -c "import kaggle_environments,os;print(os.path.dirname(kaggle_environments.__file__))"`
- Full game mechanics: `docs/game/kaggriculture-how-to-play.md`
- Submission workflow: `docs/game/kaggriculture-getting-started.md`
- Competition mechanics + FAQ: `docs/game/kaggriculture-competition-mechanics-faq.md`
- Strategy decision: `docs/research/strategy-analysis-critique.md`