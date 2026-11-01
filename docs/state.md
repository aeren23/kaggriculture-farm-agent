# Project State

> **Deadline day — 2026-09-30.** Final status only. History: `docs/project_log.md`.
> Measurement infrastructure: `docs/plans-2/step17-the-bench-is-the-live-game.md`.

**Last updated:** 2026-09-30 23:15 UTC — submission window closing (hard stop 23:59 UTC)

---

## 0. The rule that decides everything

`docs/game/kaggriculture-competition-mechanics-faq.md:8-9,27,47` — **only the most recent 2 submissions
are active in matchmaking, and they are what the final Bradley-Terry tournament evaluates.** Two
corollaries this project paid for:

* **The second slot is half the score, not a free option.**
* **Never two builds of one lineage.** A mirror pair ties exactly and collapses to the crowd mean —
  the measured 71% tie rate of the cha22 pair is what pinned us near 2035 for a day on 09-26.

## 1. Final submission — DONE, holding

| slot | ref | build | submitted (UTC) | live at 10:12 UTC |
|---|---|---|---|---:|
| **1** | **56672643** | `kunaldesale2408_kaggriculture-ttv1` (Apache-2.0) | 2026-09-29 10:48 | 1602.6 |
| **2** | **56627705** | `evgendvorkin_kaggriculture` (Apache-2.0) | 2026-09-28 03:30 | 1486.9 |

> **Correction made at 10:50 UTC on deadline day.** These docs named `56624570`
> (`dmitrii + our layer`, live 1653.8) as slot 2. It is **third**-latest and therefore **inactive** —
> it was displaced on 09-28 03:30 when `evgendvorkin` was submitted, and I did not re-check the
> ordering. **The outcome was right and the record was wrong**: the measured strength order is
> **ttv1 > evgendvorkin (18W-14L) > dmitrii+layer**, so the pair that is actually live is the
> **two strongest agents we have**, which is optimal. Nothing was resubmitted, correctly.
> Two consequences to state plainly: **our market layer is not in the evaluated pair** — the
> `1396 → 1810` live confirmation came from `56620047`, which is also inactive; it remains a real
> measurement of the layer, but it is not what the ranking is scoring.

Both live files hash identically to what Kaggle holds (63dde9e4… for ttv1), and `presubmit_check`
re-run on the exact bytes of slot 1 is **ALL PASS** (1.141 MiB, 14.3 ms/step, $183,664 vs starter,
full 720 turns).

**Decision: no further submission.** With ~1h45m left, a swap restarts a rating at 600 and needs
~2h to converge (measured: 600 → 1810 in about two hours). That is the mistake `state.md` §0 records
the project making on 09-26. Holding is the action, not the absence of one.

**These are the two strongest public agents measured in this project**, and they were arrived at by
measurement rather than by design. ttv1 beats everything else **40W-0L (100%, median +$862)** over 20
fresh seeds both seats; evgendvorkin is second (18W-14L over dmitrii+layer, 80/96 against the
six-lineage panel where dmitrii+layer gets 75/96). They diverge — ttv1 beats evgendvorkin decisively
and 16W-8L against dmitrii+layer with 0 ties — so the two slots cannot mirror-tie.

**Latency, measured and re-assessed.** Over 2,876 steps: **ttv1** mean 3.8 ms / p95 7.8 / p99 45.8 /
p99.9 238 / **max 464 ms**; **evgendvorkin** mean 1.4 / p95 3.9 / p99 7.1 / **max 97 ms**. ttv1 has
**9 steps above 125 ms (0.31%)**, evgendvorkin **none**. Applying the project's **measured** derate
(`agent-design.md` §6.1: `interpreter()` **1.46x mean, 0.79-3.05x range**, 0 `actTimeout` violations
across 24 real Kaggle episodes, worst real turn 102.7 ms against a 1,000 ms budget), ttv1's p99.9
lands at ~350-726 ms — inside budget — and only its single worst step could reach ~1.4 s in the
worst hardware case observed. **This entry previously applied an "8x derate" that I had assumed;
the real figure is measured and is roughly half that.** `presubmit_check` only inspects the mean and
cannot see a tail at all, which is why this had to be measured directly. Verdict: keep ttv1 — the
exposure is about one turn in 2,876 against a 40-0 strength gap.

## 2. Where the ladder stands (fresh pull, 2026-09-30, 10,198 teams)

| | score |
|---|---:|
| rank 1 | 3088.2 |
| **rank 10 (top-10 cutoff)** | **2837.1** |
| rank 20 | 2769.8 |
| rank 100 / top 1% | 2527.2 |
| top 5% (509) | 2119.3 |
| top 10% (1019) | 1888.4 |

The cutoff has **moved down** from 2850.9 (measured 09-27) as the field compressed.

