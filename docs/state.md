# Project State

> Overwritten on each update — reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-12

> ## ⚠ THE LADDER AGENT IS NOT WHAT THIS REPO CONTAINS — BUNDLE IS READY, SUBMIT IS NOT RUN
>
> **The live Kaggle submission (`55434445`) runs the geese-centric portfolio. `master`
> runs cows.** Phase 5's original bundle was built and submitted before Phase 4b existed,
> so every ladder episode you can download — and every rating number below — describes
> the **superseded** agent, not the one in the repository. Local acceptance says the
> current code is worth ~$59.6k against the submitted build's ~$40k.
>
> **2026-08-12: `submission.tar.gz` has been rebuilt from the merged `master` and fully
> validated** (self-containment, both `env.run` smoke tests, health checklist, size —
> see Next Steps #2 for the numbers). **It has not been submitted.** Per this project's
> standing boundary — Claude Code prepares the bundle, the developer runs the submit —
> the one remaining action is:
> ```
> kaggle competitions submit kaggriculture -f submission.tar.gz -m "v1 cow portfolio (Phase 4b)"
> ```
> Run from the repository root, where the validated bundle already sits built. Until this
> runs, the gap stays open and ladder data keeps describing the old agent.

## Current Phase

### **Phase 4b — MERGED to `master` 2026-08-12 after a full review pass.** Replaces geese with cows as v1's core animal engine per §1.6's 2026-08-11 reversal (below). Fresh acceptance run at the live `townCenterSellInterval: 24`: **$59,644 mean vs `starter` / $59,386 vs `random`, 20/20 episodes above the $25,000 gate, zero animal losses across all 40 episodes** — supersedes Phase 4's $40,065 geese-centric baseline, not an additional data point alongside it. Full detail in `docs/project_plan.md`'s Phase 4b section and `agent-design.md` §1.9. 286 tests pass.

**The review verified rather than accepted the implementation's claims.** Independently: a 4,860-state sweep confirmed `geese_target` is 0 in every reachable state; a real episode confirmed the coop path is not merely deprioritized but never fires (0 coops, 0 `BUILD_COOP`, 0 goose purchases, 0 geese in shed — against a working control of 7 pastures built); the engine source was re-read to confirm `fertilizer_available` is set with no species check; and the animal-loss counter was proven to **discriminate** by running the superseded geese policy through the same detector and same seeds, which reported 5 losses where cows report 0. Four minor documentation/test defects were found and fixed during the review (below).

### **Phase 5 — SUBMITTED and on the ladder. Canary data is in and has already paid for itself twice: the derate is far better than assumed, and it caught a live-configuration mismatch that invalidated a season of local melon evidence.**

Submission `55434445` ("v1 heuristic + canary") is `COMPLETE`. Three episodes have run:
the Validation episode (91997046) and two public ladder matches (91997638, 91998588).
**285 tests pass**; the canary wiring is behaviour-neutral (seeds 1-5 vs `starter` finish
at exactly their pre-canary totals).

**Ladder results — 9W-11L over 20 public episodes.** Rating 600.0 → 415.4 (after two
opening losses) → **502.2** now. All 20 finished `DONE` on both sides; no crash, timeout
or error. Full analysis: `docs/research/ladder-performance-analysis.md`.

**The single most important number in that dataset:**

| | mean | sd | sd as % of mean |
|---|---|---|---|
| **Our** final money | $30,835 | $4,844 | **16%** |
| **Opponent** final money | $30,821 | $18,716 | **61%** |

**Our score barely moves; theirs varies hugely — so outcomes are decided by which
opponent we drew, not by how we played.** We score *more* in our losses ($31,427) than in
our wins ($30,112), and our money curve is statistically identical in both at every
checkpoint. We beat underdeveloped bots **6-0** and competent ones **1-10**
(animal-heavy 1-5, melon-heavy 0-4, wheat-heavy 0-1).

**Where losses happen: the late game.** Even in games we lost we were **ahead at day 20
by +$5,425**, lost the lead at day 24, and finished −$10,704. Our income rate *falls*
from $1,954/day (d10-20) to $1,117/day (d20-29); strong opponents accelerate to
**$4,066/day**. Our economy is a front-loaded one-shot melon harvest plus a thin
egg/fertilizer trickle, with no compounding late-game engine.

**Canary answers — both of §6.1's open questions resolved, now across all 20 episodes.**

| | measured over 20 episodes / 80 probes |
|---|---|
| `CANARY_ENGINE_IMPORT=OK` | **20/20** |
| `interpreter()` derate vs dev machine | **1.46x** (range 0.79-3.05x) |
| `deepcopy` derate | **3.16x** (range 1.53-6.58x) |
| worst p95 / worst single turn | **1.13 ms / 102.7 ms** (budget 1,000 ms) |
| `actTimeout` violations | **0** |

The engine **is** importable live, so Phase 6 need not vendor it. The assumed **8x derate
was pessimistic** — at the measured rates a 24-turn day-rollout costs ~5.7 ms, giving on
the order of **170 day-rollouts/turn** against §2.3's assumed ~41. Timing safety is now a
confirmed pattern, not a two-episode assumption.

### The configuration finding, and the re-validation it forced (2026-08-11)

**The live competition runs `townCenterSellInterval: 24`. Every simulation this project
has ever run used the pip package's default of 12, because none of them set it.** Found
by reading the live replay's configuration block. Now recorded permanently in
`agent-design.md` **§6.8**, alongside the full live-vs-default config table — a record
the project previously did not have.

Why it matters: that parameter halves town-centre absorption, and **melon is the only
product whose sole market sink is the town centre**. Live melon absorption is **~70
units/season, not the ~140** every prior melon decision was measured against.

**Re-validated, and both §1.7 decisions survived — no code change warranted.** 192
episodes, shipped `portfolio.py` as base Layer A, 8 seeds, both opponents, both intervals,
health gate clean in all 24 cells. Evidence:
`docs/research/simulation-results-town-interval.md`.

- **"Always replant" holds** — wins all four arms. **But its margin under live contention
  is now inside the seed spread**: mirror × interval 24 gives +$755 over never-replanting
  against a per-seed sd of $2,318 (6/8 seeds), down from +$4,146 at the old interval.
  Reported as inside-noise rather than dressed up. Still the right call — it is never the
  loser and an empty tile earns nothing — but a weak preference under contention now.
- **~15-tile first cycle holds decisively.** The intuition that halved absorption should
  favour a smaller position is **refuted in all four arms** (live `pass`: $38,103 at 15
  tiles vs $28,024 at 10 vs $21,475 at 6).
- **Fertilizer is unaffected, and structurally so** — it is excluded from
  `TOWN_CENTER_PRODUCTS` entirely, so the parameter has no path to it at any value. §1.6a
  needed no numeric change; its table and the 493-unit figure reproduce exactly.
- **§1.3's numbers needed no correction either** — they are pure price-curve properties
  with no interval term, verified rather than assumed.

The interval correction's predicted effect is **visible in live play**: against opponents
committing ≥16 melon tiles (6 episodes) we average $27,372 and go 2W-4L; against the rest
(14 episodes) $32,319 and 7W-7L. Melon finished at or near the $1 floor in 4 of 20.

### RESOLVED 2026-08-11: cows replace geese as the core engine. §1.6 is overturned.

The open question below was tested by simulation the same day it was raised. **Verdict:
the field is right and §1.6 was wrong.**

Measured with the shipped `portfolio.py` as the base Layer A (only the animal allocation
varying), driving shipped `routing.py`, 8 seeds, **`townCenterSellInterval: 24`**, health
gate clean in every cell:

| candidate | vs `pass` | **MIRROR (decisive)** | vs ladder cow archetype |
|---|---|---|---|
| baseline: 20 geese, 0 cows (shipped) | $38,103 | **$26,413** | $27,239 |
| 20 geese + 5 cows | $34,654 | $26,041 *(inside noise)* | $26,683 |
| 8 geese + 12 cows | $34,654 | $26,041 *(inside noise)* | $26,683 |
| **0 geese, 16 cows** | **$60,247** | **$48,172** | **$48,172** |
| | +$22,144, 8/8 | **+$21,759, 8/8, SEPARATED** | +$20,933, 8/8 |

**The free-rider hypothesis is refuted, and not narrowly.** Mirror self-play is exactly
the scenario that should have collapsed milk through its 76-unit floor, and it does not:
both players running cows still finishes with milk **194 units *below* `I0`** — scarce,
not glutted. The feed gate caps every player at ~5–6 animals (~111 milk units) against
~520 units of season absorption. Break-even against eggs needs an opponent fielding
**~26 cows**; the ladder maximum ever observed is 11.

**Mechanism:** at the *same* herd size (~5–6), 111 milk units at ~$290 beats 167 eggs at
~$43. Milk's base is $160 vs egg's $50, cows cost ~⅓ the harvest actions (interval 2 /
`max_held` 6 vs 1/4), and animal losses fall **2.4 → 0.0**.

**Root cause of the original error:** "milk floors at 76 units" is a *standing oversupply*
threshold, not a season cap — and milk's absorption drains **7.4× faster than melon's**.
This is the same standing-oversupply-vs-flow conflation behind the
`townCenterSellInterval` error, now the second time it has produced a wrong portfolio
conclusion.

**Critical implementation note:** adding cows *alongside* geese does not work — geese are
purchased first and consume the feed gate's allowance, so both middle candidates measured
inside noise. The change **replaces** geese (`geese_target` → 0), it does not supplement
them.

**Implemented 2026-08-12 (Phase 4b, branch `phase-4b-cow-portfolio`, not yet merged).**
`DayIntent.cow_target` shipped as a retry-safe standing quantity; `geese_target` is 0
unconditionally, `cow_target` gated to `constants.COW_TARGET = 16` from day 4; the two
`routing.py` patches (`_animal_orders`, `_market_orders`) landed. A fresh acceptance run
(`docs/research/sim_phase4b_acceptance.py`, real `env.run(["main.py", opponent])`, 20
episodes each vs `starter`/`random`, live `townCenterSellInterval: 24`) confirmed the
research figures reproduce end-to-end through the actual submission path, not just the
research harness: **$59,644 mean vs `starter` / $59,386 vs `random`, 20/20 above the
$25,000 gate, zero animal losses across all 40 episodes** (research sweep had projected
2.4 → 0.0; the full acceptance run landed at exactly 0). 286 tests pass. Full detail:
`docs/project_plan.md`'s Phase 4b section, `agent-design.md` §1.9/§5.3.

**Sheep/wool — RESOLVED 2026-08-12, Open Question 8 closed. The shipped 1-2 allocation
stands; no production change.** Tested with the same method and the same mirror-decisive
standard cows got. No allocation beats the baseline under mirror (4/6/8 sheep: −$62, 0/8
seeds; 2 sheep from day 4: +$106, 4/8 — noise; 6 from day 4: −$708). The one separated
result runs the *other* way: **removing sheep costs −$1,688**, because the recovered slots
(5.4 cows + 1.4 sheep → 7.0 cows) buy cows worth less than the sheep they replace.

**Raising the sheep target is inert, not merely under-delivered** — asks of 2/4/6/8 all
buy exactly one sheep on day 27. `feedable_herd_growth` is a whole-herd cap
(`shed_wheat // 3 − herd`) whose headroom is already **negative from day 15**, and
`_animal_orders` serves SHEEP before COW. The binding constraint is wheat throughput, not
wool's market. **§1.6's stated reason was wrong for the third time in the same way** — "59
units of headroom, a third sheep sells into the floor" reads standing oversupply as a
season cap; wool's actual absorption is **142-394 units/season** (seed-dependent, because
YARN_STORE's unlock day is a random draw) and wool finishes 200-277 units *below* `I0` at
~$246, scarce all season even against a 7-sheep competitor. This time the conflation did
not change the answer. Evidence: `docs/research/simulation-results-sheep-portfolio.md`.

---

### The open question as originally raised (2026-08-11, now resolved above)

**The entire competitive field has inverted our portfolio, and milk is trading at double
its base price.** Not one opponent in 20 episodes ran 4+ geese (mean 0.7, max 3); 9 of 20
ran 4+ cows, and the top scorers run 6-11. Measured across all 20 episodes, **milk ends
the season at a mean $310 against its $160 base** (below `I0` in 20/20 — chronically
under-supplied), wool at $229 vs $200, while egg sits at $55 vs $50. At realized ladder
prices a cow is worth roughly **4x a goose per animal**, for fewer actions.

`agent-design.md` §1.6 sets cow = 0 and geese ≈ 20. **This is not yet evidence that §1.6
is wrong** — milk floors at just +76 units of oversupply, so the premium may be a
free-rider effect that vanishes the moment we compete for it (one episode already shows
wool at $1), and the under-supply may be an artifact of a field that is hours old. But
the project has never tested a cow, and this is the biggest unexplained gap in the data.
**Recommended next step is a measurement, not a portfolio change** — see the analysis
doc's §9.

**Two previously-held beliefs are refuted by the 20-episode data:**
- **R1's herd cap is not why we lose.** It reproduces exactly (peak geese mean 6.6, range
  5-8) but does **not** separate wins from losses (6.8 vs 6.5). It caps our level; it does
  not decide games.
