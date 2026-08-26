# Step 10 — responding to the melon RPS cycle

**Created:** 2026-08-26 · **Author:** Claude Code
**Premise:** `docs/analyzes/rps-cycle-and-the-55784274-drop-2026-08-26.md` — the field
contains a rock-paper-scissors cycle in melon acreage, our two available table
generations are near-perfect counters to opposite halves of it, and neither dominates.

---

## 0. What the diagnosis actually constrains

Four facts bound every option below. They are measured, not assumed.

1. **No dominant table.** OLD (melon-20) projects 56.3% at the field composition our
   rating faces; NEW (melon-12) projects 43.8%. Flip the composition and the ordering
   flips. There is no "correct" fixed table.
2. **Reactive melon acreage is impossible.** We commit melon on **day 1**; the opponent's
   melon level is not classifiable above the base rate until **day 12**. This is closed —
   do not re-open it without a new signal.
3. **The LOW arm is the ceiling.** OLD LOW scores 17.8% against melon-light opponents
   (n=45) — the worst cell in the matrix, and melon-light *is* the top band. LOW runs 71%
   of games. This single cell is what caps the melon-20 build at ~1700.
4. **The local bench cannot currently see any of this.** It saturates at 100% win rate
   against opponents we beat by $18k–21k, so it reports margin changes it cannot price
   and win-rate changes it cannot detect.

**Consequence for sequencing: W-1 blocks everything else.** Shipping another table
decision on the current bench would repeat exactly the error that produced 1279.7.

---

## 1. Workstreams

### W-1 — Rebuild the ladder so it can measure this — **DONE (partial), 2026-08-26**

The bench must contain opponents that are (a) at **parity**, and (b) distributed like the
**live field**. Both are now buildable: `bench_duel.py` already accepts `variant:<name>`
as an opponent, and the source notebook carries ten action tables spanning both sides of
the cycle.

- Build variant-opponents from the route family's own tables: legacy melon-20, current
  melon-12, `8C6S_3Q`, `6C8S_3Q`, both `6C12S_4Q` HIGH variants.
- Weight the ladder to the live composition (**72% melon-heavy / 22% melon-light** at our
  current band; also run a 37/63 arm for the top band).
- **Add a parity gate**: any opponent whose mean margin exceeds ±$10k is reported as
  UNINFORMATIVE and excluded from the win-rate headline. `rancher_rita` (0 melon,
  $11.7k bank) fails this outright and should stop being cited.
- Report per-bucket win rate (vs melon-heavy / vs melon-light) on every row, never a
  single pooled number — §2 of the analysis shows the pooled number inverts the
  conclusion.

**Done means:** the bench reproduces the live per-bucket rates for both shipped
generations within ~10 points. If it cannot reproduce a *known* result, it cannot be
trusted on an unknown one (rule 6).

> **RESULT: the gate FAILED (worst deviation 59.0pp) and the failure is the finding.**
> Win rate saturates against EVERY opponent available to us -- our legacy tables, the four
> reference agents, and even verbatim replays of live opponents that beat us all lose
> 8W-0L. **The melon-heavy bucket has no local win-rate proxy.**
>
> What the bench *can* do, and what W-2 was decided on: **margin ordering against
> EXTERNAL opponents**. Grouping every melon-heavy margin by opponent provenance,
> our own family ranks the upgrade better **4/4** while nine external opponents rank the
> previous pair better **9/9** -- and live agrees with the external group. **Self-play
> against our own family inverts the answer.** Two further defects in the bench itself
> were found and fixed (a margin-only parity gate passes an 8W-0L opponent at +$1,735; a
> weighted headline computed over a bucket that ranks nothing). Full detail:
> [`w1-field-bench-2026-08-26.md`](../analyzes/w1-field-bench-2026-08-26.md).

### W-2 — The revert decision — **DONE and SHIPPED, 2026-08-26**

At our current band the previously shipped tables project **56.3% vs 43.8%**. The
straightforward move is a whole-package revert (rule 10 compliant — restoring a coherent
package, not editing terms).

- Revert `_E279_LOW_ACTIONS` and `_E279_HIGH_ACTIONS` to the pre-2026-08-26 tables.
- **Do not revert LOW only.** OLD LOW + NEW HIGH projects 51.8%, worse than reverting
  both (56.3%).
- Validate on W-1's bench before shipping, and state the projection it is being shipped
  against so the next post-mortem can check it.

> **RESULT: reverted.** Three independent measurements agree, none of them self-play:
> live melon-heavy bucket 62.0% vs 41.0% (n=50/39); local LOW-latching seeds +$32,771 vs
> +$24,793 (5/5 external opponents); local HIGH-latching seeds +$33,286 vs +$20,419 (3/3).
> The plan's own "do not revert LOW only" instruction turned out to be an understatement:
> `old_low_new_high` measured **-$49,900 mean / -$137,639 worst** and was the only
> non-saturated cell of the day. The two tables share a **handoff joint at step 168** --
> `_e279_selected_expert` returns `None` until then, so days 0-6 always run LOW and HIGH
> inherits that board. **Rule 10 governs the joint between the tables, not just the cells
> inside one** -- first measured demonstration. The notebook's internally-coherent
> `legacy_pair` was also tried and lost narrowly (+$31,728 vs +$33,018, 3/3), and lacks
> `gen_old`'s proven live record.

