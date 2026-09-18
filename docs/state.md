# Project State

> Overwritten on each update - reflects current status only, not history.
> For the historical record see `docs/project_log.md`; for the current plan see
> `docs/plans-2/step16-build-the-instrument-then-the-agent.md`.

**Last updated:** 2026-09-19

---

## 1. Live standing

    rank 1143 / 9472     score 2287.8     top-10 cutoff 3016.3     11 days to deadline

| submission | build | live rating | episodes | note |
|---|---|---:|---:|---|
| 56236314 | v42 | **2602.5** | 204 | **our best ever**, frozen since 09-15 |
| 56251900 | v42 + front_run | 2562.3 | 180 | 70.3% at band 2400-2600 |
| 56263719 | v42 + fr + room_guard | 2139.3 | 106 | |
| 56278157 | v45 + fr + room_guard | 2282.2 | 346 | converged; 45.8% at the same band |
| 56332213 | v45 plain | ~2180 | 108 | flat at 108 episodes |

**Five submissions in six days, all adoption-driven, net −320 points from our own best.**
Bank health is clean throughout (p10 $70k-74k, zero crashed episodes) — this is not a
mechanical failure.

---

## 2. The finding that now governs everything: the bench is inverted

v45 was adopted on the strongest evidence this project had ever produced — **16-0-0 at
+$8,248** against our live v42, and it also passed the third-party gate added on 09-18
(+$10,610 against v41, where v42 scores +$704). Live it is much worse:

| | band 2400-2600 | win% | margin median |
|---|---:|---:|---:|
| v42 + front_run | n=74 | **70.3%** | +$509 |
| v45 + layers | n=166 | **45.8%** | -$26 |

Controlled for field drift by restricting to **the 29 opponent teams both builds played**:
51.6% against 39.4% (n=31/33). Same direction, same as the ratings.

> **A bench that cannot reproduce the ordering of our own live submissions is not a
> measurement. Every gate this project currently runs is one of those.**

**Prime suspect — we have been optimising a quantity that does not move rating.** Across
1,179 teams with 25+ episodes, mean final bank is nearly flat over the whole ladder (2900+
band 89,854; 1500-2000 band 87,143 — **3% of bank across 1,400 rating points**), and the
3000+ per-episode band median (86,817) is *below* the 2600-2800 band's (94,584). Every gate
we have run is a median bank margin.

---

## 3. What the corpus says about the field

**Concentrated at the opening, fully divergent late.** Top 500 teams by action-stream hash:

    first  24 turns   largest cluster 185/354   86% in a cluster
    first 100 turns   largest cluster 150/354   75% in a cluster
    first 400 turns   largest cluster   6/354    9% in a cluster
    all   719 turns   largest cluster   3/354    3% in a cluster

One 200-turn cluster holds ranks **4 and 5 alongside 194-197**. The opening is not the
separator; the late game is.

**Both feature tables are traps.** The 3000+ band plants fewer tiles (174 vs our 187), less
wheat (108 vs 127) and lands later (day 7 vs 6) — but *within* high-band episodes the seat
with more tiles wins 61.1% and the seat that lands later wins 3.8%. Within-episode features
are outcomes, not causes. **No feature target may be taken from either table.**

---

## 4. Open now

* **P1 (blocking):** rebuild the bench so it reproduces the four known live points — metric
  to win rate/Elo, pool to 8+ distinct clusters, seeds drawn to the live shop distribution,
  scale via `fast_eval.py`.
* **P2:** refresh the corpus past the v45 wave, re-cluster the current top 500, pull
  `ashok205/top10-replay-dataset-archive` (we have played **1** episode above 2850, none
  above 2950).
* **P4:** the conditional counter — v48 proves a targeted counter works in this field
  (16-0-0 vs v45); the design difference is firing it only on detection.
* **Immediate:** put `build/v42_submission.py` back in the water. It is our best live
  evidence by 320 points and is frozen while two weaker builds hold the active slots.

## 5. Standing gates

* No candidate ships on a bench against the incumbent or its own mirror (step15 §9) —
  **now extended:** no candidate ships on a bench that has not passed the live back-test.
* Held-out seeds for anything fitted by search (three route searches read 8W-0L in-sample
  and +$0 held out).
* One change per submission; read live at matched band and on common opponents, ≥40 episodes.
