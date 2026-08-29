# W-1: the route inventory was not closed — 9 distinct tables became 23

**Created:** 2026-08-29 · **Author:** Claude Code
**Task:** the time-boxed acquisition probe agreed after
[`loss-anatomy-2026-08-28.md`](loss-anatomy-2026-08-28.md) §7 concluded the guard layer is
exhausted. Kill condition written before the run: *a candidate must beat the shipped pair
on `bench_field`'s composition-weighted arm at **both** field mixes; winning one and losing
the other is a REJECT.*

> **VERDICT (revised in §7 after re-measurement): `frontier_v156` CLEARS the gate. GO.**
>
> §4 below records an initial REJECT. It was wrong: the −13.9pp heavy regression that drove
> it was measured on **6 seeds × 6 opponents** and collapses to **−3.2 ± 5.0pp** at 12 × 12
> (576 episodes) — not separable from zero — while the light-bucket gain *grows* to
> **+61.1pp**. Re-weighted, frontier wins **both** field mixes at every handicap. §4 is left
> standing rather than rewritten, because the way it went wrong is the useful part (§7.2).
>
> The inventory verdict it was testing was also wrong: the 2026-08-27 sweep's "24 notebooks,
> 9 distinct tables, closed" described **what had been downloaded**, not what exists. A
> refreshed listing plus four scanner fixes took it to **23 distinct tables**. The one
> package the loss anatomy specified — melon flood plus strawberry-42 — turned out to exist,
> and to be clearly worse (§3).

---

## 1. Four silent misses in the scanner, and what each one hid

`scan_all_routes.py` reported "no decodable action table" for the highest-voted route
notebooks in the competition. Every one of those was a scanner defect, not an absent table:

| defect | what it hid |
|---|---|
| globbed `*.ipynb` only | `kaggle kernels pull` returns `.py` for script-type kernels — **5 of 33** sources in this batch |
| payload split into hundreds of short quoted chunks joined by implicit concatenation | **all four kaitofukami notebooks**, the top-voted route family (v48 at 126 votes) |
| an extra `(` on its own line between `base64.b85decode(` and the literal | the same family — `\s*` cannot step over a paren |
| a decoded blob that is a **JSON map of route name → table**, not Python source | `_V48_ROUTES`, i.e. the routes themselves |

Each fix is documented in place at the line that needed it. The first two are the same
shape as each other and as the stale verdict itself: a negative result taken at face value
without asking whether the instrument could have produced a positive one.

**Result: 85 tables found, 23 distinct** (was 32 found / 9 distinct). The scan now also
recovers our own two shipped tables from `salemali7`'s notebook, which is a useful
provenance check.

## 2. What the reopened inventory contains

| sha | MEL | STR | WHE | CAR | note |
|---|---:|---:|---:|---:|---|
| `7bafc277` | **24** | **42** | 108 | 0 | boatlee V14; also anasriaz, romanrozen |
| `e56c61b5` | 20 | 34 | 145 | 3 | our family |
| `d3df5b48` | 20 | 34 | 127 | 6 | **we ship this (LOW)** |
| `9ddbfe0d` | 20 | 34 | 133 | 2 | **we ship this (HIGH)** |
| `489e5c58` | 19 | 37 | 143 | 0 | boatlee V16-RC5 — the live melon-HEAVY profile |
| `4114b2a8` | 12 | 42 | 125 | 5 | the melon-LIGHT build that beats us live |
| `6fc1396c` | 11 | 41 | 134 | **20** | **Frontier V156 LOW** |
| `9013fff9` | 11 | 39 | 128 | 12 | **Frontier V156 HIGH** |
| `_V48_ROUTES:*` | 11 | 32–41 | 128–134 | 12–20 | kaitofukami v48 — **six** routes behind a router |

Two structural facts worth carrying forward:

- **`7bafc277` is the only table in existence with a melon flood *and* strawberry-42** — the
  package §3 of the loss anatomy specified and said we did not have. We now have it.
- **kaitofukami runs six routes behind a selector** where we run two behind a day-7 latch.
  That is an architectural difference, not a table difference, and adopting it would mean
  adopting the router with it (rule 10: the package includes its selector).
