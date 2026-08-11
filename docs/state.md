# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-11

## Current Phase

### **Phase 5 (first live submission + hardware canary) — in progress. CLI/auth/bundle/canary done and locally validated; `kaggle competitions submit` not yet run, by explicit design.**

Everything up to the actual submission is finished and independently verified this
session. **285 tests pass** (was 274, +11 for `tests/test_canary.py`), and the canary
wiring is confirmed behaviour-neutral: seeds 1-5 vs `starter` finish at exactly their
pre-canary totals.

**Kaggle CLI, auth, membership — done, with one real bug found and fixed.** `kaggle` was
already a pinned dev dependency and credential files already existed, but auth failed
with a `UnicodeEncodeError`. Root cause: `~/.kaggle/access_token` was UTF-16-encoded with
a BOM (a classic PowerShell `Out-File`/`Set-Content` default-encoding trap), not a
missing or invalid credential. Decoded, confirmed the underlying token was the expected
plain-ASCII string, rewrote the file as clean ASCII. Auth then succeeded immediately.
`kaggle competitions list --group entered` shows `userHasEntered: True` — the competition
was already joined in an earlier session.

**Bundle — built and validated three independent ways.** `tar -czf submission.tar.gz
main.py agent/` produces **41.3 KiB** (99.96 MiB of headroom). Reproducibility confirmed
(two builds, byte-identical contents). Self-containment confirmed by extracting to a temp
directory and running `env.run()` from a **neutral working directory** — neither the
project root nor the extraction directory — using an absolute path to the extracted
`main.py`; confirmed `import agent` genuinely fails first (so the test isn't vacuous),
then confirmed both `env.run([..., "random"])` and `env.run([..., "starter"])` succeed,
`starter` reproducing the project-directory run's exact $47,123 seed-1 figure. Full
health checklist re-run against those same bundle-driven episodes: zero no-ops, zero
plant/animal losses, zero shed discards, worst turn 103.2 ms / 8.2 ms against the 1,000
ms `actTimeout`.

**Canary instrumentation — implemented in `main.py`, in a clearly delimited, removable
block.** Answers the two questions `agent-design.md` §6.1 has left open since the design
was written:
- **Engine-import probe.** Attempts `from kaggle_environments.envs.kaggriculture.
  kaggriculture import interpreter` at module load, reports lazily (`CANARY_ENGINE_
  IMPORT=OK`/`FAILED: <error>`) on `agent()`'s first call rather than at import time —
  Kaggle's per-turn stdout/stderr capture wraps the call to the agent function itself
  (traced in `kaggle_environments/agent.py`), not module-level import code.
- **Timing probe.** At 4 sampled turns (steps 100/300/500/700 of ~719), times
  `_CANARY_PROBE_CALLS = 10` real `interpreter()` calls on a deep-copied engine-format
  state, with deepcopy and interpreter cost timed **separately** so each can be compared
  against `agent-design.md` §2.3's two dev-machine baselines (0.39 ms deepcopy, 0.129
  ms/step interpreter-only) independently. Reuses our own private state as a structural
  stand-in for the opponent's, since theirs is never visible to us.
- **Cost measured before the design was trusted, not after.** A standalone benchmark on
  a real mirror self-play episode found worst observed probe cost ~22 ms at 10 calls
  (one noisy outlier hit ~108 ms at 20 calls) — shipped with 10. Re-confirmed once wired
  into the real `agent()` path: worst combined cost 14.9 ms on a full mirror episode.
- **A real local-testing gotcha found and worked around:** `env.run(..., debug=True)`
  takes a code path that does *not* redirect stdout/stderr into `env.logs` at all — 0
  canary lines captured that way vs 35 with `debug=False`, which is the mode that
  matches what `kaggle competitions logs` actually downloads.
- `tests/test_canary.py` (11 tests): local import baseline, log-once guard, well-formed
  output, cost bounded under 300 ms, **the probe never mutates the live observation**
  (a direct property test), interpreter failures inside the probe are caught not
  propagated, and canary code cannot change what `agent()` returns even if every canary
  function is made to raise.

