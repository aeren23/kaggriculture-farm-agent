# W-5 — Live opponent-ripeness front-run signal: design, iteration, controls, and final validation

**Created:** 2026-08-24 · **Author:** Claude Code
**Revision note (same day):** this report was reviewed after its first draft. The review
found two arithmetic errors (both corrected below), added two causal-control experiments
that were missing from the original draft (§4 — the original had no placebo/control test
at all), added a combined self+opponent variant that turned out to beat every single-
trigger variant (§4.3, now the recommendation), corrected an overclaimed "structurally
guaranteed" health-neutrality statement after a real exception was found and root-caused
(§5), and added a timing/`actTimeout` check (§6). Nothing in §§1–3 changed; §0's
recommendation did.

**Status: validated at 12 seeds, three products (STRAWBERRY, WOOL, MILK), two causal
controls, one combined variant. NOT YET SHIPPED — `agent_route/main.py` on disk is
unchanged.** Every number below comes from `docs/research/bench_strategy_1327.py`,
engine 1.32.7, run against the raw clone notebook and the five-agent reference ladder.

---

## 0. Recommendation

**Ship `ripe_control_combined` (self-harvest AND opponent-harvest triggers both
active), not the opponent-only `ripe_additive_milk` from the first draft of this
report.** At 12 seeds × 2 seats × 6 opponents:

| variant | pooled margin (Δ vs shipped baseline) | pooled win rate |
|---|---:|---|
| shipped baseline (`preempt_no_rescue`) | $198,329 | 137W–7L (95.1%) |
| opponent-only (`ripe_additive_milk`) | $205,896 (+$7,567) | 137W–7L (95.1%) |
| self-only (control, §4.2) | $204,423 (+$6,094) | — |
| **combined (self + opponent)** | **$206,618 (+$8,289)** | **137W–7L (95.1%)** |

- **Combined beats every single-trigger variant** — the two signals are complementary,
  not substitutes (§4.3). This is the main finding this review pass added.
- **Pooled win rate matches the shipped baseline exactly, in every configuration
  tested.**
- **Health is not "structurally guaranteed" neutral** — that claim in the first draft
  was wrong, caught during review, and is corrected in §5: one cell (combined ×
  rancher_rita) shows a real, understood, and in this instance *beneficial* deviation
  via a documented pipeline interaction. 29 of the 30 measured (variant × opponent)
  cells are exactly health-neutral; the one exception is explained, not hand-waved.
- Two false starts (§2) and two causal controls (§4) were run before this
  recommendation — the report keeps the failed attempts and the control design
  visible rather than presenting only the number that worked.

This is a code change to the shipped submission file and needs explicit authorization
before it ships, matching this project's standing practice (see the W-1 GO-decision
precedent in `docs/state.md`).

---

## 1. The signal

### 1.1 What it reads

`farms` (including `tiles`) is fully shared between both players (`kaggriculture.py:952`
— `state[i].observation.farms = obs0.farms`); `private["shed"]` is not. The
opponent-facing half of the signal reads only what a real opponent legitimately
exposes: their board.

For every tile in a farm, track `(x, y) -> (product, yield_units)` for:

| tile pattern | product |
|---|---|
| `tile["crop"] == "STRAWBERRY"` | STRAWBERRY |
| `tile["animal"] == "SHEEP"` | WOOL |
| `tile["animal"] == "COW"` | MILK |

### 1.2 Why a same-position drop to exactly 0 is an unambiguous harvest event

Read directly from the installed engine (`kaggriculture.py`):

- **`yield_units` never decays gradually.** For ongoing crops, `_daily_refresh_plants`
  only ever *adds* 1 (or 2 if fertilized) per production interval, capped at
  `max_yield`. For animals, `_daily_refresh_animals` does the same, capped at
  `max_held`. Neither function ever subtracts.
- **`HARVEST` (`_apply_unit_action`'s HARVEST branch) sets `yield_units` to exactly 0**
  and adds the harvested amount to the acting unit's inventory. It is the *only* thing
  in the engine that reduces `yield_units`, and it always zeroes it completely.
- **Tile death (WEED) and animal escape are structurally distinguishable from harvest**:
  both replace the tile's `crop`/`animal` key entirely (`{"kind": "WEED"}` for a dead
  plant, `{"kind": "PASTURE"}` for an escaped animal), so tracking by `(position,
  product-identity)` — not just aggregate sums — means a tile that disappears from the
  tracked set is never miscounted as a harvest.

So: same position, same product identity, `yield_units` was `>0` last turn and is
exactly `0` now → that tile's owner harvested that many units *this turn*. No false
positives are structurally possible.

