# `agent_route/` — the route-executor submission candidate

**This directory contains adopted third-party code, hardened by this project. It is not
this project's own agent.** The project's own heuristic agent remains at the repository
root (`main.py` + `agent/`) and is untouched by anything here.

`main.py` in this directory is a complete, self-contained Kaggle submission on its own —
no imports from `agent/`, no other files needed.

---

## Provenance

| | |
|---|---|
| **Source** | Kaggle notebook `salemali7/3094-score-kaggriculture` |
| **How obtained** | Public Kaggle notebook, `kernel-metadata.json` names `competition_sources: ["kaggriculture"]`, `is_private: false` |
| **How decoded** | Pure regex string-extraction of the notebook's base64 literal, then `base64.b64decode`. **No `exec`/`compile` of downloaded code at any point during decoding.** |
| **Integrity** | `sha256 = d39dba50793d9777c990347443bf0c481c78adaea86055f6f6b0600dcfcd9f2e`, verified byte-for-byte against the notebook's own `EXPECTED_MAIN_SHA` |
| **Pristine copy** | `scratch/ext/decoded/main_3094.py` — never edited, kept so the hash chain above stays checkable |
| **Original `__version__`** | `E279-V17-demand-dominance-MoE` |

### Second source — the route tables (added 2026-08-26)

**The action tables are no longer the ones that shipped with the source above.** They were
replaced with the *current* build of the same route family, taken from a different public
notebook. Recorded here because the absence of exactly this record is what let us run a
stale build without noticing — see `docs/analyzes/route-dna-2026-08-26.md`.

| | |
|---|---|
| **Source** | Kaggle notebook `raykkretzschmar/kaggriculture-rank-your-agent` |
| **Notebook sha256** | `f326ef39b52ca868b1aabc36a8787efad03740d00bf84cd717766e2983fc281e` (the downloaded `.ipynb`) |
| **How decoded** | Regex extraction of the notebook's `SUBMISSION_B85` literal → `base64.b85decode` → `zlib.decompress` → regex extraction of the named table literals → `b85decode`/`zlib`/`json.loads`. **Decoded as data only; nothing from it is ever `exec`'d, `compile`'d or imported.** |
| **Integrity** | Decoded payload `sha256 = 6c709f6d3ce6cf221a9495de7e716fcd1b660e3bbc8ee5679b63233d0265a812`, matching **byte-for-byte** the notebook's own declared *"Selected source SHA-256"*. Independently computed here, not copied from the notebook. |
| **Tables taken** | `_ACTIONS_10C4S_3Q` → our `_E279_LOW_ACTIONS` (`sha256 60cd665c…`, 719 turns) · `_ACTIONS_6C12S_4Q_FIRST_YARN` → our `_E279_HIGH_ACTIONS` (`sha256 64e81ecf…`, 719 turns) |
| **Not taken** | `_ACTIONS_8C6S_3Q`, `_ACTIONS_6C8S_3Q`, `_ACTIONS_6C12S_4Q_SECOND_YARN`, and five `_LEGACY_*` tables — all measured and all worse for us (see below) |
| **Companions verified** | `_V17_R5_MARKETS` and `_V17_MD_MARKETS` are **byte-identical** between that notebook and this file, so no companion swap was needed. Checked, not assumed — a half-swapped package is the failure mode `CLAUDE.md` rule 10 exists for. |

> ## ⚠ REVERTED 2026-08-26 — the tables below are NO LONGER SHIPPED
>
> Submission `55784274` ran this upgrade and scored **1279.7**, against 1657–1727 for the
> three route-executor submissions before it. The upgrade is **not defective** — it is a
> coherent package that counters melon-LIGHT opponents well. It was shipped into a field
> where **72% of our matchups are melon-HEAVY**, which is the half it loses to. The
> previously shipped pair is restored; this section is kept as the provenance record for
> the tables and for how the decision was made and unmade.
>
> Diagnosis: [`rps-cycle-and-the-55784274-drop-2026-08-26.md`](../docs/analyzes/rps-cycle-and-the-55784274-drop-2026-08-26.md).
> Bench rebuild and the evidence for reverting:
> [`w1-field-bench-2026-08-26.md`](../docs/analyzes/w1-field-bench-2026-08-26.md).
>
> **Why the 16W–0L below did not predict live:** it is self-play against our OWN route
> family, and family opponents are measured to rank these two builds the OPPOSITE way
> from every external opponent (4/4 vs 9/9) and from live. The four external reference
> agents in that same measurement all showed margin FALLING (−$2,132 … −$2,965) and were
> dismissed as "margin buys nothing once the game is won". That was the wrong call, and
> the signal that would have prevented this was already in the table.

