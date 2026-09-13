# Step 14 — The field cannot react, and the ladder does not pay margin

> **TITLE FALSIFIED 2026-09-13, see §8.** The field's current best packages *do* react;
> our own package is the static one. The half of the thesis that survives is the fixed
> pot and the value of selling earlier. Read §8 before acting on §1 or §4.

**Written 2026-09-13.** 17 days to the 2026-09-30 code deadline. This plan opens a new
directory (`docs/plans-2/`) because it breaks with the track every earlier plan shared:
**adoption**. Adoption is not abandoned — it is demoted to maintenance. The separation has to
come from somewhere else, and this document argues it comes from a structural fact about the
field that nobody in the field is currently using.

Every number below is measured, and each one names where.

---

## 0. Where we actually stand

    rank 981 / 8809       score 2304.6  (submission 56189324, twocoins + sale_horizon=3)
    top-10   cutoff 2979.5      gap  -675
    top-100  cutoff 2790.5      gap  -486
    top-500  cutoff 2578.8      gap  -274

A fresh submission carrying the adopted public v38 went in on 09-13 and has not matured.

**One day of leaderboard movement, 09-11 → 09-12:**

| cutoff | 09-11 | 09-12 | change |
|---|---:|---:|---:|
| top-10 | 2958.8 | 2979.5 | **+20.7** |
| top-100 | 2775.4 | 2790.5 | **+15.1** |
| top-500 | 2541.9 | 2578.8 | **+36.9** |
| top-1000 | 2264.2 | 2291.8 | **+27.6** |
| top-2000 | 1619.4 | 1663.6 | **+44.2** |

Every band rose. We fell 193 points and 394 places in the same window. A rising cutoff at
*every* band is not a few strong teams improving — it is a large fraction of the field running
the same loop we ran: scan the public notebooks, adopt the best, resubmit.

**This is the strategic problem in one sentence: the move that gained us the most today
(adopting v38, 32-0-0, +$3,716 median) is a move any competitor with the Kaggle CLI can make,
and the leaderboard shows they are making it continuously.** Adoption keeps us at the frontier
of a shared public commons. It cannot lift us above that commons, because the commons is
exactly what everyone else is converging to as well.

---

## 1. The thesis

`docs/architecture/agent-design.md` and `CLAUDE.md` both carry this framing, and the whole
field appears to believe it:

> *"This is not an adversarial game — it is single-agent planning against an exogenous price
> process."*

**That framing is wrong at the margin, and the margin is where the ladder is decided.** Three
measured facts, none of them new, that have never been put together:

1. **The market is the only shared mutable state, and it is rivalrous.** `CLAUDE.md`: you
   cannot block, attack or deny the opponent anything *except market headroom*. Market
   inventory persists across days and gluts are cumulative across both players.
2. **The rating is indifferent to margin.** All top-10 places pay equally, and Elo only asks
   who banked more. **A move that costs us \$1 and costs the opponent \$3 is a rating gain**,
   even though it lowers our own bank. Nobody optimizing bank will ever make that move.
3. **The field is open-loop.** `tools/corpus/reactivity_by_band.py`: median first divergence
   from the recorded opening is **turn 136, in every rating band**. The strong opponents are
   replaying recorded tapes. They observe the market; they do not respond to it.

Put together: **an agent that reacts has a one-sided, structurally undefendable advantage over
a field that cannot.** And the advantage grows as more of the field adopts the same public
tapes, because that makes their sell schedules *more* predictable, not less.

### 1.1 This is not speculation — we measured an instance of it and misread it

The only GO this project found inside its own package this week was `sale_horizon` 2 → 3. That
parameter does exactly one thing: it lets planned sales move **earlier**, up to three turns.
Nothing else.

    arm      n      p10     median   vs base   W-L-T     seeds 4000-4015
    BASE    16   68,480    99,141        --    1-1-14
    sh1     16   66,469    95,986    -1,924    0-16-0
    sh3     16   69,630   101,272    +1,350   16-0-0

    BASE    16   69,999    87,318        --    0-0-16    seeds 4200-4215
    sh3     16   72,346    88,792    +1,367   16-0-0

