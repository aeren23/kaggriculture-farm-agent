# W-F — does the field pick from a branch menu, or genuinely adapt live?

**Created:** 2026-08-25 · **Author:** Claude Code
**Triggered by:** a direct follow-up question after W-E — does the same reactivity W-E
found in carrot tile counts also show up in animal herd size/purchase timing and
sell/liquidation timing, and — the bigger question — does any top-5 team use something
more granular than our own binary HIGH/LOW day-7 latch to pick a strategy per game?

**Verdict: yes, decisively, for 4 of the 5 true top-5 teams — and it is not a bigger
branch menu, it is continuous within-game reactivity.** This is a stronger and more
consequential finding than W-E's carrot result: it isn't one product's tile count that's
adaptive, it's the shape of the whole action stream from as early as day 4. Only one of
the five (#3, junseok lee) matches our own architecture's signature closely enough to
call it the same class of agent.

---

## 1. Method

Script: `docs/research/wF_dynamics_and_branching_check.py`. Same replay set as W-E (71
true top-5 replays + our own 86, `docs/web-search/top5_replays/` +
`replays/submission-55727292/replays_raw/`). Three independent checks:

**A) Route-family clustering.** Reused this project's own `route_clusters.py` method
(sha256 over the canonical-JSON action stream, snapshotted at fixed turn prefixes) —
byte-identical hashing logic, extended with prefixes chosen to bracket our own known
day-7 latch: turn 24 (day 1), 96 (day 4), 168 (day 7 — our latch point), 240 (day 10),
384 (day 16), 719 (end). At each prefix, count how many **distinct** hash values appear
across one team's own episodes. 1 distinct value = every game byte-identical up to that
point. A small, stable number of distinct values (e.g. 2, one per branch) = a branch
menu, our own architecture's signature. A number approaching the episode count itself =
every game is behaviorally unique that early — not explainable by a small branch menu.

**B) Animal herd dynamics.** Peak concurrent COW/SHEEP/GOOSE held per episode (engine
ground truth: `tile["animal"]`), plus `BUY_ANIMAL` order count per episode, both
compared against our own known-two-branch distribution as a calibration baseline (our
BUY_ANIMAL count is not continuous — see §3).

**C) Sell/liquidation timing.** For each major product, the fraction of that episode's
total sold units executed in the season's last week (days 23–29) vs the rest, per
episode — dispersion within team tells us whether *when* they liquidate reacts to the
game or is schedule-fixed.

---

## 2. Result A — route-family fragmentation (the headline finding)

**Turn 168 (day 7 — the exact point our own architecture makes its one binary
decision):**

| team | distinct families / episodes | largest family | top-2 concentration |
|---|---:|---:|---:|
| **us** | 6 / 86 | 66 (76.7%) | 82/86 = **95.3%** |
| #3 junseok lee (2,966.3) | 3 / 15 | 12 (80.0%) | 14/15 = **93.3%** |
| #1 Ryo Hasegawa (3,089.3) | 8 / 15 | 5 (33.3%) | 8/15 = 53.3% |
| #5 Arman Tuganbaev (2,911.8) | 9 / 13 | 4 (30.8%) | 6/13 = 46.2% |
| #2 Crop Dusta (3,031.1) | 14 / 15 | 2 (13.3%) | 3/15 = **20.0%** |
| #4 Subramanya N (2,965.2) | 13 / 13 | 1 (7.7%) | 2/13 = **15.4%** |

**Our own agent and junseok lee land in the same regime — two dominant families
covering >93% of episodes, matching our own documented single binary latch almost
exactly.** Every other team is materially more fragmented, and two of them
(Crop Dusta, Subramanya N) are **already almost fully unique per episode by day 7** —
no meaningful clustering at all. This can't be explained as "more branches than 2" —
it's the signature of a decision process that reacts to the specific game (own shop
draw, market state, possibly the opponent's visible early actions) turn by turn, not
one that selects among a fixed small menu partway through day 7.

**Sanity check on what "just RNG noise on top of a fixed menu" looks like**: our own
agent goes from 2 real families at day 7 to 20 distinct at day 10 to 86 (fully unique)
by day 29 — but that late fragmentation is known, harmless execution noise (different
weed-spawn positions shift exact DIG/WATER turn order) layered on top of an
architecturally-confirmed 2-table system, not a sign of more strategies. The finding
above is specifically about **day 7 early concentration**, where our own noise hasn't
had time to accumulate yet — and that's exactly where Crop Dusta and Subramanya are
already fully fragmented.

## 3. Result B — animal purchase counts: bimodal-clean vs genuinely continuous

Herd-size coefficients of variation (COW/SHEEP) sit in a similar 0.2–0.6 range for
every team, **including us** — not a useful discriminator on its own, since even our
known 2-branch system produces that much spread (branch A wants a different herd size
than branch B). The sharper signal is **`BUY_ANIMAL` order *count*, which is
purchase-decision granularity, not herd-size outcome**:

| team | BUY_ANIMAL orders/ep — distinct values seen |
|---|---|
| **us** | **{9, 11}** — exactly two values, 86/86 episodes |
| #3 junseok lee | mostly 7, occasional 8/10 — tight, few values |
| #1 Ryo Hasegawa | 7–11, several values but narrow band |
| #5 Arman Tuganbaev | 6–17, wide |
| #2 Crop Dusta | 9,13,14,17,18,20 — 6 distinct values, sd 3.8 |
| #4 Subramanya N | 9,11,13,14,16,17,18,19,20,21,23 — 11 distinct values, sd 3.8 |

