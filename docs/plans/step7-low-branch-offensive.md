# Step 7 — The `low`-branch offensive

**Created:** 2026-08-24 · **Author:** Claude Code · **Status:** planned, nothing built
**Evidence base:** [`docs/analyzes/loss-post-mortem-55727292-2026-08-24.md`](../analyzes/loss-post-mortem-55727292-2026-08-24.md)
(87 live replays, engine 1.32.7)
**Deadline context:** 37 days to the 2026-09-30 Final Submission Deadline.

---

## 0. The situation in one paragraph

Submission `55727292` goes 47W–36L–3T live. **The losses are not spread out — 26 of 36
sit in one cell: our own `low` expert branch against an opponent from our own route
family (11W–26L–3T, 27.5%).** Every other cell is 73–91%. Inside that cell our behaviour
is byte-identical between our wins and our losses; the outcome is decided entirely by
which opponent we drew. We are not out-produced (per-tile yields are identical to
theirs) and we are not less healthy (we lose 1.0 plant to their 3.9 and lose anyway).
We are out-**priced** and marginally mis-allocated, and the gap opens only after day 15.

**How much is enough** — from the measured loss-deficit distribution:

| margin gain | losses flipped | resulting record |
|---|---:|---|
| **+$2,000/episode** | 13 of 36 | 60W–23L–3T = **69.8%** |
| **+$5,000/episode** | 25 of 36 | 72W–11L–3T = **83.7%** |

For calibration, the ripeness signal shipped as `55750947` measured **+$1,382/episode**
of margin locally. So the target band here is realistic, not fantastical — but it needs
two or three landed workstreams, not one.

---

## 1. Strategic thesis: fight on the sell/purchase layer, not the field plan

Three independent facts point the same way, and together they are the reason this plan
looks nothing like W-3.

**1. The gap is in realized price, not in production.** In the losing cell our total
sale revenue is $142,772 against their $145,429 — only $2,656 apart — while yield per
tile is identical (melon 6.03 units/tile for both sides; strawberry 7.49 vs 7.30). We
grow just as well as they do. Melon returns **$700/tile to us and $928/tile to them from
the same 6.03 units**, purely because we oversupply and they do not.

**2. The field plan has been attacked four times and lost four times.** W-3 tried
melon→tomato, bare deletion, wheat trace surgery, and earlier planting; every one lost,
every one to **day-9–11 crew-scheduling contention** rather than crop economics
(`docs/plans/step5-w3-melon-block-analysis.md`). A fifth field-plan attempt is the worst
expected-value use of the remaining 37 days.

**3. Sell-layer changes are the only interventions that are *cleanly measurable* here** —
see §2.2. This is a measurement property, not a preference, and it is decisive.

**Thesis: every workstream below changes what we do with goods we already grow, or what
we buy, and none of them re-authors a recorded field trace.**

---

## 2. Methodology constraints that shape every test in this plan

These were established while scoping this plan and they are load-bearing. Ignoring any
one of them produces a number that cannot be trusted.

### 2.1 The experimental unit is **(seed, opponent)**, not seed

The engine's shop-unlock draw is **board-state dependent**. `_end_of_day` builds one
`random.Random((seed * 1_000_003) ^ day)` and `_spawn_weeds` consumes a draw from it for
**every empty tile on both farms** before `unlocked_shops.append(rng.choice(...))` runs.
Different board occupancy ⇒ different number of RNG draws consumed ⇒ **different shops**.

Measured directly, same seed, different opponent:

| seed | vs `broker_bea` | vs `closer_cleo` | vs `rancher_rita` |
|---|---|---|---|
| 7000 | expert **high**, 1 yarn | expert **high**, 1 yarn | expert **low**, 0 yarn |
| 7002 | expert low, 0 yarn | expert low, 0 yarn | expert low, **3 yarn** |
| 2 | expert low, 1 yarn | expert low, 0 yarn | expert low, 2 yarn |

**Consequence:** never compare across opponents at a fixed seed, and never report a
seed-matched A/B without checking the expert branch did not move — because the branch is
worth 85% vs 45.5% win rate all by itself and would swamp any real effect.