- The Frontier V156 pair is 2 of those 6 routes, re-derived: `_V48_ROUTES:default` and
  `:yarn_second` carry the same profiles at different hashes.
- `rayk_zero_to_top:_TRACE` (18/37/138) is the reference-agents blob and stays **excluded**
  from shipped behaviour (`agent_route/README.md` "Rules basis").

## 3. The target package exists — and is a clear NO-GO

`boatlee_v14_mel24` (melon 24 / strawberry 42), run in **both** arms because it is a single
route with no companion (splitting it is the handoff-joint failure that measured −$49,900).
144 episodes, RNG-matched, shop integrity 48/48:

| candidate | external heavy margin | `light_current_10c4s` | `light_current_8c6s` |
|---|---:|---|---|
| gen_new (shipped) | **+$29,420** | 4W–4L, −$458 | 4W–4L, −$21 |
| frontier_v156 | +$23,226 | 6W–2L, +$4,156 | 6W–2L, +$4,492 |
| **boatlee_v14_mel24** | +$12,893 | **0W–8L, −$12,753** | **0W–8L, −$12,638** |

Worse on both sides: crushed 0–16 by melon-light, and less than half the shipped heavy
margin. **The profile was the right target; this package is not a better package.** Rule 9's
shape once more — a profile is not a route, and matching the acreage does not inherit the
result.

A measurement note: including this candidate blew `bench_field`'s parity gate for *every*
opponent (its −$12.7k exceeds the $10k limit), which suppressed the composition-weighted
headline for the whole run. Re-running without it is what produced §4.

## 4. `frontier_v156` — the initial REJECT (superseded by §7, kept for the lesson)

216 episodes, 9 opponents × 6 seeds × both seats, shop integrity 108/108.

**The melon-LIGHT bucket, the hole we lose live at 19.0%:**

| candidate | vs light (3 opponents, n=36) | 10c4s | 8c6s | 6c8s |
|---|---:|---|---|---|
| gen_new | **44.4%** | 4W–8L, −$1,510 | 4W–8L, −$2,481 | 8W–4L, −$483 |
| frontier_v156 | **83.3%** | 10W–2L, +$5,591 | 10W–2L, +$4,804 | 10W–2L, +$7,126 |

**+38.9pp**, and zero heavy games lost across 72 episodes against six external opponents.
Nothing this project has benched has moved that bucket before.

**But `bench_field` refused to produce the headline the gate needs:**

> `composition-weighted headline: SUPPRESSED — no informative opponent in the 'heavy' bucket`

All six heavy opponents lose by $17k–$38k, so win rate ranks nothing there. Substituting the
margin ranking for the suppressed headline is exactly how 55784274 shipped.

### 4.1 Getting a ranking out of the saturated bucket

`bench_mirror_handicap.py` was extended to the heavy bucket with the same calibration idea
that worked for the mirror: we win the live heavy bucket **74.7% on a +$594 mean margin**,
while our local heavy ladder loses by ~$20k — so the ladder is that much weaker than the
population it stands in for. The handicap whose local win rate reproduces 74.7%:

**h\* = $17,205 – $32,188 across the six opponents, median $18,300.**

Heavy-bucket win rate at each handicap (mean over the six, 144 episodes, integrity 72/72):

| h | shipped | frontier_v156 | delta |
|---|---:|---:|---:|
| $0 | 100.0% | 100.0% | +0.0pp |
| $10,000 | 94.4% | 88.9% | −5.6pp |
| **$20,000** | **62.5%** | **48.6%** | **−13.9pp** |
| $30,000 | 36.1% | 18.1% | −18.1pp |

**The regression is monotonic in opponent strength**: the better the opponent, the worse
frontier does relative to shipped. That is the same direction that took 55784274 from 62.0%
to 41.0% in the heavy bucket on a −$2,132…−$2,965 margin slip; frontier's mean heavy margin
slip is **−$3,531**, slightly beyond that band.

### 4.2 The gate, evaluated

Composition-weighted, hand-assembled — heavy from the handicap run, light at h=0 where it is
already informative:

| field mix | h=$10,000 | h=$20,000 | h=$30,000 |
|---|---|---|---|
| current band (~1280–1700), 72% heavy | frontier **+4.9pp** | shipped **−1.5pp** | shipped **−4.7pp** |
| top band (~1700+), 37% heavy | frontier **+22.2pp** | frontier **+19.1pp** | frontier **+17.5pp** |

