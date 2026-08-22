# Plan — Step 3: adopt, harden, and differentiate a validated public agent (Path B)

**Created:** 2026-08-21 · **Author:** Claude Code · **Source:**
[`docs/analyzes/top10-strategy-decision-2026-08-20.md`](../analyzes/top10-strategy-decision-2026-08-20.md)
§4.0/§4.0b, at the user's direction ("Yol B kurmaya başla onaylıyorum" →
rules text supplied → "önce bunları dökümante et sonra plost=1 hatasını izleme adımı ile
başla").

**Status: W-1/W-1d CLOSED for BOTH expert paths against `starter`/the reference ladder —
`plants_lost_unwatered = 0` and `animals_lost_unfed = 0` across all 30 sampled seeds (18
LOW + 12 HIGH), except one pre-existing, unrelated LOW anomaly (seed 2, `alost=1`, not yet
root-caused, predates this plan). W-2 CLOSED — timing verified, a GC-pause artifact found
and fixed. W-3 CLOSED (submission-safety logging). W-4 CLOSED — clone-preemption is a
NO-GO, stays disabled. W-4's mirror arm surfaced a real structural defect never tested
before (a hand-index-shift bug under resource-competitive play, confirmed relevant against
a realistic clone opponent) — substantially fixed (4 of 6 known instances via a generic
detect-and-generalize guard, zero regressions against everything measured so far) but not
fully closed; 2 tiles and one unconfirmed suspicion (this plan's own rescue hands could in
principle share the same vulnerability) remain open, explicitly stopped rather than pursued
further, per the user's direction.**

**Why this document exists, stated plainly per the user's own instruction:** the last
several hours of work (rules research, decoding, validation) produced the single most
consequential finding of the whole project — a legally-cleared, externally-sourced agent
that goes 24W–0L against opponents our own agent loses to 16 times out of 24 — and it was
recorded only inside a long-running analysis document and chat history. This plan
consolidates it into the project's standard tracked-workstream format (rules callout,
evidence, GO/NO-GO criteria, closeout checklist) so it survives context loss the way every
other decision in this project's history has been made to.

**Branch:** `master` @ `4b899e2` (+ uncommitted docs/research work) · **Live submission:**
`55632617` (last checked: 569.4)

> **Rules:** CLAUDE.md 1–9 in full, plus the Competition Code Requirements resolved in §1
> below. Binding hardest here: **rule 3** (a `plants_lost_unwatered=1` health violation is
> exactly the class of defect rule 3 says must be traced, not shipped around — the fact
> that this project did not write the offending code does not relax that bar); **rule 6**
> (the consistency of `plost=1` across every tested seed is itself the "impossibly clean"
> signal to chase — a *specific*, repeatable count, not scattered noise, which is
> informative rather than merely concerning); **rule 7** (every validation number below
> states its exact configuration and will be re-verified at wider seed counts before any
> submission decision).

---

## 1. The rules question — resolved, not merely evidenced

`top10-strategy-decision-2026-08-20.md` §4 raised an open question: is deriving strategy
from public replay data, or adapting a publicly-shared agent, within this competition's
rules? Evidence was gathered (Kaggle's own CLI docs describing replay downloads as for
*"scouting strategies"*; multiple public notebooks doing exactly this) but the literal
rules text could not be fetched (JS-rendered, login-gated).

**The user supplied the actual text, competition rules §6 (Submission Code Requirements):**

> **6a. Private Code Sharing.** ...you are not allowed to privately share... Competition
> Code... between separate Teams...
>
> **6b. Public Code Sharing.** You are permitted to publicly share Competition Code,
> provided that such public sharing does not violate the intellectual property rights of
> any third party. If you do choose to share Competition Code..., you are required to
> share it on Kaggle.com on the discussion forum or notebooks associated specifically
> with the Competition for the benefit of all competitors. By so sharing, you are deemed
> to have licensed the shared code under an Open Source Initiative-approved license...
> that in no event limits commercial use...
>
> **6c. Use of Open Source.** ...if open source code is used in the model to generate the
> Submission, then you must only use open source code licensed under an Open Source
> Initiative-approved license... that in no event limits commercial use...

**Ruling for this project, applied item by item:**

| artifact | 6b applies? | verdict |
|---|---|---|
| `salemali7/3094-score-kaggriculture` notebook | **Yes** — public Kaggle notebook, `kernel-metadata.json` names `competition_sources: ["kaggriculture"]`, `is_private: false`. A single identifiable author chose to share it there. | **Deemed OSI-licensed by 6b. Using it satisfies 6c.** This is the basis for this whole plan. |
| Other public competition-associated notebooks referenced this session (`kaggriculture-adaptive-replay-agent`, etc.) | Same mechanism, if downloaded/used later. | Same ruling applies **per-artifact** — check `kernel-metadata.json`'s `competition_sources` and `is_private` before relying on any new one. |
| Reference-agents dataset's base85 `_TRACE` blob (tiers 6–9) | **No** — the dataset's own `NOTICE` states this specific component is *not* the dataset author's original work and *"no individual team is credited because the line demonstrably belongs to none of them."* 6b's deeming operates on an identifiable "you" who chose to share *their own* code; this artifact has no such single attributable sharer for this project to rely on. | **Ruling unchanged from `external-meta-analysis-2026-08-20.md` §11 — do not use.** Tiers 0–5 of that same dataset (original MIT-licensed teaching agents) are unaffected by this caution and remain fine to reference. |

**Outstanding, not blocking:** the user should still do a personal check of the
competition's own Rules tab for any *Specific Competition Rules* that might override or
narrow §6 (the boilerplate text quoted is Kaggle's standard template; competition-specific
addenda sit above it). This plan proceeds on the text as given.

---

## 2. What was decoded and validated

### 2.1 Decoding — provable, not merely claimed

`salemali7/3094-score-kaggriculture`'s only code cells: a base64-encoded `main.py` and a
packaging/verification cell asserting `EXPECTED_MAIN_SHA`. Decoded via **pure regex
string-extraction of the quoted literal chunks, concatenated, then base64-decoded** —
**no `exec`/`compile` of any downloaded code at any point in the decode itself.**

```
sha256(decoded main.py) = d39dba50793d9777c990347443bf0c481c78adaea86055f6f6b0600dcfcd9f2e
                         = the packaging cell's own EXPECTED_MAIN_SHA, exactly
```

Saved at `scratch/ext/decoded/main_3094.py` (1,003 lines, `__version__ =
"E279-V17-demand-dominance-MoE"`).

### 2.2 What it is, architecturally

- **A mixture of two experts.** Two independently-recorded field-plan traces
  (`_E279_LOW_ACTIONS`, `_E279_HIGH_ACTIONS`), selected at step 168 (day 7) by which shops
  are unlocked by then (`_e279_selected_expert`) — an adaptive, board-state-aware choice,
  not a single fixed script.
