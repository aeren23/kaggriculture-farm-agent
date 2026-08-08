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
| 3 | Routing and execution (Layer B) | **Implemented on `phase-3-routing-execution`, awaiting review — not merged** |
| 4 | Portfolio layer (Layer A) and v1 completion | Not started |
| 5 | First live submission + hardware canary | Not started |
| 6 | Planning/search layer (Layer C, v2) | Not started |
| 7 | Second submission and monitoring | Not started |
| 8 | Conditional v3 | Conditional — not scheduled |

**Current phase: Phase 0-2 merged to `master` (fast-forward). Phase 3 (`agent/routing.py`,
G1–G7 in `agent/actions.py`, `tests/test_routing.py`) is implemented on branch
`phase-3-routing-execution` and awaiting developer review before merge — see the Done
Means section below for the honest measured result, including one bar (zero
plant/animal losses on every seed) that is not fully met and why.**

Update this table *and* the phase checkboxes below as work completes. Also update
`docs/state.md` and append to `docs/project_log.md` at each phase boundary, per
`docs/rules/logging-standards.md`.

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

## - [ ] Phase 3 — Routing and Execution (Layer B)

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
      What remains is section 6.5's own resolved `_FEED_DAYS_BUFFER = 2` feed-security
      rule genuinely not being enough buffer against WHEAT's bursty (not smooth)
      production on some seeds: 15-seed sweep at the resolved value found plant losses
      0–2/episode (mean 0.73) and animal losses 0–9/episode (mean 3.47), never cascading
      or repeating on one animal. Raising the buffer to 3–6 cut this substantially but
      was reverted after a sweep found it delays section 6.5's *other* resolved decision
      (`geese from day 4`) past day 20 on some seeds — trading one resolved decision away
      to look better against a different one. Full writeup: `tests/test_routing.py`'s
      module docstring and the 2026-08-08 `project_log.md` entry. Likely needs either
      Phase 4 pacing herd growth against actual wheat throughput, or Phase 6
      look-ahead — not a further Phase 3 buffer tweak.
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
- [x] Every animal receives `CARE` every day it is alive — `CARE` sits in tier 3 of
      `_TIER_ORDER`, ahead of `HARVEST`/`BUILD`/`PLANT`, and is checked directly by
      `_task_still_valid`.
- [x] Geese are harvested at least every other day — `HARVEST` outranks `BUILD`/`PLANT`
      in `_TIER_ORDER` and persists as an assignment until `yield_units` is drained.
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

### Review before authorizing Phase 4

Read the board inspector output for days 1, 10 and 25, and `tests/test_routing.py`'s
15-seed sweep result. The gate this phase actually clears is **routing-caused** loss:
`postcondition_failures` and `shed_discard_events` at exactly 0/15 seeds, both real
bug classes when nonzero and both fixed here. The residual loss that remains
(0–9 animals, 0–2 plants per episode depending on seed) traces to section 6.5's own
resolved 2-day feed-security buffer against bursty WHEAT production, not to a routing
miss — see the Done Means section above and `tests/test_routing.py`'s module docstring
for the full evidence trail. **Developer call needed:** whether this residual is
acceptable to carry into Phase 4 (which could pace herd growth against measured wheat
throughput and likely close most of the remaining gap), or whether it blocks the merge
pending further work.

---

## - [ ] Phase 4 — Portfolio Layer (Layer A) and v1 Completion

**Goal:** v1 is feature-complete per `agent-design.md` §3.1 and clears the absolute
economic gate.

### Scope

- `agent/portfolio.py` — Layer A per `agent-design.md` §2.1, running once per day at
  `hour == 0` plus cheap event triggers. **Must be a pure function of state**, with no
  accumulated history that cannot be reconstructed from an observation — Phase 6 replays
  it inside rollouts.
  - Target asset counts from §1.6: ~20 geese, ~15–17 wheat tiles, ~10–15 melon tiles,
    1–2 sheep, zero cow/tomato/strawberry.
  - `BUY_LAND` timing — all three quadrants ($7,000) pay for themselves; the question is
    *when*, gated on having the hands to care for the new tiles.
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

