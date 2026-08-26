# Public Kaggle notebook research — Kaggriculture

**Date:** 2026-08-24/25. **Method:** `.venv/Scripts/kaggle.exe` (Kaggle CLI 2.2.4),
authenticated, run from the repo root. All notebooks pulled with `kernels pull -m` and
saved under `docs/web-search/notebooks/<slug>/`. No downloaded code was executed —
notebooks were read as JSON (`json.load` + cell inspection) and, where a payload was
base64/base85-encoded, decoded to text for reading only, never `exec`'d or `compile`'d
(consistent with how `agent_route/README.md` already documents its own extraction of
the same family of payload).

---

## 1. Commands run and what they returned

```
kaggle kernels list -s kaggriculture --sort-by voteCount -v
kaggle kernels list -s kaggriculture --sort-by scoreDescending -v
kaggle kernels list --competition kaggriculture -v
kaggle kernels list --competition kaggriculture --sort-by voteCount -v --page-size 100
kaggle kernels list --competition kaggriculture --sort-by scoreDescending -v --page-size 100
kaggle kernels list -s "<term>" --sort-by voteCount -v --page-size 50   # many terms, see below
```

**Caveat on the CLI itself:** every invocation on this Windows/PowerShell-under-Git-Bash
setup throws `UnicodeEncodeError: 'charmap' codec can't encode character ...` when a
kernel title contains an emoji (🌾, 🍅, …), because the CLI writes to a `cp1254` stdout.
The CSV rows print successfully *before* the crash, but the crash truncates whatever
rows would have come after the offending row — several of the plain `-s kaggriculture`
listings above show only 2-3 rows for this reason (real result sets are larger; the
`--competition kaggriculture` and keyword-search-with-a-hit-before-any-emoji queries
returned much longer lists intact). This is a display/encoding artifact of the terminal,
not evidence the competition only has 2-3 notebooks — the `-s "kaggriculture record"`
etc. queries below returned 20-30+ rows each once a later result didn't carry an emoji
early enough to crash first.

**Search terms tried** (`kaggle kernels list -s "<term>"`, `--sort-by voteCount`):
`kaggriculture route`, `kaggriculture replay`, `kaggriculture 3094`, `kaggriculture
record`, `kaggriculture top`, `kaggriculture strategy` (returned **zero** rows — a
genuine empty result, not a crash), `kaggriculture agent`, `kaggriculture reverse
engineer`, `kaggriculture x-ray`, `kaggriculture DNA`, `kaggriculture optimisation`,
`kaggriculture moat`, `kaggriculture GA`, `kaggriculture genetic`, `kaggriculture
imitation`.

Between the competition-scoped listing and the keyword searches, roughly **80 distinct
notebook refs** surfaced. Kaggle's `kernels list` API caps results at 20 per unscoped
search page regardless of `--page-size`, which is why so many overlapping keyword
searches were needed to surface the full set — no single query returns everything.

---

## 2. Notebook inventory (partial — everything actually observed)