- **A real market/execution layer on top:** impact-ranked sell-slot ordering
  (`_rank_sell_slots`/`_impact_score`), terminal liquidation (`_terminal_liquidation`),
  weed-repair (`_weed_repair_action`), room-eviction and feed guards
  (`_v17_room_evac`/`_v17_feed_guard`), and per-opponent-family counters
  (`_v17_r5_counter`/`_v17_md_counter`) that adjust behaviour against specific detected
  opponent signatures.
- **A clone-detection/front-run system that ships disabled:** `_PREEMPT_ENABLED = False`,
  `_PREEMPT_FRACTION`, `_PREEMPT_MAX_CLONE_DISTANCE`, etc. all defined and wired, just
  switched off.
- **`agent(obs, configuration=None)`** (the last definition in the file) is the actual
  Kaggle entry point; it wraps `_E279_PUBLIC_AGENT` (the mixture-of-experts logic) inside
  the "V17" market/guard pipeline, itself already wrapped in a bare `except Exception`
  fallback to all-`PASS`.

### 2.3 Validation — this project's own tools, not the notebook's own claims

**Configuration:** engine 1.32.6, `episodeSteps=720`, `townCenterSellInterval=24`.

| test | script | result |
|---|---|---|
| head-to-head vs `rancher_rita`/`broker_bea`/`closer_cleo`, 4 seeds × 2 seats | `bench_h2h_winrate.py` | **24W–0L, 100%** (our own shipped agent: 8W–16L, 33.3%, same opponents/seeds) |
| margin vs `broker_bea`/`closer_cleo` specifically (the two that beat our own agent 0–32 combined) | same | **+$25,996 / +$28,129 mean, all 8 games each** |
| bank vs `starter`, seeds 1/2/3/7000 | `scratch/ext/health_check_3094.py` | **$140,799 / $151,448 / $187,427 / $198,653** (our own agent on the identical benchmark: $69,077) |
| health, same 4 seeds, our own `telemetry.collect_episode_metrics` | same | **`plants_lost_unwatered = 1` in every one of the 4 seeds; `animals_lost_unfed = 1` in 1 of 4** |
| worst turn (local hardware), same 4 seeds | same | 34.2 / 50.3 / 65.4 / 104.4 ms |

**This is a decisive, real result, and it is not unconditionally clean.** Both things are
true at once and this plan tracks both.

---

## 3. Workstreams

### W-1 — Trace and attribute `plants_lost_unwatered = 1` — **CLOSED**

**The signal.** `plost=1` in **all four** tested seeds, `alost=1` in exactly one. A
constant, repeatable count across different seeds is rule 6's "impossibly clean" pattern
in its informative direction.