32 seeds, two independent sets, **32-0-0**, positive in every draw bucket on both median and
p10. And `sale_horizon=1` losing 0-16 shows the effect is monotone in the parameter.

This was recorded as a sell-timing tuning win. **It is better read as a front-running result:**
two agents selling into one shared town, and the one that sells earlier takes the top of the
price curve while the later one takes the crater. A blind, untargeted, single-parameter version
of the idea already wins 32-0-0. A targeted version should be worth considerably more.

### 1.2 Why the pot is worth fighting over rather than growing

Measured 2026-09-12 (`tools/candidates/sheep_guard.py`): six extra sheep on a fourth quadrant,
gated to fire only where a YARN_STORE exists, went **0-8-8**. Directly:

    17 sheep -> $26,656 of wool      11 sheep -> $30,232
    16 sheep -> $23,579 of wool      10 sheep -> $26,588

**More capacity produced less revenue.** Wool is limited by town consumption, not by our
capacity. The same is true of every steep-curve good. So the season's absorbable demand is
close to a fixed pot shared by two players, and the question is not "how much can I produce"
but **"how much of the pot do I take before the other one gets there."** That is a race, and
races are won on timing, not on capacity.

Corroborating, from the other direction: `tools/candidates/headroom_guard.py` measured
withholding sales as a **NO-GO** — "unilateral disarmament in a shared market." Holding back
loses. That is the same finding with the sign flipped: in a shared market, early and aggressive
is favoured.

---

## 2. What is ruled out, and why — decided before any work starts

**Shipping an opponent's replay-extracted action stream.** `docs/research/build_field_opponents.py`
can turn any opponent's recorded stream into a runnable agent, and it is correct to keep using
that **as a benchmark sparring partner**. It is not a submission candidate, and the reason is
narrow and decisive: *a replay is not a licence.* The public notebooks we adopt are explicitly
Apache-2.0 with attribution chains retained — that is why adopting them is sound. A replay is a
by-product of someone playing the competition, not something they published. Kaggle documents
replay download for *scouting strategies*; scouting means reading, not shipping. Submitting an
extracted stream is submitting their agent as ours.

The distinction that matters and that this plan lives on: **learn the strategy from replays,
write our own implementation.** That is what §3 does, and it is unrestricted.

**Platform-level exploitation** — matchmaking manipulation, multiple accounts, anything that
games the rating system rather than the game — is out. Separate from the disqualification risk,
it produces nothing transferable.

**Engine mechanics are entirely fair game** and are where the whole of §3 lives. Reading the
shared market, timing against a predictable opponent, and exploiting the fact that the reward
is `farms[player]["money"]` and nothing else — that is not a loophole, it is the game.

---

## 3. The enabling capability, and why this is possible now and was not before

`tools/synth/fast_eval.py`, built and verified 2026-09-13:

    fast path :   0.17 s/episode  ( 0.23 ms/step)
    env.run   :   7.88 s/episode  (10.95 ms/step)
    speedup   :   46.6x

Verified to reproduce `env.run` **to the dollar** on both a mirror (tape 0 vs 0: 77,027 /
77,027) and an asymmetric matchup (0 vs 5: 78,384 / 93,070), with an absolute plausibility floor
so that two arms which both did nothing cannot agree their way to a pass.

What this buys, concretely: **a complete tape-versus-tape payoff matrix is now a three-minute
computation.**

    13 own tapes  x  5 field packages  x  16 seeds  =  1,040 episodes  ~ 3 minutes

That capability did not exist a day ago. It is the difference between "adopt and hope" and
"compute the best response to the field we actually face."

---

## 4. The tactics

### T1 — The payoff matrix, and the field-weighted best response

**Claim to test:** the tape the package selects on the town draw is not the tape that maximises
win rate against the *field*, because the selector was calibrated against self-play, not against
the opponents we actually meet.

