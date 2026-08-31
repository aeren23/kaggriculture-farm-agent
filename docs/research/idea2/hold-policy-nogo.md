# The strawberry hold policy: NO-GO, and the reason generalises

**Date:** 2026-08-31 · **Code:** [`hold_policy.py`](hold_policy.py) · [`bench_hold.py`](bench_hold.py)
**Bench:** opponent panel (mirror + v48), 8 seeds × 2 seats × 2 opponents = 32 episodes/arm,
engine 1.32.7

---

## 0. Result

| arm | our bank | opp bank | margin | W-L-T |
|---|---:|---:|---:|---|
| baseline | 84,498 | 92,571 | 0 | 9-15-8 |
| `hold_never` (control) | 84,498 | 92,571 | 0 | 9-15-8 |
| **`hold`** | **85,328** (+830) | **93,105** (+534) | **−284** | 10-20-2 |

The policy raises **our** bank by $830 — the forecast works, and the held stock does sell
higher. It also raises **theirs** by $534. Net margin is **−$284**. **NO-GO.**

## 1. Why, and why it is not specific to strawberry

Holding supply back lifts the price. But **the price it lifts is the price both players sell
at.** Our gain is a common-value improvement, not a differential one, and we additionally
carry the holding risk — so the residual is slightly negative.

> **In a shared market, improving your own realised price by withholding cannot by itself
> produce margin, because the price you improve is the one your opponent also receives.**

That is P-3's −$10,200…−$13,797 result reproduced in miniature, and now with the mechanism
isolated rather than inferred. P-3's own conclusion was "withheld supply is headroom the
opponent sells into". This run says something slightly sharper: even when the withholding is
**correctly timed** — the price forecast is 93% directionally accurate at +3d, measured
independently in [`findings.md`](findings.md) — the duel structure still eats the gain.

**The signal was real and the trade was still wrong.** Those are separate questions and this
project has conflated them before.

## 2. What it implies for the next attempt

Margin needs something that helps us and **not** them. Two shapes:

1. **Sell ahead of a flood** rather than holding through it: we take the high price, they take
   the post-crash one. This is the opposite move. It is currently blocked — P-2 measured that
   our route's shed is empty at every hour, so we cannot sell earlier than we harvest.
2. **Hold a good they are not producing.** Then the price rise accrues disproportionately to
   us. Against a mirror and against v48 — both strawberry-heavy — strawberry is exactly the
   wrong choice for this. The right product is wherever our projected supply share is high.

Shape 2 is directly testable and Idea 1's forecaster already computes both sides' supply, so
the gate is `ours / (ours + theirs)` over the hold window rather than a bare inflow
threshold. **That is the next experiment.**

## 3. Three instrument failures this run exposed, all now closed

Before the arm was interpretable it produced `hold == baseline` three separate times, for
three different reasons that are indistinguishable in the output:

* **The wrapper was never invoked.** `get_last_callable` returns the last callable **by
  insertion order in the module namespace**, and rebinding an existing name does not move it.
  Defining `_HOLD_BASE_AGENT` *before* redefining `kaggriculture_e283_agent` therefore left
  the original as the last callable. `verify_entry_point` cannot catch this — it compares
  `__name__`, and a wrapper shares its base's name. Fixed with a trailing `_HOLD_ENTRY` alias.
  **This affects any future override that wraps behaviour rather than swapping a table.**
* **The thresholds sat outside the signal's range.** `RISE_FACTOR` was guessed at 1.25 when
  the largest 3-day predicted rise in a whole episode is **1.088**, and `INFLOW_MAX` at 6 when
  the opponent's median 3-day strawberry inflow is **42**. Diagnosed by counting gate
  rejections: 310 of 700 turns died on the inflow gate alone, 96 on the rise gate, 0 fired.
* **Every call raised and fell back silently.** A half-applied edit left `_HOLD_INFLOW_MAX`
  referenced but undefined; the wrapper's `try/except → base action` — correct for a
  submission, wrong for a bench — turned that into a perfect baseline impersonation.
  `bench_hold.py` now runs a **preflight** that calls the policy once on a real observation
  and lets any exception escape.

The `hold_never` control (identical machinery, a rise factor no price can reach) reproduced
baseline episode-for-episode in every run, which is what made the other three diagnosable.

---

## 4. The asymmetry follow-up is also closed, and on mechanism

§2 proposed the one version of withholding that could produce margin: hold a good the
opponent is **not** producing, so the price rise accrues to us. `asymmetry.py` measured the
precondition first — our share of projected supply over the hold window — before any policy
was built.

**Share of projected supply, days 10-26, 6 seeds:**

| opponent | product | p50 share | windows above 0.7 |
|---|---|---:|---:|
| mirror | strawberry / milk / wool | **0.50** | **0%** |
| mirror | melon | 0.50 | 6% |
| v48 | strawberry | 0.38 | 1% |
| v48 | **melon** | **0.75** | **53%** |
| v48 | milk / wool | 0.52 | 0-7% |

Against a mirror the share is **exactly 0.50 everywhere** — by construction, and it means
there is no asymmetry to exploit at all against mirror-like opponents. Against v48 only
**melon** separates, because we are melon-20 and v48 is melon-11.

**And that is precisely where holding loses:**

| | share ≤0.5 → realised ratio | share >0.7 → realised ratio |
|---|---:|---:|
| v48 · melon | 0.728 | **0.699** (n=39) |
| mirror · strawberry | **1.505** | — (never occurs) |
| mirror · milk | 1.488 | — (never occurs) |

Where we dominate supply the price ratio is *worse*, and **both figures are below 1.0** —
melon falls about 28% over three days in that window. Where the price genuinely rises
(strawberry, milk against a mirror at 1.49-1.51) our share is exactly 0.50, which is the
pure common-value case §1 already showed yields no margin.

> **Supply share and price appreciation are anti-correlated, and structurally so: your share
> is high precisely because you are the one glutting that good. The good you uniquely
> produce is the good you are crashing.**

So "hold what they do not produce" is self-defeating. **The withholding line is closed** —
not by one measurement, but by the mechanism, in both of its available shapes.

## 5. What is left

Of the two shapes in §2, the first — **sell ahead of the flood** — remains blocked by P-2's
finding that the shed is empty at every hour, so we cannot sell before we harvest. Moving
that requires touching production, which is rule 10 territory and outside the Graft's
guard-layer contract.

That leaves **Idea 3 from the brainstorm — throughput — untested, and it is the one axis the
current top three actually agree on**: hires 289-303 against our 277, first land day 5
against our 6, tiles planted 199 against our 187, while their portfolios disagree completely
(melon 11/13/18, carrot 0/7/18). It is perpendicular to the melon-versus-strawberry argument
the field is having, and nothing in this session has touched it.