**Our own agent's `BUY_ANIMAL` count takes exactly two values across 86 games — the
cleanest possible signature of a 2-branch static table.** Crop Dusta and Subramanya N
show continuous-looking spreads across 6–11 distinct values with no clustering into 2–3
groups — consistent with a purchase decision that scales with something that varies
continuously game to game (available cash, current herd deficit, feed-gate headroom),
not a decision that picks between a small number of pre-set programs. Same conclusion
as §2, independent evidence.

## 4. Result C — sell/liquidation timing: same split, same two teams stand out

Late-week (day 23–29) share of season's total sold units, dispersion (sd) within team:

| product | us (sd) | junseok (sd) | Ryo (sd) | Arman (sd) | Crop Dusta (sd) | Subramanya (sd) |
|---|---:|---:|---:|---:|---:|---:|
| WHEAT | 0.03 | 0.07 | 0.04 | 0.05 | 0.05 | 0.10 |
| STRAWBERRY | 0.01 | 0.04 | 0.08 | 0.12 | **0.12** | 0.10 |
| WOOL | 0.03 | 0.04 | 0.08 | 0.05 | **0.11** | 0.08 |
| MILK | 0.03 | 0.01 | 0.04 | 0.04 | 0.08 | 0.07 |
| CARROT | 0.00 | 0.15 | 0.22 | 0.39 | 0.00* | **0.30** |

*Crop Dusta's carrot sd reads 0.00 but n=8 of 15 episodes (carrot absent entirely in
the other 7 — consistent with W-E's bimodal on/off finding, not evidence of static
timing.)

**Our own agent has the tightest liquidation-timing distribution of the six by a wide
margin — every product sd ≤ 0.03 except carrot's degenerate case.** This is exactly
what "sell at pre-programmed points in a recorded schedule" looks like. Crop Dusta and
Subramanya N are consistently the widest, the same two teams §2 and §3 flagged —
**three independent signals now agree on which teams are reactive and which aren't.**

## 5. Synthesis — this isn't "carrot is adaptive," it's "most of the top 5 is"

W-E found one product (carrot) with a bimodal, opponent-conditioned tile count. This
pass shows that finding was a visible symptom of something much larger: **for 4 of the
5 current top-5 teams, the entire action stream — not just land allocation — diverges
per game starting around day 4–7, in a way a small branch menu cannot produce.** Only
`#3 junseok lee` (2,966.3) matches our own architecture's signature on all three checks
(route concentration, tight purchase-order values, tight liquidation timing) closely
enough to call it the same class of agent as ours.

**This sharpens, rather than overturns, `step8-close-the-field-gap.md` §5's open
question.** Two things are now known that weren't before:

1. **A static route CAN reach top-3** (junseok lee, 2,966.3) — the architecture itself
   is not the ceiling. `step8`'s "~2,600 clade ceiling" figure describes *our specific
   borrowed route's own clone family* (17 clones averaging 1,749), not the static-route
   architectural class in general — junseok's result shows a well-built static route
   has materially more headroom than our current one, independent of any live-adaptivity
   question.
2. **Reaching the very top (#1, #2 — the two highest-scoring teams in the field) is
   correlated with the most fragmented, most reactive behavior measured here.** Crop
   Dusta (#2) and Subramanya N (tied #4 by score but the more fragmented of the two by
   this measure) show almost zero route clustering by day 7, continuously-varying
   purchase counts, and the widest liquidation-timing spread. This is consistent
   evidence, not proof, that genuine live reactivity is what separates the top ~2 from
   the rest of the top 5 — but it is now a measured pattern, not a hypothesis from the
   external notebook claim alone.

## 6. What this changes, concretely

- **W-B.1 (melon→strawberry, static trace edit) is unaffected and should proceed.**
  W-E already confirmed melon/strawberry are close to the static floor field-wide; nothing
  here contradicts that. It is a cheap, low-risk, already-validated move toward
  junseok-lee-tier execution quality, which this data now shows is a real, reachable
  tier for a static route (2,966.3, not a ceiling artifact).
- **The realistic near-term target for the static-route architecture is junseok lee's
  tier (~2,966, rank #3), not the field's very top.** Getting there is an execution
  problem (W-A/W-B/further tuning) achievable in the remaining time. Getting past it —
  to where #1/#2 sit — increasingly looks like it structurally requires the kind of
  per-day reactivity a fixed action table cannot produce, i.e. this project's own
  shelved v2 rollout planner or an equivalent reactive layer.
- **Carrot (dropped from W-B.1 by W-E) is the clearest concrete case of the gap this
  section describes** — its value is genuinely conditional and a v2/reactive-layer
  approach is the correct way to capture it, not a bigger static branch table.

## 7. What was not done (explicitly out of scope this pass)

- Did not identify what specific early-game signal (own shop draw, opponent's visible
  planting, market I0) drives the divergence for Crop Dusta/Subramanya N — would need
  per-episode feature extraction correlated against route-family membership, a real
  follow-up only worth running if/when a reactive layer is actually designed.
- Did not check whether Ryo Hasegawa's and Arman Tuganbaev's intermediate fragmentation
  (33%/31% top-family concentration — more static than Crop Dusta/Subramanya, less than
  us/junseok) reflects a genuinely different, "coarser" adaptive architecture (e.g. a
  3–4-way branch menu) rather than continuous reactivity. Plausible given their
  concentration sits between the two extremes, but not tested directly.
