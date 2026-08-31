# The bench measures a different game: the price-realization gap

> # !! SECTIONS 0 and 4-9 ARE RETRACTED (2026-08-31, same day)
>
> **Every local measurement in this document was run under a bare `python` that resolves to
> kaggle-environments 1.32.4, not the pinned live 1.32.7 in `.venv`.** `bench_field.py` has
> always guarded that; the code written for this analysis did not. The guard now exists in
> `contested_market.py` and raises at import.
>
> The premium products' *price parameters* are identical across those versions, which is why
> the error was not obvious -- but 1.32.4 defaults `townCenterSellInterval` to 12 rather than
> 24, **doubling MELON's only sink**, and predates the shop-unlock-with-replacement change
> that drives YARN_STORE and therefore WOOL.
>
> ### What the numbers actually are, on 1.32.7
>
> | | claimed here (1.32.4) | actual (1.32.7) |
> |---|---|---|
> | our bank, local mirror | $105,824 | **$78,594** |
> | vs live $85,345 | bench overstates 24% | bench **understates 7.9%** |
> | strawberry floor, local | 120 | **11** (live 1) |
> | milk floor, local | 6 | **1** (live 1) |
> | melon floor, local | 1 | **1** (live 1) |
> | baseline price MAE | 84.1 | **26.2** |
> | `field_*` overstatement | 1.67x | **1.18-1.29x** |
>
> **The headline thesis -- "the local market cannot crash premium goods" -- is false on the
> correct engine.** Strawberry, milk and melon all essentially match live. Only **WOOL** is
> genuinely uncontested locally (81 against a live 1).
>
> ### What is unaffected
>
> **Sections 1, 2 and 3 stand in full.** They are computed from the live episode dataset and
> live replays and contain no local run: the leaderboard position, the route-family rating
> analysis (v48's family median 1,865 / max 2,372 against a 2,820 top-10 cut), the
> action-stream hash validation (32/32 matches), the top-3 profiles, and the finding that the
> top is no more reactive than we are. **The conclusion that adopting v48 cannot reach top-10
> is unchanged.**
>
> One measurement from the retracted half also survives, because it reads the same on both
> engines: **our own SELL volume is constant** -- 3,943 live, 3,971 mirror, 3,960 against
> v48, and identical product by product (wheat 1,138, melon 120, strawberry 254, carrot 15).
> A recorded route produces what it produces; only the price environment varies.
>
> ### What replaces the thesis
>
> The bench's real defect is **opponent strength, not market mechanics**. On 1.32.7:
>
> | opponent | our bank | **their bank** |
> |---|---:|---:|
> | mirror (`agent_route`) | 78,594 | 91,189 |
> | `agent_v48` | 91,434 | 86,912 |
> | `field_*` (five, recorded from live opponents) | 100-110k | **72-77k** |
> | **LIVE (n=60)** | **85,345** | **~91,800** |
>
> The `field_*` opponents bank ~20% below the live field, which inflates our own bank by
> 18-29%. **Live sits between the mirror and v48**, and the mixture weight is
> over-determined rather than fitted: 0.526 from the final bank, 0.524 from gross inflow --
> two independent quantities agreeing to 0.002. An equal-weight two-opponent panel therefore
> reproduces the live economy with no free parameter, which is what
> `docs/research/bench_opponent_panel.py` now does. The contested-market shim is **withdrawn**;
> applying it on 1.32.7 makes the fit worse (curve MAE 6,551 -> 11,647), exactly as it should
> once the gap it closed turns out to be an artefact.

---

**Date:** 2026-08-31 · **Agent:** Claude Code
**Data:** `georgymamarin/kaggriculture-episodes` refreshed 2026-08-29 (66,132 public
episodes, 131,145 seat-rows, 6,775 teams); `docs/web-search/top5_replays/` (71 replays of
five top teams, seat-resolved by `info.TeamNames`); `docs/replay-analyze-55803849/`
(60 of our own live episodes).

---

## 0. The one-paragraph version

Our agent's **production is competitive with the top of the leaderboard**; its **price
realization is not**. Live and local, the same build sells the *same units of the same
goods* — 3,943 vs 3,969, a 0.7% difference, product by product — and banks **$85,345 live
against $105,824 local**. The missing $15.6k is entirely realized price: live, STRAWBERRY,
WOOL, MILK and MELON all reach the **$1 floor**; in every local configuration available to
this project they never go below **$110 / $166 / $136 / $54**. No local opponent reproduces
live market contention, including the five built from verbatim live replays — against those
the same agent banks **$142,718**, a **1.67x** overstatement. **Every GO/NO-GO this project
has decided on the local bench was decided in a market where premium goods cannot crash**,
which is the regime that determines the value of a premium-heavy route.

---

## 1. Where the leaderboard actually stands

Top-10 cut is **~2,820**; #1 is **3,023.1** (Crop Dusta). We are **rank 1,784 at 1,439.1**
on the 2026-08-29 snapshot (`teams.csv`, `last_submission 2026-08-26` = `55803849`; the v48
submission of 2026-08-29 post-dates the snapshot and has no rows yet).

## 2. Route families: what adopting a public package can and cannot buy

`stream_hashes.csv` gives a sha256 over each seat's action stream cut at turns
24/48/100/136/200/300/400/719. **Two seats sharing a value ran identical actions to that
turn.** The recipe was re-implemented locally and validated against the dataset:
**32/32 hash matches, 0 mismatches** on two live replays pulled from the episode CDN
(`https://www.kaggleusercontent.com/episodes/{id}.json`, which works and is how any future
replay pull should be done).

Fingerprinting our own builds locally (5 seeds) places them on that map:

| build | `h100` | note |
|---|---|---|
| `agent_route` (shipped) | `1d2f338d76feabc4` | 1 distinct across 5 seeds |
| `agent_v48` | `eb87e7254ef1fe1e` | 4/5 seeds; `ea7d40dcf32b3980` on the 5th |

Restricted to a **common recent window (2026-08-22..28)** and to submissions with >=10 rated
complete episodes — the only fair comparison, because early-August `rating_after` values
were recorded at a different point in ladder maturity and under engine 1.32.6:

| family | n subs | median | p25 | p75 | max |
|---|---:|---:|---:|---:|---:|
| **`eb87e7254ef1fe1e` — v48** | 15 | **1,865** | 1,679 | 2,254 | **2,372** |
| `baeebd20bfe6de5e` | 25 | 1,807 | 1,779 | 1,854 | 2,421 |
| **`1d2f338d76feabc4` — ours** | 16 | 1,790 | 1,738 | 1,863 | 1,910 |

**v48 is a real but bounded upgrade**: +75 median and a much better upper tail
(p75 2,254 vs 1,863). **It is not a path to top-10** — its family's best observed member is
**2,372 against a 2,820 cut**. The 2026-08-29 submission was the right move and cannot be
the last one.

> **A reading I made and then had to withdraw, recorded so it is not repeated.** Pooling all
> dates, families `97868990f2d1f0ac` (median 2,682, 78% >=2600) and `fec859248599fc59`
> (median 2,128, max 2,908) look like adoption targets. They are not: **zero** of their
> submissions are active in the recent window; every member is an early-August build whose
> team now sits at 954–2,155. Comparing `rating_after` across ladder eras is rule 7's error
> in a new variable.

**Caveat that bounds all of §2:** the corpus's recent-window coverage tops out at **2,421**
while the real board has teams at 3,023. Per-submission crawl priority means the top band is
under-covered. §2 ranks families *within the covered population*; it cannot see top-10.

## 3. The top does not share a recipe, and is not more adaptive

Seat-resolved from `info.TeamNames` (there is no `TeamIds`; an earlier pass defaulted to
seat 0 and profiled the *opponent* — corrected here):

| team | eps | bank (med) | melon | straw | wheat | carrot | crew | hires |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Crop Dusta (#1, 3023) | 15 | 109,640 | 18 | 32 | 114 | 18 | 12 | 294 |
| Subramanya N (#2, 2941) | 13 | 98,138 | 13 | 36 | 125 | 7 | 12 | 303 |
| Ryo Hasegawa (#3, 2915) | 15 | 113,612 | 11 | 32 | 160 | 0 | 12 | 289 |

Melon 11/13/18, carrot 0/7/18, wheat 114/160 — **three different builds.** There is no
single top recipe to copy.

Distinct action-streams across each team's own episodes:

| team | t24 | t100 | t200 | t400 |
|---|---|---|---|---|
| Crop Dusta | **1/15** | 2/15 | 15/15 | 15/15 |
| Ryo Hasegawa | **1/15** | 2/15 | 14/15 | 15/15 |
| Subramanya N | **1/13** | 8/13 | 13/13 | 13/13 |

**All three open with a single fixed day, exactly as we do.** Two of three are still
near-fixed at turn 100. Corpus-wide, median first-divergence turn is **136 in every rating
band from TOP to LOW** — and 136 is one of the engine's own information horizons, not a
sign of agent intelligence. **"Be more reactive" is not the differentiator.**

## 4. The bank curves: the gap is not where it looked

Money at the last turn of each 0-indexed day (matching
`replay-analyze-55803849/extract_features.py`'s `day = t // 24` convention):

| | d5 | d10 | d15 | d20 | d25 | final |
|---|---:|---:|---:|---:|---:|---:|
| Crop Dusta (#1) live | 37 | 6,885 | 21,732 | 56,407 | 83,974 | 109,640 |
| Ryo Hasegawa (#3) live | 182 | 13,996 | 22,909 | 51,610 | 86,710 | 113,612 |
| **ours live (n=60)** | 46 | 15,809 | 24,052 | 47,336 | 70,431 | **85,345** |
| **ours LOCAL, same build** | 56 | 15,994 | 23,997 | 47,194 | 80,569 | **105,824** |

> A first pass indexed the top teams at `d*24-1` and our own CSV at `d*24+23`, a **one-day
> offset** that manufactured a "$15k of idle cash at day 10" finding. Corrected above:
> local `15,994` now reproduces live `15,809` to within 1%, and the apparent finding is gone.

Live and local track each other **to within $150 through day 20** and then separate:
**-$10.1k over d20-d25 and a further -$10.4k over d25-end.** The divergence is confined to
the liquidation window.

## 5. Identical goods, identical volume, $15.6k less money

Our live episodes against a local mirror of the same build:

| metric | live (n=60) | local mirror | delta |
|---|---:|---:|---:|
| SELL units ordered | 3,943 | 3,969 | +26 (0.7%) |
| gross inflow | 116,092 | 131,694 | **-15,602** |
| final money | 85,345 | 105,824 | **-20,479** |

Per product the volumes are effectively identical — wheat 1,138/1,138, melon 120/120,
carrot 15/15, strawberry 254/256, milk 321/327, wool 178/192. **Nothing is lost in
production, logistics, or execution. The loss is price.**

## 6. Why: premium goods floor live and cannot floor locally

Market conditions our sells actually meet (medians):

| product | LIVE min | LOCAL min | LIVE end | LOCAL end |
|---|---:|---:|---:|---:|
| strawberry | **1** | **120** | 52 | 188 |
| wool | **1** | **96** | 82 | 237 |
| milk | **1** | 6 | 1 | 75 |
| melon | 1 | 1 | 28 | 198 |
| wheat | 25 | 25 | 42 | 48 |
| carrot | 35 | 35 | 56 | 42 |

WHEAT and CARROT — the goods whose curves cannot crash — read **identically** live and
local, which is the internal control: the instrument is not broken, the *contention* is
absent. Market inventory at game end differs by only ~100 units (strawberry 10,036 live vs
9,934 local) and that alone moves the price **188 -> 52**, exactly the steepness
`CLAUDE.md` documents as standing oversupply. **The extra supply is the opponent's**: our
own volume is the same in both.

## 7. No local opponent reproduces the live market — including the ones built to

`agent_route` as seat 0, 4 seeds, against every opponent this project has:

| opponent | our final | straw min | wool min | milk min | melon min |
|---|---:|---:|---:|---:|---:|
| mirror (`agent_route`) | 105,824 | 120 | 178 | 6 | 1 |
| `agent_v48` | 137,146 | 112 | 158 | 108 | 133 |
| `field_99790023` | 142,718 | 110 | 166 | 150 | 54 |
| `field_99810578` | 145,483 | 110 | 166 | 160 | 54 |
| `field_99833486` | 142,714 | 110 | 166 | 150 | 54 |
| `field_99838064` | 145,480 | 110 | 166 | 160 | 54 |
| `field_99913573` | 132,350 | 120 | **1** | 136 | 65 |
| **LIVE** | **85,345** | **1** | **1** | **1** | **1** |

**The `field_*` opponents are verbatim recordings of real live opponents and they are the
worst offenders** — against them we bank $142.7k-$145.5k, **1.67x** the live figure. The
cause is already recorded in `docs/state.md`: a bare recorded stream replayed into a
different world under-produces (an opponent that banked $91k-$126k live banks ~$63k
replayed), so it under-floods the shared market. **The more faithful the opponent's
provenance, the less faithful the market it creates.**

This is the missing explanation for a long list of standing anomalies:

* local benches **saturate** (every opponent loses 24W-0L at h=0), requiring the handicap
  curve to discriminate at all;
* **local ordering has failed to predict live** at least once at full cost (55784274:
  16W-0L local, 1279.7 live);
* premium-heavy allocations **price well locally** — strawberry realizes $120+ per unit in
  every local run and $1 live.

## 8. What is now known to be unsafe to reuse

Any conclusion whose sign depends on the realized price of STRAWBERRY, WOOL, MILK or MELON
was measured in the wrong regime. That includes, at minimum: the strawberry-portfolio
rejection and its 2026-08-27 invalidation, P-2 and P-3 (both sell-timing levers), W-3's
melon work, the melon-20 vs melon-12 comparison, and **the 864-episode v48 evaluation of
2026-08-29**. None of these are shown to be *wrong*; they are shown to be **undetermined**.
Conclusions about WHEAT, CARROT, crew, plant/animal health and no-op rates are unaffected —
those quantities read identically in both regimes.

## 9. The development programme this implies

**Step 1 — fix the instrument before touching the agent.** Build a *contested* market
bench: a calibrated exogenous supply schedule injected into the shared market, tuned per
product until local `price_min` / `price_end` reproduce the live distribution in
`docs/replay-analyze-*/episode_market.csv`. Its acceptance gate is not a win rate — it is
**reproducing our own live $85,345 from our own shipped build**, the number we already know.
An instrument that cannot reproduce a known answer cannot be trusted on an unknown one.
This is cheap (market state is a 9-item vector) and it is the prerequisite for everything
below. It also does not touch the recorded route, so rule 10 does not apply.

**Step 2 — re-decide the portfolio in the correct regime.** Under live pricing, a
STRAWBERRY tile realizes a fraction of its local value while WHEAT and CARROT realize
exactly their local value. The question "how much premium acreage is right" has only ever
been answered where premium cannot crash. Re-run it. Note this is a *route* question, so
rule 10 requires sourcing or rebuilding a whole package rather than retargeting cells —
the re-decision tells us **which package to look for**, and the fingerprint map in §2 tells
us how to find candidates and how to check what rating their family actually reaches.

**Step 3 — the endgame, which is the only genuinely shared surface.** §4 localises the loss
to d20-end and §5 proves it is price, not volume. P-2 and P-3 both explored this and both
were measured in the uncontested market, so **both are undetermined, not closed.** They
should be re-run on the Step-1 bench before any new lever is designed.

**What this programme explicitly does not do:** it does not add reactivity (§3 shows the top
is no more reactive than we are), does not hand-edit route tables (rule 10), and does not
chase another public package as an end in itself (§2 bounds that at ~2,372).
