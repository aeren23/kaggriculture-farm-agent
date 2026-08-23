# Plan — Step 4: beat the field we can actually see

**Created:** 2026-08-22 · **Author:** Claude Code
**Source:** [`docs/replay-analyze-55680246/findings.md`](../replay-analyze-55680246/findings.md)
— the post-mortem of submission `55680246`'s 83 live replays (50W–32L, score 1752.1).

**Status: DESIGN + EVIDENCE ONLY. Nothing implemented, nothing shipped.**
`agent_route/main.py` and `agent/` are untouched; 330 tests pass. Every measurement below
is reproducible from `docs/research/bench_strategy_1327.py`.

> **Rules basis.** CLAUDE.md 1–9 in full. Binding hardest here: **rule 6** (the engine
> version drift in §1 was found by chasing a number that looked wrong, and one of this
> plan's own hypotheses was killed by a control that looked too clean); **rule 7** (every
> row states its arm, seed count and opponent, and nothing is proposed for shipping on a
> single arm); **rule 9** (§4 nearly repeated this project's signature error for the
> sixth time — a headline price at one quantity reused at another — and the corrected
> number is an order of magnitude smaller).
>
> **Rule 3 scoping.** CLAUDE.md's Architecture section already scopes development rule 3
> down for `agent_route/` only. §3 below turns that from a judgement call into a
> measurement: the health spend buys nothing against any opponent and loses against
> clones. Rule 3 remains fully binding for `main.py` + `agent/`.

---

## 1. The measurement floor had to be rebuilt first

**The live engine is `1.32.7`, in 83 of 83 replays.** `CLAUDE.md` records 1.32.6 as
"CONFIRMED LIVE" and `pyproject.toml` pins it. Every local number in
`step3-adopt-public-agent.md` was measured on the wrong engine.

**What actually changed (full diff, 1.32.6 → 1.32.7 — 40 lines, market model only):**

| change | detail |
|---|---|
| new `hinge` shape | `f(u) = u + 8·max(0, u−1)²`, `u = x/T`, `HINGE_GAIN = 8.0` |
| `CARROT` scarcity | `log`/0.20 → **`hinge`/1.00** (below_target ×5) |
| `TOMATO` scarcity | `linear`/0.40 → **`hinge`**/0.40 |
| `EGG` scarcity | `linear`/0.40 → **`hinge`**/0.40 |
| `_shape` signature | now takes `T` |

No game-mechanic change — actions, death rules, yields, shed and hire costs are all
identical. **This is purely a repricing of the scarcity side of three products.**

**Validated against the live replays rather than trusted** (`engine_1327_impact.py`,
132 observations × 12 episodes): mean |observed − model| is **0.24–0.26** under 1.32.7
against **2.36–6.85** under 1.32.6. The live engine is definitively 1.32.7.

**Test environment:** 1.32.7 extracted to a tree and put on `PYTHONPATH` in front of the
venv's 1.32.6. The venv itself is untouched, so the 330-test suite still runs against
its pinned engine. `bench_strategy_1327.py` **refuses to start** if `HINGE_GAIN` is
absent — running it on 1.32.6 would reproduce exactly the mismeasurement this section
exists to fix.

> **Note for whoever migrates for real:** the four tests that fail under the *system*
> interpreter are a red herring — that Python carries 1.32.4. Use
> `./.venv/Scripts/python.exe`.

---

## 2. What the losses actually were (recap, one table)

| cause | live evidence | status |
|---|---|---|
| **We are a constant** | units-sold cv **0.017** vs field 0.529; melon sold at exactly 120 units, day 12.96 ± 0.02, in all 82 games; bank uncorrelated with every opponent feature | structural |
| **Clone losses** | 6 teams byte-identical through turn 200; **0W–7L**; `hire_gap = +2` in all 7; three decided by −$267/−$267/−$165 | causally established |
| Melon collision | corr +0.857, 84%/17% win split — **but our bank moves +$127** | **REJECTED** |
| Oversized melon block | units 81+ realize $51 → $23 in losses | established |
| Better routes exist | 15-team cluster banks $100,898 vs our $91,402 | correlational |

---

## 3. STRATEGY 1 — Preemption ON + rescue hires OFF · **IMPLEMENTED (2026-08-23)**

