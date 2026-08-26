# W-1 — a ladder that can see the RPS cycle

**Created:** 2026-08-26 · **Author:** Claude Code
**Plan:** [`step10-rps-response.md`](../plans/step10-rps-response.md) §W-1 · **Premise:**
[`rps-cycle-and-the-55784274-drop-2026-08-26.md`](rps-cycle-and-the-55784274-drop-2026-08-26.md)

**Status: built and smoke-tested; validation run in progress.** Nothing may ship on this
bench until the §4 gate passes.

---

## 1. What was wrong with the old ladder, precisely

Two independent defects, both of which the upgrade's 16W–0L result passed straight
through:

**Saturation.** We beat `broker_bea`, `closer_cleo`, `ledger_lena` and `slotter_silas` by
**$18k–21k**. Win rate is pegged at 100% there, so it carries no information, and the
margin regressions the upgrade *did* record (−$2,132 … −$2,965) were dismissed with
*"margin buys nothing once the game is won."* The live melon-heavy population sits at
**+$594 mean margin**. The same −$2,500 that is invisible at +$20,000 flips roughly a
fifth of the games that actually decide our rating.

**One cell of a matrix.** `clone` and `baseline` are both our own route family, so
self-play asked "does the new build beat the old one" — and the answer (yes, 16–0) says
nothing about a field that is 72% melon-heavy. Non-transitivity is the game's structure
here, not an anomaly.

Note what was *not* wrong: ladder profiling
([`profile_local_opponents.py`](../research/profile_local_opponents.py)) shows **5 of 6
opponents are melon-heavy** (clone 19.3, broker_bea 21.0, closer_cleo 26.0, ledger_lena
21.0, slotter_silas 21.0; `rancher_rita` is degenerate at 0 melon / $11.7k bank). The
opponent **type** was right. The opponent **strength** was wrong — the more insidious
failure, because the ladder looked representative.

## 2. The table inventory

[`profile_route_tables.py`](../research/profile_route_tables.py) decodes every table
available to us as **data only** and profiles its acreage. Fourteen tables, ten from the
source notebook:

| bucket | tables |
|---|---|
| **HEAVY** (melon 20 / straw 34) | `_ACTIONS` (3094 base — *our previously shipped LOW*), previously shipped HIGH (Kawashigi, from git), `_LEGACY_ACTIONS_10C4S_3Q`, `_LEGACY_ACTIONS_8C6S_3Q`, `_LEGACY_ACTIONS_6C8S_3Q`, `_LEGACY_ACTIONS_6C12S_4Q_SECOND_YARN`, **`_ACTIONS_6C12S_4Q_SECOND_YARN`** |
| **light** (melon 12 / straw 42) | `_ACTIONS_10C4S_3Q` (*shipped LOW now*), `_ACTIONS_6C12S_4Q_FIRST_YARN` (*shipped HIGH now*), `_ACTIONS_8C6S_3Q`, `_ACTIONS_6C8S_3Q`, `_LEGACY_ACTIONS_6C12S_4Q_FIRST_YARN` |

Three findings fall out of this that were not known before:

1. **`_ACTIONS_6C12S_4Q_SECOND_YARN` is the only current-generation, melon-HEAVY,
   4-quadrant table in the family.** Given that HIGH is our strongest arm and the field
   is melon-heavy, it is the most interesting untried HIGH candidate. Carried into the
   bench as `new_low_second_yarn`.
2. **No table in the family replants melon.** Every one is a flat 12 or 20 plantings.
   The field's 1.41× replant turnover (17.4 plantings on 12.4 peak tiles) is *not*
   reachable from this notebook — **this closes the most hopeful branch of W-5 before it
   was started.**
3. **Correction to `route-dna-2026-08-26.md`.** That analysis stated our shipped LOW *was*
   `_LEGACY_ACTIONS_10C4S_3Q`. Hashing shows they are **different tables** — ours is the
   3094 notebook's own `_ACTIONS` (`d3df5b48…`, wheat 127, carrot 6) and the legacy table
   is `145636b3…` (wheat 123, carrot 6). They share a *profile*, not an identity. The
   `gen_old` candidate therefore restores `_ACTIONS`, not the legacy table, so the
   validation reproduces what actually shipped.

## 3. The new bench

