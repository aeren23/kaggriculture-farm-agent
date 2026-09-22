# Project State

> Overwritten on each update - reflects current status only, not history.
> For the historical record see `docs/project_log.md`. **Current plan:**
> `docs/plans-2/step18-own-agent-strategy.md` (own agent v2 "TOPRAK"); technical design
> `docs/architecture/agent-v2-design.md`; measurement infrastructure `docs/plans-2/step17-the-bench-is-the-live-game.md`.

**Last updated:** 2026-09-23

---

## 1. Decision (user, 2026-09-23)

The final submissions will be **our own agent**. Public packages are opponents, measurement material and a
knowledge source — not what we ship at the deadline. Code deadline 2026-09-30 23:59 UTC (target 12:00 UTC).

## 2. Live now

| submission | build | note |
|---|---|---|
| 56439183 | tetsu_new | control; decaying (2462.9 displayed) |
| (new, 09-23) | dmitrii 09-22 (`build/dmitrii_0922_submission.py`) | submitted by the user; its games feed our analysis until our own v2 takes both slots |

## 3. Starting point of our own agent (measured 09-23)

* v1 (`main.py` + `agent/`) vs dmitrii and tetsu_new in closed-loop duels: **0-16**, bank **$32.7k** vs **$152k**.
* Enlarging only v1's intent made it worse ($20.5k/$16.6k/$11.7k): cash crater days 1-9 (seed before herd),
  first cow on day 12, wheat harvested at age 2, **productive unit-actions 23% (PASS 35%)** vs dmitrii's 48% (9%).
* Target anatomy (dmitrii, 158 real games, median): revenue ~$130k (strawberry 25.2k, wool 17.1k, fertilizer 15.2k,
  melon 14.3k, wheat 14.1k, milk 13.9k), bank ~$96k; opening: 2 cows + 2 sheep on day 0, fertilizer income from
  day 1, 16 animals by day 10, land days 6 and 9-11, board 100% occupied.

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
