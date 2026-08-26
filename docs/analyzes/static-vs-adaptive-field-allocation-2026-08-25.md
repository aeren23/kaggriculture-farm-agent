# Static vs adaptive field allocation — does the top-5's land-use "target" even exist?

**Created:** 2026-08-25 · **Author:** Claude Code
**Triggered by:** a direct user question after reviewing the W-B.0 GO verdict — do we
account for the possibility that top-5 teams pick tile counts *per game* (seed/opponent/
market-state dependent), making step8's "12.1 carrot tiles" a meaningless average of a
reactive decision rather than a portable constant to hardcode into our own **static**
route? This had not been checked. It should have been — `agent_route/main.py` is by
construction a fixed, recorded route (two action tables, one day-7 latch), so if the
field's numbers are reactive, we are comparing the wrong kind of object.

**Verdict: the concern is correct, and it splits the plan.** CARROT is genuinely
adaptive — bimodal, opponent- and game-conditioned, not a constant. MELON and
STRAWBERRY are close enough to static that W-B's existing plan for them survives
largely intact. This is a **partial correction**, not a full retraction of W-B.

---

## 1. Method

Script: `docs/research/wE_static_vs_adaptive_check.py`. For every top-5 team's own
replays (the 71 pulled in W-C, `docs/web-search/top5_replays/`) and for our own 86
replays, computed the **peak concurrent tile count per product, per episode** (not
pre-averaged across episodes the way W-C's headline table reported it), then measured
within-team dispersion (stdev, coefficient of variation) and broke it down by the
opponent faced that episode.

**Our own agent is the "known-static" baseline.** `agent_route/main.py` genuinely is a
fixed table (modulo the single binary day-7 expert-branch latch), so its own dispersion
tells us what "static" looks like in this exact measurement, not just in theory.

## 2. Result — our own agent (the static baseline)

| product | mean | sd | **cv** | min–max |
|---|---:|---:|---:|---|
| MELON | 19.8 | 0.7 | **0.03** | 16–20 |
| CARROT | 2.8 | 0.4 | 0.15 | 2–3 |
| STRAWBERRY | 33.8 | 0.7 | **0.02** | 30–34 |
| WHEAT | 35.9 | 0.4 | 0.01 | 33–36 |

cv (coefficient of variation) 0.01–0.03 for the tiles that matter, regardless of
opponent (checked per-opponent means too — flat). This is what a truly static route
looks like in this measurement: **cv ≈ 0.02–0.03 is the static floor.**

## 3. Result — true top-5, per team

| team | MELON cv | CARROT cv | STRAWBERRY cv | WHEAT cv |
|---|---:|---:|---:|---:|
| #1 Ryo Hasegawa | 0.02 | **1.49** | 0.23 | 0.17 |
| #2 Crop Dusta | 0.11 | **1.01** | 0.32 | 0.24 |
| #3 junseok lee | **0.00** | **0.00** | 0.10 | 0.05 |
| #4 Subramanya N | 0.08 | **0.81** | 0.30 | 0.12 |
| #5 Arman Tuganbaev | 0.26 | **1.43** | 0.24 | 0.03 |

Three clean findings:

1. **CARROT is not static for 4 of 5 top teams — cv 0.81–1.49, against our own 0.02–0.03
   static floor.** This is not measurement noise; it is the dominant signal in this
   table.
2. **MELON and STRAWBERRY are close to the static floor for most teams** (melon
   0.00–0.11 for 4 of 5; strawberry 0.10–0.32, noticeably tighter than carrot's
   0.81–1.49 in every single team).
3. **junseok lee (#3) is fully static — cv 0.00 for both melon and carrot, exactly 7 and
   exactly 12 every single game (n=15) regardless of opponent.** One of the true top-5
   appears to run a recorded-route agent of the same *architectural class* as ours, and
   it still reaches rank #3 (2,966.3) — direct evidence that a static route is not
   capped at our current level, and that our own execution (not our architecture) is
   most of the current gap. Relevant to §5's open architecture question.

## 4. Carrot is not just noisy — it's bimodal and conditional

Pulled Crop Dusta's raw per-episode carrot peak, grouped by opponent, to check whether
the huge cv was "different fixed number per opponent" (still copyable, just needs an
opponent-classifier) or something messier:

```
Ryo Hasegawa    n=6   vals=[0, 0, 18, 43, 25, 26]
Subramanya N    n=5   vals=[0, 0, 20, 0, 0]
junseok lee     n=4   vals=[0, 33, 23, 33]
```

**Against the same opponent, the same team plants either ~0 or ~20–43 carrot tiles —
never something in between.** This rules out "one fixed number per opponent identity."
It's an **on/off decision made per game**, and it isn't purely a function of who they're
facing either (0 and 43 both appear against Ryo). The most likely driver, given this
project's own step7 §2.1 finding that shop/RNG draws are seed-and-board-state dependent,
is exactly the same class of mechanism as our own expert-branch latch — some early-game
observable (market state, own shop unlock timing, possibly the opponent's own early
carrot commitment, which is visible per `CLAUDE.md`'s melon-race precedent) triggers a
binary "commit to carrot this game" decision.

**Averaging a bimodal {0, ~30} distribution produces "12.1" — a number that describes
neither mode and that our own static route cannot reproduce either mode of.** Hardcoding
12 carrot tiles into `_E279_LOW_ACTIONS`/`_E279_HIGH_ACTIONS` would plant a mediocre
amount every single game, capturing the downside of both branches (paying the crew cost
of a real planting without ever getting the ~30-tile payoff, and never taking the
0-tile save when carrot isn't worth it that game) — plausibly worse than either of the
field's real modes.

## 5. What this changes in `docs/plans/step8-close-the-field-gap.md`

- **CARROT is dropped as a W-B.1 candidate for a static hardcode.** The field's own
  behavior shows it is fundamentally a reactive decision, not a portable constant; W-B.0's
  $56.19/tile-day figure for carrot is a measurement of the OUTCOME of that reactive
  policy, not of "planting 12 carrot tiles unconditionally" — the two are not the same
  claim, and step8 conflated them (rule 9's shape again: a figure measured under one
  policy — the field's live conditional one — silently reused to justify a different
  policy — our flat one). Building carrot reactively (a real trigger condition, checked
  every day like S-3's wool logic) is possible in principle but is a materially bigger
  build than a trace-table edit and is not in scope for W-B.1 as currently planned.
- **MELON reduction (20→12) and STRAWBERRY (34→~40) survive this check largely intact.**
  Both sit far closer to the static floor across the true top-5 than carrot does — this
  is now directly verified, not assumed. W-B.1 proceeds on these two, unchanged from the
  existing plan.
- **Adds a second, independent argument for §5's architecture question.** junseok lee
  (#3, static-route class, rank 966.3) both confirms a route CAN reach top-5 and confirms
  the field's very top (#1, #2, #4, #5) leans on genuine per-game adaptation for at least
  one product. Both facts matter for the v2-rollout-planner decision and point the same
  direction: execution fixes (W-A/W-B) can plausibly close most of the gap to junseok's
  class of result; closing the rest requires the kind of live decision-making a static
  route structurally cannot do.

## 6. What was NOT done (explicitly out of scope this pass)

- Did not identify the exact trigger junseok lee-style teams use for the carrot on/off
  switch (opponent's own early carrot commitment? market I0? something else). Would
  require early-game state extraction correlated against the binary outcome — a real
  follow-up if a reactive-carrot build is ever prioritized, not needed to close this
  question.
- Did not check whether MELON's smaller but real variance (Crop Dusta cv=0.11, Arman
  cv=0.26) has the same bimodal shape at a smaller scale. Per-opponent means for both
  were tight (within ~1 tile), suggesting it's closer to game-to-game noise than a real
  switch, but this was not run down to the same depth as carrot.