**Known limitation, stated up front:** this recovers the ~1650–1730 band and nothing
more. It is a stabilisation, not progress toward top-10. Ship it to stop the bleeding,
not as an answer.

### W-3 — Why is the HIGH arm twice as good as LOW?

OLD HIGH scores **71.4%** overall and **75.0%** against melon-heavy (n=28); OLD LOW
scores 40.8%. HIGH also holds up against melon-light (66.7%) where LOW collapses (17.8%).
HIGH fires in ~29% of games.

- Establish whether HIGH wins because the **table** is better (it runs 4 quadrants vs
  LOW's 3) or because YARN_STORE games are structurally easier. The two demand opposite
  responses.
- If the table: widen the selector. A selector change is **not** a table edit and is
  permitted — but note the recorded local result that swapping HIGH's table alone
  measured −$2,180, i.e. HIGH may be coupled to the YARN_STORE condition it is selected
  on. Test the selector, not the table.
- This is the **highest-ceiling item on the list** and should be prioritised over W-5.

### W-4 — Reactive melon liquidation (the one reactive lever that survives)

Acreage cannot be reactive; **liquidation can**. Melon's `first_yield_day` is 10 and the
opponent's melon level becomes 96–98% classifiable at **day 12**, so there is a real
decision window on the sell side.

- Rule: once the opponent is classified melon-heavy, dump our melon ahead of their second
  replant cycle rather than on the recorded schedule.
- **Guard-layer only, and it must ADD orders, never substitute recorded ones** (rule 10;
  W-1b's −$39k per switched game is the precedent for substitution).
- Prior evidence is discouraging and must be respected: step 7's S-1/S-3 sell additions
  measured exactly **$0** because the route already liquidates everything, and W-3/P-2
  found the shed empty at every hour. Check *first* whether melon is actually still held
  at the moment the signal arrives — if not, this is dead on arrival and should be closed
  in an hour, not a week.

### W-5 — Is there a table that is not on either horn?

We are choosing between melon-20 and melon-12 because those are the two we happen to
have. The source notebook carries **ten** tables and eight are unprofiled.

- Profile all ten for: melon plantings, **melon replant ratio**, strawberry, wheat,
  quadrant count. **DONE 2026-08-26** (`profile_route_tables.py`): every table is a flat
  melon 12 or 20 with **no replanting at all**, so the field's 1.41x turnover is not
  reachable from this notebook. The most hopeful branch of W-5 is closed. One useful
  find: `_ACTIONS_6C12S_4Q_SECOND_YARN` is the only current-generation melon-HEAVY
  4-quadrant table -- measured as `new_low_second_yarn`, +$20,521 against `gen_old`'s
  +$33,286, so not adopted.
- **A separate finding that reframes W-5 entirely:** the five recorded live melon-heavy
  opponents all share ONE profile -- melon 19 / strawberry 37 / wheat 143 -- which is a
  route **none of our fourteen tables carries**. The field's dominant build is outside
  this family, so searching inside it has a ceiling.
- The specific thing to look for: the field gets ~109 melon units from 12.4 concurrent
  tiles by **replanting 1.41×**; we get 72 from 12 tiles at 1.00×. A table that replants
  melon would carry melon-20's race volume on melon-12's land footprint — strictly better
  than either horn, if one exists.
- Whole tables only. No hand-edits (rule 10).

---

## 2. Sequencing

```
W-1 (bench)  ──┬──> W-2 (revert, ship)       ← stops the bleeding
               ├──> W-3 (HIGH selector)      ← highest ceiling
               ├──> W-5 (table search)       ← may dissolve the dilemma
               └──> W-4 (reactive sell)      ← cheap, likely dead, close it fast
```

W-2 can ship as soon as W-1 validates, and should not wait for W-3/W-5.

## 3. Explicitly not doing

- **Hand-editing melon cells in `_E279_*_ACTIONS` to reach a middle acreage.** Rule 10;
  eight prior workstreams died this way.
- **Re-opening reactive melon acreage.** Closed by measurement (§0.2). Reopen only if a
  genuinely new day-0/day-1 signal is found.
- **Any ship decision measured on self-play against our own predecessor.** That is the
  measurement that produced 1279.7.
- **Citing `rancher_rita`.** Decoupled (coupling 0.16), 0 melon, $11.7k bank — it cannot
  represent anything in the live field.

## 4. Risks

| risk | mitigation |
|---|---|
| The revert restores the old **ceiling** along with the old floor | Accepted knowingly; W-3/W-5 are the ceiling work. Do not let W-2's success close step 10. |
| Field composition shifts melon-light as more teams adopt the current public build, making the revert stale | Re-measure composition on every post-mortem. It is one line of analysis and it inverts conclusions. |
| The 50.0% cells for NEW vs melon-light (n=8, n=4) are noise | Do not build on them. W-1's bench is what should price that cell. |
| We are in a rating trough where the population is worst for us, and the revert's projection assumes we stay there | The projection is per-bucket, so it survives a composition change — but re-check it once the rating moves. |
