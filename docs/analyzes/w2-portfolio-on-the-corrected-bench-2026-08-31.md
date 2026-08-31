# W-2: ranking whole packages on the corrected bench

**Date:** 2026-08-31 · **Agent:** Claude Code
**Bench:** [`bench_portfolio_contested.py`](../research/bench_portfolio_contested.py) (panel,
both seats) · **Panel:** [`bench_opponent_panel.py`](../research/bench_opponent_panel.py)
**Prerequisite:** the contested-market shim was withdrawn as an engine-version artefact --
[`bench-invalidation-and-the-realization-gap-2026-08-31.md`](bench-invalidation-and-the-realization-gap-2026-08-31.md) section 0.

---

## 1. The tournament: transitive, both seats, 24 episodes per duel

12 seeds x 2 seats, engine 1.32.7, whole packages (rule 10 -- no hand-retargeted cells):

| duel | median margin | mean | W-L-T |
|---|---:|---:|---|
| **frontier_v156 vs v48** | **+10,712** | +11,162 | **24-0-0** |
| frontier_v156 vs agent_route | +4,731 | +4,136 | 21-3-0 |
| v48 vs agent_route | +5,076 | +4,801 | 19-5-0 |

**Ordering: frontier_v156 > v48 > agent_route.** `boatlee_v14_mel24` is far last
(-9,396 against agent_route, -14,818 against v48, 4-20-0 pooled), which reproduces its
2026-08-29 NO-GO on a completely different bench.

Two harness checks that passed and are worth keeping:

* **Antisymmetry.** `gen_new vs v48` reads -1,596 (5-7) and `v48 vs mirror` reads +1,596
  (7-5) -- the same matchup from both sides, exactly opposite. The harness is sound.
* **Seat asymmetry is real and was nearly missed.** The first pass ran seat 0 only and the
  self-play arms came back 2-4 and 1-5 with *identical binaries on both sides*. That is not
  noise, it is the two seats opening in different quadrants. Both seats are now always
  played. A related reporting defect was fixed at the same time: the W-L counter folded
  ties into losses, so exactly-neutral self-play arms printed as routs.

## 2. But the local ordering is NOT the whole evidence

**frontier's margin over v48 (+10,712) is more than double its margin over the common
opponent (+4,731) -- while v48 also beats that common opponent (+5,076).** Against a
neutral third party the two are level; frontier's pooled lead comes almost entirely from
beating v48 specifically. Live, our opponent is the field, not v48. This project has a
measured RPS structure in exactly this shape (`rps-cycle-and-the-55784274-drop-2026-08-26.md`),
so a large head-to-head win is not transferable evidence on its own.

## 3. The live record cannot yet separate them

Fingerprinting each build locally and looking its `h100` up in the live corpus
(the method from the retracted analysis's section 2, which survives because it uses no
local run):

| family | h100 | subs with >=10 rated eps, 22-28 Aug | median | max |
|---|---|---:|---:|---:|
| v48 **(submitted)** | `eb87e7254ef1fe1e` | 15 | **1,865** | 2,372 |
| agent_route | `1d2f338d76feabc4` | 16 | 1,790 | 1,910 |
| frontier_v156 | `1150e561cee76840` | **1** | 1,591 | 1,717 |

> **A claim I made and immediately had to correct.** I first read that table as
> "frontier's family has one submission" and called it a track record of n=1. Wrong: the
> family has **54 submissions in the corpus**, all last seen **27-28 August**. It is a
> *currently active, freshly adopted* build, and the teams adopting it sit at board ranks
> **22, 127, 196 and 277**. Only one member has enough episodes to read at all, which is a
> coverage fact, not a performance fact.

The one member with real sample size, BackFiring's `55825126`: **71 episodes, median
1,591, but last-5 median 1,712 and peak 1,717 -- still climbing.** Kaggle ratings need
~100+ games to settle, so this is an unconverged submission, not a weak one.
`yuki matsumori` shows frontier at 1,694 (3 eps) against their own previous build at
1,913 (4 eps) -- both far too thin to rank.

**Conclusion: live evidence is thin and unconverged for frontier, and cannot rank it
against v48 either way.** It is not evidence that frontier is bad.

`boatlee_v14_mel24`'s family looks superficially spectacular -- 1,330 submissions, members
at median 2,294-2,490 with peaks to 3,019 -- and is a trap: every one was last seen
**12-18 August**, and those teams' *current* board scores are 1,108-1,679. It is a retired
build measured in a different ladder era, which is the same error section 2 of the
retracted analysis already had to withdraw once.

## 4. A rule-10 concern specific to frontier, and it is not small

`v48` is adopted **whole** -- its six routes and its own `fast_route_router`, byte-identical
to the notebook's asserted sha256. `frontier_v156` is not: we run **evelyn3976's two route
tables inside our own `agent_route` executor and guard layer**. The tables are a coherent
LOW+HIGH pair from one notebook, so this is not the cell-level surgery rule 10 forbids --
but the tables were derived against *their* executor, not ours, and rule 10's whole point
is that a route's terms are solved jointly with everything downstream of them.

**Before frontier is trusted at the level v48 is, its whole package should be extracted and
run as its own agent**, the way `agent_v48/` was. Until then its bench numbers carry an
assumption that v48's do not.

## 5. Recommendation

**Submit `frontier_v156` into the second slot, displacing `agent_route`. Keep `v48`.**

The reasoning is the slot mechanic, not confidence in frontier: `docs/spec.md` section 4
gives 5 submissions/day, only the latest 2 active, and the leaderboard shows the
**best-scoring** one. Rank therefore becomes `max(v48, frontier)`, and:

* both are measured better than `agent_route` on the corrected bench (+5,076 and +4,731)
  **and** v48's live family median (1,865) already beats agent_route's (1,790), so the
  "known-good floor" being given up is the weakest of the three;
* the downside is bounded to rating noise and convergence speed, not to rank;
* it converts an unresolvable local-vs-live disagreement into **live evidence on frontier**,
  which is the only instrument that can settle it.

**Do not read this as "frontier is better than v48."** The honest statement is that the
corrected local bench prefers frontier, the live record cannot yet separate them, and the
slot mechanic makes finding out nearly free.

**What would change the recommendation:** extracting frontier's whole package first (section
4) and finding it behaves differently from the table-swap build we benched.