**What we have that others do not:** (a) the 46.6x evaluator; (b) five field packages already
built under `build/cand_*`, plus our own 13 tapes; (c) `tools/corpus/our_live_episodes.py`,
which pulls our real match history from Kaggle's internal endpoint with per-episode opponent
identity and rating — i.e. **the actual composition of the field we are matched against.**

**Build:**
1. `tools/synth/payoff_matrix.py` — every own tape against every field package's behaviour,
   across a seed set, reporting win rate per cell (not bank; the ladder pays wins).
2. Weight each column by that opponent's observed frequency in our live episode history.
3. Report the field-weighted best tape, and compare it against what the current selector picks.

**Gate:** a candidate selector must beat the shipped one on `tools/bench/paired_measure.py`
across two independent seed sets, split by draw bucket, exactly as `sale_horizon` and v38 were
gated.

**Falsifiable prediction, written now:** the current selector returns plan 0 in **14 of 16**
seeds (`tools/candidates/plan_probe.py`). If plan 0 is also the field-weighted best response in
most draws, T1 yields little and should be reported as such. `tools/candidates/force_plan.py`
already measured that the selector's *deviations* earn their keep (+$7,292 median where it
deviates) — so the open question is only whether its *default* is right, not whether the
selector is broken.

**Cost:** low. Infrastructure exists; this is one script and two bench runs.

### T2 — Opponent identification and sell-schedule front-running

This is the main lever. T1 is a warm-up that also builds the matrix T2 needs.

**The structural facts it rests on:**
- `farms[opp]["tiles"]` is **fully observable** every turn — we see exactly what the opponent
  planted, where, and when, plus their animals and their unlocked quadrants.
- The field is concentrated on a few lineages. Measured 2026-09-13: four independently pulled
  public packages — including one titled "LB 2727.2" — plant the **identical** board: 162 wheat,
  31 carrot, 12 melon, 33 strawberry, 238 tiles, land on days 6 and 11.
- Those lineages are open-loop, so **their entire future sell schedule is known to us in
  advance** — we hold their tapes in `actions.json` and in the built packages.

**Build:**
1. A lineage classifier: from the opponent's observed board at ~day 6–10, match against the
   known packages. Boards within a lineage are near-identical and tapes are deterministic, so
   this should be high-confidence and cheap. **It must report a confidence, and abstain when
   unsure** — a misidentification that triggers aggressive selling against an unknown opponent
   is the main way this tactic can backfire.
2. A front-run guard: for each contested good, look up the identified opponent's scheduled
   sell turns, and move our own sells of that good to land **1–2 turns earlier**.
3. Abstain entirely when unidentified, falling back to shipped behaviour.

**Falsifiable prediction:** if the thesis is right, the gain should be **largest in the goods
with the steepest curves** (wool, milk, strawberry, melon — the ones that crater) and
**near-zero in wheat and egg**, whose glut curves are effectively flat (`above_func: log`,
`above_target: 0.20` — egg still ~\$38 after 800 units). If we instead see a uniform gain across
all goods, the effect is not front-running and the explanation is wrong.

**The honest risk, stated up front:** `paired_measure.py` runs each arm against *our own base*.
A front-running policy measured against a mirror of itself may overstate the live gain, because
live opponents are not all the lineage we modelled. Mitigation: the payoff matrix from T1 gives
us the other packages as opponents, so T2 must be measured against **those**, not only against
the mirror. This is rule 7 — two configurations before anything ships.

### T3 — Deliberate headroom denial

The aggressive end of T2, and the one that most clearly requires abandoning bank as the
objective.

Where T2 sells earlier to get a better price for ourselves, T3 sells **specifically to lower
the price the opponent's scheduled dump will meet**, accepting a worse price on our own units.
The engine makes this possible: inventory persists, gluts are cumulative, and a recorded tape
cannot decline to sell into a crater it did not anticipate.

**This only makes sense because the ladder ignores margin.** It will look like a loss on any
bank-based metric, and it must therefore be judged on **W-L-T and win rate only**. Every bench
report for T3 must lead with the record, not the median.

