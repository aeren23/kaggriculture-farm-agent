# W-4 plan — opponent-reactive sell-timing layer

**Created:** 2026-08-24 · **Author:** Claude Code
**Status: CLOSED — Phase A NO-GO. Theoretical max gain $2,095/ep < $5,000 bar.**
`agent_route/main.py` and `agent/` are untouched. Phase B was never started.

> **Rules basis.** CLAUDE.md 1–9 in full. Binding hardest here: **rule 7** (any response
> to an opponent signal must be measured in both an arm where that signal is present and
> one where it is absent, and the two must agree in sign); **rule 9** (a preemption
> measured against clones — the current 87.5% — does not transfer to a different opponent
> archetype without re-measurement); and the Architecture section's "Do not build"
> constraint on predictive opponent modelling, whose only named exception is melon-race
> detection.

---

## 0. What problem this is, and why it is the only open item

### 0.1 Verification: this is indeed the one remaining strategic question

Checked against the project's own status documents before writing:

| item | status | source |
|---|---|---|
| W-0 (engine 1.32.7 migration) | ✅ CLOSED | `step4` §W-0, `state.md` |
| W-1 (preemption ON + rescue OFF) | ✅ CLOSED, SHIPPED | `step4` §W-1, `agent_route/main.py` |
| W-2 (market model sync) | ✅ CLOSED, SHIPPED | `step4` §W-2 |
| W-3 (melon block reallocation) | ✅ CLOSED — NO-GO (4 approaches, all failed) | `step5`, `state.md` |
| `agent/` path (Phases 6/7/8) | DORMANT — Phase 6 shipped disabled (v2 loses 6W–44L); Phases 7, 8 not started | `project_plan.md` Status Board |
| Path B (submission `55727292`) | SUBMITTED 2026-08-23; Elo-like score still maturing (match count increasing) — not yet comparable | `kaggle competitions submissions` output |
| **W-4** (opponent-reactive layer) | **OPEN — recorded as "not planned, not forgotten"** | `step4` §W-4 |

**The `agent/` module path (main.py/agent/) is genuinely secondary.** `project_plan.md`'s
Phase 6 is "DORMANT by strategic ruling" — Layer C was built, measured, and lost 6W–44L
(12.0%) because the objective's horizon is shorter than the game's production lead times.
Phases 7 and 8 are "Not started" and "Conditional — not scheduled" respectively. The
`top10-strategy-decision-2026-08-20.md` Path B decision explains why: `agent_route/main.py`
goes 24W–0L where the heuristic agent goes 8W–16L against the same ladder, a 3× ceiling gap.
**This path is correctly parked — do not re-open it without a new finding.**

### 0.2 The problem in one paragraph

> **We are a constant.** Our units-sold cv is 0.017 against the field's 0.529; we sell
> exactly 120 melon units on exactly day 12.96 ± 0.02 in every one of 82 games. Our bank
> correlates with **no** opponent-behaviour feature (all |r| < 0.14). We post ≈$91.4k and
> wait to see if the draw beats it — 20 of 32 losses are within $5,000.
>
> W-0 through W-3 raised the constant. **W-4 is about whether and how to make it
> responsive — or whether the cost of responsiveness exceeds its value, in which case the
> answer is "don't."**

### 0.3 The latest submission

Submission `55727292` (the W-0/W-1/W-2 hardened build, preemption ON, no rescue hires)
was submitted 2026-08-23. **Its Elo-like score is still maturing** — the competition's
rating system stabilises as match count increases, and it has not played enough games yet
for a reliable comparison against prior submissions. **This plan does not depend on that
score and draws no GO/NO-GO conclusions from it.** The local measurement (clone win rate
16.7% → 87.5%, pooled 94–2 / 97.9%, all at 8+ seeds) is the evidence base for everything
below.

**The preemption system is already the sole opponent-reactive element we ship.** It detects
clones by comparing `_public_signature` (hand count, unlocked quadrants, tile-kind counts)
and front-runs their premium SELL orders by one turn. It fires only against near-identical
opponents (`_PREEMPT_MAX_CLONE_DISTANCE = 6`) within steps 120–680.