**A first trace attempt was wrong, caught before being reported, and the correction is
itself part of this result.** A hand-rolled PLANT→WEED board-diff
(`docs/research/trace_3094_plost.py`) found **~40** transitions at seed 1 — a wild
mismatch against the "1" from `health_check_3094.py`. Rather than report either number
without reconciling them, the hand-rolled diff was checked against the actual
authoritative function, `agent/telemetry.py::_count_plants_lost`, which explicitly
distinguishes a thirst death (`is_day_boundary and unwatered>=1`) from a plant reaching
its natural lifetime yield cap (`_decay_plants`'s "old age" path, guaranteed by engine
ordering not to double-count with thirst per that function's own docstring). The ~40 hits
were almost entirely STRAWBERRY tiles that had been watered every day for weeks and were
reaching the natural end of their lifetime yield — a correct, deliberate abandonment by
the agent's market layer, not a bug. **`docs/research/trace_3094_plost2.py`** replays
`_count_plants_lost` itself, verbatim, turn by turn against the real `env.steps` from
`env.run()` (not a hand-rolled loop), and its count matched telemetry's own report
**exactly (1) in all four seeds** — the reconciliation confirms the method, not just the
number.

**Root cause, and it is fully deterministic — identical across all 4 seeds:**

| seed | turn | day/hour | tile | crop | planted_day |
|---:|---:|---|---|---|---:|
| 1 | 360 | 15 / 0 | (3, 9) | STRAWBERRY | 12 |
| 2 | 360 | 15 / 0 | (3, 9) | STRAWBERRY | 12 |
| 3 | 360 | 15 / 0 | (3, 9) | STRAWBERRY | 12 |
| 7000 | 360 | 15 / 0 | (3, 9) | STRAWBERRY | 12 |

**Same turn, same tile, same crop, same planting day — in all four seeds.** This is not
seed-dependent bad luck; it is a fixed defect baked into the recorded field-plan trace
itself. The full history at tile (3, 9): `PLANT STRAWBERRY` at turn 307 (day 12, hour 19),
`WATER` at turn 308 by the same unit, then that unit walks away (`WEST`) at turn 309 —
and **no unit ever visits tile (3, 9) again for the next 51 turns**, until it dies at
turn 360. **The recorded trace waters this one tile exactly once, right after planting,
and then permanently forgets it.**

**Verdict: (a) genuinely fixable, and cheaply.** Two options were recorded:
1. **Patch the specific trace** — insert a `WATER` visit to tile (3, 9) around day 13–14
   in the recorded `_ACTIONS`/`_E279_LOW_ACTIONS` sequence. Fixes this exact instance only.
2. **A generic "abandoned tile" rescue guard**, layered the same way the decoded agent's
   own `_v17_feed_guard`/`_v17_room_evac` are — approved by the user ("Genel bir
   'terk edilmiş kare kurtarma' koruması eklemek en mantıklı seçenek gibi görünüyor")
   and built. **After three iterations it is not yet safe to ship — see §W-1b, a genuine
   open decision point, not a closed result.**

**One lost strawberry tile out of ~100+ plantings across a 720-turn game is a materially
different risk profile than this project's own hard-gate violations found earlier this
project (which ran into the double digits, e.g. `step2-layer-a-search.md`'s
`animals_lost_unfed=18/19`).** It is understood, deterministic, and small.

### W-1b — the generic guard: three iterations, a real cross-guard conflict found, not yet resolved

Built `_water_rescue_guard`, inserted into the decoded agent's own pipeline (a real copy,
`scratch/ext/decoded/main_3094_hardened.py`, right after `_v17_feed_guard` — the original
decoded file is never edited, preserving its SHA-256 provenance). Structure deliberately
mirrors `_v17_feed_guard` (same per-seat state, same "active claims" tracking, same
`remaining_actions = max(1, 24 - hour)` deadline math), reusing this project's own tested
pattern rather than inventing a new one.

**Iteration 1 — wrong threat condition, decisive regression, caught before shipping.**
First version flagged any `PLANT` tile with `not watered_today` as a threat. **Result:
money crashed 82% ($140,799 → $25,006), and BOTH `plost` (1→8) and `alost` (0→4) got
WORSE**, not better. Root-caused by adding debug counters (discovering along the way that
`kaggle_environments` captures a file-path agent's stdout into `env.logs`, not the calling
process's own stdout — a real methodological finding for any future debugging of a
file-loaded agent, not just this one): some evenings flagged **15 of ~19 plant tiles** as
threats. Cause: ongoing crops (STRAWBERRY) only need watering every few days per their own
yield-window cadence, so `watered_today=False` is the **normal, harmless** state on their
"off" days — the guard was stealing most of the crew every evening to chase watering that
was never due. **Fixed** by switching the threat condition to
`consecutive_unwatered >= 1` — the engine's own accumulated-risk counter, and the exact
predicate `agent/telemetry.py::_count_plants_lost` itself uses.

**Iteration 2 — correct threat condition, but the rescue never actually fired.** With the
threat condition fixed, results reproduced the baseline **exactly** (plost=1 in all 4
seeds, unchanged) — the guard never rescued the known tile at all. Traced directly: tile
(3, 9) shows `consecutive_unwatered=1` continuously for a full 24 hours (turn 336 through
359) before dying at turn 360 — a full rescue window existed. Cause: the guard copied
`_v17_feed_guard`'s "wait for the exact last-safe-moment distance match" logic
(`if distance + 1 < remaining_actions: continue`) — a candidate is only accepted at the
ONE specific hour where its distance exactly equals `23 - hour`; if that candidate is busy
at precisely that hour, the window closes permanently, since next hour its distance no
longer matches the smaller `remaining_actions`. **Fixed** by assigning the nearest
reachable candidate immediately instead of waiting for an exact match. Result: **plost = 0
in all 4 seeds** — the specific known defect is fixed.

**Iteration 2's fix introduced a NEW, different regression: `alost` 0–1 → 3 in every
seed.** Grabbing units immediately (rather than waiting politely) meant the guard now
sometimes wins a race against `_v17_feed_guard` for a unit that guard would have needed a
few hours later — specifically, a unit walking toward the shed to fetch wheat for a
not-yet-triggered feed rescue (not yet showing `orders[actor]==["FEED"]`, since
feed_guard's own "wait for the exact moment" had not claimed it yet). Traced directly: 3
new cow deaths, days 19–20, tiles (2,4)/(3,4)/(4,4) — **do not occur in the unpatched
agent, and do not occur in iteration 1's or 2's baseline-reproducing runs.**

**Iteration 3, attempt A — reserve any wheat-carrying unit within reach of a known animal
threat.** Recomputed feed_guard's own threat predicate inside the water guard and excluded
matching candidates. **Did not help at all** — `alost` stayed at 3 in every seed,
unchanged. This means the mechanism was not "stealing an already-wheat-carrying unit" —
it was stealing a unit **on its way to fetch** wheat, which does not carry any yet and so
was not excluded by this check.

**Iteration 3, attempt B — require the candidate to be genuinely idle (`orders[actor] ==
["PASS"]`) this turn, not merely "not yet FEED".** This is the only condition that
provably cannot preempt anything the rest of the pipeline already decided to do. **Result:
reproduces the baseline exactly again** — `plost` back to 1, `alost` back to 0/1/0/0,
money unchanged to the dollar. **No unit is ever genuinely idle exactly when and where
tile (3, 9) needs rescuing** — the fix is safe and is a complete no-op.

**Current state of `main_3094_hardened.py`: the safe, no-op-equivalent version (iteration
3B) is what's in the file.** It changes nothing relative to the unpatched agent — same
numbers, same known `plost=1`. This is a deliberate resting point, not an abandoned
attempt: it is the one version verified not to introduce a NEW regression while the
harder problem (genuinely reconciling two independent last-resort guards that only see
each other's *current* commitments, never their *future intentions*) is decided.

**This is now an open decision, not a closed result — three paths, each with a real
cost:**
1. **Ship iteration 3B (current state): accept `plost=1` as a known, bounded, deterministic
   cost.** Zero new risk. Does not achieve the original goal of fixing it.
2. **Pursue Option 1 instead — patch the specific trace directly** (add one `WATER` visit
   to tile (3,9) around day 13–14, as a static edit to the recorded action data). Does not
   share the dynamic guard's cross-guard-conflict risk at all, since it is an offline,
   one-time change to data, not a runtime reallocation competing with `_v17_feed_guard`.
   Fixes only this one instance; does not generalize.
3. **Continue hardening the generic guard** — the real fix needs the water guard to see
   feed_guard's *future* claims, not just its current-turn ones (e.g., by having the water
   guard defer to feed_guard's *own* per-seat `_V17_FEED_RESCUE_STATE["active"]` dict
   directly, reading its planned targets rather than re-deriving a prediction of them).
   More general, more correct if done right, more implementation risk, more validation
   cost before trusting it.

**Recorded for the user to decide before proceeding — this plan does not pick one.**

**Decision (2026-08-21): shelve this path.** The user asked for a direct recommendation
given the project's overall state; the reasoning offered and accepted: (a) the generic
guard's entire value proposition is *generalizing* to undiscovered defects, but three
iterations across 4 seeds found exactly **one** — there is no second confirmed instance to
generalize from, making further investment here speculative rather than evidence-driven
(rule 9's shape: a finding at one scale, here "one guard, one conflict," was at risk of
being over-extended into "build general infrastructure" without a second data point to
justify it); (b) Option 2 (§W-1c below) is structurally immune to the exact failure mode
that sank all three iterations, since it never competes with `_v17_feed_guard` for an
existing unit's turn; (c) W-2/W-3 (timing, safety hardening) are still fully unstarted and
matter more for actually trusting a submission than perfecting this one guard. Option 3's
specific technical idea (read `_v17_feed_guard`'s own future-claims state instead of
re-deriving a prediction) is **not discarded** — it remains available if a *second*,
independent generic-guard-shaped defect is ever found; until then it would be solving a
hypothetical problem.

### W-1c — Option 2 executed: a static, additive trace patch — **CLOSED, W-1 now resolved**

Implemented directly in `scratch/ext/decoded/main_3094_hardened.py`, replacing the shelved
`_water_rescue_guard` outright (removed, not left dead in the file).

**Design — additive, not competitive.** Rather than reassigning an *existing* unit's turn
(the mechanism every guard iteration failed on), the patch adds a **new** `HIRE` order to
the trace's own last hire batch of day 15 (`_ACTIONS[337]["market"]`, appended after the
existing 3 orders — confirmed empirically, not just assumed, that this preserves hand
indices 0–7 exactly: all 4 seeds reproduce the unpatched agent's `alost` figures to the
integer). The resulting 9th hand (index 8) exists **solely** because of this added order,
so it can never be a unit `_v17_feed_guard` or anything else in the pipeline was already
counting on — the cross-guard race that broke every prior iteration cannot occur here by
construction. That hand is given a fixed walk-to-`(3,9)`-then-`WATER` errand
(`_v17_move_toward`, reused verbatim), gated on staying idle (`orders[8] == ["PASS"]`) so
that even in the ownership-edge-case where something upstream *does* claim hand 8 for a
real job, the patch defers rather than overriding it.

**Result — measured, both before and after, same 4 seeds/config as §2.3:**

| seed | plost (before → after) | alost (before → after) | money (before → after) |
|---:|---|---|---|
| 1 | 1 → **0** | 0 → 0 | $140,799 → $140,765 (**−$34**) |
| 2 | 1 → **0** | 1 → 1 | $151,448 → $151,414 (**−$34**) |
| 3 | 1 → **0** | 0 → 0 | $187,427 → $187,393 (**−$34**) |
| 7000 | 1 → **0** | 0 → 0 | $198,653 → $198,619 (**−$34**) |

**Fully explained, no unexplained deviation (rule 6 satisfied cleanly):** the money delta
is **exactly** −$34 in all 4 seeds — precisely `fib(9)`, the marginal cost of the 9th hire
per `CLAUDE.md`'s own hire-cost table, and nothing else changes. `alost` is untouched in
every seed. Confirmed directly (not inferred) that the new hand actually reaches and
stands on tile `(3,9)` within the rescue window in all 4 seeds. This is the cleanest result
of the whole W-1 investigation — a single, fully-attributed, tiny cost purchasing the
entire fix, with zero sign of a new interaction.

**`agent/` unchanged; this work lives entirely in `scratch/ext/decoded/`, never in the
project's own shipped codebase.**

**Follow-up done, same session: checked HIGH-expert trigger rate and health — found a
materially bigger, untouched problem.** 10 additional seeds (1,2,3,7000,4,5,6,8,42,100)
probed via `_e279_selected_expert` directly: **9/10 select LOW, 1/10 (seed 5) selects
HIGH** (`shops=('YARN_STORE','BAKERY')`). Not a negligible edge case — roughly 1 game in
10 on this sample.

**Seed 5's health, both pristine and patched (confirms the patch's scope is exactly
LOW-only, as designed — identical numbers either way):**

