# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-10

## Current Phase

### **Phase 3.5 done — confirmation review passed 2026-08-10, approved for merge. Phase 4 (Portfolio layer) is authorized to begin.**

Phase 3.5 was scoped from the §2.4a idle-crew diagnosis as two `routing.py` fixes.
**One shipped; the other is built, measured, and deliberately withheld** — implementing it
revealed the diagnosis had over-generalised. **248 tests pass, 1 skipped.**

**Finalization (2026-08-10)** added the durable parts: `CLAUDE.md` **rule 7**
(state the measurement configuration; two configurations before anything ships), an
end-to-end test backing the no-op claim, a **Known Risks** section tracking
`_hire_orders`' identical affordability-stop pattern, formal Phase 4 ownership of the
deferred fix *with an explicit instruction not to inherit its $4,912 figure*, and
`.claude/` gitignored.

Rule 7 immediately paid for itself: re-measuring `_LAND_TARGET_QUADRANTS = 2` under the
shipped `default_intent` — which the original decision had **not** been measured against —
found the case ~10× stronger than first recorded (**−$7,520 / −$10,205** rather than
−$900 / −$862, with target 3 breaking the health gate against a mirror opponent). The
decision was right; the evidence for it had been understated by an order of magnitude.

- **Shipped — land-purchase retry.** `DayIntent.buy_land: bool` became
  `DayIntent.land_target: int`, a standing quantity, so a purchase deferred for lack of
  funds is retried instead of abandoned. The §2.4a failure (day-10 `BUY_LAND` meeting $165
  against $2,000, never retried, farm capped at 50 tiles) cannot recur. Target is **2
  quadrants, not 3**: the retry makes the 3rd reachable for the first time and measuring
  it shows reaching it *loses* ~$900. Behaviour on the reference seeds is unchanged, so no
  Phase 3 result moved.
- **Withheld — the assignment-order fix.** It raises plants watered by their own planter
  from **46.7% to 100.0%**, but its sign depends on the `DayIntent` it runs under:
  **+$4,912 (7/8 seeds)** under the portfolio policy Phase 4 selected, **−$1,974 (3/8
  seeds)** under the `default_intent` that ships today, tripling animal losses. §2.4a's
  "+11%, take it before Phase 4" was measured only under the former. The narrow patch used
  during diagnosis behaves identically, so the *intent* is the variable, not the fix's
  breadth. Applying it today would make today's agent worse, so it lands with
  `portfolio.py`; its regression test is skipped with that reason recorded and was verified
  to discriminate (fails pre-fix, passes post-fix). Detail: `agent-design.md` §2.4b.

