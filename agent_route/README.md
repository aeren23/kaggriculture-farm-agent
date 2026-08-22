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
| `_inject_rescue_hires` | Adds this project's rescue `HIRE` orders at runtime **only when the farm can afford them**. The import-time version cost 2W–22L against the raw notebook; cash-gating cut the margin from −$4,051 to −$575. | `bench_3094_scope_sweep.py`, plan §W-4 |
| `_w1_static_rescue` | Fixes three LOW-expert forgotten tiles. | plan §W-1c / §W-3 |
| `_high_rescue`, `_high_feed_rescue` | Fixes the HIGH-expert path's 8 deterministic forgotten tiles and its 4-sheep mass death. | plan §W-1d |
| `_orphan_guard` | Repairs the structural hand-index-shift defect: a failed hire shifts every later hand index that day, so the recorded script drives the wrong hands. Detects the shortfall via the engine's own `hires_today` and repairs only provably-misaddressed hands. | plan §W-4 side-finding |
| stderr logging on both exception fallbacks | The original's fallbacks were silent; a live failure would be undebuggable. Matches root `main.py`'s own rule. | plan §W-3 |

`_PREEMPT_ENABLED` remains **`False`**, as shipped in the original — measured and found not
worth enabling (never fires against a real opponent). See plan §W-4.

## Measured status

Engine 1.32.6, `episodeSteps=720`, `townCenterSellInterval=24`.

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
every measurement behind the table above.