**Do not build this before T2 is measured.** If T2's gentler version does not pay, T3 will not
either, and T3 costs real money on our own side.

### T4 — The liquidation race

Unsold stock scores zero, so both players face a forced liquidation and both tapes run a fixed
liquidation schedule. Measured 2026-09-13 (`tools/replay/endgame_audit.py`): in all three live
losses examined, **neither side left anything at the buzzer** — no unsold stock, no standing
plants, both still earning on day 29. So there is no waste to reclaim; there is only **order**.

Pulling our liquidation one to two turns ahead of a known opponent schedule is the same
mechanism as `sale_horizon`, applied where the stakes are highest and the opponent is most
committed. Cheapest of the four to try once T2's machinery exists.

---

## 5. Sequence, and what kills each step

| step | build | gate | what would kill it |
|---|---|---|---|
| T1 | `payoff_matrix.py` | beats shipped selector on 2 seed sets | plan 0 already is the field-weighted best response |
| T2 | lineage classifier + front-run guard | 2 seed sets **and** vs. the other packages | gain is uniform across goods, or classifier abstains too often |
| T3 | denial guard | win rate only, never median | T2 did not pay |
| T4 | liquidation advance | 2 seed sets | T2 did not pay |

**Stop condition for the whole plan:** if T1 and T2 both return NO-GO on a properly gated
bench, the reactivity thesis is wrong for this field and this document should be closed with
that recorded — not re-litigated. The project has a good record of reporting NO-GO honestly
(carrot suppression, fourth quadrant, bigger crew, sheep, gate relaxation, tape swaps) and this
plan gets the same treatment.

---

## 6. Known ways this plan could be wrong

1. **The bench is self-play.** Every gain here is measured against our own base or against
   packages we hold. The live field contains agents we have never seen. The mitigation is T1's
   matrix and the live win-rate check after each submission (`our_live_episodes.py`), not more
   local seeds.
2. **"Open-loop" is an aggregate.** Median first divergence at turn 136 does not mean *no*
   opponent reacts. A reactive opponent could punish a front-runner, and the top of the board is
   precisely where an exception is most likely.
3. **Rule 9 applies to every number in §1.2.** The wool figures were measured at 10–20 sheep on
   specific towns. Do not carry them to a different scale or a different good without
   re-measuring.
4. **Seat asymmetry is real and was only just found.** `_spawn_weeds(farm, ...)` is called for
   each farm in turn off one shared RNG, so the two seats draw different weeds from the same
   seed; a mirror is **not** an exact tie. Any tape-vs-tape measurement must measure that
   asymmetry as its floor rather than assuming a tie — `tools/synth/sell_search.py` aborted on
   exactly this and now reports it.
5. **Adoption still has to be maintained.** The field gains \~+20–40 points a day at our band.
   Standing still is falling. The scan track (`build_from_notebook.py` →
   `board_shape_scan.py` → `paired_measure.py`) stays running alongside this plan; it is cheap
   and it is what keeps the floor under us while the separation work matures.

---

## 7. What this is worth if it works

Adoption moves us along with the field. Every point it wins is a point the field wins too, a
day later, when the same notebook is adopted by everyone else — which is why our rank fell 394
places while our score fell 193 points.

The tactics above have the opposite property: **they feed on the field's own convergence.** The
more the field standardises on a handful of public tapes, the more predictable its sell
schedule becomes, and the more a reactive agent takes from it. That is the only axis identified
so far where doing more of what we do does not immediately erode its own value.

It is also the axis where the 675-point gap to the top ten could plausibly close, because it is
not a better version of what the field is already doing — it is the thing the field has
structurally given up on by running recorded tapes.

---

## 8. T1 result, 2026-09-13 — and the correction it forces on §1

T1 ran. It answers its own question cleanly and it falsifies this document's title.

### 8.1 The tape portfolio is not the problem