### 2.2 Sell-only changes are confound-free; anything touching tiles is not

`_spawn_weeds` only draws for tiles that are `None`. A change that alters **which tiles
are empty** shifts the whole downstream RNG stream, changing our own shop draw and
possibly our own expert branch.

- **SELL-order changes cannot do this** — they move shed→money and never touch `tiles`.
  The RNG stream is bit-identical. This is why the shipped ripeness signal produced
  *identical* `plost`/`alost` integers in 29 of 30 measured cells.
- **`BUY_ANIMAL` + `PLACE` onto an existing pasture also cannot** — a pasture tile is
  already a dict, so its `None`-ness does not change.
- **`BUILD_PASTURE`/`PLANT` on an empty tile can and will.** Any workstream that does
  this must verify the expert branch and shop composition are unchanged at every seed
  before its numbers mean anything.

### 2.3 The local seed pool is representative on the axis that matters

| | live (86 games) | local (12 default seeds vs `broker_bea`) |
|---|---|---|
| `low` branch | 77% | 83% (10/12) |
| `high` branch | 23% | 17% (2/12) |

Close enough to trust aggregate local results. **But the sub-conditions are thin:** of
the 10 local `low` seeds, roughly 7 never see a yarn store and 3 get one late. Any
workstream targeting a sub-condition (S-2, S-3) must **first enumerate more seeds in that
condition** rather than running the default 12 and reporting a 3-seed result — rule 7's
exact failure mode.

### 2.4 The baseline is the **newly shipped** file, not `preempt_no_rescue`

Submission `55750947` (the ripeness signal) is already live and modifies
`_v17_md_counter` — the same function S-1 extends. **These are not independent branches at
the code level.** Every benchmark in this plan must use the current
`agent_route/main.py` as its baseline arm. Using `preempt_no_rescue` would double-count
the ripeness gain.

---

## 3. Workstreams

### S-1 — Add MELON to the ripeness front-run signal · **TESTED, NO-GO (2026-08-24)**

> **Result: zero measured effect. Pooled margin, per-opponent margin, bank, worst-seed
> bank, worst margin, `plost`, `alost` are identical to the exact dollar in all 6
> opponent arms, 12 seeds × 2 seats × 6 opponents (144 games).** Not "small" — literally
> `Δ = $0` in every one of the 6 cells. Root-caused before accepting the number, not
> after: `bench_strategy_1327.py`'s `s1_ripe_melon` variant (kept, marked NO-GO rather
> than deleted — see `docs/research/s1_ripe_melon_variant.txt`).
>
> **Root cause, confirmed by direct instrumentation across 7 (seed, opponent) pairs, 189
> real detected melon-harvest events: our own shed held 0 melon at the moment of
> detection in 186 of 189 (98.4%).** The mechanism correctly detects every harvest (the
> `_RIPE_EMPTY`-sentinel design works exactly as specified — traced tile-by-tile,
> confirmed against `_apply_unit_action`) and correctly computes non-trivial demand
> (`ripe_targets` values of 6–18 units seen repeatedly) — it has nothing to sell. By the
> time the check runs, the harvested melon is not yet in shed (harvest fills the acting
> unit's own *inventory*, per the engine's `_inv_add` — SELL reads shed only) and the
> scripted route's own melon liquidation reliably empties it before or as fast as this
> reactive mechanism could ever intervene, consistent with the post-mortem's own finding
> that our melon sell timing has essentially zero jitter (sd 0.01–0.02 days).
>
> **A control was checked before trusting the "melon is different" conclusion, because
> the same single-sample check showed 0/68 hits for WOOL too** — a product whose signal
> demonstrably earns real money in aggregate. So the low single-sample hit rate alone did
> not prove inertness; the full 144-game sweep was required and run before writing this
> conclusion down. It confirms the null result at scale, not just in one sample: melon's
> hit rate (3/189, 1.6%) is roughly an order of magnitude below strawberry's single-sample
> rate (20/163, 12.3%), and unlike wool the aggregate never recovers into real money.
>
> **What this means for the losing cell.** The post-mortem's melon-lead finding
> (§3.1: +1.52 days in wins, −1.61 in the losing cell) is real, but it cannot be closed by
> a shed-reactive sell-timing mechanism, because we never hold melon stock long enough for
> one to act on. Closing it would require changing *when we harvest* — a field-plan /
> crew-scheduling change, which is exactly the class of intervention W-3 already tried
> four times and lost to day-9–11 crew contention. **This does not reopen that door**; it
> explains why the melon-lead variance exists (our harvest+liquidation is already tight
> and fast, so any variance in *lead* is coming entirely from the opponent's timing, not
> ours) without providing a cheap way to act on it.
>
> **Sequencing consequence: proceed directly to S-3.** S-1 was ranked first because it
> looked cheapest and most evidence-backed; it is now closed. S-4 (melon volume
> re-measurement) was scoped as "downstream of S-1 landing" and does not apply — S-1 did
> not land, so the melon oversupply curve (§S-4) stands unchanged and remains outside this
> plan's reach.