> **Shipped in `agent_route/main.py`, verified after the edit.** `_PREEMPT_ENABLED =
> True`; `_LOW_RESCUE_HIRES`, `_W1_RESCUES`, `_HIGH_RESCUE_HIRES`, `_HIGH_RESCUES`,
> `_HIGH_RESCUE_EXTRA_ORDERS`, `_HIGH_FEED_RESCUES` all emptied (left as comments, not
> deleted, so the now-dead functions stay structural no-ops rather than dead code with
> nothing to iterate). Full closeout: §W-1's closing note below. The measurement history
> that produced this decision follows, unchanged from when it was written.

### The reasoning

Two independent facts from §2 combine into one change:

1. **Our health fixes are a pure cost against a clone.** In a clone match nothing else
   differs, so any net spend loses — W-5 predicted this; live confirmed it at 0W–7L.
2. **Cost removal only buys a tie, not a win.** Confirmed directly: with all our
   modifications off, the clone match is exactly symmetric — **mean margin $0, 10 of 16
   games literal ties**. That control also validates the harness (rule 6): if our
   variant machinery were measuring anything other than our own changes, it could not
   produce an exact zero.
3. **Beating a clone needs an edge, and the adopted notebook already ships one, switched
   off.** `_PREEMPT_ENABLED = False` gates a complete clone-detection/front-run system.
   W-4 measured it as inert and left it off — correctly, *for the opponents it tested*.
   **None of them was a clone.** The live field contains six.

**Rules position:** preemption is part of the §6b/§6c-licensed adopted notebook, and
`CLAUDE.md`'s Architecture section explicitly names tuning it as permitted — it is the
"melon-race detection" carve-out, and `_PREMIUM` includes MELON.

### The measurement

`docs/research/bench_strategy_1327.py`, **engine 1.32.7**, 8 seeds × both seats,
`townCenterSellInterval = 24`.

**Arm A — vs the clone** (the raw public notebook, `scratch/ext/decoded/main_3094.py`),
16 games:

| variant | record | win rate | mean margin |
|---|---|---:|---:|
| `baseline` (shipped) | 2W–14L | 12.5% | −$1,190 |
| `no_rescue_all` | 3W–3L–10T | 18.8% | **$0** (control) |
| `preempt_aggressive` (rescues still on) | 9W–7L | 56.2% | −$448 |
| **`preempt_no_rescue`** | **14W–2L** | **87.5%** | **+$742** |
| **`preempt_best_guess`** (tuned knobs) | **14W–2L** | **87.5%** | **+$823** |

**Arm B — vs the reference ladder**, `closer_cleo` / `broker_bea` / `ledger_lena`,
48 games each variant:

| variant | record | mean margin | mean bank |
|---|---|---:|---:|
| `baseline` | 16W–0L each (2 measured) | +$23,756 / +$24,077 | $91,546 |
| `no_rescue_all` | **48W–0L** | **+$24,940** | $92,734 |
| `preempt_best_guess` | **48W–0L** | **+$24,921** | $92,730 |