[`bench_field.py`](../research/bench_field.py). Every opponent is a **coherent LOW+HIGH
pair from one generation** (rule 10 — no hand-mixed acreage), and every one is from the
route family, so parity is structural rather than hoped for.

| opponent | bucket | LOW / HIGH |
|---|---|---|
| `heavy_legacy_10c4s` | heavy | `_LEGACY_ACTIONS_10C4S_3Q` / `_LEGACY_…_SECOND_YARN` |
| `heavy_legacy_8c6s` | heavy | `_LEGACY_ACTIONS_8C6S_3Q` / same HIGH |
| `heavy_legacy_6c8s` | heavy | `_LEGACY_ACTIONS_6C8S_3Q` / same HIGH |
| `light_current_10c4s` | light | `_ACTIONS_10C4S_3Q` / `_ACTIONS_…_FIRST_YARN` |
| `light_current_8c6s` | light | `_ACTIONS_8C6S_3Q` / same HIGH |
| `light_current_6c8s` | light | `_ACTIONS_6C8S_3Q` / same HIGH |
| `clone` | heavy | the raw public notebook — an external check on the assembled heavies |

Candidates: `gen_old` (exact previously shipped pair), `gen_new` (shipped now), plus
`old_low_new_high`, `new_low_old_high` and `new_low_second_yarn` so the LOW and HIGH
decisions can be separated instead of assumed to move together.

**What it reports that the old bench did not:**

- a **parity gate** — any opponent beyond ±$10,000 mean margin is printed
  `UNINFORMATIVE` and dropped from the headline;
- **per-bucket win rate** on every candidate, never a pooled number (the post-mortem's §2
  shows the pooled number inverts the conclusion);
- a **composition-weighted headline** at both field mixes — the current band (72% heavy)
  and the top band (37% heavy) — because which build is better is decided by the mix;
- **shop-draw integrity** on every run, always RNG-matched, since every table swap moves
  tile occupancy.

**Pre-measurement checks, run before any episode counted.** All eleven builds were
confirmed to resolve to `kaggriculture_e283_agent` under the real
`get_last_callable`, and each was loaded and its LOW/HIGH melon acreage read back
(`gen_old` 20/20, `gen_new` 12/12, mixed pairs 20/12 and 12/20, opponents 20/20 and
12/12). Table overrides assign only to **existing** module names — a new top-level
callable would silently hijack the entry point.

Smoke test (1 seed, 2 opponents, 8 episodes): integrity 4/4 = 100%, all four cells inside
the parity gate, and `gen_new` vs `light_current_10c4s` returns a clean **0W–0L–2T tie**
— the correct mirror result, since those are the same tables.

## 4. The validation gate — this is what makes the bench trustworthy

Rule 6: a bench that cannot reproduce a result we already know must not be used to decide
one we do not. `--validate` runs both shipped generations and compares per-bucket win
rates against the live measurements:

| build | vs melon-heavy | vs melon-light | live source |
|---|---:|---:|---|
| `gen_old` | 62.0% | 37.9% | 55727292, n=50 / n=29 |
| `gen_new` | 41.0% | 50.0% | 55784274, n=39 / n=12 |

Gate: **worst deviation ≤ 10 percentage points**. Above that the bench prints
`BENCH NOT VALIDATED` and the correct response is to fix the bench, not to ship on it.

> **Stated in advance so it cannot be rationalised afterwards:** the `gen_new` vs
> melon-light live cell is 4 wins in 8 games and carries almost no information. If the
> bench misses on *that* cell alone, that is a weakness of the live sample rather than of
> the bench. A miss on `gen_old` vs melon-heavy (n=50) or `gen_new` vs melon-heavy (n=39)
> is a real failure and blocks W-2.

## 5. Result — the gate FAILED, and the failure is the finding

112 episodes, 4 seeds × 7 opponents × 2 candidates × 2 seats, shop-draw integrity
**56/56 = 100%**.

| build | bucket | bench | live | delta | |
|---|---|---:|---:|---:|---|
| `gen_old` | heavy | **100.0%** | 62.0% | +38.0pp | OUT OF BAND |
| `gen_old` | light | 16.7% | 37.9% | −21.2pp | OUT OF BAND |
| `gen_new` | heavy | **100.0%** | 41.0% | +59.0pp | OUT OF BAND |
| `gen_new` | light | 41.7% | 50.0% | −8.3pp | ok |