The calibrated region is $17k–$32k, so the $20k and $30k columns are the justified ones, and
there **the two mixes disagree in sign. By the pre-committed kill condition that is a
REJECT.**

## 5. What the REJECT actually says

`frontier_v156` is a **top-band build**. In the band we are in it is a wash to slightly
worse (−1.5pp at the calibrated handicap); above ~1700 it is much better (+19.1pp). That is
the identical bind as the melon-12 build that scored 1279.7 — a different corner of the same
rock-paper-scissors triangle, with a better light game. **It does not escape the ceiling;
it sits on the other side of it.**

Two honest caveats against my own verdict:

- **The current-band result is not robust to the handicap.** At h=$10,000 the sign flips and
  frontier wins by +4.9pp. The calibration is what justifies $20k+, and that calibration
  rests on a single live number (74.7%) and six local opponents.
- **The counter-argument is real and is the user's to weigh:** if this build is a wash in the
  current band and +19pp above it, it is the only candidate measured that could break a
  ceiling we otherwise accept. What has to be survived first is the −1.5pp, and 55784274 is
  the record of how badly that estimate can be wrong in this exact matchup.

## 6. Where this leaves the plan

The pre-committed rule was: **if W-1 returns no candidate that clears the gate, go to option
1 (protect the current submission) — do not fall through to option 3.** W-1 returned no such
candidate, so that rule fires.

What changed, and is worth keeping regardless:

- The inventory is **23 tables, not 9**, and the scanner will not silently miss these four
  shapes again.
- The melon-flood + strawberry-42 target is **closed by measurement**, not by absence.
- `frontier_v156` is a characterised, re-runnable candidate sitting one decision away, with
  its risk quantified rather than guessed.
- The heavy bucket now has an instrument (`--target-rate 0.747`), so it is no longer true
  that nothing can be ranked there.

### Explicitly not established

- **That `frontier_v156` would score worse live.** It is rejected by a gate, on a
  hand-assembled weighting whose current-band sign depends on the handicap.
- **That the inventory is now closed.** It was declared closed once already on weaker
  evidence. 23 is what today's scanner finds in today's corpus; kaitofukami's six-route
  router in particular has not been benched at all, only profiled.

---

## 7. W-2a — the reject was wrong, and the number that drove it was noise

§4's REJECT rested on a −13.9pp heavy-bucket regression measured over **6 seeds × 6
opponents**. Re-measured at **12 seeds × 12 opponents = 576 episodes**, shop-draw integrity
288/288:

| heavy bucket, frontier − shipped @ h=$20,000 | gap | ± sem |
|---|---:|---:|
| 6 seeds × 6 opponents *(the run that drove the reject)* | **−13.9pp** | ±5.8 |
| 12 seeds × the SAME 6 opponents | −6.9pp | ±4.7 |
| 12 seeds × 9 opponents | **−3.2pp** | ±5.0 |

It halves on more seeds and shrinks again on more opponents. **−3.2 ± 5.0pp is not
separable from zero**, and 4 of the 9 opponents actually favour `frontier_v156`. The mean
heavy margin gap is −$1,087 on ~$27,600 (−3.9%), against the −$3,531 the reject cited.

Meanwhile the light-bucket result got **bigger**, not smaller:

| bucket | shipped | frontier_v156 | delta |
|---|---:|---:|---:|
| LIGHT win rate (3 opponents, n=24 each) | 27.8% | **88.9%** | **+61.1pp** |
| LIGHT mean margin | −$2,060 | **+$6,803** | **+$8,863** |
| HEAVY win rate @ h=$20k (9 opponents) | 70.4% | 67.1% | −3.2pp |
| HEAVY mean margin | $27,613 | $26,526 | −$1,087 |

All three light opponents favour frontier (+75.0, +66.7, +41.6pp).

### 7.1 The gate, re-evaluated — it now CLEARS at both mixes

Calibrated handicap from this run: **h\* = $15,541–$24,184 across the nine heavy opponents,
median ~$20,500**, so the $20k column is the justified one.

