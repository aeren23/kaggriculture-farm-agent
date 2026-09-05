# Field scan, 2026-09-05

The six scripts behind [`docs/plans/step13-the-floor-is-the-game.md`](../../plans/step13-the-floor-is-the-game.md).
Run from the repository root with the project venv. They read a corpus snapshot at
`data/external/episodes_0901/` (gitignored), pulled today:

```bash
mkdir -p data/external/episodes_0901
for f in episodes.csv agents.csv teams.csv stream_hashes.csv episode_features.csv; do
  ./.venv/Scripts/kaggle.exe datasets download \
    -d georgymamarin/kaggriculture-episodes -f "$f" \
    -p data/external/episodes_0901 --force
done
```

169,652 seat-rows, 7,638 rated teams, episodes through 2026-09-05.

## Schema notes that cost time

* `teams.csv` names the rating column **`ladder_score`** — not `score`, not `rating`. Reading
  the wrong key returns a silent zero and every downstream band comes back empty. That happened
  here and was caught only because the top-100 cutoff printed as `0`.
* `agents.csv` keys the seat as **`agent_index`**; `stream_hashes.csv` keys it as **`seat`**.
  They align, but the join has to bridge the names.
* The corpus is a **public sample**, not the full ladder. Our own submissions have 0–6 sampled
  episodes each, so anything computed about *us* is directional. The field-wide numbers
  (n ≈ 170k) are not.

## Order to run

| # | script | answers | key output |
|---|---|---|---|
| 1 | `live_standing.py` | are our submissions' ratings mature, or is a frozen score being read as a verdict? | `agent_route+sync` last played 08-25 (frozen at 1727.1); `agent_v48` still playing 09-03 |
| 2 | `health_check.py` | do we time out or crash live? | **no** — 11/11 episodes ran 719 turns on engine 1.32.7 |
| 3 | `our_episodes.py` | do we win, and against whom? | v48 3W–3L vs opponents rated ~1643; banks 49k–118k |
| 4 | `family_by_cut.py` | do we actually run a top route, or only its opening? | **only its opening** — 9 top-100 teams match us at t100, **zero** at t200 and beyond |
| 5 | `band_profiles.py` | what does each rating band farm, and how wide is its bank distribution? | every band farms the same board; our sd is the widest in the table |
| 6 | `decile_split.py` | what separates a good episode from a bad one? | the **$1 price floor** on strawberry and milk; `price_milk_min` correlates +0.391 with bank, `tiles_planted` +0.047 |

## The one result to carry forward

`decile_split.py` is the plan's foundation. Across 169,652 episodes the worst bank decile and
the best differ by **3.5×** while their boards differ by **7%** — and the worst decile bottoms
strawberry and milk at **$1** where the best decile never goes below **$120 / $160**.

Everything in the step-13 plan follows from that one table.