- [ ] **Final money ≥ $25,000** vs. `starter` — the absolute gate from `docs/spec.md` and
      CLAUDE.md. This is the phase's primary criterion.
- [ ] `env.run(["main.py", "random"])` runs with no errors.
- [ ] `env.run(["main.py", "starter"])` beats `starter` (smoke test only — `starter` nets
      just +$504/season and beating it proves nothing on its own).
- [ ] No `actTimeout` violations across a full 720-turn episode.
- [ ] Silent-no-op count near zero; zero plant/animal losses; zero shed discards — all
      three sustained from Phase 3.
- [ ] Fertilizer collected on essentially every animal-visit turn and sold before the
      market floors.
- [ ] `main.py` (or bundled `.tar.gz`) is under the 100 MiB limit.
- [ ] Portfolio layer verified pure — same state in, same `DayIntent` out, no hidden
      history. Assert this in a test; Phase 6 depends on it.
- [ ] Results across ≥20 episodes recorded in `run_log.jsonl`, and §1.9's estimated
      economics compared against measured reality (the estimate is arithmetic, not a
      measurement — update `agent-design.md` §1.9 and §5.3 with real numbers).

### Resolves

- **Open Question 3** — whether a second melon cycle is ever correct, or whether the
  season-long 158-unit ceiling makes it dead capital.

### Review before authorizing Phase 5

The $25,000 gate, and the gap between measured and estimated season economics. If actual
finishes land far below §1.9's model, find out which line is wrong *before* submitting —
but do not let that investigation delay Phase 5 by more than a day (see Phase 5's
rationale).

---

## - [ ] Phase 5 — First Live Submission + Hardware Canary

**Goal:** get on the ladder, and replace the assumed 8x hardware derate with a measured
number.

**This phase is not optional and not deferrable.** The competition clock is running
(deadline **September 23, 2026**) and **no submission has been made**. Submit as soon as
Phase 4's gate passes, before further polish, for two time-sensitive reasons:

1. **Rating reliability improves with episode count over real time.** Every submission
   keeps playing episodes until the competition ends, and newer bots play more frequently
   to establish a rating faster. A bot submitted a week earlier has a week more evidence
   behind its rating at final evaluation.
2. **The canary result gates Phase 6's entire design budget.** `agent-design.md` §2.3
   sizes the planner to ~40 day-rollouts per turn on an *assumed* 8x derate that has
   never been measured (§6.1). Building Phase 6 against a guess is avoidable.

**Submitting carries no financial risk.** Prizes are decided once, at final evaluation
after the deadline (`docs/spec.md` §5). The only cost of an early or imperfect submission
is normal daily-budget usage (5/day, latest 2 active) and some rating noise. There is no
reason to trade ladder time for polish.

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

### Non-scope

- No planner work — Phase 6 does not begin until the canary result is in hand.
- No strategy changes in response to early ladder results; one submission's rating is
  noise, not signal.
- Do not burn the 5/day budget on tweaks. Submit meaningful iterations only, and let each
  settle a day or two so it accumulates episodes (`docs/spec.md` §4).

### Done means

- [ ] Kaggle CLI installed, authenticated, and competition rules accepted (verified via
      `kaggle competitions list --group entered`).
- [ ] `submission.tar.gz` builds reproducibly and is under 100 MiB.
- [ ] Submission accepted and the Validation Episode **passes** (status is not `Error`).
- [ ] Agent logs downloaded via `kaggle competitions logs`, and the **measured Kaggle
      hardware derate factor** is recorded in `agent-design.md` §6.1, replacing the
      assumed 8x.
- [ ] Recomputed rollout budget written into `agent-design.md` §2.3 — day-rollouts per
      turn at the *measured* speed, not the assumed one.
- [ ] `kaggle_environments` import behaviour inside the sandbox is confirmed one way or
      the other, and the vendor-or-import decision for Phase 6 is recorded.
- [ ] At least a handful of real episodes played; results and rating noted in
      `docs/state.md`.

### Resolves