**This is the second time in this project that a result measured under one configuration
did not generalise** (the first being Phase 4's stale-harness near-miss). Phase 4 should
re-measure the deferred fix once `portfolio.py` exists rather than assume the +$4,912.

---

**Superseded — Phase 3's closeout, kept for context:**

### **Phase 3 complete and approved for merge. Phase 4 (Portfolio layer) is authorized to begin.**

Phase 3 went through three review passes. Pass 2 returned it with two blockers; those plus
a third found while re-verifying are fixed, and pass 3 confirmed the fixes, the health
metrics, dependency direction and the full suite (**245 tests pass**). The one item pass 3
found under-stated — that the herd settles at 3–8 against §1.6's ~20 — now sits in Phase
4's own Scope section rather than only in Phase 3's review notes.

**Final measured state, 15 seeds:**

| | animals lost | plants lost | mean money | clean seeds | 1st-goose worst |
|---|---|---|---|---|---|
| As shipped | 52 | 11 | $15,082 | 2/15 | day 9 |
| **Final** | **22** | **9** | **$20,086** | **4/15** | **day 9** |

`postcondition_failures` **0/15** and `shed_discard_events` **0/15** (re-measured on the
final code, not just before B3); worst per-turn p95 **0.84 ms** against a 1,000 ms budget;
§6.5's day-4 goose opening intact.

**Details of the three blockers, for history:**

| | animals lost | plants lost | mean money | clean seeds | 1st-goose worst |
|---|---|---|---|---|---|
| As shipped | 52 | 11 | $15,082 | 2/15 | day 9 |
| **After fixes** | **22** | **9** | **$20,086** | **4/15** | **day 9** |

`postcondition_failures` and `shed_discard_events` stayed 0/15; §6.5's day-4 goose opening
is intact; worst per-turn p95 is 0.90 ms against a 1,000 ms budget.

- **B1** — `_FEED_DAYS_BUFFER` 2 → 3, and the "every value above 2 breaks the opening"
  claim replaced with what was actually tested (2 rejected, 3 adopted, 4 and 6 rejected).
- **B2** — `DELIVER` is a real tier at §2.2's step-5 position; the global
  `feed_still_needed` gate and `_fallback_action` are gone. Uses `PLACE`, not `DROP`
  (the engine's `DROP` destroys anything that will not fit).
- **B3** — a bootstrap deadlock B2 *exposed*: the wheat sell-reserve was sized to the
  current herd while the feed gate needs `buffer × (herd + 1)`, so at herd 0 the shed
  pinned at 1 unit and no animal was ever bought. Measured on seed 1 as shed wheat stuck
  at exactly 1 for 13 days with the first goose slipping to day 26. **This is also why
  the first post-B1/B2 sweep read "0 losses, 15/15 clean" — the herd had collapsed to
  1–5 animals, so there was nothing left to lose. That was an artifact, not a success.**

**Remaining residual, honestly characterised:** 20 of the 22 animal losses fall on or
after day 25, with zero wheat in the shed, in any inventory, or standing harvestable —
genuine end-of-season exhaustion after WHEAT's day-26 planting cutoff. Since `reward` is
money alone and a live animal scores nothing at game end, an animal lost on day 27
forfeits only its last egg or two. Herd size settles at 3–8 against §1.6's ~20; that is
Phase 4's pacing question, and an explicit inheritance rather than a surprise.

---

**Original review record (2026-08-09, first pass) — kept for history:**

`agent/routing.py` (priority loop, dispatch, market orders) and G1–G7's guards in
`agent/actions.py` are built and tested (**242 tests pass**, `uv run pytest`). Nothing is
broken. The review re-derived every load-bearing claim from engine source rather than
taking the implementation report at its word, and found two things that block merge —
not because they are large, but because each would hand Phase 4 a **false** problem
statement, which is the F1 failure mode (a wrong claim in a doc that code then faithfully
implements).

- **B1 — a strictly-better feed-buffer value was rejected on evidence that never tested
  it.** `routing.py` records that "every value above 2" delays §6.5's resolved "geese from
  day 4" opening, citing only buffer=4 and buffer=6. Re-measured across all 15 seeds:
  **buffer=3 leaves first-goose day byte-identical** while cutting animal losses 52→28,
  plant losses 11→6, and raising mean money 18% ($15,082 → $17,798).
- **B2 — §2.2's step-5 "deliver" tier is not implemented, though the module docstring says
  it is.** `_TIER_ORDER` has no `DELIVER`. Delivery only happens in `_fallback_action`,
  where a *global* "any animal unfed" check strands wheat in a unit's pocket: measured 68
  turns on seed 3 where a unit held WHEAT and `PASS`ed while animals starved and
  `FEED`-assigned units also `PASS`ed on an empty shed.

Fixing both, measured: **animals lost 52 → 26, plants 11 → 6, mean money $15,082 →
$17,872, clean seeds 2/15 → 6/15**, with `postcondition_failures` and
`shed_discard_events` still 0/15.

The residual loss is **two** problems, not one as originally recorded: seeds 6/14 die with
zero wheat anywhere (genuinely supply-limited — Phase 4's pacing problem, correctly
diagnosed), while seed 3 dies with 20 wheat sitting in unit inventories (B2, a Phase 3
defect). Six non-blocking follow-ups (N1–N6) are listed in `docs/project_plan.md`'s
"Review outcome (2026-08-09)".

**What the review confirmed as correct** (so it is not re-litigated): all eight new guards
independently re-derived from `_apply_unit_action`/`_commit_unit`/`_parse_order` and
correct, each with passing and rejecting fixtures; the guard table's 15 rows are right
(G1–G7 were *documented* in Phase 2, *implemented* here); `feedable_herd_growth` dropping
§6.5's `standing_wheat_yield` term is genuinely the right fix, not a convenient one;
`RouterState` really is replayable for Phase 6 (`route_turn` mutates neither `farm`,
`private`, nor its input state); board geometry is byte-identical to the engine; goose
harvest cadence genuinely met (0 at-cap events); non-scope held.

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

- **Phase 3 approved; merge `phase-3-routing-execution` to `master` when convenient.**
  Nothing is outstanding on it. N1 and N2 are closed; N3–N6 remain open by design and are
  tracked in `docs/project_plan.md`'s Phase 3 section (N3 belongs to Phase 4, N6 to
  Phase 6, N4/N5 are documented latent risks on code paths nothing currently calls).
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

1. **Merge `phase-3-routing-execution` to `master`** (approved 2026-08-09; no further
   work owed on it).
2. **Phase 4 — Portfolio layer (Layer A) and v1 completion, now authorized.** Ends at the
   ≥ $25,000 gate; mean is currently **$20,086 with no portfolio layer at all**, so the
   gap is roughly one good pacing decision. Inherits two explicit, documented items from
   Phase 3, both the same underlying question — pace herd growth against *measured* wheat
   throughput rather than Phase 3's fixed `default_intent` targets: (a) the herd settles
   at **3–8 against §1.6's ~20** (stated in Phase 4's own Scope section), and (b) 20 of
   the 22 residual animal losses are end-of-season starvation after wheat's day-26
   planting cutoff. Also owns N3 (`_sell_orders`' day-25 liquidation floor should come
   through `DayIntent` once `portfolio.py` exists).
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
- **Residual starvation risk — the Phase 3 half is fixed; the Phase 4 half is accepted.**
  Not "undesigned" (the Day 0–10 opening and the routing/layout algorithm are both
  resolved and implemented — `agent-design.md` §6.5 and §2.2a). The 2026-08-09 review
  split it in two and the fix pass closed the routing half (B1/B2/B3, worth 30 of 52
  animal losses and +$5,004 mean money). What remains is genuine end-of-season feed
  exhaustion after WHEAT's day-26 planting cutoff — 20 of 22 remaining losses fall on or
  after day 25 with no wheat anywhere, and each costs only the animal's last egg or two
  since live animals score zero at game end. Phase 4's portfolio pacing owns it.
- **Melon-race dynamics unvalidated.** The ~15-tile position size and the opponent-tile
  posture table (`agent-design.md` §1.8) are derived from the price curve, not from
  observed play. Needs self-play testing once v1 exists.
- **No competitive intelligence.** Kaggle's discussion forum and public notebooks are
  JS-rendered and could not be read by available tooling; the competition is also new
  enough that little community material exists. We have no visibility into what the field
  is actually doing.