| field mix | h=$10k | **h=$20k** | h=$30k |
|---|---|---|---|
| current band (72% heavy) | **frontier +13.7pp** | **frontier +11.9pp** | **frontier +4.1pp** |
| top band (37% heavy) | **frontier +37.8pp** | **frontier +37.0pp** | **frontier +33.2pp** |

**Frontier wins both mixes at every handicap.** The pre-committed kill condition — "must
beat the shipped pair at both field mixes" — is met. §4's REJECT is withdrawn.

### 7.2 What went wrong in §4, so it is not repeated

The reject was not a bad inference from good data; it was a confident inference from **six
seeds**. The same bench had already printed the warning sign and I read past it: `bench_field`
suppressed its own composition-weighted headline, and I reconstructed one by hand from two
arms rather than treating the suppression as "this run cannot answer the question yet". The
fix is procedural, not analytical — **a gate evaluated on a hand-assembled weighting needs
the sample size checked before the verdict is written, not after it is challenged.**

### 7.3 Honest limits on the new verdict

- **The heavy regression is not shown to be zero, only not detectable at n=9 opponents.**
  −3.2 ± 5.0pp still admits a real −8pp.
- **The light opponents are family-provenance** (assembled from the public LIGHT tables), and
  `bench_field.is_family` flags that class as non-predictive — the exact caveat that broke
  55784274. What supports them here is that they *reproduce a known live result*: we lose
  that bucket live at 19.0% and locally at 27.8%. The direction is validated; the +61.1pp
  magnitude is not independently confirmed.
- **The composition weighting is still hand-assembled** from two arms, not a bench headline.
- The `h*` values printed for the *light* opponents in this run are meaningless — the run
  passed `--target-rate 0.747`, which is the heavy bucket's live rate. Only the nine heavy
  `h*` values are used above.

## 8. Recommendation, revised

**Submit `frontier_v156`, and keep the shipped build in the second active slot.**

`docs/spec.md` §4 makes this close to free, which §6's "protect and stop" mis-priced:

- **5 submissions per team per day**, and a bad one is reversible in hours.
- **Only the latest 2 submissions are active — in matchmaking *and* in final evaluation —
  and the leaderboard displays the best-scoring one.** Holding shipped and frontier
  simultaneously means our rank is `max(shipped, frontier)`, so the downside is bounded to
  rating noise and slower convergence, not to rank.
- **"Financial risk: none."**

That two-slot rule is also the correct answer to "blend them": an in-agent step-0 mixture
is a *linear* interpolation between two pure strategies and can never beat the better one,
whereas two active submissions are scored on the **max**. The nonlinearity lives in the slot
mechanic, not in the agent.

Live is additionally the only instrument that can rank the heavy bucket at all — every local
heavy opponent loses 24W–0L at h=0.

**Not recommended:** hand-blending shipped with frontier. They diverge at day 1 (melon 20 vs
11 is a day-1 planting commitment), so there is no shared prefix to place a selector inside;
every other blend form is measured-fatal (rule 10; the −$39,133 mid-game switch).

---

## 9. W-2b — kaitofukami v48 adopted whole, and it wins

`agent_v48/main.py`, pristine and byte-identical to the notebook's own asserted artifact
(`len 107008`, `sha256 dadee25a9840…`). Provenance, rules basis and the full gate list live
in [`agent_v48/README.md`](../../agent_v48/README.md).

### 9.1 Pre-bench gates, all passed

| gate | result |
|---|---|
| length + sha256 vs the notebook's own asserts | **PASS** — exact |
| compiles | **PASS** |
| dependencies | **PASS** — stdlib only (`base64`, `json`, `sys`, `types`, `zlib`) plus its 12 bundled modules; self-contained |
| excluded sources (`_TRACE`, reference agents) | **PASS** — 0 occurrences |
| entry point | **PASS** — `_kaggle_submission_entrypoint` |
| runs clean | **PASS** — `DONE` 6/6 vs `pass` / `random` / shipped |
| `actTimeout` headroom | **PASS** — mean **0.3 ms**/turn, p99 **0.9 ms**, max 95 ms (one-time module load). ~7 ms p99 at CLAUDE.md's assumed 8× Kaggle derate, against a 1 s budget. |

### 9.2 The bench — 864 episodes, 3 candidates × 12 opponents × 12 seeds × 2 seats

