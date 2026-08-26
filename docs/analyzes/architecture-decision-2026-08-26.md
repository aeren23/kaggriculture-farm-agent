# Architecture decision — route surgery vs. v2 planner, judged against the research

**Created:** 2026-08-26 · **Author:** Claude Code
**Question posed:** after four independent guard-layer saturation findings closed the
last cheap lever, choose between **(a)** field-plan surgery on the recorded route and
**(b)** reopening this project's own v2 rollout planner.
**Recommendation: neither, as posed. The evidence points to (c) — a route portfolio
built from public §6b notebooks, with selection tuned to the ladder we actually face.**
**Time remaining: 35 days (deadline 2026-09-30).**

---

## 1. What the research says that bears directly on this choice

Five findings, four of them measured by us and one from another competitor's public
research, all pointing the same direction.

**1.1 — Our guard layer has no remaining degrees of freedom.** Four axes, four
workstreams, all closed: volume (step 7's $0, W-1's probe adding 1 order/episode),
crew and position (W-B.1's feed chain, v2 carrot ×4), timing-earlier (W-3: we never
hold stock), timing-later (P-3: holding gifts the opponent). This is not bad luck; the
route was recorded from an agent tuned to leave nothing idle.

**1.2 — The route, not the architecture, is what caps us.** `junseok lee` sits at **#3
with 2,966.3** running a **fully static route** — cv 0.00 on melon and carrot tile
counts across 15 games, and 87.18% majority-vote consistency on their farmer action
stream (measured today). Our own route family — 17 byte-identical clones — averages
**1,749**. Same architectural class, **1,200 Elo apart.** Whatever the ceiling of a
recorded route is, we are nowhere near it.

**1.3 — There is no dominant route; the field is a rock-paper-scissors cycle.** From
`dzjiann`'s public PPO write-up (`discussion/736439`, `docs/web-search/forum-research.md`
§4a): *"Public B85 beats Andrews 2883, which beats Kaito v35, which beats Public B85"* —
records **30-2, 21-11, 24-8**. And a diagnostic regression: **opponent identity ×
opening choice predicts outcome at 67.5%, versus 56.5% for either alone.** The
interaction term dominates. **"Public B85" is our own route's lineage** — so our route
is not weak in the abstract; it is *strong against one archetype and beaten 24-8 by
another*.

**1.4 — The same source independently reproduces our own W-1b finding.** dzjiann:
*"once committed to an opening branch, prefix constraints remove most alternative
continuations."* We measured exactly that from the other side — switching action tables
mid-game costs **~$39k per affected game**. Two independent derivations of the same
structural fact: **the opening choice is close to irreversible, so it has to be right at
commitment time.**

**1.5 — The top of the field already ships the answer.** From
`docs/web-search/notebooks-research.md`: `boatlee/v21-r1-public-state-route-portfolio`
(**multi-route portfolio architecture**, referenced heavily by destbreso's week-4
analysis) and `mugundhjb/v21-multi-route-agent-sell-divergence-guarder` (**ships 10 route
variants**). The competitive frontier is not a better single route and not a planner —
it is *carrying several routes and choosing among them*.

---

## 2. Option (a) — field-plan surgery on the current route

**Against.** Six consecutive measured NO-GOs, every one traced to a real mechanism, not
to bad execution. Even the cheapest possible edit — deleting 8 melon plantings while
preserving everything else — costs money in both configurations tested. And more
fundamentally: **it optimises the wrong object.** Our route is a majority-vote consensus
reconstruction of a **1,749-rated** family. Polishing it targets that family's ceiling,
while §1.2 shows a different static route reaches 2,966.