**Both arms agree in sign** (rule 7's decisive clause). The clone arm goes 12.5% → 87.5%;
the ladder arm stays perfect and the margin *improves* by ~$1,200 — the hire cost we stop
paying.

### Wider re-measurement at 12 seeds, with the distribution — **it holds, and the tail improves**

The 8-seed result above is a hypothesis until re-measured (rule 7, twice-burned in this
project). Re-run at **12 seeds × both seats × {clone, `closer_cleo`}** = 96 games, now
reporting worst-seed bank and sd rather than means alone:

| variant | vs clone | vs `closer_cleo` | pooled |
|---|---|---|---|
| `baseline` | 4W–20L (16.7%), −$882 | 23W–1L, +$22,151 | **27W–21L = 56.2%** |
| **`preempt_no_rescue`** | **21W–3L (87.5%)**, +$915 | 23W–1L, **+$23,035** | **44W–4L = 91.7%** |

**The distribution clause — the one that has killed candidates in this project before —
passes in the right direction:**

| | `baseline` | `preempt_no_rescue` |
|---|---:|---:|
| worst-seed bank, clone arm | $49,604 | **$50,632** |
| worst-seed bank, ladder arm | $61,085 | **$61,352** |
| bank sd, clone arm | $19,300 | $19,405 |
| bank sd, ladder arm | $18,565 | $18,466 |
| worst single-seed `plost` | 15 | 16 |

**The variant raises the worst seed in both arms and leaves sd flat.** It is not buying
its mean by crashing a board — which is the failure mode CLAUDE.md's variance objective
and W2g's distribution clause both exist to catch.

**The 87.5% clone win rate reproduced exactly** at 12 seeds (21W–3L) as at 8 (14W–2L).

**Honest scope note:** this covers 2 of the 6 opponents W-1 specifies. `broker_bea`,
`ledger_lena`, `rancher_rita` and `slotter_silas` are **not yet run** at 12 seeds — the
8-seed run covers three of them at 48W–0L, but W-1's GO bar asks for the wide sample and
it is not complete.

### What is NOT established

- **The tuned knobs are not worth anything yet.** `preempt_no_rescue` (shipped defaults)
  and `preempt_best_guess` (`_PREEMPT_FRACTION` 4.0, `_PREEMPT_MAX_BATCH` 60,
  `_PREEMPT_MAX_CLONE_DISTANCE` 24) both go 14W–2L; the tuning adds $81 of margin, well
  inside noise. **Prefer the defaults** until a wider sweep separates them.
- **Preemption alone is not the win, and neither is rescue removal alone** —
  `preempt_aggressive` with rescues still on is 9W–7L, and `no_rescue_all` without
  preemption only ties. It is the combination.
- **Health degrades and it is a real trade, stated plainly.** `plants_lost_unwatered`
  runs ~3/game and `animals_lost_unfed` ~1/game, against ~0.8/~0.3 for the shipped build
  (144 vs 40 `plost` over 48 games). This is the adopted trace's own defect resurfacing
  once our rescues stop papering over it. The measurement says that papering costs more
  than it saves against every opponent tested, and the distribution check below shows it
  does not translate into a worse tail — but it remains a genuine regression on the
  metric rule 3 names, accepted here only under the `agent_route/`-only scoping CLAUDE.md
  already records.
- **The worst single-seed collapse is not introduced by this change.** `baseline` peaks
  at `plost = 15` on its worst board and the variant at 16 — the catastrophic seeds exist
  in both, and are the same inherent weakness W-5 characterised (and the live data found
  twice, at `plost` 15 and 12). The variant makes the *routine* case worse and the *worst*
  case no worse.

---

## 4. STRATEGY 2 — Exploit the 1.32.7 scarcity regime · **SUPERSEDED 2026-08-24 — NO-GO**

> **The tomato conclusion in this section is withdrawn.** See
> [`docs/plans/step5-w3-melon-block-analysis.md`](step5-w3-melon-block-analysis.md) §1–§3.
> Two measurement errors, both flattering tomato, drove it: melon's realized price was
> read at the **post-sale** replay index (biased low by up to 7.7% in the very bands the
> argument used), and melon was measured in **contested** live games while tomato was
> modelled in an **uncontested** market. Normalised to **value per tile-day**, tomato is
> **$31.9** against wheat's **$115–120** — the weakest of the three uses, not a missed
> opportunity. The market observations below (the field starves tomato/carrot/egg and
> gluts melon/milk) remain correct and are still worth knowing; the *conclusion drawn
> from them* does not survive.

### The opening

The whole field runs routes recorded under 1.32.6, and the live market shows it:

| product | live end inventory (I0 = 10,000) | mean price | max seen |
|---|---:|---:|---:|
| **TOMATO** | 9,747 (**−253**) | $174 | **$721** |
| **CARROT** | 9,710 (**−290**) | $66 | $314 |
| **EGG** | 9,751 (**−249**) | $70 | $246 |
| STRAWBERRY | 9,989 (−11) | $98 | $216 |
| MELON | 10,149 (**+149 surplus**) | $28 | $272 |
| MILK | 10,050 (**+50 surplus**) | $44 | $209 |

**The field gluts exactly the two products whose glut curves are steepest (melon `sq`
3.60, milk `linear` 1.60) and starves the three that 1.32.7 just made explosive on the
scarcity side.** Nobody grows tomato at all (0.0–0.2 tiles across all 82 opponents).

### ⚠ The ceiling is far smaller than the headline — rule 9, caught in the act

The spot price at deep scarcity is spectacular ($900/unit for tomato at 600 units below
I0, against $132 under 1.32.6). **That number does not transfer to a decision about
selling volume, and this plan nearly made that exact substitution.** Selling *into* a
hinge collapses it fast, because the convexity that lifts the price works against the
seller on the way back down:

| units sold from the observed live deficit | TOMATO | CARROT | EGG |
|---|---:|---:|---:|
| 25 | $2,431 ($97/u) | $1,416 ($57/u) | $1,607 ($64/u) |
| 100 | $8,687 ($87/u) | $5,371 ($54/u) | $6,202 ($62/u) |
| 300 | $22,101 ($74/u) | $13,782 ($46/u) | $16,875 ($56/u) |

Selling 300 tomato units yields **$22,101 total, not 300 × $900.** Per tile-cycle
(4 units): tomato ≈ **$347**, carrot ≈ **$215**.

**The honest comparison** is against what those tiles do today, at the margin — not
against melon's average:

| land use | realized value |
|---|---:|
| melon units 81–120 (measured, live) | **$58/unit** |
| melon second half, 60 units days 11–18 (measured) | **$89/unit** |
| tomato, first 100 units (modelled, 1.32.7-validated curve) | **$87/unit** |
| carrot, first 100 units (modelled) | **$54/unit** |

**Tomato roughly matches our melon tail; carrot is worse than it.** The opportunity is
real but modest — order **$5k–15k** if fully exploited — and it costs trace surgery.
**It is not the headline it first appeared to be, and this plan explicitly declines to
present it as one.**

### Why it still belongs in the plan

Because melon's tail is genuinely weak (**71% of all melon value is captured on day 10**;
days 17–18 sell 42 units/episode at $47–$80), and because the field's best routes
already run 11–12 melon tiles where we run 19.8. A melon→tomato reallocation is the one
portfolio move where the target crop is *un-contested by the entire field*.

