# Is searching for our own schedule a way past ~1700? — measured

**Created:** 2026-08-27 · **Author:** Claude Code
**Answer: not with a stock executor. The schedule search works and then saturates,
leaving a −$111,319 margin against our own shipped build. But it converged, from four
independent islands, on a portfolio our route does not grow at all — and that agrees with
two other independent measurements.**

---

## 0. Why this was tried

`55803849` (the melon-20 revert) settled at 63.3% live win rate — the best this project
has recorded — and a rating around 1468 and climbing. The leaderboard says what that is
worth:

| | score | our rank if we scored it |
|---|---:|---:|
| top-10 | 2813.2 | — |
| top-100 | 2469.2 | — |
| our best ever (1727.1) | 1727.1 | **~1000 of 6575** |

So the question is not "can we tune this" but "is there a mechanism that closes a
1,100-point gap". Three findings framed the attempt:

1. **The architecture is not the problem.** `junseok lee` sits at #3 with 2966.3 running
   a *fully static route* — our architectural class, 1,200 Elo above us.
2. **Our code is not the problem.** Measured today: our hardened build beats the raw
   3094 notebook head-to-head **11W–1L (+$1,328)** and is within noise of it against
   recorded field opponents (+$37,951 vs +$38,308). The README's old "loses 3W–21L to the
   raw notebook" is stale — preemption closed it.
3. **Every public agent we can obtain loses to us locally**, while we win 63.3% live.
   The field's better half is not published — and `destbreso/island-ga-moat` says why in
   the open: *"I am publishing the reasoning, the algorithms... I am not publishing the
   schedule the search returns."* People publish the method; the schedule is the moat.

## 1. The tool

`github.com/destbreso/kaggliculture-island-ga`, MIT, 2,007 lines, one dependency
(`kaggle-environments`). Verified before use, not assumed:

- **Engine-exact for 1.32.7.** Its vendored constants match the installed engine on every
  common key, and its price function reproduces `market_price` on **126/126** sampled
  inventory points including the hinge region. (The initial "all 9 products mismatched"
  was `I0` being hoisted to a module constant, not a value difference.)
- **No network, no `subprocess`, no `eval`**; writes only under its own `results/`.
- **The genome is a spec, never an action stream** — the compiler re-derives the whole
  market channel from 12 numbers. That is rule-10-compliant *by construction*: you cannot
  change one term without the others being re-derived.

## 2. What we built around it

| file | what it does |
|---|---|
| `docs/research/ga_fast_eval.py` | direct-`interpreter()` evaluator + correctness gate |
| `docs/research/ga_margin_eval.py` | fitness = **margin vs a real opponent**, not bank vs idle |
| `docs/research/ga_search_fast.py` | runs the search through the library's injectable seams |
| `docs/research/ga_bridge.py` | packages a genome and scores it on *our* comparison scale |

Nothing in `scratch/ext/kaggliculture-island-ga/` was modified; everything goes through
the library's documented `compiler` / `pool_factory` / `eval_stream` seams.

### 2.1 The fast path, and the two real bugs its gate caught

`env.step()` per step runs schema validation, two `StringIO` buffers with
stdout/stderr redirection, traceback machinery, and appends the whole state to history.
Replacing it with a direct `interpreter()` call measured **7.4–8.5×** (not the 36× in
`CLAUDE.md`'s table — that figure is for the *engine step alone*, and here the agent's own
compute is unchanged and now dominant; Amdahl, not an error).

The gate — banks must match the wrapper exactly, per seed — caught two defects that would
each have invalidated every episode of a multi-hour run:

1. **The step counter does not come from the interpreter.** `Environment` sets it in
   `__loop_through_interpreter` as `len(self.steps)`. Without it `obs.step` stays 0, no
   day boundary ever fires, and every episode banks **$0**.
2. **`env.info["seed"]` drives weeds and the shop-unlock draw.** Omit it and the episode
   still runs — on a different world.

This is exactly the failure `CLAUDE.md` rule 6 was written for (a benchmark once reported
0.0024 ms/step because `interpreter()` was short-circuiting on `env.done` and doing
nothing).

### 2.2 Fitness had to be margin, not bank

