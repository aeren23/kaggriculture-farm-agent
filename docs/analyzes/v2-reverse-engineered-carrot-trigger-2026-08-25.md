# V2 reverse-engineering, pass 1 — the field's CARROT trigger, decoded

**Created:** 2026-08-25 · **Author:** Claude Code
**Status: rule found, validated at decision time, and its land source identified.
Implementation blocker characterized precisely — and it is the clearest concrete case
yet for the reactive architecture.**

W-F left one question explicitly open: *what* triggers the top field's binary carrot
decision (0 vs ~20–43 tiles, same team, same opponent). This closes it, from the 71
top-5 replays plus our own 86, with no new data collection.

Script: `docs/research/v2_reverse_engineer_triggers.py` ·
Data: `docs/research/v2_carrot_trigger.csv` (157 rows, re-analyzable without re-parsing
2.1 GB of replays)

---

## 1. The rule

**`PET_CAFE` is the only shop in the engine whose demand list is exactly `["CARROT"]`.**
Shops unlock every 3 days by a seeded draw **with replacement** (1.32.7,
`MAX_SHOP_INSTANCES = 8`), so a game can end with 0, 1, 2, 3+ instances of it.

Pooled across the three genuinely-bimodal top teams (Ryo #1, Crop Dusta #2, Arman #5;
n=43 episodes — junseok #3 and Subramanya #4 always plant carrot and are excluded as
non-discriminating):

| `PET_CAFE` instances | plants carrot | mean carrot tiles |
|---:|---|---:|
| **0** | **0 / 19 — never** | 0.0 |
| 1 | 7 / 13 (54%) | 9.4 |
| **2** | **9 / 9 — always** | 21.1 |
| **3** | **2 / 2 — always** | 24.0 |

**It is not an on/off switch — it is a monotonic quantity rule at roughly ~10 tiles per
`PET_CAFE` instance.** That matches the engine's own demand arithmetic exactly: a
single-product shop contributes **2** demand per `townShopSellInterval` per instance
(vs 1 for a multi-product shop), so each extra `PET_CAFE` genuinely doubles the carrot
the town will absorb.

**`FARMERS_MARKET` — the only other shop carrying CARROT — does NOT drive the decision,
and is mildly *anti*-correlated** (final count: 0.56 in carrot-ON games vs 0.96 in
carrot-OFF). The initial hypothesis ("any carrot sink") was too loose and was corrected
by the data; the engine explains why (4-product shop → 1 demand, half a `PET_CAFE`).

## 2. It is knowable at decision time — checked, because otherwise it is unusable

A season-final count correlating with a mid-season decision could be pure hindsight. So
the count was re-extracted **as known at each checkpoint day**:

| checkpoint | `PET_CAFE` ≥ 1 → carrot ON | accuracy on the confident cells (0 or ≥2) |
|---:|---|---:|
| day 6 | 9 on / 2 off (82%) | 75% |
| day 9 | 11 on / 2 off (85%) | 80% |
| day 12 | 12 on / 2 off (86%) | 84% |
| day 15 | 12 on / 2 off (86%) | **93%** |
| day 18 | 12 on / 2 off (86%) | **97%** |

**The rule's two directions mature at different times, and this matters for
implementation.** "`PET_CAFE` has appeared ⇒ plant carrot" is already 82% reliable at
**day 6**. "`PET_CAFE` count is 0 ⇒ don't" is only reliable from **day 15–18**, because
an early 0 does not mean the shop will never appear.

**The field's own behaviour confirms the mechanism rather than merely correlating with
it:** their mean first-carrot-planting day is **20.6** (range 11–26) — i.e. they act
*after* the signal has firmed up, not on day 3. A latch-once-at-day-7 design (our own
`YARN_STORE` architecture) would be the **wrong** shape here; this needs continuous
re-checking, the S-3 pattern.

## 3. Our own agent is completely blind to it

| `PET_CAFE` count | our episodes | our carrot tiles |
|---:|---:|---:|
| 0 | 39 | 2.7 |
| 1 | 29 | 2.8 |
| 2 | 15 | 2.8 |
| 3 | 2 | 3.0 |
| 4 | 1 | 3.0 |

Flat. **47 of our 86 live games (55%) had at least one `PET_CAFE`; 18 (21%) had two or
more — the cell where the field plants carrot 100% of the time — and we planted ~3 tiles
in every one of them.**

## 4. Where the field's carrot land comes from — measured, not assumed

The obvious worry was that they simply have more land. **They do not.** Across all five
top teams (6 episodes each): **every one runs exactly 3 unlocked quadrants — same as
us** — and their empty-tile census (0.3–9.5 free tiles at days 12/18/24) is the same
tight range as ours (1–11).

So carrot **displaces** something. W-C's portfolio deltas say exactly what:

| | melon | strawberry | carrot | wheat |
|---|---:|---:|---:|---:|
| top-5 | 12.6 | 31.2 | **12.1** | 38.8 |
| us | 19.8 | 33.8 | **2.8** | 36.1 |
| **delta** | **−7.2** | −2.6 | **+9.3** | +2.7 |