- **Open Question 4** — measured `actTimeout` headroom on Kaggle hardware. This is the
  phase's second reason to exist.

### Review before authorizing Phase 6

The measured derate number, and whether it changes Phase 6's scope. If the real factor is
20x rather than 8x, the rollout budget drops from ~41 day-rollouts per turn to ~16 and the
candidate set must shrink — better to know before writing the planner than after.

---

## - [ ] Phase 6 — Planning / Search Layer (Layer C, v2)

**Goal:** the intended competitive submission. Begins **only** after Phase 5's canary
result is in hand.

### Scope

- `agent/planner.py` per `agent-design.md` §2.3, sized to the **measured** budget from
  Phase 5.
- Candidate **day-intent** enumeration — `{n_hands, plant_mix, buy_land, n_geese_to_buy,
  melon_posture, fertilizer_sell_schedule, sell_schedule}`. ~10–20 candidates differing
  along one axis each: coordinate-wise improvement over a sensible default, not exhaustive
  search.
- Rollout: `deepcopy` the reconstructed engine state → overwrite Layer A's output with the
  candidate → roll forward 1–3 days by calling `interpreter()` **directly**, with Layer B
  as our rollout policy and `PASS` for the opponent → apply exogenous drift → score by
  Δ(money + shed liquidation value at current marginal prices).
- Exogenous market drift from the opponent-volume reconstruction built in Phase 2, over a
  trailing window, with floored products falling back to zero drift.
- **Never call `env.run()` in the search loop** — it costs 4.7 ms/step against
  `interpreter()`'s 0.129 ms/step, a 36x overhead that is entirely its per-step deepcopy
  and JSON logging.
- Point the first rollouts at the **Day 0–10 opening** (`agent-design.md` §6.5) — the
  design flags it as the likely largest single improvement over a naive v1.

### Non-scope

- **No minimax, ISMCTS, or determinization** (`agent-design.md` §4.1). Affordable, but
  there is no adversarial game tree — the farms are physically separate.
- **No learned policy** (§4.2). The action space is a research-grade encoding problem.
- **No hand-rolled economic forward model** (§4.4). Use the real `interpreter()`.
- No general opponent modelling beyond the melon table and the drift reconstruction (§4.3).

### Done means

- [ ] Planner runs within the `actTimeout` on real Kaggle hardware at the measured derate,
      with the candidate set trimmed until it fits if necessary.
- [ ] Rollouts-per-decision recorded and compared against the Phase 5 budget.
- [ ] **v2 beats v1 head-to-head in ≥60% of 50+ self-play episodes** (`agent-design.md`
      §3.2). This is a meaningful gate — unlike `starter`, v1 is a real opponent.
- [ ] Final money vs. `starter` **≥ $40,000** per §5.3's tier target.
- [ ] Layer A purity assertion from Phase 4 still holds (rollouts replay it).
- [ ] No regression in the Phase 3–4 health metrics: no-ops near zero, zero plant/animal
      losses, zero shed discards.
- [ ] Vendored engine (if Phase 5 determined it necessary) is byte-identical to the
      installed version and pinned in `pyproject.toml`.

### Resolves

Open Question 2 if it was deferred from Phase 3 — tile layout becomes something the
rollouts can answer empirically rather than by A/B guess.

### Review before authorizing Phase 7

The head-to-head result over ≥50 episodes, not a handful. A 60% gate measured over 10
games is noise.

---

## - [ ] Phase 7 — Second Submission and Monitoring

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
- [ ] A decision recorded: is v2 holding a **stable top-10 rating**?
      - **Yes → stop.** All top-10 places pay $5,000 identically (`docs/spec.md` §2) and
        the rating is indifferent to coin margin. There is no economic return on 1st over
        10th, and further changes only add regression risk to a working submission.
      - **No → evaluate Phase 8's three conditions.**

### Review before authorizing Phase 8

Whether v2 is genuinely plateauing below top-10, or simply has not accumulated enough
episodes yet. These look identical early and lead to opposite decisions.

---

## - [ ] Phase 8 — Conditional v3 (Learned Value Function)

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
