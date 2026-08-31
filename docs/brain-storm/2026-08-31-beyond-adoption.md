# Beyond adoption: what our data enables that copying cannot

**Date:** 2026-08-31 · **Agent:** Claude Code · **Status:** brainstorm, plus two decisions
the user took on it (§ Decisions).

The trigger: `max(v48, frontier)` is a **floor** recommendation, not a ceiling. Both are
packages the crowd runs, both families top out around **2,372** live, and the top-10 cut is
**2,820**. Arithmetically, adoption cannot get us there. This file records the alternatives
and what makes each of them ours rather than everyone's.

---

## 1. What we hold that most competitors do not

* **66,132 public episodes / 131,145 seat-rows**, plus working on-demand access to any
  episode's full replay through the CDN (`kaggleusercontent.com/episodes/{id}.json`).
  That is roughly 95 million (state, action) pairs from real ladder play.
* **A validated fingerprint method** (32/32 hash matches): we can tell which route family
  any submission is running, from as early as turn 24.
* **An opponent panel calibrated to live** — reproduces the live final bank to 1.6% and the
  live opponent bank to 3.4%.
* **A fast engine**: 0.129 ms/step on a full board, ~7,800 steps/sec. Search is cheap; this
  was benchmarked and it reversed the project's original assumption.
* And the structural fact everything below rests on: **the farms are separate; the market is
  the only shared state.**

## 2. What the field is not doing

At turn 24, **86% of the top 500 share an opening with someone else**. All three of the
current top teams open with a **single fixed day**. Corpus-wide the median first
self-divergence is turn **136** — and 136 is one of the engine's own information horizons,
not evidence of planning.

The field is: *compile a good plan offline, replay it, patch it with guards.*

**Nobody is playing against the opponent.** That is the gap.

---

## 3. The ideas

### Idea 1 — Know the opponent's supply schedule from day one

**Mechanism.** The opponent's farm state is visible every turn (tiles, money, hands,
unlocked quadrants) and their planting profile is highly diagnostic. Build a
fingerprint → schedule library offline from the replay corpus, identify their family in the
first day or two, and — because a recorded route produces the same units on the same turns
regardless of world (measured: our own SELL volume is constant at 3,943 / 3,971 / 3,960
across every regime) — **we then know when and how much they will dump for the rest of the
season.**

**Why it is ours.** The market is the only shared resource, and roughly 100 units of
standing oversupply moves strawberry from $188 to $52. Selling ahead of a known dump is
money. P-2 and P-3 both attacked this and failed *because there was no opponent model*:
against a mirror, withholding is a gift. Against a known schedule it is not the same move.

**The objection, and why it no longer holds.** `CLAUDE.md` lists predictive opponent
modelling under "do not build". That decision was made in week 1, with no observation of the
top band, and its stated reason was that *the farms are separate, so the opponent's hidden
state has near-zero leverage on your optimal play*. The market is shared and price is the
whole game, so the premise is stale. **The user confirmed this reading on 2026-08-31.**

### Idea 2 — Meter sales against the town's drain rate

**Mechanism.** The town consumes **continuously** — shops every `townShopSellInterval`, the
centre every 24 turns. Absorptive capacity is therefore a **rate, not a stock**. The
revenue-maximising policy holds inventory just under the collapse threshold and releases at
the drain rate. Everyone else dumps on harvest.

**Why it is ours.** This is a *production-timing* problem, and a recorded route cannot do it
because it is fixed. It converts the same volume into a higher average price, and it is
entirely orthogonal to the melon-vs-strawberry argument the field is having.

### Idea 3 — Throughput, not portfolio

Measured and then left on the table: the top three run **three different portfolios** but
agree on something else.

| | top-3 | field median | us |
|---|---|---|---|
| hires / season | 289–303 | 277 | 277 |
| first land day | 5 | 6 | 6 |
| tiles planted | 199 | 187 | 187 |

Melon 11 / 13 / 18, carrot 0 / 7 / 18 — no agreement on what to grow. **Agreement on how
much machine to run.** About one extra hand per day, one day earlier expansion, twelve more
tiles. This axis is perpendicular to the one the field argues about.

### Idea 4 — Make the melon commitment genuinely reactive

The standing finding — *"the opponent is not classifiable above the 72% base rate until day
12"* — was computed from **concurrent** tile counts, and heavy builds replant 1.41×, so the
instantaneous count carries no signal. But **cumulative plantings are recoverable** by
diffing the opponent's tile grid turn by turn: a tile that goes from `None`/`WEED` to a
`PLANT` is a planting event, and that is fully visible.

If cumulative counting classifies at day 2–3 instead of day 12, the whole RPS cycle becomes
monetisable, and Idea 1 gets its early trigger.

**Cheapest possible test:** replay analysis only, no agent code.

### Idea 5 — Choose the two submission slots to be anti-correlated

Rank is `max(slot1, slot2)`. The RPS cycle is measured: melon-heavy and melon-light win
against *opposite* halves of the field. Deliberately holding one of each leaves one slot
well-placed whatever the field composition is. Mechanically free, and nobody discusses it.

### Idea 6 — Reopen search with a live-calibrated fitness

The island GA saturated (closed $50k of a $147k gap, then nothing for 29 generations;
confirm panel −$111k). But its fitness was *margin against a stock executor*. We now have a
panel that reproduces live to 1.6%. The search was not necessarily wrong — its **target**
was.

---

## 4. The honest blocker

Our own executor (`main.py` + `agent/`) tops out at **$88,442** with the portfolio it picks
for itself; adopted routes bank **$100–107k**. Any "write our own" path starts **$15k
behind**. That leaves two viable architectures:

* **Graft** — take production from an adopted route (it is excellent) and replace **only the
  liquidation / market layer** with our own opponent-aware one. Rule 10 permits the guard
  layer to *add*.
* **Or** lift our own executor's ceiling first via Ideas 3 and 2, then add reactivity.

---

## 5. Decisions taken on this brainstorm (2026-08-31, user)

1. **Idea 1's premise is accepted**: `CLAUDE.md`'s "do not build predictive opponent
   modelling" rests on reasoning that no longer holds, because the market is shared.
2. **The Graft architecture is approved** — adopted route for production, our own
   opponent-aware liquidation layer on top. This is also where the originality lives.
3. **Start with Idea 4's data test**, and let its result sharpen Ideas 1 and 2.

## 6. Why this combination is the actual answer

Ideas 1 and 2 together are the thing adoption cannot give us: *be the only reactive agent in
a field of recordings, and point the reactivity at the one resource both players share.*
Idea 4 is the cheapest entry — pure replay analysis — and if it refutes the day-12 finding it
supplies Idea 1 with its trigger.
