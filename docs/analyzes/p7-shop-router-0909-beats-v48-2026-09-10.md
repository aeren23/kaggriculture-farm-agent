# P7 — a public package beats v48 by 23–1, and its gain is in the bucket we could never reach

**Date:** 2026-09-10 · 20 days to the deadline · Measured on the P2-gated bench.

---

## 0. Where we were

    rank 2433 / 8522    score 1365.7
    leader 3084   top-10 2956   top-100 2782   top-500 2513   top-1000 2224

Down from rank 1560 / 7736 at 1544.1 on 09-05. The field's *median* is flat
(`ladder_drift.py`: daily median 1798 on 08-29, 1952 on 09-09), but the top moved (+125 on the
top-10 cutoff in five days) and 786 teams joined.

**The score drop is not the field.** Re-submitting `agent_v48` from a byte-identical bundle
returned **1365.7** where the first run returned **1548.4**. That is P6's variance finding on our
own code, and it also means my "re-submit and recover ~200 points" estimate was wrong: 1548.4 was
gone the moment P0 displaced it, and it was never recoverable. The active pair improved
1348.0 → 1365.7, which is all that move was worth.

> Corroborated externally the same week: a public notebook titled
> *"Same File, 9 Days Apart: 1839 vs 1238"* reports the identical phenomenon.

## 1. What the current public field carries

Our last family scan was 08-31 and the board has turned over since. Re-scanned via the kernels
API, the state of the art is **`yhay81/shop-router-0909`** (124 votes, 09-09):

* **13 complete 719-turn plans** against v48's 6;
* the plan is chosen at **step 144 from the first two revealed shops, as an ordered pair** — v48
  keys on single shops at steps 88/120/153/216;
* `DIG` inserted when weeds block work, delaying only that worker's remaining day;
* eligible sales brought forward one turn, with a final-turn liquidation.

**That is the axis P1 measured**: bank correlates **+0.661** with the day-10 strawberry-buyer
count, and shop identity decides whether wool is worth $231 or $1. This package routes on it
directly, with twice the plans and a two-shop key.

Built locally from the notebook and verified against its own declared hashes — `main.py`
`d6d74997dc5b…`, `actions.json` `17d503f2fd20…`, `LICENSE.txt` `cfc7749b96f6…`, **all three
match**. Apache-2.0.

## 2. It beats v48 by 23–1

24 paired seeds, v48 as the opponent in every arm, on the bench whose gate passed in P2:

| arm | p10 | median | vs base | W-L-T |
|---|---:|---:|---:|---|
| BASE — `agent_v48` self-play | 50,835 | 86,148 | — | 3-2-19 |
| **`shop-router-0909`** | **67,213** | **95,864** | **+$15,524** | **23-1-0** |

Split by draw:

    poor draw (0-1 strawberry buyers, n=9)   median +$31,002
    rich draw (2+ buyers,            n=15)   median  +$7,900

**The gain is concentrated in the poor-draw bucket** — the games P2/P3 identified as where
margins are widest and where every one of our own nine levers lost. Our p10 rises
50,835 → 67,213, past the top-10 band's own p10 of 55,762.

For scale, the nine levers this project measured ran from **−$56,304** to **+$274**.

## 3. The variant we will actually ship

**`dmitriigluzdov/kaggriculture-7-turn-rescue-historical-lb-2800`** (61 votes) is the same
package plus a terminal planner: from action 712 it searches short collect-and-return routes per
worker and accepts one only if it preserves every worker's deliveries, loses no sold units,
avoids overflow, and sells something additional. Apache-2.0 with a `NOTICE.txt` recording the
modification.

12 paired seeds against its own parent:

    BASE  shop-router-0909   p10 79,973   median 98,577      --   1-0-11
    rescue                   p10 79,978   median 98,582      +5   12-0-0

**Twelve wins, zero losses, by a median of $5.** Tiny by construction — the planner only fires
when it has verified an improvement — but in a ladder decided by margin, never losing is what
converts.

## 4. Pre-submission checklist — extracted bundle, all pass

    extracted bundle clean       10/10 episodes
    beats starter                5/5
    median bank vs starter       $180,737   (gate $25,000)
    worst ms/step                6.2        (live budget 1000)
    every episode full 719 turns True
    bundle size                  0.19 MiB   (limit 100 MiB)

`build/shop_router_0909_rescue.tar.gz` — 9 members, Apache-2.0 licence and NOTICE included.

## 5. What this does not change

This is a **package** and it is not ours. What is ours is the instrument that found and verified
it in an afternoon: the P2-gated self-play bench that reproduces the live p10 to within 2.6–9.2%,
the draw-bucketed paired harness, the behavioural-identity comparison from P6, and the live field
scanner. None of those existed a week ago, and the nine measured negatives are why we knew, with
evidence rather than hope, that no guard-layer edit was going to close a 1,500-point gap in 20
days.

## 6. Reproduce

    .venv/Scripts/kaggle.exe kernels pull yhay81/shop-router-0909 -p scratch/candidates/...
    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p3_measure.py \
        agent_v48/main.py scratch/candidates/shop_router_0909_build/main.py --seeds 24