**What changed in behaviour:** melon 20 → 12 tiles, strawberry 34 → 42, wheat bought
522 → 487, wheat planted 127 → 125, carrot 6 → 5 (LOW); HIGH moves to the same portfolio
at 4 quadrants. Our own guard layer, selector and all local hardening are unchanged.

**Why these two and not the others** — measured, 120 episodes, RNG-matched with a 100%
shop-draw integrity check, self-play against the previously-shipped build:

| pairing | self-play record | margin |
|---|---|---:|
| **`10C4S_3Q` + `6C12S_4Q_FIRST_YARN`** (adopted) | **12W-0L** | **+$2,313** |
| `10C4S_3Q` + `6C12S_4Q_SECOND_YARN` | 10W-2L | +$1,709 |
| ours + `6C12S_4Q_FIRST_YARN` (HIGH only) | 1W-3L-8T | −$2,180 |
| `6C8S_3Q` + `6C12S_4Q_FIRST_YARN` | 6W-6L | −$4,488 |

Full result and the 192-episode confirmation:
`docs/analyzes/route-table-upgrade-2026-08-26.md`.

## Rules basis

Competition rules **§6b**: publicly shared Competition Code, shared on Kaggle's own
notebooks/forum associated with the competition, is *deemed licensed under an OSI-approved
license that in no event limits commercial use*, by the act of sharing. **§6c** permits
using OSI-licensed open source in a submission. This artifact meets both.

**Both sources are of this kind** — `salemali7/3094-score-kaggriculture` and
`raykkretzschmar/kaggriculture-rank-your-agent` are public Kaggle notebooks shared on the
competition, so §6b applies to each identically.

**Explicitly excluded and NOT used here:** the `raykkretzschmar/kaggriculture-reference-agents`
dataset's base85 `_TRACE` blob. Its own `NOTICE` disclaims single-team authorship and the
ability to license it, so §6b's "you are deemed to have licensed" mechanism has no
identifiable licensor to operate on. That ruling is unchanged from
`docs/analyzes/external-meta-analysis-2026-08-20.md` §11. The reference agents are used
**only as benchmark opponents**, never as a source of shipped behaviour.

## What this project changed

Every modification is commented in place. In pipeline order:

| change | why | evidence |
|---|---|---|
| `gc.disable()` | The worst-turn timing figure was a CPython GC-pause artifact, not algorithmic cost. Dropped worst turn across 12 seeds from 104.10 ms to 1.54 ms. | `docs/research/bench_3094_timing.py` |
| `_inject_rescue_hires`, `_w1_static_rescue`, `_high_rescue`, `_high_feed_rescue` — **REMOVED 2026-08-23** | Added, then removed once live replays showed why: against a genuine clone (another team running this same public notebook), these rescues' own cost is the *only* difference between the two sides — 0W–7L against 6 such opponents, 3 losses decided by exactly this cost. Every trigger table (`_LOW_RESCUE_HIRES`, `_W1_RESCUES`, `_HIGH_RESCUE_HIRES`, `_HIGH_RESCUES`, `_HIGH_RESCUE_EXTRA_ORDERS`, `_HIGH_FEED_RESCUES`) is now empty, left as comments in place rather than deleted; the functions stay in the pipeline as structural no-ops. See `_PREEMPT_ENABLED` below — removing this cost only reaches a *tie* against a clone; the win comes from the row below. | `docs/plans/step4-beat-the-field.md` §W-1, `docs/replay-analyze-55680246/findings.md` §2 |
| `_orphan_guard` | Repairs the structural hand-index-shift defect: a failed hire shifts every later hand index that day, so the recorded script drives the wrong hands. Detects the shortfall via the engine's own `hires_today` and repairs only provably-misaddressed hands. | plan §W-4 side-finding |
| stderr logging on both exception fallbacks | The original's fallbacks were silent; a live failure would be undebuggable. Matches root `main.py`'s own rule. | plan §W-3 |
| `_MARKET_PARAMS`/`_shape`/`_market_price` synced to engine 1.32.7's `hinge` scarcity curve for CARROT/TOMATO/EGG | This file carried its own copy of the market model, still shaped for 1.32.6 (`log`/`linear`). `_impact_score` (the sell-slot ranking) misprices exactly the three products the live engine repriced. Verified byte-identical to the installed engine's `market_price()` across 648 sampled inventory points, all nine products. | `docs/plans/step4-beat-the-field.md` §W-2 |
| `_PREEMPT_ENABLED`: `False` → **`True` (2026-08-23)** | Shipped disabled originally because it never fired against any opponent tested at the time — none was a clone. The live field contains six. Combined with removing the rescue-hire cost above (neither alone is enough — cost-removal alone only ties a clone, and preemption alone with the cost still paid is worse than doing nothing), clone win rate goes 16.7% → 87.5%; every ladder opponent's win/loss is unchanged with strictly better margin and worst-seed bank, confirmed at two independent sample sizes (12 seeds pre-market-sync, 8 seeds post-). Tuning knobs (`_PREEMPT_FRACTION` etc.) left at their shipped defaults — a tuned sweep added only $81 of margin over defaults, inside noise, and was not adopted. | `docs/plans/step4-beat-the-field.md` §3, §W-1, §W-2 |

## Current status (2026-08-23)

**W-1's GO decision is implemented.** `_PREEMPT_ENABLED = True`; every rescue-hire
trigger table is empty. Verified after the edit: the shipped file, run through the same
benchmark unmodified, reproduces the previously-recorded `preempt_no_rescue` numbers —
clone **87.5%** (was 16.7%; 21W–3L / 24 at 12 seeds), every ladder opponent's win/loss
unchanged with a strictly better worst-seed bank in all six arms, pooled **95.1%–97.9%**
across the two independently re-verified sample sizes. Full evidence:
`docs/plans/step4-beat-the-field.md` §3, §W-1, §W-2 (supersedes the "Measured status"
section below wherever they conflict — that section is now doubly historical, both for
the pre-migration engine and the pre-this-change code).

## Measured status (historical — engine 1.32.6, and before this change; see above for current data)

Engine 1.32.6, `episodeSteps=720`, `townCenterSellInterval=24`. **The live competition
now runs 1.32.7** (migrated 2026-08-22,
`docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md`) — the figures below are
kept as the historical record of what W-1 through W-5 of the original adoption plan
measured, not a current snapshot.

- **Reference ladder: 24W–0L** (4 seeds × 2 seats × 3 opponents)
- **vs `starter`, 8 seeds:** $123k–$198k, all far past the $25,000 gate
- **Health, 30 seeds vs `starter`/ladder:** 25/30 fully clean; the rest carry known,
  documented residue
- **Timing:** worst turn 1.54 ms local → ~12 ms at this project's 8× Kaggle derate
  assumption (the derate itself remains unverified against real hardware)
- **Known open:** loses head-to-head to the *raw* notebook (3W–21L, −$575) — a clone match
  has no variance, so any net cost loses consistently. See the plan's §W-4 side-finding.

## Full record

`docs/plans/step3-adopt-public-agent.md` — every workstream, every failed attempt, and
every measurement behind the historical table above (engine 1.32.6, pre-submission).

`docs/plans/step4-beat-the-field.md` — the live-replay post-mortem of the submitted
build, the engine 1.32.7 migration, and the current GO decision described above.