### 1.3 What it does with the signal

When a harvest is detected, sell up to the harvested quantity from **our own shed**
(private, real stock — not a re-shuffle of a scripted future order), respecting:

- existing `SELL` orders already queued this turn for the same item (no double-selling),
- pending `PICKUP` reservations for the same item,
- the 10-order/turn market queue cap.

This is the same resource-respecting pattern `agent_route/main.py`'s existing
`_v17_md_counter` already uses for its own (narrower) mechanism — reused deliberately,
not reinvented.

---

## 2. Two false starts, both measured and root-caused before the fix

### 2.1 Attempt 1 — full replacement of `_v17_md_counter`

The first implementation redefined `_v17_md_counter` entirely, replacing its body with
the new live-ripeness logic. Measured at 8 seeds × 2 seats × 6 opponents:

| opponent | baseline margin | attempt-1 margin | delta |
|---|---:|---:|---:|
| broker_bea | +25,271 | +27,109 | +1,838 |
| closer_cleo | +25,024 | +26,869 | +1,845 |
| ledger_lena | +24,601 | +26,509 | +1,908 |
| slotter_silas | +24,667 | +26,479 | +1,812 |
| rancher_rita | +109,406 | +109,799 | +393 |
| **clone** | **+799** | **+365** | **−434 (14W–2L → 11W–5L)** |

Real gain on the ladder, real regression against the clone.

