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
├── CLAUDE.md                  # this file — read every session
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
    ├── game/                   # game mechanics reference — do not edit, only extend
    │   ├── kaggriculture-how-to-play.md
    │   ├── kaggriculture-getting-started.md
    │   ├── kaggriculture-quick-start-agent.md
    │   └── kaggriculture-competition-mechanics-faq.md
    ├── research/                # research outputs (strategy, algorithm choice)
    ├── architecture/            # design decisions
    │   ├── agent-design.md
    │   └── observability.md
    └── logs/                    # project log, one file per session
        └── YYYY-MM-DD.md
```

---

## Game Mechanics — Critical Summary

> Full reference: `docs/game/how-to-play.md`. Read it before writing any decision logic
> that touches a mechanic you're unsure about — don't guess.

**Core numbers:**
- 720 turns = 24 turns/day × 30 days
- Starting money: $3,000
- Starting land: one 5×5 quadrant (25 tiles); expansion costs $1k / $2k / $4k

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

**Death rules:**
- Plant: `consecutive_unwatered` starts at **1** on the planting day itself. Skip
  watering on planting day → `WEED` at the very start of the next day. No recovery.
- Animal: `consecutive_unfed >= 2` → animal escapes, unrecoverable. Placement day
  does **not** count against you (`consecutive_unfed` starts at 0) — more forgiving
  than plants.

**Market:**
- Market is **shared** between both players — opponent's sells move your prices too.
- Premium goods (strawberry, melon, milk, wool) have `above_target > 1`: even a modest
  glut crashes price to the $1 floor. Sell these in small batches, time them.
- Wheat panics on scarcity but tolerates gluts — safest staple for steady cash flow.

---

## Runtime Constraints

```
vCPUs:      1.6   (no GPU)
RAM:        6.5 GiB
HDD:        8 GiB
Size limit: 100 MiB per submission
actTimeout: ~1 second per action
```

**Implication:** every single action must resolve well under 1 second, on weak CPU,
for all 720 turns. Deep MCTS or large neural network inference risk timeouts here.
Default to heuristic / rule-based / shallow search. Only reach for RL or a learned
model if a lightweight architecture that fits this budget is confirmed to work —
prove it with a benchmark before committing to it as the core strategy.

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

3. **Defensive checks before every action, no exceptions:**
   - Confirm `tile["kind"]` matches what the action expects.
   - Confirm required inventory/shed item counts before `FEED`, `FERTILIZE`, `PLANT`.
   - Confirm farmer/hand is actually standing on the target tile before
     `WATER` / `HARVEST` / `PLANT` / `PLACE`.
   - Confirm seeds are available in `private["seeds"]` before `PLANT`.
   A failed action silently burns the turn — treat this as a bug, not an acceptable
   outcome. If a precondition isn't met, return `PASS`, never a guessed action.

4. **No magic numbers.** Tile coordinates, price thresholds, day counts — all named
   constants in `agent/constants.py`, never inlined.

5. **Pre-submission checklist (all must pass):**
   - [ ] `env.run(["main.py", "random"])` — runs with no errors
   - [ ] `env.run(["main.py", "starter"])` — beats starter at least 60% of the time
   - [ ] No `actTimeout` violations across a full 720-turn episode
   - [ ] `main.py` (or bundled `.tar.gz`) is under the 100 MiB limit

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

- [ ] Survey winning strategies in comparable past Kaggle simulation competitions
- [ ] Benchmark MCTS depth/rollout counts feasible under this hardware budget
- [ ] Evaluate lightweight RL libraries (stable-baselines3 vs. cleanRL) for fit
- [ ] Profile `random` and `starter` agents to find exploitable weaknesses

> Outputs go in `docs/research/`.

---

## Reference Links

- Competition page: https://www.kaggle.com/competitions/kaggriculture
- Reference engine source (local): `kaggle_environments/envs/kaggriculture/kaggriculture.py`
- Full game mechanics: `docs/game/how-to-play.md`
- Submission workflow: `docs/game/getting-started.md`
- Competition mechanics + FAQ: `docs/game/competition-mechanics-faq.md`