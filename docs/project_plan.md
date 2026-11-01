# Project Plan — kaggriculture-farm-agent

> **This document is the running source of truth for what phase the project is in.**
> It is updated **in place** — check boxes as work completes, never regenerate it.
>
> It **schedules** the architecture in `docs/architecture/agent-design.md`; it does not
> restate it. Every phase cites the design sections it implements. If this plan and
> `agent-design.md` disagree on *what* to build, `agent-design.md` wins; if they disagree
> on *when*, this plan wins.
>
> **Phases are review checkpoints, not a calendar.** Each phase is handed to an agent as
> one unit of work, reviewed by the developer, and only then is the next phase
> authorized. No phase may begin work belonging to a later phase — each has an explicit
> **Non-scope** list for exactly that reason.

**Companion documents:** `docs/spec.md` (goals, scoring, hardware — source of truth) ·
`docs/architecture/agent-design.md` (the design) · `CLAUDE.md` (project rules) ·
`docs/state.md` (current status) · `docs/project_log.md` (history).

---

## Status Board

| Phase | Name | Status |
|---|---|---|
| 0 | Foundation | **Done** |
| 1 | Observability infrastructure | **Done** |
| 2 | Core state and defensive action layer | **Done — merge-gate review passed** |
| 3 | Routing and execution (Layer B) | **Done — reviewed and approved for merge 2026-08-09** |
| 3.5 | Land-purchase retry (assignment-order fix deferred to Phase 4) | **Done — confirmation review passed 2026-08-10, approved for merge** |
| 4 | Portfolio layer (Layer A) and v1 completion | **Done — merge review passed 2026-08-11, approved for merge** |
| 5 | First live submission + hardware canary | **Done — closed out 2026-08-13. Derate measured (§6.1), rollout budget recomputed (§2.3), sandbox import confirmed, three submissions on the ladder** |
| 4b | Cow/milk portfolio reversal (Layer A amendment, found via Phase 5 ladder data) | **Done — deep review passed 2026-08-12, approved and merged** |
| 4c | Feed-gate wheat top-up (Layer B amendment; resolves Known Risk R1) | **Done — deep review passed 2026-08-13, approved and merged to `master`** |
| 6 | Planning / search layer (Layer C) | **Not built — superseded.** The single-agent rollout planner in `agent2/planner.py` stayed a stub; the final submission is public-derived (user decision 2026-09-27). |
| 7 | Second submission and monitoring | **Done — closed 2026-09-30, deadline day.** The submission slot was used for the strongest public agents measured, not for v2. Decision recorded: top-10 **not** reached; blocking measurement in `docs/state.md` §3. |
| 8 | Conditional v3 (learned value function) | **Never reached — trigger not met, and moot.** Its condition was "v2 holding a stable top-10 rating", which is false. |
| — | Own-agent line (`agent2/`, TOPRAK) | **Parked 2026-09-27, measured 2026-09-30.** Live 725.8, and 5-12 (29.4%) in the real top band — below every public agent tested there. Nine interventions in one day all failed on the objective; kept as the instrument that verifies top-band claims. |
| 6 | Planning/search layer (Layer C, v2) | **Implemented + DEEP REVIEW PASSED 2026-08-14; merged-eligible, SHIPPED DISABLED, and now DORMANT by strategic ruling.** Watchdog validated on shipped code (worst 360.7 ms, 0 `actTimeout` violations); 14.4 candidates/decision; all guards proven discriminating. **But v2 loses to v1 6W–44L–0T (12.0%) over 50 head-to-head episodes**, so `main._PLANNER_ENABLED = False`. Cause is the objective's horizon, not the search. Branch `phase-6-planner`, **not merged — review required**. |
| 7 | Second submission and monitoring | Not started |
| 8 | Conditional v3 | Conditional — not scheduled |

**Current phase:** None active. The main `agent/` track (Phase 6 — planning/search layer) is **DORMANT** by strategic ruling (implemented 2026-08-14 but lost 6W–44L to v1). The alternative `agent_route/` track (Path B, W-0 to W-4) is **completely closed** with W-1/W-2 shipped and W-3/W-4 measured as NO-GO.
The current live submission on the ladder is `55727292` (Path B with preemption ON, rescue OFF, and engine 1.32.7 sync), which supersedes the older Phase 5 submissions.

`agent/planner.py` is now built and measured. **Every mechanical requirement passed and
the primary gate failed decisively:** the watchdog never violated `actTimeout` across ~36,000
turns (worst full turn 437.4 ms of 1,000), it evaluates 14.4 candidates per decision, and
all five safety guards were proven to discriminate by deleting each and watching its test go
red — but **v2 loses to v1 6W–44L–0T (12.0%) over 50 head-to-head episodes, mean −$5,696**,
with 68 animal losses against v1's zero. Layer C therefore ships behind
`main._PLANNER_ENABLED = False`, and `main.py` reproduces v1's per-seed figures byte-identically
with it off.

The cause is the objective, not the search: any rollout horizon that fits the budget is shorter
than this game's 2–10 day production lead times, so the score cannot see an investment pay back
and prefers cash retention. See Phase 6's section below,
`docs/research/simulation-results-planner-scoring.md`, and `agent-design.md` §2.3/§5.3.

Phase 4 shipped `agent/portfolio.py`, wired `main.py` to the real Layer A → Layer B
pipeline, landed Phase 3.5's deferred assignment-order fix on its own re-measurement, and
closed N3. **262 tests pass.** The merge review re-derived every load-bearing claim from
its own runs rather than from the implementation report: the $25,000 gate, the assignment
-order figures, the timing, the bundle, purity and the health metrics all reproduce
exactly. Three recorded *diagnoses* did not survive tracing and are corrected in the
review section below (R1 animal losses, R2 §1.8's "inert" finding, R3 §1.9's volume
figures); none changes a shipping decision. Full detail: "Review outcome (2026-08-11)".

**Superseded, kept for context — Phase 3's closeout.** Phase 3 shipped
`agent/routing.py`, G1–G7 in `agent/actions.py`, and
`tests/test_routing.py` on branch `phase-3-routing-execution`. Two review rounds found
three blockers (B1 a feed-buffer value rejected on untested evidence, B2 §2.2's missing
`DELIVER` tier, B3 a bootstrap deadlock B2 exposed); all are fixed and re-verified.
Final measured state across 15 seeds: `postcondition_failures` **0/15**,
`shed_discard_events` **0/15**, animal losses **52 → 22**, plant losses **11 → 9**, mean
money **$15,082 → $20,086**, worst per-turn p95 **0.84 ms** against a 1,000 ms budget.
**245 tests pass.** Phase 4 inherits one explicit, documented item: the herd settles at
3–8 against §1.6's ~20, which is portfolio pacing and stated in Phase 4's own Scope.

**Closing a phase is a five-item checklist, not one instruction — see `CLAUDE.md` rule 8.**
Each is a separate edit in a separate place, and a review that does four of them has not
finished the phase:

1. The phase's own **header checkbox** below: `## - [ ] Phase N` → `## - [x] Phase N`.
2. That phase's **row in this table** (and the next phase's row, if the merge authorizes it).
3. That phase's **"Done means" items**, each marked against measured evidence — `[~]` with
   the number beats `[x]` on a hopeful reading.
4. **`docs/state.md`**, overwritten to the post-merge status.
5. **`docs/project_log.md`**, appended per `docs/rules/logging-standards.md`.

Item 1 is called out first because it is the one that gets skipped: Phases 3 and 4 were
both merged with their header checkboxes still reading `[ ]`, since "update the plan" was
read as the prose edits (2 and 3) and the one-character change at the top of the section
went with neither. Cross-check with
`grep -n "^## - \[" docs/project_plan.md` against `git log master`.

---

## Corrections to Source Documents Applied Here

Two facts in the source documents were verified against reality while writing this plan
and are **wrong**. The plan reflects the corrected version; the source documents are
being amended.

1. **The project *is* under version control.** `agent-design.md` §6.7 and `docs/state.md`
   both list "no git repository" as a blocker. In fact the repo exists on branch
   `master` with three commits (`a08838b`, `8712c6c`, `c38caaa`), a clean working tree,
   and a GitHub remote at `aeren23/kaggriculture-farm-agent`. **`git init` is not needed.**
   Phase 0 covers the parts that genuinely are missing: `.gitignore` and a branch
   convention.

2. **Free fertilizer from animals is a material revenue stream that `agent-design.md`
   omits entirely.** See Phase 4 and the design amendment noted there. Roughly $20k–$25k
   of season revenue, comparable to the melon prize, at close to zero marginal action
   cost.

---

## Global Constraints Every Phase Must Respect

- [ ] **The submitted agent must be standard-library-only.** Kaggle's runtime provides
      `kaggle_environments`, but nothing in `pyproject.toml`'s dev dependencies is
      available at inference time. Anything under `agent/` that runs in a submission
      imports only stdlib (plus, from Phase 6, a **vendored** copy of the engine — see
      Phase 5 done-item on import verification). Dev-only tooling (pytest, formatters)
      never appears in an import path reachable from `main.py`.
- [ ] **No magic numbers** — all thresholds in `agent/constants.py` (CLAUDE.md rule 4).
- [ ] **Concrete classes, direct imports** — the OCP/DIP exception in CLAUDE.md applies;
      do not build ABCs or an injection container. Everything else in
      `docs/rules/coding-standards.md` applies in full.
- [ ] **One-way dependency direction** (`agent-design.md` §2.6):
      `main.py → planner → portfolio → routing → actions → market → state → constants`,
      with `telemetry` importable from anywhere. No cycles.
- [ ] **Never commit without a local test pass** (CLAUDE.md rule 1).

---

## - [x] Phase 0 — Foundation

**Goal:** a working, reproducible, version-controlled skeleton where every import
resolves and `env.run()` executes end-to-end against a do-nothing agent.

### Scope

- `uv`-managed single virtualenv for the whole project, driven by one `pyproject.toml`.
  `uv 0.12.0` and Python 3.13.14 are already present on this machine.
- Pinned dependencies. Split them explicitly:
  - **runtime (must stay stdlib-only):** none.
  - **dev:** `kaggle-environments` (the reference engine), `kaggle` (CLI — **not
    currently installed**), `pytest`.