---

## 1. What the "Do not build" constraint actually permits

CLAUDE.md's Architecture section:

> **Do not build:** … **Predictive opponent modelling**, with one exception:
> **melon-race detection**. Melon has ~158 units of shared headroom, a 10–12 day lead
> time, and the opponent's commitment is publicly visible in `farms[opp]["tiles"]` the
> moment they plant. Cheap, high-value.

The existing preemption system was accepted under this carve-out because `_PREMIUM`
includes `MELON`, and the `_clone_distance` check uses only public `farms[opp]` state.

**What the exception's own reasoning covers, read strictly:**
1. Reading public `farms[opp]["tiles"]` — explicitly named as permitted.
2. Responding to the opponent's visible *commitment* (planted tiles), not predicting
   future actions from a model.
3. Acting on *shared-resource contention* (market headroom), not adversarial counter-play.

**What it does NOT cover, and should not be stretched to cover:**
- Building a general behaviour model (predicting the opponent's route from early actions).
- Estimating the opponent's hidden shed/inventory state beyond what the market reveals.
- Making a strategic plan conditional on an opponent classification ("this is archetype X,
  therefore switch to strategy Y") — this is predictive modelling wearing a thin disguise.

**W-4's scope must fit inside the same carve-out shape:** reactive to visible public
state, acting on shared-resource (market) contention, without a predictive behaviour model.

---

## 2. What signals are actually available, and what they are worth

### 2.1 Public state surface (what `obs` exposes about the opponent)

| signal | source | when observable | already used? |
|---|---|---|---|
| **Tile grid** (`farms[opp]["tiles"]`) — every tile's kind, planted day, yield, watered | public | every turn | by `_clone_distance` (kind counts only) |
| **Hands** (`farms[opp]["hands"]`) — count, positions | public | every turn | by `_clone_distance` (count only) |
| **Unlocked quadrants** | public | every turn | by `_clone_distance` |
| **Money** (`farms[opp]["money"]`) | public | every turn | not used |
| **Market inventory** (`obs["market"]["inventory"]`) — shared, 9 items | public | every turn | by `_market_price` (our sells), not opponent-reactively |
| **Market prices** (`obs["market"]["prices"]`) — shared | public | every turn | by `_PREEMPT_MIN_PRICE_RATIO` (checked but threshold is 0.0, so always passes) |
| **Town** (`obs["town"]`) — unlocked shops, shop instances | public | every turn | not used |

**Notably absent from public state:** the opponent's shed contents, their pending market
orders, their private seed inventory, their action history. **We cannot see what they
sell, only the market's state after they sell it.**

### 2.2 What the replay analysis measured each signal to be worth

From `docs/replay-analyze-55680246/findings.md` §1:

| signal → our bank correlation | value |
|---|---|
| opponent melon tiles | r = −0.052 |
| opponent cow herd | r = −0.008 |
| opponent wheat tiles | r = +0.008 |
| opponent peak crew | r = +0.009 |
| opponent units sold | r = +0.124 |
| opponent hires | r = −0.137 |

**Every opponent-behaviour correlation is inside noise.** This is the single most
important fact for W-4's scoping: the replay data says our bank does not respond to
anything the opponent does, which means any opponent-reactive layer must *change* our
behaviour, not merely *read* their state.

### 2.3 The one signal that IS strongly correlated — and was tested and rejected

Melon sell-collision: corr(price, our sell lead) = +0.857, win rate 84% vs 17%. **But the
control split killed it:** our bank moves +$127. Collision marks the strong archetype; it
does not cost us money (`findings.md` §3).

> **Do not re-open melon-race detection on this evidence.** The plan (`step4` §5) closed
> it at +$127, and the closure is measured, not assumed. Any reopening needs a *new*
> finding, not a re-analysis of this one.

---

## 3. Candidate mechanisms — what an opponent-reactive layer could actually do

Given the constraint surface above (must use only public state, must not predict
behaviour, must act on shared-resource contention), there are exactly three families of
response:

### 3.1 Market-inventory-responsive sell timing

**The idea:** instead of selling on a fixed schedule (which is what the recorded route
does — 120 melon on days 10–18, fixed to the turn), read `obs["market"]["inventory"]`
and shift sell timing to exploit or avoid inventory extremes.

**What it could change:**
- If the market for a premium good (MELON, MILK, WOOL, STRAWBERRY) has been flooded
  since our last sell (inventory significantly above I0), defer our sells by 1–3 turns
  to let town consumption drain it.
- If the market is unexpectedly scarce (inventory below I0), accelerate our sells to
  capture the hinge/scarcity premium before it dissipates.

**Why this is inside the carve-out:** it reads the *shared market*, not the opponent's
private state; it responds to the *actual price environment*, not a predicted opponent
action; and it is the exact same shape as the preemption system (which already shifts sell
timing based on clone detection and future sell quantities).

**What is NOT known (and must be measured, not assumed):**
- Whether the recorded route's fixed sell timing is *close to optimal anyway* — if the
  route was recorded from top-performing episodes, its timing may already be
  coincidentally well-placed.
- Whether deferring a sell actually captures a price recovery, or whether the drain rate
  (town consumption) is too slow relative to both sides' production to produce a
  meaningful price swing within the deferral window.
- Whether the `_repay_shift` mechanism (which already defers sells to the next turn when
  preemption fires) can be cleanly extended to multi-turn deferrals, or whether the
  trace's own downstream SELL orders assume the upstream sells have already executed
  (creating shed-overflow or shed-dependency issues).
- Whether any deferral strategy loses more from delayed liquidation near end-of-season
  than it gains from better prices mid-season.

**Engineering cost:** LOW to MEDIUM. The infrastructure already exists (`_preempt_shift`
/ `_repay_shift` demonstrate the pattern of intercepting and rescheduling sell orders
from a recorded trace). A market-responsive variant would:
1. Read `obs["market"]["inventory"]` for the item about to be sold.
2. Compute the current price vs. the expected price after town consumption drains for
   1–3 more turns (using the already-synced `_market_price` function).
3. If the expected price improvement exceeds a threshold, convert the SELL order to a
   deferred one (via the existing `_SHIFT_STATE` mechanism).
4. Repay the deferred sell within a bounded window (to avoid unbounded deferrals near
   end-of-season).

### 3.2 Opponent-tile-count-responsive melon volume

**The idea:** read `farms[opp]["tiles"]` on an early day (the opponent's melon commitment
is visible by day 3 — `findings.md` §3: 12.0 melon tiles vs 5.4, readable "seven days
before our first melon sale"), and if the opponent is running a heavy melon build, cap our
second batch's sell volume to reduce exposure to the contested tail.

**Why this is EXACTLY the carve-out:** this is literally "melon-race detection" as
described in CLAUDE.md's Architecture section — reading the opponent's planted tiles to
respond to shared-headroom contention.

**Why it is probably not worth it (measured evidence against):**
- The replay analysis measured the melon collision's net effect on *our* bank at **+$127**
  (`findings.md` §3). The collision hurts our melon revenue but the opponent's dump
  boosts our other prices by the same amount.
- The second melon batch is worth **$9,020 uncontested and $940 contested** (`step5` §2).
  Capping it saves at most $940 of gross revenue against a contested opponent — and loses
  $9,020 of gross against an uncontested one. **The arms disagree in sign by 9.6×.**
- W-3 tried four ways to replace or retime this block and all four were NO-GO, each for
  a different crew-scheduling reason unrelated to the market signal.

**Engineering cost:** LOW (a conditional on the existing `BUY_SEED` orders, gated by a
tile count read from public state). **But the expected value is ≤ +$127, which is
noise.**

> **Recommendation: do not build this.** The evidence is clear, the measurement is from
> the right source (live replays, not local simulation), and it has been tested with a
> control split. This was the single most promising idea from the replay analysis, and it
> was properly killed. CLAUDE.md's carve-out *permits* melon-race detection — it does not
> *require* it.

### 3.3 Dynamic sell-order prioritisation

**The idea:** the recorded route's sell orders are a fixed list per turn. Instead of
executing them verbatim, rank them by `_market_price()` at the current inventory and
reorder to sell the highest-impact-score items first (they get priority in the 10-order
queue).

**Status:** The agent *already does this*. `_market_price` is called for pricing decisions
and the sell orders are already impact-ranked by the adopted notebook's own logic. The
market-model sync (W-2) corrected this ranking to the 1.32.7 curves. This is not a new
mechanism to build; it is already shipped.

---

## 4. Scoped proposal: market-inventory-responsive sell timing (§3.1 only)

### 4.1 The mechanism

Extend the existing `_preempt_shift` / `_repay_shift` pipeline with a second trigger
condition, operating on market inventory rather than clone distance:

**Current pipeline (per turn):**
1. `_copy_action` → get the recorded action for this step
2. Guards (weed repair, orphan, feed, hires-shortfall) → possibly modify unit actions
3. `_preempt_shift` → if near-clone detected AND premium SELLs are scheduled next turn,
   front-run them into this turn; debit from next turn via `_SHIFT_STATE`
4. `_repay_shift` → if this turn has deferred debits from a prior preemption, reduce
   this turn's sells accordingly

**Proposed addition (inserted after the existing guards, before `_preempt_shift`):**

```
_market_defer(obs, action, step):
    For each SELL order in this turn's market list:
      - Read current market inventory for this item
      - Compute current_price = _market_price(item, current_inventory)
      - Compute deferred_price = _market_price(item, current_inventory - drain_per_turn * DEFER_TURNS)
      - If deferred_price / current_price > DEFER_THRESHOLD AND step + DEFER_TURNS < DEFER_CUTOFF:
            Remove the order from this turn's list
            Register it in a deferred queue (bounded, max DEFER_TURNS delay)
    For any previously deferred orders whose timer has expired:
      - Inject them into this turn's market list (respecting the 10-order cap)
```

**Parameters (all constants, no tuning sweep until measured):**
- `DEFER_TURNS` — how many turns to wait for town drainage (candidate: 24 = 1 day)
- `DEFER_THRESHOLD` — minimum price-improvement ratio to justify the delay (candidate:
  1.10 = 10% improvement)
- `DEFER_CUTOFF` — last step at which deferrals are allowed (candidate: step 600 = day 25,
  leaving 5 days for forced liquidation)
- `DEFER_MAX_QUEUE` — maximum total units in deferred state at once (prevents unbounded
  accumulation)

### 4.2 Why it might work — the structural argument

The existing preemption system proved that sell-timing manipulation against a recorded
route is mechanically sound and does not destabilize the rest of the pipeline. It also
proved that timing shifts are where head-to-head edge lives (clone win rate 16.7% → 87.5%
comes entirely from sell-timing, not from portfolio changes).

The market-inventory signal is a *better* trigger than clone detection for the general
(non-clone) field:
- Clone detection fires against ~9% of opponents. Market-inventory shifts affect all.
- Clone detection requires identifying the opponent's exact route. Market-inventory
  is opponent-agnostic — it responds to the *result* of the opponent's actions, not their
  identity.
- The top 15-team cluster banks $100,898 vs our $91,402 — a $9,496 gap. Even capturing
  20% of that gap through better sell timing would be worth more than the entire clone
  advantage.

### 4.3 Why it might NOT work — the counterargument, stated honestly

1. **The route's timing may already be near-optimal.** It was recorded from top-performing
   public replays. Deferring may lose more from delayed capital than it gains from price.

2. **Town consumption drain is slow.** At `townCenterSellInterval = 24`, drain is 1 unit
   per item per town-centre instance per 24 turns. For items with 0 shop demand (MELON),
   deferring 24 turns (1 day) drains only ~2 units from the shared pool — negligible
   against a 50-unit flood from the opponent. For items with shop demand (MILK: 18
   shops/day), the drain is faster (~18 units/day), which means MILK prices recover
   faster and deferral might actually pay there.

3. **Shed overflow risk.** Deferring a sell keeps units in the shed longer, potentially
   hitting `shedCapacity = 100`. The route's own sell schedule may be timed precisely to
   avoid this, and our deferral could break that constraint.

4. **End-of-season forced liquidation.** Unsold inventory scores zero. Any deferral near
   end-of-season is a pure loss. The cutoff parameter mitigates this but may be too
   conservative or too aggressive.

5. **The correlation evidence says our bank doesn't respond to the opponent — for the
   CURRENT route.** This might mean there's no margin to capture, or it might mean the
   route is leaving margin on the table by not responding. The data can't distinguish
   these.

### 4.4 The measurement plan — before any implementation is authorized

**Phase A: offline analysis (no code changes, scripts only)**

1. **Quantify the price-improvement opportunity in live replays.** For each of the 2,428
   melon sell events in the 83-replay dataset: compute the realized price vs. the
   price-if-deferred-1-day (using measured market inventory from the replay). Aggregate:
   how many sells would have benefited from a 1-day/2-day/3-day deferral, and by how much?
   Do the same for MILK and WOOL (the other steep-curve items).

   **Script:** `docs/research/w4_deferral_opportunity.py`, reading from
   `replays/submission-55680246/`.

   **GO bar for Phase B:** if the theoretical maximum deferral gain (mean per episode,
   averaged across the 83-replay set) is < **$5,000**, the opportunity is too small to
   justify Phase B's real cost — building a new mechanism, 3-arm × 8-seed local
   measurement (64 games), plus full 6-opponent × 12-seed validation (144 games). A
   theoretical maximum is already an upper bound (shed constraints, implementation
   friction, end-of-season cutoff all reduce it); this project learned the cost of
   chasing small theoretical potentials with large engineering investment in the
   strawberry-portfolio investigation (5 allocations tested, all lost, −$8k to −$24k,
   `docs/research/simulation-results-strawberry-portfolio.md`). **If the ceiling is
   below $5,000, stop here — the expected realised value after friction is not worth
   the measurement budget, let alone the engineering.**

2. **Measure shed-capacity headroom at the proposed deferral points.** For the same
   replays, at each turn where a deferral would trigger: what is the current shed
   occupancy? How much headroom exists? Is there a risk of overflow if the sell is
   delayed?

   **GO bar:** if > 20% of proposed deferrals would trigger at shed occupancy > 80,
   the mechanism needs a shed-capacity guard or the risk is structurally too high.

3. **Characterise the drain rate by product.** Confirm town consumption rates from the
   live replays (not assumed from engine constants) — specifically for MELON (no shop
   demand) vs MILK/WOOL (shop demand). This determines how long a deferral must be to
   produce a meaningful price recovery.

**Phase B: implementation and local measurement (if Phase A passes)**

4. Build `_market_defer` as described in §4.1. Initially with conservative parameters
   (`DEFER_THRESHOLD = 1.15`, `DEFER_TURNS = 24`, `DEFER_CUTOFF = 576`).

5. Measure locally with the standard harness (`bench_strategy_1327.py`'s variant
   mechanism):
   - **Arm 1 (clone):** vs the raw public notebook, 8 seeds × 2 seats = 16 games
   - **Arm 2 (ladder):** vs `closer_cleo` / `broker_bea`, 8 seeds × 2 seats = 32 games
   - **Arm 3 (uncontested):** vs `random`, 8 seeds × 2 seats = 16 games

   **GO bar:**
   - All three arms agree in sign (rule 7's decisive clause)
   - Clone-arm win rate ≥ 87.5% (the current level — must not regress)
   - Ladder-arm win rate ≥ 94–2 / 97.9% (must not regress)
   - Worst-seed bank ≥ current in all arms
   - No new health collapse (plost/alost)

6. If GO, extend to the full 6-opponent × 12-seed validation before shipping.

---

## 5. What NOT to do

| temptation | why not |
|---|---|
| Build a general opponent classifier ("clone / high-throughput / weak") | CLAUDE.md explicitly bans predictive opponent modelling. Classification from early actions IS modelling. |
| Re-open melon-race detection | Measured at +$127 with a control split (`findings.md` §3). Do not re-derive what is already answered. |
| Add a strawberry portfolio to capitalize on market scarcity | Measured 5 times, lost every time for crew-throughput reasons unrelated to the market. The `agent/` path owns this problem, not `agent_route/`. |
| Make the route conditional ("if opponent is strong, switch to route B") | (a) We don't have a route B that beats route A, (b) this is predictive modelling, (c) it requires building and validating a second complete route. |
| Adjust the portfolio (melon tiles, cow count) based on opponent state | W-3 measured the melon adjustment (4 approaches, all NO-GO for crew-scheduling reasons). Any portfolio change is trace surgery, which is an order of magnitude harder than sell-timing changes. |
| Trust §4.2's structural argument without measurement | It is an argument, not evidence. Every structural argument this project has made about market dynamics has been at least partially wrong the first time. Phase A exists to check it. |
| Skip Phase A and go straight to implementation | This project's discipline is analysis-before-implementation. Phase A costs one script and an afternoon; Phase B costs a real engineering change to the shipped agent. |

---

## 6. Relationship to the existing preemption system

The proposed `_market_defer` mechanism is **complementary to, not a replacement for,**
the existing `_preempt_shift`:

| | `_preempt_shift` (current) | `_market_defer` (proposed) |
|---|---|---|
| **Trigger** | Clone detection (`_clone_distance ≤ 6`) | Market inventory anomaly |
| **Action** | Front-run next turn's sells into this turn | Defer this turn's sells to a future turn |
| **Direction** | Sells EARLIER | Sells LATER |
| **Opponent scope** | ~9% of field (clones only) | All opponents |
| **Risk** | Shed may lack the units (mitigated by `_projected_shed`) | Shed may overflow / end-of-season loss |
| **Measured value** | 16.7% → 87.5% clone win rate | Unknown — Phase A's job |

The two fire on different conditions and push timing in opposite directions. This is
architecturally clean: preemption exploits a specific opponent's predictability;
market-deferral exploits the market environment all opponents create. They should not
conflict unless both fire on the same turn for the same item, which the
`_SHIFT_STATE["due"]` check already prevents (preemption won't fire if a deferral is
outstanding, and vice versa).

---

## 6a. Phase A results — NO-GO (measured 2026-08-24)

**Script:** `docs/research/w4_deferral_opportunity.py` — 83 live replays, 8,777 premium
SELL events analysed. Output:
`docs/research/w4_deferral_opportunity_results.txt` (report),
`docs/research/w4_deferral_opportunity.csv` (per-sell detail).

### Price-improvement ceiling

| deferral | mean/ep | median/ep | min/ep | max/ep |
|---|---:|---:|---:|---:|
| 1 day (24t) | **$2,095** | $1,911 | $365 | $5,047 |
| 2 days (48t) | $1,948 | $1,737 | $468 | $5,855 |
| 3 days (72t) | $1,971 | $1,772 | $249 | $8,010 |

**Best window is 1-day deferral at $2,095/episode — less than half the $5,000 GO bar.**

By product (1-day deferral mean):

| product | gain/ep | explanation |
|---|---:|---|
| MILK | $878 | Highest — drain rate -8.7 units/day lets prices recover |
| STRAWBERRY | $809 | Second — drain rate -12.6 units/day, fast recovery |
| WOOL | $406 | Moderate — drain -6.0 units/day, fewer sells |
| MELON | **$2** | Negligible — drain only -0.9 units/day, price barely moves in 24 turns |

**MELON's drain is structurally too slow.** Town consumption at
`townCenterSellInterval = 24` with no shop demand removes ~0.9 units/day from the
shared inventory. A 1-day deferral recovers a $2/episode theoretical ceiling — confirming
§4.3's counterargument that melon deferral is worthless, which also reconfirms why
melon-race detection (§3.2) measured at +$127.

### Drain-rate characterisation (measured from replays, not assumed)

| product | drain turns | mean drain/turn | effective drain/day |
|---|---:|---:|---:|
| MELON | 3.8% of turns | -1.00 | -0.9 |
| MILK | 16.8% | -2.17 | -8.7 |
| WOOL | 11.0% | -2.27 | -6.0 |
| STRAWBERRY | 19.4% | -2.70 | -12.6 |

### Shed-capacity headroom

Mean shed occupancy at sell points is **17.8 / 100**. Deferrals hitting a shed > 80
occupancy represent only **0.8%** of the total. Shed capacity would not have been a
structural blocker to deferral, but the low price-improvement ceiling makes this moot.

### Win/loss split

| group | n | 1-day gain | 2-day gain |
|---|---:|---:|---:|
| Wins | 51 | $1,968 | $1,779 |
| Losses | 32 | $2,298 | $2,217 |

Losses show slightly higher theoretical gain (the opponent floods the market harder in
games we lose), but both are far below the bar.

### Verdict

**NO-GO.** The theoretical ceiling ($2,095/ep at best window) is an upper bound computed
with perfect oracle knowledge of the future inventory trajectory. The realised value
would be lower due to:
- Oracle bias (the live agent cannot see future inventory)
- End-of-season cutoff preventing late-game deferrals
- Implementation friction (imperfect trigger thresholds)
- Partial fills and order-queue contention

At less than half the $5,000 GO bar, even doubling the estimate would not clear it.
**Phase B was never started. No code was changed.**

---

## 7. Timeline estimate and the September 30 deadline

| phase | effort | elapsed | prerequisites |
|---|---|---|---|
| Phase A (offline analysis) | 1 script, ~2 hours coding + ~30 min runtime | 1 session | replay data (already exists at `replays/submission-55680246/`) |
| Phase A GO/NO-GO decision | read the output | same session | Phase A script output |
| Phase B (implementation, if GO) | extend `_market_defer`, ~3 hours | 1 session | Phase A GO |
| Phase B measurement (standard harness) | ~1–2 hours runtime (192 games) | same session | Phase B code |
| Full validation (6 opponents × 12 seeds) | ~4–6 hours runtime | 1 session | Phase B GO |
| Submission + live replay pull | 1 session | 1 session | Full validation GO |

**Total if GO: 3–4 sessions.** The September 30 deadline (`docs/spec.md` §1) is 37 days
away. This is well within budget, with room for one round of parameter revision if
Phase B shows a promising direction that needs tuning.

**Total if NO-GO at Phase A:** 1 session, nothing shipped, a measured conclusion recorded
that the opportunity is too small. This is the correct outcome if the data says so.

---

## 8. What this plan explicitly leaves to a later decision

1. **Whether the latest submission's live replays (55727292, score 831.4) should be pulled
   and analysed before Phase A.** The 83-replay dataset is from submission `55680246`
   (score 509.3), which ran without preemption. The new submission runs WITH preemption,
   so the market-inventory patterns may have shifted. Phase A's analysis would be more
   accurate on the new data, but less accurate analysis on existing data is still
   directionally informative.

2. **Whether `_PREEMPT_MIN_PRICE_RATIO` (currently 0.0, effectively disabled) should be
   tuned.** The preemption system has a price-floor check that currently passes all prices.
   If market-inventory analysis shows that front-running into a crashed price is wasteful,
   raising this threshold is cheaper than building `_market_defer`.

3. **Whether the `agent/` path (main.py/agent/) should be un-parked.** This plan does not
   address it. The Path B decision was correct at the time (3× ceiling gap), and nothing
   in this analysis changes it. If `agent_route/` reaches a clear plateau, that is when
   it should be revisited — not before.

---

## Appendix — anchors

| what | where |
|---|---|
| the loss post-mortem this continues | `docs/replay-analyze-55680246/findings.md` |
| the "we are a constant" finding | `findings.md` §1 |
| the melon-race detection rejection | `findings.md` §3, `step4` §5 |
| the preemption system | `agent_route/main.py` → `_preempt_shift`, `_clone_distance`, `_repay_shift` |
| the W-3 NO-GO record | `docs/plans/step5-w3-melon-block-analysis.md` |
| the "Do not build" constraint | `CLAUDE.md` → Architecture — Decided → "Do not build" |
| the latest submission | `55727292`, submitted 2026-08-23; Elo score still maturing — this plan does not depend on it |
| prior plan this continues | `docs/plans/step4-beat-the-field.md` §W-4 |
