# Tools

The reusable instruments this project built to measure the live Kaggriculture field, rather
than guess about it. Organized by **what each script operates on**, not by the date it was
written — the four categories below are stable; individual scripts get added to them over time.

Run everything from the **repository root**, with the project venv:

    .venv/Scripts/python.exe tools/<category>/<script>.py [args...]

All path resolution in these scripts is either relative to the script's own location (so moving
the *category* directory would require updating `REPO = os.path.dirname(...)` chains — see the
comment at the top of each script that has one) or relative to the current working directory
(so it assumes you're running from the repo root, matching every example in this file).

---

## `corpus/` — statistics over the public episode dataset

No game engine, no replay JSON, no opponent code — just aggregate numbers from
`georgymamarin/kaggriculture-episodes` (`episodes.csv`, `agents.csv`, `teams.csv`,
`stream_hashes.csv`, `episode_features.csv`). Answers questions about the *whole field* at once.

**Data prerequisite** — pull a fresh snapshot before trusting any number here (the field moves
day to day):

```bash
mkdir -p data/external/episodes_fresh
for f in episodes.csv agents.csv teams.csv daily_stats.csv \
         per_submission_coverage.csv stream_hashes.csv episode_features.csv; do
  ./.venv/Scripts/kaggle.exe datasets download \
    -d georgymamarin/kaggriculture-episodes -f "$f" \
    -p data/external/episodes_fresh --force
done   # then unzip each in place
```

Several scripts here hardcode a specific dated snapshot directory (e.g. `data/external/
episodes_0901`) rather than `episodes_fresh` — that pins the exact corpus a historical finding
was measured against. Point a script at a newer snapshot before reusing its *number*; its
*method* stays valid regardless.

| script | answers | key finding when last run |
|---|---|---|
| `verify_hash_recipe.py` | is a locally computed stream hash comparable with the dataset's? | 32/32 match — gate for everything below that touches `stream_hashes.csv` |
| `health_check.py` | do our episodes time out or crash live? | no — 11/11 ran 719 turns on engine 1.32.7 |
| `live_standing.py` | are our submissions' ratings mature, or frozen mid-walk? | one submission was read as a verdict at 1727.1 while still falling; see `rating_convergence.py` |
| `our_episodes.py` | do we win, and against whom? | banks and opponent ratings for every sampled episode of a submission |
| `ladder_drift.py` | is the field's rating distribution moving day to day? | median flat over the observed window; the top band moved independently |
| `rating_convergence.py` | how many episodes before a submission's rating means anything? | ~40 episodes; +3 median gap by then, −1,267 at episode 1 |
| `episode_arrival_rate.py` | how fast do episodes accumulate after a submission? | every submission starts at exactly 600; ~49 episodes land in the first 3 hours |
| `rating_wander.py` | how much does one submission's own rating bounce around, converged? | median spread ~60 points over its last 20 episodes |
| `band_profiles.py` | what does each rating band farm, and how wide is its bank spread? | every band farms the same board; watch the spread column, not just the median |
| `decile_split.py` | what separates a good episode from a bad one? | the market price floor, not board size — see the finding below |
| `family_by_cut.py` | do we share a route with the top, and for how long? | only the opening (see the caveat below — do not trust `t400`/`t719` alone) |
| `top100_families.py` | which route families populate the current top, and do we hold one? | **caveat: see "fingerprints identify episodes, not agents" below before trusting this** |
| `cluster_by_stream_hash.py` | how concentrated is the field on shared route prefixes? | top-500 share an opening 86% of the time; by t400 that drops to 9% |
| `reactivity_by_band.py` | is the top band more reactive to the live world than lower bands? | no — median first divergence is turn 136 in every band |
| `family_rating_recent_window.py` | what rating does a route family actually reach, recently? | pairs with `top100_families.py`; narrows the window to recent submissions |
| `profile_by_rank.py` | what does each rank band actually farm? | melon count is the >1k signature; strawberry separates the top |
| `fingerprint_our_builds.py` | where do our own builds sit on the family map? | prints each build's own `stream_h*` fingerprints for cross-reference |
| `profile_top_teams.py` * | what do the current top-3 teams actually do? | three different builds; each opens with a single fixed day |
| `bank_curves.py` * | where in the season does a gap between us and the top open? | tracks bank day-by-day against a live reference |
| `realization_gap.py` * | when we lose, is it volume or price? | price — a small volume gap, a large realized-price gap |
| `market_conditions.py` * | what prices do our own sells actually meet? | compares local-bench prices against live for the same good |
| `opponent_market_contention.py` * | does any local opponent reproduce the live economy? | motivated `tools/bench/calibrated_bench.py` — see its own gate |

\* Needs full replay JSON under `docs/web-search/top5_replays/*/replays_raw/*.json`
(gitignored) — pull one at a time from the episode CDN, `https://www.kaggleusercontent.com/
episodes/{episode_id}.json` (confirmed live; `storage.googleapis.com/kaggle-episodes/` 404s).

### ⚠ Fingerprints identify episodes, not agents

`family_by_cut.py` and `top100_families.py` cluster teams by `stream_hash` — a hash of the
action stream up to a fixed turn. **This does not establish agent identity.** Measured on our
own builds, five seeds each, self-play: one agent produces **1** distinct hash at `t24`/`t100`,
but **5 distinct hashes** at `t400` and `t719` — i.e. those late cuts are dominated by the
random seed, not by who is playing. And `t100`, though deterministic, is only an *opening*:
29,716 corpus episodes share one of our own four `t100` hashes. **No cut in this dataset
establishes whether two teams run the same code.** For that, use
`tools/replay/behavioural_identity.py` instead — it feeds a team's own recorded observations
into an agent you have and compares the resulting actions directly. Full writeup:
`docs/analyzes/p6-the-package-is-the-ceiling-2026-09-07.md`.

---

## `replay/` — turn-by-turn analysis of one episode

Reads a full replay JSON (from the CDN URL above, cached under `data/external/our_replays/`)
and reconstructs what happened turn by turn: market inventory, prices, sell orders, shop draw.

| script | answers | key finding when last run |
|---|---|---|
| `endgame_audit.py` | what does each seat leave on the table at the buzzer? | **nothing, on either side** — both liquidate clean in all three live losses (no unsold stock, no standing plants, both still earning on d29). It also killed a lead: "our wool revenue flatlines at d27" was an artifact of single-product attribution, not a real stop. Reads money deltas, which liquidation bundling cannot hide. |
| `money_ledger.py` | when we lose, which product is the gap in — exactly? | reconciles money instead of counting SELL orders, and prints a residual that is zero by construction so a broken partition can't be read as a finding. Says wool is the biggest line in 2 of our 3 worst recent losses (−$17,261 and −$24,115, both in games where the town opened 2 YARN_STOREs). **Use this, not the per-unit columns in `floor_autopsy.py`,** on any build that issues blanket sell orders. |
| `floor_autopsy.py` | does the $1 price floor actually happen in our own bad games? | yes, in 7/7 episodes checked; names the turn and the good. **Its unit and $/unit columns are order quantities and are unusable for the current lineage** (it issues blanket orders of 6,146 WOOL and 10,069 FERTILIZER); the price attribution was also off by one turn until 2026-09-12 — see the step-alignment note in `money_ledger.py`. |
| `market_inventory.py` | what does the ground-truth market inventory look like, not just issued orders? | inventory caps at exactly the documented standing-oversupply thresholds |
| `floor_recovery.py` | does a floored price recover if selling pauses? | barely — no 24h window exists where both players stop selling a floored good |
| `shop_draw_live.py` | does the town's shop draw predict our bank in real games? | yes — matches the self-play correlation independently, n=7 |
| `behavioural_identity.py` | is a team (whose code we've never seen) running an agent we have? | feeds their recorded observations into our agent and diffs the actions turn by turn — see the two replay-format gotchas in its own docstring before trusting a 0% match |

---

## `bench/` — the calibrated measurement harness

Plays live episodes via `kaggle_environments`, not historical replays. This is the harness
every guard-layer or candidate-agent decision in this project has been gated on since
2026-09-05 — **do not measure a change against `pass` or `random`**; a single-sided opponent
cannot glut the shared market and overstates the median by ~1.8×.

| script | answers | key finding when last run |
|---|---|---|
| `presubmit_check.py` | is this build safe to submit? | CLAUDE.md rule 5's checklist against any build directory — runs vs `random` and `starter`, gates on the absolute $25,000 median, full 719 turns, per-action time, and sizes the **whole package** (a multi-file build's `main.py` is 1 KB while its `actions.json` is 5 MB, so sizing one file answered the wrong question). |
| `calibrated_bench.py` | does self-play reproduce the live bank distribution? | yes — p10 within 2.6–9.2%, sd within 5.5–13.7%, on two different builds. **Run this gate before trusting any measurement made with `paired_measure.py`.** |
| `paired_measure.py` | does variant X beat base agent Y? | the general-purpose harness: pairs every seed, reports p10/median/W-L-T, and splits by the shop-draw bucket so a policy can't look good by accident |
| `shop_draw_selfplay.py` | does the shop-draw effect reproduce locally, isolated from all other variance? | yes, n=40, both seats identical — the draw is the only variable and it still correlates +0.661 with bank |

**Usage pattern for `paired_measure.py`:**

    .venv/Scripts/python.exe tools/bench/paired_measure.py <base main.py> <variant main.py> [more variants...] --seeds N

Every arm plays the *unguarded base* as its opponent (not `pass`), so the market is glutted from
both sides. Results are pooled **and** split by `day-10 strawberry-buyer count` — read the split,
not just the pooled row: a variant that only wins in the rich-draw bucket is winning games that
were already won.

---

## `candidates/` — turning a notebook or an idea into a testable agent

| script | does | notes |
|---|---|---|
| `build_from_notebook.py` | extracts a runnable `main.py` (+ data files) from a pulled `.ipynb` | handles five packaging shapes seen in public notebooks so far: `%%writefile` cells, a base64/gzip payload cell, a single `AGENT_SOURCE = '...'` literal, a `SETTINGS = {...}` cell written to `settings.json`, and a base64'd tar archive — including one split across parenthesized string concatenation. Preserves directory structure (flattening it once left a package raising `ModuleNotFoundError`, which then scored as a novel board rather than a broken build). Verifies any sha256 the notebook declares. |
| `v219_gate_probe.py` | why doesn't our own fourth-quadrant program fire? | the package already owns one (`_V219`): it buys SE on day 18 and plants tomato, worth $14,052 against an opponent's $3,223 when it runs. It qualifies in **1 of 16** local seeds, blocked in 15 by its "3+ tomato shops open" town-draw gate; liquidity never binds ($28k–46k against a $12k floor). Also proves the gate that made `expand_guard`'s land arm lose: buying SE early *disqualifies* the program. |
| `v219_gate_relax.py` | is that gate too strict, or correctly calibrated? | **measured NO-GO — the gate is right.** Lowering it to 1 tomato shop fires the program in 7 of 16 seeds and goes **1-6 head-to-head in exactly those seeds** (median −$3,762 and p10 −$11,209 at one shop, with tomato holding $62–71 there against $82 where the original gate passes). Rebinds the router's own eligibility function rather than patching source, and refuses to run if either gate line it stands in for has moved. |
| `plan_probe.py` | which of the package's 13 recorded tapes does the router actually pick? | **plan 0 in 14 of 16 seeds**; the selector only leaves it when YARN_STORE is one of the first two shops. Reads `SHOP_PLANS` out of the router source so it cannot drift from the package. Run it before any tape experiment: a selector that returns one tape almost always means a tape comparison is measuring draws the live game would never select. |
| `force_plan.py` | is that selector well-calibrated? | **yes — measured, in both directions.** Pinning plan 0 is byte-identical where the selector already picks it and costs a median $7,292 (p10 $14,585) where it does not, so its deviations earn their keep. Pinning a yarn tape everywhere loses 1-14 and 3-12. And forcing a yarn tape in towns whose YARN_STORE arrives *after* day 6 loses $6–7k — the tapes are calibrated to yarn arriving early, so the selector reading only `shops[:2]` is correct, not short-sighted. |
| `v219_trace.py` | did the program fire, and if not, at which step did it stop? | reads the package's own `_V219_REPORT` counters and per-seat state by loading the agent as a callable, so "did not fire" is separated from "did not fire *because*". Built after a board-level check reported a silent no-op that turned out to be a module-resolution bug, not a result. |
| `sheep_guard.py` | adds a fourth quadrant, six pastures, six sheep and the crew to run them | **measured NO-GO** — 0-8-8 over 16 seeds with its YARN_STORE gate on (exactly $0 in the 8 seeds where the gate correctly declined, which is also the proof the guard is inert when it should be; −$11,426 to −$18,532 median when it fires, and it loses *more* the richer the yarn draw). The wool pot is limited by town consumption, not our capacity. Kept as the reference pattern for a guard that commands unit actions, and for the two mechanisms it cost us to find. |
| `force_route.py` | forces `agent_v48`'s route router to a fixed choice instead of reading the shop draw | used to check whether the router's own decision rule is well-calibrated (it was — see `docs/plans/step13-the-floor-is-the-game.md`, P5) |
| `headroom_guard.py` | wraps a base agent with a sell-side inventory cap | **measured NO-GO** — withholding sales is unilateral disarmament in a shared market. Kept as the reference pattern for "wrap an agent additively," not as something to re-ship. See `docs/analyzes/p2-p3-the-draw-sets-the-bank-not-the-margin-2026-09-07.md`. |
| `opening_guard.py` | appends early-game market orders (extra feed, extra cows, earlier sells) without touching the recorded route | **measured NO-GO** — the route commits its entire opening budget in the first few hours, so nothing appended can ever afford the change; one arm (a same-species substitution) shrunk the herd instead. See `docs/analyzes/p6-the-package-is-the-ceiling-2026-09-07.md` §P4. |

`build_from_notebook.py` is the one most likely to get reused as-is; the two `*_guard.py` files
are kept for their pattern and their documented negative result, not as levers to try again
without new evidence.

---

## Traps this toolkit has already paid for

* **`teams.csv` names the rating column `ladder_score`** — not `score`, not `rating`. The wrong
  key returns a silent zero and every downstream band comes back empty; caught only because a
  top-100 cutoff printed as `0`.
* **`agents.csv` keys the seat as `agent_index`; `stream_hashes.csv` keys it as `seat`.** They
  align, but the join has to bridge the names.
* **Seat resolution must use `info.TeamNames`, not an assumed seat index.** Defaulting to seat 0
  once produced a profile of each top team's *opponent*, not the team itself.
* **`steps[t]["observation"]` is the state AFTER `steps[t]["action"]`.** Pairing a turn's SELL
  orders with that turn's posted price reads the price the sale had already crashed. Settled both
  ways: under this reading every empty-market-queue step shows exactly zero money change (0
  violations in 757/726/1065 steps); under the other, 16–40% of them "change money", which the
  engine cannot do. It is where `floor_autopsy.py`'s "wool realizes $2/unit" came from.
* **A guard that patches the opponent's module instead of its own fails silently, and it reads
  exactly like "no effect".** Both seats load a copy of the package and each builds its own
  router instance, so resolving the target by scanning `sys.modules` for the first module
  defining a symbol can patch the wrong one. `v219_gate_relax.py` resolves it through
  `_candidate.__module__` instead. Symptom that caught it: the same build fired when loaded as a
  callable and did nothing when loaded by file path.
* **Day indexing:** a value overwritten every turn and read at `d*24 - 1` is the *previous* day's
  close, not day `d`'s. A one-day offset here manufactured a ~$13k artefact that vanished once
  corrected to `d*24 + 23`.
* **The corpus is a public sample, not the full ladder.** Our own submissions have single-digit
  sampled episodes each; anything computed about *us* specifically is directional, not
  conclusive, even when the field-wide number (n ≈ 170k) is solid.
* **A `pass` or `random` opponent overstates the bench median by ~1.8×** — see `bench/` above.
* **Fingerprint clustering does not establish agent identity** — see the callout under `corpus/`
  above.

## Where the findings live

The scripts here are instruments; the findings they produced are written up in
`docs/analyzes/` and the standing plan is `docs/plans/step13-the-floor-is-the-game.md`. If a
script's stated "key finding" above looks stale, the analysis document it belongs to is the
place to check what's since been re-measured.

---

## `synth/` — building a route instead of adopting one

Every lever inside the adopted package has now been measured (see the `candidates/` table:
land, crew, sheep, the SE gate, the tape selector, the endgame). One returned a GO worth a
median $1,350 and the rest were NO-GO, which puts the package at its ceiling — roughly 675
rating points below the top ten. Closing that needs a different route, and rule 10 names the
only sound way to get one: **rebuild it end to end**, rather than editing terms of a recorded
tape.

| script | does | notes |
|---|---|---|
| `fast_eval.py` | scores a tape-vs-tape episode by driving `interpreter()` directly | **46.6x faster than `env.run`** (0.17 s an episode against 7.88 s) and verified to reproduce it to the dollar on both a mirror and an asymmetric matchup. A recorded tape is open-loop, so scoring one needs no observation and no agent — only the action list. |

**Two traps this file has already paid for, both of them "it ran, but it didn't".**

* `interpreter()` reads `obs.step` and never writes it — the framework does, in
  `__loop_through_interpreter`. Drive the engine yourself without advancing the counter and it
  reprocesses turn 0 forever, the reward (assigned only at `step >= episodeSteps - 2`) never
  fires, and every episode scores $0.
* `__file__` is not always defined for an agent loaded by kaggle_environments. The control
  agent raised at step 1, both seats scored $0 — **and the first `verify()` printed "match"**,
  because two arms that both did nothing agree perfectly. `verify()` now checks an absolute
  plausibility floor first and only then compares the arms. Agreement between two dead arms is
  not evidence, and a fast path that is fast because it skipped the work looks like a speedup.
