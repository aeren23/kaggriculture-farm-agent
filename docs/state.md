# Project State

> Overwritten on each update - reflects current status only, not history.
> For the historical record see `docs/project_log.md`; for the current plan see
> `docs/plans-2/step16-build-the-instrument-then-the-agent.md` (§1 falsified, see its §7).

**Last updated:** 2026-09-20

---

## 1. Live standing

    rank 1749 / 9661     score 1970.7     top-10 cutoff 3006.7     10 days to deadline

| submission | build | displayed | perf | episodes | state |
|---|---|---:|---:|---:|---|
| 56342024 | v42 (restored) | 1873.9 | **1886** | 243 | active |
| 56332213 | v45 plain | 1970.7 | **1977** | 315 | active |
| 56278157 | v45 + layers | 2275.1 | 2356 | 348 | deactivated 09-18 |
| 56236314 | v42 (original) | 2602.5 | 2584 | 204 | deactivated 09-15 |

`perf = mean(opponent rating) + 400*(W-L)/n`. Leaderboard cutoffs **fell** over 09-18/20
(rank 500 −26.3, rank 100 −21.5), so the field did not strengthen by what our scores lost.

---

## 2. The finding that governs everything: ratings are not comparable across time

The **same v42 file**, submitted twice:

| run | episodes | opponent median | win rate | displayed |
|---|---:|---:|---:|---:|
| 09-14/15 | 204 | 2701 | 43.1% | **2602.5** |
| 09-18/20 | 243 | 1959 | 42.4% | **1873.9** |

Identical bytes, identical win rate, **729 points apart**, and the opponent distributions do
not overlap (2471-2771 against 1828-2055).

**Mechanism — placement, then decay.** Every submission climbs fast for 20-40 episodes, then
decays:

    v42 ORIGINAL   1533 -> 2658 -> 2764 -> ... -> 2617   (cut while falling)
    v42 RESTORED   1454 -> 2012 -> 2010 -> ... -> 1864
    v45 plain      1501 -> 2137 -> 2211 -> ... -> 2038

Where the first jump lands — **2658 against 2012 for the same file** — is set by early
matchmaking and is worth ~650 points. The original v42's last-20 win rate was **22-28%**:
2602.5 was the high-water mark of an unconverged climb, not a strength measure.

> **Only concurrent submissions may be compared. Every cross-time live comparison in this
> repository is void, including the one that produced step16 §1.**

**Concurrent result (09-18 22:26 - 09-20 15:28), the one valid live A/B we have:**

    v42 restored   n=242   perf 1886
    v45 plain      n=204   perf 1977
    common opponent teams (20):   v45 62.5%   v42 17.3%

**v45 beats v42 — which is what the bench said.** The bench's error is magnitude (16-0-0 at
+$8,248 for ~90 rating points), not direction. Restoring v42 was a mistake made on the void
comparison.

---

## 3. What survives from 09-19's corpus work

* **Bank margin does not move rating.** 1,179 teams, 25+ episodes each: the 2900+ band's mean
  bank is 89,854 against 1500-2000's 87,143 — **3% across 1,400 rating points**. Every gate we
  run is a median bank margin. P1's metric change stands.
* **The field is concentrated at the opening and divergent late.** Top 500: largest stream
  cluster 185/354 at 24 turns, 150/354 at 100 turns, 6/354 at 400 turns. One 200-turn cluster
  holds ranks 4 and 5 alongside 194-197.
* **No feature target may be taken from the corpus.** The 3000+ band plants fewer tiles than us
  (174 vs 187) yet within an episode the seat with more tiles wins 61.1% — within-episode
  features are outcomes, not causes.

---

## 4. Open now

* **Immediate:** replace the v42 slot (perf 1886, our weakest asset) with
  `build/v45_layers_submission.py`. Run concurrently against live plain v45 — this answers the
  layer question cleanly for the first time, every previous layer measurement having been a
  mirror or cross-time.
* **P1 (blocking), redefined:** the bench back-test is now "reproduce the ordering of
  **concurrent** submissions", starting with v45 plain above v42 restored. Metric to win
  rate/Elo; pool to 8+ distinct clusters; seeds drawn to the live shop distribution.
* **P2:** re-cluster the current field. It is moving fast — `ahmedberatozer/v53-opening-signature`,
  `guruprasaathas111/master-engine-v4` and `tetsutani/demand-preserving-turn-sale-timing`
  (69 votes) all published or refreshed 09-20.
* **P4:** the conditional counter (step16 §3).

## 5. Standing gates

* **Compare only concurrent submissions live.** Cross-time comparison is void.
* **Keep both active slots as a control/candidate pair** — never spend both on builds we are
  not comparing.
* No candidate ships on a bench against the incumbent or its own mirror (step15 §9).
* Held-out seeds for anything fitted by search.