| ref | title | author | votes | notes |
|---|---|---|---|---|
| `bovard/kaggriculture-getting-started` | Kaggriculture: Getting Started | Bovard Doerschuk-Tiberi | 773 | official starter notebook |
| `boatlee/v16-rc5-high-score-8c-4s-premium-market-lead` | V16-RC5 \| High-Score 8C/4S Premium Market Lead | boatlee | 250 | **route reconstruction, downloaded & read** |
| `kaitofukami/25-27-strict-future-v27-midgame-meta-reset` | 25/27 Strict-Future \| v27 Midgame Meta Reset | Kaito Fukami | 172 | route family, referenced by other notebooks as a strong opponent |
| `salemali7/3094-score-kaggriculture` | 3094 score \| Kaggriculture | Salem Ali | 69 | **the ~3094 notebook — downloaded & read; this is `agent_route`'s adopted source** |
| `nekkon/the-top-agent-is-a-720-turn-replay-not-a-strategy` | The top agent is a 720-turn replay, not a strategy | Luka Duvanov | 2 | **downloaded & read — key analysis** |
| `destbreso/dissecting-the-top-two` | Dissecting the Top Two | destbreso | 9 | **downloaded & read** |
| `destbreso/a-dna-test-for-agents` | A DNA Test for Agents | destbreso | 16 | **downloaded & read** |
| `destbreso/a-week-four-x-ray-of-the-top-twelve` | A week-four X-ray of the top twelve | destbreso | 8 | **downloaded & read — most important dated finding** |
| `destbreso/island-ga-an-owned-schedule-is-a-moat` | Island GA \| An owned schedule is a moat | destbreso | 3 | **downloaded & read** |
| `destbreso/kaggriculture-what-kind-of-optimisation-is-this` | Kaggriculture: what kind of optimisation is this? | destbreso | 7 | downloaded, partially read |
| `destbreso/mutants-at-the-top-genetic-potential-of-a-replay` | Mutants at the top: genetic potential of a replay | destbreso | 3 | **downloaded & read** |
| `jeffmarcecadet/reverse-engineering-rank-5-thunder-thunder` | Reverse-Engineering Rank #5 (THUNDER THUNDER) | Jeff Marc E. Cadet | 13 | **downloaded & read — the one genuinely adaptive strategy found** |
| `raykkretzschmar/kaggriculture-findings-from-zero-to-top-meta` | Kaggriculture: Findings from Zero to Top Meta | Rayk Kretzschmar | 97 | **downloaded & read — the fullest build diary found** |
| `raykkretzschmar/kaggriculture-rank-your-agent` | Kaggriculture Rank Your Agent | Rayk Kretzschmar | 92 | **downloaded & read — evaluation harness + K320 route notebook** |
| `raykkretzschmar/kaggriculture-reference-agents` (dataset, not a notebook) | Kaggriculture Reference Agents | Rayk Kretzschmar | — | referenced only; **this project's `agent_route/README.md` already explicitly excludes its `_TRACE` blob** — not re-examined here |
| `destbreso/the-leaderboard-has-a-fossil-record` | The leaderboard has a fossil record | destbreso | ~2 | referenced by others, not separately pulled |
| `destbreso/everyone-is-playing-the-same-opening` | Everyone is playing the same opening | destbreso | 4 | referenced by others, not separately pulled |
| `destbreso/the-leaderboard-is-a-habitat-gradient` | The leaderboard is a habitat gradient | destbreso | — | referenced by others, not separately pulled |
| `georgymamarin/kaggriculture-daily-replays-the-live-meta-report` | Kaggriculture Daily Replays: The Live Meta Report | Georgy Mamarin | 24 | not pulled |
| `georgymamarin/kaggriculture-visualized-what-every-crop-pays` | (crop/price visualization) | Georgy Mamarin | — | referenced by rayk's notebook; not pulled |
| `flexonafft/kaggriculture-multi-route-farming-agent` | Kaggriculture \| Multi-Route Farming Agent | Igor Zharov | 86 | referenced as part of the "BL-MDgogo" public-consensus family; not pulled |
| `kunaldesale2408/kaggriculture-2026-v1` | Kaggriculture 2026 V1 | Kunal Desale | 22 | same family; not pulled |
| `boatlee/v21-r1-public-state-route-portfolio` | V21-R1 \| Public-State Route Portfolio | boatlee | 30 | **multi-route portfolio architecture** referenced heavily by destbreso's week-4 notebook; not pulled |
| `mugundhjb/v21-multi-route-agent-sell-divergence-guarder` | V21\|Multi-Route Agent\|Sell Divergence Guarder | MUGUNDH J B | 7 | ships 10 route variants, all byte-identical to known public routes per destbreso; not pulled |
| `andrewsokolovsky/kaggriculture-breaking-the-tie` | Kaggriculture: Breaking the Tie | Andrey Naymushin | 71 | not pulled |
| `stevenleehans/kaggriculture-x544-nah-i-d-win` | Kaggriculture X544 - Nah, I'd Win. | stevenleehans | 26 | not pulled |
| `denizeryilmaz/v111-8c4s-economic-core-premium-lead` | V111 \| 8C4S Economic Core Premium Lead | Deniz | 45 | another 8C4S route variant; not pulled |
| `prvsiyan/kaggle-frontier-lab-strategy-improvement` | Kaggle Frontier Lab \| Strategy Improvement | prvsiyan | 56 | not pulled |
| `romanrozen/strong-barnyard-economist` | [STRONG] Barnyard Economist | Roman Rozen | 59 | referenced as an early melon/timing source by rayk's diary; not pulled |
| `web3cainiao/kaggriculture-v21-tactical-memory` | Kaggriculture v21 Tactical Memory | webcainiao | 6 | not pulled |
| `koushikkumardinda/kaggriculture-starter` | Kaggriculture Starter | KOUSHIK KUMAR DINDA | 14 | starter-tier, not pulled |
| ~50 further refs (Kaito Fukami's other version notebooks, several `beicicc`/Kun Zhang `C0x` herd-experiment notebooks, `llccqq624`'s "Adaptive Shop Guard"/"Premium Queue Split"/"Counterbook" series, `destbreso`'s remaining ~15-notebook analysis series, `georgymamarin`'s datasets, etc.) | — | — | — | enumerated in raw `kernels list` output but not individually pulled — see §4 |

---

## 3. Per-notebook strategy summaries (notebooks actually read)

### 3.1 `salemali7/3094-score-kaggriculture` — "HarvestForge-X"

**This is the notebook `agent_route/main.py` in this project is adopted from** (already
documented in `agent_route/README.md`; findings here corroborate, not supersede, that
record). Structure: a base64 blob (`AGENT_B64`) decoded and SHA-256-verified against
`EXPECTED_MAIN_SHA = d39dba50793d9777c990347443bf0c481c78adaea86055f6f6b0600dcfcd9f2e`
— matches this project's own recorded hash exactly.

The decoded payload's own docstring (readable without executing it) says explicitly:
*"BL-MDgogo-10C4S-R0: public-replay consensus route with generic execution guards. This
is a behavioral reconstruction from twelve public traces, not either team's hidden
source policy. Clone preemption is disabled in this experiment."*

Notebook's own markdown: reconstructed by comparing three public replays (episode IDs
`92165990`, `92185587`, `92223213`) of "a previously high-performing submission" whose
field schedule was identical across the three and whose market schedule agreed at
**99.91%** of decision points — majority-vote reconstruction, not a single replay.
Target: **8 cattle / 4 sheep**, 3 unlocked quadrants, melon/strawberry/wool premium
focus, continuous market liquidation rather than one late sale. Execution layer adapts
to current hand count and repairs `WEED` blockages (state-drift recovery), so it is not
a *pure* fixed tape even though its core is one.

### 3.2 `boatlee/v16-rc5-high-score-8c-4s-premium-market-lead` — "V16-RC5"