- `.gitignore` — `replays/`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`,
  `submission.tar.gz`, `~/.kaggle` artifacts if any land in-tree.

> **Dependency footprint, surfaced while running this phase:** `kaggle-environments`
> unconditionally depends on `pygame`, `jax`, `gymnasium`, `transformers`, `litellm`, and
> more (~135 packages, ~950 MB `.venv`) — it bundles environments for dozens of Kaggle
> simulation competitions beyond kaggriculture, and PyPI offers no narrower extra.
> Confirmed via `uv tree --invert --package pygame`, which shows it as a direct,
> unconditional dependency of `kaggle-environments` itself, not something added here.
> **Decision (developer-confirmed): accept it.** It is dev-only — never on `main.py`'s
> import path, never bundled into the submission — and `kaggle-environments` is the real
> reference engine the project's local-testing fidelity claims rest on
> (`docs/spec.md` §7). The alternative (vendoring just `kaggriculture.py` and dropping the
> dependency) was considered and rejected: it would lose `env.run()`/`env.render()`/the
> replay tooling this whole phase is built on, and risks drifting from upstream engine
> updates — a larger deviation than the dependency size itself.
- `agent/` package skeleton: empty-but-importable modules exactly matching
  `agent-design.md` §2.6 — `__init__.py`, `constants.py`, `state.py`, `market.py`,
  `portfolio.py`, `routing.py`, `actions.py`, `planner.py`, `telemetry.py`.
- `main.py` stub: resolves the bundle-relative import path, imports `agent`, returns
  `{"farmer": ["PASS"], "hands": [], "market": []}` every turn.
- `tests/test_local.py` stub that runs one full episode via `env.run(["main.py", "pass"])`.
- Confirm the `docs/` tree matches CLAUDE.md's Project Structure diagram.

### Non-scope

- No telemetry, no counters, no logging schema — that is Phase 1.
- No constants transcription, no obs parsing, no guards — that is Phase 2.
- **No decision logic of any kind.** `main.py` returns `PASS` and nothing else.
- No Kaggle authentication or competition join — that is Phase 5.

### Done means

- [x] `uv sync` creates `.venv` from `pyproject.toml` with pinned versions, from a clean
      checkout, with no manual steps. Verified by deleting `.venv` and re-running `uv sync`
      from `uv.lock` alone.
- [x] `uv run python -c "import agent"` succeeds, and every module in §2.6 imports.
- [x] `uv run python tests/test_local.py` completes a full 720-turn episode against
      `pass` with no exceptions and both players finishing at $3,000.
- [x] `main.py` resolves its own bundle-relative directory and inserts it onto `sys.path`
      before importing `agent` — **corrected from the prelude originally specified here**,
      see the note below.
- [x] `.gitignore` exists and `git status` is clean after a test run (no `replays/` or
      `__pycache__` noise).
- [x] Committed on a branch, not directly on `master`: `phase-0-1-foundation-observability`.
      **Branch convention chosen:** one branch per phase (or per bundle of phases done in
      one sitting), named `phase-N[-M]-<slug>`, merged to `master` only after developer
      review — never committed to `master` directly.
- [x] `docs/` structure verified against CLAUDE.md; `pyproject.toml`, `uv.lock`, and
      `.gitignore` added to the root listing (CLAUDE.md's diagram predates this phase and
      is updated alongside this file).

> **Correction, found while implementing this phase:** the prelude this file originally
> specified —
> `sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))` as the *first*
> statement — **crashes** under `kaggle_environments`' own local loader. Local
> `env.run(["main.py", ...])` loads the file via `exec(compile(source, path, "exec"), {})`
> with an **empty globals dict**, which never defines `__file__`; referencing the bare
> name raises `NameError` before `agent` is even reachable. That same loader already
> appends the file's own directory to `sys.path` itself before executing it (then pops it
> after), so the insert was redundant for local runs and actively broke them. The fix:
> read `globals().get("__file__")` instead of the bare name, and only insert when it is
> present. This degrades gracefully in both directions — locally, the loader's own path
> setup covers the import; in the live Kaggle sandbox (whose loading mechanism is
> unverified — see `agent-design.md` §6.1), the insert runs if `__file__` is defined, or
> the same degrade-gracefully argument applies if it mirrors this same loader. See
> `main.py`'s module docstring for the full reasoning.

### Resolves

None. This phase closes out `agent-design.md` §6.7 as **already resolved** (see
Corrections above) rather than resolving it.

### Review before authorizing Phase 1

Confirm `uv sync` reproduces the environment from scratch and that `main.py`'s import
prelude is bundle-safe — getting this wrong surfaces as a submission-time `ImportError`
in Phase 5, which is the most expensive place to find it. **Note the prelude shipped is
not the one originally written here** — see the correction above; worth a deliberate
look since it was found by an actual crash, not by inspection.

---

## - [x] Phase 1 — Observability Infrastructure

**Goal:** every later phase produces usable telemetry from its very first test run.
Nothing here depends on decision logic, so all of it is testable against `pass` and
`random` today.

### Scope

- `agent/telemetry.py` — an episode-scoped collector, written to
  `replays/run_log.jsonl` (one JSON object per episode) covering every metric named in
  `agent-design.md` §5.4:

  | Field | Meaning |
  |---|---|
  | `timestamp`, `strategy_tag`, `opponent` | run identity |
  | `result`, `final_money` | win/loss/tie and both players' banked totals |
  | `silent_no_ops` | see the two-source design below |
  | `plants_lost_unwatered`, `animals_lost_unfed` | target **0** |
  | `shed_discard_events`, `shed_peak_occupancy` | end-of-day overflow detection |
  | `idle_turns` | `PASS` count per unit per day |
  | `turn_ms_p50`, `turn_ms_p95`, `turn_ms_max` | `time.perf_counter()` per `agent()` call |
  | `realized_price_by_product` | mean sell price vs. base, per product |

- **The no-op counter needs two independent sources, and this is the whole reason the
  phase exists.**
  1. **Guard trips** — every defensive guard in Phase 2's `actions.py` that rejects an
     action increments a named counter. This counts what we *knew* was illegal.
  2. **Postcondition verification** — record `(turn, unit, action, expected postcondition)`
     and check it against the *next* observation: after `WATER`, that tile's
     `watered_today` must be `True`; after `PLANT`, the tile must be a `PLANT` dict;
     after `FEED`, `fed_today` must be `True`; after `HARVEST`, `yield_units` must have
     dropped. **This is what catches the no-ops our guards missed**, which is exactly the
     failure mode `agent-design.md` §2.2 and CLAUDE.md rule 3 name as the realistic way
     this project loses. A guard-trip counter alone only measures what we already knew.
- **Board inspector** — a function that renders a farm's `tiles` grid as a character map
  for a given step, plus a per-day summary line (tiles planted / watered / weeded /
  coops occupied / animals fed / shed occupancy). Plain text is sufficient; it must
  exist before Phase 3 needs it to debug routing.
- Replay saving: `env.render(mode="html")` → `replays/YYYY-MM-DD-vX.html` at milestones
  only (the files are large), and `env.toJSON()` → `replays/*.json` for offline analysis.
- Extend `tests/test_local.py` into a real harness: run N episodes against a named
  opponent, emit one `run_log.jsonl` row each, print a summary table.

### Non-scope

- **No agent decision logic whatsoever.** This phase is validated against the built-in
  `pass` and `random` agents.
- No `constants.py` content, no obs parsing beyond what telemetry itself reads.
- No guards — Phase 2 writes them; Phase 1 only provides the counter API they call into.

### Done means

- [x] `agent/telemetry.py` exists with a documented public API and no dependency on any
      other `agent/` module except `constants.py`. (In practice it currently imports
      neither — `shedCapacity` is read from `env.configuration` at runtime instead of a
      constant, which needs nothing from `constants.py` until Phase 2 populates it.)
- [x] `replays/run_log.jsonl` schema is written down (as the `agent/telemetry.py` module
      docstring) and one row is emitted per episode.
- [x] Running the harness against `random` produces a **non-zero** `silent_no_ops` count
      via the postcondition path — `random` issues illegal actions constantly, so a zero
      count here proves the detector is broken, not that `random` is well-behaved.
      Measured: 316 postcondition failures in one 719-turn episode.
- [x] Running against `pass` produces zero no-ops, zero losses, and **719** idle turns —
      corrected from 720, see the note below.
- [x] Per-turn wall-clock p50/p95/max are captured and printed.
- [x] The board inspector renders a mid-episode `random` board and visibly shows weeds,
      plants and empty tiles distinctly.
- [x] `replays/` is gitignored and no replay artifacts are committed.

> **Correction, found while implementing this phase:** this done-item originally said
> "720 idle turns." Measured behavior is **719**. `kaggle_environments`' `Environment.run`
> loop (`core.py`) stops querying agents the instant the state it just produced reaches
> `episodeSteps - 1`; it never asks for one more action from that terminal state. So across
> a 720-step episode the agent is asked to act at `obs.step` 0 through 718 — 719 real
> decisions, not 720. Verified by direct inspection of `env.steps`' length and each
> entry's attached `action`, not assumed. `tests/test_local.py`'s assertion was written to
> match the measured value, not the other way around.

### Resolves

None directly — but it is the prerequisite for trusting every later phase's evidence.

### Review before authorizing Phase 2

Look at the `random`-opponent no-op count and the rendered board yourself. If the
postcondition detector cannot catch `random`'s illegal actions, it will not catch ours,
and Phases 3–4 will generate untraceable failures.

---

## - [x] Phase 2 — Core State and Defensive Action Layer

**Goal:** prove the plumbing and precondition-checking are correct in isolation, before
any intelligence sits on top of them.

### Scope

- `agent/constants.py` — transcribe `agent-design.md` §1.2 verbatim: `CROPS`, `ANIMALS`,
  `LAND_PRICES`, `LAND_ORDER`, `FARM_HAND_COST_MULT`, `shedCapacity`,
  `maxMarketOrdersPerTurn`, plus every threshold this project introduces. No logic.
- `agent/state.py` — the **only** module that touches raw `obs` (CLAUDE.md rule 2).
  Two responsibilities:
  1. Parse `obs` into a clean internal state for downstream consumers.
  2. **Build an engine-format state that `interpreter()` can be called on.** This is the
     v2 enabler from `agent-design.md` §2.3, and it must be proven here — discovering in
     Phase 6 that the representation cannot round-trip is the single most expensive
     retrofit in the plan.
- `agent/market.py` — replicate the engine's price function (`base + sign·amp·f(|inv−I0|)`,
  floored at $1), marginal and cumulative revenue for *N* units, per-product sell sizing,
  and the **opponent net-volume reconstruction** from `agent-design.md` §2.3
  (`Δinventory + town_consumption − our_sells + our_buys`, with the $1-floor ambiguity
  handled by falling back to zero drift for floored products).
- `agent/actions.py` — every guard in `agent-design.md` §2.2's table, as guard clauses,
  each incrementing a named Phase 1 counter on rejection. Returns `PASS` rather than a
  guessed action when a precondition fails.

### Non-scope

- **No routing, no priority loop, no portfolio decisions.** `main.py` still returns
  `PASS`; this phase is exercised by unit tests, not by playing well.
- No planner, no rollouts — only the *capability* to build engine-format state is proven,
  not used for search.

### Done means

- [x] Unit tests cover every guard in §2.2's table, each with a passing and a failing
      fixture — including the `WEED`-is-not-`None` case for `PLANT`, the `FEED`-reads-
      unit-inventory case, and the full-shed `BUY_PRODUCT`/`BUY_ANIMAL` case.
      (`tests/test_actions.py`, 31 tests.) All seven rows implemented and wired to
      `record_guard_trip`. **F1 (the `HARVEST` maturity gap) is fixed** — §2.2's table
      now has the maturity row, and `guarded_harvest` enforces it; see the review outcome
      below for the fix.
- [x] `market.py`'s price replica matches the engine's `market_price` output exactly
      across all 9 products at 13 inventory levels each (`I0-2T … I0+3T`), asserted
      against the real engine function, not eyeballed. (`tests/test_market.py`.)
- [x] **Round-trip test:** `state.py` builds an engine-format state from a mid-episode
      observation, `interpreter()` is called on it directly, and it steps without error
      and produces the same result as the live episode's next step. (`tests/test_state.py
      ::test_round_trip_matches_live_episode_next_step`.)
- [x] Round-trip step cost measured and recorded: **0.067 ms/step** at turn 150 (dev
      machine; re-measured during review, post-fix). This is a **near-empty-board**
      number — the measured board holds 1 plant, 0 animals, 0 hands, 75 locked tiles —
      so the correct comparison is the recorded 0.048 ms/step near-empty baseline, which
      it sits just above. It does **not** validate the 0.129 ms/step *full-board* figure
      that §2.3's ~41-day-rollouts-per-turn budget is actually sized against. See review
      finding F3.
- [x] Opponent net-volume reconstruction validated in a two-player episode: the original
      test covered WHEAT against a `pass` opponent (true volume 0 every turn); **F4 is
      now fixed** with a second test exercising a genuinely non-zero, non-wheat opponent
      in both buy and sell directions — see the review outcome below.
- [x] `uv run pytest` passes (53 tests); no module violates the one-way dependency
      direction — `actions.py → constants`, `actions.py → telemetry`, `market.py →
      constants`, `state.py → constants`, no cycles.

> **Correction, found while writing the round-trip test — a real bug, not a documentation
> slip like Phase 0/1's.** The first version of the round-trip test built its "before"
> snapshot from a **fully-completed** `env.run()` episode. That silently invalidated the
> test: `interpreter()`'s very first line is `if env.done: return state`, and `env.done`
> (`all(s.status != "ACTIVE" for s in self.state)`) is **always True** once `env.run()`
> has returned. So every call to `interpreter()` on the rebuilt state was short-circuiting
> to a no-op — money/tiles/market comparisons only "passed" by accident (money often
> doesn't change turn-to-turn for a `random` agent), and the round-trip step-cost
> benchmark was silently measuring the guard check, not real computation (it originally
> reported **0.0024 ms/step**, ~50x faster than the near-empty-board baseline this project
> had already measured — a red flag that should have been caught immediately and wasn't
> until the *next* test's failure forced a closer look). Fixed by driving the test episode
> manually via `env.reset()` + `env.step()` (see `tests/test_state.py`'s `_partial_run`)
> so the live env is left genuinely mid-episode, matching what Phase 6's planner will
> actually see when it calls `interpreter()` from inside a live turn. **This has no
> production implication** — `agent/planner.py` will only ever call `interpreter()` while
> the real Kaggle episode is still active, i.e. exactly the condition this fix restores —
> but it was a real correctness gap in how the guarantee was being tested, not a wording
> issue in a plan document.

### Resolves

None of the numbered Open Questions, but it de-risks Open Question 4 by establishing the
local step-cost baseline the Phase 5 canary is compared against.

### Review outcome (2026-08-07) — **merge, with F1 fixed before Phase 3 writes routing**

Full review performed against this checklist, `agent-design.md` §§1.2/2.2/2.3/2.6,
CLAUDE.md's dependency rule, and the `AttrDict` decision. **Non-scope was respected** —
`routing.py`, `portfolio.py`, `planner.py` are still pure docstring stubs (8/9/8 lines,
zero code). Dependency direction is clean. Five findings:

- **F1 — FIXED.** `guarded_harvest` (`agent/actions.py`) now takes `day` and rejects
  `HARVEST` on a one-time crop while `day - planted_day < first_yield_day`, via a new
  `is_mature_plant` helper. `agent-design.md` §2.2's guard table gained the maturity row
  it was missing, split out of the old combined `WATER`/`HARVEST`/`FERTILIZE` row so the
  extra `HARVEST` condition doesn't read as applying to `WATER`/`FERTILIZE` too (neither
  has a maturity gate). Three new fixtures in `tests/test_actions.py`: rejects melon
  harvested on its planting day (yield_units=1, but 10 days short of maturity), accepts
  it exactly at `planted_day + first_yield_day`, and confirms ongoing crops (tomato)
  need no such gate since they start at `yield_units = 0` and only accumulate once
  `_daily_refresh_plants` has already confirmed they're harvestable. Also added to
  CLAUDE.md rule 3's defensive-check list, since this is exactly the class of silent
  no-op that rule exists to catch.
- **F2 — not closed here; scheduled as an explicit Phase 3 done-item** (see below), since
  it isn't blocking and the fix belongs alongside whatever Phase 3 code first depends on
  those constants being correct. Still only `MARKET_PARAMS` is verified against the
  engine (`tests/test_market.py::test_constants_market_params_match_engine_exactly`).
  `CROPS`, `ANIMALS`, `SHOPS`, `PRODUCTS`, `LAND_PRICES`, `LAND_ORDER`,
  `TOWN_CENTER_DEMAND_SCHEDULE`, `FARM_HAND_COST_MULT` remain hand-transcribed and
  unchecked. **Correction to this section's own earlier wording:** the Phase 2 commit
  message and `docs/project_log.md` entry said "verified byte-for-byte against the
  engine" without qualifying that this was true only of `MARKET_PARAMS` — noted as a
  corrected claim in the next log entry, not silently edited away.
- **F3 — unchanged, informational.** The round-trip benchmark measures a near-empty board
  (1 plant, 0 animals, 0 hands, 75 locked tiles at the point it samples) and its printed
  message invites comparison to the full-board 0.129 ms/step figure, which remains
  unvalidated by this phase. Not fixed in this pass — no done-item required it, and
  Phase 6 is where a full-board measurement actually matters. Left as a known gap rather
  than quietly resolved.
- **F4 — FIXED.** Added
  `test_reconstruct_opponent_volume_for_a_genuinely_selling_non_wheat_opponent` to
  `tests/test_market.py`: a scripted opponent buys 20 FERTILIZER on step 0 (net −20)
  then sells it down 1/turn until exhausted (net +1/turn for 20 turns, net 0 once the
  stock runs out), all guaranteed to fill by construction. Validates the reconstruction
  formula in **both directions**, for a **non-wheat, non-zero** true volume, closing the
  gap the original "every non-floored product" done-item asked for. Worth noting: the
  first version of this test asserted net +1 for *every* turn after the buy, which failed
  at turn 22 once the 20-unit stock was actually exhausted (sells 1–20 fill, sell 21+
  hits an empty shed and fails) — the test itself caught its own wrong assumption before
  landing, which is the coverage this gap was supposed to buy in the first place.
- **F5 — `test_deepcopy_before_build_protects_the_live_observation` asserts something that
  cannot fail.** It deep-copies `obs0_before.farms` into the snapshot *and* into
  `build_engine_state`, so nothing holds a reference to the original and no mutation is
  possible. The `assert not env.done` guard (added in the fix) is doing all the real work;
  the assertion itself has no discriminating power. Same class of weakness as the money
  assertions that let the original `env.done` bug through — worth strengthening to assert
  the rebuilt state actually *changed*, which is what proves the interpreter ran.

**On the `AttrDict` decision (reviewed on its merits, not accepted on assertion):**
sound. `Struct` mirrors entries into both `dict` storage and `self.__dict__`;
`AttrDict` reads through `__getattr__` to `dict` storage. Both are `dict` subclasses, so
cross-type `==` compares contents and the round-trip assertions are valid. `AttrDict` is
in fact *more* internally consistent — a `Struct` mutated via `obj["k"] = v` does not
update `__dict__`, while `AttrDict` cannot desync. Two real differences, neither
currently reachable: `structify` recurses and `AttrDict` does not (harmless — the engine
uses plain `[]` access below the two wrapped levels, and `build_engine_state` receives
already-`Struct` nested content deep-copied from a live obs), and `Struct.__init__` drops
a key literally named `"items"` (no such key exists in this env). The latent risk is a
future caller passing plain non-`Struct` nested dicts *and* something needing nested
attribute access; the module docstring already scopes this correctly.

### Review before authorizing Phase 3

The round-trip test is the item to scrutinize — including the `env.done` finding above,
since it means the *first* version of this test passed for the wrong reason. Everything
in Phase 6 depends on the mechanism this proves, and it is cheap now and expensive later.

**Post-review fix-up (2026-08-07): F1 and F4 fixed, F2 rescheduled into Phase 3's own
done-means, F3 and F5 left as recorded, non-blocking gaps.** 53 tests pass
(`uv run pytest`); `tests/test_local.py`'s Phase 0/1 harness still passes unchanged.

---

### Merge-gate review (2026-08-07, third and final pass) — **APPROVED FOR MERGE**

Three jobs: confirm the F1/F4/F2 fixes landed, pull F2's exhaustive constants
verification forward from Phase 3, and systematically re-derive **every** guard's
preconditions from engine source (since F1 proved the design table itself could be
wrong, not just under-implemented).

**Fix confirmation — all three landed correctly.**
- **F1 confirmed.** Re-derived `_apply_unit_action`'s `HARVEST` branch from source
  independently: the maturity gate is `day - tile["planted_day"] < crop_data
  ["first_yield_day"] → return`, applied to all `PLANT` tiles, and it sits *after* the
  `yield_units > 0` check — exactly the condition `is_mature_plant` now enforces. The
  design table was corrected before the code, as required. Signature change propagated;
  full suite passes. `is_mature_plant` short-circuits `True` for ongoing crops, which is
  safe: `_daily_refresh_plants` only raises their `yield_units` above 0 once
  `next_day - planted_day - first_yield_day >= 0`, so an immature ongoing crop with
  harvestable units is unreachable (the engine's own code comments say the same).
- **F4 confirmed.** The new test drives a scripted opponent through a 20-unit
  `BUY_PRODUCT FERTILIZER` then 20 × `SELL FERTILIZER 1`, validating reconstruction
  against a **non-zero, non-wheat** volume in both directions.
- **F2 confirmed present** as a Phase 3 checklist item, and the "verified byte-for-byte"
  overclaim is corrected in both `project_plan.md` and `project_log.md`. **Then closed
  early** — see below.

**F2 pulled forward and closed: `tests/test_constants.py`, 147 assertions, all passing.**
Every value in `agent/constants.py` diffed against engine source — `CROPS` and `ANIMALS`
field-by-field, `MARKET_PARAMS` field-by-field (re-verified independently rather than
trusting Phase 2), `SHOPS` per-shop, `PRODUCTS` including order, `LAND_PRICES`/
`LAND_ORDER` including order, the town-center schedule's day-10/day-20 step-ups
evaluated the way `_town_consume` evaluates them, the fib hire-cost sequence against the
engine's own `_hire_cost`, and all nine runtime config defaults read from
`kaggriculture.json`'s schema. No expected values are copy-pasted — every assertion
imports the engine object, so a transcription error can't be reproduced into the test.
**Every constant was already correct.** Added
`test_no_constants_module_value_is_unverified` so a future constant can't be added
without a covering assertion.

**Systematic guard re-derivation found three more F1-class gaps — all now fixed.** Built
a harness that, for each guard, constructs the tile/inventory state, asks the guard, then
asks the real engine, and reports any case where the guard says GO and the engine
silently no-ops:
- **`guarded_water` missed `watered_today`.** The engine returns silently on
  `if tile["watered_today"]`. Watering is the highest-frequency action in the game, so
  this was the costliest idempotence gate to be missing.
- **`guarded_feed` missed `fed_today`.** The engine returns silently *before* consuming
  the wheat, so a redundant `FEED` burns the turn.
- **`guarded_buy_shed_item` missed the money check.** `_commit_unit` checks
  `farm["money"] < price` before the shed check; shed room alone doesn't make an order
  fillable. Signature gained `money` and `unit_price`.

All three follow F1's exact shape — a second, unrelated field gating an action the guard
didn't inspect. Fixed in the same order F1 was: design table first, then code, then a
rejecting test fixture each. **Re-running the harness afterwards reports zero remaining
gaps** across every guard that exists.

**`FERTILIZE` checked and deliberately left alone.** It has no idempotence gate in the
engine — re-fertilizing is *not* a no-op, it extends `fertilized_until_day` via
`max(current, day + 2)`. The design table now says so explicitly, so nobody "fixes" it
into a wrong rejection later. Its inventory-not-shed check was already correct and
matches `FEED`'s pattern.

**§2.2's guard table was rewritten from source.** It now has 15 rows instead of 7,
covering every action the priority loop uses. Seven of those actions still have **no**
guard implementation (`CARE`, `COLLECT_FERTILIZER`, `DIG`, `PICKUP`, `DROP`/`PLACE`
shed-drop, `SELL`, `BUY_SEED`) — scheduled as G1–G7 in Phase 3's done-means with their
preconditions already re-derived. Left unbuilt deliberately: with no caller, their
signatures would be guesses, and F1 showed the cost of that.

**Verdict: MERGE.** 203 tests pass. No blocking issues remain. Phase 3 is authorized to
begin, carrying G1–G7 and the two informational gaps (F3, F5) forward.

---

## - [x] Phase 3 — Routing and Execution (Layer B)

**Goal:** a farm that stays alive and productive. Not yet a farm that chooses well.

### Scope

- ~~Prerequisite, carried from the Phase 2 review — fix F1 first.~~ **Done, ahead of
  Phase 3, during the Phase 2 review fix-up.** `guarded_harvest` now takes `day` and
  rejects immature one-time crops; `agent-design.md` §2.2 has the maturity row. Phase 3's
  routing loop can call it as-is.
- `agent/routing.py` — the priority-ordered per-unit loop from `agent-design.md` §2.2:
  **feed → water → care → harvest → deliver → plant/build → dig weeds → pass**, with
  loss-avoidance (feed/water/care) strictly outranking value capture.
- Unit-to-region assignment and pathing. Budget note from §2.4: hands spawn on the four
  shed-access tiles at board centre, **including tiles in locked quadrants**, and a hand
  working a far corner loses ~9 of its 24 actions to walking.
- Batching rules that the mechanics force: one `PICKUP WHEAT n` then *n* `FEED` actions
  along a walk, because `FEED` reads the **acting unit's** inventory, never the shed.
- Continuous selling using same-turn `HARVEST → DROP/PLACE → SELL` (§2.2), since
  `shedCapacity` is 100 across **all** items and end-of-day overflow is silently
  discarded.
- ~~**Design and test the Day 0–10 opening build order**~~ **Done ahead of Phase 3, by
  simulation (2026-08-08).** Open Questions 1 and 2 are both resolved and written into
  `agent-design.md` §6.5 (opening) and the new §2.2a (routing/layout); evidence in
  `docs/research/simulation-results.md`. **Implementation still pending — that is this
  phase's job.** What Phase 3 must now build to spec rather than rediscover:
  - **Opening:** `BUY_LAND` is the *first* purchase of the game (day 0, hour 1), before
    any animal; hire 10 hands at hour 0; geese from day 4.
  - **Feed-security gate (correctness, not tuning):** never emit `BUY_ANIMAL` unless
    `shed_wheat + standing_wheat_yield >= 2 × (herd + purchase)`. Adding this rule took
    animal losses from 25–35/episode to 0–3 and reversed the candidate ranking outright.
  - **Layout:** build coops/pastures on the tiles nearest the four shed-access tiles;
    crops fill outward. Worth +15.6 coverage points over a spread board.
  - **Router:** greedy nearest-unclaimed. Do **not** build the zone router (+0.8 coverage
    points for +8.6% cost).
  - **Assignments must persist across turns** (one unit per task, held until done), and
    **feeders must be capped at the number of unfed animals**. Without these, ~2/3 of all
    actions are spent walking and the crew stampedes the shed.

### Non-scope

- **No portfolio targets.** Asset counts are hardcoded fixtures for this phase; choosing
  them adaptively is Phase 4.
- No melon posture table, no land-purchase ROI rule, no endgame liquidation — all Phase 4.
- No search or rollouts.

### Done means

- [~] **Not fully met — measured and documented, not hidden.** A full 720-turn episode
      does **not** run with zero plants/animals lost on every seed, verified by Phase 1
      telemetry (`tests/test_routing.py`, not by inspection). Two real bug classes found
      via full-episode tracing during implementation *were* fixed and now sit at exactly
      zero across a 15-seed sweep: `postcondition_failures` (a same-turn PLANT
      seed-reservation race against the engine's atomic per-crop check, plus two Phase 1
      telemetry false-positive classes at day-boundary turns) and `shed_discard_events`.
      **Two distinct causes, not one — the original blended "economic limit" story was
      wrong and is corrected here.** B1/B2/B3 (below) fixed the routing half; the other
      half is accepted as Phase 4's.

      *Cause 1 — a routing defect (FIXED).* Section 2.2's step-5 `DELIVER` tier was never
      implemented, so harvested wheat stranded in unit inventories where the shed-reading
      feed logic could not see it: 68 turns on seed 3 with animals starving beside 20
      units of undelivered wheat. Now a first-class tier.

      *Cause 2 — end-of-season supply exhaustion (ACCEPTED, Phase 4's).* WHEAT's planting
      cutoff is day 26, so feed production winds down before the season ends on day 29.
      **20 of the 22 remaining animal losses fall on or after day 25**, with zero wheat in
      the shed, in any inventory, or standing harvestable. Because `reward` is money alone
      and a live animal scores nothing at game end, an animal lost on day 27 forfeits only
      its last egg or two — near-costless. The open question is portfolio pacing (how
      large a herd to carry into the final week), not dispatch.

      Measured after the fixes (15 seeds): animal losses **52 → 22** (mean 3.47 → 1.47),
      plant losses **11 → 9**, mean money **$15,082 → $20,086**, clean seeds **2/15 →
      4/15**. `postcondition_failures` and `shed_discard_events` remain **0/15**.
- [x] Silent-no-op count **< 5 per episode**, from *both* counter sources — with one
      clarification found during implementation: `metrics.guard_trips` also counts
      `maxMarketOrdersPerTurn` queue-cap truncation on purpose (agent-design.md §2.2 —
      "record each drop as a guard trip instead of losing it silently on our end too"),
      which is deliberate order deferral, not a wasted unit action, and is *not* what
      this bar is policing. Per-unit action guard trips (the ones this bar is about)
      measured < 5/episode; `collected.postcondition_failures` measured exactly 0 across
      all 15 swept seeds. See `test_seed_1_zero_losses` in `tests/test_routing.py`.
- [x] Zero end-of-day shed discard events — 0/15 seeds swept.
- [x] Idle-turn count is explainable — the board inspector shows units are walking or
      acting, not stalled; no unexplained idle spikes found while debugging.
- [~] Every animal receives `CARE` every day it is alive — **marked `[x]` originally on
      code structure alone (`CARE` sits in tier 3 of `_TIER_ORDER`, ahead of
      `HARVEST`/`BUILD`/`PLANT`); the 2026-08-09 review measured it instead: 48/50
      animal-days cared (96%), 2 missed, on seed 1 — a zero-loss seed.** Close to the bar
      but not the "every animal, every day" the item states. See follow-up N2.
- [x] Geese are harvested at least every other day — `HARVEST` outranks `BUILD`/`PLANT`
      in `_TIER_ORDER` and persists as an assignment until `yield_units` is drained.
      **Measured in the 2026-08-09 review: 0 events of a goose sitting at or above
      `max_held = 4` at a day boundary — no silently discarded eggs.**
- [x] The Day 0–10 build order is written into `agent-design.md` §6.5 (done ahead of
      Phase 3, by simulation, 2026-08-08) and Phase 3 implements it as `default_intent`'s
      placeholder; land purchase order verified by `test_land_purchase_precedes_animal_purchase`.
- [x] Per-turn p95 wall-clock is well under the 1s `actTimeout` locally — measured
      0.4-0.7ms p95 across swept seeds (`test_per_turn_wall_clock_well_under_act_timeout`
      asserts < 50ms, two orders of magnitude below budget).
- [x] ~~**F2, carried from the Phase 2 review.**~~ **Done early** — pulled forward into
      the Phase 2 merge-gate review rather than deferred. `tests/test_constants.py`
      (147 assertions) now verifies every value in `agent/constants.py` against the
      engine, importing the engine's own objects rather than copy-pasting expectations.
      Includes a `test_no_constants_module_value_is_unverified` guard that fails if the
      module grows a new public constant no test covers. **Result: every constant was
      already correct** — no transcription errors found.
- [x] **G1–G7, carried from the Phase 2 merge-gate review: the seven actions that have
      no guard at all.** **Done** — implemented in `agent/actions.py`
      (commit `c7a5095`), 31 new passing+failing fixtures in `tests/test_actions.py`
      (234 total). Re-deriving `PICKUP`/`DROP`/`DIG` independently found one more
      locked-standing-tile gap beyond the original seven; fixed and documented as a
      Phase 3 addendum in `agent-design.md` §2.2. Preconditions implemented, for
      reference:
      - **`CARE`** — occupied animal structure · `cared_today == False`. Priority-loop
        step 3, and §1.4 calls it mandatory daily (2.1x–4.2x multiplier).
      - **`COLLECT_FERTILIZER`** — occupied animal structure · `fertilizer_available
        == True`. Gates the ~$20k–$25k prize in §1.6a.
      - **`DIG`** — `tile is not None` · tile is **not** an occupied animal structure
        (`DIG` cannot remove a placed animal). Priority-loop step 7.
      - **`PICKUP`** — unit shed-adjacent · `shed[item] > 0`. Required by the
        `PICKUP WHEAT n` → *n* × `FEED` batching in §2.2.
      - **`DROP`** / **`PLACE`** (shed-drop mode) — unit shed-adjacent · item in unit
        inventory · shed has room. Priority-loop step 5.
      - **`SELL`** — `shed[item] > 0`. Reads the shed only, never unit inventory.
      - **`BUY_SEED`** — `money >= price`; **no** shed check (seeds bypass the shed).
      These were left unbuilt in Phase 2 deliberately: with no caller, their signatures
      would be guesses, and F1 demonstrated the cost of that (`guarded_harvest` needed a
      `day` parameter that only became obvious once the precondition was known).

### Resolves

- ~~**Open Question 1** — Day 0–10 build order.~~ **Resolved 2026-08-08 by simulation**
  (`agent-design.md` §6.5). Phase 3 implements it; it no longer decides it.
- ~~**Open Question 2** — tile layout.~~ **Resolved 2026-08-08 by the same experiment**
  (`agent-design.md` §2.2a): cluster shed-outward, greedy router. Answered *fully*, not
  partially, and not deferred to Phase 6.

### B1/B2 fix pass (2026-08-09) — both blockers closed, plus a third found while verifying

Implements the fixes the review below specified. **244 tests pass** (was 242).

| | animals lost | plants lost | mean money | clean seeds | 1st-goose worst |
|---|---|---|---|---|---|
| As shipped (buffer=2, no DELIVER) | 52 | 11 | $15,082 | 2/15 | day 9 |
| **After B1+B2+B3** | **22** | **9** | **$20,086** | **4/15** | **day 9** |

`postcondition_failures` **0/15** and `shed_discard_events` **0/15** throughout. Worst
per-turn p95 wall-clock 0.90 ms, against a 1,000 ms `actTimeout`.

- **B1 — `_FEED_DAYS_BUFFER` 2 → 3.** The comment claiming "every value above 2" breaks
  §6.5's day-4 opening is replaced with the values actually tested (2 rejected, 3
  adopted, 4 and 6 rejected). `agent-design.md` §6.5's addendum is corrected too,
  including the point that dropping `standing_wheat_yield` had already changed the other
  side of that formula — so the multiplier was never independently "resolved at 2".
- **B2 — `DELIVER` is now a real tier**, at §2.2's step-5 position (after `HARVEST`,
  before `BUILD`/`PLANT`), in both `_TIER_ORDER` and `_GROWER_TIER_ORDER`. The global
  `feed_still_needed` gate is gone; `_fallback_action` is gone with it, since banking
  carried goods is now the tier's job and a unit reaching the fallback is genuinely idle.
  Ordering does the work the old gate tried to do: `FEED` outranks `DELIVER`, so a unit
  that *is* feeding keeps its wheat and a unit that is not banks it. `DELIVER` uses
  `PLACE`, never `DROP` — re-derived from `_apply_unit_action`, whose `DROP` branch runs
  `del inv[item]` unconditionally and destroys anything that will not fit, while `PLACE`
  clamps to available room. Guarded by two new tests, one structural and one behavioural
  (the stranded-wheat signature, now 0 turns).
- **B3 — a bootstrap deadlock, found *because* B2 landed, fixed here.** `_sell_orders`
  sized the wheat reserve to the *current* herd, but `feedable_herd_growth` will not
  approve a purchase until the shed holds `buffer × (herd + 1)`. At herd 0 the reserve
  pinned the shed at 1 unit, the gate read `1 // 3 == 0`, and no animal was ever bought —
  a closed loop, measured on seed 1 as shed wheat stuck at exactly 1 for 13 straight days
  with the first goose slipping to **day 26**. The conflict predates this phase; the
  stranded-wheat bug was masking it, because wheat held in inventory is invisible to
  `_sell_orders` and so drifted past the gate by accident. The reserve now covers one
  animal beyond the current herd while the intent still wants more. **This is why the
  first B1+B2 sweep read "0 losses, 15/15 clean": the herd had collapsed to 1–5 animals,
  so there was almost nothing left to lose. That result was an artifact, not a success,
  and is recorded here rather than reported as one.**

**Follow-ups N1–N6 from the review, tracked:**

- [x] **N1** — `routing.py` claimed a shed-geometry parity test that did not exist.
      **Closed by writing it** (`test_shed_geometry_matches_the_engine`), importing the
      engine's own `_shed_access_tiles`/`_is_shed_adjacent` rather than copy-pasting
      expectations, same approach as `tests/test_constants.py`.
- [x] **N2** — "CARE every day" checkbox corrected from `[x]` to `[~]` with its measured
      96% (48/50 animal-days).
- [ ] **N3 — Phase 4.** `_sell_orders` applies `floor = 1` from `_LIQUIDATION_DAY` (day
      25, §2.5-resolved) directly, bypassing `DayIntent`. Not an invented strategy, but it
      is Layer B deciding something Layer A owns. Fold into `portfolio.py`'s intent when
      that exists.
- [ ] **N4 — latent, documented, deliberately not "fixed".** `guarded_drop`'s
      `shed_has_room` only checks for one free slot, but the engine's `DROP` destroys all
      inventory it cannot fit. `routing.py` never calls it (`DELIVER` uses `PLACE`), so
      hardening a path nothing uses would be defensive noise. Worth splitting §2.2's
      combined `PLACE (shed drop) / DROP` row before anything does call it — two ops,
      materially different failure modes, the same reason Phase 2 split the
      `WATER`/`HARVEST`/`FERTILIZE` row.
- [ ] **N5 — latent, documented.** `guarded_sell` and `guarded_place_shed_drop` do not
      validate `n > 0`, which `_parse_order` rejects. Every current caller filters first.
- [ ] **N6 — Phase 6.** `metrics` is the one object `route_turn` mutates (`farm`,
      `private` and the input `RouterState` are all left untouched — verified). A rollout
      planner must pass a throwaway `EpisodeMetrics` per discarded branch or health
      counters absorb hypothetical actions.

### Review outcome (2026-08-09) — **DO NOT MERGE YET: two blocking findings**

> **Status: B1 and B2 both closed by the fix pass above (plus B3, found while
> re-verifying). Kept unedited below as the record of what was found and why.**

Full-diff review against `master`, with every load-bearing claim re-derived from engine
source rather than taken from the implementation report. **242 tests pass; nothing is
broken.** Both blocking findings are small and cheap to fix, but both would have Phase 4
inherit a *false* problem statement, which is the F1 failure mode exactly — a wrong claim
recorded in a design doc that downstream code then faithfully implements.

**B1 — `_FEED_DAYS_BUFFER = 3` was rejected on evidence that never tested it, and the
rejection is measurably wrong.** `agent/routing.py:74-85` states "every value above 2
delayed the very first goose purchase well past §6.5's resolved 'day 4 onward'" — but the
evidence cited is only for buffer=4 and buffer=6. Measured here across all 15 seeds,
buffer=3 leaves the opening **byte-identical**:

| | animals lost | plants lost | mean money | first-goose day, seeds 1-15 |
|---|---|---|---|---|
| buffer=2 (as shipped) | **52** | **11** | **$15,082** | `[9,4,7,4,9,4,4,4,4,4,4,4,4,4,4]` |
| buffer=3 | **28** | **6** | **$17,798** | `[9,4,7,4,9,4,4,4,4,4,4,4,4,4,4]` — *identical* |

That is a 46% cut in animal losses and +18% money for **zero** cost to the resolved
opening. The reasoning behind keeping 2 is also internally inconsistent: this phase
already (correctly — see B-verified below) removed §6.5's `standing_wheat_yield` capacity
term, which makes the gate strictly *tighter* than §6.5 specified. Treating the multiplier
as untouchable while having already changed the other side of the same formula does not
hold together. §6.5's resolved decision is the *rule* (`capacity >= N x herd`); N is a
parameter of a formula this phase already altered.

**B2 — §2.2's step-5 "Deliver" tier is not implemented, and the module docstring claims it
is.** `_TIER_ORDER` (`routing.py:36`) has no `DELIVER` entry, yet `routing.py:3-4` says it
implements the "feed -> water -> care -> harvest -> **deliver** -> plant/build -> dig"
loop. Delivery happens only inside `_fallback_action`, reached *only* when a unit has no
assignment — and there it is gated by a **global** `feed_still_needed` check
(`routing.py:554-558`) applied to a unit that by definition has no FEED task. The result is
a deadlock: measured 68 turns on seed 3 where a unit held WHEAT, emitted `PASS`, and
animals were unfed — while the `FEED`-assigned units *also* `PASS`ed because the shed was
empty (`routing.py:600`). Harvested wheat has no priority-tier path back to the shed.
Making the fallback bank what it carries recovers 8 animal-deaths and +$437 mean money on
its own. This is a **silent** deviation from a resolved §2.2 decision — the phase brief
asked for deviations to be flagged, not made quietly.

**Combined, B1 + B2 measured: animals lost 52 -> 26, plants 11 -> 6, mean money
$15,082 -> $17,872, clean seeds 2/15 -> 6/15**, with `postcondition_failures` and
`shed_discard_events` still 0/15.

**Consequence for the `[~]` Done Means item:** its *direction* was honest (it did not
claim a pass), but its *diagnosis* was wrong. The residual is **not** purely "§6.5's 2-day
buffer vs bursty wheat, needs Phase 4 pacing." Per-death tracing shows two distinct
populations: seeds 6/14 die with `max_shed_wheat=0, max_carried=0, max_harvestable=0` —
genuinely supply-limited, correctly Phase 4's problem; seed 3 dies with **20 wheat sitting
in unit inventories** — a Phase 3 routing defect (B2). Conflating them understated what
Phase 3 can still fix.

**Non-blocking follow-ups** (fix here or carry into Phase 4, developer's call):

- **N1.** `routing.py:107-109` claims `tests/test_routing.py` "asserts parity with the
  engine's own `_shed_access_tiles`". **No such test exists.** The geometry itself was
  re-derived here and *is* byte-identical to the engine, so there is no correctness
  impact — but the claimed guard against future drift is absent. Either write the test or
  drop the claim.
- **N2.** Done-means "Every animal receives `CARE` every day it is alive" is marked `[x]`
  but was justified by code structure, not measured. Measured: **48/50 animal-days (96%),
  2 missed** on seed 1 (a zero-loss seed). Downgrade to `[~]` with the number.
- **N3.** `_sell_orders` (`routing.py:757`) applies `floor = 1 if day >= _LIQUIDATION_DAY`,
  overriding `DayIntent`. Day 25 is §2.5-resolved so this invents no strategy, but it
  bypasses the `DayIntent` boundary Phase 4 is meant to build against. Move into
  `default_intent`.
- **N4.** `guarded_drop`'s `shed_has_room` only checks for **one** free slot, but the
  engine's `DROP` destroys all inventory it cannot fit (`kaggriculture.py:339`, `del
  inv[item]` is unconditional — re-verified). Partial loss remains possible. `routing.py`
  never calls it (it uses `PLACE`, which is per-item and safe — a good choice), so this is
  latent, not live. Worth splitting §2.2's combined `PLACE (shed drop) / DROP` row for the
  same reason Phase 2 split the `WATER`/`HARVEST`/`FERTILIZE` row: two ops, materially
  different failure modes.
- **N5.** `guarded_sell` and `guarded_place_shed_drop` do not validate `n > 0`, which
  `_parse_order` rejects. Every current caller filters first, so no live bug.
- **N6.** `metrics` is the one object `route_turn` mutates. Phase 6 must pass a throwaway
  `EpisodeMetrics` per discarded rollout branch or health counters absorb hypothetical
  actions. Not a defect — noted so it is not discovered late.

**Verified correct — checks that passed, listed so they are not re-litigated:**

- **Guard re-derivation (done independently, not taken from the report).** `DROP`, `SELL`,
  `BUY_SEED`, `PLACE` (shed-drop), `DIG`, `PICKUP` and the LOCKED-tile rule were all
  re-derived from `_apply_unit_action` / `_commit_unit` / `_parse_order`. All correct. The
  `DROP`-destroys-goods claim is real. `BUY_SEED` genuinely has no shed check while
  `BUY_PRODUCT`/`BUY_ANIMAL` do. `SELL` reads the shed only. The LOCKED addendum's
  reasoning — only `PICKUP`/`DROP`/`DIG` needed it, because every other guard's positive
  check already requires `isinstance(tile, dict)` — is sound.
- **Guard table row count is correctly 15, not 16.** G1-G7 were *documented* as rows in
  Phase 2's merge-gate rewrite and *implemented* here; the LOCKED finding was folded into
  the three affected rows plus a prose addendum rather than added as a row. All 8 new
  guards have both passing and rejecting fixtures (`care` 4, `collect_fertilizer` 3, `dig`
  7, `pickup` 4, `drop` 10, `place_shed_drop` 4, `sell` 2, `buy_seed` 2).
- **`feedable_herd_growth` dropping `standing_wheat_yield` is genuinely the correct fix,
  not a convenient one.** Re-derived: `_apply_unit_action`'s FEED branch is
  `_inv_take(inv, "WHEAT", 1)` — the acting unit's inventory only. The sole paths into
  inventory are `PICKUP` (from shed) and `HARVEST`. Standing `yield_units` is unreachable
  by `FEED` without a `HARVEST`+`DROP` round trip. Correctly flagged in the §6.5 addendum
  rather than changed silently.
- **`RouterState` really is replayable** (the report's claim, verified directly):
  `route_turn` mutates neither `farm`, `private`, nor the input `RouterState`; every guard
  is read-only; `plant_reserved` is per-call. Phase 6 can branch on a copied state safely,
  subject to N6.
- **Board geometry** `shed_access_tiles` / `shed_centre` is byte-identical to the engine's
  `_shed_access_tiles`.
- **Goose harvest cadence genuinely met:** 0 events of a goose at/above `max_held` at a day
  boundary — no silently discarded eggs.
- **Non-scope held.** No §1.8 melon-posture table, no land ROI rule, no rollouts. Asset
  counts are hardcoded fixtures, which Phase 3's non-scope explicitly permits.
  `DayIntent` is a clean Layer A/B seam apart from N3.

### Review before authorizing Phase 4

**Three passes, all done. Verdict: MERGE. Phase 4 authorized (2026-08-09).**

Pass 1 approved Phase 2's carry-over work and found the phase implementable. Pass 2
(full diff re-review, every claim re-derived from engine source) returned it with B1 and
B2. Pass 3 (short confirmation) verified the fixes:

- **B3's formula is structurally consistent, not coincidentally compatible.**
  `_sell_orders`' reserve is `_FEED_DAYS_BUFFER × (herd + 1) + _PICKUP_BATCH`;
  `feedable_herd_growth` approves a purchase at `_FEED_DAYS_BUFFER × (herd + 1)`. The
  reserve is the gate threshold plus the already-documented same-turn `PICKUP` margin —
  identical base term, verified to hold at every herd size 0–8. The herd=0 bootstrap
  case that originally deadlocked is now correct: the gate fires at 3 shed wheat and the
  reserve retains up to 4, so a fresh farm can afford its *first* goose.
- **N1 and N2 genuinely closed.** `test_shed_geometry_matches_the_engine` exists, passes,
  and imports the engine's own `_shed_access_tiles`/`_is_shed_adjacent` — so
  `routing.py`'s long-standing comment claiming that parity test is now true. The CARE
  done-means item reads `[~]` with its measured 48/50 (96%).
- **Health metrics hold after B3**, not just before it: `postcondition_failures` **0/15**
  and `shed_discard_events` **0/15** re-measured on the final code.
- **No dependency-direction violation.** `routing.py` imports only `actions`,
  `constants`, `market`, `state`, `telemetry`; no engine imports anywhere under `agent/`;
  no cycles.
- **`uv run pytest`: 245 passed.**

Two pre-existing §2.2-versus-code ordering deviations were found and **documented rather
than changed** (both have sound reasons and neither is a correctness issue):
`COLLECT_FERTILIZER` is a tier that §2.2's list predates (it comes from §1.6a), and `DIG`
runs before plant/build because it *produces* the empty tiles those tiers consume. Noted
inline in §2.2 so they do not read as drift later.

The herd-size inheritance was the one item this pass found genuinely under-stated: it was
recorded only in Phase 3's own review notes and in `state.md` (which is overwritten each
update), where a Phase 4 implementer would not reliably meet it. It now sits in **Phase
4's Scope section**, next to the §1.6 target counts it qualifies.

---

## - [x] Phase 3.5 — Land-Purchase Retry (assignment-order fix built but deferred)

**Done. Confirmation review passed 2026-08-10 — approved for merge.** Branch
`phase-3-5-assignment-order-fix`. **248 passed, 1 skipped.**

The review confirmed all six finalization items landed as described (land-target comment
carrying both measurement configurations, the end-to-end no-op test, Phase 4's
do-not-inherit handoff with a resolving pointer from the skipped test, `CLAUDE.md` rule 7
plus the §2.1a annotation, `_hire_orders` under Known Risks marked unmeasured, and
`.claude/` gitignored), with a clean tree, a clean dependency direction, and no
outstanding issues.

Scoped from the §2.4a diagnosis as two fixes. **One shipped; the other is built, measured,
and deliberately withheld** — implementing it revealed the diagnosis had over-generalised,
which is recorded in `agent-design.md` §2.4b rather than worked around.

### What shipped: land-purchase retry

`DayIntent.buy_land: bool` → **`DayIntent.land_target: int`** (quadrants wanted, including
the starting one). `_land_orders` buys while below target and affordable, so an attempt
deferred for lack of funds is retried on a later turn instead of abandoned. The §2.4a
failure — day-10 `BUY_LAND` meeting $165 against $2,000, never retried, farm capped at 50
tiles while money reached $14,555 a day later — cannot recur: a standing quantity cannot
be missed the way a schedule can.

**`_LAND_TARGET_QUADRANTS = 2`, not the 3 §6.5's prose describes** — a measured choice.
The retry makes the 3rd quadrant reachable for the first time, and reaching it *loses*
$900 (`pass`) / $862 (mirror) with plant losses rising 0.00 → 0.50, consistent with
§2.4a's finding that buying all four loses ~$5,000. Phase 4 owns this number; note the
tradeoff if revisited (target 3 costs the money above but loses **fewer** animals,
0.75/episode against 2.38).

### What did not ship, and why: the assignment-order fix

Built and measured: a two-pass `refresh_assignments` where pass 1 accepts only a pick the
unit is already standing on. Raises plants watered by their own planter from **46.7% to
100.0%**. But its sign depends on the `DayIntent` it runs under (8 seeds, vs `pass`):

| `DayIntent` | unfixed | with fix |
|---|---|---|
| `default_intent` — **ships today** | **$23,388**, 0.50 animals lost | $21,414, 3.00 lost, 3/8 seeds |
| P2 × M2 — **Phase 4's policy, not shipped** | $35,552, 1.88 lost | **$40,464**, 7/8 seeds |

The narrow patch used during diagnosis behaves the same way (−$4,956 / +$3,737), so this
is the *intent* varying, not the fix's breadth. §2.4a's "+11%, take it before Phase 4" was
measured only under P2 × M2. **Applying it today would make today's agent worse**, so it
is held for Phase 4 and its regression test is skipped with that reason recorded.

### Done means

- [x] Land retry implemented as a standing quantity; `_land_orders` retries until target
      or affordability stops it.
- [x] Regression test: a purchase that fails for insufficient funds is retried on a later
      day and succeeds, and stops once the target is met.
- [x] Regression test for the assignment-order fix, **verified to discriminate** (fails
      against the shipped single-pass loop, passes against the two-pass version) and
      skipped with the conditional-benefit reason.
- [x] Full suite green: 247 passed, 1 skipped. Health gate clean — `postcondition_failures`
      and `shed_discard_events` 0 across all sweep arms.
- [x] Shipped behaviour is **neutral-to-identical** on the reference seeds: the land
      target lands on the same 2 quadrants the old code achieved, so no Phase 3 result
      moved. Backed by an explicit end-to-end test
      (`test_land_retry_reproduces_the_old_outcome_rather_than_a_new_one`), not just a
      measurement quoted in a report -- it drives a real episode and asserts both the
      final quadrant count and that exactly one `BUY_LAND` was issued.
- [x] `_LAND_TARGET_QUADRANTS = 2` justified **in the code**, with both measurement
      configurations recorded at the definition (CLAUDE.md rule 7). Re-measuring under
      the shipped `default_intent` during finalization found the case ~10x stronger than
      the P2 x M2 figures first cited (-$7,520 / -$10,205 rather than -$900 / -$862, and
      target 3 breaks the health gate against a mirror opponent). The earlier
      single-configuration comment understated it by an order of magnitude -- logged as
      the first application of rule 7 to this project's own work.
- [x] The deferred assignment-order fix is **formally owned by Phase 4**, with an
      explicit instruction not to inherit the $4,912 figure, and the skipped test points
      back at that scope note so it cannot become an orphaned mystery.
- [x] `_hire_orders`'s same-shaped affordability risk tracked under **Known Risks**, not
      left in session notes.
- [x] CLAUDE.md gained **rule 7** (state the measurement configuration; two
      configurations before shipping), written from this phase and the Phase 4
      stale-harness near-miss.
- [x] `.claude/` gitignored -- local agent settings, same treatment as `.venv/`.

### Non-scope (held)

- `_LAST_PLANTING_HOUR` untouched at 9 — raising it was measured harmful in §2.4a.
- No generalisation to proximity-ordered global assignment (Phase 6).
- No melon, hand-hiring or animal-purchase changes. **One similar risk noticed and
  deliberately not fixed:** `_hire_orders` also stops early on affordability
  (`if money < cost: break`) and only runs at `hour == 0`, so a cash-poor hour 0 yields
  fewer hands for that whole day with no retry later in the day. Unlike land this
  self-corrects daily, so it is flagged, not fixed.

## - [x] Phase 4 — Portfolio Layer (Layer A) and v1 Completion

**Goal:** v1 is feature-complete per `agent-design.md` §3.1 and clears the absolute
economic gate.

### Scope

- `agent/portfolio.py` — Layer A per `agent-design.md` §2.1, running once per day at
  `hour == 0` plus cheap event triggers. **Must be a pure function of state**, with no
  accumulated history that cannot be reconstructed from an observation — Phase 6 replays
  it inside rollouts.
  - Target asset counts from §1.6: ~15–17 wheat tiles, ~10–15 melon tiles, 1–2 sheep,
    zero cow/tomato/strawberry. **Geese: ask for 20, expect ~5 — see §2.1a and the
    resolved note below.**

    > **Herd pacing — RESOLVED by simulation 2026-08-09, before implementation.** The
    > question Phase 3 handed over ("herd settles at 3–8 against §1.6's ~20; pace it
    > against wheat throughput") has been answered, and the answer is **not** the one the
    > handover assumed. 256 full seasons (4 pacing × 4 melon × 8 seeds × 2 opponents)
    > found that **no pacing policy changes the herd at all** — it lands at 4.3–5.6 in
    > every cell whether you ask for 20 or 12, and whether you commit 18, 22 or 26 wheat
    > tiles. Widening `routing.py`'s wheat sell-reserve was tested separately and is a
    > **null result** (4.4 → 5.7 geese, money inside the noise), so **do not extend
    > `DayIntent` with a feed-reserve field.**
    >
    > **Implement: ask for 20 geese from day 4, let `feedable_herd_growth` be the only
    > brake, pre-commit no extra wheat.** That policy wins both opponent arms ($31,465 /
    > $25,326). Capping the target at a "realistic" 12 is the *worst* option tested — it
    > buys nothing and forfeits the ask. Call `routing.feedable_herd_growth`, do not
    > re-derive it.
    >
    > Two corrections to the handover's expectations: better pacing does **not** reduce
    > the day-25+ starvation (that is driven by melon posture — `lost≥25` falls 5.62 →
    > 0.38 under the winning melon rule), and the ~5-goose ceiling is **not** Layer A's
    > to fix — the crew is 31.7% idle, so it is a dispatch/search problem. See
    > `docs/research/simulation-results-phase4.md` §Findings 4 and 5.
  - **Melon second cycle — RESOLVED 2026-08-09 (Open Question 3).** Always replant a full
    15-tile second cycle once the first frees its tiles; **do not** gate on market
    headroom (that rule is inert vs `pass` and costs $3,476 vs a real melon competitor)
    and do not half-size it. Worth +$5,983 / +$3,539. `routing.planting_cutoff_passed`
    already enforces the day-18 deadline, so Layer A needs no deadline logic. See §1.7.
  - `BUY_LAND` timing — the question is *when*, gated on having the hands to care for the
    new tiles. **Phase 3.5 shipped the mechanism** (`DayIntent.land_target`, a standing
    quantity that retries rather than a flag on a fixed day); Phase 4 owns the *number*.
  - **Own Phase 3.5's deferred assignment-order fix — and re-measure it, do not inherit
    its number.** The fix (a two-pass `refresh_assignments` where pass 1 accepts only a
    pick the unit already stands on) is built, measured and covered by a regression test
    that is currently skipped. It raises plants watered by their own planter from 46.7%
    to 100.0%.

    **The $4,912 figure from Phase 3.5's diagnosis must not be assumed or carried
    forward.** That number was measured under `sim_phase4_portfolio.py`'s P2 × M2 draft
    policy; under the `default_intent` shipping at the time it was **−$1,974 with animal
    losses tripled**. Same code, opposite sign, decided entirely by the intent. Phase 4
    replaces `default_intent` outright, so **neither prior measurement describes the
    configuration this phase will actually ship.**

    Required before landing it (CLAUDE.md rule 7): re-measure under **`default_intent`
    as it exists once `portfolio.py` is built** — i.e. the real Layer A, not the Phase 3
    placeholder and not the P2 × M2 research stand-in — plus one other configuration, 8+
    seeds, both opponents. Land it only if that measurement supports it; then un-skip
    `tests/test_routing.py::test_unit_standing_on_a_task_keeps_it_against_a_lower_indexed_distant_unit`
    (whose skip reason points back here). If it does not support it, record the null and
    leave the fix out — it is not owed a merge. Detail: `agent-design.md` §2.4b.

    > **Corrected 2026-08-10 by measurement (`agent-design.md` §2.4a).** "All three
    > quadrants pay for themselves" is **not** currently true. Buying land whenever
    > affordable reaches 100 tiles and **loses ~$5,000** ($35,552 → $30,466 vs `pass`;
    > $27,071 → $21,287 vs mirror) while moving the herd only 4.4 → 4.5 — the crew cannot
    > work the tiles it already has (~48% of actions are movement). Land pays for itself
    > only once crew throughput improves; treat the third quadrant as **not justified in
    > v1** unless measurement says otherwise.
    >
    > Separately, a real Layer A bug this surfaced: expressing land intent as a **fixed
    > day-list** silently fails. The experiments' day-10 `BUY_LAND` hit $165 against a
    > $2,000 price and was never retried, capping the farm at 50 tiles all season — money
    > reached $14,555 one day later. Express land intent as *"buy when affordable and
    > capacity justifies it"*, never as a fixed day.
  - Hire count (~10/day, $143 for 240 extra actions; the fib curve turns sharply past 12;
    `HIRE` is a market order so at most 10 fit in one turn).
  - Melon posture table from §1.8, driven by melon tile counts in `farms[opp]["tiles"]`.
  - Endgame rules from §2.5: per-crop planting cutoff derived from `first_yield_day`, and
    premium liquidation front-running from ~day 25. **No money-comparison risk dial** —
    `farms[opp]["money"]` excludes their hidden shed.
- **Fertilizer collection — a design amendment, not an optional extra.** Verified against
  the engine while writing this plan: `_daily_refresh_animals` sets
  `tile["fertilizer_available"] = True` **unconditionally for every surviving animal,
  every day** (`kaggriculture.py:809`) — no `CARE` required, contrary to the tile-schema
  note in `kaggriculture-how-to-play.md`. `COLLECT_FERTILIZER` adds 1 to the acting
  unit's inventory for one action while the unit is already standing on the animal for
  `FEED`/`CARE`/`HARVEST`.

  | Fertilizer units sold | 50 | 100 | 200 | 300 | 400 | 500 |
  |---|---|---|---|---|---|---|
  | Cumulative revenue | $4,755 | $9,010 | $16,020 | **$21,030** | $24,040 | $25,052 |
  | Marginal price | $90 | $80 | $60 | $40 | $20 | $1 |

  A 20-animal farm generates ~20/day, ~500/season. **493 units reach the $1 floor**, and
  no shop or town-center demand ever drains fertilizer inventory (`TOWN_CENTER_PRODUCTS`
  excludes it; no `SHOPS` entry demands it) — so the glut is permanent within a season
  and the 493-unit headroom is **shared with the opponent**, exactly like melon. Treat it
  as a third bounded prize worth ~$20k–$25k: collect on every animal visit, sell
  continuously and early, and add it to `agent-design.md` §1.6's portfolio table.

### Non-scope

- No search, no rollouts, no `planner.py`.
- No Kaggle CLI work or submission — Phase 5.
- Do not tune for the head-to-head-vs-v1 gate; v1 *is* the baseline that gate is measured
  against.

### Done means

Measured over **20 episodes vs `starter` and 20 vs `random`**, driving `main.py` through
the real submission path. CLAUDE.md rule 7 configuration: `agent/portfolio.py` as shipped
in Phase 4, driving `agent/routing.py`; seeds 1-20. Harness:
`docs/research/sim_phase4_acceptance.py`.

- [x] **Final money ≥ $25,000 vs. `starter`** — **mean $40,065, 20/20 episodes above the
      gate, min $35,975, max $48,828.** vs `random`: mean $40,261. Record 20W-0L-0T in both.
- [x] `env.run(["main.py", "random"])` and `env.run(["main.py", "starter"])` run clean.
- [x] No `actTimeout` violations — worst p95 **0.97 ms**, worst single turn **111.8 ms**,
      against a 1,000 ms budget.
- [~] Silent-no-op count near zero; zero plant/animal losses; zero shed discards.
      **Three of four met and one is not, reported rather than averaged away:**
      `silent_no_ops` **0**, `shed_discard_events` **0**, and **plant losses 0** across all
      40 episodes — Phase 3's plant residual is gone, because the assignment-order fix
      takes plants watered by their own planter from 46.9% to 100%. **Animal losses are
      57 across 20 episodes (2.85/episode), up from Phase 3's 1.47.** The farm now runs a
      larger, faster-turning operation for roughly double the money. Money is the scoring
      function and this is a knowing trade, but it is a trade.

      > **Cause corrected 2026-08-11 by the merge review (finding R1).** This item
      > originally attributed the bulk to "end-of-season starvation after wheat's day-26
      > cutoff". The *timing* holds — 100% of the 57 deaths fall on day ≥ 23 and 84% on
      > day ≥ 25 — and so does the important safety check: **not one death involved
      > stranded or undelivered wheat**, so this is not a recurrence of Phase 3's B2. But
      > the day-26 planting cutoff is not the mechanism. See R1 below.
- [x] Fertilizer collected on essentially every animal-visit turn — **88% of all units the
      herd made available** (87 of ~98 per episode) were banked. An earlier version of this
      metric reported 7.3% and was wrong: it asked "did the unit collect on this visit?",
      but a unit acts once per turn, so one that is feeding is doing the higher-priority
      job, not missing fertilizer.
- [x] `main.py`/bundle under 100 MiB — **120.1 KiB** (`main.py` + `agent/*.py`).
- [x] `portfolio.py` purity verified by test — `tests/test_portfolio.py` asserts identical
      state gives an identical intent, that a separately-constructed identical state agrees
      (ruling out module-level history), that `decide` mutates nothing it is given, and
      that out-of-order calls carry nothing across.
- [x] Results across ≥20 episodes recorded in `run_log.jsonl` (40 rows); §1.9 and §5.3
      updated with the measured numbers. **§1.9's egg line was ~8x off** — 900 units
      modelled against 110 measured — and the model's $55-73k net against $40,065 actual.
- [x] Assignment-order fix re-measurement documented — **landed, with its own evidence.**
      Re-measured under `portfolio.decide` (8 seeds, both opponents): **+$4,912 vs `pass`,
      +$4,431 vs mirror, 7/8 seeds each**, self-watered 46.9% → 100.0%, health gate clean.
      Neither of Phase 3.5's figures was inherited. Animal losses move 1.88 → 2.38 vs
      `pass` and 3.00 → 2.38 vs mirror — worse in one arm, better in the other.

### Also closed here

- **N3 (Layer A/B seam).** `routing._sell_orders` used to override the intent with its own
  `day >= 25` liquidation rule, so Layer B outvoted Layer A on a portfolio decision. The
  schedule now lives in `portfolio._sell_floor`; Layer B uses the floor it is handed.
  `tests/test_portfolio.py` asserts `_LIQUIDATION_DAY` no longer appears in `_sell_orders`.

### Known gaps recorded, not silently carried

- **§1.8's melon posture — corrected 2026-08-11 by the merge review (finding R2). The
  *floor* is live and load-bearing; only the opponent-driven *variation* of it is
  inert.** The original note said the floor "never bites because the farm never holds
  enough at once". That inverts the mechanism and is wrong: binding is
  `market.max_units_above_price(inventory, floor) < held`, and the cap collapses as the
  **shared market** fills, not as our holdings grow. Measured over 4 mirror self-play
  seasons, the melon floor **capped the sell below holdings on 201 turns**, at its
  tightest 14 units below what the shed held. (Re-derivation: cap at floor 120 is 115
  units when melon inventory sits at `I0`, but only **15** once 100 units have gone into
  the market — which is exactly the contested case.) It reads inert against
  `starter`/`random` only because those opponents sell no melon.
  **Do not delete this floor as dead code** — against a real melon competitor it is what
  stops the agent dumping into a crash, which is §2.5's whole point.
  What genuinely *is* inert: the posture **variation**. Across those same seasons the
  posture floor never produced a different sell quantity than a fixed 120 would have
  (0 turns), and **row 3 (16+ opponent tiles) never fires at all** — peak observed
  opponent melon commitment is 12 tiles, because both agents target 15 and sustain ~12.
  So the melon *tile target* never drops to 8 either. §6.3's "melon-race dynamics
  unvalidated" therefore remains open, and rows 2–3 of §1.8 are still unexercised.
- **§1.6's "1-2 sheep" is unrealised** — 2 sheep are bought but only ~2 wool units sell
  per episode, because the season ends before wool accumulates. Worth revisiting on its
  own evidence rather than assumed.

### Resolves

- ~~**Open Question 3** — whether a second melon cycle is ever correct, or whether the
  season-long 158-unit ceiling makes it dead capital.~~ **RESOLVED 2026-08-09 by
  simulation, ahead of implementation** (`agent-design.md` §1.7): yes — always replant a
  full second cycle, never gate it on market headroom. The 158-unit ceiling is not
  binding because the first cycle delivers ~44 units, not the ~90–100 §1.7 sized for.
- ~~**Herd growth pacing**, handed over from Phase 3.~~ **RESOLVED 2026-08-09**
  (`agent-design.md` §2.1a): ask for 20 from day 4, feed gate the only brake, no wheat
  pre-commitment. No pacing policy moves the realised herd; the ~5 ceiling is a Layer B/C
  problem, and extending `DayIntent` with a feed-reserve field is a tested null result.

Both were resolved by the same 256-episode factorial — they interact, and resolving them
sequentially would have picked the wrong pacing policy (the ranking flips depending on
melon posture). Evidence: `docs/research/simulation-results-phase4.md`.

### Review outcome (2026-08-11) — **APPROVED FOR MERGE. Phase 5 authorized.**

Fresh-context merge review. Every load-bearing claim was re-derived from this review's
own runs rather than taken from the implementation report, per the standing practice that
produced F1, B1/B2 and §2.4b.

**Re-derived and confirmed — recorded so they are not re-litigated:**

| Claim | Re-derivation | Result |
|---|---|---|
| $25,000 gate, 20 eps vs `starter` | fresh `env.run(["main.py","starter"])`, seeds 1-20 | **mean $40,065, min $35,975, max $48,828, 20/20 above gate** — exact match, and matches all 40 raw `run_log.jsonl` rows |
| vs `random` | same | mean $40,168 this run vs $40,261 reported (`random` is not seed-stable); 20/20, 20W |
| Health gate | telemetry over the same 40 episodes | `silent_no_ops` **0**, `shed_discard_events` **0**, `plants_lost_unwatered` **0** |
| Assignment-order fix | **master's single-pass loop restored** as the baseline, under `portfolio.decide`, 8 seeds, both opponents | **+$4,912 vs `pass`, +$4,431 vs mirror, 7/8 seeds each, self-watered 46.9% → 100.0%**, postcondition failures and discards 0 — reproduces to the dollar |
| `_LAND_TARGET_QUADRANTS = 2` | final `unlocked_quadrants` in all 20 episodes | **2 in 20/20**. Not silently raised |
| `_hire_orders` | diff + Known Risks | untouched by this phase (`hire_hands` is still a flat 10), still tracked as unmeasured. Correctly **not** claimed as incidentally fixed |
| N3 | source | `_LIQUIDATION_DAY` is gone from `routing._sell_orders`; the schedule lives in `portfolio._sell_floor`; nothing else in `routing.py` overrides `intent.sell_floor` |
| Layer A purity | four direct probes, not the test's word | mutating a returned intent does not leak into module state; identical results across 19 real mid-episode states in shuffled order; `decide` mutates nothing it is handed |
| Endgame liquidation | final shed + unit inventories, 8 seeds | **zero** egg / melon / wool / fertilizer left unsold. §2.5 rule 2 is working |
| Dependency direction | imports | `portfolio → {constants, routing, state}`; `routing` does not import `portfolio`; no cycles; `planner.py` still a docstring-only stub |
| Non-scope | diff | no `planner.py`, no rollouts, no Kaggle CLI, `pyproject.toml`/`uv.lock` untouched |
| Bundle | `ls` + real `tar -czf` | `main.py` + `agent/*.py` = **120.1 KiB**; the actual Phase 5 tarball is **91.8 KiB**. Both far under 100 MiB |
| Timing | `env.logs` durations, all 40 episodes | worst single turn **111.8 ms** is a genuine max, not an average; an independent 20-episode re-run peaked at 89.0 ms. p95 is ~1 ms, so these are OS-scheduling outliers, not systematic cost |
| Full suite | `uv run pytest` | **262 passed** |
| Phase 5 validation shape | `env.run(["main.py","main.py"])` | both agents `DONE`, no stderr, $35,234 / $37,413 — de-risks the Validation Episode ahead of submission |

**Three recorded diagnoses did not survive tracing. None changes a shipping decision;
all three are corrected in place, because a wrong claim in a design doc that later code
faithfully implements is this project's most expensive failure mode.**

- **R1 — the animal-loss regression is real and late-season, but the stated cause is
  wrong.** Confirmed first: all 57 deaths fall on day ≥ 23 (84% on day ≥ 25) and **not
  one** of them has stranded or undelivered wheat anywhere in the two days before it, so
  this is *not* a recurrence of Phase 3's B2 and not a dispatch failure. But
  "end-of-season starvation after wheat's day-26 planting cutoff" is not the mechanism.
  Day-by-day tracing of an affected seed shows the shed hits zero wheat on **day 24**,
  two days before the cutoff can bite, with wheat still being planted on days 24-27. What
  actually happens: the herd reaches 6-7 while sustained wheat throughput is ~4 units/day
  from the 4-6 wheat tiles the crew keeps standing against a 16-tile target, so the farm
  runs a permanent feed deficit for the last week. **`feedable_herd_growth` tests a shed
  *stock* (`_FEED_DAYS_BUFFER × (herd + 1)`), never a *flow*.** Phase 4's assignment-order
  fix raised throughput enough to bank a 16-unit stock across days 17-21, and the gate
  converts that stock into animals whose ongoing demand production cannot cover.
  Two corollaries: a goose bought after ~day 25 cannot produce at all (`first_yield_day`
  4), and animals occasionally end the episode unplaced in the shed (one seed finished
  holding 2 GOOSE + 2 SHEEP = $1,600 of capital scoring zero). A same-shape corrective was
  measured — stop buying animals from day 22 — and is worth **+$364 vs `pass` / +$454 vs
  mirror with animal losses unchanged at 2.38/episode**, which confirms the losses are a
  *flow* problem, not a purchase-*timing* one. Recorded under Known Risks; not fixed here.
- **R2 — §1.8's "inert" finding is right about the posture variation and wrong about the
  floor.** Full correction in "Known gaps recorded" above. Short version: the floor binds
  on 201 turns of mirror self-play; the posture's *variation* of it never changes a sell,
  and row 3 never fires.
- **R3 — §1.9's rewritten "measured" column was produced by an undercounting metric.**
  `sim_phase4_acceptance._sold_units` reads the shed delta on turns carrying a `SELL`, but
  §2.2's design is same-turn `HARVEST → PLACE → SELL`, so same-turn deliveries cancel part
  of the delta. True per-episode volumes over 8 seeds, with zero of any of these left
  unsold at episode end: **eggs ~144 (reported 110), melon ~115 (86), fertilizer ~89 (64),
  wool ~3.9 (2)** — every line understated by roughly a quarter. §1.9 is corrected. The
  conclusion it drives is unchanged (the model's ~900-egg line was never reachable, now
  ~6x rather than ~8x), and the **net money** row was never affected because it comes from
  `run_log.jsonl`. Note the corrected figures also reverse one sub-claim: the model did not
  "get melon right", it *undershot* melon (~90 modelled vs ~115 delivered).

**Two reproducibility defects in the research tooling (non-blocking, worth fixing before
they mislead someone):**

- **R4 — `docs/research/sim_phase4_assignment_order.py` no longer reproduces the result it
  is cited for.** Its baseline arm binds to `routing.refresh_assignments`, which *is* the
  two-pass fix now that Phase 4 landed it, so both arms are identical: running it today
  prints `shipped (index order) … self-watered 100.0%` with a 0/8 delta. The reported
  figures are genuine — this review reproduced them exactly by restoring master's
  single-pass loop — but CLAUDE.md rule 7 asks that the script be re-runnable, and it is
  not. Fix: give the harness its own copy of the pre-fix loop as the baseline arm.
- **R5 — the p95 double-multiplication fix is only half applied.** `summarise()` is
  correct, but `run_batch()`'s per-episode progress line still multiplies an
  already-in-ms value by 1,000. On the same episode where the summary correctly reports
  `worst p95 0.55 ms`, the progress line prints **`p95=548.00ms`** against a 1,000 ms
  `actTimeout` — the exact false-alarm shape rule 6 exists to stop.

**Housekeeping noted, not blocking — all of the actionable items below were closed by the
2026-08-11 housekeeping pass; see its section after this one.**

- ~~The working tree is **not clean**: `docs/CLAUDE.md` deleted, untracked root
  `CLAUDE.md` in its place.~~ **Closed.** The root location is correct and is now the
  documented one; stale pointers updated.
- ~~`agent/portfolio.py` imports `constants` and never uses it.~~ **No longer true** after
  the dedup below — the import is used in four places and stays. (Re-checked rather than
  acted on: the review note had gone stale under its own remedy.)
- ~~Three values are duplicated between `portfolio.py` and `routing.py` with no single
  source: `_LIQUIDATION_DAY = 25`, `_LAND_TARGET_QUADRANTS = 2`, and the sell-floor dict
  `{MELON: 120, WOOL: 100, FERTILIZER: 40, MILK: 80}`.~~ **Closed** — consolidated into
  `agent/constants.py` with an AST test that fails if a literal copy returns. Note
  `routing.default_intent` is used only by three tests, which is exactly why its copy
  could have drifted from the shipping one unnoticed.
- `docs/project_plan.md` cites "worst p95 0.97 ms"; that is the `starter` arm. The
  `random` arm's worst p95 in the same `run_log.jsonl` is 1.018 ms. Both are ~0.1% of
  budget.
- §1.9's fertilizer cell reads "89 units (88% of what the herd made available)". Those are
  two different quantities — 88% is *collected ÷ available* (87 of 98). Kept because both
  are informative, flagged so they are not read as one number.
- §2.1 says Layer A adjusts targets "for current money and unlocked tiles".
  `portfolio.decide` is invariant to both (verified directly) — it is a pure function of
  `day` and the opponent's melon tiles, and Layer B does the affordability work. That is
  the *right* design given Phase 3.5's standing-quantity lesson, but §2.1's text no longer
  describes the implementation.
- ~~`main.py` has no exception guard around `route_turn`. One unhandled exception on the
  live ladder forfeits the whole episode.~~ **Closed** — `agent()` now degrades to a legal
  `PASS` and logs the traceback to stderr; `tests/test_main.py` injects faults at every
  stage of the decision path.

### Housekeeping pass (2026-08-11) — all six follow-ups closed, merged with Phase 4

Committed directly on the Phase 4 branch rather than as a new reviewed phase, since none
of it changes agent behaviour. **274 tests pass** (was 262), and the constants refactor is
verified behaviour-neutral: seeds 1-5 vs `starter` through `env.run(["main.py","starter"])`
finish at exactly their pre-refactor totals ($47,123 / $37,484 / $45,798 / $37,324 /
$42,495).

1. **`CLAUDE.md` moved to the repository root** and its stale `docs/CLAUDE.md` pointers
   updated — including its own structure diagram, which was the last thing still asserting
   the old location, and its "only the `docs/` tree exists today" status note.
   `docs/project_log.md`'s historical references are deliberately untouched: the log is
   append-only and those entries correctly record where the file was at the time.
2. **`main.py` exception safety** — see the closed item above. Catches `Exception`, not
   `BaseException`, so `KeyboardInterrupt`/`SystemExit` still propagate; the fallback is
   built fresh per call so a mutating caller cannot corrupt the next turn's; `_router_state`
   is only rebound on a successful `route_turn`, so a failed turn cannot leave it
   half-updated. All four properties are asserted, not assumed.
3. **Rule 4 dedup** — `LIQUIDATION_DAY`, `LIQUIDATION_PRICE_FLOOR`, `STEADY_STATE_DAY`,
   `SELL_PRICE_FLOORS`, `LAND_TARGET_QUADRANTS` moved into `agent/constants.py` under a
   **"project policy thresholds — NOT engine mirrors"** heading. That heading is
   load-bearing: everything above it is diffed against engine source, and these cannot be,
   so they are verified instead by pinning each shipped value and by an AST test that
   rejects a reintroduced literal copy in either module. The land-target constant's rule 7
   measurement record moved *with* the value.
4. **R4 closed** — the assignment-order harness carries its own copy of the pre-Phase-4
   single-pass loop and refuses to run if both arms resolve to the same object. Re-run from
   the committed script: **+$4,912 vs `pass`, +$4,431 vs mirror, 7/8 seeds each,
   46.9% → 100.0%**. Rule 7's re-runnability standard is satisfied again.
5. **R5 closed** — every use of `turn_ms_percentile`/`turn_ms_max` audited across the repo.
   The only genuine double-multiply was the progress line; `test_routing.py:334`'s
   `p95*1000` is correct because that value is a raw `perf_counter` delta in seconds. Keys
   renamed `p95_ms`/`worst_ms`, since the confusion was only possible while `p95` did not
   say what it was.
6. **Process gap closed** — Phase 3 and Phase 4 header checkboxes marked after
   cross-checking `git log master` and the log's merge-approval entries, and **`CLAUDE.md`
   rule 8** now makes closing a phase five separately-listed edits with the header checkbox
   first. Rule 8 states the diagnosis rather than just the remedy: every phase-review prompt
   in this project already ended with "update `docs/project_plan.md`", so another such
   instruction would not have helped — the gap was that "update the plan" reads as prose,
   and the one-character edit belongs to no prose category while being the only one a
   reader scanning `## - [ ] Phase N` headers actually sees. Not added to
   `docs/rules/logging-standards.md`, which `CLAUDE.md` scopes as a global, cross-project
   standard.

### Review before authorizing Phase 5 — done; Phase 5 is authorized

The $25,000 gate is met with a 60% margin and reproduces exactly. §1.9's gap to measured
economics was investigated (R3) and is a metric error plus a genuine ~6x over-estimate of
the egg line; neither is a reason to delay. **Submit.**

**What Phase 5 should carry into the canary and the first ladder results:**

1. **Watch animal losses, not plant losses, and read them through R1.** The ladder's
   opponents are unknown; if a real opponent contests wheat or melon, the last-week feed
   deficit R1 describes gets worse, not better. The number to watch in the agent log is
   the herd's size in the final week against standing wheat tiles.
2. **Do not remove the melon sell floor (R2).** It reads dead against `starter`/`random`
   and is live against anything that grows melon — which the ladder will contain.
3. **§1.8's rows 2 and 3 remain unvalidated** (row 3 has never fired). Ladder replays are
   the first chance to see a genuinely committed melon opponent — §6.3's open question.
4. **The worst-turn figure to compare the canary against is ~90-112 ms wall clock with a
   ~1 ms p95**, i.e. the tail is scheduling noise rather than agent cost. If the canary's
   *p95* moves materially, that is the real derate signal; a single slow turn is not.
5. Phase 5's own instrumentation should reuse `EpisodeMetrics.turn_ms_percentile`
   **without** re-multiplying by 1,000 (R5).

---

## - [x] Phase 5 — First Live Submission + Hardware Canary

**Goal:** get on the ladder, and replace the assumed 8x hardware derate with a measured
number.

**This phase is not optional and not deferrable.** The competition clock is running
(**Final Submission Deadline September 30, 2026** — `docs/spec.md` §1; corrected
2026-08-11 from an earlier September 23 figure, which is the competition's separate
Entry Deadline, already satisfied) and **no submission has been made**. Submit as soon as
Phase 4's gate passes, before further polish, for two time-sensitive reasons:

1. **Rating reliability improves with episode count over real time.** Every submission
   keeps playing episodes until the competition ends, and newer bots play more frequently
   to establish a rating faster. A bot submitted a week earlier has a week more evidence
   behind its rating at final evaluation.
2. **The canary result gates Phase 6's entire design budget.** `agent-design.md` §2.3
   sizes the planner to ~40 day-rollouts per turn on an *assumed* 8x derate that has
   never been measured (§6.1). Building Phase 6 against a guess is avoidable.

**Submitting carries no financial risk.** Prizes are decided once, at final evaluation
after the Final Submission Deadline (`docs/spec.md` §5). The only cost of an early or
imperfect submission is normal daily-budget usage (5/day, latest 2 active) and some
rating noise. There is no reason to trade ladder time for polish.

> **This is a factual date correction only — it does not change Phase 5's urgency or any
> submission-cadence recommendation.** Both reasons above hold regardless of which exact
> date governs: rating reliability still rewards submitting sooner, and the canary still
> gates Phase 6 either way. The corrected deadline gives roughly one extra week of
> margin versus what was previously assumed; whether that changes downstream planning
> (e.g. how much runway Phase 6 has) is flagged where relevant below rather than acted on
> here.

### Scope

- Install and authenticate the Kaggle CLI (**not currently installed** on this machine):
  `uv add --dev kaggle`, token to `~/.kaggle/access_token`, verify with
  `kaggle competitions list -s "kaggriculture"`.
- **Accept the competition rules** — "Join Competition" on
  https://www.kaggle.com/competitions/kaggriculture, verified with
  `kaggle competitions list --group entered`. This is a manual browser step and blocks
  submission entirely.
- Bundle: `tar -czf submission.tar.gz main.py agent/` with `main.py` at the archive root;
  files land in `/kaggle_simulations/agent/` at runtime.
- **Canary instrumentation**, shipped in this submission and removed later:
  - Per-turn wall-clock (p50/p95/max) printed to the agent log, downloadable via
    `kaggle competitions logs <EPISODE_ID> 0`.
  - A fixed-size timing probe — run a known number of `interpreter()` steps on a copied
    state at a few sampled turns and log the measured ms/step. Compare against Phase 2's
    dev-machine baseline to get the **actual** derate factor.
  - **Verify `from kaggle_environments.envs.kaggriculture.kaggriculture import interpreter`
    actually works inside the submission sandbox.** If it does not, Phase 6 must vendor
    the ~1,063-line engine file into the bundle. Vendoring is the safer default regardless,
    since it pins behaviour against upstream engine updates — the file is ~50 KB against a
    100 MiB limit.
  - Keep the probe's own cost bounded so it cannot itself cause an `actTimeout`.
- Submit: `kaggle competitions submit kaggriculture -f submission.tar.gz -m "v1 heuristic + canary"`.
- Confirm the **Validation Episode** (agent vs. a copy of itself) passes; a failure marks
  the submission `Error` and the agent logs are downloadable for debugging.

### 2026-08-11 session — everything up through the actual `submit` call, by design

Per explicit developer instruction, this session did **not** run
`kaggle competitions submit`. Everything else in Scope above is done and locally
validated. **285 tests pass** (was 274, +11 for `tests/test_canary.py`), and
behaviour-neutrality holds: seeds 1–5 vs `starter` finish at exactly the pre-canary
totals with the instrumentation wired in.

**Kaggle CLI / auth / membership — done, with one real bug found and fixed.**
`kaggle` was already a pinned dev dependency (`pyproject.toml`) and credential files
already existed at `~/.kaggle/` from an earlier session, but
`kaggle competitions list -s "kaggriculture"` failed with a `UnicodeEncodeError` deep in
the HTTP client. Root cause: `~/.kaggle/access_token` was UTF-16-encoded with a BOM —
almost certainly written by a PowerShell `Out-File`/`Set-Content` call without an
explicit `-Encoding utf8` (a documented Windows gotcha), which is a file-corruption bug,
not a missing credential. Decoded the token, confirmed it was the expected plain-ASCII
`KGAT_...` string, and rewrote the file as clean ASCII with no BOM. Auth then succeeded
immediately. `kaggle competitions list --group entered` shows `userHasEntered: True` —
the competition was already joined in an earlier session, so no manual browser step was
needed here.

**Bundle — built, and validated three independent ways, not just built.**
`tar -czf submission.tar.gz main.py agent/` produces a **41.3 KiB** archive (99.96 MiB of
headroom). (1) **Reproducibility**: built twice from a clean `agent/__pycache__`, file
listings and extracted content byte-identical both times. (2) **Fresh-extraction
self-containment**: extracted to a temp directory, then `env.run()` invoked from a
**neutral CWD** (neither the project root nor the extraction directory) using an
*absolute path* to the extracted `main.py` — chosen deliberately because CWD alone
(Python's own `''` sys.path entry) is enough to make `agent` importable and would have
made the test vacuous; confirmed `import agent` genuinely fails first from that neutral
CWD, then confirmed both `env.run([<absolute path>, "random"])` and
`env.run([<absolute path>, "starter"])` succeed, both `DONE`, `starter` reproducing
**exactly** the $47,123 seed-1 figure the project-directory run produces. (3) **Full
health checklist** re-run against those same bundle-driven episodes: `silent_no_ops` 0,
`plants_lost_unwatered` 0, `animals_lost_unfed` 0, `shed_discard_events` 0, worst single
turn 103.2 ms / 8.2 ms (well under the 1,000 ms `actTimeout`), single-episode smoke check
above the $25,000 gate. This is the strongest local evidence available that Kaggle's
`/kaggle_simulations/agent/` unpacking will work the same way.

**Canary instrumentation — implemented in `main.py`, cost measured, and confirmed
bounded before being trusted.** Both the engine-import probe (item 4) and the timing
probe (item 3) live in a clearly delimited, removable block, per the scope note that this
instrumentation gets stripped once the derate is measured (Phase 7). Design decisions
worth recording:
- The engine import (`from kaggle_environments.envs.kaggriculture.kaggriculture import
  interpreter`) is *attempted* at module-load time but *reported* lazily, on `agent()`'s
  first call — printing at bare import time risks landing before Kaggle's per-turn
  stdout/stderr capture starts, since `kaggle_environments`' own `Agent.act()` (traced in
  `.venv/Lib/site-packages/kaggle_environments/agent.py`) only redirects stdout/stderr
  *around the call to the agent function itself*, not around module import.
- **A real local-testing gotcha found and worked around, not just noted:** `env.run(...,
  debug=True)` takes a code path (`Agent.act`'s `if self.debug:` branch) that does *not*
  redirect stdout/stderr into `env.logs` at all — prints go straight to the console, and
  every `env.logs[turn][player]["stderr"]` reads as an empty string regardless of what
  the agent printed. `debug=False` is the branch that actually populates `env.logs`,
  which is what `kaggle competitions logs` downloads. Confirmed by running the same
  episode both ways: 0 canary lines captured via `env.logs` under `debug=True`, 35 lines
  captured under `debug=False`. Worth remembering for any future local log-inspection
  work — the flag most people reach for to see prints live is the one that silently
  disables the capture path being inspected.
- The timing probe reuses **our own private state as a stand-in for the opponent's**,
  since the opponent's shed/seeds/inventories are never visible to us, live or locally
  (only their public tiles/money are). Stated plainly as an approximation in the code, not
  a silent simplification: `interpreter()` cost scales with unit/shed content, which this
  preserves the order of magnitude of.
- **Probe cost measured before the call count was chosen, not after.** A standalone
  benchmark against a real mid/late-game mirror-self-play episode (fuller board than
  `starter` produces) found: at 10 `interpreter()` calls/probe, worst observed total cost
  across 6 sampled turns was **~22 ms**; at 20 calls, one noisy outlier hit **~108 ms**.
  Shipped with **10 calls**, 4 sampled turns (steps 100/300/500/700 of ~719), giving a
  wide margin under the 1,000 ms `actTimeout` even under a pessimistic derate, confirmed
  again once wired into the real `agent()` path on a full mirror episode (worst combined
  copy+interpreter cost there: **14.9 ms**). `deepcopy` cost and `interpreter()` cost are
  timed **separately** (not combined into one number) so each can be compared against
  `agent-design.md` §2.3's two separate dev-machine baselines (0.129 ms/step
  interpreter-only, 0.39 ms deepcopy of both full farms) independently once real numbers
  come back.
- `tests/test_canary.py` (11 tests) covers: the local import baseline, the
  log-once guard, a well-formed `CANARY_TIMING` line, the probe's cost staying under a
  300 ms bound, that the probe **never mutates the live observation it's given** (a
  direct property test, not inferred from reading the code), that an `interpreter()`
  failure inside the probe is caught rather than propagated, and that canary code cannot
  change what `agent()` returns even if every canary function is made to raise.

**One finding flagged during this phase, resolved the same day.** The live Kaggle API
had reported the competition deadline as `2026-09-30` against `docs/spec.md`'s
then-stated `2026-09-23`, and this section originally left it uncorrected — a CLI column
name alone wasn't enough certainty to overwrite a load-bearing project fact. The
developer then confirmed against the official competition rules page: both dates are
real and distinct. September 23 is the **Entry Deadline** (rule acceptance, already
satisfied) and Team Merger Deadline; September 30 is the separate **Final Submission
Deadline** that actually governs code submission. `docs/spec.md` §1 now carries the full
timeline. See `docs/project_log.md` for the correction record.

### Non-scope

- No planner work — Phase 6 does not begin until the canary result is in hand.
- No strategy changes in response to early ladder results; one submission's rating is
  noise, not signal.
- Do not burn the 5/day budget on tweaks. Submit meaningful iterations only, and let each
  settle a day or two so it accumulates episodes (`docs/spec.md` §4).

### Done means

- [x] Kaggle CLI installed, authenticated, and competition rules accepted (verified via
      `kaggle competitions list --group entered`). Auth was blocked by a corrupted
      credential file (UTF-16/BOM), fixed this session; membership was already in place.
- [x] `submission.tar.gz` builds reproducibly and is under 100 MiB — 41.3 KiB, verified
      reproducible (two builds, byte-identical contents) and validated by fresh
      extraction + `env.run()` from a neutral working directory (see session notes
      above).
- [x] **Submission accepted and the Validation Episode passes.** Satisfied by all three
      submissions to date (`55434445`, `55444516`, `55469512`), each `COMPLETE` per
      `kaggle competitions submissions`, each with a `COMPLETED` Validation Episode.
- [x] **Agent logs downloaded, measured derate recorded in `agent-design.md` §6.1.**
      **Closed 2026-08-13.** Canonical figure (80 probes, geese-era build): `interpreter()`
      1.46x, `deepcopy` 3.16x. Re-confirmed the same session on a structurally different
      portfolio (16 fresh probes from `55469512`, the Phase 4c build): 1.27x/2.62x, both
      well inside rule 6's 2x flag threshold — treated as corroboration of a hardware
      property, not a second canonical figure. Full detail and the pooled-sample method:
      `agent-design.md` §6.1.
- [x] **Recomputed rollout budget in `agent-design.md` §2.3.** ~~~170 day-rollouts per
      decision (up from the ~41 the 8x assumption implied)~~ — **corrected the same day by
      Phase 6's design pass**: that arithmetic omitted `route_turn`, which runs on every
      rolled turn because Layer B is the rollout policy. Measured end to end: **~20
      candidates at 1-day depth**. See §2.3.
- [x] **`kaggle_environments` sandbox-import behaviour confirmed.** `CANARY_ENGINE_IMPORT=OK`
      on **24/24** sampled episodes across both portfolio builds (20 geese-era + 4 fresh
      Phase 4c pulls, both player indices) — zero failures. Vendor-or-import decision
      recorded in `agent-design.md` §6.1: import works, vendor anyway for upstream-pinning,
      per the reason already stated in this phase's own Scope above.
- [x] At least a handful of real episodes played; results and rating noted in
      `docs/state.md`. 24 episodes across three submissions with logs retrieved; the
      20-episode geese-era ladder analysis is `docs/research/ladder-performance-analysis.md`;
      current submission status is in `docs/state.md`'s banner.

### Handoff — the one command this session did not run (RUN, by the developer, three times since)

> **2026-08-13: closed.** The developer has since run `kaggle competitions submit`
> three times: `55434445` (this session's geese-centric bundle), `55444516` (Phase 4b's
> cow portfolio), and `55469512` (Phase 4c's cow portfolio + feed top-up, the current
> live submission). This section is left in place as the historical handoff record
> Phase 5 actually produced, not rewritten to look like it was always closed.
>
> **2026-08-12: superseded by Phase 4b.** The bundle referenced below (41.3 KiB) was
> built from the pre-Phase-4b geese-centric tree and is what got submitted as `55434445`
> — that submission is still what the live ladder runs. Phase 4b rebuilt
> `submission.tar.gz` from the merged cow-portfolio `master` (99.2 KiB, validated the
> same three ways below) but **did not run the submit command**, per the same boundary
> this section states. See `docs/state.md`'s top banner and Next Steps for the current
> submit command and validation detail — this section is left as the historical record
> of Phase 5's own handoff, not overwritten.

Everything above the submission itself is done and locally validated. What's left:

1. **Submit:**
   ```
   kaggle competitions submit kaggriculture -f submission.tar.gz -m "v1 heuristic + canary"
   ```
   Run from the repository root, where `submission.tar.gz` already sits built and
   validated (rebuild first with `tar -czf submission.tar.gz main.py agent/` if any file
   under `agent/` or `main.py` changes before you submit — the committed one reflects the
   tree as of this session's last commit).
2. **Check acceptance and the Validation Episode:**
   ```
   kaggle competitions submissions kaggriculture
   ```
   Confirm status is not `Error`. A validation failure downloads its own logs the same
   way as below.
3. **Once at least one episode has run, pull the agent log for player 0:**
   ```
   kaggle competitions logs <EPISODE_ID> 0
   ```
   Grep for `CANARY_` — three line shapes to look for:
   - `CANARY_ENGINE_IMPORT=OK` (or `FAILED: <error>`) — answers whether Phase 6 needs to
     vendor the engine file, per this phase's scope item 4.
   - `CANARY_TIMING step=... copy_ms_per_call=... interp_ms_per_call=...` — four of
     these per episode (steps ~100/300/500/700). Divide each by the dev-machine
     baselines in `agent-design.md` §2.3 (0.39 ms deepcopy, 0.129 ms interpreter-only)
     to get the real derate factor for each component.
   - `CANARY_WALLCLOCK step=... p50_ms=... p95_ms=... max_ms=...` — one per in-game day;
     the last one printed is the closest to a full-episode summary.
4. **Record the results:** the measured derate in `agent-design.md` §6.1 (replacing the
   assumed 8x), the recomputed rollout budget in §2.3, the vendor-or-import decision for
   Phase 6, and episode/rating results in `docs/state.md`. None of this can be done until
   step 3 has real numbers in hand.
5. ~~Separately, worth a two-second check before it matters: the live Kaggle API reports
   the competition deadline as 2026-09-30...~~ **Resolved same day.** Confirmed against
   the official rules page: September 23 is the Entry Deadline (already satisfied),
   September 30 is the separate Final Submission Deadline that governs code submission.
   `docs/spec.md` §1 now carries the full timeline; nothing further owed here.

### Resolves

- **Open Question 4** — measured `actTimeout` headroom on Kaggle hardware. This is the
  phase's second reason to exist.

### Review before authorizing Phase 6

~~The measured derate number, and whether it changes Phase 6's scope. If the real factor
is 20x rather than 8x, the rollout budget drops from ~41 day-rollouts per turn to ~16 and
the candidate set must shrink — better to know before writing the planner than after.~~
**Answered 2026-08-13, and the answer runs the favorable direction.** Measured at 1.46x
(`interpreter()`) / 3.16x (`deepcopy`), not 20x — so the derate runs the favourable way.
(The **~170 day-rollouts/turn** this line originally derived from that derate was itself
corrected on 2026-08-13 by Phase 6's design pass to **~20 candidates at 1-day depth**: the
arithmetic omitted `route_turn`. The derate finding stands; only the budget derived from
it changed.) Re-confirmed on a second, structurally different portfolio build (Phase 4c) rather
than trusted from one build alone. Phase 6 is now authorized to size against this
measured figure; see `agent-design.md` §2.3 for the worked arithmetic and §6.1 for the
full evidence. Nothing about Phase 6's candidate-set design needs to shrink.

> **Flagged, not acted on: the corrected Final Submission Deadline (September 30, 2026)
> gives roughly one extra calendar week of margin versus the September 23 figure this
> project planned against until 2026-08-11.** That week doesn't change Phase 5's urgency
> (submit v1 as soon as the gate passes, regardless of exactly how much runway remains —
> the rating-reliability argument only strengthens with more time, it doesn't weaken)
> and it doesn't change Phase 6's scope. What it *could* affect, left for whoever
> authorizes Phase 6 to judge with real information in hand rather than decided
> speculatively here: how much schedule pressure Phase 6 is actually under, and whether
> there is now comfortable room for a v2 submission to settle for a few days before the
> deadline rather than landing right against it. Not adjusted here per instruction —
> noted so it isn't silently absorbed into planning as if the deadline had always been
> September 30.

---

## - [x] Phase 4b — Cow/Milk Portfolio Reversal (Layer A amendment)

**Done. Deep review passed 2026-08-12 — approved and merged.** Branch
`phase-4b-cow-portfolio`. **286 passed.** Reviewed at full depth rather than as a
confirmation pass, since it replaces v1's core economic engine.

### Review outcome

**Verdict: merge, with four minor defects found and fixed during the review.** The
review re-derived every load-bearing claim from its own runs rather than accepting the
implementation report:

- **`geese_target` is 0 in every reachable state** — a 4,860-state sweep (day × hour ×
  money incl. $0 and $100k × opponent melon commitment × unlocked quadrants) found zero
  exceptions, and `cow_target` was confirmed state-independent apart from its day-4 gate.
- **The coop path is not merely deprioritized, it never fires.** A full episode census:
  0 COOP tiles ever on the board, 0 `BUILD_COOP` actions, 0 `BUY_ANIMAL GOOSE` orders, 0
  geese ever in the shed — against a **working control** of 7 pastures built, so the
  check is not vacuous. The "45 coops, idle crew" waste pattern the ladder analysis found
  cannot recur under this policy. Both coop code paths (`_can_build`, `_guarded_op`) are
  gated on shed goose count, which the zeroed target makes permanently unreachable; they
  are correct generic logic, not dead species-specific code, and `default_intent` still
  exercises them.
- **Fertilizer re-derived from engine source, not accepted on report.**
  `_daily_refresh_animals` sets `fertilizer_available = True` outside any species
  conditional (engine line 818), reachable by every animal surviving the day. Measured
  100% capture in the acceptance run.
- **The cadence question had a cleaner answer than expected: there is no interval /
  `max_held` arithmetic anywhere in `routing.py` or `actions.py`.** Harvest scheduling is
  purely reactive to tile state (`yield_units > 0`), so there was no goose-math to port
  wrongly. The reactive scheme is also *strictly safer* for cows than it was for geese —
  cows cap at 6 units on a 2-day interval (12 days of neglect to lose production) against
  geese's 4 on a 1-day interval (4 days).
- **The zero-animal-losses claim was tested for discrimination**, per the R5/A5
  "test that cannot fail" concern. The superseded geese policy was run through the *same
  detector, same seeds, same code path* and reported **5 losses**, where cows report 0.
  The detector demonstrably fires; the zero is a real result.
- **Acceptance numbers reproduce independently.** A fresh 5-seed re-run returned $58,452
  vs `starter` / $58,233 vs `random`, matching the reported per-seed values exactly.
  `run_log.jsonl` carries 54 `v1-phase4b-cow` rows (27/27 above gate per opponent, 0
  animal losses, 0 no-ops, 0 plant losses).
- **`_hire_orders` has no new interaction** — hiring runs at `hour == 0` and animal
  purchases at `hour == 1`, different turns, so the cow price ($400 vs the goose's $300)
  cannot starve hiring within a turn's order queue. The pre-existing risk is unchanged.
- **The two-pass assignment-order fix is untouched and species-agnostic** — it operates
  on tiers and positions; structure *kind* is chosen downstream in `_guarded_op`. No
  reintroduction of the index-ordering bug.
- **Dependency direction clean**, non-scope respected (sheep/wool, melon and fertilizer
  logic are byte-identical in the diff — SHEEP appears only where the tuple was extended
  to add COW).

**Four defects found and fixed in the review, all minor:**

1. **`CLAUDE.md` still said wheat is "primarily goose feed"** — in the same file the
   implementation claimed to have de-staled. Corrected to "herd feed", noting every
   species eats 1 wheat/animal/day so the switch leaves feed demand unchanged.
2. **`tests/test_portfolio.py`'s out-of-order purity test had gone vacuous.** Its
   `assert early.geese_target == 0` could no longer fail for any state once the goose
   target became unconditionally 0, so it had lost the ability to catch the
   stateful-`decide` bug it was written for. Re-pointed at `cow_target`, which now
   carries the day-4 gating.
3. **`agent-design.md` §2.1a still headlined "ask for 20 geese from day 4"** with no
   superseding pointer, readable as current policy. Given a note distinguishing the
   *pacing rule* (which stands) from the *species* (which does not).
4. **`docs/state.md` did not surface the live/repo desync at the top.** It was recorded
   three times lower down but a reader glancing at the current-phase banner would have
   missed it. Now a banner above everything else.

**One thing noted and deliberately not fixed:** `_FEED_DAYS_BUFFER = 3`'s entire
justification comment is stated in goose terms ("first goose slips to day 23"), and the
value was carried forward without re-derivation for cows. Phase 4b's 0-loss acceptance
run shows 3 is *safe* for the cow herd but says nothing about whether it is still
*optimal*, and this gate is what caps the herd at ~5-6 regardless of the ask. Flagged in
the code with a rule 7 note pointing at Known Risk **R1**, whose owner is Phase 6 — the
right place for it, since R1 is already the "stock test that should be a flow test"
item.

**Goal:** replace geese with cows as v1's core animal revenue engine, per the decision in
`agent-design.md` §1.6/§1.6a, and re-establish the v1 acceptance baseline under that
portfolio instead of the superseded geese-centric one.

### Why this exists

Public ladder data (`docs/research/ladder-performance-analysis.md`) raised the question
this phase resolves; `docs/research/simulation-results-cow-portfolio.md` answered it
before any code changed. Mirror self-play — the decisive arm, since a `pass` opponent
cannot refute a shared-market-headroom question — measured cows replacing geese at
+$21,759 on 8/8 seeds, separated from the geese-centric baseline. The ladder archetype arm
(a cow-heavy opponent) agreed: +$20,933. **This is a replacement, not an addition:**
mixing geese and cows was measured worse than either pure policy, because
`_animal_orders` iterates species in a fixed tuple and whichever species is listed first
consumes `feedable_herd_growth`'s per-turn purchase allowance, starving the other. "20
geese + 5 cows" measured inside noise; "0 geese + 16 cows" won decisively.

### What shipped

- **`DayIntent.cow_target: int`** (`agent/routing.py`) — a standing quantity, same
  retry-safe contract as `land_target` (Phase 3.5) and every other target on the intent,
  not a one-shot flag.
- **`agent/constants.py`: `COW_TARGET = 16`**, added under the project-policy-thresholds
  heading Phase 3.5 established, with the full rule-7 evidence table (mirror vs pass,
  mirror vs ladder archetype) recorded at the definition, plus an explicit warning that the
  value only wins paired with `geese_target = 0`.
- **`agent/portfolio.py`**: `_GEESE_TARGET` set to `0` unconditionally (not lowered — zero,
  every day), `_COW_TARGET = constants.COW_TARGET` gated on the same day-4 opening geese
  used (`_FIRST_ANIMAL_DAY`, renamed from `_FIRST_GEESE_DAY`). Module docstring updated
  with a "do not reintroduce a nonzero `geese_target` without re-measuring" warning.
- **`agent/routing.py`**: `_animal_orders`'s species tuple extended to include `COW`
  (kept in `GOOSE, SHEEP, COW` order since the shipped targets make ordering moot with
  geese at zero, but documented for whoever revives a nonzero goose target later); the
  `wants_more_animals` calculation in `_market_orders` extended to count `COW` alongside
  `GOOSE`/`SHEEP` toward the wheat sell-reserve decision.
- Confirmed generic, unchanged: `_carried_animal_action`, `_fetch_animal_from_shed`,
  `_can_build`'s pasture-vs-coop selection (falls to pasture when no goose is in the
  shed), and the FEED/CARE/HARVEST/COLLECT_FERTILIZER scan tiers — all already driven by
  tile state rather than hardcoded species, so cows' `interval=2, max_held=6` care cadence
  and fertilizer collection (`_daily_refresh_animals` sets `fertilizer_available`
  regardless of species) needed no code changes, only verification.
- Phase 3's `default_intent` placeholder (still used by three Phase 3-era regression
  tests unrelated to the shipped policy) deliberately left untouched — it is historical
  reference, not the path this phase amends.

### Fresh acceptance baseline (supersedes Phase 4's, not an addition to it)

Phase 4's $40,065/$25,000-gate figure was measured with geese and at
`townCenterSellInterval: 12` (the package default, not the live value of 24 — §6.8). A new
harness, `docs/research/sim_phase4b_acceptance.py`, re-ran the full pre-submission
checklist against the shipped `main.py` through `env.run`, 20 episodes each vs `starter`
and `random`, at the live interval, counting harvested units rather than shed deltas
(fixing Phase 4 review finding R3's undercount along the way since accurate volumes were
needed for the write-up regardless):

| | Phase 4 (geese, interval 12) | **Phase 4b (cows, interval 24 — live)** |
|---|---|---|
| Net money vs `starter` / `random` | $40,065 / $40,261 | **$59,644 / $59,386**, 20/20 episodes above the $25,000 gate |
| Animal losses | 57 (2.85/episode) | **0, across all 40 episodes** |
| Plant losses, silent no-ops, shed discards | 0 | 0 (unchanged) |

Full detail, including the fertilizer/wool/melon volume breakdown and why the money delta
is not attributable to the portfolio change alone (interval correction and the crowding
fix compound), is in `agent-design.md` §1.9's Phase 4b correction block. §5.3's v1 row is
updated to this figure.

### Done means

- [x] `cow_target` implemented as a retry-safe `DayIntent` field; `geese_target` set to 0
      unconditionally; confirmed no mixed-purchase crowding (the failure mode a naive
      "add cows alongside geese" patch would silently reproduce).
- [x] `routing.py`'s two patches (`_animal_orders`, `_market_orders`) integrated and
      re-verified against current shipped code, not assumed from the research script.
- [x] Fertilizer collection confirmed working unchanged for cows (verified, not assumed,
      since `_daily_refresh_animals` sets availability unconditionally regardless of
      species).
- [x] Cow-specific care cadence (`interval=2, max_held=6`) confirmed correctly driven by
      generic tile-state scanning, not copy-pasted geese numbers.
- [x] Fresh ≥20-episode acceptance run vs `starter` and `random` at the live
      `townCenterSellInterval`, gate confirmed, all rows in `replays/run_log.jsonl`
      (`strategy_tag="v1-phase4b-cow"`).
- [x] `agent-design.md` §1.9 and §5.3 updated with the new baseline, marked as superseding
      Phase 4's, not an additional data point. `docs/spec.md` checked and confirmed to
      carry no v1 money baseline to update (prize-pool figures only) — the actual baseline
      lives in `agent-design.md`.
- [x] `portfolio.py` purity re-verified — still a pure function of parsed state, no
      accumulated history; existing dependency-direction test still passes.
- [x] Full test suite green (286 passed), including two tests updated for the new policy
      (`test_geese_target_is_always_zero` replacing the old day-four-twenty test,
      `test_cow_target_is_sixteen_from_day_four` new) and `test_routing.py`'s multi-seed
      loss-rate bound tightened from `<=7`/`<3.5` mean to exact zero, matching the
      acceptance run's 0-loss result.
- [x] No dependency-direction violations introduced (`test_portfolio_module_respects_the_
      dependency_direction`, `test_routing_module_does_not_import_disallowed_modules`
      both pass, unchanged).

### Non-scope (held)

- Sheep/wool logic untouched; Open Question 8 not addressed here.
- Melon and fertilizer posture logic untouched beyond the integration verification above.
- No search/planner work (Phase 6's scope).

---

## - [x] Phase 4c — Feed-Gate Wheat Top-Up (Layer B amendment; resolves Known Risk R1)

**Done. Deep review passed 2026-08-13 — approved for merge.** Branch
`phase-4c-feed-gate-topup`, **not merged** (the merge is the developer's call, per the
standing boundary on changes to core economics). **296 passed** (286 + 10 new).

**Numbered 4c, not 6.** Implemented and initially committed on a branch named
`phase6-feed-gate-topup`, because R1's Known Risks entry named Phase 6 as its owner on the
assumption that "how large a herd is sustainable" needed the rollout planner to answer. It
did not — `docs/research/sim_feed_gate.py` answered it — and the fix is portfolio/Layer B
economics in exactly the Phase 4b lineage. Renamed and relabelled during the review.
**Phase 6 has not started**; `agent/planner.py` is still an 8-line docstring stub.

**Goal:** raise the achievable herd, which two prior passes
(`simulation-results-cow-portfolio.md`, `-sheep-portfolio.md`) independently found pinned
at ~5–6 regardless of the ask, by relaxing wheat **supply** rather than the feed gate that
rations it.

### What shipped

- **`agent/routing.py` only.** Four module constants (`_FEED_TOPUP_LOOKAHEAD = 4`,
  `_FEED_TOPUP_LAST_DAY = 21`, `_FEED_TOPUP_MONEY_FRACTION = 0.25`,
  `_FEED_TOPUP_MARGIN = 2`), one new `_wheat_topup_order` function, and one insertion in
  `_market_orders` between `_seed_orders` and the sells.
- **Nothing else in `agent/` changed** — verified at review by AST-level source
  comparison, not by reading the diff: `feedable_herd_growth`, `_sell_orders`,
  `_animal_orders`, `_seed_orders`, `_land_orders`, `_hire_orders`, `route_turn` and
  `default_intent` all hash-identical to `master`, and `portfolio.py`, `constants.py`,
  `actions.py`, `state.py`, `market.py`, `telemetry.py`, `main.py` byte-identical.
- **`CLAUDE.md` rule 9** (aggregate-vs-marginal figures), written from this pass's own
  near-miss: §1.5's "growing 500 units beats buying by ~$19,000" nearly blocked a
  *marginal* ~163-unit top-up whose real economics run the other way.
- Test coverage: 1 regression test + 8 guard/ordering tests + 1 characterization test.
- Harness: `docs/research/sim_feed_topup_acceptance.py`.

### Review outcome (2026-08-13)

**Verdict: approved for merge**, with three minor defects found and fixed during the
review and two follow-ups recorded. Every load-bearing claim was re-derived from the
reviewer's own runs:

- **"Byte-for-byte unchanged" — verified, not accepted.** AST-extracted each named
  function from both revisions and compared SHA-256. All identical. `agent/routing.py` is
  the only production file in the diff.
- **Regression-test discrimination — reproduced exactly.** Loading `master`'s
  `routing.py` explicitly (rather than trusting the reported stash run), `cow_target` 8
  vs 16 gives peak herds `[7,8,8,6,6,9,6,8]` against `[7,8,8,6,6,9,6,8]` — pairwise
  equal, 0/8 separating. With the branch's `routing.py`, `[10,9,10,9,10,9,10,9]` vs
  `[10,10,10,10,10,10,11,10]` — **5/8 separating**. The test is genuinely discriminating.
- **Characterization test — mutation-tested.** Caught 7 of 9 plausible rewrites,
  including every flow-gate variant it exists to block, §6.5's original
  `shed + standing_wheat_yield` formula, and buffer changes to 2 or 4. Missed two clamp
  removals (follow-up F2 below). Separately, the shipped gate was confirmed to agree with
  an independent reimplementation across 1,280 (herd × wheat × wanted) cases.
- **Guard reuse — verified against the engine, not assumed.** `guarded_buy_shed_item`'s
  accept/reject decision matches `_commit_unit`'s BUY_PRODUCT preconditions on 168/168
  grid cells. The guard checks shed-room-then-money where the engine checks
  money-then-shed-room; the order changes only which guard-trip label is recorded, never
  the outcome. The top-up's own clamps hold at every boundary (full shed → 0 units,
  97/100 shed → 3 units, no money → 0 units).
- **Market-queue interaction — traced, and the alarming-looking number is benign.** Raw
  counts show SELL truncation rising (20 → 31 turns, premium sells dropped 5 → 23 over
  seeds 1–4). **All of it happens at hour 0**, where 10 `HIRE` orders structurally fill
  the 10-slot queue by design and have since Phase 3 — never at hour 1 where the top-up
  is inserted (worst hour-1 depth is **6 of 10**). Sells are rebuilt from the shed every
  turn, so an hour-0 drop is re-issued at hour 1. Proof it leaks nothing: at episode end
  the branch leaves **zero** sellable goods unsold on all four seeds, while `master`
  strands 5–15 WHEAT. The larger herd *consumes* the terminal wheat `master` leaves
  behind. `_FEED_TOPUP_LAST_DAY = 21` also sits 4 days before `LIQUIDATION_DAY = 25`, so
  the top-up structurally cannot compete with endgame liquidation sells — confirmed: 0
  top-ups issued on day ≥ 22 across four seeds.
- **Acceptance — independently re-run.** 6 seeds each: vs `starter` reproduced
  **byte-identically** seed-for-seed ($65,231 / $70,441 / $66,840 / $69,664 / $68,846 /
  $70,770); vs `random` varied as expected for a stochastic opponent. Herd 8.0 mean,
  0 animal losses, 0 no-ops, 0 discards, 6/6 above gate in both arms.

**Defects found and fixed during the review:**

1. **Phase-numbering error** — branch and docs labelled this "Phase 6", which would have
   made a future reader believe the search layer had started. Branch renamed
   `phase6-` → `phase-4c-feed-gate-topup` (safe: local-only, never pushed, no upstream);
   all 9 doc references corrected; R1's "Owner unchanged (Phase 6)" corrected; this
   section added; Phase 6's Status Board row now states explicitly that it is unstarted.
2. **A miscounted figure in `docs/project_log.md`** — "6 of 8 seeds separating" against
   the implementer's own data, which shows DIFFERS on seeds 2/4/6/7/8 = **5 of 8**. The
   underlying data was correct and reproduced exactly; only the summary count was wrong.
   Corrected inline with a review marker rather than silently, since the log is
   append-only.
3. **Two constants presented as if measured.** `_FEED_TOPUP_MONEY_FRACTION` and
   `_FEED_TOPUP_MARGIN` were **never varied in any arm** of the planning sweep — they were
   fixed defaults in `sim_feed_gate.py`'s `TopUp` and carried into §6.9's spec unswept.
   The rule-7 evidence block above them lists measured figures for lookahead/last_day
   only, which a reader could easily read as covering all four. Both are now explicitly
   annotated as unswept, matching how `_hire_orders` is marked unmeasured under Known
   Risks. **Not an implementation-time invention** — both trace to §6.9's written spec, so
   the implementation followed its brief; the gap is in the planning pass's evidence, not
   in the implementation's fidelity.

**Follow-ups recorded, neither blocking:**

- **F1 — sweep `_FEED_TOPUP_MONEY_FRACTION` and `_FEED_TOPUP_MARGIN`.** Cheap, unclaimed,
  and neither is load-bearing for §6.9's conclusion (which rests on lookahead/last_day).
- **F2 — strengthen the characterization test's clamp coverage.** It currently misses
  removal of `max(0, ...)` and `min(wanted, ...)`. The `min(wanted, ...)` case is the one
  that matters: dropping it would let `_animal_orders` buy past its target.

### Non-scope (held — verified)

- **`max_lifespan_step` defect untouched** — the Known Risk flagged during R1's planning
  pass is referenced only in a pre-existing comment; no guard or scan logic changed.
- **Open Question 9 (cow/sheep split) not acted on** — `_SHEEP_TARGET = 2` unchanged.
- **`cow_target` not raised** — `constants.COW_TARGET = 16` and `portfolio.py` byte-identical.
- **`_FEED_DAYS_BUFFER` held at 3**, as §6.9 requires; only its stale comment was refreshed.
- **`_sell_orders`' reserve untouched** — widening it was measured net-negative.
- No search/planner work (Phase 6's scope, still unstarted).

---

## - [~] Phase 6 — Planning / Search Layer (Layer C, v2) — NOT BUILT, superseded by the
public-derived submission decision (2026-09-27). `agent2/planner.py` remains a stub.

**Goal:** the intended competitive submission. Phase 5's canary result **is** in hand
(§6.1), and a **design pass completed 2026-08-13** has measured the real rollout budget and
validated the `actTimeout` watchdog. Evidence:
`docs/research/simulation-results-planner-budget.md`, script
`docs/research/sim_planner_budget.py`. Implementation may begin against that design; it
should not re-derive it.

> **Three things this section used to say that were wrong, corrected 2026-08-13 by the
> design pass. They are called out rather than silently edited because each would have
> caused a real defect.**
>
> 1. **The day-intent shape was geese-era.** `n_geese_to_buy` is a dead axis —
>    `geese_target` has been 0 unconditionally since Phase 4b — and `plant_mix`,
>    `buy_land: bool`, `sell_schedule` name nothing Layer B reads. Perturbing them would
>    have produced byte-identical candidates, the exact clamping artifact the cow and
>    sheep passes each had to diagnose after the fact.
> 2. **The rollout budget was overstated 3–5x.** "~170 day-rollouts/turn" counted
>    `interpreter()` and one `deepcopy` but **omitted `route_turn`** — and Layer B *is*
>    the rollout policy, so it runs on every rolled turn. Measured: **12–27 ms per
>    candidate**, i.e. **~20 candidates**, not 170.
> 3. **The $40,000 money gate was already beaten by v1 by +74%.** See Done Means.

### Scope

- `agent/planner.py` per `agent-design.md` §2.3, sized to the **measured** per-candidate
  cost, and implementing §2.3's **three-layer `actTimeout` watchdog exactly as specified**
  (budget bound, cold gate / between-candidate / intra-rollout checks, failure
  containment). The watchdog is not optional and not deferrable to a later pass — it is
  the mechanism that makes rolling the real engine inside a live turn safe.
- Candidate **day-intent** enumeration over the **real `routing.DayIntent`**
  (`hire_hands`, `land_target`, `sheep_target`, `cow_target`, `crop_targets`,
  `sell_floor`) — ~17 candidates: Layer A's own output plus coordinate-wise perturbations
  of `cow_target` (−4/+4/+8), `sheep_target` (−1/+1/+2), `hire_hands` (8/12/14),
  `land_target` (1/2/3), `crop_targets["MELON"]` (±5) and `crop_targets["WHEAT"]` (±4).
  **`geese_target` is deliberately not an axis** (§1.6's crowding note). `sell_floor` is
  not perturbed in v2.0 — §1.8's posture already adapts it and searching it duplicates a
  working mechanism.
- Rollout: `deepcopy` the reconstructed engine state → overwrite Layer A's output with the
  candidate → roll forward **1 day** by calling `interpreter()` **directly**, with Layer B
  as our rollout policy and `PASS` for the opponent → apply exogenous drift → score by
  Δ(money + shed liquidation value at current marginal prices). 2-day depth is affordable
  at ~10 candidates and is a **follow-up to measure, not a v2.0 default**.
- The planner's env stub must carry **`info` as well as `configuration`** —
  `_end_of_day` reads `env.info.get("seed", 0)`, and a planner crosses a day boundary on
  every rollout. `main.py`'s `_CanaryEnv` lacks it and only gets away with that because
  the canary never crosses one.
- Exogenous market drift from the opponent-volume reconstruction built in Phase 2, over a
  trailing window, with floored products falling back to zero drift.
- **Never call `env.run()`/`env.step()` in the search loop.** Re-verified 2026-08-13 as a
  true isolate (same board, same actions, same turn count): **16.6x–38.6x** overhead
  across four runs against the recorded 36x. The spread is dev-machine noise on
  sub-millisecond figures; the decision is insensitive to it, since even the lowest
  observed ratio forbids it in an inner loop.
- Point the first rollouts at the **Day 0–10 opening** (`agent-design.md` §6.5) — **still
  the right prioritisation, re-confirmed rather than copied forward.** §6.5's opening was
  resolved by a 100-episode A/B over five hand-written candidates, so it is exactly the
  kind of coarse, discretely-parameterised decision a rollout can refine and a fixed
  heuristic cannot. Two additional targets are now equally live and were not when this was
  first planned: **the herd-growth path** (§6.9 lifted the ceiling from ~5–6 to ~8–10 but
  the ask still saturates above ~10 — a planner can test whether spending differently
  reaches further) and **the cow/sheep split** (Open Question 9, reopened by §6.9 and
  explicitly *not* answerable from that pass's data).

### Non-scope

**Re-confirmed structurally 2026-08-13, not copied forward.**

- **No minimax, ISMCTS, or determinization** (`agent-design.md` §4.1). Re-verified against
  the engine rather than assumed: `_apply_unit_action(farm, private, idx, action, ...)`
  (`kaggriculture.py:298`) receives **a single farm**, so it is structurally incapable of
  reading or mutating the opponent's tiles, units, shed or money; `interpreter()`
  dispatches per player over separate farms. The only shared mutable state is the market
  and town. **There is no adversarial game tree.** Unchanged since §4.1 was written.
- **No learned policy** (§4.2). The action space is a research-grade encoding problem.
- **No hand-rolled economic forward model** (§4.4). Use the real `interpreter()`.
- No general opponent modelling beyond the melon table and the drift reconstruction (§4.3).
- **No 2-day-or-deeper rollouts in v2.0.** Affordable (~10 candidates), but it halves the
  candidate set; measure it as a follow-up against the 1-day baseline rather than assuming
  depth beats breadth.
- **No `sell_floor` search axis in v2.0** — §1.8's posture already adapts it, and
  searching it duplicates a mechanism that is measured and working.

### Done means

- [~] Planner runs within the `actTimeout` **on the dev machine** with the §2.3 watchdog
      active: worst full turn **437.4 ms** of 1,000 across 50 episodes (~36,000 turns),
      **zero violations**, 18 bails, 0 abandonments, 0 faults. `[~]` not `[x]` because
      this is dev-machine measurement at §6.1's modelled 1.46x derate — **not** real
      Kaggle hardware, which needs a canary submission and cannot be claimed from here.
- [x] **≥14 candidate evaluations per decision at 1-day depth** — measured **14.4/decision**
      (432 candidates over 30 planning turns per episode) at the shipped 2-day depth.
- [ ] **v2 beats v1 head-to-head in ≥60% of 50+ self-play episodes.** **NOT MET, decisively:
      6W–44L–0T = 12.0% over 50 episodes, mean delta −$5,696 (sd $4,646, median −$6,524).**
      The gate did its job — it caught a regression a money-only floor would have missed.
- [ ] Final money vs. `starter` **≥ $76,700**. **N/A — v2 is not enabled.** The shipped
      agent is v1 and measures **$69,208** (8 seeds), byte-identical per seed to Phase 4c's
      figures, confirming the disabled path is a true no-op rather than an approximation.
- [x] **Watchdog behaviour covered by tests, and every guard proven to discriminate** by
      deleting it and confirming its test goes red: cold gate, between-candidate check,
      intra-rollout deadline, exception containment, candidate deduplication — 5/5.
      The between-candidate test did **not** discriminate on the first attempt (the
      intra-rollout deadline masked it); fixed by asserting `candidates_abandoned == 0`.
- [x] `PlannerState` is threaded explicitly like `RouterState` and **reset alongside it**
      in `main.py`'s episode-restart branch; covered by a test asserting two instances do
      not interfere.
- [x] Layer A purity assertion from Phase 4 still holds — `tests/test_portfolio.py` passes
      unchanged. Note rollouts hold a **fixed** intent for their duration (§2.3's
      "overwrite Layer A's output"), so they do not replay `portfolio.decide` at all.
- [~] Health metrics: no-ops **0**, plant losses **0**, shed discards **0** — but
      **68 animal losses** across the 50 v2 episodes against v1's 0. Same root cause as
      the loss: the planner prefers `hire_hands=8`, and a smaller crew misses feeding
      rounds. A genuine regression, and part of why Layer C ships disabled.
- [x] Vendored engine: §6.1 confirmed the sandbox import works (24/24 episodes), so this
      is **not** blocking. `agent/planner.py` imports the engine **lazily and defensively**
      and degrades to Layer A if the import fails, so an absent package cannot break a turn.

### Outcome (2026-08-14) — implemented, measured, **shipped disabled**

**The machinery is correct and reusable; the objective is what fails.** A rollout horizon
short enough to fit a 450 ms budget is shorter than this game's 2–10 day production lead
times, so the terminal score cannot see an investment pay back and systematically prefers
cash retention. The first implementation chose `land_target=1` 48 times, `hire_hands=8` 57
times and `sheep_target-1` 7 times — *every* pick a disinvestment — and lost by $11,312.

Crediting capital at acquisition cost and standing `yield_units` at marginal price (both
accounting corrections, not forecasts) recovers most of that and is the only configuration
that beats v1 on any arm: **+$2,054, 3/4 seeds, against `PASS`**. It does not survive a real
opponent: **−$5,696, 6/50, mirror**. That is the **fourth** time in this project a
`pass`-arm gain has evaporated under mirror play.

**Six implementation-time decisions the design pass did not specify are flagged for review**
in `docs/research/simulation-results-planner-scoring.md` — candidate deduplication,
hour-0-only search with adjustment replay, `_ROLLOUT_DAYS = 2` (which **overrides this
phase's own Non-scope**), the two extra scoring terms, the unmeasured drift window, and the
disable switch itself.

**Two defects in shipping code were found and fixed:** `_CanaryEnv` was missing `info`
(latent, flagged by the design pass, confirmed real), and **`agent(obs)` was silently
discarding the live `configuration`** — the harness truncates arguments to `co_argcount`,
so rollouts would have simulated `townCenterSellInterval: 12` against a live 24, doubling
melon absorption inside the search.

**317 tests pass** (was 296; +21 in `tests/test_planner.py`).

### Review outcome (2026-08-14) — **APPROVED FOR MERGE (disabled), with two test holes closed by the review**

**Verdict: merge. Layer C stays disabled.** Every safety claim was re-verified against the
shipped code rather than accepted from the report, and all of them hold. Two genuine test
holes were found by the reviewer and closed during the review; three further silent-fault
paths were found and are recorded as **blocking prerequisites for ever enabling the flag**,
not for merging it off.

**Independent re-verification (reviewer's own harnesses, not the implementation's):**

| check | method | result |
|---|---|---|
| Disabled path == `master` | ran both trees on the same 6 seeds via a `master` git worktree | **byte-identical money and health on 6/6** |
| Watchdog under stress | inflation injected **inside** the rollout loop (stricter than the implementation's post-hoc padding) on two board states | **0 `actTimeout` violations**; worst **458.3 ms (45.8%)** |
| `actTimeout` across the eval set | full v2 decision timed on 7 seeds spread over the 50 | **5,033 turns, 0 over 450 ms, 0 over 1,000 ms**, max 421 ms, p50 1.11 ms |
| Test suite | branch vs `master` | **319 vs 296**, both green |
| Dependency direction | import graph | clean; `planner` is a leaf, engine import is lazy and contained |

> The reviewer's worst case (458.3 ms) is **higher** than the implementation's reported
> 360.7 ms, and the difference is a finding rather than noise: the implementation padded
> cost *after* `_rollout` returned, which can never cross an intra-rollout deadline, so
> **its own stress test could not exercise checkpoint 3 at all** (`abandoned` was 0 in
> every row). Injecting the slowdown inside the loop does exercise it (`abandoned = 1`),
> and the design still holds — two rows exceed the planner's soft 450 ms budget by ~8 ms
> while staying far inside the hard 1,000 ms limit, which is exactly what the 550 ms of
> deliberate slack is for.

**Two UNGUARDED mechanisms found by systematic mutation, and closed.** The implementation
found one masked check and fixed it; the reviewer treated that as reason to assume more
rather than as the category being closed, and mutated **every** safety mechanism in
`agent/planner.py` and `main.py` in turn, running the whole suite each time:

| hole | why it mattered | closed by |
|---|---|---|
| `plan` passing `deadline_ms=None` to `_rollout` broke **no test** | checkpoint 3 could be silently *unwired in production* with the suite fully green — the existing test calls `_rollout` directly and proves the mechanism, never the wiring | `test_plan_actually_wires_the_deadline_into_the_rollout` |
| deleting the `_planner_state` reset in `main.py` broke **no test** | stale `worst_candidate_ms` would leak across episodes in a reused process and arm the cold gate on the previous episode's evidence | `test_main_resets_planner_state_between_episodes` |

Both were re-mutated after the tests were added and are now caught. The other 11 mutated
mechanisms were each already caught by a test targeting them specifically.

**Three further silent-fault paths, found by triggering them rather than reading code.**
These answer the review's own question — *are there other places where containment
produces a plausible-but-wrong result with no signal?* Yes:

1. **An engine-import failure is indistinguishable from a normal timeout.**
   `_load_interpreter` returning `None` makes `_rollout` raise `DeadlineExceeded`, which
   the caller counts as `bail_events=1, candidates_abandoned=1, fault_events=0` — the
   identical counter signature to legitimate time pressure. If the engine were ever
   unavailable live, the planner would report "bailing on time" forever and the search
   would never run, undetected. Root cause: `DeadlineExceeded` is overloaded as a generic
   "cannot evaluate" signal.
2. **A malformed `configuration` silently falls back to package defaults.**
   `_config_value` swallows and substitutes `constants.TOWN_CENTER_SELL_INTERVAL` (12)
   where the live game runs 24 — no counter, no log. This is the *same class* as the
   `agent(obs)` defect this phase just fixed: a rollout simulating a different game than
   is being played.
3. **`fault_events` is written but never read in shipping code.** Only research harnesses
   consult it, so in a live episode a contained fault is completely invisible — which
   undercuts the implementation's own remediation for the recursion incident.

**None of the three is a live risk while `_PLANNER_ENABLED = False`**, and none blocks
merging in that state. All three are **prerequisites for enabling it.**

### Ruling on the six implementation-time decisions

The review was asked to rule explicitly rather than let these pass silently.

| # | decision | ruling |
|---|---|---|
| 1 | Candidate deduplication | **ACCEPT.** Strictly correct, prevents provable waste, and directly guards the byte-identical-candidate class this project has hit three times. Tested. |
| 2 | Hour-0-only search, replaying the *adjustment* | **ACCEPT.** A day-intent is a daily decision, and caching the adjustment rather than a finished intent correctly preserves §1.8's within-day adaptation. Caveat if revived: no event-triggered re-plan, so a mid-day change in opponent posture is never reconsidered. |
| 3 | **`_ROLLOUT_DAYS = 2`, overriding this phase's Non-scope** | **Process ACCEPTED, evidence REJECTED as settled.** The Non-scope line asked for depth to be *measured rather than assumed*, and it was measured — so overriding it was procedurally legitimate and does **not** need to return through a planning pass before merge. But the supporting evidence is 4 seeds in the **`pass` arm**, which this project has now four times shown is not decisive, and the resulting configuration then lost 6W–44L in the arm that is. The override is therefore **moot rather than validated**. If Layer C is ever revived, depth must be re-derived in the mirror arm before being fixed at 2. |
| 4 | Terminal score extended with capital + standing yield | **ACCEPT the reasoning, REJECT as settled.** Both terms are genuine accounting corrections rather than forecasts, so they do not breach §4.2/§4.4 — a cow contributes its purchase price, a tile the units already on it. But they were selected on the same 4-seed `pass` arm as #3 and must be re-derived in the mirror arm before reuse. |
| 5 | Drift window = 24 turns, applied per rolled turn | **ACCEPT provisionally.** Honestly labelled unmeasured, and no safety property depends on it. Must be swept if revived. |
| 6 | `main._PLANNER_ENABLED = False` | **ACCEPT, emphatically.** The correct response to the measured result, and now test-guarded so an accidental flip fails the suite rather than the ladder. |

### Done Means, ruled individually

- [~] `actTimeout` on real Kaggle hardware — **dev-machine only**, independently confirmed
      (5,033 turns, 0 violations, max 421 ms). Stays `[~]`: no canary submission has run
      Layer C live, and the flag is off, so it cannot be claimed.
- [x] ≥14 candidate evaluations per decision — **14.4**, independently reproduced.
- [ ] **v2 beats v1 in ≥60% of 50+ episodes — NOT MET: 6W–44L–0T (12.0%)**, and the
      reviewer's 7-seed sample independently reproduced the direction (v2 lost 6 of 7).
- [ ] ≥ $76,700 vs `starter` — **N/A**, v2 disabled; the shipped agent is v1 at $69,208.
- [x] Watchdog covered by discriminating tests — **now stronger than claimed**: 13
      mechanisms mutated, 2 holes found and closed, all re-verified.
- [x] `PlannerState` threaded and reset — **was untested; now tested** (reviewer-added).
- [x] Layer A purity holds — `tests/test_portfolio.py` green; rollouts hold a fixed intent
      and never replay `portfolio.decide`, so the assertion is untouched.
- [~] Health metrics — the shipped agent is **0/0/0/0**, identical to `master`. The 68
      animal losses belong to the *enabled* configuration, which does not ship.
- [x] Vendored engine not required — the import is lazy and degrades to Layer A.

### Strategic ruling — **stop investing in search**

Recorded here because it changes what Phases 7–8 are for. Full reasoning in
`docs/state.md`'s Strategic Recommendation section.

**Layer C is dormant, not scheduled.** Phase 6 has now had a complete
design → implement → review cycle and lost decisively. The remaining defect is the
objective's inability to value production that matures after the horizon, and closing it
properly needs a learned or hand-built value function — §4.2 defers the first to v3 and
§4.4 forbids the second. There is no clearly-scoped experiment that fixes it; the one
already tried (accounting corrections) recovered a third of the gap against `pass` and
none of it against a real opponent.

**Recommended sequencing instead:** (1) the ladder analysis already scheduled as the next
task, on 34+ real competitive episodes; (2) then the idle-crew / `hire_hands`
investigation, informed by what the ladder shows; (3) Phase 7 resubmission on whatever
wins. Layer C is revisited only if the ladder identifies a gap that search uniquely
addresses **and** time remains after (2) and (3).

### Resolves

- Open Question 2 if it was deferred from Phase 3 — tile layout becomes something the
  rollouts can answer empirically rather than by A/B guess.
- **Open Question 9** (cow/sheep split and animal target at a herd of ~10), reopened by
  §6.9 and explicitly not answerable from that pass's supply-only data. `cow_target` and
  `sheep_target` are both search axes here, so the planner answers it per-state rather
  than as another fixed constant.
  > **Resolved 2026-08-20 by direct measurement, not by Layer C** (which remains dormant
  > by strategic ruling — `docs/state.md`). `docs/plans/priority-5/sheep-allocation.md`:
  > the shipped 2 sheep / 16 cow split is confirmed correct at the current herd size. A
  > ratio sweep on a corrected feed-gate substrate (the shipped gate over-approves a
  > second species per turn, inflating an apparent sheep win into a `pass`-arm health
  > violation) found no real portfolio benefit to any other split. This item no longer
  > needs Layer C if that phase is ever revived.

### Handoff to implementation — what is already decided

**Do not re-derive any of this; it is measured.** `docs/research/sim_planner_budget.py`
contains working reference implementations of `PlannerState`, the three watchdog checks,
`rollout_days_interruptible`, and `candidate_variants` — the implementation task is to
port them into `agent/planner.py` under the project's coding standards, not to redesign
them.

| decision | value | source |
|---|---|---|
| `_PLANNER_BUDGET_MS` | **450** (45% of `actTimeout`) | §2.3 |
| `_CANDIDATE_SAFETY_FACTOR` | **1.25** | §2.3 |
| `_COLD_START_CANDIDATE_MS` | **40** | worst measured 1-day cost, rounded up |
| intra-rollout `check_every` | **1** (every turn) | 4 produced a 1,171 ms violation |
| rollout depth (v2.0) | **1 day** | 2-day halves the candidate set |
| candidate count | **~17** | 1 baseline + 16 perturbations |
| env stub fields | `configuration` **and `info`** | `_end_of_day` reads `env.info` |

### Review before authorizing Phase 7

The head-to-head result over ≥50 episodes, not a handful. A 60% gate measured over 10
games is noise. **Additionally: confirm zero `actTimeout` violations on real Kaggle
hardware with the watchdog active** — the design pass validated it on the dev machine at a
1.46x modelled derate, which is evidence, not proof, for the live sandbox.

---

## - [x] Phase 7 — Second Submission and Monitoring (closed 2026-09-30)

**Goal:** v2 on the ladder, and a lightweight routine for watching it.

### Scope

- Submit v2 with the canary instrumentation removed (or reduced to cheap p95 logging).
- Remember only the **latest 2 submissions** are active in matchmaking *and* final
  evaluation. Keep v1 as the second active submission until v2's rating is established.
- A monitoring routine, run periodically rather than continuously
  (`docs/game/kaggriculture-getting-started.md`):

  ```bash
  kaggle competitions submissions kaggriculture          # status + submission IDs
  kaggle competitions episodes <SUBMISSION_ID> -v        # CSV episode list
  kaggle competitions leaderboard kaggriculture -s       # standing
  kaggle competitions replay <EPISODE_ID> -p ./replays   # replay JSON
  kaggle competitions logs <EPISODE_ID> 0 -p ./logs      # agent logs
  ```
- Pull replays of **losses** specifically and run them through the Phase 1 board
  inspector. Losses against real opponents are the only competitive intelligence
  available — `docs/state.md` records that Kaggle's forum and notebooks are JS-rendered
  and unreadable by available tooling.
- Feed anything learned back into `docs/state.md` and `docs/project_log.md`.

### Non-scope

- No v3 work — that is Phase 8 and strictly conditional.
- No reactive re-submission on single-episode outcomes; ratings need episodes to settle.

### Done means

- [ ] v2 submitted, Validation Episode passes, rating accumulating.
- [ ] Monitoring routine documented and run at least twice, with results in
      `docs/project_log.md`.
- [ ] At least three loss replays pulled and analysed through the board inspector, with
      findings recorded.
- [x] A decision recorded: is v2 holding a **stable top-10 rating**? **No** — recorded
      2026-09-30. The final evaluated pair was (56672643 `kunaldesale2408_ttv1`,
      56627705 `evgendvorkin_kaggriculture`) at 1647.8 and 1542.4, against a top-10 cutoff of
      **2837.1**. Both are the two strongest public agents measured; the team finished **rank 1821 of
      10,198 (top 17.9%)**. The blocking finding is in
      `docs/state.md` §3: eleven public agents from seven families all score **6-11** in the
      real recorded top-band games, including the strongest (40-0 over the field in the
      public world) and the weakest serious one — strength acquired in the public world does
      not transfer, so rank 10 is not reachable from the public pool. **Phase 8 was therefore
      never reached and its trigger is moot**: the competition ends today.
      - **Yes → stop.** All top-10 places pay $5,000 identically (`docs/spec.md` §2) and
        the rating is indifferent to coin margin. There is no economic return on 1st over
        10th, and further changes only add regression risk to a working submission.
      - **No → evaluate Phase 8's three conditions.**

### Review before authorizing Phase 8

Whether v2 is genuinely plateauing below top-10, or simply has not accumulated enough
episodes yet. These look identical early and lead to opposite decisions.

---

## - [~] Phase 8 — Conditional v3 (Learned Value Function) — NEVER REACHED, trigger not met
and moot (the competition ends 2026-09-30).

**Not scheduled. Triggered only by Phase 7 results.** No dates apply — if the conditions
are not met, this phase never happens, which is the expected outcome.

### Trigger — all three must hold (`agent-design.md` §3.3)

- [ ] v2 is submitted and validated on the live ladder.
- [ ] It demonstrably plateaus **below** a top-10 rating (with enough episodes to
      distinguish plateau from noise).
- [ ] Profiling attributes the gap to **evaluation quality** — the rollout scoring is
      wrong — rather than to plan enumeration being too narrow. **If it is enumeration,
      widen the candidate set instead; that is far cheaper.**

### Scope (if triggered)

Regress state features → final money on logged rollouts; use the model to truncate Layer C
rollouts early, evaluating more candidates in the same budget. Scalar output, small model,
CPU-trivial, **no action-space encoding required** — which is precisely what makes this
tractable where a learned policy is not.

### Non-scope

- Not a learned policy. Not self-play RL. See `agent-design.md` §4.2.

### Done means

- [ ] Value model trained on logged rollouts, inference cost measured on the Kaggle
      derate, and v3 beats v2 in **≥55% of 100+ self-play episodes** (§5.3).
- [ ] Submitted only if that gate passes; otherwise v2 remains the final submission.

---

## Scope note for the next experiment (`_ANIMAL_FETCHERS`) — added 2026-08-15

The strawberry/fertilize/hire pass (`docs/research/simulation-results-strawberry-portfolio.md`)
changes what the already-scoped `_ANIMAL_FETCHERS` experiment should carry alongside it.

**Add to what it measures:**

- **Melon tile count and melon revenue**, not just herd and money. §6.8's melon absorption
  figure is **overstated 2.3×** — the live engine (1.32.6) consumes a flat 1 unit/interval
  where 1.32.4 ramped 1 → 2 → 4, so live season absorption is **~30 units, not ~70**. We
  plant ~11.5 tiles ≈ 69 units into it and finish **glutted** ($40 realized vs a $250 base,
  inventory +144 above `I0`). **Cutting melon is the one portfolio change found so far that
  *frees* crew capacity rather than demanding it**, which makes it a natural second axis for
  a throughput experiment rather than a separate pass.
- **Same-day watering headroom for new plantings** — plants planted but unwatered that day.
  This is the gate that blocked strawberry, and it is the same crew ceiling
  `_ANIMAL_FETCHERS` targets from the animal side. If the fix moves it, re-run
  `sim_strawberry_portfolio.py` unchanged.

**Do NOT add:**

- **Melon fertilization.** Rejected on structural grounds, not capacity: melon reaches its
  `max_yield` cap during day 10 unfertilized and `HARVEST` is illegal until age 10, so
  fertilizer buys **+0 units** at any crew capacity. Measured **−$6,811 mirror / −$18,634
  vs `pass`, 8 animals starved.** Freeing crew time cannot change a zero gross benefit.

**Environment prerequisite, and it is not optional.** The live game runs
**`kaggle-environments` 1.32.6**; this repo has **1.32.4** installed, and the diff contains
**four behavioural changes** (shop unlock with replacement, the town-centre schedule
deletion above, `townCenterSellInterval` default 12 → 24, and `PLACE` resolving before the
`LOCKED` guard). **Run `pip show kaggle-environments` and either upgrade to 1.32.6 or patch
the divergences before trusting any further local measurement** — otherwise the experiment
measures a game the competition is not running. See `CLAUDE.md`'s absorption-table warnings
and `sim_strawberry_portfolio.py::_patch_live_shop_unlock`.

## Known Risks — latent defects, tracked but not scheduled

Distinct from the Backlog below: these are **defects or defect-shaped risks in code that
already ships**, not ideas. None is currently authorized work, but none should be
rediscovered from scratch either. Fix them when a phase is already touching that code.

### R1 — the feed-security gate — **RESOLVED AND IMPLEMENTED 2026-08-12; the diagnosis below is half wrong and is retained as the record**

> **Read `agent-design.md` §6.9 first — it carries the decision, the shipped
> implementation, and the fresh acceptance baseline.** Planning evidence:
> `docs/research/simulation-results-feed-gate.md`, script
> `docs/research/sim_feed_gate.py`. Acceptance evidence:
> `docs/research/sim_feed_topup_acceptance.py`.
>
> **Outcome: do not redesign the gate. Buy the feed instead.** Four gate redesigns (a
> trailing-production mean, a standing-wheat projection, a stock-floor × flow-ceiling
> hybrid, and a four-value sweep of `_FEED_DAYS_BUFFER`) were built and measured. **Every
> one lost money in both arms.** Adding a market `BUY_PRODUCT WHEAT` top-up while leaving
> the gate exactly as shipped is worth **+$6,734 mirror / +$9,048 vs `pass` / +$9,051 vs a
> ladder archetype, 8/8 seeds in all three**, moving the peak herd 6.5 → 10.0 with animal
> losses still at **0.00** and the health gate clean on all 24 episodes.
>
> **Implemented the same day, in `agent/routing.py`: four module constants and
> `_wheat_topup_order`, inserted into `_market_orders` ahead of the sells.**
> `feedable_herd_growth`, `_FEED_DAYS_BUFFER`, `_sell_orders` and `agent/portfolio.py` are
> all untouched, exactly as scoped. The load-bearing regression test
> (`tests/test_raising_the_cow_target_changes_the_realized_herd`,
> `tests/test_routing.py`) was confirmed to **fail** on pre-fix `master` — `cow_target` 8
> and 16 were byte-identical on all 8 seeds checked (peaks 7/8/8/6/6/9/6/8, pairwise
> equal) — before the fix landed, and passes after. 296 tests pass (was 286; 10 new).
> Fresh 20-episode acceptance run, `env.run(["main.py", opponent])`, live
> `townCenterSellInterval: 24`: **$69,692 mean vs `starter` / $69,567 vs `random`, 20/20
> above the $25,000 gate, 0 animal losses across all 40 episodes** — up from Phase 4b's
> $59,644 / $59,386, a gain landing within a few percent of the planning pass's mirror-arm
> prediction.
>
> **The sentence below that says production is healthy is the one that was wrong.**
> Sustained wheat production is ~5.5 units/day against a herd of 5 eating 5/day, so the
> gate's negative headroom is accurate, not an artifact. Production is also *bursty* (one
> `HARVEST` per tile per ~5 days), which is why every flow estimator deadlocks and why the
> shed stock — the running integral of that flow — is the better estimator. The "~4 units/day
> against a 16-tile target" figure below is right and is the actual constraint; what the
> entry got wrong was inferring that the *gate* was therefore mis-specified.
>
> Two sub-claims below **survive** and are now closed by the same change: the late-season
> animal purchases that cannot pay back are handled by `_FEED_TOPUP_LAST_DAY = 21` (a cow's
> `first_yield_day` is 8), and animals finishing unplaced in the shed is a *placement*
> throughput limit, now the next binding constraint. The day-22 purchase cutoff measured at
> +$364/+$454 below is superseded by a change worth an order of magnitude more.
>
> **Owner corrected 2026-08-13 during review: this is Phase 4c, NOT Phase 6.** The
> original entry named Phase 6 as owner on the assumption that R1 needed the rollout
> planner to answer "how large a herd is sustainable" empirically. It did not — a
> simulation pass answered it, and the fix is portfolio economics in exactly the same
> category as Phase 4b's cow reversal. **Phase 6 (the search/planning layer, `planner.py`)
> has not started and is unaffected by this work.** Shipped on branch
> `phase-4c-feed-gate-topup`, not merged — per this project's standing boundary this
> changes core portfolio economics again and gets the same depth of review as Phase 4b,
> not a short confirmation pass.

**Original entry, retained (found by the Phase 4 review, not fixed then):**

`routing.feedable_herd_growth` approves a `BUY_ANIMAL` when the **shed holds**
`_FEED_DAYS_BUFFER × (herd + 1)`. That is a stock test. It says nothing about whether
wheat *production* can sustain the herd afterwards, and the two diverge exactly when
throughput improves: Phase 4's assignment-order fix let the farm bank ~16 shed wheat
across days 17-21, the gate spent that stock on animals, and the herd then ran a
permanent deficit against ~4 units/day of actual wheat throughput from the 4-6 wheat
tiles the crew keeps standing against a 16-tile target. **This is the real mechanism
behind Phase 4's 1.47 → 2.85 animal-loss regression** (finding R1); the previously
recorded cause, wheat's day-26 planting cutoff, is refuted — the shed reaches zero on
day 24 with wheat still being planted through day 27.

Two adjacent leaks of the same shape: a goose bought after ~day 25 cannot produce at all
(`first_yield_day` 4) and is a straight $300 loss, and animals sometimes finish the
episode unplaced in the shed (one seed ended holding 2 GOOSE + 2 SHEEP = $1,600 scoring
zero). `_crop_targets` already applies a planting cutoff per §2.5; `geese_target` /
`sheep_target` have no equivalent.

**Measured, so it is a finding and not a hypothesis (CLAUDE.md rule 7 — configuration:
`portfolio.decide` as shipped, 8 seeds, both opponents).** Adding an endgame animal-purchase
cutoff at day 22 is worth **+$364 vs `pass` and +$454 vs mirror, with animal losses
unchanged at 2.38/episode**. That is the point: capping *when* we buy recovers a little
wasted capital but does **not** fix the losses, because the losses are a flow problem.
A flow-aware gate (approve against sustained wheat throughput, not banked stock) is the
actual fix and is not a one-line change.

**Why not fixed here:** it costs ~$800/episode against a $40,065 mean and the phase is at
its merge gate; the competition clock, not this, is the binding constraint (Phase 5's
rationale). Natural owner: **Phase 6**, which is already re-deciding purchase timing
through rollouts and can answer "how large a herd is sustainable" empirically rather than
by another hand-tuned threshold.

### The router waters plants that are already decaying (found during R1's pass, not fixed)

Nothing in `routing.scan_tasks` or `actions.guarded_water` consults a plant's
`max_lifespan_step`, so a one-time crop past its lifespan — which `_decay_plants` is
draining one `yield_unit` at a time until it turns into a `WEED` — is still queued for
`WATER` and still assigned a unit. Caught as a `postcondition_failure` while tracing R1's
candidates: step 323 (day 13, hour 10), a `WATER` on a MELON planted day 0 with
`max_lifespan_step = 312` and `yield_units = 1`, which the engine turned into a `WEED` on
that same step.

Cost is small and bounded — one wasted action per affected tile, and it fired on 3 of 8
seeds in one arm — but it is the same class as every other precondition in development
rule 3, and the check is cheap (`tile["max_lifespan_step"] < 0 or step < tile["max_lifespan_step"]`).
The tile should be `HARVEST`ed if mature and otherwise left to become a `WEED` for the
`DIG` tier. **Not measured for value**, so it is a hypothesis about the size, not a
finding — fix it opportunistically when a phase is already in the guard table.

### `_hire_orders` shares the land bug's shape (found during Phase 3.5, not fixed)

`agent/routing.py`'s `_hire_orders` stops early on affordability (`if money < cost:
break`) and only runs at `hour == 0`. A cash-poor hour 0 therefore yields fewer hands
for that **whole day**, with no retry once the morning's sales land — structurally the
same "one-shot attempt, silently abandoned" pattern as the `BUY_LAND` day-list that
Phase 3.5 fixed (§2.4a, §2.4b).

**Why it was not fixed with the land bug:** it self-corrects the next morning, so the
blast radius is one day of reduced action budget rather than a permanently capped farm.
Phase 3.5's scope was explicitly narrow and the instruction was to flag rather than
widen. **Not measured** — the cost is unquantified, and per CLAUDE.md rule 7 that means
it is a hypothesis, not a finding. Natural owner: Phase 4, which is already rewriting
what produces `hire_hands`.

### Latent guard risks carried from the Phase 3 review

Both are real but currently unreachable, because no shipping caller exercises them. Full
detail in Phase 3's "Review outcome (2026-08-09)" section, follow-ups N4 and N5.

- **`guarded_drop`'s room check prevents only *total* loss.** The engine's `DROP` runs
  `del inv[item]` unconditionally and destroys whatever does not fit. `routing.py` never
  calls it — `DELIVER` uses the per-item, non-destructive `PLACE` — so this is latent.
  Worth splitting §2.2's combined `PLACE (shed drop) / DROP` guard-table row before
  anything does call it.
- **`guarded_sell` / `guarded_place_shed_drop` do not validate `n > 0`**, which
  `_parse_order` rejects. Every current caller filters first.

---

## Future Ideas / Backlog — Explicitly Out of Scope

Recorded so they are not lost, and **fenced so they are not pulled into an earlier
phase.** Nothing here is authorized work. Revisit only after Phase 7.

### Market manipulation (deliberate price crashing)

Take a small position in a good the opponent is heavily invested in — melon, wool, or
fertilizer, all of which have shared headroom in the tens-to-low-hundreds of units — purely
to crash its price and reduce their banked total. Scoring is **relative**: a dollar denied
to the opponent is worth as much as a dollar earned, and the rating ignores margin
entirely, so a cheap denial that flips a close game is worth more than a large gain in a
game already won.

**Why deferred:** it requires self-play data that does not exist, and it risks weakening
our own economy — the tiles and actions spent crashing their market are tiles and actions
not spent on geese — for an unproven payoff. It is also only worth anything in close
games, which we cannot identify reliably in-episode (`farms[opp]["money"]` excludes their
hidden shed, up to 100 items). **Revisit only after v2 is stable and only if v2 plateaus
short of top-10.**

### Fertilizer as a yield multiplier (as distinct from a sale good)

Phase 4 treats collected fertilizer purely as a good to sell. `FERTILIZE` also doubles a
plant's per-day yield bonus for 3 days (on days the plant is also watered), which could
raise wheat feed throughput or melon units-per-tile. Unanalysed: whether applying
fertilizer beats selling it, and whether that answer changes once melon's market ceiling
binds. **Revisit as a Phase 6 rollout experiment — it is exactly the kind of question the
planner can answer empirically.**

### Cow / milk reconsideration

Currently zero cows (`agent-design.md` §1.6): milk floors at 76 units, a cow costs $400
and yields 39/season. But the 3.3x `CARE` multiplier is high and milk's first ~50 units
are worth $5,430. Worth one rollout experiment once tiles stop being the binding
constraint.

### Imitation learning from downloaded top replays

`kaggle competitions replay <EPISODE_ID>` makes other agents' replays available. The Kore
Fleets precedent (~200M state-action tuples from top-5 replays) shows this works — but it
needs a mature bot pool that does not exist yet, and it has the same action-space encoding
problem that rules out an RL policy (`agent-design.md` §4.2). **Late-season option at best.**

### Opponent shed estimation

`farms[opp]["money"]` understates the opponent by up to 100 shed items — a five-figure
blind spot at melon or wool prices. A bounded estimate from their public tile layout and
observed sell volume is possible. Only matters for endgame decisions that
`agent-design.md` §2.5 deliberately made *not* depend on a money comparison, so the value
is low unless a specific decision starts needing it.

### Multi-quadrant layout optimization

Which quadrant hosts which asset type, given hands spawn at board centre and lose ~9 of 24
actions walking to far corners. Phase 3 makes a reasonable choice; a rollout-driven
optimization could improve it. Low priority relative to the opening build order.
