# The melon-light hole: not a selection failure, not a production failure

**Created:** 2026-08-27 · **Author:** Claude Code
**Finding: in the bucket we lose most, our own bank is UNCORRELATED with the result
(r = −0.08) while the opponent's explains it (r = −0.46). We bank slightly MORE in the
games we lose. Nothing on our side decides that bucket — the opponent's strength does.**

---

## 0. What this was chasing

Our live build wins 74.4% against melon-HEAVY opponents and **38.5%** against
melon-LIGHT (n=43 / n=13). Selection cannot close it: nine early-signal rules were tested
against n=65 live episodes and **every one loses games** (§1). So the question became
whether the hole is a defect we can patch instead.

## 1. Selection is closed, quantitatively

`boatlee/v21-r1`'s step-1 gate (`opponent_hires >= 4 and opponent_money <= 20`) looked
decisive at n=24 — 90.5% bucket accuracy against a 72% base rate, and our win rate split
75% / 38% across it. **It did not survive n=65:**

| | n=24 | n=65 |
|---|---:|---:|
| gate accuracy | 90.5% | **82.1%** |
| base rate ("always guess heavy") | 72% | **76.8%** |
| information over base rate | +18pp | **+5.3pp** |
| our win rate at gate=0 | 38% | **57.7%** |
| our margin at gate=0 | −$4,015 | **+$12,840** |

The sign flipped. What survives is one-sided precision — gate=1 is **33 heavy / 0 light**,
never wrong about heavy — but that only confirms the melon-20 tables we already run.
gate=0 is 10 heavy / 13 light, i.e. ambiguous.

**Every candidate switch rule loses**, because switching to melon-12 on an ambiguous
bucket sacrifices the heavy games we currently win at 74.4%:

| rule | fires | H/L/M | now | switched | net games |
|---|---:|---|---:|---:|---:|
| gate==0 (boatlee) | 26 | 10/13/3 | 54.3% | 46.0% | **−2.2** |
| opp money@1 > $50 | 18 | 5/10/3 | 51.3% | 46.7% | −0.8 |
| opp money@1 > $400 | 8 | 4/2/2 | 60.7% | 44.2% | −1.3 |
| opp hires@1 < 4 | 8 | 3/5/0 | 52.0% | 46.6% | −0.4 |
| opp money@day3 > $300 | 11 | 2/7/2 | 48.1% | 47.5% | −0.1 |

Nine rules, nine negatives. A selector only pays if its precision beats the cost of
switching wrong; here it does not.

> Timing was ruled out separately and is not the blocker: our two tables stay identical
> through step 167, so we have 167 steps of decision room — and every other cross-bucket
> pair in our inventory diverges even earlier (step 72). The signal is available; it is
> just not sharp enough to act on.

## 2. The autopsy — and a reading I got wrong first

13 melon-light episodes (8 losses, 5 wins), money-reconciled per product.

**First reading, from group means: "wheat is the swing"** — our wheat revenue $38,675 in
losses against $53,717 in wins, a −$15,042 gap ten times any other line. **That reading
is wrong**, and the per-episode table is what breaks it: a −$6,263 loss carries $50,413
of wheat revenue while a +$31,745 win carries only $33,796. Correlation with margin is
r = +0.36 — inside the noise band I had set for n=13 at 34% exact attribution. Comparing
two small groups on a noisy attribution manufactured a pattern that per-episode data does
not support.

**The robust decomposition, which needs no attribution at all:**

| | r with margin |
|---|---:|
| our bank | **−0.08** |
| their bank | **−0.46** |

| | our losses | our wins | delta |
|---|---:|---:|---:|
| our bank | $96,076 | $92,628 | **+$3,448** |
| their bank | $101,740 | $78,962 | **−$22,778** |

**We bank MORE in the games we lose.** Our output is a constant — as it must be, since we
run a fixed recording — and the entire variance is the opponent's. Production, timing and
selection levers all act on our side of an equation our side does not move.

## 3. What this reframes

Melon-light opponents bank more than melon-heavy ones ($90,575 vs $81,288, measured
2026-08-26). Combined with §2, the simplest explanation of the whole "RPS cycle" is not a
strategic rock-paper-scissors at all:

**"melon-light" is largely a proxy for "stronger opponent".** We win 74.4% against the
weaker half of the field and 38.5% against the stronger half, and melon acreage is a
marker of which half we drew, not a counter to be countered.

That does not erase the earlier RPS measurement — the melon-20/melon-12 inversion is real
and reproduced across four submissions — but it explains why no selector can monetise it:
you cannot out-select an opponent who is simply better, only out-produce them, and §2
says our production is fixed.

## 4. Where this leaves the day

Three lines were opened and all three closed, and they now collapse into one statement:

| line | closed by |
|---|---|
| production — search a better schedule | GA saturates at −$111,319; executor is second-order; halves do not compose (`executor-gap-2026-08-27.md`) |
| acquisition — take a better public route | inventory exhausted: mugundhjb's "ten routes" are byte-identical to ours, boatlee V16-RC5's full agent loses 16W–0L |
| selection — match route to opponent | nine rules, nine negatives (§1) |

**The single explanation: our route sits below the field's better half, and all three ways
of improving it were measured shut in one day.** What we ship (63–69% live, ~1700 band,
rank ~1000 of 6575) is close to the practical ceiling of this architecture within the
time available.

The honest remaining question is no longer "how do we reach top-10" — 2813.2 is 1,100
points away — but what to do with 33 days given that. That is a decision to take
deliberately rather than by default.