**Reconstructed from the exact same three episode IDs** (`92165990`, `92185587`,
`92223213`) as salemali7's notebook, attributed here to "Nikita Lugovoy's high-ranking
submission `55440039`" — i.e. this and salemali7's notebook are two independent
extractions of the **same underlying route**, which is exactly why destbreso's DNA/X-ray
notebooks (§3.3–3.5) find them to be one family ("BL-MDgogo").

Adds one mechanical layer on top of the raw route: a **one-turn premium market lead** —
for MELON/MILK/STRAWBERRY/WOOL, if the current turn has no town demand and the shed
already holds enough stock, move part of next turn's scheduled `SELL` forward by one
turn (conserving total quantity, `s + (q-s) = q`). Reported 60/60 wins over 30 seeds
both seat orders against the "reconstructed core" baseline, and clean sweeps (24-0) vs.
several other public artifacts (Kaito V27, Rayk C71, an "llcc" notebook) — self-reported
local numbers, not leaderboard scores.

Livestock ramp from the decoded replay: 1 cow/4 sheep at step 0 → 8 cows by step 192,
sheep held flat at 4 the whole game. Land bought on **exactly days 6 and 10** — the
$4,000 SE quadrant never bought.

### 3.3 `nekkon/the-top-agent-is-a-720-turn-replay-not-a-strategy` (Luka Duvanov)

The single most load-bearing finding of this research pass, and it is a **measured**
claim, not a restatement of what the notebooks themselves say. The author built an
extractor that pulls agent source out of four common encodings public agents use
(`%%writefile`/`%%agentfile` magics, long quoted base64/base85 blobs, split-part
variables) and confirms directly: **V16-RC5's `main.py` decompresses to a 720-entry JSON
list — one full `{"farmer", "hands", "market"}` action per turn of the whole season —
wrapped in a small reactive shell** (weed repair + hand-count alignment). Turn 0 alone:
`HIRE ×5, BUY_ANIMAL COW, BUY_ANIMAL SHEEP ×4, BUY_SEED MELON ×5, BUY_SEED WHEAT ×5,
BUY_PRODUCT WHEAT ×14`.

Two measured findings that should change how this project (and anyone) evaluates local
progress:
1. **Money against `starter` barely moves even when real strength changes a lot.** The
   author's own rebuild went from **3.0% → 8.0% win rate** against five real public
   agents (boatlee/V16, kaitofukami, pilkwang, romantamrazov/"Hamburger", salemali7) —
   a **+167%** relative win-rate change — while mean money against `starter` moved only
   **+15%** ($68,052 → $78,692). `starter` never touches the market, so price holes stay
   open the whole game and inflate every farm's apparent quality uniformly. **This
   directly reinforces this project's own rule 6/9 concerns about single-configuration
   benchmarks** — `starter` is confirmed (again, independently) to be a weak proxy for
   real strength, exactly as this project's own `docs/state.md`/CLAUDE.md already treat
   it ("near-worthless benchmark").
2. **Seed noise dwarfs most tuning changes.** Per-seed mean money on the *same* rebuilt
   agent against the same opponent mix ranged **$21,995 to $60,678** across 10 seeds —
   a $38k spread from seed alone, larger than any single design change the author
   measured. Ten seeds was explicitly called "may still be too few."

Turn-mix diagnosis (one seed, one episode, classified by unit-turn): V16-RC5 spends
**43% of unit-turns walking/idle**, the author's own agent (before rebuild) **63%**.
Watering (1,010), harvest (390), plant (199), CARE (967) dominate V16-RC5's turn budget;
264 total hires across the season (Fibonacci-cost hiring, cheap). The author's own
allocator (revenue-per-tile optimum) wanted **27 head of livestock**; the actual public
route runs only 8 cows/4 sheep — correctly, per the author's own re-derivation, because
the true binding constraint is **unit-turns per animal-care cycle**, not tile count.

