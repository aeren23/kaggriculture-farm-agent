# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-06

## Current Phase

### **Phase 0 — Foundation. Not yet started.**

Planning is complete. `docs/project_plan.md` is now the running source of truth for
which phase the project is in and is updated **in place** as boxes are checked; this
file summarizes status, that file tracks progress.

Architecture design is complete: `docs/architecture/agent-design.md` fixes the portfolio,
the three-layer module design, and the v1/v2/v3 escalation path in enough detail to code
against. `docs/project_plan.md` schedules it as nine review-gated phases. **The next
action is Phase 0** — `uv` environment, `.gitignore`, and the `agent/` package skeleton.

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

## What's In Progress / Unfinished

- **No code exists yet.** `main.py`, `agent/` (`constants.py`, `state.py`, `market.py`,
  `portfolio.py`, `routing.py`, `actions.py`, `planner.py`, `telemetry.py`),
  `tests/test_local.py`, and `pyproject.toml` are all target layout per
  `agent-design.md` §2.6 — none have been created. Phase 0 of `docs/project_plan.md`
  creates the skeleton.
- **No `.gitignore`.** The repo itself exists (branch `master`, three commits, GitHub
  remote) — an earlier claim that the project had no version control was wrong and has
  been corrected in `agent-design.md` §6.7. What is missing is `.gitignore` coverage for
  `replays/`, `.venv/` and `__pycache__/`, handled in Phase 0.
- **`docs/architecture/observability.md` not written.** `CLAUDE.md`'s Observability
  section is the current authority until it is; `agent-design.md` §5.4 lists the health
  metrics it needs to cover.
- **Zero submissions made.** The Kaggle CLI has not been set up or authenticated, and
  the competition rules have not been accepted via "Join Competition".

## Next Steps

**See `docs/project_plan.md` for the full phased sequence.** In short:

1. **Phase 0 — Foundation.** `uv` venv + `pyproject.toml`, `.gitignore`, `agent/` package
   skeleton, `main.py` stub returning `PASS`, `tests/test_local.py` running a full episode.
2. **Phase 1 — Observability.** `agent/telemetry.py`, the `run_log.jsonl` schema, the
   two-source no-op detector, per-turn wall-clock, board inspector — all built and
   validated against `pass`/`random` before any decision logic exists.
3. **Phase 2 — State and guards.** `constants.py`, `state.py` (including the engine-format
   round-trip that v2 depends on), `market.py`, `actions.py`.
4. **Phases 3–4 — v1.** Routing (Layer B) then portfolio (Layer A), ending at the
   ≥ $25,000 gate.
5. **Phase 5 — First submission + hardware canary.** Not deferrable; the competition clock
   is running and no submission exists.
6. **Phases 6–8 — v2 planner, second submission, conditional v3.**

## Blockers / Open Questions

- **Kaggle CLI not installed and competition rules not accepted.** Both block Phase 5
  entirely, and "Join Competition" is a manual browser step. Do them early rather than
  discovering them on submission day.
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