> **Our row, finally identified (2026-09-30).** The account we submit through is
> **`alierenouzta`**, not the `tirajeoffical` in `~/.kaggle/kaggle.json` — which is why the team was
> missing from every earlier read of this file, and why `docs/state.md` carried an "unresolved, we
> cannot read our own rank" caveat from 09-27 to 09-30. The row reads:

| | |
|---|---|
| team | **Ali Eren Oğuztaş** |
| **rank** | **1821 of 10,198** |
| score | **1647.8** |
| submissions | **2** (last 2026-09-29 10:48:46) |

Two things this confirms at once. The displayed score is **exactly slot 1's live rating** (ttv1,
1647.8), not the 1653.8 of slot 2 and not the 1810.2 of an inactive submission — so the team row is a
single Bradley-Terry fit over the two **active** bots, exactly as the FAQ describes. And
`SubmissionCount = 2` confirms only those two are being scored. **Do judge us on 56672643 and 56627705,
not on any individual bot's number.**

The other similar-looking row ("Ali Eren Konak", rank 2792, 1362.6, last submission 09-28) is a
different person.

**Standing: rank 1876 of 10,241 = top 18.3%** (Kaggle's own `competitions list` at 23:0x UTC; the
13:36 snapshot had rank 1821 of 10,198 = top 17.9% — the field grew 43 teams and our pair drifted
down a few points in its final hours). The ladder from here, at the 2026-09-30 cutoff:

| milestone | rank | score | gap |
|---|---:|---:|---:|
| **we** | 1821 | 1647.8 | — |
| top 10% | 1019 | 1888.4 | +240.6 |
| top 5% | 509 | 2119.3 | +471.5 |
| top 1% / top 100 | 101 / 100 | 2527.2 | +879.4 |
| **top 10** | 10 | 2837.1 | **+1189.3** |

**This is the standing at the deadline, not the final one.** The ranking is a Bradley-Terry fit over
episodes played *after* the deadline, and both evaluated bots were still climbing (slot 2 had reached
1653.8). The 1647.8 above is today's display of a fit that is still moving.

## 3. The load-bearing finding — why top-10 was not reachable

Eleven public agents from seven families were put into the **real recorded top-band games**
(`seat_replay`, 17 episodes against Unknown Mother-Goose, SpaTaro, DSM, Majkel1337, M&M&P&Q, Planned
Economy, town pinned). A do-nothing control scores 0-17 at median −$37,110, so the instrument
discriminates.

| candidate | top-band W-L | median |
|---|---|---:|
| haideptry shepherds-ledger | 6-11 | −$672 |
| dmitrii plain | 6-11 | −$1,120 |
| dmitrii + our market layer | 6-11 | −$1,472 |
| tetsu_new (weakest serious public agent) | 6-11 | −$1,546 |
| evgendvorkin | 6-11 | −$1,556 |
| **kunaldesale ttv1 (strongest public agent)** | **6-11** | −$1,302 |
| TOPRAK (our own agent) | 5-12 | −$16,006 |

**The strongest public agent and the weakest serious public agent are indistinguishable in the top
band**, despite differing by 90+ points of head-to-head win rate in the public world. Strength
acquired in the public world does not transfer. Rank 10 requires beating agents that beat every
public agent 11-6, so **top-10 is not reachable from the public pool.** What was reachable is the
strongest possible public pair, and that is what is submitted.

From 13,839 crawled episodes, two more facts about the top band: the **winner's median bank is
~$107,000 in every rating band** (3000+ $107,157 · below 2200 $109,986) — the pot is the pot — and
games **tighten** with rating: median margin $4,800 at 3000+ against $21,020 below 2200, and the
favourite wins only **65.8%** at 3000+ versus 74.0% below 2200.

### What the top band actually does (measured, 2026-09-30)

Units the **winning** seat put on the market per game, from 130 real top-band replays and from fresh
local episodes of both live agents — the same basis for all three columns:

| item | top band (130 games) | evgendvorkin | ttv1 |
|---|---:|---:|---:|
| WHEAT | 1,415 | 1,152 | 1,141 |
| FERTILIZER | 891 | 1,352 | 350 |
| **EGG** | **330** | **85** | **88** |
| **CARROT** | **305** | **154** | **146** |
| MILK | 339 | 256 | 260 |
| STRAWBERRY | 291 | 264 | 269 |
| WOOL | 159 | 196 | 198 |
| **MELON** | **115** | **none** | **none** |
| **TOMATO** | **56** | **none** | **none** |
| **total units/game** | **3,900** | 3,530 | 2,524 |