Fertilizer has **zero town drain** (no shop lists it, town centre skips it) — selling it
prices on the shallow glut branch only; the author over-sold it (371 vs V16's 300 units)
and banked far less, concluding fertilizer is better spent on strawberry (doubles 4
scheduled yields) than sold raw.

Market-model correction for **engine 1.32.7**: CARROT/TOMATO/EGG's `hinge` below-curve
is linear in `x/T` plus `8.0·max(0, x/T−1)²` past knee `T`; for two of the three
products, `T` sits *above* what the town eats all season at median demand, so the
quadratic term can never fire under normal play — a finding that matches this project's
own CLAUDE.md 1.32.7-migration notes closely.

### 3.4 `destbreso/dissecting-the-top-two`

Analyzed **653 episode-seats across six corpora**: every episode Kaggle serves for the
*current* rank-1 (カワシギ) and rank-2 (Thomas Tschinkel) submissions, plus pre-1.32.7-update
captures, all on engine 1.32.7.

**Every one of the six corpora plays exactly one opening (turn-24 signature), and it is
the same opening across all six** — matching the "BL-MDgogo" public-consensus lineage
(the same family §3.1/3.2 belong to; corroborated against
`raykkretzschmar/kaggriculture-rank-your-agent`, `flexonafft/kaggriculture-multi-route-farming-agent`,
`kunaldesale2408/kaggriculture-2026-v1`). **Above 3,000 rating, this is (or was, as of
this capture) a contest of mutation quality on one shared public chassis, not
independent strategy design.**

The chassis is **multi-route**: it carries at least two full-season portfolios selected
early by game state — **route A (melon 20 / strawberry 34)** and **route B (melon 12 /
strawberry 42)** (a 12/34 hybrid appears in small numbers for Tschinkel). The one thing
that visibly moved across the balance change and correlates with winning:
**bias toward route B** (less melon, more strawberry — the more "absorption-shaped"
portfolio, matching CLAUDE.md's own analysis that strawberry realizes far above base
price). カワシギ's pre-update mix was 69% route A; カワシギ's post-update king (rated
3,196) runs **89% route B**. Tschinkel was already B-leaning (64%) and stayed there
(72%).

Two adaptation "philosophies" run on the same chassis at the same rating: カワシギ
varies **wheat purchase quantities per game** (a closed feed-buying loop); Tschinkel
keeps wheat nearly scripted (3-10 distinct values across a corpus) and tunes the herd
mix / route bias instead. **Both hold hires at exactly 277** for the season and land at
2-3 quadrants.

X-ray instrument (turn-by-turn: green = matches corpus mode, amber = only market channel
differs, navy = plan/farmer/hands differ) shows the shared texture: green early, then a
widening amber/navy band through midgame. Tested and rejected the "hidden second plan"
hypothesis — re-grouping by portfolio barely reduces divergence, and ~2/3 of the
divergent minority is a singleton unique to one episode, i.e. genuine per-game
adaptation, not a hidden third route. **Divergence anchors to hour 1 of each in-game
day** (not hour 0 — hour 0 is the decision hour itself; by hour 1 the engine has reset
every unit and rehired), persists at ~0.95 turn-to-turn within a day, and only ~0.61
survives the overnight reset — "the day is the module," these agents are thirty
day-programs chained through a nightly resync bottleneck, not one continuous 720-step
policy.

**Nobody in this corpus entered the convex/rebalanced goods** (carrot, tomato, egg) even
after 1.32.7's hinge change — both teams still sell only fertilizer/wheat in bulk plus
strawberry/milk/wool as premium lines and melon sized to absorption. *(Superseded by
§3.6 below — one week later this was no longer true of the actual top 5.)*

### 3.5 `destbreso/a-dna-test-for-agents`

A technical/statistical instrument-building notebook (30-locus "day barcode": hash the
plan channel — farmer/hands/structural/provisioning orders, never sells or quantities —
over each day's **hours 1-4**, the conserved resynchronization window identified in
§3.4, giving one hash per in-game day = one genome). Validated on **160 real teams**:
same-team barcodes match at median 0.93; different-team barcodes match at median
**0.00** (3/4 of 12,720 cross-team pairs share **zero** bands); no unrelated pair in the
sample ever shared ≥2 bands, giving a distribution-free false-match bound of 2.4×10⁻⁴.

Substantive findings for strategy purposes: **Utkarsh #2 (a rank-2-tier agent) is a
direct descendant of the public "legacy" cow-herd route**, forking at in-game day 20 (22
of 30 bands shared). The two then-current leaders sit at 12-20/30 bands from the public
routes — related, but heavily mutated late. **カワシギ's within-agent self-agreement is
only ~0.37** (vs. Tschinkel's ~0.72) — i.e. カワシギ was already, at this snapshot, the
most "live"/least-scripted agent on the board, which foreshadows §3.6's finding that the
whole top band later converged to this behavior. One earlier top stream (Mohamed
Abdelrazik) matched **zero bands against everything** — a genuinely independent
lineage, one of very few outside the public monoculture.

### 3.6 `destbreso/a-week-four-x-ray-of-the-top-twelve` — the most important dated finding

Captured **2026-08-23, reaching into Aug 24 UTC** (i.e. essentially current as of this
research pass). Central claim, and it directly **updates/dates** this project's own
CLAUDE.md architecture-decision framing ("the top of this leaderboard does not run
heuristics... decodes to a route reconstructed from public replay data"):

> **By week 4, the entire current top-5 plays live, adaptive policies, not scripts.**
> Band agreement (plan-channel self-consistency) for ranks 1-5 is **0.18-0.34**, with
> plan agreement after day 3 collapsing toward **0.10** — versus a scripted agent's
> ~1.00. Rank 2 (Subramanya N) even varies its own **opening** (0.57 agreement at days
> 0-3), the exact window that "everyone plays identically" two weeks earlier. **Two
> weeks ago, this kind of plan mobility was one agent's (カワシギ's) trademark; by week
> 4 it is the entry fee for the whole top 5.**

Board composition by texture (X-ray coloring, same instrument as §3.4/3.5):
- **Ranks 1-5 (the live minority):** go navy (plan diverges) by mid-season across almost
  every panel.
- **Ranks 6,7,10,11,12 (the "clade"):** stays green/scripted, but **switches whole
  routes at the episode level** — 2-3 whole episodes per seat leave the plan around day
  7 and never return, i.e. episode-level portfolio route-switching, matching the
  architecture `boatlee/v21-r1-public-state-route-portfolio` documents in the open.
- **Ranks 8-9:** fixed opening for ~10 days, then a dense mixed texture — "fertilizer
  industrialists" (~2,700 fertilizer + ~1,100 wheat units/game, sold in a days-10-29
  mountain).

**Board mechanics that hold across the whole current top-12** (directly useful, and
consistent with what CLAUDE.md and this project's own agent already do):
- **Quadrant order is universal: NW → NE (~day 6) → SW (~day 10).** The 4th (SE)
  quadrant is bought by only 3 of 12 agents (median day 12), and the one buyer with the
  highest median bank in the crawl (MiMi, 101.6k) is one of them — a data point *against*
  this project's own settled position that the 4th quadrant never pays (CLAUDE.md cites
  extensive negative-result testing on this same question from `raykkretzschmar`'s
  diary, §3.7 below — worth re-checking if the SE quadrant is ever revisited, since this
  is one live data point that goes the other way, not a full re-derivation).
- **Watering is delegated almost entirely to hired hands** (88-100% of WATER actions),
  900-1,200 WATER actions/game.
- **Walking/idle is ~half of everyone's unit-turns** (40-46% work / 46-55% movement)
  across the *entire* current top-12, not just weaker agents — logistics tax is
  universal, matching §3.3's finding almost exactly (V16-RC5's 43% there).
