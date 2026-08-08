# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-08

## Current Phase

### **Phase 0-2 merged to `master`. Phase 3 implemented on `phase-3-routing-execution`, awaiting developer review — not merged.**

`agent/routing.py` (priority loop, dispatch, market orders) and G1–G7's guards in
`agent/actions.py` are both built and tested (242 tests pass, `uv run pytest`). One Done
Means bar is **not fully met and is flagged for review, not hidden**: zero plant/animal
losses does not hold on every seed. Full detail in `docs/project_plan.md`'s Phase 3
Done Means section, `docs/architecture/agent-design.md` §6.5's Phase 3 addendum, and
`tests/test_routing.py`'s module docstring. Short version: eight real correctness bugs
were found via full-episode tracing and fixed (a same-turn PLANT seed-reservation race,
an animal-fetch priority inversion, two Phase 1 telemetry false-positive classes at
day-boundary turns, a feed-capacity overcounting bug, a too-late planting-cutoff risk,
and a grower-share BUILD-vs-PLANT priority inversion that was starving WHEAT
replanting) — after which `postcondition_failures` and `shed_discard_events` both sit
at exactly 0 across a 15-seed sweep. What remains is section 6.5's own resolved 2-day
feed-security buffer genuinely not covering WHEAT's bursty production on every seed
(0–9 animals lost, 0–2 plants lost per episode depending on seed); raising the buffer
was tried and reverted because it broke a *different* resolved decision (geese from
day 4).

Phase 2 is on branch `phase-2-state-and-actions` and went through **three** review passes:
an initial full review (findings F1–F5), a fix-up pass (F1 and F4 fixed), and a
merge-gate pass that pulled F2's constants verification forward and systematically
re-derived every guard from engine source. Full detail in `docs/project_plan.md`'s
Phase 2 section.

**Everything blocking is closed. 203 tests pass.**
- **F1 (fixed, independently re-confirmed):** `guarded_harvest` takes `day` and rejects
  immature one-time crops. Previously `yield_units > 0` alone approved a guaranteed
  10-day silent-no-op window on every melon tile.
- **F4 (fixed):** opponent-volume reconstruction now validated against a genuinely
  non-zero, non-wheat opponent in both buy and sell directions.
- **F2 (closed early, not deferred):** `tests/test_constants.py` — **147 assertions**
  covering every value in `agent/constants.py` against engine source, importing engine
  objects rather than copy-pasting expectations. **Every constant was already correct**;
  no transcription errors existed. Includes a guard that fails if a new constant is added
  without a covering assertion.
- **Three further F1-class gaps found and fixed during the merge-gate pass:**
  `guarded_water` missed `watered_today` (highest-frequency action in the game),
  `guarded_feed` missed `fed_today`, and `guarded_buy_shed_item` missed the engine's
  money check. All three are F1's exact shape — a second, unrelated field gating an
  action the guard didn't inspect. A guard-vs-engine audit harness now reports **zero
  remaining gaps** across every guard that exists.
- **`agent-design.md` §2.2's guard table was rewritten from engine source** — 15 rows
  instead of the original 7. This was the actual root cause of F1: the design document
  was wrong, and `actions.py` faithfully matched it.
- **F3, F5 (left as-is, informational):** the round-trip benchmark measures a near-empty
  board rather than the full board §2.3's rollout budget is sized against; one
  deepcopy-isolation test asserts something that can't fail. Neither blocks anything.

**Carried into Phase 3 — G1–G7:** seven actions still have no guard at all (`CARE`,
`COLLECT_FERTILIZER`, `DIG`, `PICKUP`, `DROP`/`PLACE` shed-drop, `SELL`, `BUY_SEED`).
Their engine preconditions are already re-derived and written into Phase 3's checklist.
Left unbuilt deliberately: with no caller, their signatures would be guesses — F1 showed
what that costs.

**Correction to a claim made in the Phase 2 commit/log:** "verified byte-for-byte against
the engine" was true only of `MARKET_PARAMS` at the time. It is now true of every
constant, via `tests/test_constants.py`.

`docs/project_plan.md` is the running source of truth for phase progress, updated in
place; this file summarizes status.

**Time remaining to deadline: ~7 weeks** (deadline September 23, 2026).

## What's Done

