# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-06

## Current Phase

**Architecture design complete; implementation is the next phase.** The strategy is
decided, the mechanics are verified against the reference engine, and
`docs/architecture/agent-design.md` now fixes the portfolio, the three-layer module
design, and the v1/v2/v3 escalation path in enough detail to code against. **The next
action is writing code**, starting with the project scaffold and `agent/constants.py`.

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
- Two additions beyond the critique, both derived from the engine during this pass:
  buying goose feed costs **~$19,958 per 500 wheat** versus ~$850 to grow it, and the
  opponent's per-item market volume is **exactly reconstructible** from public state
  (market inventory delta + deterministic town consumption − our own orders).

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
  `tests/test_local.py`, and `requirements.txt` are all target layout per
  `agent-design.md` §2.6 — none have been created.
- **`docs/architecture/observability.md` not written.** `CLAUDE.md`'s Observability
  section is the current authority until it is; `agent-design.md` §5.4 lists the health
  metrics it needs to cover.
- **Zero submissions made.** The Kaggle CLI has not been set up or authenticated, and
  the competition rules have not been accepted via "Join Competition".

## Next Steps

1. **Initialize a git repository** before any code is written (see Blockers).
2. **Scaffold the project** per `agent-design.md` §2.6 — `main.py`, the `agent/` modules,
   `tests/test_local.py`, `requirements.txt`, `.gitignore` for `replays/`.
3. **Write `agent/constants.py`** — `agent-design.md` §1.2 is directly transcribable.
4. **Build v1** — Layer A (portfolio) + Layer B (routing/execution) per §2.1–2.2, with
   the defensive-check guard table and the no-op telemetry counter built in from the
   start, not retrofitted.
5. **Validate v1** against the §3.1 "done" checklist — in particular final money
   ≥ $25,000 and silent-no-op count < 5/episode.
6. **Submit a timing canary early** (§6.1) to measure real Kaggle `actTimeout` headroom
   before committing engineering time to v2's rollout budget.
7. **Write `docs/architecture/observability.md`** — the `replays/run_log.jsonl` schema
   and the no-op harness, covering the metrics in `agent-design.md` §5.4.

## Blockers / Open Questions

- **No git repository.** The project is not under version control, so the implementation
  work about to start has no history or rollback safety. **Resolve before step 2 above.**
- **Unverified assumption: the 8x hardware derate.** All search-feasibility numbers come
  from this 12-core dev machine, extrapolated to Kaggle's 1.6 vCPU by assuming an 8x
  slowdown. This has not been measured on real Kaggle hardware. It gates the v2 rollout
  budget — resolve with the canary submission (Next Step 6).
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