- **Coop overbuilding does not steal crop tiles.** Behaviour is sharply bimodal (9
  episodes peak at 5-8 coops, 11 at 45-50), but a tile census shows **25-35 tiles sit
  empty every day** even in low-coop episodes. Tiles were never the constraint — crew
  throughput and the hour-9 planting cutoff are (§2.4a).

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

**Superseded — Phase 4's closeout, kept for context (see the current-phase section above
for the Phase 4b figures that replace the $40,065 headline below):**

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
  melon is a bounded prize, tomato/strawberry are traps. (Its "geese/eggs are the
  scalable engine" call was itself overturned 2026-08-11 — cows are; see §1.6.)
- `docs/architecture/agent-design.md` — the implementation document: committed portfolio,
  the three-layer module design, per-tier "done" definitions, non-goals, open risks.
- `docs/project_plan.md` — nine review-gated phases, updated in place.

**Code — Phases 0-4 and 4b merged to `master`; Phase 5 canary instrumentation on
`master`. The submitted bundle is older than `master` — see the banner at the top.**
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
- `agent/portfolio.py` (Layer A, Phase 4; animal engine reversed in Phase 4b) — standing
  quantities only, never one-shot flags; **ask 16 cows from day 4, geese target 0
  unconditionally** (Phase 4b, 2026-08-12; was 20 geese / 0 cows through Phase 4); always
  replant melon; `land_target = 2`; melon posture; the §2.5 liquidation schedule.
- `main.py` — the real Layer A → Layer B pipeline, behind an exception guard that
  degrades a raising turn to `PASS` rather than forfeiting the episode, plus (Phase 5)
  temporary canary instrumentation clearly delimited for later removal. The submitted
  build predates Phase 4b — the live submission is still running the geese-centric
  policy until a resubmission lands.
- `agent/telemetry.py` — episode metrics, `run_log.jsonl`, the two-source no-op counter,
  board inspector.
- `submission.tar.gz` — **rebuilt 2026-08-12 from the merged Phase 4b `master`**, 99.2
  KiB, validated by fresh extraction (self-containment, both opponent smoke tests, full
  health checklist). Superseded: the earlier 41.3 KiB build was from the pre-Phase-4b
  geese-centric tree and is what the live ladder submission still runs. **Not yet
  submitted** — see the banner and Next Steps #2.
- **286 tests pass** (`uv run pytest`).

## What's In Progress / Unfinished

- **Record the canary results into the design docs.** The numbers are measured and in
  hand (above), but `agent-design.md` §6.1 still states the assumed 8x derate and §2.3
  still sizes the rollout budget from it. Phase 5's remaining Done Means items are
  bookkeeping now, not measurement.
- **`docs/architecture/observability.md` not written.** `agent/telemetry.py`'s docstring
  documents the schema meanwhile.
- ~~Deadline discrepancy flagged, not resolved.~~ **Resolved** — see the current-phase
  section above. `docs/spec.md` §1 now states the full timeline.
- **R1's feed-flow gate** (Known Risks, owner Phase 6) and **§1.8's unexercised posture
  rows** (needs a real melon opponent, which the ladder will provide) remain open by
  design, not overlooked.

## Next Steps

1. ~~Portfolio re-evaluation experiment.~~ **DONE 2026-08-11 — cows win decisively.**
2. **SUBMIT TO KAGGLE — the one open action, and a manual developer step.** The bundle is
   built and validated (2026-08-12): `tar -czf submission.tar.gz main.py agent/` from the
   merged `master`, **99.2 KiB** (well under the 100 MiB limit). Validated three ways,
   matching Phase 5's original discipline — extracted to a neutral scratch directory
   (outside the project tree) and run via the venv's `python.exe` directly (not `uv run`,
   which requires the project's `pyproject.toml`): (1) confirmed `import agent` genuinely
   fails first, so the self-containment test isn't vacuous; (2) both
   `env.run([abs_path_to_main.py, opponent])` smoke tests finished `DONE` for `random`
   and `starter` at seed 1, money in the expected cow-portfolio range ($59,170/$59,439);
   (3) the full health checklist against the extracted bundle across three seed/opponent
   combinations — 0 no-ops, 0 plant losses, 0 animal losses, 0 shed discards, worst turn
   8.9 ms against the 1,000 ms `actTimeout`. **Not yet submitted.** Per this project's
   standing boundary, Claude Code prepares the bundle; **the developer runs**:
   ```
   kaggle competitions submit kaggriculture -f submission.tar.gz -m "v1 cow portfolio (Phase 4b)"
   ```
   Treat it with the same deliberate go/no-go as Phase 5's first submission — it is
   externally visible and consumes a day's submission budget — but note the cost of *not*
   doing it is now concrete: roughly $19k/episode of local-measured performance the
   ladder never sees.
3. ~~Implement the cow portfolio.~~ **DONE and MERGED 2026-08-12 — Phase 4b.**
   `DayIntent.cow_target`, the two `routing.py` patches, `geese_target → 0` /
   `cow_target = 16` in `portfolio.py`, the `constants.py` entry with its rule 7
   evidence, test coverage, and a fresh acceptance baseline at
   `townCenterSellInterval: 24` all landed, reviewed and verified end-to-end through the
   real submission path.
4. **Close out Phase 5's bookkeeping**: write the measured derate (1.46x/3.16x) into
   `agent-design.md` §6.1, the recomputed rollout budget (~170 day-rollouts/turn) into
   §2.3, the vendor-or-import decision, and the ladder results into Phase 5's Done Means.
5. **R1's feed-flow gate** — still worth fixing, and the sequencing logic held: the feed
   gate is exactly what caps the herd size, so it should be re-derived for the cow mix
   rather than the old geese-era numbers.
6. ~~Test sheep/wool the way cows were just tested.~~ **DONE 2026-08-12 — Open Question 8
   closed, no production change.** The shipped 1-2 allocation stands; raising it is inert
   because the feed gate has no headroom left by day 15. Folded into item 5: **the sheep
   question is now a consequence of R1**, not a portfolio question — if a flow-based feed
   gate raises the sustainable herd, the sheep-vs-cow split reopens, and
   `docs/research/simulation-results-sheep-portfolio.md`'s per-slot numbers are the
   starting point.
7. **Phase 6 — v2 planner**, sized to the measured budget. Has roughly one extra week of
   margin against the corrected September 30 deadline.
8. **Phases 7-8 — second submission (canary removed), conditional v3.**

## Blockers / Open Questions

- ~~Unverified: the 8x hardware derate.~~ **RESOLVED by the canary** — 1.79x for
  `interpreter()`, 5.00x for `deepcopy`, engine import works live. Needs writing into
  §6.1/§2.3.
- **Local simulation still defaults to `townCenterSellInterval: 12` unless a harness sets
  24.** §6.8 records the live value, but nothing enforces it — any future melon work that
  forgets is measuring a game the competition is not running. The v1 acceptance numbers
  in §1.9/§5.3 were all taken at 12.
- ~~Is §1.6's portfolio right?~~ **RESOLVED 2026-08-11: no — cows replace geese**
  (+$21,759, 8/8 seeds, mirror-decisive), **and implemented 2026-08-12** (Phase 4b,
  `phase-4b-cow-portfolio`, $59,644/$59,386 mean, 20/20 gate, 0 animal losses across 40
  acceptance episodes — merged 2026-08-12, not yet resubmitted). The cow rejection *did*
  rest on reading milk's 76-unit standing-oversupply threshold as a season cap.
  **Sheep/wool now tested too — Open Question 8 closed 2026-08-12, decision unchanged**
  (the same conflation was found in the sheep row's reasoning, but it did not change the
  answer; the real cap is the feed gate, i.e. R1 below).
- **The feed gate is a stock test, not a flow test (R1) — and it is now the binding
  constraint on the whole animal portfolio, not just a loss-rate issue.** Open Question 8
  found its headroom is *negative* from day 15 onward, which is why the sheep target
  cannot convert at any value. Fixing R1 is what would reopen the sheep-vs-cow split.
  Reproduces live (animal losses
  2.70/episode vs 2.85 local). Confirmed *not* to be what decides games. Tracked under
  Known Risks; sequenced after the portfolio question.
- **Our late game has no engine.** Income decays $1,954/day → $1,117/day while strong
  opponents accelerate to $4,066/day. This is the mechanism behind every loss and is a
  Layer A property, not a search-quality one.
- **Melon-race dynamics: partially validated, and the open part got sharper.** §1.8's
  **row 3 fired for the first time in live play** and behaved as designed; contested
  melon measurably costs ~$4,900 and flips the record (2W-4L vs 7W-7L). What remains open
  is whether always-replant is right against a melon-*heavy* opponent: mirror self-play
  only contests melon with our own 15-tile posture cap, while live opponents commit 22-25
  tiles and floor the market. Open Question 6.
- **Field maturity is a moving target.** These 20 episodes are from the competition's
  first hours. Both the milk premium and the melon contention rate may shift as the field
  converges — any strategy conclusion drawn now should be re-checked as episodes
  accumulate.
- **No competitive intelligence.** Kaggle's forum and notebooks are JS-rendered and could
  not be read by available tooling. We will learn what the field does from ladder results,
  not in advance.