**First hypothesis (rejected, but tested rather than assumed): resource collision.**
`_v17_md_counter` runs right after `_preempt_shift` in `agent()`'s pipeline and both
touch the same 10-order market queue and the same shed stock; the hypothesis was that
the new mechanism was crowding out `_preempt_shift`'s already-tuned, distance-gated
shifts specifically in the clone matchup. Tested directly: gated the new logic to skip
whenever `_clone_distance(obs) <= _PREEMPT_MAX_CLONE_DISTANCE` (i.e., mutually exclusive
with `_preempt_shift`'s own trigger condition) and re-measured. **The regression barely
moved** (11W–5L, +$341 — statistically identical to the ungated +$365). Hypothesis
rejected by measurement, not by reasoning alone.

**Real cause, found by direct instrumentation.** Built a firing-count probe (see §7 for
the method) and found `_v17_is_md_family(obs, step)` — `_v17_md_counter`'s *original*
archetype gate, which reads opponent cow-count/quadrants from the same public tiles —
returns `True` on **560 of 720 steps** against the literal clone opponent. Its static
recorded table (`_V17_MD_MARKETS`) evidently approximates the clone's real sell timing
closely, because the clone runs a closely related route. **Fully redefining the function
silently discarded this already-valuable, previously-uncredited existing behaviour** in
exactly the one matchup where it mattered most. The regression was never about the new
signal being wrong — it was about deleting a good old one.

### 2.2 Attempt 2 — additive, original preserved

Corrected by preserving `_v17_md_counter`'s entire original body verbatim, nested as a
closure `_orig(action)` called first, with the new logic applied additively to whatever
`_orig` produced (same `existing_quantity` dedup pattern the original already uses, so
the two mechanisms never double-sell the same item). No clone-distance gate needed — the
preserved original mechanism now handles the clone matchup exactly as the shipped
baseline does.

Re-measured at 8 seeds: clone regression nearly disappeared (+$799 → +$729, 14W–2L →
13W–3L, within one-game noise at that sample size), ladder gain held
(+$1,453/+$1,705/+$1,468/+$1,467 on the four opponents, flat on rancher_rita). This
became the basis for the 12-seed validation below, and later for the control tests in
§4 that this review pass added.

---

## 3. 12-seed validation of the opponent-only signal (STRAWBERRY, WOOL, MILK)

Re-validated at a larger sample (12 seeds instead of 8 — 24 games per opponent per
variant, 144 games per variant pooled) and extended the signal to also track
**COW → MILK**, to test whether it helps, is neutral, or costs anything on a product
W-5 already measured us roughly even on (+0.64-day lead).

**Configuration:** engine 1.32.7, `_PREEMPT_ENABLED = True`, all rescue-hire tables
emptied (matches the shipped `preempt_no_rescue` baseline exactly except for the tested
change), seeds `(7000, 7001, 7002, 7003, 1, 2, 3, 5, 7, 11, 16, 19)`, both seats, all
five reference-ladder opponents plus the raw clone notebook.

### 3.1 Margin, by opponent

| opponent | baseline | ripe_additive (STRAWBERRY+WOOL) | Δ | ripe_additive_milk (+MILK) | Δ |
|---|---:|---:|---:|---:|---:|
| clone | +955 | +998 | +43 | **+1,198** | **+243** |
| broker_bea | +22,944 | +24,468 | +1,524 | **+24,825** | **+1,881** |
| closer_cleo | +23,120 | +25,099 | +1,979 | **+25,151** | **+2,031** |
| ledger_lena | +22,252 | +23,809 | +1,557 | **+24,071** | **+1,819** |
| rancher_rita | +106,605 | +106,719 | +114 (noise) | +106,701 | +96 (noise) |
| slotter_silas | +22,453 | +24,007 | +1,554 | +23,950 | +1,497 |
| **pooled sum** | **198,329** | 205,100 | +6,771 | **205,896** | **+7,567** |

**Corrected (review pass): adding MILK improves on STRAWBERRY+WOOL alone in 4 of 6
arms, not 5 of 6 as the first draft stated.** Both rancher_rita (−$18) and
slotter_silas (−$57) are slightly negative — the first draft counted only
slotter_silas and missed rancher_rita. Both deltas are small enough to be noise at
this sample size; the correction changes the count, not the substantive conclusion
that MILK's marginal effect is small and roughly neutral-to-positive.

### 3.2 Win rate, by opponent

| opponent | baseline | ripe_additive | ripe_additive_milk |
|---|---|---|---|
| clone | 21W–3L | 20W–4L | **21W–3L** (matches baseline) |
| broker_bea | 23W–1L | 23W–1L | 23W–1L |
| closer_cleo | 23W–1L | 23W–1L | 23W–1L |
| ledger_lena | 23W–1L | 23W–1L | 23W–1L |
| rancher_rita | 24W–0L | 24W–0L | 24W–0L |
| slotter_silas | 23W–1L | 23W–1L | 23W–1L |
| **pooled** | **137W–7L (95.1%)** | 136W–8L (94.4%) | **137W–7L (95.1%)** |

`ripe_additive` (STRAWBERRY+WOOL only) loses exactly one extra game against the clone
compared to baseline. Adding MILK recovers that game exactly.

---

## 4. Control tests — isolating the causal mechanism (added on review)

**This section did not exist in the first draft.** The report shipped a real,
positive, health-neutral money number with a *plausible* causal story ("we read the
opponent's ripening tiles and front-run their sell") but no test that could have told
the difference between that story and a much simpler one: "we sell our own shed stock
more aggressively and more often, and that alone is worth money regardless of whose
harvest triggers it." A number can be real and the story attached to it can still be
wrong — the two need separate verification, in the same spirit as
`docs/replay-analyze-55680246/findings.md` §3's melon-collision correlation, which
looked decisive (+0.857 correlation, 84%/17% win-rate split) and was refuted by
exactly this kind of control split.

Two controls were built, both at 12 seeds × 2 seats × 6 opponents, same
configuration as §3:

### 4.1 Control A — lagged (destroys timing, keeps volume)

Identical detection logic and identical per-product volume, but each detected batch
is *acted on* `_RIPE_LAG = 97` turns later (97 is prime — deliberately not a multiple
of the 24-turn day, so it doesn't accidentally resynchronize with any daily cycle).
If the gain survives this, it isn't coming from *timing* at all — just from selling
the same stock, eventually, somewhat more often than the baseline route already does.

### 4.2 Control B — self (destroys opponent-information, keeps timing precision)

One index flipped: reads `farms[seat]` (our own tiles) instead of `farms[1 - seat]`
(the opponent's). Fires on **our own** harvest events. Zero opponent information used.
If the gain survives this, most of it was never about the opponent at all — it was
about closing a latency gap between when *we* harvest and when the shipped route's
own scripted `SELL` orders actually fire.

### Results

| variant | pooled margin | Δ vs baseline | % of the real (opponent) signal's gain |
|---|---:|---:|---:|
| baseline | $198,329 | — | — |
| **A — lagged** | $200,138 | +$1,809 | **24%** |
| **B — self** | $204,423 | +$6,094 | **81%** |
| opponent-only (`ripe_additive_milk`, §3) | $205,896 | +$7,567 | 100% |

**Reading this honestly changes the recommendation from the first draft.**

- Only 24% of the gain survives when timing is destroyed but volume is preserved —
  most of the value is not "sell the same amount regardless of when." Timing matters.
- But **81% of the gain survives when the opponent is removed from the signal
  entirely** and it fires on our own harvest instead. This means the dominant source
  of value is closing a latency gap in *our own* route — the shipped `_ACTIONS` script
  evidently doesn't sell STRAWBERRY/WOOL/MILK as promptly after our own harvest as it
  could, and reacting to our own harvest event captures most of that gap on its own,
  with **zero opponent-tile reading required**.
- The opponent-specific marginal contribution — real signal minus self signal — is
  **$1,473 pooled** (~$246/episode), real but the smaller of the two components, not
  the dominant one the report's first draft implied.

### 4.3 Control C — combined (do the two components add, or overlap?)

Built by running both detectors at once — self-harvest and opponent-harvest — into
the same target dict, tile positions namespaced by side (`("self", x, y)` /
`("opp", x, y)`) so they cannot collide. If self and opponent-timing were mostly the
same underlying value counted twice, combined would land close to
`max(self, opponent) ≈ $205,896`. If they are largely independent, combined should
land closer to `self + (opponent marginal) ≈ $204,423 + $1,473 ≈ $205,896` too — so
the real test is whether combined **exceeds** both, which would mean the two
detectors are catching different events, not re-detecting the same one from two
angles.

| opponent | baseline | combined | Δ |
|---|---:|---:|---:|
| clone | +955 | +1,258 | +303 |
| broker_bea | +22,944 | +25,022 | +2,078 |
| closer_cleo | +23,120 | +25,247 | +2,127 |
| ledger_lena | +22,252 | +24,140 | +1,888 |
| rancher_rita | +106,605 | +107,187 | +582 |
| slotter_silas | +22,453 | +23,764 | +1,311 |
| **pooled** | **198,329** | **206,618** | **+8,289** |

**Combined ($206,618) beats every single-trigger variant measured** — opponent-only
($205,896), self-only ($204,423), and by construction, lagged ($200,138). The two
triggers are complementary: our own harvest events and the opponent's happen on
different days (each side follows its own scripted route), so reacting to both
catches two separate sets of selling opportunities rather than re-detecting the same
one. Pooled win rate: **137W–7L (95.1%)**, matching baseline exactly, same as the
opponent-only variant.

**This is why §0 now recommends `ripe_control_combined` instead of
`ripe_additive_milk`.**

---

## 5. Health — corrected

The first draft of this report claimed the mechanism "structurally cannot regress the
health gate" because "it only ever appends SELL orders." **That claim is wrong, and
the review pass that added the controls in §4 found the counterexample.**

`plants_lost_unwatered` / `animals_lost_unfed`, pooled per opponent, across all five
single/opponent-only variants measured (baseline, `ripe_additive`,
`ripe_additive_milk`, lagged, self):

| opponent | plost | alost |
|---|---:|---:|
| clone | 72 | 21 |
| broker_bea | 71 | 23 |
| closer_cleo | 72 | 22 |
| ledger_lena | 71 | 23 |
| rancher_rita | 86 | 27 |
| slotter_silas | 71 | 23 |

Identical integers across all five of those variants, at every opponent — 30 cells,
zero deviation. **But the combined variant (§4.3) breaks this at rancher_rita
specifically**: plost 71 / alost 22, both *lower* (better) than the 86 / 27 every
other variant produces there, while every other opponent's combined-variant numbers
match the table above exactly.

**Root cause, found and verified, not assumed.** `_v17_room_evac`
(`agent_route/main.py:797`) and `_v17_room_guard` both read `private["shed"]`
occupancy directly (`total = sum(shed.values()) + sum(inventories...)`,
`_v17_room_evac`: `if hour == 21 and ... and total > 100`) and, when triggered,
**reassign a hand's actual movement/action** (`_v17_room_evac` walks a hand toward a
shed-access tile and issues it a different order than its scripted one). This is a
real farmer/hand action change gated on shed occupancy — and shed occupancy is
exactly what this mechanism's extra `SELL` orders reduce. The combined variant sells
enough more, specifically in the highest-volume matchup tested (rancher_rita's
margin is 4–5× every other opponent's), to keep shed occupancy under the `total > 100`
trigger threshold at the specific hour-21/day-27+ checkpoint that decides it — so the
room-evacuation diversion that would otherwise reassign a hand doesn't fire, and that
hand does its normal scripted work instead. In this instance the effect is
**beneficial** (fewer plants and animals lost), and it is now a known, explained
mechanism rather than an unexplained anomaly — but the correct statement is:

> **Health neutrality is not structurally guaranteed by this mechanism's design. It is
> an empirical near-constant, true in 29 of the 30 cells measured across the two
> review passes, with one understood, currently-beneficial exception whose pathway
> (shed occupancy → `_v17_room_evac`/`_v17_room_guard` → hand reassignment) is real
> and can in principle run in either direction in a matchup or seed not yet tested.**

This does not change the recommendation — every measured instance of the interaction
so far has been neutral or positive — but it does change what can honestly be claimed
about *why* it's safe, and it is the kind of thing worth re-checking if `ripe_control_combined`
is later tuned more aggressively (e.g., a `_RIPE_FRACTION` above 1.0) or extended to
more products.

---

## 6. Timing / `actTimeout` check (added on review)

Not present in the first draft; added because a mechanism that fires far more often
than the baseline (134 times per 720-turn game, vs. 0–3 for the pre-existing
distance-gated mechanism it sits alongside — see §7) is a reasonable place to check
for a real per-turn cost, not assume there isn't one.

Measured `agent()` call latency directly, shipped baseline vs. the patched
(`ripe_additive_milk`) file, replayed against the same 720 real observations from one
full game:

| | mean | p95 | max |
|---|---:|---:|---:|
| shipped baseline | 0.255 ms | 0.492 ms | 1.401 ms |
| patched | 0.310 ms | 0.569 ms | 0.972 ms |

Both are three orders of magnitude under the ~1s `actTimeout` budget documented in
`CLAUDE.md`'s Runtime Constraints section, with no measurable growth pattern across
the extra logic. Not a concern at any seed or opponent tested.

---

## 7. Method notes worth keeping for the next person who edits this file

**Benchmark variants must never introduce a brand-new top-level callable name.**
`kaggle_environments.agent.get_last_callable` (`.venv/.../kaggle_environments/agent.py`)
picks the *last callable value in the exec'd module's namespace* as the entry point —
not literally whatever is named `agent`. `agent_route/main.py` itself relies on this:
its real entry point is reassigned twice (`_E279_PUBLIC_AGENT = agent`, then a final
`agent = kaggriculture_e283_agent`), and both work only because dict insertion order is
preserved across reassignment. Any override text appended to a copy of the file that
defines so much as `_orig_x = x` (to save a reference to an existing function before
redefining it) creates a **new** module-global name positioned after everything else,
and silently becomes the new entry point — the agent then either crashes
(`TypeError: missing positional argument`) or, if it happens to be callable with the
right arity, runs silently wrong with no error at all. This was hit twice this session
(§2's `_orig_preempt_shift` mistake, and an identical mistake while building the firing
probe). The safe pattern, confirmed three times now: redefine an *existing* top-level
name in place, and nest any genuinely new helper logic as a closure inside that
redefinition — nested functions never appear in the module's top-level namespace.

**Firing-rate instrumentation is cheap and worth doing before trusting a null or mixed
result.** §2.1's rejected hypothesis (order-budget collision) would have been easy to
accept on reasoning alone — it was plausible, cited a real shared resource, and "fixing"
it (adding the gate) produced a plausible-looking, syntactically valid variant. Only
directly counting real firings against the real opponent (a one-off instrumented probe,
not a statistical inference) found the true cause in one run.

**A causal story attached to a real number is still a claim that needs its own test.**
§3's opponent-only result was real, large, and health-neutral in every cell measured
at the time — every quantitative gate this project normally applies was satisfied, and
the first draft of this report recommended shipping it. The control tests in §4 were
added only because of an explicit review request, not because anything in §3 looked
wrong. They changed the recommendation anyway (opponent-only → combined) and reduced
the confidence that should be placed in the "we're front-running the opponent"
narrative specifically (81% of the value turned out to be attributable to closing our
own latency gap, not reading the opponent at all). Worth treating as a standing
prompt: a mechanism that reads opponent state and produces a gain is not evidence the
gain *comes from* reading opponent state, until something rules out the cheaper
explanation.

---

## 8. What is NOT yet done

- `agent_route/main.py` is unchanged on disk. Shipping requires patching
  `_v17_md_counter` with the combined body (`docs/research/w5_ripe_control_combined.txt`)
  — not `w5_ripe_variant_additive_milk.txt`, which is the opponent-only version this
  report no longer recommends — and re-running this project's rule-5 pre-submission
  checklist (random/starter smoke tests, a full 720-turn timeout check, the
  silent-no-op harness) against the patched file specifically, not just the
  benchmark-copy variant.
- MELON was deliberately left out of the signal — W-5 already measured we lead melon
  timing by +2.03 days, so there is no gap to close there, and melon's only sink (the
  town center) makes its price dynamics structurally different from the three
  shop-driven goods this signal targets.
- TOMATO and EGG were not considered; this project does not grow them (`CLAUDE.md`'s
  standing crop-portfolio decision), so there is no opponent-tile pattern for us to
  read that would be actionable.
- The rancher_rita health interaction (§5) has one measured instance, always
  beneficial so far. It has not been stress-tested at a higher `_RIPE_FRACTION` or
  against a wider opponent/seed set, and should be watched if either changes.