**Game mechanics — verified against ground truth**
- Reference docs compiled under `docs/game/` (how-to-play, getting-started,
  quick-start-agent, competition-mechanics-faq).
- `kaggle-environments` installed; the real engine
  (`kaggle_environments/envs/kaggriculture/kaggriculture.py`, 1,063 lines) read in full
  and used as ground truth to check every load-bearing claim in the summary docs.
- **5 factual errors corrected** in `kaggriculture-how-to-play.md`, each with a
  source-line citation in that file's Changelog: `CARE` bonus is `+1` not `+2`; unfed
  animals still produce the base unit on a production day; ongoing-crop `max_yield` is a
  *lifetime* production cap (tomato/strawberry = 4 units total, not a rate); same-turn
  `DROP`→`SELL` is legal (no forced overnight batching); `PLANT` silently no-ops on a
  `WEED` tile.

**Strategy — decided**
- `docs/research/strategy-analysis.md` — first-pass analysis (heuristic-first).
- `docs/research/strategy-analysis-critique.md` — adversarial review, engine-grounded.
  **Authoritative where the two conflict.** Key reversals: the two players farm
  *physically separate boards* (only the market is shared, so there is no adversarial
  game tree); the engine runs at **0.129 ms/step full-board**, making search affordable
  rather than prohibitive; the crop portfolio was wrong (geese/eggs are the scalable
  engine, melon is a bounded prize with zero shop demand, tomato/strawberry are traps).
- Architecture path fixed: **v1 heuristic → v2 single-agent rollout planning → v3
  optional learned value function**. RL policy and minimax/ISMCTS explicitly rejected,
  with reasons recorded.

**Architecture — designed**
- `docs/architecture/agent-design.md` — the implementation document. Fixes the committed
  portfolio with per-asset target counts and the revenue arithmetic behind them; the
  three-layer module design (economic portfolio / routing-execution / planning-search)
  with the module dependency order; "done" definitions and evidence gates for v1, v2 and
  v3; the explicit non-goals; the success criteria; and the open risks.
- Three additions beyond the critique, all derived from the engine: buying goose feed
  costs **~$19,958 per 500 wheat** versus ~$850 to grow it; the opponent's per-item market
  volume is **exactly reconstructible** from public state (market inventory delta +
  deterministic town consumption − our own orders); and **fertilizer is a free third
  bounded prize worth ~$20k–$25k/season** — every surviving animal makes 1 unit available
  daily regardless of `CARE`, 493 units reach the $1 floor, and nothing ever drains that
  inventory (§1.6a).

**Build sequence — planned**
- `docs/project_plan.md` — nine review-gated phases (0 Foundation → 8 conditional v3),
  each with scope, explicit non-scope, checkbox "done" definitions, and a stop-and-review
  point. Observability is Phase 1, **before** any decision logic, so later phases produce
  usable telemetry from their first test run. First live submission is Phase 5 and
  doubles as the hardware canary. **This file tracks status; that file tracks progress.**

**Project infrastructure**
- `CLAUDE.md` updated to match all of the above; stale doc paths fixed (they had caused
  a real failed file read).
- `docs/spec.md` — single source of truth for goals, prizes, scoring, submission rules,
  hardware.
- `docs/rules/coding-standards.md` and `docs/rules/logging-standards.md` — global
  reusable standards.
- `docs/project_log.md` — append-only chronological log.
- This file.

**Code — Phase 0, 1 and 2 complete**
- `pyproject.toml` + `uv.lock` — `uv`-managed venv, dev-only deps `kaggle-environments`,
  `kaggle`, `pytest` (runtime deps intentionally empty; the submitted agent is
  stdlib-only). Reproducibility verified by deleting `.venv` and re-running `uv sync`.
- `main.py` — stub entry point, returns `PASS` every turn. Its bundle-relative import
  prelude reads `globals().get("__file__")` rather than the bare name, because the
  originally-specified prelude crashes under `kaggle_environments`' local loader (empty
  `exec()` globals never define `__file__`) — see `agent-design.md` §6.1 and the
  correction recorded in `project_plan.md` Phase 0.
- `agent/telemetry.py` (Phase 1) — episode metrics collector, `replays/run_log.jsonl`
  schema, a two-source no-op counter (guard-trip counter API, now wired to `actions.py`;
  plus a working postcondition detector that needs no cooperation from later phases), and
  a plain-text board inspector.