**Carrot's land is the melon reduction — the exact tiles W-B.0 already priced as a GO
($33.70/tile-day marginal melon vs $56.19 carrot).** Three independent analyses
(W-B.0's marginal economics, W-C's portfolio comparison, and this trigger rule) now
converge on the same 7–9 tiles.

## 5. Why W-B.1's approach cannot deliver it — the blocker, stated precisely

W-B.1 tried melon→strawberry and wheat-replant→carrot; both failed on the feed-chain
coupling. But there is a **second, harder** blocker specific to carrot that W-B.1 found
by calculation before building:

**One-time crops carry a hard decay clock**: `max_lifespan_step = (planted_day +
max_yield_day + 1) × 24`, and `_decay_plants` enforces it regardless of watering. For
CARROT (`max_yield_day = 3`) that is **4 days**. MELON's is 13. **Carrot therefore
cannot inherit melon's recorded schedule under any circumstances** — a carrot planted
where a melon was, harvested when the melon was, is a weed six days before the harvest
fires.

**Carrot needs its own tight plant → water → harvest cycle, scheduled within ~3 days.**
That is a *scheduling* capability, not a table edit. And our recorded route's crew has
no room where it is needed:

| resource | days 0–9 | days 10–20 | **days 21–27** | days 28–29 |
|---|---:|---:|---:|---:|
| idle crew cells (`PASS`, LOW table) | 331 | 284 | **9** | 87 |
| free tiles (measured, seed 7002) | 1–24 | 2–9 | 5–11 | 13–38 |

**Days 21–27 — exactly when the field plants its carrot — our crew is 99.7% saturated
(9 idle cells out of 2,041).** The early window has crew (331 idle cells across days
0–9) but its free tiles are transient: the route itself fills them within 1–3 turns.
Days 28–29 have both in abundance but are too late to start a cycle.

## 5b. The land is nearly free in live conditions — measured cleanly, under two configs

After the shop-draw RNG confound was found and fixed
([`shop-draw-rng-confound-2026-08-25.md`](shop-draw-rng-confound-2026-08-25.md)), the
cost of simply **deleting** those 8 melon plantings — wheat second life fully preserved,
so the feed chain is intact and `alost` stays at baseline — was measured on the
RNG-matched harness under two opponents, per rule 7:

| opponent | does it sell melon? | cost of freeing 8 tiles | sd |
|---|---|---:|---:|
| `rancher_rita` | no | **−$8,753** | $869 |
| **`clone`** | **yes — 120 units, same as us** | **−$827** | **$81** |

**A 10.6× difference, driven entirely by who else is dumping melon into the shared
market.** Melon's `above_func` is `sq` with `above_target 3.60` — the steepest curve in
the game — so a second seller collapses the marginal price almost completely. Rule 9's
shape once more: the same 8 tiles are worth $1,094 each against a non-melon opponent and
**$103 each** against one that farms melon like we do.

**The live field is the clone-like configuration**: our own route family is 17
byte-identical clones, all selling ~120 melon units, and W-C showed every true top-5 team
grows melon too. So the realistic price of freeing this land is **~$827/episode**, not
$8,753.

**This resets the whole field-plan question.** The melon land was never the expensive
part — W-B.1 failed because of what we put *on* it (strawberry, permanently occupying the
tile and starving the feed chain: `alost` 8 → 78), not because of what we took *off*.
Any land use that clears **> ~$103/tile-episode** is a net win. W-B.0 prices carrot at
$56.19/tile-day — roughly $950/tile over a season — i.e. **~9× the bar.**

## 6. What this means

**The behavioural rule is solved.** It is small, exact, engine-grounded, checkable from
`obs["town"]["unlocked_shops"]` in O(1) every turn, and worth roughly 9–21 tiles of the
game's third-most-valuable land use in 55% of our games.

**Executing it is blocked on scheduling, not on knowledge** — and that is a different
class of problem from every blocker this project has hit before. Step 7's guard-layer
results were `$0` because the route already claimed the value; W-B.1 failed because
static edits broke hidden dependencies. **This one fails because the route has no
mechanism to schedule a new short crop cycle at all** — which is precisely the
capability a reactive planner adds and a recorded route structurally cannot have.

This is now the **fourth** independent line of evidence pointing the same way (after
W-A's premise refutation, W-F's route-fragmentation measurement, and W-B.1's
feed-chain coupling), and the first one that comes with a fully specified, validated
decision rule ready to be executed the moment the capability exists.

## 7. Honest limits

- **n=43** for the bimodal teams; the decisive `count ≥ 2` cell is 11 episodes. Clean
  (0 counterexamples) but small — treat "≥2 ⇒ always" as a strong prior, not a law.
- The **`count == 1` cell is genuinely ambiguous** (7 on / 6 off). Unlock day is a weak
  tiebreak (ON median day 9, OFF median day 21) but the distributions overlap. Some
  second factor is unidentified.
- **junseok lee (#3) and Subramanya N (#4) do not use this rule** — they plant carrot in
  every game including ones with no `PET_CAFE` at all (2 and 3 episodes respectively).
  A static ~12-tile carrot allocation evidently also works at 2,966 rating. That is a
  *cheaper* thing to copy than the reactive rule, and it is not tested here.
- Nothing in this pass measures whether *we* would gain from carrot — only what the
  field does and why. The land-use economics come from W-B.0 separately.
