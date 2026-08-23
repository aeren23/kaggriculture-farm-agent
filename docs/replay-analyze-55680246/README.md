# Live replay analysis — submission `55680246` (`agent_route/main.py`)

**Created:** 2026-08-22 · **Author:** Claude Code · **Scope:** 83 live ladder replays
pulled from Kaggle for submission `55680246`, the frozen route-executor candidate from
[`docs/plans/step3-adopt-public-agent.md`](../plans/step3-adopt-public-agent.md) §W-5.

**Headline: 50W–32L = 61.0%** over 82 competitive games (plus 1 self-mirror). Public
score 1752.1, up from 570.4 for the previous submission.

---

## Files

| file | what it is |
|---|---|
| [`findings.md`](findings.md) | **the analysis — read this** |
| `extract_features.py` | per-(episode, seat) behaviour + health table |
| `sell_timing.py` | per-(episode, seat, product) sell timing and realized price |
| `collision_foresight.py` | how early the opponent's commitment is readable |
| `melon_marginal.py` | realized melon price by cumulative units sold |
| `route_clusters.py` | action-stream hashing — identifies shared routes across teams |
| `episode_features.csv` | 166 rows (83 episodes × 2 seats) |
| `episode_market.csv` | 83 rows — per-episode price/inventory summary |
| `sell_timing.csv` | 1,162 rows |
| `collision_foresight.csv` | 82 rows |
| `melon_marginal.csv` | 2,428 sell events |
| `route_clusters.csv` | 166 rows — stream hashes at turns 24/100/200/400/719 |
| `losses_categorised.csv` | the 32 losses with mechanism attribution |
| `loss_taxonomy.csv` | collision-status join used in §5 |

Raw replays live in `replays/submission-55680246/replays_raw/` (gitignored, 83 × ~15 MB).

## Reproducing

```bash
python docs/replay-analyze-55680246/extract_features.py
python docs/replay-analyze-55680246/sell_timing.py
python docs/replay-analyze-55680246/collision_foresight.py
python docs/replay-analyze-55680246/melon_marginal.py
python docs/replay-analyze-55680246/route_clusters.py
```

Health metrics (`plants_lost_unwatered`, `animals_lost_unfed`) import
`agent/telemetry.py`'s own predicates rather than re-deriving them — W-1 of the adoption
plan was nearly reported wrong from a hand-rolled PLANT→WEED diff, so the real function
is the only one this project trusts for that count.

**These scripts read replay JSON only and never call the engine**, so their output does
not depend on which `kaggle-environments` is installed — verified by running the whole
extraction under both interpreters below and hashing the result: byte-identical.

> **Interpreter gotcha, worth knowing before you conclude anything is broken.** This
> machine has two Pythons with *different* engines installed: `.venv/Scripts/python.exe`
> carries **1.32.6** (the `pyproject.toml` pin) and the system `python3` carries
> **1.32.4**. Running `pytest` under the system interpreter fails 4 tests — all of them
> the 1.32.4→1.32.6 differences `CLAUDE.md` already documents (`MAX_SHOP_INSTANCES`,
> `townCenterSellInterval`). **Use the venv:**
> `./.venv/Scripts/python.exe -m pytest tests/ -q` → **330 passed**. Neither of these is
> the live engine, which is **1.32.7** — see `findings.md` §0.1.