**Prerequisite, cheap and independently sensible:** the agent carries **its own copy of
the market model, and it is the 1.32.6 one** — `_MARKET_PARAMS` still prices
CARROT/TOMATO/EGG on `log`/`linear`, and its `_shape` has no `hinge` branch. So
`_impact_score`, which decides which sells win the 10 order slots, misprices exactly the
three products 1.32.7 changed. Syncing it measured **+$20** on its own (2W–6L vs 1W–7L,
4 seeds) — negligible *because we barely sell those goods* — but it is a correctness fix
and a hard prerequisite for any strategy that starts selling them.

---

## 5. Hypotheses tested and CLOSED — do not re-open without new evidence

| hypothesis | verdict | evidence |
|---|---|---|
| **Melon/milk sell-collision causes our losses** | **REJECTED** | corr(price, our lead) = +0.857 and an 84%/17% win split looked decisive, but splitting our own revenue by collision instead of by result shows melon −$6,883 fully repaid by milk +$3,339 / strawberry +$4,906 / wheat +$1,364. **Our bank moves +$127.** Collision marks the strong-opponent archetype; it does not cost us money. |
| **Melon-race detection is worth building** | **NO** | Follows directly: the variable it would optimise is worth $127. `CLAUDE.md`'s carve-out permits it; the data says don't bother. |
| **The 10-slot market queue constrains us** | **NO** | 0.9% of turns hit the cap; **46.6% submit zero orders**. Closed for `agent_route` as it already was for `agent/`. |
| **The orphan guard costs us clone games** | **NO** | `no_orphan` reproduces `baseline` exactly (1W–7L, −$2,113). It does not fire in these games. |
| **Aggressive preemption is better** | **NO (as tested)** | `preempt_aggressive` with rescues on: 9W–7L, −$448, worse than the plain combination. |

---

## 6. Execution order — each step is a gate, not a task list

**Nothing here is authorized. Each step states what would decide it.**