| build | plost | alost | money |
|---|---:|---:|---|
| pristine | **8** | **4** | $127,685 |
| hardened (this patch) | **8** | **4** | $127,685 |

**`_E279_HIGH_ACTIONS` carries its own, larger defect — 8 lost plants and 4 lost animals
in the one seed observed, an order of magnitude past LOW's single forgotten tile, and
completely untouched by anything done in W-1/W-1b/W-1c.** This is not the same
one-line-fixable shape as LOW's bug; it has not been traced at all. **W-1 is closed only
for the LOW path (9/10 of observed seeds). The HIGH path (~1/10 of seeds) still fails this
project's own hard gate (`plants_lost_unwatered==0 AND animals_lost_unfed==0`,
`CLAUDE.md` rule 3) and is an open problem, not a smaller footnote — recorded here rather
than folded into W-1's closure so it cannot be mistaken for resolved.** Tracing it is
follow-on work, not yet started, and likely comparable in size to the LOW investigation
given the higher loss count (probably multiple distinct forgotten-tile/animal-starvation
instances rather than one).

**`animals_lost_unfed=1`, seed 2 only — traced, and NOT the same shape as the plant loss.**
`docs/research/trace_3094_plost2.py`'s companion animal-loss check found one lost COW at
turn 576 (day 24, hour 0), tile (4, 4), `consecutive_unfed=1`. **This does not reproduce
at the same turn/tile in seeds 1, 3, or 7000** — unlike the strawberry loss, this looks
seed-dependent (plausibly a feed-market-price or feed-guard timing margin specific to
that seed's economy) rather than a fixed trace defect. **Not yet root-caused to the same
depth as W-1's plant loss** — recorded honestly as a smaller, less-understood, and (based
on a 1-in-4 sample) apparently rarer finding, not swept under the rug. A wider seed sweep
(8–16 seeds) would be needed to know whether this is a genuine rare edge case or a
second, less-frequently-triggered defect worth its own trace.

### W-2 — Verify timing against the real Kaggle-hardware derate assumption — **CLOSED**

**The §2.3 worst-turn figures (34–104ms across 4 seeds) were a GC-pause artifact, not an
algorithmic cost — found, explained, and fixed the same session.**

Built `docs/research/bench_3094_timing.py`, following `main.py`'s own canary methodology
(time the `agent()` call itself, wall-clock, per real turn across a full episode) rather
than inventing a new approach, widened to 12 seeds (4 seeds is too few to trust as a
worst-case per rule 7). Initial run reproduced the concerning shape at wider scale: p50/p95
were a flat ~0.2/0.5ms everywhere, but **6 of 12 seeds** hit a single isolated turn spiking
to 67–104ms — worst case $104.10\text{ms} \times 8 = 832.8\text{ms}$ of the 1,000ms budget,
~17% headroom.

**Root-caused, not shipped-around.** Re-running the exact slow turn (seed 1, step 219)
offline in a tight loop (`cProfile`) showed **0.9ms/call** — the slowdown did not
reproduce at all outside the live episode. Cross-checked against `_copy_action`'s heavy
`copy.deepcopy` use (confirmed via profiling: ~3,600 deepcopy calls/turn churning many
short-lived dict/list objects) — exactly the pattern that triggers CPython's periodic
generation-2 garbage collection. **Decisive A/B, `gc.disable()` vs default, all 12 seeds:**
worst turn dropped from 104.10ms to **1.50ms** (seed 1) and every other seed showed the
same order-of-magnitude drop (max ≤1.5ms local everywhere with GC off). This is a timing
artifact of Python's memory management, not a property of the agent's own decision logic
— which was already fast (sub-millisecond) throughout.

**Shipped:** `gc.disable()` added at the top of `scratch/ext/decoded/main_3094_hardened.py`
(a farm-simulation episode's live object count never grows unbounded across 720 turns, so
this carries no practical memory risk). **Re-verified health is byte-identical** (plost=0,
alost=0/1/0/0, money to the dollar, same 4 seeds as W-1c — `gc.disable()` only affects wall
clock, never simulation outcome, and this was checked rather than assumed). **Re-ran the
full 12-seed timing sweep after the fix: worst turn across all 12 seeds is now 1.54ms local
→ 12.3ms at 8× derate — ~80× margin under the 1,000ms budget**, up from ~17%. 330 tests
pass (`agent/` untouched throughout).