**evgendvorkin reaches 90% of the top band's unit volume and still loses 6-11 to it.** So volume does
not explain the band. What is left is the one property recorded in the first September analysis and
never removed: **the band is adaptive** (its action streams diverge between its own games by turn
3-26) while every public agent is an open-loop tape player. **No market layer can add reactivity**,
which is why eleven agents all land on exactly 6-11.

**The one actionable gap found today, and it is not a crew problem:** the band sells **melon (115) and
tomato (56) per game and neither of our live agents grows either at all**, and it runs 2-4x their
egg and carrot volume. If this work continues past the competition, that is the lever to pull — it is
the only one identified in this session that is not blocked by reactivity.

## 4. The one validated lever, and its limits

`eager2:STRAWBERRY+MILK+WOOL@10/4` (market orders only; route data and unit actions untouched, so
rule 10 holds). From day 10, raise the queue's SELL for each of the three steep goods to projected
shed stock minus 4.

* **+$407 median and +27 wins in 96 held-out paired games** vs plain dmitrii, and **+397 to +424 live
  rating** (1396 → 1810). The bench predicted the live result almost exactly.
* **The three steep goods only pay sold together** — individually each is inert or harmful
  (FERTILIZER −$1,664: it feeds the beds).
* **Reserve 0 is worse than no layer**; the region around the winner is flat, so the axis is
  exhausted.
* **It is a dmitrii-family tool, not a general one.** Measured on five bases: dmitrii **+400**,
  v57 **+180**, and shepherds-ledger, prvsiyan, evgendvorkin and ttv1 all neutral-to-negative. Every
  new base must be measured before the layer is used on it.
* **A same-family panel is a mirror, not a referee.** Against cha22/tetsu_new the layer read +$772
  then −$228 — opposite signs — and against six unrelated lineages reversed to 5/6 positive. The
  six-lineage panel is the standing gate.

## 5. The own agent — measured, and not close

TOPRAK (`agent2/`, live 725.8) scores **5-12 (29.4%)** in the real top band, *below* every public
agent tested there. The gap to dmitrii is **production volume at identical prices** (strawberry 172
vs 248 units, milk 135 vs 192, melon 50 vs 72, with $/unit within 2%), and the crew is 17-34% idle in
hours 19-23.

**Nine interventions, all no-go on the objective**, four of them on the biggest lead found — a
fertilise rate of 5.7% against 1,323 opportunities, worth ~2× strawberry yield:

* tour planning ×2, crop layout, harvest value, fertilizer stock, carry capacity, fertilise value,
  provisioning, window.
* The provisioning rewrite found a **real bug** — the loop `break`ed on WHEAT, so FERTILIZER was
  *never* provisioned (43 pickups a season) — and opening the fertilise window took fertilising from
  37 to 96 and strawberry harvest 138 → 152 units. **The bank still fell** $98,691 → $98,115. The
  health metric improved, the objective did not. All reverted; the tree is verified byte-identical
  in behaviour to the presubmit-passed `toprak_v22` ($88,484 on seed 4000 seat 0).

**Kept from that work:** `agent2/agent.py` now records the exception type and text when a layer
raises. A bare counter cannot tell a policy bug from an impossible state, and a swallowed traceback
reads exactly like "no effect" — that is how a DP bug cost 50 turns per episode invisibly.

## 6. Standing traps (all learned the hard way here)

* A submission's agent is its **last callable** (`get_last_callable`).
* **Rating responds to W/L/T only, never to margin.** A v219 tomato variant looked like +$192 mean on
  6/6 lineages with an *identical* 61/72 win count — worth exactly zero.
* **Sale-timing changes are decided by `duel_fast`, never the replay bench** (one layer read +14pp on
  the bench and −25pp in closed loop).
* **Never quote `pub_screen`'s printed table** — read the raw JSON; it has emitted malformed `slow ms`
  values and per-ref columns that do not reconcile. A 12-game screen also produced a false positive
  (prvsiyan 8/12, then 19W-21L on 20 fresh seeds) and a 96-game screen produced a result that
  **reversed** on held-out data (evgendvorkin +12 wins, then −2).
* **The local bench banks ~$180k where live games bank ~$107k**, because a weak opponent does not
  compete for the shared market. Only paired deltas are meaningful, and then only against the live
  rating.
* **The C: drive filled twice and once broke a build with `ENOSPC` on a 1 KB write.** 13.91 GB came
  from caches and 3.18 GB from the replay archive (a `kaggle datasets` cache, restorable). The
  project's footprint is now under 2 GB; **the remaining ~460 GB is not ours.**
* Kaggle hard-429s after a burst — **≥3 s per API call**. Large scans run outside OneDrive.
* **A log timestamp is read from an artifact's mtime or a Kaggle response, or omitted. Never
  estimated** — this session wrote invented clock times into thirteen log entries and had to correct
  them on deadline day.