**One finding flagged during Phase 5, resolved the same day.** The live Kaggle API had
reported the deadline as `2026-09-30` against `docs/spec.md`'s then-stated `2026-09-23`.
Confirmed against the official competition rules page: both dates are real. September 23
is the **Entry Deadline** (rule acceptance, already satisfied) and Team Merger Deadline;
September 30 is the separate **Final Submission Deadline** that actually governs code
submission — a week later than this project had planned against. `docs/spec.md` §1 now
carries the full timeline (Start Date, Entry/Team Merger Deadline, Final Submission
Deadline, the post-deadline evaluation window). This does not change Phase 5's urgency or
any submission-cadence recommendation — flagged for Phase 6 planning in
`docs/project_plan.md`'s Phase 5 section instead of silently adjusted.

**What's left, and why it stopped here:** the actual `kaggle competitions submit` call,
per explicit instruction not to run it this session — this is the project's first
externally-visible action on a live competition ladder, and every prior phase's mistakes
were recoverable by reverting a branch; a bad submission consumes a day's budget and
produces real ladder noise. Full handoff (exact commands, what to check, what to record)
is in `docs/project_plan.md`'s Phase 5 "Handoff" section.

---

**Superseded — Phase 4's closeout, kept for context:**

Phase 4 (Layer A / portfolio) reviewed and approved for merge 2026-08-11; v1 is
feature-complete and clears its gate. Measured over 20 episodes vs `starter` and 20 vs
`random`: mean $40,065 / $40,261, 20/20 above the $25,000 gate, 20W-0L-0T both arms,
zero no-ops/shed-discards/plant-losses, 57 animal losses total (2.85/episode, the one
unmet Done Means item). The merge review re-derived every load-bearing claim from its own
runs and corrected three diagnoses without changing any shipping decision: **R1** the
animal-loss regression's real cause is a feed gate that tests shed *stock* rather than
*flow*, not wheat's planting cutoff (now under Known Risks, owner Phase 6); **R2** §1.8's
melon sell floor is live (capped sells on 201 turns of mirror self-play) — only the
opponent-driven *variation* of it is inert; **R3** §1.9's volume figures were undercounted
~25% by a shed-delta metric, corrected to eggs ~144 / melon ~115 / fertilizer ~89.
A same-session housekeeping pass closed six follow-ups: `CLAUDE.md` moved to the
repository root, `main.py` gained an exception guard so a raising turn degrades to `PASS`
instead of forfeiting the episode, five duplicated policy thresholds were consolidated
into `constants.py` (CLAUDE.md rule 4), the assignment-order re-measurement harness was
fixed to use a genuine pre-fix baseline, a p95 double-multiplication bug was finished
being fixed, and Phase 3/4's header checkboxes were marked complete — with a new CLAUDE.md
rule 8 making that checkbox-marking step explicit so it doesn't recur.

**Superseded further — Phase 3's closeout:** three review passes, approved for merge with
245 tests passing. 15-seed measured state: animal losses 52 → 22, plant losses 11 → 9,
mean money $15,082 → $20,086, `postcondition_failures`/`shed_discard_events` 0/15. Phase
3.5 then shipped the land-purchase retry and deliberately withheld the assignment-order
fix pending real portfolio logic — the incident that produced CLAUDE.md rule 7.

## What's Done

**Game mechanics — verified against ground truth**
- Reference docs compiled under `docs/game/`; the real engine
  (`kaggle_environments/envs/kaggriculture/kaggriculture.py`, 1,063 lines) read in full
  and used as ground truth. **5 factual errors corrected** in
  `kaggriculture-how-to-play.md`, each with a source-line citation in its Changelog.

**Strategy and architecture — decided**
- `docs/research/strategy-analysis-critique.md` is authoritative where it conflicts with
  `strategy-analysis.md`. Key reversals: the two players farm *physically separate
  boards*; the engine runs at **0.129 ms/step full-board**, making search affordable;
  geese/eggs are the scalable engine, melon is a bounded prize, tomato/strawberry are
  traps.
- `docs/architecture/agent-design.md` — the implementation document: committed portfolio,
  the three-layer module design, per-tier "done" definitions, non-goals, open risks.
- `docs/project_plan.md` — nine review-gated phases, updated in place.