- **Crop placement is temporal, not spatial**: what a quadrant grows depends mostly on
  *when* it opened, not which quadrant it is; strawberry/melon concentrate in the NW
  home quadrant (planted day 0).

**The rebalance window (1.32.7's hinge curve) is a standing regime the live top-5 is
now actively harvesting**, contradicting §3.4's snapshot from ~10 days earlier:
**tomato spends 8-15% of turns beyond its convex knee every single day of the
measured week**, with a measured peak tomato price of **$786 against a $60 base (13x)**
paid in a real top game, collected specifically by the live-five band, with the
one-day-old rank 3 (Crop Dusta) collecting the most. **CLAUDE.md's committed portfolio
explicitly excludes carrot/tomato/egg** as part of the 1.32.6→1.32.7 migration
discussion — this notebook is contemporaneous evidence that the very top of the ladder
has since started monetizing exactly the goods this project (and the wider mid-table)
still skips.

**Board-wide texture, all ~2,000 scored submissions (from a separate Aug-14 corpus,
so slightly stale relative to the week-4 crawl but structurally informative):** a
changepoint search (not eyeballed) finds **exactly one hard border in ladder texture,
near score ~950**, separating an "unstable floor" (agents that crash/timeout/act
randomly) from a single "scripted continent" running from **~1,000 to ~3,000** where
the *median* submission plays essentially perfectly scripted (0.2% plan deviation)
regardless of rating — **the intuitive "elite cut" around 2,700 does not exist in this
texture measurement.** Only the **p90** of the distribution climbs from near-zero at
~2,400 to ~0.50 navy by ~2,900 — i.e. going live is a minority strategy chosen only by
the very tip, and in the Aug-14 corpus that minority was led by five submissions of the
team that was then rank 1.

**Author's self-audit against these same instruments** (submitted separately as
evidence the method is fair, not just used to critique others): the author's own
submissions sit *inside* the top-12's work-share band (52.6% vs 40-46%) and *inside*
its bank range, but their **plan is frozen** (band agreement 1.00/0.80, in the same
corner as ranks 6-12) and their **carrot/tomato/egg sales are near-zero** (one
submission sold **zero** of all three across 239 games) — i.e. exactly the two gaps
this project's own committed strategy (route-clone base, no rebalanced-goods
harvesting) would also show if measured the same way.

### 3.7 `raykkretzschmar/kaggriculture-findings-from-zero-to-top-meta` — build diary (C0x → C95)

The single most detailed **methodology** notebook found — a running diary of ~20
successive agent iterations (c14 → C95), each promoted or rejected by explicit
held-out, both-seat, paired-seed gates against the previous best plus at least one
unrelated public family. Selected transferable findings:

- **Action economy table matches this project's own CLAUDE.md numbers closely**: hiring
  ~10 hands costs ~$143/day for 240 extra actions; under-hiring costs more than
  over-hiring inside the cheap Fibonacci region.
- **Melon watering window**: `max_yield_day=12` → bonus window starts `ceil(12/2)=6`,
  ages 6-12, **cap 6** so full watering reaches max around age 10, not 12; 16 tiles × 6
  = 96 melons at perfect execution — missing water in that window is called "a common
  silent leak" (e.g. ~70 instead of ~96), directly analogous to this project's own
  development rule 3 concern about silent no-ops.
- **`CARE` banks +1/day per the engine, not the +2 the written rules state** — the
  author explicitly flags this as a case where "the rules get it wrong; trust the
  source," which matches this project's own stated policy (engine over docs).
- **Fourth-quadrant (SE) expansion was tested extensively and rejected repeatedly**
  (C93, three implementation families, 450 games, 5 seeds): every 4-quadrant variant
  lost **10-0** to the 3-quadrant baseline (C92), including three fully-productive
  public "Seb" reference trajectories that also run 4 quadrants and *also* lost 10-0 —
  i.e. this is not an implementation-quality artifact, the 4th quadrant genuinely didn't
  pay in this author's tested metas. **This closely parallels and reinforces this
  project's own settled `hire_hands`/melon findings method** (rule 9-style — an
  all-or-nothing test at one scale, properly re-tested rather than assumed).
- **Weed-repair engineering matches this project's rule 3 exactly in spirit**: three
  successive iterations (C90 idle-labor-only repair → C91 adds a future-use guard →
  C92 repairs a weed *blocking a currently-scheduled productive action*, which is the
  version that actually wins) — C92's targeted repair alone flipped one recorded
  matchup from a **-7,288 loss to a +3,455 win** by unblocking a single `BUILD_PASTURE`.
