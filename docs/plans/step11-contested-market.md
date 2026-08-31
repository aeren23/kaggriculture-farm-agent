# Step 11 — Fix the instrument, then re-decide in the correct regime

> ## !! W-1 WITHDRAWN 2026-08-31 — the premise was an engine-version artefact
>
> The whole justification below was measured under a bare `python` resolving to
> kaggle-environments **1.32.4**, not the pinned live **1.32.7**. On the correct engine
> the shipped build against a mirror reads final **$78,594 against a live $85,345** — the
> bench **understates** our bank by 7.9%, it does not overstate it by 24% — and baseline
> prices read STRAWBERRY **11/51**, MILK **1/1**, MELON **1/31** against live 1/52, 1/1,
> 1/28. The market is already contested; only **WOOL** is not (81 against a live 1).
> Applying the fitted shim on 1.32.7 makes the fit *worse* (curve MAE 6,551 → 11,647).
>
> **What is actually wrong with the bench is opponent strength, not market mechanics.**
> The `field_*` opponents bank **$72k–$77k** where live opponents bank **~$91,800**, and
> against them our bank reads **$100k–$110k** (1.18–1.29× live, not 1.67×). The mirror
> reproduces the live *opponent* bank to within **$600**; `agent_v48` reproduces the live
> *price vector* almost exactly. That points at an opponent panel, which is W-1b.
>
> `contested_market.py` keeps its machinery (both controls passed) and now **raises at
> import** if the engine is not 1.32.7, so the original mistake cannot recur.

**Opened:** 2026-08-31 · **Basis:**
[`bench-invalidation-and-the-realization-gap-2026-08-31.md`](../analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md)

This step exists because the measuring instrument, not the agent, is the binding
constraint. The shipped build sells the same units live and local (3,943 vs 3,969, 0.7%
apart, product by product) and banks **$85,345 live against $105,824 local**; against the
`field_*` opponents built from verbatim live replays it banks **$142.7k–$145.5k**, a
**1.67×** overstatement. Live, STRAWBERRY / WOOL / MILK / MELON all reach the $1 floor and
locally they never do. WHEAT and CARROT — the goods that cannot crash — read identically
in both, which is the control that says the engine is fine and the *contention* is absent.

**No agent work is authorised before W-1 passes its gate.** Every candidate we could
build or adopt would be scored on the same broken instrument, which is how 55784274 went
16W–0L locally and 1279.7 live.

---

## Status board

| work | state | gate |
|---|---|---|
| **W-1** build + calibrate the contested-market shim | **WITHDRAWN 2026-08-31 — wrong engine** | premise refuted on 1.32.7 |
| **W-1b** rebuild the opponent panel to reproduce live | **open, replaces W-1** | reproduce live bank AND opponent bank |
| **W-2** re-decide the portfolio in the correct regime | **DONE 2026-08-31** | frontier > v48 > agent_route locally; live cannot separate the top two |
| **W-3** re-run the endgame levers (P-2, P-3) | **unblocked** | undetermined, not closed |
| **W-4** re-score the v48 adoption | **DONE, folded into W-2** | v48 beats agent_route +5,076 (19-5-0) |
| **W-5** extract frontier_v156 as a WHOLE package | **DONE 2026-08-31** | `agent_frontier/`, all gates passed |

---

## W-1 — the contested-market shim

**Code:** [`contested_market.py`](../research/contested_market.py) ·
[`bench_contested.py`](../research/bench_contested.py) ·
[`calibrate_contested.py`](../research/calibrate_contested.py)

### Design