The library scores a genome by bank against an *idle* opponent. The rating is Elo-like
and pays only for wins, and both players sell into **one** shared market — so a unit sold
is revenue for us *and* headroom denied to them. This project measured that asymmetry
directly on 2026-08-26: cutting our melon 120 → 72 units cost little in isolation but
handed the opponent a market that no longer crashed, and our live win rate against
melon-heavy opponents fell 62% → 41%. Bank-vs-idle cannot see that.

Switching to margin cost exactly **2.0×** per episode. Its gate caught a third real bug:
our agent takes `(obs)` while others take `(obs, config)`; calling with the wrong arity
raised, the caller's `except Exception` turned it into a PASS, and **the opponent silently
did nothing for 720 turns** — making the stock species appear to beat our shipped build by
+$25,970 against a directly measured −$86,249.

> Three separate silent-failure modes in one day, all caught by gates rather than by
> noticing odd numbers later. Each would have produced a confident, wrong result.

## 3. Result

Two searches, 12 screen seeds / 8 disjoint confirm seeds, ~9.2 of 12 cores busy.

**Bank objective** (abandoned once margin was available): gen 1 $34,213 → gen 70 $75,162.
A 0.12h probe on a 3-seed panel showed why the panel had to widen first — 90 generations
produced screen $77,767 against **confirm $41,005**, a $36,762 winner's-curse gap, and the
confirm number *fell* below the slower 12-generation run's $46,481. Speed spent on
generations over a narrow panel buys overfitting, not quality.

**Margin objective**, 58 generations, 24,228 games:

| | margin vs our shipped build |
|---|---:|
| stock species (starting point) | −$146,920 |
| generation 1 best | −$118,531 |
| generation 29 best | **−$89,187** |
| generation 58 best (screen) | −$86,213 |
| **confirm panel, 8 disjoint seeds × 2 seats** | **−$111,319 (0W–16L)** |

Its bank against an idle opponent is **$56,546**; ours is $167,582.

**The search closed ~$50k of a $147k gap in 29 generations and then stopped.** Generations
29–58 produced nothing, and `restarts` stayed at **0** — the island-cataclysm escape never
fired, so "the search saturated" and "the search got stuck and the rescue did not trigger"
are not yet distinguished. The confirm gap of −$25,106 says even the plateau number was
optimistic.

This is consistent with the library author's own warning: *"the reference executor is
deliberately simple... it is the MULTIPLIER on every schedule this search finds: better
routing is worth tens of percent of bank before a single gene changes. If you improve one
file, improve `executor.py`."*

## 4. The finding that is worth more than the result

**All four islands independently converged on the same portfolio:**

```
NW: TOMATO 19-21, STRAWBERRY 3-4
NE: STRAWBERRY 21-24
SW: WHEAT 13-15, MELON 6-8
herd: GOOSE 3-4 + COW 5-7
```

**Our shipped route grows ZERO tomato.** And three independent measurements now point at
the same gap:

| source | signal |
|---|---|
| live losses (`55803849`, 22 losses) | opponents who beat us sell **+78 strawberry, +78 milk, +33 wool, −158 wheat** and grow carrot **and tomato**; we grow 0 tomato, 5 carrot |
| the library's relaxed bound | TOMATO $14,646 + CARROT $13,164 + FERTILIZER $24,917 ≈ **$52k** of revenue in goods our route barely touches |
| this search | four islands, tomato-heavy, unprompted |

Engine 1.32.7 gave CARROT/TOMATO/EGG a `hinge` scarcity curve. It is a real resource and
our route does not collect it. Note also that `FERTILIZER` only pays on *ongoing* crops —
`CLAUDE.md` records it as "currently inert and correctly unused" precisely *because* we
grow none. A tomato/strawberry portfolio would turn that line on too.

## 5. What this licenses, and what it does not

- **Does not license** shipping anything from this search: −$111,319 on a disjoint panel,
  0W–16L.
- **Does not refute** schedule search. It refutes *schedule search under a deliberately
  simple executor*, which is what the author says it is.
- **Does establish**, at three independent sources, that the tomato/carrot hinge is
  untapped by our route — and rule 10 forbids hand-editing our route to reach it, which
  is exactly why a searched schedule plus a competent executor is the shape of any answer.

The open question is now precisely one thing: **how much of the gap is the executor?**
Sized cheaply in `docs/plans/step11-executor.md` before any multi-week build.
