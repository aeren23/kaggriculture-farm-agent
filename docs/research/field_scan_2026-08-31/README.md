# Field scan, 2026-08-31

Scripts behind
[`docs/analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md`](../../analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md).
Run from the repository root with the project venv.

## Data prerequisites

```bash
mkdir -p data/external/episodes_fresh
for f in episodes.csv agents.csv teams.csv daily_stats.csv \
         per_submission_coverage.csv stream_hashes.csv episode_features.csv; do
  ./.venv/Scripts/kaggle.exe datasets download \
    -d georgymamarin/kaggriculture-episodes -f "$f" \
    -p data/external/episodes_fresh --force
done   # then unzip each in place
```

The snapshot used was pulled **2026-08-29** and covers episodes through **2026-08-28**:
66,132 public episodes, 131,145 seat-rows, 6,775 teams on the board.

`profile_top_teams.py`, `bank_curves.py` and `market_conditions.py` additionally need
`docs/web-search/top5_replays/*/replays_raw/*.json`, which is gitignored. Those replays are
re-pullable one at a time from the episode CDN:

```
https://www.kaggleusercontent.com/episodes/{episode_id}.json
```

That endpoint is live and was verified this session. `storage.googleapis.com/kaggle-episodes/`
returns 404 and is **not** the right host.

## Order to run

| # | script | answers | key output |
|---|---|---|---|
| 1 | `verify_hash_recipe.py` | is a locally computed stream hash comparable with the dataset's? | **32/32 match, 0 mismatch** — gate for everything downstream |
| 2 | `cluster_by_stream_hash.py` | how concentrated is the field on shared route prefixes? | top-500 share an opening 86% of the time; by t400 that is 9% |
| 3 | `reactivity_by_band.py` | is the top band more world-adaptive? | **no** — median first divergence is turn 136 in every band |
| 4 | `profile_by_rank.py` | what does each rank band actually farm? | melon 19-20 is the >1k signature; top-10 is melon 13 / straw 39 |
| 5 | `fingerprint_our_builds.py` | where do our own builds sit on that map? | shipped `1d2f338d76feabc4`, v48 `eb87e7254ef1fe1e` |
| 6 | `family_rating_recent_window.py` | what rating does each route family actually reach? | v48 family median 1,865 / max **2,372** vs a 2,820 top-10 cut |
| 7 | `profile_top_teams.py` | what do the current top-3 do? | three different builds; all open with a single fixed day |
| 8 | `bank_curves.py` | where in the season does the gap open? | live and local match to $150 through d20, then split |
| 9 | `realization_gap.py` | is the loss volume or price? | **price** — 0.7% volume difference, -$15.6k inflow |
| 10 | `market_conditions.py` | what prices do our sells meet? | strawberry $1 live vs $120 local; wheat identical |
| 11 | `opponent_market_contention.py` | does any local opponent reproduce live? | **none** — `field_*` overstate our bank by **1.67x** |

## Two measurement traps hit and fixed in this pass

* **Seat resolution.** Replays carry `info.TeamNames`, not `TeamIds`. An early pass fell
  back to seat 0 and profiled the *opponent* of each top team. Always resolve the seat by
  name and skip episodes where the name is absent.
* **Day indexing.** `replay-analyze-*/extract_features.py` writes `money_by_day[t // 24]`
  overwritten each turn, i.e. the **last turn of 0-indexed day d**. Indexing replays at
  `d*24 - 1` instead is a one-day offset, and in the d10-d13 region that manufactures a
  ~$13k artefact. `bank_curves.py` uses the matching convention and reproduces our live
  d10 figure to within 1%, which is the check that the convention is right.
