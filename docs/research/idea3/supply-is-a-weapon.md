# Our supply is a weapon: every attempt to reduce it lost

**Date:** 2026-08-31 · **Bench:** [`bench_late_crop_swap.py`](bench_late_crop_swap.py) ·
[`bench_melon_wave.py`](bench_melon_wave.py) · [`../idea2/bench_hold.py`](../idea2/bench_hold.py)
**Prompted by** the user's observation that every lever built so far acted on *when* we sell,
never on *what we grow* in response to the opponent's classification.

---

## 0. The observation was right and I had closed the axis too early

I had ruled out production-reactive play on the grounds that the portfolio is committed on
day 1. Reading the table shows that is false. **23 of our 34 strawberry plantings happen on
or after day 11**, funded by a single `BUY_SEED STRAWBERRY x23` at turn 264 — three days
after the opponent is 99% classifiable ([idea 4](../idea4/findings.md)). That is 68% of our
strawberry acreage, still open at decision time.

## 1. The measurement

Divert that late wave to each plausible alternative. 8 seeds × 2 seats × 2 panel opponents =
32 episodes per arm.

| arm | our bank | **opp bank** | margin | W-L-T | plost | alost |
|---|---:|---:|---:|---|---:|---:|
| baseline | 84,498 | 92,571 | 0 | 9-15-8 | 1 | 0 |
| → TOMATO | 75,410 | **99,342** | −26,605 | 8-24-0 | 1 | 1 |
| → WHEAT | 73,402 | 97,471 | −28,498 | 5-27-0 | 1 | 0 |
| → CARROT | 73,172 | 97,471 | −28,728 | 5-27-0 | 1 | 0 |

Paired by episode: **−$23,719 / −$23,868 / −$24,098**. Health is clean in every arm, so this
is not a rule-10 dependent-term break — the swap did exactly what it was designed to do.

**The second column is the finding.** When we stop producing strawberry the opponent's bank
*rises* by $5–7k. Our strawberry supply was crashing strawberry for **both** of us; withdraw
it and the price lifts, and the strawberry-heavy opponent collects.

Strawberry is therefore our best line twice over: roughly **+$9–11k to us and −$5–7k to
them**, about $15–18k of margin from one crop.

## 2. Three experiments, one principle

| experiment | margin | what it did |
|---|---:|---|
| hold strawberry, sell later ([idea 2](../idea2/hold-policy-nogo.md)) | −$284 | withheld supply |
| cut the second melon wave ([findings §6](findings.md)) | −$1,870 | removed supply |
| divert the late strawberry wave | **−$24k** | removed supply |

> **In a shared market our supply does double duty: it earns us revenue *and* suppresses the
> opponent's revenue in the same good. Reducing it loses both halves at once.**

That also explains the melon result retroactively. Cutting melon looked like removing waste;
part of what it removed was **suppression we were inflicting on a melon-producing opponent**.

## 3. What this does and does not say about the user's hypothesis

The hypothesis — *react to the opponent's classification by changing what we produce, to hurt
their market while helping ours* — is **not refuted in principle. Its sign is inverted.**
The lever exists and is large (68% of strawberry is post-classification), but the profitable
direction is to push **more** into a contested good, not to withdraw from it.

Which immediately runs into the real constraint: we are tile-limited. All four builds
measured — ours and the top three — run **3 quadrants**, and land spend is **$3,000** for
everyone. Producing more of a contested good means having somewhere to put it.

**The untested lever consistent with this direction is therefore the fourth quadrant**
(a further $4,000 for 25 more tiles). Unlike everything above it requires the route to *use*
those tiles, so it is a much larger edit than swapping a crop name — and this project's route
family does carry a 4-quadrant arm (`_ACTIONS_6C12S_4Q_*`), so the choreography exists.

**Nothing is recommended off this file yet.** Three of my four economic predictions today
were wrong in one direction or the other, so the next step is a measurement, not an argument.
