# W-1 — Duel Bench built; opponent coupling measured for the first time

**Created:** 2026-08-26 · **Author:** Claude Code
**Status: DONE. The step-9 premise holds — 5 of our 6 benchmark opponents are strongly
coupled to us through the market — and the single opponent that is *not* is the one
every step-8 experiment was measured against.**

Harness: `docs/research/bench_duel.py` · Probe: `docs/research/coupling_probe.txt`

---

## 1. What was built

`bench_duel.py` reports, per (variant, opponent):

- **our bank Δ and their bank Δ separately** — the decomposition step 7–8 never made
- **per-product estimated gross sell revenue for both seats** (labelled as an upper bound:
  it prices *ordered* units, so a units mismatch between arms is the drift signal)
- **a measured coupling coefficient per opponent** (`--coupling`)
- self-play support (`variant:<name>` as an opponent — "does the new build beat the one
  we ship" has never been run directly)
- the RNG-matched shop-draw integrity check, carried over for tile-touching variants

## 2. The first probe was inert, and that is itself a finding

The probe was designed to **sell more**: from day 8, dump every available unit of the
four non-feed goods every turn. Measured against all six opponents, it moved *our own*
bank by −$432 to +$48 — i.e. it did essentially nothing, so its near-zero "coupling"
numbers measured nothing at all.

Direct check of why: over a full episode it added **1 extra order and ~30 extra units**.

| | baseline | dump probe |
|---|---|---|
| SELL orders | 512 | 513 |
| WOOL / MILK / MELON units | 189 / 337 / 120 | 195 / 358 / 125 |

**The recorded route already liquidates essentially everything it produces.** This is an
independent confirmation of step 7's S-1/S-3 result (both measured exactly $0 because
the route had already claimed the wool/melon they wanted) — arrived at from a completely
different direction. **The "sell more" axis is saturated. The only market axis left is
timing.**

## 3. The withholding probe — and the coupling is enormous

Redesigned as the opposite: **suppress** all SELL orders for MELON/WOOL/MILK/STRAWBERRY
between days 8 and 23 (WHEAT untouched — it is feed, and feed disruption is this agent's
documented failure mode). Guaranteed to fire, and it does: melon 120→43, milk 337→150,
wool 189→76, strawberry 256→149.

This probe is **deliberately terrible for us** (shed overflow discards the withheld
stock; our bank collapses $80k→$14k, `plost` 40→259). That is fine: its only job is to
answer *does this opponent's bank respond at all when we stop competing?*

| opponent | their baseline | **their Δ** | our Δ | coupling ratio |
|---|---:|---:|---:|---:|
| closer_cleo | 61,177 | **+73,636** | −75,748 | **0.97** |
| clone | 79,395 | **+60,357** | −66,029 | **0.91** |
| ledger_lena | 72,961 | **+69,037** | −83,761 | **0.82** |
| broker_bea | 73,188 | **+68,666** | −84,546 | **0.81** |
| slotter_silas | 73,286 | **+67,665** | −83,564 | **0.81** |
| **rancher_rita** | 23,522 | **+16,514** | −102,738 | **0.16** |

**Five of six opponents roughly *double* their bank when we stop selling.** Coupling is
not a marginal effect in this game — for the steep-curve goods it is the dominant term.

## 4. The finding underneath the numbers

**We are currently the main destroyer of value in these markets, for both sides.**

Wool makes it concrete. Base $200, `above_func: sq`, `above_target: 3.20`, `T = 105` ⇒
`amp = 3.20 × 200 / 105² ≈ 0.058`. Our ~113 withheld units sit ~113 above equilibrium, so
our own selling drives the price down by `0.058 × 113² ≈ $740` — far past the $1 floor.
**Our wool sales crash wool to the floor; withholding leaves it near $200, and the
opponent sells their ~190 units into that.** Same shape for melon (`sq`, 3.60).

So the duel is not "can we hurt them" — we already hurt them enormously, and ourselves
at the same time. **The question is whether there is an ordering in which we take the
high prices and leave them the crash.** That is exactly `_preempt_shift`'s mechanism, and
exactly why it is the largest effect ever measured here (clone win rate 16.7% → 87.5%).
§1.3's P-2 inequality is the general form of it.

## 5. A retro-finding that matters more than it is comfortable

**`rancher_rita` — coupling 0.16, five times less coupled than any other opponent — is
the opponent used for every W-B.1 smoke test, every v2 carrot iteration, and as
`bench_rng_matched.py`'s default.** Every build/measure cycle in step 8 and the v2 work
ran against the one opponent in the set that structurally cannot show a market effect.

That does not invalidate those results — they were measuring production changes, and the
production losses were real and correctly attributed (the feed-chain diagnosis was
confirmed by trace, not by aggregate). **But it does mean none of them could ever have
surfaced an opponent-side gain, so any market-side upside in those variants was
invisible by construction.** Re-running the more promising ones against `clone` is cheap
and is now the obvious first re-check.

## 6. What this settles for the plan

- **§5's first falsification test is passed.** "If every opponent including `clone` has
  near-zero coupling, the premise collapses." It does not: `clone` sits at 0.91.
- **The opponent set is now ranked by measurement rather than assumption.** `clone`
  (0.91) is both the most coupled *and* by far the hardest — baseline goes 7W-1L with a
  margin of **+$789** against it, versus 8W-0L and +$26k–$105k against everything else.
  It is the correct primary target on both counts. `rancher_rita` is retained strictly as
  a regression guard.
- **P-2's design assumption is confirmed and sharpened**: volume is saturated, so the
  inequality must be applied to *ordering*, not to *how much*. The `S_opp_pending` term
  matters precisely because both sides are dumping the same goods into the same floor.

## 7. Honest limits

- 4 seeds × 2 seats per cell (96 episodes/run). Enough to rank; not enough for a ship
  decision on any single number.
- The coupling ratio is measured with one deliberately extreme probe. It establishes
  *that* an opponent is reachable, not how much a realistic mechanism would move them.
- Per-product revenue is an upper bound (ordered units × price at order time), not
  settled revenue. Consistent between arms, so deltas hold; absolute levels do not.
- The five coupled opponents' ratios (0.81–0.97) are close enough that this probe cannot
  rank *among* them meaningfully — only separate them from `rancher_rita`.