**Code — Phases 0-4 merged to `master`; Phase 5 canary instrumentation on `master`, not
yet submitted**
- `agent/constants.py` — every engine constant, covered by `tests/test_constants.py`
  (assertions import the engine's own objects), plus the project's own policy
  thresholds in a separately-verified section.
- `agent/state.py` — `parse_observation` and `build_engine_state`; round-trip proven
  against the real `interpreter()` mid-episode.
- `agent/market.py` — price replica matching `market_price()` bit-for-bit across all 9
  products; sell sizing; validated opponent-volume reconstruction.
- `agent/actions.py` — all 15 guard-table rows, each recording rejections rather than
  failing silently.
- `agent/routing.py` (Layer B) — the priority loop, persistent greedy-nearest dispatch,
  shed-outward clustering, wheat-pickup-then-feed logistics, market orders, and (Phase 4)
  the two-pass distance-0 assignment order.
- `agent/portfolio.py` (Layer A, Phase 4) — standing quantities only, never one-shot
  flags; ask 20 geese from day 4; always replant melon; `land_target = 2`; melon posture;
  the §2.5 liquidation schedule.
- `main.py` — the real Layer A → Layer B pipeline, behind an exception guard that
  degrades a raising turn to `PASS` rather than forfeiting the episode, plus (Phase 5)
  temporary canary instrumentation clearly delimited for later removal.
- `agent/telemetry.py` — episode metrics, `run_log.jsonl`, the two-source no-op counter,
  board inspector.
- `submission.tar.gz` — built, reproducible, 41.3 KiB, validated by fresh extraction.
- **285 tests pass** (`uv run pytest`).

## What's In Progress / Unfinished

- **The actual submission.** `kaggle competitions submit kaggriculture -f
  submission.tar.gz -m "v1 heuristic + canary"` — deliberately not run this session; see
  `docs/project_plan.md`'s Phase 5 Handoff section for the exact commands and what to
  check/record afterward.
- **Everything gated on that submission**: the measured hardware derate (§6.1), the
  recomputed rollout budget (§2.3), the sandbox engine-import result, and real ladder
  episode/rating results.
- **`docs/architecture/observability.md` not written.** `agent/telemetry.py`'s docstring
  documents the schema meanwhile.
- ~~Deadline discrepancy flagged, not resolved.~~ **Resolved** — see the current-phase
  section above. `docs/spec.md` §1 now states the full timeline.
- **R1's feed-flow gate** (Known Risks, owner Phase 6) and **§1.8's unexercised posture
  rows** (needs a real melon opponent, which the ladder will provide) remain open by
  design, not overlooked.

## Next Steps

1. **Developer runs the Phase 5 submission** (see Handoff section in
   `docs/project_plan.md`). Everything else in Phase 5's scope is ready.
2. **Record the results**: derate factor, rollout budget, sandbox-import decision,
   episode/rating data — all in the specific documents Phase 5's Done Means names.
3. **Phase 6 — v2 planner**, sized to the *measured* budget once Phase 5 completes. Owns
   the R1 feed-flow gate along with the rollout work. Has roughly one extra week of
   margin against the corrected September 30 deadline than previously assumed — see
   `docs/project_plan.md`'s Phase 5 "Review before authorizing Phase 6" note.
4. **Phases 7-8 — second submission (canary removed), conditional v3.**

## Blockers / Open Questions

- **Phase 5's submission is the only remaining blocker on this phase.** Everything
  leading up to it is done and locally validated.
- **Unverified until submission: the 8x hardware derate.** Gates the v2 rollout budget.
  The canary that will measure it is implemented, tested, and its own cost is confirmed
  bounded (~15-22 ms observed locally, well under `actTimeout`).
- **The feed gate is a stock test, not a flow test (R1).** Costs ~$800/episode and drives
  the animal-loss regression. Tracked under Known Risks; owner Phase 6.
- **Melon-race dynamics still unvalidated.** §1.8's rows 2 and 3 are unexercised and row 3
  has never fired — peak observed opponent commitment in self-play is 12 tiles against the
  16-tile threshold. Ladder replays are the first real test.
- **No competitive intelligence.** Kaggle's forum and notebooks are JS-rendered and could
  not be read by available tooling. We will learn what the field does from ladder results,
  not in advance.