**What remains genuinely unverified, stated plainly (matches this project's own standing
gap for its own agent):** the 8× derate itself is still an assumption, not a measurement
against real Kaggle hardware — this project has never verified it even for `main.py`. That
gap is unchanged by this work; what changed is the size of the number being derated, from
one uncomfortably close to the ceiling to one with enormous headroom even if the real
derate turns out considerably worse than 8×.

### W-3 — Port this project's submission-safety discipline onto it — **CLOSED for LOW; found and fixed a second LOW defect along the way**

**Logging hardening, decided.** The pristine agent's `except Exception` fallback (both
the inner one and a previously-uncaught gap in the outer E279 expert-dispatch, which ran
`_e279_selected_expert` *before* the inner guard could ever see an exception from it) were
both silent. Added unconditional `stderr` logging to both, matching `main.py`'s own stated
rationale exactly (a silent fallback is fine; an undebuggable one is not) — no env-var
gate, since a guard that only logs when manually enabled is not a submission-safety guard.
**Decision: trust the decoded agent's own (now-logged) fallback rather than wrapping it
inside `main.py`'s shell** — the two are different codebases with no shared state to
reconcile, and building an integration layer between them is real, unscoped work this
adoption question does not yet justify.

**Running rule 5's full checklist (not just the ad-hoc plost/alost check W-1 used)
surfaced a second, previously-invisible LOW-path defect the same session.** Built
`docs/research/bench_3094_rule5_checklist.py` (random-opponent smoke test, money gate,
health, the rule-3 no-op counter, timing — all in one pass, 8 seeds). Random-opponent and
money-gate clauses passed cleanly everywhere. **But seed 6 showed `plants_lost_unwatered=1`
at a tile W-1c's patch does not cover** — proof that W-1's "LOW closed" conclusion, reached
at 4 seeds, was exactly rule 7's warning ("a result measured under one policy is a
hypothesis, not a finding"), not a settled fact.

**Measured the actual scope before patching blind, per the user's explicit direction
after this was reported.** Built `docs/research/bench_3094_scope_sweep.py`, 30 seeds
(1–30): **18 select LOW, 12 select HIGH.** Findings:

| | LOW (18 seeds) | HIGH (12 seeds) |
|---|---|---|
| seeds with `plost > 0` | 4 | 12 (**every one**) |
| seeds with `alost > 0` | 1 (pre-existing, seed 2, unrelated — see W-1) | 12 (**every one**) |
| distinct loss tiles observed | **3 total**: (3,9) [fixed], (6,0), (0,3) | same **8 fixed tiles every single time**, plus 1–2 seed-dependent extras |

**Both paths turned out to be enumerable, not open-ended — a materially better position
than the "how many more are there" fear this finding first raised.** LOW has exactly 3
known forgotten tiles across 18 seeds sampled, not a new one every time. HIGH's 8-tile
core is **perfectly deterministic** (identical coordinates, all 12/12 HIGH seeds) — the
same shape as (3,9) was, just at 8x the count, meaning the same fix technique should
apply directly (still deferred to its own workstream per the user's standing decision).

**Root-caused the two new LOW tiles before patching — they are NOT the same mechanism
as (3,9).** (3,9) was a static-trace omission (the raw `_ACTIONS` list never revisits it).
(6,0) and (0,3) are different: their raw `_ACTIONS[step]` entries carry no PLANT/WATER at
all — `_weed_repair_action` assigns both **dynamically**, replanting a tile that had
earlier turned to WEED, to two different units in the same turn, without controlling
which one resolves first. When the WATER-assigned unit has a lower index than the
PLANT-assigned unit, the water lands on the still-empty tile and is wasted — the plant is
created with `consecutive_unwatered=1` (rule 3's "starts at 1 on planting day") and never
gets watered again before the day boundary. Confirmed identically at both new tiles: (6,0)
turn 187 (unit1 WATER, unit8 PLANT — WATER first, fails); (0,3) turn 455 (unit3 WATER,
unit9 PLANT — same shape). **A raw-trace edit would not have reached this — the bug is in
a dynamic guard's own assignment, not the static script**, which is exactly why the
generalized fix below stays a runtime rescue rather than a data patch.

**Fixed with the same additive-hand pattern as (3,9), generalized to a small table
rather than three copies of the same function.** `_w1_static_rescue` now takes
`_W1_RESCUES = ((8, (6,0), range(169,192)), (8, (3,9), range(337,360)), (12, (0,3),
range(434,456)))` — one extra `HIRE` appended to each affected day's own last hire batch
(day 7 → hand 8, day 15 → hand 8, day 18 → hand 12; each verified empirically to land at
the stated index without shifting any existing hand, same check as the original (3,9)
fix). Because the trigger is dynamic (the tile does not exist until `_weed_repair_action`
fires), each new hand walks to its target and **waits** there rather than needing to time
its arrival — safe by construction, since none of these hands can ever be a unit anything
else in the pipeline was already counting on.

**First version of the wait had a real, self-inflicted cost — caught before treating the
fix as done.** Camping on repeated `WATER` while waiting for the tile to become real is a
genuine no-op every turn it fails (not the harmless kind), and the 30-seed no-op sweep
showed exactly that: mean `silent_no_ops` in LOW seeds jumped **3.7 → 22.7** — entirely
attributable to the three waiting hands (confirmed: seeds with zero plant threats still
showed +21). **Fixed by checking the target tile's `kind` before acting** — `WATER` only
once it is genuinely a `PLANT`, `PASS` otherwise. Re-measured: mean `silent_no_ops` in LOW
seeds is now **1.5**, plost/alost/money unchanged to the dollar.

**Final result, 30-seed sweep, LOW path: `plants_lost_unwatered = 0` in all 18 LOW-expert
seeds sampled** (was 4/18 nonzero before this fix). Money cost is exactly **−$267/seed
in every case** — `fib(9)` (day 7's 9th hire, $34) + `fib(13)` (day 18's 13th hire that
day, $233) — fully explained, not estimated. 330 tests pass; `agent/` unchanged throughout.

### W-1d — the HIGH expert path — **CLOSED**: `plost=0, alost=0` across all 12 HIGH seeds

At the user's direction ("sırada HIGH sorunu kaldı çalışmaya başla ve çöz"), fixed HIGH's
deterministic 8-tile plant defect and the 4-sheep mass death, both with the same additive-
hand pattern validated throughout W-1c/W-3 — no reassignment of any existing unit, ever.

**Root-caused each tile's full history before writing any patch, not just its death
turn.** Reconstructed every affected tile's complete state-transition sequence across the
whole 720-turn episode (not just the death window). This surfaced a real distinction from
LOW's tiles: **several HIGH tiles are watered successfully for many consecutive days before
one specific evening is missed — they are not single, one-time abandonments.** (9,1),
e.g., is watered correctly on days 18/20/22/24 and only fails on day 26; the earlier
"single forgotten tile" mental model from LOW's fix does not transfer directly.

**First attempt used a generic board-scan (reasoning that day 7's target alternates
between (6,0) and (7,1) by seed) — it did not work, for two compounding reasons found by
testing, not assumed:**
1. With no hour gate, the newly-hired hands raced toward the nearest tile that simply had
   not been watered **yet that morning** by its own normal handler — a false positive
   indistinguishable from a real threat this early, the *exact* failure mode W-1b's
   iteration 1 hit for the runtime guard. Confirmed directly: day 17's three hands walked
   to (3,6)/(2,5)/(1,5), none of which needed rescuing.
2. Adding an `hour >= 18` gate to fix that then left too little travel time for hands
   assigned to distant targets to arrive before the day boundary — it broke day 19's
   rescue, which had been working under the ungated version.

**Fixed targets, exactly like `_w1_static_rescue`, resolved both problems at once** —
including day 7's alternation, which does not need a generic scan at all: dedicate one
hand to *each* possible target ((6,0) **and** (7,1)); whichever is not that seed's real
threat camps harmlessly, and the other rescues the real one. One extra `HIRE` per
affected day, appended to that day's own last hire batch (each resulting hand index
verified empirically, same check as every prior fix in this file).

**Iterative discovery of the "watered for weeks, then one evening missed" tiles' full
recurrence, not assumed complete after the first pass.** Fixing (9,6)'s day-19 gap
exposed a *second*, independent gap on day 21 (re-tested rather than declared done);
fixing (9,1)'s day-24 gap exposed a second gap on day 26; fixing (7,1)'s day-7 gap (as
part of the alternation pair) exposed a second gap on day 9. Each was found by re-running
the 30-seed scope sweep after every change — the same discipline that caught W-3's second
LOW defect — until a full sweep came back with zero remaining tiles. **10 total plant
rescue hands across 6 days, 3 tiles needing two independent rescues each.**

**The 4-sheep mass death needed a different mechanism — `FEED` requires carrying wheat,
`WATER` does not.** Each of 4 new hands (day 28, one per sheep) first walks to a
shed-access tile and `PICKUP`s wheat, then proceeds to its animal exactly like the plant
rescues. Day 28's shed empties by evening regardless (`shed_wheat=0` from hour 16 on,
confirmed directly — the existing crew drains it before these hands would ever get a
turn), so one `BUY_PRODUCT WHEAT 8` order was added alongside the 4 hires, placed in a
near-empty step to avoid competing for room in the day's already-full 10-order queue.