**Original scoping (kept for the record; superseded by the result above):**

**Thesis.** Our melon sell clock is frozen; the opponent's is not; and the price
difference between leading and lagging is large.

**Evidence.**
- Our melon sell centre day is **12.97 (sd 0.02)** in wins and **12.95 (sd 0.01)** in
  losses. The opponent's is 14.49 (sd 3.06) and 12.30 (sd 2.52). *They* vary; we do not.
- Melon lead is **+1.52 days in our wins, −0.65 in our losses, −1.61 in the losing cell.**
- Realized melon price by lead tercile: **$119.1/unit** when we sell latest,
  **$173.8/unit** when we sell earliest.
- The exclusion that kept melon out of the shipped signal cites a **+2.03-day lead
  measured on submission `55680246`** — a different build against a different opponent
  pool. That is rule 9's exact shape and is the reason this is being re-opened.

**The implementation is NOT the one-line change the post-mortem implied — and this is the
main technical finding of this planning pass.** The shipped detector fires on
`(position, product)` surviving with `yield_units` dropping to exactly 0. That works for
STRAWBERRY/SHEEP/COW because ongoing crops and animals **persist** after harvest. **Melon
is a one-time crop: `_apply_unit_action`'s HARVEST branch sets `farm["tiles"][fy][fx] =
None` for `not crop_data["ongoing"]`.** A harvested melon tile *vanishes*, so the current
rule skips it entirely.

The good news is that harvest stays distinguishable from death:

| event | resulting tile |
|---|---|
| melon **harvested** | `None` |
| melon **dies** (unwatered / `_decay_plants` exhaustion) | `{"kind": "WEED"}` |

So melon needs its own rule: *tracked melon tile with `yield_units > 0` whose position is
now literally `None`* ⇒ harvest of that many units. A `WEED` there is a death and must be
ignored. Roughly 10 lines, still guard-layer, still sell-only, still confound-free.

**Test design.** `bench_strategy_1327.py`, new variant `ripe_melon` = current shipped
file + the melon rule. 12 seeds × 2 seats × 6 opponents (144 games), baseline = current
`agent_route/main.py` (§2.4).

**GO bar.** Pooled margin gain **≥ +$800/episode**, pooled win rate not below baseline,
and `plost`/`alost` not worse in any of the 6 arms. (Bar set below the ripeness signal's
own +$1,382 because melon is one product, not three.)

**Kill condition.** If margin gain is negative in ≥2 of 6 arms, stop — do not tune.

---

### S-2 — React to a **late** yarn store · **CLOSED on prerequisite failure (2026-08-25)**

> **§S-3's result already answered step 3 below before it was separately built.** The
> shed-liquidation stack (`_v17_r5_counter` + the already-shipped ripeness signal)
> already claims and sells newly-harvested WOOL unconditionally — S-3 measured $0 effect
> from adding another sell-priority rule on top, at 144 games. "Raise wool's priority in
> the sell ordering" would hit the identical wall, so S-2 was narrowed to its purchase
> step alone (buy sheep, `PLACE` onto existing empty pasture).
>
> **Prerequisite (a) — do we hold spare empty pasture tiles mid-season? — was then
> checked directly against all 87 live replays of submission `55727292` and fails.**
> Across the 39 real late-yarn games in that dataset: only **12 of 39 (31%)** ever show a
> spare `PASTURE`/`COOP` structure (built, no animal on it) at any point after the yarn
> store unlocks, and the mean number of concurrently-spare structures across all 39 games
> is **0.59** — i.e., the typical late-yarn game has essentially zero spare capacity for
> the entire remainder of the season. 543 `BUILD_PASTURE` actions were counted across
> these games (~14/game) — the scripted route already builds and fills pasture capacity
> tightly; there is rarely a structure sitting idle for a reactive purchase to use.
>
> **This is the same pattern as S-1 and S-3 again, one level up: the resource S-2 needed
> to react with (idle board capacity) barely exists, because the existing route already
> uses what it builds.** Per this plan's own stated kill condition — "Prerequisite (a)
> fails ⇒ S-2 has no fallback scope left... S-2 is closed, not narrowed further" — **S-2
> is closed without being built.** Prerequisite (b) (seed enumeration) was not checked,
> since it is moot once (a) already closes the workstream.

**Thesis.** The expert latch fires at day 7 and never re-evaluates. In most `low` games
wool demand arrives later and we are structurally locked out of it.

**Evidence.**

| `low` games (n=66) | count | share | our record |
|---|---:|---:|---|
| `YARN_STORE` unlocks **after** the day-7 latch | 39 | **59%** | 21W–18L (53.8%) |
| `YARN_STORE` never appears | 26 | 39% | 9W–15L–2T (34.6%) |

Mean late-unlock day **14.8**, 1.41 yarn instances by season end. For contrast, the
`high` branch — which exists purely to exploit wool — wins **85%** and realizes
**$204/unit** on wool against `low`'s $148 (late-yarn) and $32 (never-yarn).

**What is NOT possible, stated up front.** `_e279_selected_expert` latches once
(`if state.get("expert") is None`) and swaps the entire `_ACTIONS` route. **A mid-season
branch switch is impossible** — the recorded trace assumes a board state that only its
own prefix produces. Anyone reading "59% get yarn late" and proposing to re-latch at day
15 will produce the W-3 failure mode with a bigger blast radius.

**What *is* possible.** Keep the `low` field plan exactly as recorded and add a
purchase reaction on top:
1. detect `YARN_STORE` in `obs["town"]["unlocked_shops"]` after the latch;
2. buy 1–2 extra sheep and `PLACE` them **onto existing empty pasture tiles only**
   (§2.2 — building new pasture would move the RNG stream and invalidate the test);
3. ~~raise wool's priority in the sell ordering for the rest of the season~~ —
   **already answered NO-GO by §S-3 at 144 games; do not re-test.**

Sheep economics support the window: `first_yield_day` 6, `interval` 3, `max_held` 6. A
sheep placed on day 15 yields on days 21/24/27/30 — **4 productions**, doubling with
`CARE`, against $148/unit realized in exactly these games and a $500 purchase price.

**Prerequisite measurement (do this before writing any code).** Two unknowns must be
resolved or S-2 is unbuildable as scoped:
- **(a) Do we hold spare empty pasture tiles mid-season?** If not, step 2 requires
  `BUILD_PASTURE` and inherits the §2.2 confound plus crew cost.
- **(b) Enumerate ≥12 seeds in the late-yarn condition** (§2.3). The default pool has ~3.

**Test design.** Variant `late_yarn_react` vs current shipped, on the enumerated
late-yarn seed set only, 6 opponents. Report the never-yarn and `high` seed sets too as
**non-regression arms** — this change must be inert there.

**GO bar.** ≥ **+$2,500/episode** margin on the late-yarn arm (the condition it targets),
**and** |margin change| < $500 on both non-target arms. The higher bar reflects the
higher build cost and confound risk.

**Kill condition, revised.** Prerequisite (a) fails ⇒ **S-2 has no fallback scope left.**
The original fallback ("re-scope to sell-priority only") is no longer available — §S-3
already measured that lever at $0. If (a) fails, S-2 is closed, not narrowed further.

---

### S-3 — The never-yarn cell: dump wool early instead of holding it · **TESTED, NO-GO (2026-08-25)**

> **Result: zero measured effect, again. Identical to S-1's pattern — margin, bank,
> worst-seed bank, worst margin, `plost`, `alost` identical to the exact dollar in all 6
> opponent arms, 12 seeds × 2 seats × 6 opponents (144 games).**
>
> **Root cause, found by full-pipeline instrumentation (not guessed at) — and it is a
> different, more structural cause than S-1's.** `agent_route/main.py` already stacks
> **two** shed-liquidation mechanisms ahead of where this signal would run, both
> targeting the *identical* four products: `_v17_r5_counter` (`_V17_R5_ITEMS =
> ('MELON', 'MILK', 'STRAWBERRY', 'WOOL')`, gated on an opponent-archetype signature
> unrelated to yarn-store presence) and `_v17_md_counter`'s own already-shipped
> self+opponent ripeness signal (same four products). A turn-by-turn diff of every
> `SELL WOOL` order across a full 720-turn game found **zero differing turns between
> baseline and the S-3 variant** — traced to a specific example (seed 7002 vs
> `broker_bea`, step 316): both variants submit the identical `['SELL', 'WOOL', 6]`
> order, because the existing ripeness signal already claims and sells that exact wool
> the moment it is harvested, **unconditionally** — it does not check whether a buyer
> shop exists, so there is no standing backlog for a "no yarn store" trigger to react to
> regardless of yarn-store status. Reproduced at 4 seed/opponent pairs before trusting
> the pattern, then confirmed at scale by the 144-game sweep.
>
> **What this means, stated plainly.** The post-mortem's "$31.7/unit in never-yarn games"
> finding is not a *timing* problem — our own wool already sells at essentially the
> earliest possible moment, every time, unconditionally. It is a **pure supply/demand**
> fact: with no shop buyer, wool has nowhere to realize a higher price no matter when it
> is sold. There is no confound-free sell-layer lever that fixes a price ceiling created
> by the absence of a buyer. The only way to raise this price is to change *how much*
> wool is produced when no yarn store exists (fewer sheep) or accept the price as a
> structural feature of that game state — neither is what S-3 was scoped to test, and
> both trade against `low`'s general-purpose field plan in ways this plan has not
> evaluated.
>
> **Consequence for S-2, flagged before building it.** S-2 is *also* fundamentally a
> sell/purchase-layer intervention — "raise wool's priority in the sell ordering," per
> its own mechanism description. **Two independent sell-layer additions have now hit the
> identical wall: the shed-liquidation stack is already dense enough that a marginal
> addition finds nothing left to act on.** This does not automatically doom S-2 — its
> purchase-side component (buy 1-2 extra sheep) is a different lever, not another sell
> reprioritization, and is not subject to this specific finding — but the sell-priority
> half of S-2 as originally scoped should be treated as **already answered by this
> result**, not re-tested from scratch. See the revised §4 sequencing note.

**Original scoping (kept for the record; superseded by the result above):**

**Thesis.** In the 26 games where no yarn store ever appears, we still produce ~147 wool
units and realize **$31.7/unit** for them. Wool's only sink there is the town center at
~1 unit/day. We are holding a perishable position in a market with no buyer.

**Evidence.**

| condition | n | win rate | our wool units | our wool $/unit |
|---|---:|---:|---:|---:|
| `high` | 20 | 85.0% | 271 | **$204.5** |
| `low`, late yarn | 40 | 52.5% | 142 | $148.0 |
| **`low`, never yarn** | **26** | **34.6%** | 147 | **$31.7** |

The opponent does no better here ($33.9/unit) — **nobody has solved this**, which is
exactly why it is available. Our wool sell centre day is ~19.4–19.7; in a
town-center-only market the first units are worth far more than the last, and by day 19
both players have already saturated it.

**Mechanism.** Detect "no `YARN_STORE` by day N" (N ≈ 10–12, cheap and reliable — the
composition is ~40% revealed by then) and, in that state only, **accelerate wool sales
hard and early** rather than holding to the recorded schedule. Sell-only ⇒ confound-free
⇒ cleanly measurable (§2.2).

**Relationship to W-4, stated explicitly.** W-4 measured market-inventory-responsive
**deferral** (selling *later*) and closed it NO-GO at $2,095/episode against a $5,000
bar. This is the opposite direction (*acceleration*), gated on a *town-composition*
signal rather than market inventory, in a cell W-4 never isolated. It is a different
question, not a re-litigation — but W-4's result is a fair prior that the effect size
will be modest.

**Test design.** Variant `noyarn_wool_dump` vs current shipped, on an enumerated
never-yarn seed set (the default pool already has ~7), 6 opponents, plus late-yarn and
`high` non-regression arms.

**GO bar.** ≥ **+$1,500/episode** margin on the never-yarn arm, inert elsewhere
(|Δ| < $500). The never-yarn cell holds 15 of our 36 losses with a **median deficit of
$2,563**, so +$1,500 is worth roughly 5 flipped games on its own.

---

### S-4 — Melon volume, *not* melon tiles · **DOES NOT APPLY (S-1 closed NO-GO)**

> This workstream was scoped entirely as a free re-measurement conditional on S-1
> landing. S-1 measured $0 across 144 games (see S-1's section) — there is no shifted
> melon curve to re-check. The evidence below stands as it was found in the post-mortem
> and is not further actionable by this plan; it remains a real, priced fact about the
> melon tail, just one this plan has no confound-free lever to act on.

**Evidence.** Our own realized melon price by cumulative units sold, in the 26 losses:
units 0–20 → **$259.5**; units 80–100 → **$36.5**; units 100–140 → **$3.0**
(**$57 per episode for the last 40 units**).

**Why it is ranked here and not first.** The obvious response — plant fewer melon tiles —
is precisely what W-3 killed four times. And the naive sell-side response ("stop selling
the worthless tail") is wrong on the rules: **unsold inventory scores zero at season end**
(`reward = farms[player]["money"]`), so withholding is strictly worse than selling at $3.

**The one untested angle:** S-1 shifts the entire melon curve earlier. If S-1 lands, the
tail units are sold into a less saturated market and the whole distribution moves up. So
**S-4 is not a separate build — it is a post-S-1 re-measurement.** Re-run the cumulative
price-band table after S-1 and see whether the $57 tail has moved. If it has not, the
tail is genuinely dead weight and the only remaining lever is the field plan, which is
closed.

---

## 4. Sequencing and budget

| # | workstream | build cost | measure cost | prerequisite | status |
|---|---|---|---|---|---|
| 1 | ~~S-1 melon ripeness~~ | ~10 lines | 144 games (ran) | none | **NO-GO, 2026-08-24 — $0 in all 6 arms (no held stock)** |
| 2 | ~~S-3 never-yarn wool dump~~ | moderate | 144 games (ran) | enumerate never-yarn seeds | **NO-GO, 2026-08-25 — $0 in all 6 arms (already claimed upstream)** |
| 3 | ~~S-2 late-yarn reaction~~ | high | — (closed pre-build) | (a) spare-pasture check | **CLOSED, 2026-08-25 — prerequisite (a) fails (only 12/39 games ever have spare capacity)** |
| 4 | ~~S-4 melon re-measure~~ | — | — | S-1 landing | does not apply |

**All four workstreams in this plan are now closed. §1's thesis — fight on the
sell/purchase layer, not the field plan — was tested end to end and failed for a single,
convergent, structural reason found progressively across three separate investigations:**

1. **S-1**: the reactive mechanism fires correctly but finds nothing in shed — harvest
   lands in inventory first, and melon's own scripted liquidation already sweeps it with
   near-zero jitter.
2. **S-3**: the shed never accumulates a backlog to react to in the first place —
   `_v17_r5_counter` and the already-shipped ripeness signal (`_v17_md_counter`) already
   stack two *unconditional* liquidation passes over the identical four products
   (`MELON`, `MILK`, `STRAWBERRY`, `WOOL`), claiming newly-harvested stock before any
   marginal rule in the same slot ever sees it — regardless of buyer availability.
3. **S-2**: even the purchase-side lever (untouched by S-1/S-3's specific cause) hits the
   same wall one level up — the scripted route already builds and fills board capacity
   tightly (543 `BUILD_PASTURE` actions across 39 games, mean 0.59 concurrently-spare
   structures), so there is essentially no idle capacity for a reactive purchase to use
   without triggering the RNG-stream confound (§2.2) that rules out building new capacity.

**The pattern in one sentence: `agent_route/main.py` is a route derived from a
top-of-field public notebook, and every angle this plan tried to find slack in its
sell timing or idle capacity found the same thing — there is very little slack left,
because the route is already tightly optimized in exactly the ways a marginal addition
tries to exploit.** This is itself a real, useful finding, not a failure to find one: it
says the remaining edge over same-family opponents is not sitting in easily-reachable
guard-layer gaps.

**What is left, honestly.** §5's "do not do" list (field-plan surgery, health, opening)
was already ruled out by the post-mortem before this plan started, for reasons unrelated
to what closed S-1/S-2/S-3. Between them, essentially every angle this plan's evidence
pointed at is now closed or previously-closed. Continuing requires either (a) a
genuinely different class of lever not yet considered — not a variant of "sell faster" or
"buy more into idle capacity" — or (b) revisiting the field-plan constraint W-3 already
closed four times, now informed by *why* the sell layer is saturated (which W-3 never
had). This is a real strategic checkpoint, not a routine sequencing note, and is reported
to the user as one rather than resolved unilaterally.

---

## 5. Deliberately NOT doing

| | why not |
|---|---|
| **A fifth field-plan / melon-tile surgery** | Four measured failures, all to day-9–11 crew contention. Closed until crew scheduling itself is solved. |
| **Chasing health further** | In the losing cell we lose 1.0 plant to their 3.9 and lose anyway. Across all games `plost` is *higher* in our wins than our losses. |
| **Opening / crew / hire tuning** | first-land day, peak crew, hires/day and day-15 bank are identical between our wins and losses *and* identical to the opponents'. |
| **Reacting to the raw win-rate drop** (61.0% → 54.7%) | Elo matchmaking explains it; per-cell records show nothing regressed. The clone matchup actually went 0W–7L → 8W–6L–3T. |
| **Re-latching the expert mid-season** | Structurally impossible (§S-2) — the whole recorded route swaps. |
| **Withholding low-value melon** | Unsold inventory scores zero. |

---

## 6. Risks

1. **Sub-condition seed thinness (highest).** S-2 and S-3 both target conditions with ~3
   and ~7 default seeds. Reporting either on the default pool would be rule 7's exact
   failure. Both carry an explicit enumeration prerequisite; neither may report a number
   before it is met.
2. **The shipped ripeness signal changes the baseline mid-plan.** `55750947` is live and
   still maturing its Elo. All local baselines here are the *current file*, but if live
   results later contradict the local +$1,382, the premises of S-1 (which extends the
   same mechanism) need re-checking before S-2/S-3 build on it.
3. **Selection effect in the melon evidence.** §3.2 of the post-mortem showed our own bank
   moves −$7,308 when we lag on melon, *but* milk revenue moves −$7,822 in the same split,
   which melon timing cannot cause. The melon-lead signal still partly marks
   stronger opponents. S-1's GO bar is deliberately set on a measured A/B, not on that
   correlation.
4. **Local saturation.** Against 5 of 6 local opponents we are already ≥95%. Margin, worst-
   seed bank and the per-condition arms — not pooled win rate — are the discriminating
   metrics for every test here.
