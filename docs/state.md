# Project State

> Overwritten on each update - reflects current status only, not history.
> For the historical record see `docs/project_log.md`. **Current plan:**
> `docs/plans-2/step18-own-agent-strategy.md` (own agent v2 "TOPRAK"); technical design
> `docs/architecture/agent-v2-design.md`; measurement infrastructure `docs/plans-2/step17-the-bench-is-the-live-game.md`.

**Last updated:** 2026-09-23 (end of day 1)

---

## 1. Decision (user, 2026-09-23)

The final submissions will be **our own agent**. Public packages are opponents, measurement material and a
knowledge source — not what we ship at the deadline. Code deadline 2026-09-30 23:59 UTC (target 12:00 UTC).

## 2. Live now (active pair = the two latest submissions)

| submission | build | live 09-24 00:00 | note |
|---|---|---:|---|
| 56487501 | TOPRAK v2.0 (`build/toprak_v20.tar.gz`) | 710 | 35 eps, 19W-15L-1T, bank median $101k (p10 73k) vs opp ~550-815; ~2 games/hour |
| 56475610 | dmitrii 09-22 (public) | 2450 | the next submission evicts it |

**Ready, not submitted: TOPRAK v2.1 (`build/toprak_v21.tar.gz`, sha256 f2f3f061...).** Head-to-head vs v2.0:
13/16 wins, mean margin +$8.7k (16 pinned seeds). Margin vs tetsu_new −$45.4k → −$38.3k and vs dmitrii
−$45.7k → −$38.1k (12 pinned seeds each, 11/12 better vs dmitrii). presubmit ALL PASS; tested from a clean
directory and a foreign cwd (loads its own `agent2`). Changes: herd forecast maximises the margin
(`MARGIN_WEIGHT` 1.0), seeds bought for tiles that free up today (`SEED_PREBUY`), animals placed at once
(`V_PLACE` 600), and an entry file that always loads the package next to it.

Top segment data does **not** need a high-rated slot: `tools/corpus/ladder_crawl.py` reaches the top from any
submission (see `docs/analyzes/top-segment-strategies-2026-09-23.md`). Kaggle's ListEpisodes rate-limits hard
(HTTP 429 for hours after a burst) — crawl at >=3 s per call.

## 3. Agent v2 "TOPRAK" — where it stands (09-23, end of day 1)

**Package ready, not yet submitted:** `build/toprak_v20.tar.gz` (19.7 KB; `main.py` at the root + `agent2/`).
`presubmit_check.py`: ALL CHECKS PASS (random/starter 5/5, 8 ms/step mean). Extracted and re-run clean.

Ladder, closed loop, 8 seeds, one seat (seats are symmetric), shop draw pinned (`agent2_kpi.pin_town`):

| opponent | W/8 | our median bank | theirs |
|---|---:|---:|---:|
| pass (solo) | 8 | $147,460 | $3,000 |
| our v1 (`main.py`) | 8 | $134,474 | $50,596 |
| TOPRAK mirror | — | $109,690 | $109,690 |
| dmitrii 09-22 / guru v4 / flexonafft (one route family) | 0 | ~$91k | ~$141k |
| tetsu_new (12 seeds) | 0 | mean $83.2k | mean ~$135k |

vs tetsu_new the mean bank went **$63.0k → $83.2k** today on the same 12 pinned seeds, one measured change at a
time: market-forecast herd split (+$6.9k, 10/12 seeds), distance-first dispatch (+$3.3k), herder/field zones
(+$4.4k, 10/12), spawn provisioning of wheat/fertilizer (+$7.5k, 12/12). Measured and removed as losers: melon
beds next to the shed (−$3.7k), extra animals past the plan (−$9.0k / −$2.1k), delivery rush for melon (−$4.5k).

**Since v2.0 (not yet submitted):** herd forecast maximises our revenue minus the opponent's
(`MARGIN_WEIGHT` 1.0): margin vs tetsu_new −$45.4k → −$41.1k (12 pinned seeds, 10/12 better). Benches now
report margins (`agent2_ablate.py`), the win-rate metric. Top-segment practices tested on TOPRAK and rejected
(crew cannot absorb the extra work): wheat fertilizing at age 2, land on days 6/9, harvest/delivery time
value, strawberry seeds before animals.

**Top segment (130 verified games, both seats >=2950):** same board as everyone (8 cows/5 sheep/2 geese,
150 wheat, 31 strawberry, 12 melon), herd follows the town (corr +0.84 cows vs dairy shops), and inside a game
the winner harvests more milk/wheat/strawberry and sells wool/melon/strawberry dearer. Their crew does
~3,700 productive unit-actions to our ~2,900 on the same unit-turns (walking 44% vs 51%) — the main gap.

**Remaining gap to tetsu_new (12 pinned seeds, `tools/bench/ledger_gap.py`):** wool −$17k (5.8 sheep vs 9),
strawberry −$16k (4.3 units/bed vs 7.5), milk −$13k (3.8 cows vs 6.5), melon −$7.7k ($170/u vs $241: they
sell first on day 10), wheat net −$5.8k, carrot −$3.7k, fertilizer −$2.8k; eggs +$5.5k.

**G0 status:** no-ops ~2.4/episode (≤5 ✓), no errors, no timeouts; plant losses to thirst ~4-6/episode
(✗ — part of the KPI's "unwatered" count is strawberry beds dying after their last production).

## 4. Plan (step18 §7)

| day | deliverable | gate |
|---|---|---|
| 09-23 | `agent2/` skeleton, engine model, crew scheduler v0, herd-first opening | G0 (solo: 0 losses, ≤5 no-ops) |
| 09-24 | board planner v1 + market v1 → **v2.0 live** | G1 (bank ≥$60k vs tetsu_new) |
| 09-25 | live analysis #1, economy tuning → v2.1 live (v2.0/v2.1 concurrent A/B) | G2 (≥30% vs tetsu_new) |
| 09-26 | market v2: rival sale inference, projection, queue order → v2.2 | G3 attempt (≥50% vs tetsu_new) |
| 09-27 | niche portfolio (supply-demand projection), parameter search → v2.3 | |
| 09-28 | robustness + live fixes → v2.4 | |
| 09-29 | final tuning, decision gate for the final pair | |
| 09-30 | final submissions by 12:00 UTC | |

## 5. Standing gates and traps

* A submission's agent is its last callable (`kaggle_environments.agent.get_last_callable`).
* Sale-timing changes are decided by closed-loop duels (`tools/bench/duel_fast.py`), never by the replay bench.
* Compare only concurrent submissions live, on common opponents.
* Large data scans run outside the OneDrive-synced directory; after `TaskStop` on a bash loop, kill the tree.
* CLAUDE.md rule 3 (defensive checks, zero silent no-ops) applies fully to `agent2/`.
