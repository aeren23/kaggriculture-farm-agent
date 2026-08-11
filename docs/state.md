# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-11

## Current Phase

### **Phase 4 reviewed and APPROVED FOR MERGE (2026-08-11). Phase 5 — first live submission + hardware canary — is authorized to begin. v1 is feature-complete and clears its gate.**

`agent/portfolio.py` (Layer A) exists and `main.py` runs the real Layer A → Layer B
pipeline. **262 tests pass.**

**Measured over 20 episodes vs `starter` and 20 vs `random`**, driving `main.py` through
the real submission path (CLAUDE.md rule 7 configuration: `portfolio.py` as shipped,
driving `routing.py`, seeds 1-20):

| | vs `starter` | vs `random` |
|---|---|---|
| Mean final money | **$40,065** | **$40,261** |
| ≥ $25,000 gate | **20/20** (min $35,975) | 20/20 |
| Record | **20W-0L-0T** | 20W-0L-0T |
| Silent no-ops / shed discards | 0 / 0 | 0 / 0 |
| Plant losses | **0** | **0** |
| Animal losses | 57 total (2.85/ep) | 57 total |
| Worst single turn | 111.8 ms (budget 1,000) | 90.2 ms |

**The v1 gate is met with a 60% margin.**

### What the merge review independently confirmed

The review re-derived every load-bearing claim from its own runs rather than the
implementation report. All of these reproduce: the money and gate figures (exactly,
against all 40 raw `run_log.jsonl` rows); the health gate; the assignment-order fix
(**+$4,912 vs `pass`, +$4,431 vs mirror, 7/8 seeds each, self-watered 46.9% → 100.0%**,
re-measured with master's single-pass loop restored as the baseline); `land_target = 2`
respected in 20/20 episodes; N3's closure; Layer A purity (four direct probes, not the
test's word); zero unsold egg/melon/wool/fertilizer at episode end; dependency direction;
non-scope; the 120.1 KiB bundle (91.8 KiB as an actual tarball); and 262 passing tests.
`env.run(["main.py", "main.py"])` — the shape of Phase 5's Validation Episode — also runs
clean on both sides.

### Three diagnoses the review corrected — none changes a shipping decision

- **R1 — the animal-loss regression's stated cause is wrong.** The *timing* holds (all 57
  deaths on day ≥ 23, 84% on day ≥ 25) and, importantly, **no death involved stranded or
  undelivered wheat**, so this is not a recurrence of Phase 3's B2. But it is not
  "starvation after wheat's day-26 planting cutoff": the shed hits zero wheat on **day
  24**, with wheat still being planted through day 27. The real mechanism is that
  `feedable_herd_growth` gates on a shed **stock** and never on **flow** — Phase 4's
  throughput gain banks ~16 wheat mid-season, the gate converts it into animals, and the
  herd then runs a permanent deficit against ~4 units/day of real production. Now tracked
  under Known Risks with its measurement; owner **Phase 6**.
- **R2 — §1.8's melon posture: the floor is live, only the *variation* is inert.** The
  floor capped the sell below holdings on **201 turns** of mirror self-play. The original
  reason given ("the farm never holds enough for it to bite") inverts the mechanism —
  binding depends on the **shared market** filling, not on our holdings. **Do not delete
  this floor as dead code.** What is genuinely inert: the posture never changed a sell
  versus a fixed 120, and row 3 (16+ opponent tiles) has never fired.
- **R3 — §1.9's "measured" volumes were undercounted ~25%** by a helper that reads the
  shed delta on sell turns, against a design that deliberately does same-turn
  `HARVEST → PLACE → SELL`. True per-episode: eggs ~144 (reported 110), melon ~115 (86),
  fertilizer ~89 (64), wool ~3.9 (2). §1.9 corrected. Its conclusion is unchanged, and
  the net-money row was never affected.

Two research-tooling defects, **both fixed in the housekeeping pass below**: **R4** —
`sim_phase4_assignment_order.py` bound its baseline arm to the now-fixed
`routing.refresh_assignments`, so it could no longer reproduce the numbers it is cited for
(the numbers themselves were genuine). **R5** — the p95 double-multiplication fix was only
half applied; the per-episode progress line printed `p95=548.00ms` where the summary
correctly printed `0.55 ms`.

**Inherited items, all discharged:** the assignment-order fix was re-measured under the
real portfolio and **landed with its own evidence**, neither Phase 3.5 figure inherited;
`_hire_orders`' risk was reviewed, is unchanged by Phase 4's hiring logic (still a flat
10/day), and is correctly **not** claimed as incidentally fixed; §1.9 was rewritten here
using this phase's runs, as its own Done Means item specified.

Also closed: **N3**, the Layer A/B seam — the endgame liquidation schedule moved out of
`routing._sell_orders` into `portfolio._sell_floor`, so Layer B no longer outvotes Layer A
on a portfolio decision.

**One Done Means item is not met and is reported as such:** "zero animal losses" fails at
2.85/episode against Phase 3's 1.47, while plant losses went to zero and money roughly
doubled. Money is the scoring function, so the trade is taken knowingly — but it is a
trade, and R1 now records what actually causes it.

### Post-review housekeeping (2026-08-11), merged with Phase 4

Six follow-ups closed. **274 tests pass** (was 262), and the refactor is verified
behaviour-neutral: seeds 1-5 vs `starter` finish at exactly their pre-refactor totals.

1. **`CLAUDE.md` now lives at the repository root** — the standard location Claude Code
   reads automatically. Stale `docs/CLAUDE.md` pointers updated (its own structure
   diagram, `strategy-analysis.md`); `docs/project_log.md`'s append-only entries are
   left alone, since they correctly record where the file was at the time.
