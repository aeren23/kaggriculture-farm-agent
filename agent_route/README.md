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

## Rules basis

Competition rules **§6b**: publicly shared Competition Code, shared on Kaggle's own
notebooks/forum associated with the competition, is *deemed licensed under an OSI-approved
license that in no event limits commercial use*, by the act of sharing. **§6c** permits
using OSI-licensed open source in a submission. This artifact meets both.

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
