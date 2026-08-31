# W-1 root cause: a cash crater, not a starved executor

**Date:** 2026-08-31 · **Script:** [`../research/ga_w1_spread_fix.py`](../research/ga_w1_spread_fix.py)
**Follows** [`ga-w1-executor-diagnosis-2026-08-31.md`](ga-w1-executor-diagnosis-2026-08-31.md)

---

## 0. The chain, end to end

**The compiler sells at hour 0, when the shed holds only yesterday's leftovers → the executor
runs at $0–$37 from day 5 to day 12 → its scheduled `BUY_LAND` orders fail → NE and SW open
nine days late → 29 of the genome's 33 strawberry tiles are never planted → $38,532 instead
of $173,508.**

Money and land, seed 7000:

| day | 0 | 5 | 6 | 7 | 11 | 12 | 15 | 20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| money (stock) | 128 | **8** | **1** | **0** | **2** | **37** | 6,086 | 7,185 |
| quadrants unlocked | 1 | 1 | 1 | 1 | 1 | 1 | 3 | 4 |

The genome asks for NE at day 6 and SW at day 11. Both fail on cash. This is the same cash
crater `portfolio.py`'s `_land_target` docstring records from W2d, and the same one the v1
bridge hit at $6,096.

## 1. Four arms, and three of my hypotheses died

| arm | bank | trading turns | `BUY_SEED` | plantings | strawberry |
|---|---:|---:|---:|---:|---:|
| stock (3 hours/day) | 38,532 | 86 | 18 | 88 | **4** |
| `spread` over 24 hours | 38,150 | 83 | 18 | 83 | **4** |
| **`spread` + late sells** | **55,504** | 93 | 18 | 80 | **4** |
| + seed refill | 34,890 | 173 | **128** | 77 | **4** |

* **The 3-hour emission window is not the defect.** Spreading the same orders across all 24
  hours is neutral (38,150 against 38,532). The window looked like the cause because it
  explains the 86 trading turns exactly — but the turns were never the constraint.
* **The executor is not seed-starved.** Seven times the `BUY_SEED` orders (18 → 128) left
  strawberry at 4 and *reduced* plantings to 77. Buying seed for land you do not own does
  nothing except spend cash you needed for the land.
* **Selling late is worth +$16,972 (+44%)**, and the money profile shows why: day 5 goes from
  $8 to $1,039 and day 11 from $2 to $1,680. Selling after the day's harvest instead of before
  it converts production to cash a day earlier, which partially funds the schedule.

## 2. A harness bug I introduced and caught

The first run of this experiment reported `spread` at **$27,080**, worse than stock, and it
was my own defect: with `late_sells` off I placed buys and sells into the *same* hour range
with two independent round-robins, so a turn could receive 8 buys and 8 sells and the engine's
10-order cap dropped the excess — visible as SELL orders falling 125 → 68. Fixed to share one
budget; `spread` then reads 38,150, i.e. neutral. **The "spreading makes it worse" reading was
an artefact of the harness, not a result**, and is withdrawn.

## 3. What this makes the real fix, and what it costs

The defect is in the **compiler's financing**, not in `executor.py` and not in its action
selection. The market channel assumes hour-0 sells fund hour-1 purchases; they cannot, because
at hour 0 the day's production does not exist yet.

**`late sells` is a genuine partial fix and it is free** — pure post-processing of
`compile_spec`'s output, no library modification. But it takes the executor to $55,504 against
our route's **$173,508 on the same portfolio**. Still 3.1× behind.

Closing the rest means changing how the compiler *finances* the season — the order in which
land, herd, hires and seeds are bought against a cash curve that is now known to crater on
days 5–12. That is a real change to a third-party 286-line compiler, and unlike the sell
timing it cannot be done by post-processing, because the orders that would have to move are
dropped by `push()` before they ever reach the table.

**Recommendation: do not start it.** With 30 days left, the measured position is that a free
post-processing fix recovers 44% and the remaining 3.1× needs a compiler rewrite whose payoff
is unknown — while `agent_v48` and `agent_frontier` already hold both submission slots and the
family of the second holds live board ranks #4 and #5. W-2 stays blocked, and the search line
stays parked rather than abandoned: this file records exactly where it stopped and why, so it
can be resumed if the live position turns out to need it.