Worst deviation **59.0pp** against a 10pp gate. **BENCH NOT VALIDATED — nothing ships on
it.**

### 5.1 What actually broke: every melon-heavy opponent loses 100% of the time

Both builds went **8W–0L against all four heavy opponents** (24/24 each), including
`clone` — a genuine third-party build, not one we assembled. Live, the same two builds
win 62% and 41% in that bucket.

**The margin gate did not catch this, and that is a second, independent defect in the
bench itself:**

| matchup | record | mean margin | margin gate said |
|---|---|---:|---|
| `gen_old` vs `heavy_legacy_10c4s` | 8W–0L | +$1,685 | ok |
| `gen_old` vs `clone` | 8W–0L | +$1,735 | ok |
| `gen_new` vs `heavy_legacy_10c4s` | 8W–0L | +$3,465 | ok |

**Low margin is not low variance.** Two deterministic route executors on the same seed
produce a small but utterly reliable gap — the opponent is inside ±$10,000 and still
ranks nothing. The parity gate was built to stop saturation and it let the purest form
of saturation straight through.

**Fixed:** a `WIN_RATE_BAND` gate (15–85%) now drops any opponent every candidate beats
or loses to. Additionally, the composition-weighted headline is **suppressed** whenever a
bucket ranks all candidates identically — because in this very run it read
`gen_old 80.4% / gen_new 86.3%`, favouring `gen_new`, purely because the heavy bucket was
flat at 100% and the light bucket alone decided it. That is the *same shape of error*
that shipped 55784274, wearing the costume of a fix for it.

### 5.2 Why our own family cannot produce a melon-heavy sparring partner

The live melon-heavy population does not run our legacy tables. Behaviourally they are a
different animal: live melon-heavy opponents plant **194 tiles** and sell **488 wheat**,
where our legacy build sells ~1,214 wheat. They are ~39 different teams' agents that
happen to share a melon acreage — not older copies of us.

So the heavy bucket is unrepresentable from the route family, while the **light bucket is
well represented** — the live melon-light opponents plausibly *are* running these exact
current-build tables, which is why `gen_new`'s light cell lands within 8.3pp and the
light-bucket **ordering is correct in both** (`gen_new` > `gen_old`, bench 41.7% vs 16.7%,
live 50.0% vs 37.9%).

### 5.3 Status

**W-1 is half-achieved, and the half that failed is the half that matters most** — the
heavy bucket is 72% of our live matchups.

- Infrastructure: works (entry-point verification, RNG-matching, integrity, per-bucket
  reporting, both gates).
- **Light bucket: usable.** Validates on ordering, and within 8.3pp on the one cell with
  a live sample worth trusting.
- **Heavy bucket: not usable.** No opponent available to us discriminates.

## 6. No opponent available to us discriminates — three families tried

| opponent family | record vs both candidates | mean margin |
|---|---|---|
| our own legacy tables + `clone` (4) | 8W–0L | $1.7k – $11.6k |
| reference agents (4) | 6W–0L | $20k – $26k |
| **recorded live field opponents (5)** | 8W–0L | $23k – $40k |

Even a verbatim replay of a live opponent that beat us loses 100% locally. A bare
recorded stream cannot adapt to a different seed's town and market: the same agent that
banked $91k–$126k in its own episode banks ~$63k when replayed elsewhere. **The
melon-heavy bucket has no local win-rate proxy at all.**

The bench now says so out loud rather than reporting a number: it falls back to margin
ranking with an explicit caveat instead of pretending win rate ranked something.

## 7. The finding that redeems the exercise: provenance decides the sign

Grouping every melon-heavy margin measured today by where the opponent came from:

| opponent provenance | which candidate looks better | count |
|---|---|---|
| **our own route family** (3 legacy pairs + `clone`) | `gen_new` | **4 / 4** |
| external — reference agents | `gen_old` | **4 / 4** |
| external — recorded live opponents | `gen_old` | **5 / 5** |
| **LIVE, melon-heavy bucket** | **`gen_old`** (62.0% vs 41.0%) | n=50 / n=39 |

**Self-play against our own family inverts the answer, perfectly, 4/4 against 9/9.**