Exogenous supply is added to the shared market by wrapping `_town_consume` — the one place
the interpreter already touches market inventory and re-derives prices from it. The shim
**never computes a price** (it calls the engine's own `_refresh_prices`) and **never
touches either player's money, shed, tiles or actions**. It models one thing only: *the
difference between our local sparring partner and a real live opponent*. That keeps a
paired comparison paired, and it means the shim cannot be confused for an opponent.

### The gate — deliberately not a win rate

The shim is accepted only when, running our own shipped build against a mirror, it
reproduces all three of:

- [x] **final bank $85,345** — reads **$81,974**, 3.9% low (see the residual below)
- [x] **the live price vector** — reads 9/53, 1/77, 1/1, 1/28 against 1/52, 1/82, 1/1,
      1/28. **Price MAE 1.8**, down from the baseline's 84.1.
- [x] **the live bank curve** at days 10 / 15 / 20 / 25 — reads 16,014 / 24,985 / 47,313 /
      70,494 against 15,809 / 24,052 / 47,336 / 70,431. Day 20 is off by **$23** and day 25
      by **$63**. This was **never fitted against**, so it is the out-of-sample check, and
      it is the strongest single piece of evidence that the shim models the right thing.

**Curve MAE $7,602 → $919. Price MAE 84.1 → 1.8.**

An instrument that cannot reproduce a known answer must not be used on an unknown one.

### Controls, both passing on first measurement

- [x] **zero-injection** — a shim with an empty schedule reproduces the unpatched engine
      **byte-for-byte** ($115,358 both ways). The machinery does not itself move the game.
- [x] **uncrashable goods** — WHEAT and CARROT are never injected and show **zero** floor
      drift at every rate tested. They already match live, so any movement would mean the
      shim was leaking.

### The accepted calibration

`STRAWBERRY 13 · WOOL 7.8 · MILK 10.4 · MELON 6.5` units/day, days 18–30. Held in
`score_contested.py:FITTED`, which is also where the two rejected shapes are recorded.

### Findings

- **Injection must start ~day 18.** Live and local banks agree to within **$150 through
  day 20**; an injection that bites earlier contradicts a measurement we already hold.
  This is a constraint the calibration did not have to guess.
- **The response is violently non-linear.** A uniform 20 units/day from day 0 across the
  four contested goods takes the bank from $115,358 to **$851** — the agent cannot fund
  itself once premium prices vanish. Useful as a bound, useless as a calibration.
- **Uniform rates find the scale but not the shape.** At 8 units/day from day 18 the bank
  reaches $92,820 (live $85,345, price MAE 24.2), but WOOL barely moves (floor 88 against
  a live 1) while MELON overshoots to the floor and stays there (end 1 against a live 28).
  Each good has its own curve steepness and its own live oversupply, so each needs its own
  rate — hence per-product coordinate descent.

### Why per-product descent is close to exact

`market_price` reads a single inventory slot, so a unit of WOOL cannot move the STRAWBERRY
price. The products are separable at the pricing layer; coupling enters only through the
agent's own behaviour (less wool revenue changes what it can afford). That is why the
fitted vector is re-scored **jointly** at the end and graded on the bank curve rather than
on prices alone.

### Two shapes fitted and rejected — recorded so they are not re-tried

* **A WOOL burst that stops early.** WOOL live crashes to $1 then recovers to $82, which a
  constant rate cannot produce. Fitting the stop day on 4 seeds gave a clean 1/93 — and the
  same schedule read **1/1 on 8 seeds**. That is not noise: WOOL's only shop sink is
  YARN_STORE, so its closing price is **bimodal in the shop draw** and a median flips with
  the seed mix. The constant rate reaches 1/77 without depending on which world it lands in,
  and is preferred for exactly that reason.
* **Chasing the last $3,371 of final bank.** Likely structural: the live median pools 60
  episodes against a *mixed* field and therefore averages over opponents of different
  strengths, while the shim applies one contention level to every seed. Matching that median
  exactly under uniform contention would be fitting a distribution with a constant. The
  residual leaves the instrument **slightly pessimistic**, which is the safe direction — it
  cannot flatter a premium-heavy portfolio.

### Known limitations to state when reporting

- The shim models the *aggregate* effect of a stronger opponent's supply, not that
  opponent's decisions. It cannot answer questions about opponent reactivity.
- It is fitted on our own shipped build. Applying it unchanged to a different candidate
  assumes the candidate's own supply is similar; where it is not (a build with far less
  strawberry), the shim over-states contention and the fit must be re-checked.
- Live medians pool 60 episodes across a mixed opponent field. The shim reproduces the
  *median* market, not the spread; variance questions need a distribution of schedules,
  not one.

---

## W-2 — re-decide the portfolio (UNBLOCKED — next)

Under live pricing a STRAWBERRY tile realizes a fraction of its local value while WHEAT
and CARROT realize exactly their local value. "How much premium acreage is right" has only
ever been answered where premium cannot collapse.

**Rule 10 still binds.** The re-decision tells us *which whole package to source*, never
which cells to edit. The fingerprint map in the analysis §2 is how candidates are found and
how the rating their family actually reaches is checked before adopting anything.

## W-3 — re-open the endgame (UNBLOCKED)

P-2 (sell earlier) was found impossible because the shed is always empty; P-3 (hold and
release) measured −$10k to −$13k. **Both were measured in the uncontested market**, where
the price they were trying to exploit does not move. They are undetermined, not closed. The
market is the only state the two players share, so it is the only surface on which a duel
edge can exist at all.

## W-4 — re-score the v48 adoption (UNBLOCKED)

The 864-episode evaluation that chose v48 ran on the broken bench. v48 is live now and is
the right thing to have submitted — its route family reads median 1,865 against our
1,790 — but the *margin* by which it was preferred is not established, and the comparison
should be re-run once W-1 passes.
