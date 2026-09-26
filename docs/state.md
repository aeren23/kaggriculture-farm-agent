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

## 2. Slot plan (user decision 2026-09-26): one slot = the best current public agent (medal), the other = TOPRAK (or a medal A/B)

Live 09-26 23:40: **cha22 (56566703) 2121 = rank 1125 of 10,054 (top 11.2%)**, 143 episodes, W59 L54 T30, drifting down
(2193 -> 2121). Cut-offs: top 10% 2160, top 5% 2372, rank 100 2639. TOPRAK v2.1 725.8 (69 eps), v2.0 720.9 (inactive).

**Why cha22 is pinned:** 14 of its last 36 opponents (>=1900) are copies of cha22 itself (0W/4L/10T), ~44% incl. variants; a
mirror is a tie/coin flip. Full analysis: `docs/analyzes/live-field-and-public-agents-2026-09-27.md`.

**Ready, not submitted: `build/cha22_eagerS_submission.py`** (cha22 main.py + market-only layer `eager:STRAWBERRY:0`, sha256
`c3f23216e0cc8d128595726675fbf5161f606aa635de8c547145ad712f17647b`, presubmit ALL PASS): beats a plain cha22 in 28/40
mirror games (+$152), ties plain cha22 vs ten other public agents (62/88 each). Expected ~+60 rating if the clone share
holds; needs ~100 live games to see. TOPRAK can be the LAST submission on 09-30 (best-of-two leaderboard).

TOPRAK: crew productivity is the ceiling (see below); hill-climb of policy numbers plateaued (3 accepts / 72 evals, +$3.6k on
train, unvalidated, not adopted).

TOPRAK vs cha22, exact ledger (12 pinned seeds): bank $88.0k vs $121.1k (0/12). Gap by line: strawberry -$13.3k,
melon -$7.1k, milk -$5.1k, wool -$3.9k, carrot -$2.0k, fertilizer -$2.0k; wheat revenue -$22.7k but they also BUY $22.5k of
wheat (net ~-$4.6k).

**Diagnosis (09-26): TOPRAK's ceiling is crew productivity, not cash and not portfolio.**
* Extra starting cash does not help: vs the pass bot TOPRAK banks $149k with $3k, $150k with $6k, $155k with $12k; with the
  purchase gates also lowered (land day 3, strawberries from day 0, herd 17 by day 6) $148k / $155k / $160k. cha22 banks $183k
  vs pass with $3k. So the opening is not money-starved after the plan's gates; the farm is throughput-bound.
* Same revenue per productive action (~$50) but cha22 does ~27% more of them: on days 12+ its hands work 50.3% of unit-turns
  (MOVE 43.8%, PASS 5.9%) against TOPRAK's 45.0% (MOVE 51.8%, PASS 3.2%); 11.5 vs 10.2 work actions and 6.0 vs 5.3 distinct
  tiles per unit-day, both ~1.9 actions per tile visit. Both crews walk 55-70% of the first hours (hands respawn at the shed).
* Live (123 TOPRAK episodes): vs opponents rated 600-700 TOPRAK wins 80% (+$16.7k median), 700-800 33% (-$5.4k), 800-1000 22%
  (-$25.4k): a true rating ~720-750, consistent with 720. Low-bank tails are mostly poor shop draws that hurt both farms.
* Tried and rejected against cha22 (margin, 12 pinned seeds, base -$33.1k): melon delivery before kept jobs -$0.5k..-$0.7k;
  selling fertilizer until day 13/16 +$0.5k/-$0.1k; two-step lookahead dispatch -$0.6k..-$1.6k; cow-heavy fixed herd -$5.5k;
  no geese +$0.3k. Nothing beats noise: parameter/heuristic tuning has plateaued near -$33k.
* The team's leaderboard shows only its best bot (spec sec. 4), so the second slot is a free option: TOPRAK cannot lower cha22's
  standing, and a second strong public agent would only add a second noisy draw of the same rating.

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