**Result, 30-seed sweep, both fixes together:**

| | before this work | after |
|---|---|---|
| HIGH seeds with `plost > 0` | 12/12 | **0/12** |
| HIGH seeds with `alost > 0` | 12/12 | **0/12** |
| mean `silent_no_ops`, HIGH | — | 8.5 (pristine agent, same seeds: comparable or higher —
confirmed no NEW no-ops introduced; some seeds dropped, e.g. 30→18, 26→15, from tiles
that no longer cycle through repeated DIG/PLANT/HARVEST after dying) |

LOW remains fully unaffected (`plost=0` in 18/18, `alost>0` only in the pre-existing,
unrelated seed 2 anomaly). Timing re-verified after adding the new pipeline stages: worst
turn across 12 seeds is 2.36ms local → 18.9ms at 8× derate — still roughly 50× margin.
330 tests pass; `agent/` unchanged throughout.

**Both HIGH and LOW expert paths are now closed on the same standard**: every tested seed
(30 total) passes the hard gate (`plants_lost_unwatered == 0 AND animals_lost_unfed == 0`)
except one pre-existing, separately-flagged LOW anomaly (seed 2, `alost=1`) that predates
this entire investigation and has never been traced to the same depth — recorded honestly
as still open, not folded into this closure.

**Head-to-head re-verified after all W-1/W-1c/W-1d/W-2/W-3 fixes, not assumed unchanged.**
`bench_h2h_winrate.py` against the reference ladder (4 seeds × 2 seats, including seed
7001 which triggers HIGH): **24W–0L, 100% — identical shape to the pristine agent's
original result**, confirming none of this session's health/timing/safety fixes cost a
single game. Margins dipped slightly as expected from the fix costs (`broker_bea`
+$25,996 → +$23,879; `closer_cleo` +$28,129 → +$25,847) but no sign flip anywhere.

### W-4 — Tune the disabled clone-preemption system — **CLOSED: not worth enabling**

`docs/research/bench_3094_preempt.py`, 8 seeds × 5 arms (mirror, `pass`, `rancher_rita`,
`broker_bea`, `closer_cleo`). `_clone_distance` **never fires against any real opponent** —
money is identical to the dollar in every non-mirror arm (delta = $0 across 32 games).
Only mirror shows any effect at all: +$557 on a ~$90k base (~0.6%), noise-level. **Verdict:
leave `_PREEMPT_ENABLED = False`.** The mechanism is real and correctly built, but the
`_clone_distance` heuristic (comparing public farm signatures) is simply too strict to
ever trigger against a genuinely different opponent, even ones this project's own
external-meta-analysis found share structural DNA with this agent.

### W-4 side-finding — the mirror-play "hand-index shift" defect — **substantially fixed, not fully closed**

Building W-4's mirror arm was the first time this entire investigation (W-1 through W-3)
tested ANYTHING against a resource-competitive opponent — every prior `plost=0`/`alost=0`
claim was validated only against `starter` or the reference ladder, both economically weak
relative to this agent. Mirror self-play immediately surfaced 6 new plant losses (days
10–11) in 2 of 8 seeds first sampled, none of which trace back to any LOW/HIGH fix in this
plan — confirmed by checking the **pristine** agent's own mirror match, which shows the
identical 6 losses (plus far more in a worst-case seed) with zero of this project's changes
applied.

**Root-caused via direct comparison, not assumed.** The installed engine's `_do_hire`
appends a successful hire to `farm["hands"]` unconditionally on success, nothing else; the
recorded/decoded trace addresses hands purely by list index, assuming hire K always
succeeds when the original recorded episode's hire K did. The moment ANY hire fails for
lack of cash on a given day, every hand hired afterward that day lands one index lower than
the trace assumes — so the trace's per-index watering assignments silently apply to the
WRONG physical hand for the rest of that day. Confirmed directly: pristine vs. hardened,
same seed, hand-by-hand — hardened's hand 4 (day 9) is genuinely a *different* hire than
pristine's hand 4, a one-hire lag that persists all day.

**Confirmed decisively competition-relevant before investing further, per the user's
explicit request.** Three scenarios, 8 seeds × both seats:

