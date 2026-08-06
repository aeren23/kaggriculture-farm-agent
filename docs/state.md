# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-07

## Current Phase

### **Phase 0 (Foundation) and Phase 1 (Observability) complete — awaiting review before Phase 2.**

Both phases were implemented on branch `phase-0-1-foundation-observability` (not merged
to `master` yet — that is the developer's call at the review checkpoint, per
`docs/project_plan.md`'s stated workflow). `docs/project_plan.md` is the running source
of truth for phase progress, updated in place; this file summarizes status.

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

**Code — Phase 0 and Phase 1 complete**
- `pyproject.toml` + `uv.lock` — `uv`-managed venv, dev-only deps `kaggle-environments`,
  `kaggle`, `pytest` (runtime deps intentionally empty; the submitted agent is
  stdlib-only). Reproducibility verified by deleting `.venv` and re-running `uv sync`.
- `agent/` package skeleton — all eight modules from `agent-design.md` §2.6 exist and
  import cleanly. `constants.py`, `state.py`, `market.py`, `portfolio.py`, `routing.py`,
  `actions.py`, `planner.py` are docstring-only stubs describing their future
  responsibility and target phase; `telemetry.py` has real content (below).
- `main.py` — stub entry point, returns `PASS` every turn. Its bundle-relative import
  prelude reads `globals().get("__file__")` rather than the bare name, because the
  originally-specified prelude crashes under `kaggle_environments`' local loader (empty
  `exec()` globals never define `__file__`) — see `agent-design.md` §6.1 and the
  correction recorded in `project_plan.md` Phase 0.
- `agent/telemetry.py` — episode metrics collector, `replays/run_log.jsonl` schema, a
  two-source no-op counter (guard-trip counter API, ready for Phase 2; plus a working
  postcondition detector that needs no cooperation from later phases), and a plain-text
  board inspector. Validated: `random` vs `random` produces 316 postcondition-detected
  no-ops in one episode (proves the detector catches real illegal actions); `main.py` vs
  `pass` produces zero no-ops and 719 idle turns (not 720 — see below).
- `tests/test_local.py` — smoke test plus the Phase 1 validation harness; `uv run python
  tests/test_local.py` passes end to end.
- `.gitignore` — added; `git status` is clean after a test run.
- Removed a stray `bash.exe.stackdump` that had been accidentally committed in an earlier
  session (a crash artifact, not project content).
- All work is on branch `phase-0-1-foundation-observability`, not yet merged to `master`.

**Two things found wrong while implementing, both corrected in place:**
1. `agent-design.md` §6.7 and this file previously claimed the project had no git
   repository. It does (branch `master`, GitHub remote) — corrected before Phase 0 work
   started; see `project_plan.md`'s "Corrections to Source Documents Applied Here".
2. `project_plan.md` Phase 1's done-item said `pass` produces "720 idle turns." Measured
   behavior is **719**: `kaggle_environments`' run loop never queries the agent for one
   final action once the state it just produced reaches `episodeSteps - 1`. Corrected in
   `project_plan.md` and in the test assertion, with the engine-level reasoning recorded
   in both places.

## What's In Progress / Unfinished

- **`docs/architecture/observability.md` not written.** `agent/telemetry.py`'s module
  docstring now documents the `run_log.jsonl` schema in the meantime;
  `agent-design.md` §5.4 lists the health metrics the eventual doc needs to cover.
- **Zero submissions made.** The `kaggle` CLI is now installed (dev dependency, Phase 0)
  but not authenticated, and the competition rules have not been accepted via
  "Join Competition." Both are Phase 5 scope.
- **Phases 2–8 not started.** `agent/constants.py`, `state.py`, `market.py`, `actions.py`,
  `routing.py`, `portfolio.py`, `planner.py` are all still docstring-only stubs.

## Next Steps

**See `docs/project_plan.md` for the full phased sequence.** Immediately next:

1. **Developer review of Phase 0/1** on branch `phase-0-1-foundation-observability` —
   merge to `master` when satisfied; that merge is a developer action, not something
   done automatically at phase completion.
2. **Phase 2 — State and guards.** `constants.py` (transcribe `agent-design.md` §1.2),
   `state.py` (including the engine-format round-trip that Phase 6 depends on),
   `market.py`, `actions.py` (the defensive guard table, wired into
   `telemetry.py`'s `record_guard_trip`).
3. **Phases 3–4 — v1.** Routing (Layer B) then portfolio (Layer A), ending at the
   ≥ $25,000 gate.
4. **Phase 5 — First submission + hardware canary.** Not deferrable; the competition clock
   is running and no submission exists.
5. **Phases 6–8 — v2 planner, second submission, conditional v3.**

## Blockers / Open Questions

- **Kaggle CLI installed but not authenticated; competition rules not accepted.** Both
  block Phase 5 entirely, and "Join Competition" is a manual browser step. Do them early
  rather than discovering them on submission day.
- **Unverified assumption: the 8x hardware derate.** All search-feasibility numbers come
  from this 12-core dev machine, extrapolated to Kaggle's 1.6 vCPU by assuming an 8x
  slowdown. This has not been measured on real Kaggle hardware. It gates the v2 rollout
  budget — resolve with the Phase 5 canary submission.
- **Day 0–10 build order is undesigned.** Starting money is $3,000, enough for 10 geese
  and nothing else. How much early carrot/wheat cash-cropping is needed to fund the goose
  fleet, and in what order to buy land, hands and animals, is not derivable from the
  revenue curves alone (`agent-design.md` §6.5). Likely the largest single source of
  improvement over a naive v1.
- **Melon-race dynamics unvalidated.** The ~15-tile position size and the opponent-tile
  posture table (`agent-design.md` §1.8) are derived from the price curve, not from
  observed play. Needs self-play testing once v1 exists.
- **No competitive intelligence.** Kaggle's discussion forum and public notebooks are
  JS-rendered and could not be read by available tooling; the competition is also new
  enough that little community material exists. We have no visibility into what the field
  is actually doing.