- `agent/constants.py` (Phase 2) — every `CROPS`/`ANIMALS`/`MARKET_PARAMS`/`SHOPS`/
  land/hiring constant transcribed from the engine, plus runtime-parameter defaults.
- `agent/state.py` (Phase 2) — `parse_observation` (raw obs → `ParsedState`) and
  `build_engine_state`, which reconstructs the per-agent state list the real
  `interpreter()` can be stepped on directly. Uses a minimal stdlib-only `AttrDict`
  rather than `kaggle_environments.utils.structify`, so this module stays
  submission-safe even though `kaggle_environments` may not be importable live
  (`agent-design.md` §6.1, still unverified). **Round-trip proven**: rebuilt state,
  stepped through the real `interpreter()`, matches a live episode's next step exactly
  (money, tiles, market, both players' private state) — see the correction below.
- `agent/market.py` (Phase 2) — `price()` matches the engine's `market_price()`
  bit-for-bit across all 9 products; cumulative/marginal sell-sizing helpers; town
  consumption; and `reconstruct_opponent_volume`, validated against a live episode.
- `agent/actions.py` (Phase 2) — all seven guard-table rows from `agent-design.md` §2.2
  as `guarded_*` functions, each recording a rejection via
  `EpisodeMetrics.record_guard_trip` instead of failing silently.
- Test suite: `tests/test_market.py`, `tests/test_actions.py`, `tests/test_state.py` —
  **49 tests total, all passing** (`uv run pytest`). `tests/test_local.py` (Phase 0/1
  harness) still passes unchanged.
- `.gitignore` — added; `git status` is clean after a test run.
- Removed a stray `bash.exe.stackdump` that had been accidentally committed in an earlier
  session (a crash artifact, not project content).
- Phase 0-2 merged to `master` (fast-forward from `phase-2-state-and-actions`).

**Code — Phase 3, on branch `phase-3-routing-execution`, not yet merged**
- `agent/actions.py` — G1–G7 guards added (`guarded_care`, `guarded_collect_fertilizer`,
  `guarded_dig`, `guarded_pickup`, `guarded_drop`, `guarded_place_shed_drop`,
  `guarded_sell`, `guarded_buy_seed`), plus a locked-standing-tile fix to
  `PICKUP`/`DROP`/`DIG` found by re-deriving them independently (same method as F1).
  31 new fixtures in `tests/test_actions.py` (234 total).
- `agent/routing.py` (new) — Layer B: `scan_tasks`/`_pick_task`/`refresh_assignments`
  (persistent, greedy-nearest, one unit per task), shed-outward structure clustering,
  wheat-pickup-then-feed logistics, `DayIntent`/`default_intent` (Phase 3's placeholder
  for Phase 4's real `portfolio.py`), and `route_turn` as the public entry point.
  Consumes `ParsedState` only (CLAUDE.md rule 2); every action goes through an
  `actions.guarded_*` call.
- `agent/telemetry.py` — two false-positive classes fixed in the postcondition
  detector: `_watered`/`_fed`/`_cared_for`/`_harvested` were reading `watered_today` /
  `fed_today` / `cared_today` / `yield_units` *after* `_end_of_day` had already reset or
  regenerated them on the day's last turn, misreporting real successes as no-ops. Now
  day-boundary-aware (`is_day_boundary` threaded through `detect_no_ops`).
- `tests/test_routing.py` (new) — 8 full-episode integration tests against the real
  engine: two exact-zero-loss reference seeds, an honest 8-seed aggregate bound, PLANT
  firing-rate regression, land-before-animal purchase order, shed-outward clustering,
  wall-clock budget, and a dependency-direction check.
- **242 tests total, all passing** (`uv run pytest`), up from 203 at the Phase 2 merge.

**Things found wrong while implementing, corrected in place — not swept under the rug:**
1. `agent-design.md` §6.7 and this file previously claimed the project had no git
   repository. It does (branch `master`, GitHub remote) — corrected before Phase 0 work
   started; see `project_plan.md`'s "Corrections to Source Documents Applied Here".
2. `project_plan.md` Phase 1's done-item said `pass` produces "720 idle turns." Measured
   behavior is **719**: `kaggle_environments`' run loop never queries the agent for one
   final action once the state it just produced reaches `episodeSteps - 1`.
3. **A real test bug, not a documentation slip.** The first version of Phase 2's
   round-trip test built its snapshot from a fully-completed `env.run()` episode.
   `interpreter()`'s first line is `if env.done: return state`, and `env.done` is always
   True once `env.run()` has returned — so every "round-trip" call was silently
   short-circuiting to a no-op. The giveaway was a benchmark reporting 0.0024 ms/step,
   ~50x faster than this project's own previously-measured near-empty-board baseline,
   which should have been caught immediately and wasn't until a *different* assertion
   failed and forced a closer look. Fixed by driving the test episode manually
   (`env.reset()` + `env.step()`) so `env.done` stays False, matching what Phase 6's
   planner will actually see mid-episode. Full detail in `project_plan.md` Phase 2.

## What's In Progress / Unfinished

- **Phase 3 awaiting developer review before merge to `master`.** Not blocked on more
  implementation work — the open item is a developer decision on whether the residual
  loss rate (see Current Phase, above) is acceptable to carry into Phase 4 or needs
  further work first. `docs/project_plan.md`'s "Review before authorizing Phase 4"
  note under Phase 3 has the specific question.
- **`docs/architecture/observability.md` not written.** `agent/telemetry.py`'s module
  docstring documents the `run_log.jsonl` schema in the meantime;
  `agent-design.md` §5.4 lists the health metrics the eventual doc needs to cover.
- **Zero submissions made.** The `kaggle` CLI is installed (dev dependency, Phase 0) but
  not authenticated, and the competition rules have not been accepted via
  "Join Competition." Both are Phase 5 scope.
- **Phases 4–8 not started.** `portfolio.py`, `planner.py` are still docstring-only
  stubs. `main.py` still just returns `PASS` — wiring `routing.py` into it is Phase 4/5
  scope, not Phase 3's (this phase deliberately tests `routing.route_turn` directly,
  the same pattern Phase 2 used for `actions.py`).

## Next Steps

**See `docs/project_plan.md` for the full phased sequence.** Immediately next:

1. **Developer review of Phase 3, then merge `phase-3-routing-execution` to `master`.**
   Not to be merged without that review, per the project's one-phase-at-a-time workflow.
2. **Phase 4 — Portfolio layer (Layer A) and v1 completion.** Ends at the ≥ $25,000 gate.
   Good candidate to also close Phase 3's residual loss rate, by pacing herd growth
   against measured wheat throughput instead of `routing.py`'s static per-purchase gate.
3. **Phase 5 — First submission + hardware canary.** Not deferrable; the competition clock
   is running and no submission exists.
4. **Phases 6–8 — v2 planner, second submission, conditional v3.**

## Blockers / Open Questions

- **Kaggle CLI installed but not authenticated; competition rules not accepted.** Both
  block Phase 5 entirely, and "Join Competition" is a manual browser step. Do them early
  rather than discovering them on submission day.
- **Unverified assumption: the 8x hardware derate.** All search-feasibility numbers come
  from this 12-core dev machine, extrapolated to Kaggle's 1.6 vCPU by assuming an 8x
  slowdown. This has not been measured on real Kaggle hardware. It gates the v2 rollout
  budget — resolve with the Phase 5 canary submission.
- **Residual starvation/watering-loss risk, carried from Phase 3 into Phase 4.** Not
  "undesigned" (the Day 0–10 opening and the routing/layout algorithm are both resolved
  and implemented — see `agent-design.md` §6.5 and §2.2a) but not fully closed:
  section 6.5's own resolved 2-day feed-security buffer, correctly implemented, still
  permits occasional starvation on some seeds against WHEAT's bursty production. See
  Current Phase, above, for the honest measured numbers. Phase 4's adaptive portfolio
  sizing is the most likely place to close this.
- **Melon-race dynamics unvalidated.** The ~15-tile position size and the opponent-tile
  posture table (`agent-design.md` §1.8) are derived from the price curve, not from
  observed play. Needs self-play testing once v1 exists.
- **No competitive intelligence.** Kaggle's discussion forum and public notebooks are
  JS-rendered and could not be read by available tooling; the competition is also new
  enough that little community material exists. We have no visibility into what the field
  is actually doing.