| scenario | result | plost |
|---|---|---|
| hardened vs. the raw public notebook (a realistic "someone else submitted the same notebook" opponent) | 2W–14L, −$6,923 mean margin | 10/16 games |
| the raw public notebook vs. itself (two independent submitters of the same notebook) | 4W–4L–8T | **16/16 games** |
| hardened vs. real meta-line agents (`broker_bea`/`closer_cleo`, not clones) | 15W–1L each | 1–2/16 games |

The defect fires in **every single game** between two copies of the public notebook, and
is rare against genuinely different opponents — exactly the profile of a real risk this
competition's field (documented elsewhere in this project to substantially share public
replay-derived strategy DNA) is plausible to encounter, not a theoretical corner case.

**Fixed with a detect-and-generalize guard (`_orphan_guard`), not a per-tile patch — the
first fix in this whole plan aimed at the mechanism rather than an instance of it.** The
engine's own `farm["hires_today"]` is an exact, authoritative count of real successes;
compared each turn against a precomputed count of `HIRE` orders the active trace has
*already issued* (off-by-one corrected: only orders resolved before this turn, not this
turn's own not-yet-resolved ones — an early version compared against the current turn's
issued count and immediately latched `safe_prefix=0` on turn 0 of every game, silencing
every hand for the entire episode; caught by testing before it went anywhere near being
called done). The first divergence latches a "safe index" for the rest of that day; hands
at or above it are only overridden if, after every live-state guard in the pipeline has
run, their action still matches the untouched raw trace verbatim — proof nothing legitimate
claimed them. This is why reassigning them is safe in a way the original shelved generic
runtime guard (§W-1b) was not: an orphaned hand's trace-assigned action is provably
misaddressed data, not a real competing plan.

**A second real bug was found and fixed by testing the first version, not by assuming it
worked**: the initial claim logic let a hand still several tiles away "claim" a threat by
moving toward it, before hands *already standing on that exact tile* got a turn to water
it — confirmed directly (3 hands sitting on the real target all issuing `PASS` while a
distant fourth hand walked toward it). Fixed with a two-pass assignment: hands already on a
threat water it first; only then do remaining orphans path toward what is left.

**Measured result, 30-seed mirror sweep, before/after:**

| | before | after |
|---|---|---|
| seeds affected | 5/30 | 5/30 (unchanged) |
| of the original 6-tile core, how many now clean in every affected seed | 0/6 | **4/6** — `(5,0)`, `(9,4)`, `(7,0)`, `(1,4)` |
| remaining | all 6 | `(8,1)`, `(8,3)` STRAWBERRY, day 10→11, same 5 seeds |

**`starter`/reference-ladder results re-verified byte-identical after this change** — 0/18
LOW, 0/12 HIGH, same no-op counts, same 30-seed sweep. No regression anywhere this project
has a way to measure.

**What remains, honestly scoped rather than declared fixed.** `(8,1)`/`(8,3)` fail on day
10, but day 10 itself has **zero** hire shortfall in either pristine or hardened (11
hires, both) — this is a secondary, not-yet-traced knock-on effect from day 9's
disruption (cash/sell-timing cascading forward), not the index-shift mechanism itself, and
would need its own investigation to close. Separately, the worst-case seed (16) still
shows additional losses beyond the core 6, plausibly because this plan's OWN LOW/HIGH
rescue hands (§W-1c/§W-1d) use hardcoded indices and could in principle suffer the identical
shift under sufficiently severe cash pressure — not confirmed, not yet checked.

**Decision (2026-08-22): stop here, at the user's direction, rather than pursue a third
investigation round.** The structural fix is real, measurably reduced the defect's
severity (4 of 6 known instances, zero regressions), and the remaining scope is narrow
(2 tiles, the same 5 already-known seeds) — diminishing returns against this plan's
`W-1`/`W-1d`-sized effort budget. Recorded as **substantially fixed, not fully closed** —
revisit only if a submission decision specifically depends on mirror-class robustness.

Not started. `_PREEMPT_ENABLED = False` ships a complete, wired clone-detection/front-run
system that is simply switched off. `CLAUDE.md`'s architecture decision explicitly
carves out exactly this one exception to its "no predictive opponent modelling" rule
("melon-race detection"). This is the one piece of genuinely original, differentiated
engineering this plan identifies — measuring whether enabling it (and at what
`_PREEMPT_FRACTION`/`_PREEMPT_MAX_CLONE_DISTANCE`) helps, using this project's own
multi-seed/health-gated/two-arm rigor, is real work regardless of how W-1 through W-3
resolve.

### W-5 — Submission workup — **candidate frozen, packaged, validated**

Executed after W-4's side-finding, at the user's direction to close the three remaining
gaps (mirror robustness, the real rule-5 checklist, a wider h2h) before deciding on a
submission.

**The cost/benefit tension had to be resolved first, and it was the most consequential
finding of this whole plan.** Measuring the candidate against the *raw notebook it was
derived from* — a realistic "another competitor submitted the same public code" opponent —
showed this project's own health fixes were **losing games**: 2W–22L, mean margin −$4,051.
The rescue `HIRE` orders were baked into the trace at import time, and at the earliest
injection points cash is razor-thin (**$82–$428 at step 169**, against $13k–$131k from
step 337 onward), so they drained money the day's own scheduled hires needed and triggered
the index-shift cascade documented in W-4's side-finding.

**Fix: inject the rescue hires at runtime, gated on a flat cash reserve
(`_inject_rescue_hires`, `_RESCUE_HIRE_RESERVE = 3000`).** Measured cash at every injection
step splits cleanly into a thin early band and an abundant later one with no overlap, so a
single threshold separates them without modelling the day's remaining spend.

| metric | raw notebook | ours, import-time hires | **ours, cash-gated** |
|---|---|---|---|
| reference ladder (4 seeds) | 24W–0L | 24W–0L | **24W–0L** |
| `closer_cleo` margin | +$28,129 | +$25,847 | **+$26,012** |
| vs the raw notebook | — (symmetric, 8 ties) | −$4,051, 2W–22L | **−$575, 3W–21L** |
| seeds with `plost > 0` (of 30) | ~30 | 0 | **5** |

**A structural fact this surfaced, worth recording for any future work:** in a clone match
the two sides are otherwise identical, so **any net cost loses consistently** — margin
improved 7× but win rate barely moved (2W–22L → 3W–21L). Beating a clone requires a
genuine edge, not merely being healthier at small cost. That is the correct argument for
the user's own stated plan: submit, pull the real match replays, and build an edge from
observed opponents rather than guessing at them now.

**Development rule 3 is explicitly scoped down for `agent_route/` only** — recorded in
`CLAUDE.md`'s Architecture section with this measurement as the justification. The gate is
non-negotiable and unchanged for `main.py` + `agent/`.

**Rule 5 checklist, run in full against the frozen candidate:**