This is exactly how 55784274 shipped. The decision rested on self-play (16W–0L) plus
`clone` (+$1,694 → +$3,254) — both *family* — while four external reference agents in the
same table all pointed the other way (−$2,132 … −$2,965) and were dismissed as *"margin
buys nothing once the game is won."* **The correct signal was already in the upgrade's own
results table; it was read from the wrong rows.**

## 8. A second rule-6 trap, caught and now guarded against

A five-candidate run carrying **three different HIGH tables** produced results in exactly
two groups, split purely by LOW table and byte-identical inside each group. Cause: the
selector latches at step 168 on YARN_STORE, and seeds 7000/7001/7002 — the first three of
`DEFAULT_SEEDS`, i.e. exactly what `--seeds 3` uses — **all latch LOW**. The HIGH tables
were never read. That run measured nothing about HIGH.

| seed | shops at step 168 | arm |
|---|---|---|
| 7000, 7001, 7002, 1, 2, 5, 7, 19 | no YARN_STORE | low |
| 3 | ICE_CREAM_SHOP, YARN_STORE | low *(dominated rule)* |
| **7003, 11, 16** | YARN_STORE first or second | **high** |

3 of 12 seeds latch HIGH (25%, against 29% live). Fixed two ways: `--seed-list` for
explicit seeds, and `warn_if_could_not_vary()`, which flags any candidate pair whose
episodes come out byte-identical and names the HIGH-latching seeds in the warning.

## 9. Results on seeds that actually exercise HIGH

Seeds 7003/11/16, three external opponents, 90 episodes, integrity 18/18:

| candidate | LOW | HIGH | mean margin |
|---|---|---|---:|
| **`gen_old`** | melon-20 | melon-20 (Kawashigi) | **+$33,286** |
| `new_low_second_yarn` | melon-12 | melon-20 SECOND_YARN | +$20,521 |
| `gen_new` *(shipped)* | melon-12 | melon-12 | +$20,419 |
| `new_low_old_high` | melon-12 | melon-20 | +$19,335 |
| **`old_low_new_high`** | melon-20 | melon-12 | **−$49,900** |

### 9.1 Half-swapping the pair is catastrophic — rule 10 extends to the handoff

`old_low_new_high` collapses: mean −$49,900, worst −$137,639, and it is the **only
non-saturated cell in the entire day's work** (2W–4L, 33.3%).

Mechanism, read from the code rather than guessed: `_e279_selected_expert` returns `None`
until `step >= _E279_DECISION_STEP = 168`, so **days 0–6 always run the LOW table** and
HIGH takes over on day 7. The two tables share a **handoff joint**. A melon-20 LOW spends
six days building a 20-melon board; a melon-12 HIGH then inherits it expecting the
12-melon board its own generation would have built.

**`CLAUDE.md` rule 10 was written about cells inside one recorded table. This is the first
measured demonstration that the joint BETWEEN the two tables obeys it too.**

### 9.2 The coherent all-legacy alternative loses narrowly

`gen_old` is itself cross-source (3094-base LOW + Kawashigi HIGH), so the notebook's own
internally-derived legacy pair was tested as an alternative — 72 episodes across both
arms' seeds:

| candidate | mean margin | worst |
|---|---:|---:|
| `gen_old` | **+$33,018** | +$18,270 |
| `legacy_pair` | +$31,728 | +$15,029 |

`gen_old` wins on all three opponents, and it carries the decisive extra property: it is a
**proven live configuration** (1657–1727 across three submissions) where `legacy_pair` has
never run live.

## 10. W-1 outcome, and what it licenses

**Achieved:** a bench that refuses to produce a misleading number. It gates on win rate as
well as margin, suppresses the weighted headline when a bucket ranks nothing, separates
opponents by provenance and says which side has ever matched live, and flags comparisons
that could not have varied.

**Not achieved:** local win-rate discrimination in the melon-heavy bucket. No opponent
available to us can provide it.

**What that licenses for W-2:** margin ordering against *external* opponents, which agrees
with live on the one comparison where both exist, and is consistent across 8 external
opponents and both selector arms. It does **not** license absolute win-rate predictions.
Stated plainly: the bench can *rank*, not *calibrate*, and its ranking ability is
validated on exactly one live comparison.