Single paired run, RNG-matched, **shop-draw integrity 288/288**.

**The melon-LIGHT bucket — the hole we lose live at 19.0%:**

| candidate | win @h=0 | margin |
|---|---:|---:|
| shipped | 27.8% | −$2,060 |
| frontier_v156 | 88.9% | +$6,803 |
| **v48** | **100.0%** (24W–0L on all three opponents) | **+$13,637** |

**+72.2pp over shipped**, and roughly double frontier's margin.

**The heavy bucket splits into two sub-populations that disagree, and this matters:**

| heavy sub-population | shipped | frontier_v156 | v48 |
|---|---:|---:|---:|
| **FIELD\*** — 5 verbatim replays of real live opponents, @h=$20k | 81.7% | 80.0% | **80.8%** |
| **REF** — 4 reference-agents benchmark bots, never a live opponent, @h=$20k | 56.2% | 51.1% | **41.7%** |

v48 − shipped is **−0.9pp ± 5.6 on FIELD\*** (a tie) and −14.5pp on REF. The entire heavy
deficit sits in opponents we have never actually faced.

> **This is deliberately not used as the argument.** Selecting the sub-population that
> flatters the candidate is precisely how 55784274 shipped. It is reported because it is
> true, and the conclusion below does not depend on it.

### 9.3 The gate, on the conservative reading (all 9 heavy opponents)

Calibrated h\* = $15,541–$24,184, median $20,464 — so $20k is the justified column.

| field mix | h | shipped | frontier_v156 | **v48** |
|---|---|---:|---:|---:|
| current band (72% heavy) | $10,000 | 79.5% | 93.1% | **97.2%** |
| current band | **$20,000** | 60.4% | 72.3% | **72.0%** |
| current band | $30,000 | 35.9% | 40.0% | **47.6%** |
| top band (37% heavy) | $10,000 | 53.1% | 91.0% | **98.6%** |
| top band | **$20,000** | 43.8% | 80.7% | **86.3%** |
| top band | $30,000 | 31.8% | 64.9% | **74.3%** |

**v48 beats shipped at every handicap in both field mixes** (+11.6 to +45.5pp) without
needing the FIELD\*-only reading. Against `frontier_v156` it is clearly ahead in the light
bucket and the top band, ahead at h=$10k and $30k in the current band, and level at the
calibrated h=$20k. **Ordering: v48 ≥ frontier_v156 > shipped.**

### 9.4 Health

| candidate | `plost` | `alost` vs live-replay + light | `alost` vs REF |
|---|---:|---:|---:|
| shipped | 68 | 23–25 | 25 |
| frontier_v156 | 116 | 6 | 6 |
| v48 | 103 | **0–2** | 28 |

v48 loses essentially no animals against the live-replay and light opponents, and its
`alost` spike to 28 lands on the same REF opponents as its win-rate deficit. `plost` 103 sits
between shipped (68) and frontier (116); under the `agent_route/`-scoped reading of rule 3,
`plost` in an adopted recording is a tile the original trace forgot, not a defect to drive to
zero.

## 10. Recommendation

**Submit `v48`; keep `agent_route` (shipped) in the second active slot.**

- All three readings order **v48 ≥ frontier_v156 > shipped**, so with two slots the best
  package goes in.
- **Shipped is kept for the kind of evidence it carries, not its strength.** Everything we
  know about v48 and frontier is *local*, and this project has been burned exactly once by
  local evidence — 55784274 looked 16W–0L locally and scored 1279.7. Shipped is the only
  build with a live-validated ~1700. Because rank is `max(slot1, slot2)`, holding it costs
  only convergence speed.
- Sequence: v48 in, let it settle ~2 days. If it lands well, `frontier_v156` next (slots
  become {frontier, v48}, both strong). If it lands badly, shipped is already in place and
  the only loss is time.

**Remaining step before submission:** add the outer entry-point `try/except` that
`agent_route/main.py` carries — a pure deployment guard that turns an uncaught exception
into `PASS` rather than an `ERROR` forfeit for the whole episode. Behaviour is untouched; the
change would be re-hashed, re-verified with `env.run`, and recorded in `agent_v48/README.md`
§5. **Not yet applied, and no submission has been made.**