2. **`main.py` can no longer forfeit an episode.** `agent()` wraps `_decide_turn()` and
   degrades to a legal `PASS` payload on any `Exception`, printing the traceback to
   stderr so it lands in Kaggle's downloadable agent log. `KeyboardInterrupt`/`SystemExit`
   still propagate. `tests/test_main.py` (9 tests) injects faults at every stage —
   parsing, Layer A, Layer B — and asserts an episode with intermittent failures still
   runs to completion instead of being marked ERROR.
3. **Rule 4 dedup.** `LIQUIDATION_DAY`, `LIQUIDATION_PRICE_FLOOR`, `STEADY_STATE_DAY`,
   `SELL_PRICE_FLOORS` and `LAND_TARGET_QUADRANTS` moved into `agent/constants.py` under
   a "project policy thresholds — NOT engine mirrors" heading; `portfolio.py` and
   `routing.py` both read from there. `tests/test_constants.py` gained a two-list
   coverage guard plus an AST test that fails if a literal copy is reintroduced. The
   `constants` import in `portfolio.py` is now genuinely used, so it stays.
4. **R4 fixed** — the assignment-order harness carries its own copy of the pre-Phase-4
   single-pass loop as the baseline, and refuses to run if the two arms are the same
   object. Re-run confirms **+$4,912 vs `pass` / +$4,431 vs mirror, 7/8 seeds each,
   46.9% → 100.0%**, straight from the committed script.
5. **R5 fixed** — every use of `turn_ms_percentile` audited; the only double-multiply was
   the progress line, now `p95=0.70ms` matching its summary. Keys renamed `p95_ms` /
   `worst_ms` so the unit is in the name.
6. **Process gap fixed** — Phase 3 and Phase 4 header checkboxes were still `[ ]` after
   merge approval. Marked, and **`CLAUDE.md` rule 8** now makes the five close-out edits
   an explicit checklist with the header checkbox called out first, since "update the
   plan" had been read as the prose edits alone.

---

**Superseded — Phase 3's closeout, kept for context:**

Phase 3 went through three review passes and was approved for merge with **245 tests
passing**. Final measured state, 15 seeds: animal losses 52 → 22, plant losses 11 → 9,
mean money $15,082 → $20,086, `postcondition_failures` **0/15**, `shed_discard_events`
**0/15**, worst per-turn p95 **0.84 ms**, §6.5's day-4 goose opening intact. The three
blockers were B1 (`_FEED_DAYS_BUFFER` 2 → 3, rejected on evidence that never tested it),
B2 (§2.2's `DELIVER` tier missing while the docstring claimed it), and B3 (a bootstrap
deadlock B2 exposed, where the wheat sell-reserve pinned the shed at 1 unit and no animal
was ever bought). Phase 3.5 then shipped the land-purchase retry
(`DayIntent.land_target`) and deliberately withheld the assignment-order fix, whose sign
depended on the Layer A it ran under — the incident that produced CLAUDE.md rule 7.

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

**Code — Phases 0-4 merged to `master`**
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
  degrades a raising turn to `PASS` rather than forfeiting the episode.
- `agent/telemetry.py` — episode metrics, `run_log.jsonl`, the two-source no-op counter,
  board inspector.
- **274 tests pass** (`uv run pytest`).

## What's In Progress / Unfinished

- **Phase 5 is authorized and is the next work.** Kaggle CLI is installed but **not
  authenticated**, and the competition rules have **not** been accepted via "Join
  Competition" — a manual browser step that blocks submission entirely.
- **`docs/architecture/observability.md` not written.** `agent/telemetry.py`'s docstring
  documents the schema meanwhile.
- **Zero submissions made.** The competition clock is running (deadline September 23,
  2026 — **~6 weeks**).
- All six Phase 4 review follow-ups are closed (see the housekeeping section above). What
  remains open is deliberate: R1's feed-flow gate (Known Risks, owner Phase 6) and §1.8's
  unexercised posture rows (needs a real melon opponent).

## Next Steps

1. **Phase 5 — first live submission + hardware canary.** Not deferrable. Authenticate
   the Kaggle CLI, accept the competition rules, bundle `main.py` + `agent/`, ship the
   timing probe, and replace the assumed 8x hardware derate with a measured number.
   Carry the five review notes in `project_plan.md`'s "Review before authorizing Phase 5"
   into what gets monitored.
3. **Phase 6 — v2 planner.** Owns the R1 feed-flow gate along with the rollout work.
4. **Phases 7-8 — second submission, conditional v3.**

## Blockers / Open Questions

- **Kaggle CLI not authenticated; competition rules not accepted.** Both block Phase 5
  entirely, and "Join Competition" is a manual browser step. Do them first.
- **Unverified assumption: the 8x hardware derate.** Gates the v2 rollout budget —
  resolved by the Phase 5 canary. Compare the canary's **p95** (~1 ms locally), not its
  worst single turn (90-112 ms locally, and scheduling noise rather than agent cost).
- **The feed gate is a stock test, not a flow test (R1).** Costs ~$800/episode and drives
  the animal-loss regression. Tracked under Known Risks; owner Phase 6.
- **Melon-race dynamics still unvalidated.** §1.8's rows 2 and 3 are unexercised and row 3
  has never fired — peak observed opponent commitment in self-play is 12 tiles against the
  16-tile threshold. Ladder replays are the first real test.
- **No competitive intelligence.** Kaggle's forum and notebooks are JS-rendered and could
  not be read by available tooling. We will learn what the field does from ladder results,
  not in advance.