- **Market-ordering exploits found live, not designed**: "opening feed denial" (an
  opponent buying 14-19 wheat before this agent's slot-8 order pushes the price up
  enough that the agent's own order only fills partially, starving an animal to death)
  and "one-turn fertilizer/wheat preemption" (an opponent selling one turn before this
  agent's scheduled batch reverses ~$5,300-5,700 of value) were both diagnosed from
  **live loss replays**, not theorized in advance, and fixed with small
  quantity-preserving reorderings (move part of a scheduled sale one turn earlier,
  subtract the same amount from the original slot) — the same "premium market lead"
  mechanism §3.2 (V16-RC5) implements independently.
- **Default submission packaged in this notebook, "K320 adaptive rank1"**: explicitly
  described as *"a public-replay reconstruction of the current rank-one カワシギ
  programmes, not that team's private source"* — a **multi-route portfolio selected by
  shop unlock order**: three 3-parcel routes (10c/4s, 8c/6s, 6c/8s) plus a 4-parcel
  6c/12s route when the Yarn Store unlocks first/second, with clone-aware premium leads
  (4-turn lead vs. the legacy 5-melon/4-sheep opening, 2-turn vs. other near-mirrors).
  Locally: 106-2-0 over 540 games (10-agent league, seeds 9700-9705), BT 2481.9.

### 3.8 `raykkretzschmar/kaggriculture-rank-your-agent` — evaluation harness

A reusable local-ranking tool: 10 documented reference agents in two tiers (tiers 0-5
share one action scheduler and differ only in an economic `POLICY` dict, isolating
economic decisions from pathfinding quality; tiers 6-9 share one production plan and
differ only in market/sell layer, isolating sell-timing quality), ranked by
**Bradley-Terry** (the same family the competition itself uses for final standings)
rather than raw win rate or mean money.

Two findings worth carrying into this project's own evaluation practice:
1. **A documented negative result, with the full ablation shown**: the author tested
   adding geese to a cow/sheep base (32 configurations) — all 32 lost. A controlled
   follow-up (holding animal count, structures, land and feed load fixed, varying only
   composition) found a **16-cow/0-sheep/0-goose** variant beating the baseline by
   **+4,450** on the tuning seeds — but re-run on **held-out** seeds (8000-8005), that
   same variant **lost** 3-9, margin -3,627. The author's stated lesson: *"tune on one
   seed set, decide on another."* This is the same failure mode this project's own
   development rule 7 was written to prevent (Phase 3.5's +$4,912/-$1,974 sign flip).
2. **Root cause for why eggs/geese underperform milk/cows despite EGG's flatter static
   glut curve**: `price_curves.csv`-style static analysis is misleading because **town
   shops continuously drain inventory** — what matters is *shops demanding the product*,
   not the glut curve's steepness in isolation. Milk: 3 shops × 18/day keeps 16 cows'
   worth of milk supply **scarce** (inventory -148, price $266, above the $160 base) all
   season; eggs: only 2 shops × 12/day, and 16 geese's egg supply **gluts** (+104
   inventory, price $42, below the $50 base). This is the same conclusion CLAUDE.md
   already reached independently (cows-not-geese, corrected 2026-08-11/12) — useful as
   an independent public corroboration of that decision, using the same underlying
   mechanism (per-shop demand vs. supply, not glut-curve shape alone).

### 3.9 `jeffmarcecadet/reverse-engineering-rank-5-thunder-thunder`

**The one clearly non-route-clone, non-hardcoded-tape agent among everything read** —
reverse-engineered purely from 19 sampled public replays (no source access), of a team
that was rank #5 (~3124) at the snapshot date (2026-08-11 or nearby).

**"THUNDER THUNDER" plays 19 distinct herd builds across 19 sampled games** (cows 8-12,
sheep 4-10, always 0 geese/carrot/tomato) on top of a **byte-identical fixed opening
skeleton**: day 0 hour 1 always executes `HIRE ×4, BUY_ANIMAL COW 1, BUY_ANIMAL SHEEP 4,
BUY_SEED WHEAT 5, BUY_SEED MELON 5, BUY_PRODUCT WHEAT 5` — modest, cash-conserving, not
an all-in. `BUY_LAND` on exactly days 6 and 10 (3 quadrants, 4th never bought — matching
every other agent read in this research). A **fertilizer race from day 2**: `SELL
FERTILIZER 5` is always the very first market order of day 2, because fertilizer's
market pool is shared, finite, and first-come-first-served.

**The adaptive layer is price-driven portfolio sizing, not opponent-mirroring** — tested
directly: correlating herd choices against the *opponent's* day-9 pen census gives noise
(|r| ≤ 0.22, n=19), while **WOOL price at days 8-10 correlates at r=+0.60 with cows added
after day 10** (and weaker/negative correlations for sheep and milk price respectively).
The agent reads realized market prices in a mid-game window and sizes its herd expansion
accordingly, holding a lean 8c/4s baseline when premium prices read depressed and
expanding toward 10-12c/7-10s when they read healthy.

Other mechanics: **hire schedule ramps to a genuinely large 14 hands/day from day 10**
(most of the field caps near 10 because of the Fibonacci cost cliff — this agent simply
pays the cliff once income covers it, converting into ~3,000 productive unit-actions/game
vs. ~2,760 for the "public clone tape"). A **day-20 wheat replanting spike** (44-48
seeds vs. a 1-8/day trickle otherwise) feeds a 245-285-unit wheat dump on days 24-29,
sold **into the elevated price the agent's own season-long feed-buying created** — a
deliberate self-created-scarcity play. Six steady revenue lines every game: wheat ~420,
strawberry ~270, fertilizer ~250, milk ~225, wool ~130, melon ~110 units.

**Where it loses**: mutual-glut games against other adaptive dairy farms when it
over-expands (its worst sampled game, -$-margin vs. Lazarus Ogero, was also its biggest
herd, 12c/8s — two price-reactive farms both expanding into the same premium goods
crush prices for both); and low-price grinds when it stays lean and gets simply
out-produced. Sample record 9W-10L, but against a draw dominated by the then-top table
(Kaito Fukami, カワシギ, Gillani, Biagioni) — the author reads 9-10 against that draw as
"parity at the summit, not weakness," and explicitly warns against reading raw win rate
without accounting for opponent strength (the same point CLAUDE.md's own §"Head-to-head
ordering INVERTS standalone-bank ordering" makes).

### 3.10 `destbreso/island-ga-an-owned-schedule-is-a-moat`

A methodology/proposal notebook (not primarily a data-report like §3.4/3.6): argues for
**searching for an owned base schedule via a genetic algorithm over a spec-based genome**
(not a raw 720-action stream — critically, because market orders settle by list index,
so splicing two raw action streams via naive crossover breaks the financing chain
between a sale and the purchase it funds; the genome must be a *spec* that a compiler
re-derives the market channel from, making crossover valid by construction).

Key numbers, if taken at face value (this is the author's own unverified claim, not
independently checked here): an engine-exact **relaxed upper bound of ~$229k** against
an idle opponent — **more than 3x** what the public consensus route (§3.1-3.2's family)
banks in the same setting, meaning there is a large theoretical gap between the
reconstructed public route and the ceiling. The bound's optimal mix already includes
**tomato and egg at median demand** (before any scarcity-spike consideration) — directly
consonant with §3.6's live finding that the actual top-5 has started harvesting exactly
those goods. Reports a **pilot result of the searched schedule beating the replayed
consensus route by +7.3k (+12%)** on a disjoint seed panel, with the execution/dispatch
layer alone worth roughly **2x** (same genome: $27k under a reference executor vs. $54k
under the author's own). Author explicitly does **not** publish the found schedule
itself (states this is deliberate, "section 8 says exactly why"), only the method and a
GitHub repo (`destbreso/kaggliculture-island-ga`, MIT) implementing the compiler/GA
framework in the abstract.

### 3.11 `destbreso/mutants-at-the-top-genetic-potential-of-a-replay`

Analyzed 1,482 real episodes of the (then) top-10 submissions. Central technique:
**order-preserving sequence alignment** (not naive index-by-index turn comparison) to
separate three states per position in an agent's route: *same* (plan and market both
match the agent's own medoid baseline episode), *market mutation* (plan matches, market
order differs — the agent has demonstrably varied trading here itself while keeping
plan intact), *plan differs* (off-limits — the plan itself diverged).

Findings: **all ten top agents vary themselves by a factor of 7** in how much of the
episode is "market mutation" (variable-but-plan-intact) — 2 of 10 near 20% of the
episode, the other 8 between 2.6-4.9%. **Fixed-plan-vs-reactive-market are independent
axes**: 3 of 10 hold construction plan almost perfectly rigid, of which 2 also vary
market constantly and 1 barely varies market at all. **Construction blocks are
essentially never reordered or displaced** (<1.2% of unaligned positions explained by a
block moving; 4 of 10 agents show exactly 0% reordering) — i.e. these public routes are
locked to absolute turn index, not merely locked in relative order. **Rank 1 in this
snapshot was the outlier on every axis measured** — medoid self-similarity only 0.474
(vs. 0.98+ for the three most rigid agents), meaning it has no single baseline episode
that stands in for its others; the notebook explicitly declines to claim what this
agent *is*, only that the "recorded route + reactive layer" framework this whole
research pass otherwise confirms does not describe it. Cautionary finding for anyone
tempted to mechanically edit a "tolerated" (variable) site: three crude rewrite rules
were tested and measured, and **all three lost**, the worst (dump-on-mention) losing
~150,000/game across 80 paired games, because selling into a glut curve is close to the
worst possible schedule regardless of which site it happens at.

---

## 4. Dead ends and things not pursued

- **`destbreso/kaggriculture-what-kind-of-optimisation-is-this`** was downloaded and
  partially read (markdown extracted, cut off by a terminal encoding crash mid-read);
  its companion `destbreso/kaggriculture-what-kind-of-game-is-this` was referenced but
  not pulled at all. Time budget did not extend to reading either in full; §0 of the
  partial read establishes it as a synthesis piece built entirely on findings already
  captured from the other destbreso notebooks (§3.4-3.6, §3.11), so the marginal value
  of pulling it separately looked low.
- **`raykkretzschmar/kaggriculture-reference-agents`** (dataset) was not re-examined.
  This project's `agent_route/README.md` already has a considered, dated ruling
  excluding its `_TRACE` blob from ever being used as shipped behaviour (no identifiable
  single licensor per the dataset's own NOTICE) — nothing found in this pass changes
  that reasoning, so it was left alone rather than re-litigated.
- **~50 further notebook refs** surfaced in the raw `kernels list` output (additional
  Kaito Fukami version notebooks, ~10 `beicicc`/Kun Zhang `C0x` herd-experiment
  notebooks, the `llccqq624` "Adaptive Shop Guard"/"Premium Queue Split"/"Dual Market
  Relay"/"Counterbook" series, several more `boatlee` V-series and `destbreso`
  analysis-series entries, `georgymamarin`'s episode/price datasets) were **enumerated
  but not pulled or read** — listed in §2's inventory table only by ref/title/author/
  votes, exactly as returned by the CLI, no claims made about their content.
- **`kaggle kernels list -s "kaggriculture strategy"`** returned a genuinely empty
  result set (header row only, no crash) — noted as a real negative, not a tool failure.
- The CLI's `charmap` `UnicodeEncodeError` crash (see §1) means every listing command
  above should be treated as a **lower bound** on what exists for that query — rows
  after an emoji-titled kernel in the sort order were silently dropped from stdout.
  Re-running the same queries with `PYTHONIOENCODING=utf-8` set on the `kaggle.exe`
  process (not attempted here) would likely recover the missing tail rows.

---

## 5. Assessment — what actually separates the top from the middle

This is a synthesis across everything read above, not any single notebook's claim.

**1. There is one dominant public route family ("BL-MDgogo" / the "public consensus"),
and this project's own `agent_route/` is already built from it.** Multiple independent
extractions (salemali7, boatlee V16-RC5, the K320 notebook, the ten routes shipped in
the V21 guard notebook) all decode to the same or closely-related 8C4S/melon-strawberry
route, reconstructed from the same handful of donor replay episode IDs. destbreso's DNA
instrument (§3.5) and dissection (§3.4) independently confirm this is one tight clade at
the genome/day-barcode level, not several people converging by chance. **This project's
adoption of `salemali7`'s notebook is therefore an adoption of the single most-forked
base in the whole competition, not an idiosyncratic choice** — reassuring for provenance,
but it also means the *marginal* edge this route confers is shrinking as more entrants
converge on it: destbreso's week-4 notebook (§3.6) explicitly finds the current top-5
has moved past this chassis onto live re-planning, and the route-clone "clade" (which
includes both `boatlee`'s and by extension this project's own family) sits at ranks
6-12, not 1-5, in that snapshot.

**2. The single clearest, most-repeated actionable lever inside the route-clone family
is *when* to sell, not *what* to grow.** Nearly every notebook that iterates on the base
route (boatlee's "premium market lead," Rayk's c15/c18/c45/c68/c71/c94/c95 diary, the
Hamburger clone-aware timing, the fertilizer/wheat preemption fixes) converges on the
same mechanism: **detect that a scheduled sale is about to be undercut (by the town's
own drain timing or by a mirror/near-mirror opponent selling first) and move part of it
one turn earlier while conserving total quantity.** This is exactly the mechanism
`agent_route/`'s own `_PREEMPT_ENABLED` flag already implements per its README — this
research pass corroborates that it is *the* standard second-order improvement on top of
the base route across at least four independent public authors, not an idiosyncratic
choice this project made.

**3. The field's mid-table is converged and scripted; the very tip (top-5, as of
2026-08-23) is not, and is specifically monetizing goods this project's committed
portfolio skips.** destbreso's ladder-wide texture measurement (§3.6) finds one hard
border near score ~950 (broken vs. scripted) and essentially no further structure up to
~2,700 — the median agent from 1,000 to 3,000 plays identically scripted. Only the p90
of the very top goes live. And the live top-5's measured gains right now come partly
from **carrot/tomato/egg at their post-1.32.7 convex price knee** (up to 13x base,
"harvested by the live five," 8-15% of turns beyond the knee every day of the measured
week) — a revenue source CLAUDE.md's committed portfolio explicitly excludes. This is
new information relative to what CLAUDE.md's Architecture section states (which is dated
from earlier in the season, before this shift) and is worth flagging back into the
project's own docs as a candidate re-open, though this research task's scope was
external notebook survey only, not re-deriving this project's own portfolio.

**4. The one genuinely different, non-route-clone strategy found (THUNDER THUNDER,
§3.9) is small, legible, and price-reactive rather than opponent-reactive.** It is not a
search or RL system — it is a fixed opening skeleton plus one measurable rule (size the
herd off realized mid-game commodity prices) plus one aggressive, normally-avoided lever
(pay the full Fibonacci hiring cliff, 14 hands/day, once income supports it). This is
the most directly *portable* finding for a heuristic-architecture project like this
one's own `main.py`/`agent/` track: it demonstrates a state-driven decision (herd sizing
from `MARKET_PARAMS`-derived realized prices) that a rules-based `routing.py`/`portfolio.py`
could implement without search, and it independently corroborates CLAUDE.md's own
"~10 hands/day is overwhelmingly correct... the curve turns sharply past ~12" finding by
showing a *counterexample regime* (14/day, income-gated) that only pays because it is
paired with a genuinely larger revenue base, not attempted in isolation.

**5. Nobody who published a notebook is running search/RL over the raw action space in
production — the closest thing found is a proposal (island-ga-moat, §3.10), not a
demonstrated leaderboard result.** That notebook's own +12% pilot figure and 3x-headroom
bound are unverified, single-source claims from one author about their own unpublished
work, presented candidly as a pilot rather than a finished result — worth reading as
"search on this game plausibly has real headroom over the reconstructed route" rather
than as a validated number. This is broadly consistent with CLAUDE.md's own v2 (rollout
planning) being "the intended competitive submission, not a stretch goal" — nothing
found in this pass contradicts that architectural bet, and the $229k-bound-vs-$70k-route
gap this one author reports is, if anywhere close to accurate, a strong independent
argument for continuing to build it.