**For.** W-C found a real, field-confirmed portfolio gap (melon 19.8 vs top-5's 12.6),
and W-B.1 taught us precisely why the naive edit fails (the wheat second life is
load-bearing for the feed chain). We now know something we did not before.

**Verdict: low expected value at high effort.** Worth keeping as a *cheap add-on* to
whatever route we end up shipping — not as the main line.

## 3. Option (b) — reopen the v2 rollout planner

**For.** The highest ceiling in principle; `CLAUDE.md`'s own benchmark establishes search
is computationally affordable (~41 day-rollouts per turn at an 8× derate); and W-F showed
4 of the true top-5 *are* genuinely reactive, which a planner is and a route is not.

**Against, and this is the substantive part:**

- **35 days.** A planner must not merely work — it must beat a route that four separate
  workstreams just measured as *saturated on every axis*. That route is extremely
  efficient; matching its throughput from scratch is the whole job before adaptivity
  even starts paying.
- **The field has tried the learning route and plateaued.** Forum consensus
  (`discussion/734952`): PPO stuck around **20k** against rule-based **150k+**; a
  structural estimate of **10M+ games** needed for a 720-turn horizon. Rollout search is
  *not* PPO, so this is not decisive — but it is the field's own evidence that the
  learned/planned direction is where effort goes to die in this specific game.
- **§1.3–1.4 say the value is concentrated where a planner has no edge.** Outcome is
  dominated by the *opening × opponent* interaction, and the opening is committed before
  any opponent information exists. A rollout planner searching forward from turn 0 has no
  more information than a route does at that moment — and considerably less accumulated
  tuning.

**Verdict: right answer for a longer runway, wrong bet for 35 days.**

## 4. Option (c) — a route portfolio, selected against the ladder we actually face

**This is what the evidence actually recommends, and it is smaller than either (a) or
(b).**

We already ship a two-route portfolio (`_E279_LOW_ACTIONS` / `_E279_HIGH_ACTIONS`) with
a selector that fires once at day 7 on 25% of the shop information and can never be
revisited. §1.5 says the frontier carries *more* routes; §1.3 says which route you carry
determines who you beat; §1.4 says the choice must be made at commitment time and made
well.

**So the work is: add better routes, and choose among them to maximise win rate against
the opponent distribution we actually meet.** That is an *incremental* change to an
architecture we already run — not a new one.

**Concretely available today, with no new capability:**
- **Alternative routes already on disk**, inside public notebooks we downloaded:
  `boatlee_v16-rc5-highscore` and `raykkretzschmar_rank-your-agent` both carry encoded
  route blobs (verified by scan). `boatlee/v21-r1` (the portfolio notebook) and
  `kaitofukami`'s route — the one measured to beat our lineage **24-8** — are public and
  not yet pulled.
- **The measurement instrument exists**: `bench_duel.py` now reports our Δ / their Δ,
  per-product revenue, self-play, and a measured coupling ranking.
- **The opponent distribution is known**: 86 of our own live replays name exactly who we
  face, and the loss post-mortem already localises 26 of 36 losses to one cell.

**⚠ Rules boundary, stated explicitly because it is easy to get wrong.** Competition
rules **§6b** deem *publicly shared Competition Code* licensed — that is what covers
`agent_route`'s adoption of the 3094 notebook, and it covers other public notebooks
identically. **It does not obviously cover reconstructing a route from another team's
episode replays**, which are game output, not shared code. `junseok lee`'s 87.18%
consistency makes that reconstruction *technically* the single highest-value move
available — and this project has already refused a technically-available shortcut once
on a licensing argument (the reference-agents `_TRACE` blob). **Recommendation: source
routes from §6b notebooks only, and treat replay-derived routes as benchmark opponents,
exactly as the existing boundary does.** If the user wants the replay route considered,
that is a rules question to settle first, not an engineering one.

---

## 5. Recommendation

**Take (c): build the route portfolio from public §6b notebooks, and use `bench_duel`
to select among routes by measured win rate against the opponents we actually face.
Fold (a)'s melon finding in as a cheap experiment on whichever route wins. Do not open
(b) in the remaining 35 days.**

Reasons, in order of weight:

1. **It targets the measured cause.** Our route family is at 1,749; a static route of the
   same class is at 2,966. The variable that matters is *which route*, and we have been
   optimising everything except that.
2. **It is what the frontier actually ships** (§1.5) — not an inference, a documented
   observation about two public portfolio notebooks.
3. **It is the only option whose central risk is already retired.** (a) is blocked by four
   saturations; (b) is blocked by time and by the field's own plateau evidence. (c) needs
   no new capability — we have the technique, the data, the harness, and the rules basis.
4. **It converts an RPS liability into an asset.** We are currently one fixed rock in a
   rock-paper-scissors game, losing 24-8 to one archetype. Carrying more routes is the
   direct counter, and §1.3's 67.5% interaction figure sizes the prize.

## 6. What would change this recommendation

- **If the §6b notebook routes turn out to be byte-identical to ours.** destbreso's DNA
  analysis already found several public "variants" are the same underlying route
  (`mugundhjb`'s 10 variants are reported byte-identical to known public routes). If
  every accessible route is our route, (c) collapses and (a) becomes the fallback.
  **This is the first thing to check, and it is cheap.**
- **If a portfolio cannot be selected well.** With no opponent information at turn 0,
  selection may reduce to a fixed mixed strategy — still worth something (dzjiann's own
  reading), but far less than the 67.5% figure suggests.
- **If the user's risk appetite favours the higher ceiling.** (b) is genuinely the better
  answer given a longer runway; the argument against it here is time and evidence about
  *this* game, not a claim that planning is wrong.
