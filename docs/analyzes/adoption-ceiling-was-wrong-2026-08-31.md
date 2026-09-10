# The adoption ceiling I reported was wrong: we hold the #4/#5 family

**Date:** 2026-08-31 · **Script:** [`tools/corpus/top100_families.py`](../../tools/corpus/top100_families.py) (moved from `docs/research/field_scan_2026-08-31/` on 2026-09-10)
**Supersedes** the "v48's family reads median 1,865 / max 2,372 … it is not a path to top-10"
finding in [`bench-invalidation-and-the-realization-gap-2026-08-31.md`](bench-invalidation-and-the-realization-gap-2026-08-31.md) §2.

---

## 0. The correction

I measured route-family strength from **`rating_after` on corpus episodes**, restricted to
submissions with ≥10 rated complete episodes. That subset tops out at **2,421**, and I
reported adoption as capped around 2,372.

The corpus crawls per submission under a time budget and **systematically under-covers the
top band** — I even wrote that caveat down and then drew the conclusion anyway. Joining the
fingerprint to the teams' actual **`ladder_score`** instead gives a completely different
answer.

| h100 family | teams in top 100 | best board score | median | ranks held |
|---|---:|---:|---:|---|
| `1150e561cee76840` — **`agent_frontier`** | **6** | **2,862** | **2,736** | **#4, #5** |
| `1d2f338d76feabc4` — `agent_route` (shipped) | 2 | **2,832** | 2,832 | **#7** |
| `eb87e7254ef1fe1e` — `agent_v48` (live now) | **29** | 2,808 | 2,519 | #12 |
| `baeebd20bfe6de5e` | 9 | 2,776 | 2,627 | #15 |
| `c1b8318b1509f1cf` | 3 | 2,820 | 2,818 | #9, #11 |

**Three of the five most common families in the top 100 are packages we already hold**, and
`agent_frontier`'s family holds ranks 4 and 5. The top-10 cut is ~2,820.

## 1. The question I asked that the metric cannot answer

Sharing `h100` means identical actions for 100 turns; it does not prove identical code. I
checked whether family members also share `h200`/`h300` and they mostly do not — 20 distinct
`h200` among 63 v48-family teams.

**That divergence proves nothing.** Run `agent_v48` locally on five seeds and it produces
**four distinct `h200`** by itself: the package is world-reactive after turn 100, and each
team's episodes are in different worlds. Twenty distinct `h200` among 63 teams is exactly
what 63 copies of the same agent would look like.

So the honest statement is circumstantial, not proof: **teams whose agents open exactly like
the package we hold occupy ranks 4 and 5, with a median board score of 2,736.**

## 2. The detail that says the opening is not the differentiator

`NIklitaCheporev` runs **our own shipped `agent_route` opening** and sits at **#7 with
2,832**. We ran that build and scored **1,439**.

A 1,393-point gap on an identical opening means the opening is not what separates them from
us — the post-turn-100 behaviour is. That cuts both ways, and in our favour here: we hold
`agent_v48` and `agent_frontier` **whole**, hash-verified, not merely their openings.

## 3. What this changes

The recommendation standing since the tournament — v48 live, `agent_frontier` gated in
reserve — was justified on local head-to-heads (+4,444 and +5,076 median margin against
`agent_route`, both seats). It now has live support that is much stronger than the local
bench: **the family of the package sitting unsubmitted on our disk holds two of the top five
places on the board.**

**`agent_frontier` should go into the second slot.** Rank is `max(slot1, slot2)`, so the
downside is convergence speed rather than rank, and the upside is the one measured path to
the 2,820 cut that does not require inventing anything.

## 4. What it does not change

Everything in the production arc still stands — the schedule is jointly solved, five
independent edits all lost, and our own executor is 2.6× behind on bank. This finding says
adoption reaches higher than I reported; it says nothing about our ability to build better.