The matrix was run at full fidelity rather than on raw tapes: `paired_measure.py` with **v38 as
the base**, and each of our tapes pinned by `force_plan.py` as an arm. That asks exactly T1's
question — which of our tapes does best against the strongest field package we hold — with the
package's repair layer intact and the opponent playing as a real agent.

    arm      n      p10     median   vs base   W-L-T     base = cand_ahmedberatozer (v38)
    BASE    16   73,156    98,872        --    0-0-16
    plan0   16   66,200    95,186    -4,340    0-16-0
    plan1   16   59,740    91,352   -10,846    1-15-0
    plan5   16   59,495    91,123   -11,210    1-15-0
    plan9   16   58,757    91,970   -12,334    1-15-0
    plan10  16   55,328    94,314   -12,104    1-15-0
    plan12  16   60,467    90,023   -14,479    2-14-0

**Plan 0 — the tape the selector already returns in 14 of 16 seeds — is the best of our tapes
against the field's best package, by $6,500 to $10,000 over every alternative.** Forcing any
yarn tape is strictly worse.

This is the prediction §4/T1 wrote down before measuring, confirmed: *"If plan 0 is also the
field-weighted best response in most draws, T1 yields little and should be reported as such."*
T1 yields nothing. Our route portfolio and its selector are both already right; the 675-point
gap is not hiding there. **T1 is closed.**

### 8.2 The correction: we are the open-loop one

Building T1 required checking an assumption §1 treated as established — that the field runs
fixed schedules, so an opponent's stream can be harvested once and replayed as a tape.
`payoff_matrix.py invariance` measures it directly: play the same opponent against two
different agents of ours and diff its action stream turn by turn.

    package                identical   differing turns: market / farmer / hands
    cand_ahmedberatozer (v38)  85.4%                        44 /  3 / 66
    cand_foysalemonshan        89.0%                        56 /  0 / 62
    build/tcverify (OURS)      98.1%                        14 /  0 /  0

**Our own package is the static one — its unit actions are 100% identical no matter who it
plays.** Only a handful of market orders move. The two current public packages replan their
*hand work* from around day 14-18, 21 to 66 turns of it.

So §1's claim that "the field is open-loop" is **wrong for the packages that are currently
beating us**, and this document's title is wrong with it. It rested on
`reactivity_by_band.py`'s "median first divergence turn 136 in every band" — but that statistic
measures when an agent leaves a shared recorded *opening*, which is a different question from
whether it responds to its opponent. The two were conflated here, and the invariance check is
the measurement that separates them.

The finding also explains the result that prompted this plan: v38 beats our build 32-0-0
because it adapts mid-game and we cannot.

### 8.3 What survives, and what T2 has to become

**Survives, and is still the most productive axis found:**

* The pot is limited by town consumption, not by our capacity — 17 sheep booked less wool than
  11 (§1.2), so this is a race for a fixed pot rather than a production contest.
* Earlier selling wins: `sale_horizon` 2 → 3 went 32-0-0 across two seed sets, and `sale_horizon`
  1 lost 0-16, so the effect is monotone in the parameter. Timing is real.

**Does not survive:** the idea that we can front-run a schedule the opponent cannot change.
Against v38 the schedule *does* change. T3 (deliberate headroom denial) rests on the same
assumption and should not be built until T2 is re-derived — a denial move against an opponent
that can re-plan is a move that may simply be absorbed.

**T2 is therefore reframed, and the new question is the opposite of the old one:** not *how do
we exploit a field that cannot adapt*, but *what exactly is v38 adapting, and can we adapt
better?* Two concrete sub-questions, both now cheap to ask with the instruments in `tools/`:

1. **What triggers the replanning?** The divergence starts at day 14-18 and lands in hand
   actions. Is it conditioned on the opponent's board (genuine opponent modelling), or only on
   the agent's own cash and the market price (state-coupling that merely looks reactive)? The
   invariance harness already isolates this: hold the market constant and vary only the
   opponent's board, and see whether the stream still moves.
2. **What does the adaptation buy?** `money_ledger.py` on a v38-vs-us replay, split before and
   after the divergence turn, prices the adaptation in dollars per product — and its residual
   check means the number can be trusted.

Only after those two does it make sense to decide whether we out-adapt v38 or adopt past it.