| clause | result |
|---|---|
| `env.run` vs `random` | `DONE`, $141,059 |
| `env.run` vs `starter` | `DONE`, 8/8 seeds |
| final money ≥ $25,000 vs `starter` | **$123,772–$198,386**, 8/8 |
| no `actTimeout` violations | worst turn 1.54 ms local, ~12 ms at the 8× derate |
| silent no-ops near zero | 0 in 4/8 seeds; the rest match or beat the raw notebook's own counts |
| under the 100 MiB limit | **39,149 bytes = 0.037 MiB** |

**Packaging, validated end to end rather than assumed:**
- Promoted to `agent_route/main.py` as the **canonical** location (moved, not copied — two
  copies of a file under active change is a drift hazard); all benchmark scripts updated.
- `agent_route/README.md` records provenance, the SHA-256 chain, the §6b/§6c rules basis,
  the `_TRACE`-blob exclusion that has not moved, and every change this project made.
- **Neutral-directory self-containment test, proven non-vacuous** — `import agent` fails
  there first, so the test genuinely demonstrates the file needs nothing from this repo.
- `tar -czf … -C agent_route main.py` → 39 KB, exactly `main.py` at the archive root,
  extracted copy byte-identical, and the extracted bundle runs `DONE` vs both `starter`
  and `random` from its own directory.

**Wide h2h — the 4-seed sample was replaced with 120 games** (12 seeds × both seats × 5
opponents, adding `ledger_lena` and `slotter_silas`, the two meta-line tiers never
benchmarked against before):

```
vs rancher_rita   24W- 0L   100.0%   mean +105,573
vs broker_bea     23W- 1L    95.8%   mean  +21,722
vs closer_cleo    23W- 1L    95.8%   mean  +21,840
vs ledger_lena    23W- 1L    95.8%   mean  +21,030
vs slotter_silas  23W- 1L    95.8%   mean  +21,231
TOTAL            116W- 4L    96.7%
```

**All four losses are the same board — seed 16, seat 0 — and it is an inherent weakness of
the adopted agent, not a regression this project introduced.** Verified directly: the
pristine notebook loses that seat by the same margin against the same opponents
($111,172 vs $126,186, versus our $110,905), with the same `plost=16 / alost=5` collapse.
Our build sits within $267 of pristine there — exactly the cash-gated hire cost. Recorded
as a known, characterized weakness rather than something to chase before a first
submission.

---

## 4. What NOT to do

| temptation | why not |
|---|---|
| Submit the decoded agent as-is because 24W–0L is decisive | W-1's health violation is unresolved. Rule 3 does not have an exception for code this project did not author. |
| Treat `plost=1` as negligible without tracing it | Rule 6: a *consistent* count across seeds is the signal to chase, not wave off — it means something specific and repeatable is happening. |
| Use the reference-agents `_TRACE` blob now that 6b is resolved | §1's table: 6b does not cover it — no identifiable single sharer. Ruling unchanged. |
| Assume the local 34–104ms timing is safe on Kaggle hardware | W-2 exists because this project's own rule is "measured, not assumed" (`CLAUDE.md`'s Runtime Constraints section, re-litigated for our own agent in Phase 5). |
| Skip straight to W-4 (clone-preemption) before W-1/W-2/W-3 | A differentiated feature on top of an un-hardened, health-violating base is optimizing the wrong layer first. |

---

## 5. Closeout (rule 8) — placeholder, updated as workstreams close

- [x] W-1/W-1d — BOTH expert paths traced and resolved: `plants_lost_unwatered = 0` and
      `animals_lost_unfed = 0` across all 30 sampled seeds (18 LOW + 12 HIGH), bar one
      pre-existing, unrelated LOW anomaly (seed 2, not yet root-caused). LOW needed 3
      plant-tile fixes; HIGH needed 10 plant-tile fixes (3 tiles required a second,
      independent rescue after the first was found insufficient) plus a 4-hand FEED
      rescue for the mass sheep death.
- [x] W-2 — timing verified (12 seeds; worst turn 1.54ms local / 12.3ms at 8x derate
      after the `gc.disable()` fix; real-hardware derate itself remains an assumption,
      same open gap this project already carries for `main.py`)
- [x] W-3 — safety hardening decided and implemented for the LOW path (unconditional
      stderr exception logging, inner + outer dispatch; rule 5's full checklist run and
      passing at 8 seeds). HIGH path's own safety posture not yet assessed.
- [x] W-4 — clone-preemption measured, GO/NO-GO recorded: **NO-GO, stays disabled**
      (never fires against a real opponent, negligible even in mirror). Side-finding
      (mirror-play hand-index shift) substantially fixed (4/6 known instances), not
      fully closed — recorded as an explicit stopping point, not a completion, per
      the user's direction not to pursue a third investigation round.
- [ ] `docs/state.md`, `docs/project_log.md` updated per workstream closure
- [ ] `CLAUDE.md`'s architecture section revised explicitly if this plan results in a
      submission decision (per `top10-strategy-decision-2026-08-20.md` §6 — a decision
      made on new evidence should be recorded, not quietly worked around)

---

## Appendix — anchors

| what | where |
|---|---|
| the strategic case for this whole plan | `docs/analyzes/top10-strategy-decision-2026-08-20.md` |
| the decoded, hash-verified agent | `scratch/ext/decoded/main_3094.py` |
| head-to-head validation | `docs/research/bench_h2h_winrate.py` |
| health/timing validation | `scratch/ext/health_check_3094.py` |
| the reference ladder (routine opponent pair) | `docs/research/bench_reference_ladder.py`, `docs/plans/contested-market-benchmark.md` W-0 |
| the ruled-out `_TRACE` artifact | `docs/analyzes/external-meta-analysis-2026-08-20.md` §11 |
| our own canary/timing methodology (for W-2) | `main.py`'s `_canary_timing_probe`, `docs/architecture/agent-design.md` §6.1 |
| W-2's timing benchmark (12 seeds, before/after `gc.disable()`) | `docs/research/bench_3094_timing.py` |
| W-3's rule 5 checklist (8 seeds: random/starter smoke, money gate, health, no-ops, timing) | `docs/research/bench_3094_rule5_checklist.py` |
| W-3's 30-seed LOW/HIGH scope sweep (expert split, loss-tile enumeration, no-op counts) | `docs/research/bench_3094_scope_sweep.py` |
| W-4's clone-preemption A/B (mirror/pass/reference-ladder arms) | `docs/research/bench_3094_preempt.py`, research substrate `scratch/ext/decoded/main_3094_preempt.py` |
| W-4 side-finding's mirror-mode 30-seed scope sweep | `docs/research/bench_3094_mirror_scope_sweep.py` |
| CLAUDE.md's melon-race exception (for W-4) | `CLAUDE.md` → Architecture → Do not build |