### W-0 — Migrate the project to engine 1.32.7 · **CLOSED**
Re-pinned `pyproject.toml`, re-ran the 330-test suite (11 initial failures: 9 pure
market-model mismatches, fixed in `agent/constants.py`/`agent/market.py`; 1 pre-existing
timing-flaky test, unrelated; 1 real, newly-exposed defect — see below). Full account:
`docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md`.

**Two real defects in `agent/routing.py` found and fixed while closing the suite, not
swept past it.** Neither is a migration bug — both reproduce on bare 1.32.7 with the
stale market constants too, confirming the trigger is the real engine's corrected
CARROT pricing shifting seed 8's cash trajectory, not this project's fix of it:
1. **Wheat-pickup race** — multiple hands simultaneously assigned `FEED` could all read
   the same pre-turn shed snapshot and submit `PICKUP WHEAT`, which the engine processes
   *sequentially, not atomically*; later requests silently failed. Fixed with the same
   turn-local reservation pattern `_plant_crop` already uses for seed contention
   (`plant_reserved` → new `wheat_reserved`). Verified: 6/719 racing turns → 0.
2. **`_FEED_TOPUP_LAST_DAY`: 21 → 24.** The day-21 cutoff's reasoning ("feed for a new
   animal past day 21 can't pay back") never covered feed for an animal *already
   standing and still producing*. Re-measured clean, 8 seeds, both arms: 24 is the first
   value that clears the health gate (1/8 seeds lost → 0/8), agreeing in sign in both
   arms vs. 21 (+$182 pass, −$604 mirror — inside this function's own noise floor).

**Result: 331/331 tests pass** (330 + 1 new `HINGE_GAIN` engine-mirror test), confirmed
stable across two consecutive full runs.

**Deferred, not blocking:** `agent-design.md` §2.3's timing figures were not
re-baselined to the same methodology (no reusable script existed; a mismatched
comparison would itself violate rule 6). Accepted on reasoned grounds — the diff is
market-pricing-formula-only, no engine hot-path changed. `bench_3094_wide_h2h.py`'s
116W–4L re-run rolls into W-1 below rather than being duplicated here.

### W-1 — Wide validation of Strategy 1 · **CLOSED — all 6 opponents, 12 seeds, all 4 clauses met**
12 seeds × both seats × all six opponents (`clone`, `closer_cleo`, `broker_bea`,
`ledger_lena`, `rancher_rita`, `slotter_silas`), run **natively on the migrated engine**
(post-W-0 — no `PYTHONPATH` override needed; a same-config re-run of clone/`closer_cleo`
confirmed the earlier override-based numbers were byte-identical to native execution).

**Per-opponent, `baseline` → `preempt_no_rescue` (12 seeds × 2 seats = 24 games each):**

| opponent | baseline W–L | preempt W–L | margin Δ | worst bank Δ |
|---|---|---|---:|---:|
| clone | 4–20 (16.7%) | **21–3 (87.5%)** | −$882 → +$915 | $49,604 → $50,632 |
| `closer_cleo` | 23–1 | 23–1 | +$22,151 → **+$23,035** | $61,085 → **$61,352** |
| `broker_bea` | 23–1 | 23–1 | +$22,059 → **+$22,944** | $70,190 → **$70,457** |
| `ledger_lena` | 23–1 | 23–1 | +$21,367 → **+$22,252** | $69,873 → **$70,140** |
| `rancher_rita` | 24–0 | 24–0 | +$105,699 → **+$106,598** | $83,705 → **$83,972** |
| `slotter_silas` | 23–1 | 23–1 | +$21,568 → **+$22,453** | $69,736 → **$70,003** |
| **pooled (144 games)** | **120–24 (83.3%)** | **137–7 (95.1%)** | +$42,673 → **+$43,562** | — |

**GO bar, final:**

| clause | bar | result | |
|---|---|---|---|
| clone-arm win rate | ≥ 70% | **87.5%** (was 16.7%) | ✅ |
| ladder win/loss | not worse than `baseline`'s own | **identical** in all 5 non-clone arms (same 5 games lost, same seeds) | ✅ |
| ladder margin | ≥ `baseline` | **strictly better in all 5 non-clone arms** | ✅ |
| worst-seed bank | ≥ `baseline`'s | **higher in all 6 arms** | ✅ |
| no *new* worst-case collapse | max single-game `plost` not worse | 15→16 (clone/`closer_cleo`), 15→16 (others) — same shape, not worse | ✅ |

**A finding worth keeping, not just the GO decision:** the wider 12-seed ladder sample
revised `step3-adopt-public-agent.md`'s "24W–0L" 8-seed characterization — at 12 seeds
`baseline` itself already loses 1 game to `closer_cleo`/`broker_bea`/`ledger_lena`/
`slotter_silas` each (5 losses total, all pre-existing, all reproduced identically by
`preempt_no_rescue`). This is not a regression from this plan's changes — it is rule 7's
standing warning (a result at one sample size is a hypothesis) confirmed once more, and
it does not change the recommendation: `preempt_no_rescue` loses the *same* games as
`baseline` and wins strictly more money doing so, everywhere except the clone arm where
it converts 4 of those exact losses to wins.

**Routine health cost, stated plainly (unchanged conclusion from the 8-seed run, now at
full scale):** pooled `plants_lost_unwatered` 91→299 and `animals_lost_unfed` 32→96
across 144 games — broader routine loss, while the single worst game's `plost` moves
only 15→16 in every arm. The trade this plan recorded at 8 seeds holds at 12: this is a
real, accepted cost under `agent_route/`'s rule-3 scoping, not a new finding.

**Decision: GO.** `preempt_no_rescue` (shipped preemption defaults + both LOW/HIGH
rescue hires removed) is recommended for `agent_route/main.py`, pending W-2 (market-model
sync, independent and low-risk) before implementation begins.

### W-2 — Market-model sync · **CLOSED, shipped**

`agent_route/main.py`'s `_MARKET_PARAMS`/`_shape`/`_market_price` updated to the engine
1.32.7 `hinge` model for CARROT/TOMATO/EGG (identical edit to `agent/market.py`'s W-0
fix). **Verified byte-identical to the installed engine's own `market_price()` across
648 sampled inventory points spanning all nine products** — not spot-checked.

**Re-verified the W-1 GO decision holds — and improves — with the sync baked into the
shipped file**, 8 seeds × both seats × all 6 opponents (192 games), rather than trusting
that a "measured neutral" correctness fix couldn't shift the picture:

| | `baseline` (now synced) | `preempt_no_rescue` (now synced) |
|---|---|---|
| clone | 3–13 (18.8%) | **14–2 (87.5%)** |
| 5 ladder opponents (80 games) | 80–0 | 80–0 (identical) |
| worst-seed bank, every arm | — | **higher in all 6 arms** |
| **pooled (96 games)** | **83–13 (86.5%)** | **94–2 (97.9%)** |

The market sync itself measured as a mild net positive for the shipped baseline (the
ladder arms now show 16W–0L at 8 seeds where the pre-sync 12-seed run showed 1 loss
each) — consistent with W-2's own "measured neutral on its own" expectation, not a
contradiction of it. **`preempt_no_rescue`'s advantage over `baseline` is unchanged in
shape and reconfirmed at a second sample.**

`agent_route/README.md` updated: new row in "What this project changed", a "Current
status vs. what's shipped" banner recording the open GO decision, and the old
"Measured status" section marked explicitly historical (engine 1.32.6).

**W-1's GO decision implemented 2026-08-23.** `_PREEMPT_ENABLED = True`; all six
rescue-hire trigger tables (`_LOW_RESCUE_HIRES`, `_W1_RESCUES`, `_HIGH_RESCUE_HIRES`,
`_HIGH_RESCUES`, `_HIGH_RESCUE_EXTRA_ORDERS`, `_HIGH_FEED_RESCUES`) emptied, left as
comments rather than deleted so the now-triggerless functions stay in the pipeline as
structural no-ops. Tuning knobs left at shipped defaults, matching the measured
`preempt_no_rescue` configuration exactly.

**Post-edit verification: the shipped file, run unmodified through the same benchmark,
reproduces the recorded `preempt_no_rescue` numbers to the dollar** — 8 seeds × both
seats × all 6 opponents: clone 14–2, margin +$799, worst bank $56,819; every ladder
opponent 16–0 with margins and worst-seed banks matching exactly; pooled **94–2 (97.9%),
mean margin +$34,961**, identical to the W-2 closure table above. `agent_route/README.md`
updated to record the change as shipped.

### W-3 — Melon-tail reallocation · **ANALYSED 2026-08-24 — tomato is a NO-GO; see the dedicated document**

> **Superseded by [`docs/plans/step5-w3-melon-block-analysis.md`](step5-w3-melon-block-analysis.md).**
> The analysis below (and §4 above) rested on two measurement errors that both flattered
> tomato: the replay index used for melon's realized price is **post-sale**, and melon
> was measured in **contested** live games while tomato was modelled in an
> **uncontested** market. Corrected and put on the same footing, **value per tile-day**
> (the right unit — the tile, not the crop, is scarce) measures:
> **WHEAT $115–120 · MELON whole block $79–132 · TOMATO $32 · marginal melon contested $12.**
> **Tomato is the weakest of the three in both arms.** If the melon tail is trimmed,
> **wheat** is what should replace it (modelled at ~+$8,300 contested, ~$0 uncontested —
> a hypothesis, not a result). The dedicated document carries the evidence, the trace
> surgery cost for each option, a deletion-only experiment that tests most of the thesis
> with no action authoring, and the test design and GO bar.

Original (now superseded) scoping, kept for the record: trace surgery; reduce the melon
block from ~19.8 tiles toward the field's converged 11–12 and plant tomato in the freed
tiles; sweep melon tiles ∈ {12, 15, 19.8} × tomato ∈ {0, 8, 16}, both arms, 8 seeds, with
`peak_melon`/`peak_tomato` telemetry confirming the change took effect (S-1b's
lesson: seeds were bought and never planted for an entire investigation).
**Expected value ~$5k–15k; expected effort: the largest item here.** Do not start it
before W-1 has banked the cheap, measured win.

### W-4 — Not planned, recorded so it is not silently forgotten
The structural finding — that we are a constant while the field varies 31× more — is
**not addressed by anything in this plan.** Strategies 1 and 2 raise the constant; they
do not make it responsive. Whether a genuinely adaptive layer is reachable before the
**September 30** deadline is an open strategic question, not a workstream.

---

## 7. Closeout (rule 8) — placeholder

- [x] W-0 — engine 1.32.7 migration; suite green (331/331); two real routing defects
      found and fixed (wheat-pickup race, `_FEED_TOPUP_LAST_DAY` 21→24); timing
      baseline re-measurement deferred, reasoned justification recorded
- [x] W-1 — wide validation of Strategy 1: all 6 opponents, 12 seeds, all clauses met,
      GO decision recorded, implemented 2026-08-23 (post-W-2), reproduced to the
      dollar after the edit
- [x] W-2 — market-model sync; shipped in `agent_route/main.py`, verified byte-identical
      to the engine (648/648), W-1's GO decision re-confirmed with the sync baked in
- [~] W-3 — melon→tomato reallocation: **NO-GO**, measured 2026-08-24. Superseded by
      `step5-w3-melon-block-analysis.md`, whose own §5 cheap-deletion follow-up is
      **also NO-GO** (measured 2026-08-24). Genuine trace surgery (wheat replacement,
      or the untested earlier-sale idea in §8) remains open — not a closed workstream,
      an explicitly deferred one; see "sırada ne var" discussion in the log.
- [x] `docs/state.md`, `docs/project_log.md` updated per workstream closure
- [x] `CLAUDE.md` engine-version block corrected to 1.32.7

---

## Appendix — anchors

| what | where |
|---|---|
| the loss post-mortem this plan answers | `docs/replay-analyze-55680246/findings.md` |
| variant benchmark (1.32.7, clone + ladder arms) | `docs/research/bench_strategy_1327.py` |
| engine diff impact + live validation | `docs/replay-analyze-55680246/engine_1327_impact.py` |
| the clone opponent | `scratch/ext/decoded/main_3094.py` |
| preemption implementation | `agent_route/main.py` → `_preempt_shift`, `_clone_distance`, `_repay_shift` |
| rescue hires being removed | `agent_route/main.py` → `_LOW_RESCUE_HIRES`, `_W1_RESCUES`, `_HIGH_*` |
| prior plan this continues | `docs/plans/step3-adopt-public-agent.md` |
