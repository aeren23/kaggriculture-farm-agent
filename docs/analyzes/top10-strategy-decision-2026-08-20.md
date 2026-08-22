# The top-10 decision: what actually wins this competition, and what we have been optimizing instead

**Date:** 2026-08-20 · **Trigger:** the user's directive after Step 2 returned no winner —
*"ben o top-10 istiyorum… artık ilerlemek için bir şeyler yapma vakti"* · **Analysis +
two decisive measurements. No agent code changed.**

> **Two findings, and the second one invalidates the objective function this project has
> optimized for eight weeks.**
>
> 1. **The top of this leaderboard does not run heuristics. It replays a route
>    reconstructed from public replays.** Confirmed by decoding the public 3094-score
>    notebook — above the ~3,050 top-10 threshold — whose own embedded docstring reads:
>    *"public-replay consensus route with generic execution guards. This is a behavioral
>    reconstruction from twelve public traces."*
> 2. **Among four agents that share an identical field plan and differ only in their SELL
>    layer, the one with the LOWEST standalone bank beats every other one head-to-head.**
>    Bank ordering and ladder ordering are not merely different — they are **inverted**.
>
> We have spent this project optimizing mirror-arm mean bank. That is measurably not the
> quantity that decides ladder position.

---

## 1. What the top of the leaderboard actually is

`salemali7/3094-score-kaggriculture` is public, upvoted, and scores **3094** — above the
top-10 threshold. Its notebook is two cells: a base64 blob and a packaging cell. Decoding
the blob yields a `main.py` whose own module docstring states:

> *"BL-MDgogo-10C4S-R0: public-replay consensus route with generic execution guards. This
> is a behavioral reconstruction from twelve public traces, not either team's hidden source
> policy. Clone preemption is disabled in this experiment."*

Its markdown describes the method openly: three public replays (`92165990`, `92185587`,
`92223213`) were compared, found to agree on **~99.91% of market decision points**, and the
most frequent action at each step was taken as the route. On top of that sits a thin
adaptive layer — worker-count adaptation, and a recovery mechanism that clears a blocking
weed and resumes the schedule.

This matches, independently, what the reference-agents dataset's `NOTICE` documents for its
own tiers 6–9: identical 712-turn sequences played by **104 distinct teams**, no single team
being the author. And it matches the "Zero to Top Meta" diary's entire arc (c14 → c92):
download the leaders' replays, extract the repeatable part, layer a market controller on it.

**This is the standard, openly-documented methodology of this competition's top band. It is
not a fringe exploit.** Our agent — an adaptive heuristic priority-tier router — is playing
a different game than the field is.

---

## 2. The measurement that changes our objective function

The reference ladder's tiers 6–9 all run the **same** field plan. They differ **only** in
the market/SELL layer. Their standalone banks against `starter`, and their head-to-head
records against each other:

| agent | standalone bank | head-to-head record vs the other three |
|---|---:|---|
| `ledger_lena` | **$164,540** (highest) | loses 1–5 to cleo, 2–4 to silas |
| `broker_bea` | $164,265 | **loses to all three** (1–5, 0–6, 0–6) |
| `slotter_silas` | $162,999 | loses 0–6 to cleo |
| **`closer_cleo`** | **$148,546 (LOWEST)** | **beats all three** (6–0, 6–0, 5–1) |

**The agent that banks $16,000 less than the best beats every one of them head-to-head, 17
wins to 1.** Same production, different selling.

`closer_cleo`'s documented difference, from the dataset's own manifest: it reorders sells
*only within the market slots the plan already used for selling*, so a later
`BUY_PRODUCT WHEAT` in the same turn does not fail on a near-zero balance. The manifest
calls it *"the subtlest lesson in the dataset, and the most expensive one to learn the hard
way."*

**Consequence for us, stated plainly: every GO/NO-GO decision this project has made was
scored on mirror-arm mean bank.** That metric would rank `ledger_lena` first and
`closer_cleo` last. The ladder ranks them in the opposite order. This is the same lesson
the "Zero to Top Meta" author hit at rank 9 — *"C70 already crushed weaker agents, while its
rigid route and largely fixed sell timing failed to convert the few close games that
mattered"* — and the same one `CLAUDE.md`'s own opening premise states and this project then
did not operationalize: *"the rating is Elo-like and indifferent to coin margin."*

---

## 3. Where we actually stand

| | our agent | meta line | gap |
|---|---:|---:|---|
| bank vs `starter` (same engine, 1.32.6) | $69,077 | **$185,289** | **2.7×** |
| bank vs a do-nothing opponent | $70,078 | — | — |
| head-to-head vs meta line (4 seeds × 2 seats) | **0–32** | — | — |
| head-to-head vs reference tiers 0–5 | 8–0 each | — | — |
| live ladder score | **569–594** | ~3,000+ | **~5×** |

And the search that was supposed to find the missing constant found nothing
(`docs/plans/step2-layer-a-search.md`): five Layer A axes swept jointly, converging back to
an already-closed dead end. **The heuristic is at its ceiling, and its ceiling is 2.7×
below the field's floor at the top.**

---

## 4. The decision

Three paths. Only one is consistent with the evidence and the 41-day runway
(final deadline 2026-09-30).

### Path A — keep tuning the heuristic
**Ruled out by measurement.** ~20 single-factor experiments and one systematic 5-axis joint
search have all returned nothing. The remaining untested constants are third-order.

### Path B — adopt the field's architecture: a route executor
Derive a production route from public replay data (which Kaggle publishes, and which the
entire top band openly does), execute it with adaptive guards, and **layer our own market
controller on top** — because §2 proves that is where head-to-head edge actually lives, and
it is the one component the shared route does *not* provide.

We already hold most of the prerequisites:
- the reference ladder as a benchmark opponent set (`bench_reference_ladder.py`)
- a verified-correct market model (`agent/market.py`, cross-checked against `price_curves.csv`)
- a reconciled money-audit harness (`bench_money_audit.py`, `resid=$0`)
- `kaggle/kaggriculture-episodes-*` daily replay dumps, CLI-accessible

### Path C — change the objective function only *(do this regardless)*
Stop scoring candidates on mirror-arm mean bank. Score on **head-to-head win rate against
the reference ladder**. This is cheap, needs no architecture change, and §2 shows our
current metric can rank a candidate first that the ladder would rank last. **This is a
methodological fix that should happen whichever of A/B is chosen.**

**Recommendation: C immediately, then B.**

### 4.0 Path B — attempted 2026-08-21, two sub-findings, both closed

**Sub-attempt 1: literal consensus-trace extraction from public replays.** Downloaded the
three episodes the 3094-score notebook cites (92165990/92185587/92223213) and extracted
the higher-scoring seat's full action sequence from each
(`docs/research/route_extract_consensus.py`). **Whole-payload agreement was lower than the
notebook's own claimed 99.91%** — farmer 87.5%, market 67.8%, hands 49.4% — and per-unit
(index-aligned) hand-action agreement was only **7.9%**. Root cause: these three episodes
run on **three different random seeds**, so weed spawns, board layout details and
therefore low-level pathfinding genuinely differ turn to turn even under an identical
underlying strategy. A literal frozen action-index trace extracted this way would not
reliably reproduce across the different seed our own live games will run under.

This does **not** contradict the earlier finding that the reference-agents' own frozen
`_TRACE` performs well across seeds 7000–7003 (`bench_reference_ladder.py`) — that trace
appears engineered to be seed-tolerant at the field-plan level (a fixed walk pattern that
works "well enough" regardless of terrain, since shop/market dynamics dominate the score
far more than a few wasted tiles). Reconstructing an equivalently seed-tolerant literal
trace from three raw human replays via simple majority vote is a harder engineering
problem than extracting *aggregate structure* is, and was not pursued further.

**Sub-attempt 2: adopt the meta blueprint's crew-ramp STRUCTURE (not its trace), tested
properly.** The one clearly open, structurally-motivated axis this session had not yet
tested: a day-indexed hire ramp settling at the already-validated flat value of 10
(distinct from crew-ceiling.md's rejected *increases* and step2's rejected *decreases* —
both flat). `docs/research/sim_crew_ramp.py`, 8 seeds, both arms:

| candidate | mirror mean | mirror health | `pass` mean |
|---|---:|---|---:|
| flat10 (SHIPPED) | $49,834 | CLEAN | $68,221 |
| ramp_gentle (4→6→8→10, settles day 6) | $49,590 (−$244) | **VIOLATION alost=1** | $59,098 (−$9,123) |
| ramp_fast (6→8→10, settles day 3) | $45,380 (−$4,454, sd $6,745) | CLEAN | $63,438 (−$4,783) |

**Decisive NO-GO, both shapes, both arms.** Even the gentlest ramp — nearly flat in mirror
mean — introduces a health violation and loses meaningfully in `pass`. **`hire_hands=10`
flat from day 0 is now confirmed optimal against flat increases (crew-ceiling.md), flat
decreases (step2-layer-a-search.md), AND a day-indexed ramp (here) — three independent
shapes, all closed.** The meta line's cheaper-early crew does not transfer to this
architecture; the mechanism is not diagnosed further here (would need its own trace, and
the axis is now closed regardless of why).

**Reading these two sub-attempts together:** the literal-imitation half of Path B is
harder to execute correctly than expected (seed sensitivity), and the
structure-adoption half's one genuinely new candidate is also closed. What remains
untested from Path B's original motivation (§2's head-to-head inversion) is specifically
the **market/SELL layer** — `closer_cleo` beat higher-banking siblings purely by
reordering *when* sells happen, and this project's own sell-timing work
(`priority-4/sell-timing.md`) was measured under `pass`/mirror, which §2's own logic says
cannot detect this kind of value (no opponent contests the market). **This is the one
part of Path B not yet actually tried, and it is the part directly implicated by the
measured mechanism, not by another guess** — recommended as the next concrete step,
tested against the reference ladder rather than `pass`/mirror.

### 4.0b The rules question is resolved, and a validated Path B asset now exists

**2026-08-21 — the user supplied the actual competition rules text (§6, Submission Code
Requirements), resolving the open question this document raised.**

> **Tracked going forward in its own plan document:**
> [`docs/plans/step3-adopt-public-agent.md`](../plans/step3-adopt-public-agent.md) — the
> rules ruling, the validation numbers below, and the four remaining workstreams
> (health-violation trace, timing verification, safety hardening, clone-preemption
> tuning) are consolidated there in this project's standard tracked-workstream format.
> This section remains as the narrative record of how the finding was reached.

> *6b. Public Code Sharing. You are permitted to publicly share Competition Code...
> required to share it on Kaggle.com on the discussion forum or notebooks associated
> specifically with the Competition... By so sharing, you are deemed to have licensed the
> shared code under an Open Source Initiative-approved license... that in no event limits
> commercial use.*
> *6c. Use of Open Source. ...you must only use open source code licensed under an Open
> Source Initiative-approved license.*

**This directly covers the 3094-score notebook.** It is a public Kaggle notebook whose
`kernel-metadata.json` names `competition_sources: ["kaggriculture"]` and
`is_private: false` — exactly the mechanism 6b describes. Its author's act of publishing
it there means the code is *deemed* OSI-licensed, which satisfies 6c. **This is a
materially different case from the reference-agents dataset's own base85 `_TRACE` blob**,
whose NOTICE explicitly states no single team can be credited as its author or license
holder — 6b's deeming mechanism operates on an identifiable "you" who chose to share;
that specific artifact's provenance does not cleanly resolve to one. The caution against
using that specific blob (§ elsewhere in this document, and
`external-meta-analysis-2026-08-20.md` §11) stands unchanged.

**Decoded the notebook's `main.py` in full** (pure string-extraction + base64 decode of
the cell source — no execution of untrusted code during decoding; SHA-256 verified
against the packaging cell's own `EXPECTED_MAIN_SHA` exactly). It is a **1,003-line,
genuinely sophisticated agent** — not a naive trace dump: a mixture-of-two-experts field
plan (selects between two recorded routes at step 168 based on which shops the game has
unlocked by then), impact-ranked sell-slot ordering, terminal liquidation, weed-repair and
room-eviction guards, feed guards, and a **clone-detection/front-run system that ships
disabled** (`_PREEMPT_ENABLED = False`).

**Validated against our own reference ladder and our own telemetry — decisively strong,
with real, specific caveats, not unconditionally clean:**

| test | result |
|---|---|
| head-to-head vs `rancher_rita`, `broker_bea`, `closer_cleo` (4 seeds × 2 seats) | **24W–0L, 100%** — the same opponent set that beats our own agent 16 times out of 24 |
| margin vs `broker_bea` / `closer_cleo` (the two that beat us 0–32 combined) | **+$25,996 / +$28,129 mean**, all 8 games each |
| bank vs `starter` (4 seeds) | **$140,799 – $198,653** (our own agent: $69,077) |
| health (our own `telemetry.collect_episode_metrics`) | **`plants_lost_unwatered = 1` in every one of 4 seeds; `animals_lost_unfed = 1` in 1 of 4`** — small, consistent, likely a fixable edge case (plausibly the expert-switch boundary at step 168), but **not clean by this project's own hard gate as-is** |
| worst turn (local hardware) | 34–104 ms — comfortably under 1,000 ms locally, but **not yet checked against this project's own 8× Kaggle-hardware derate assumption** the way `main.py`'s canary instrumentation checks our own agent |

**Answering "what is left for us to do" directly, since adopting a strong public
foundation is not the same as being finished:**
1. **Fix the health violation.** A consistent `plost=1` across every seed is a specific,
   probably-findable bug (rule 3's own discipline applies to any agent we would submit,
   not only ones we wrote from scratch) — not a blanket disqualifier, but not shippable
   until traced.
2. **Check timing against the real derate assumption**, the same way `main.py`'s own
   canary work already did for our agent.
3. **Harden it with this project's own submission-safety discipline** — exception safety,
   the fallback-action guard, the pre-submission checklist (`CLAUDE.md` rule 5) — none of
   which this notebook's packaging cell provides.
4. **The genuinely open, ours-to-build piece: `_PREEMPT_ENABLED = False`.** The file ships
   a clone-detection/front-run system, disabled. `CLAUDE.md`'s own architecture decision
   explicitly permits exactly this one form of opponent modelling ("melon-race
   detection"). Measuring whether enabling and tuning it helps — with this project's own
   multi-seed, health-gated, two-arm rigor, which is more disciplined than what most
   public notebooks apply to their own tuning — is real, differentiated engineering.

### 4.1 Path C — DONE, 2026-08-20

`docs/research/bench_h2h_winrate.py` built and run against the shipped agent. Opponent set:
`rancher_rita` (nearest our level), `broker_bea` (near-highest bank, worst head-to-head),
`closer_cleo` (lowest bank, best head-to-head). 4 seeds × both seats = 8 games each.

| opponent | record | win rate | mean margin |
|---|---|---:|---:|
| `rancher_rita` | 8W–0L | 100.0% | +$22,262 |
| `broker_bea` | 0W–8L | 0.0% | −$84,684 |
| `closer_cleo` | 0W–8L | 0.0% | −$78,242 |
| **TOTAL** | **8W–16L** | **33.3%** | — |

**This is now the number to judge candidates on, and it is recorded as the baseline.** Note
what it exposes that mean bank hides: we are a *perfect* 100% against the tier we can beat
and a *perfect* 0% against the tier that matters, with no close games anywhere. There is no
marginal band for a small improvement to convert — which is precisely why twenty
constant-tweaks moved nothing, and precisely the shape the "Zero to Top Meta" author
described at his own plateau.

---

## 5. The judgement that is the user's to make, not mine

Path B rests on deriving a route from **public competition replay data**. The position, as
far as this analysis can establish it:

- Kaggle publishes these replays; the daily dumps are a public dataset.
- Multiple high-vote public notebooks openly document this exact method.
- The reference-agents `NOTICE` states the shared line *"is reconstructible from public
  replay data by anyone who wants it, and it reaches you on whatever terms the competition's
  own rules provide."*

**This analysis does not assert that it is permitted — that is a competition-rules
judgement about the user's own submission, and it should be checked against the
competition's rules page before any code is written on this path.** What is *not* proposed
is copying the reference-agents dataset's base85 `_TRACE` blob: its author explicitly
disclaimed the ability to license it, and `docs/analyzes/external-meta-analysis-2026-08-20.md`
§11's ruling on that specific artifact stands unchanged.

> **Rules check performed, 2026-08-21 — could not read the literal rules text (the
> Kaggle rules tab is JS-rendered and login-gated, the same limitation
> `strategy-analysis-critique.md` already documented for discussion pages), but found
> strong first-party and community evidence this is within this competition's
> established norm rather than an "external data" violation:**
> - **Kaggle's own official CLI documentation** states the intended use of the
>   episode-replay download feature explicitly: *"You can study how the leading teams'
>   agents are performing — useful for scouting strategies or understanding the
>   metagame."* (`kaggle-cli/docs/simulation_competitions.md`)
> - **Multiple public notebooks within this specific competition** openly title and
>   document exactly this approach — `kaggriculture-adaptive-replay-agent`,
>   `kaggriculture-multi-route-farming-agent`, and the decoded 3094-score notebook (§1).
> - **The generic Kaggle rule this could collide with** ("privately sharing code/data
>   outside your team is not permitted"; "external data not permitted in most
>   competitions") targets bringing in data *unrelated* to the competition, or sharing
>   *your own* solution with a hand-picked subset of people. Public episode replays that
>   Kaggle's own platform generates during normal ladder play, retrievable by any
>   competitor via first-party CLI tooling, are neither — they are the same category of
>   public information as the leaderboard itself.
> - **Standing project precedent, independent of this check:** `docs/project_plan.md`'s
>   backlog already cites the Kore Fleets competition's replay-imitation approach as a
>   documented working precedent in a past Kaggle simulation competition.
>
> **This is evidence, not a login-verified reading of the current rules text.** Recommend
> the user do a final 30-second personal check of the competition's own Rules tab
> (session-gated, so this analysis cannot do it) before anything built on this path is
> *submitted* — building the technical harness is not itself a compliance question, only
> the eventual submission is. **Proceeding to build on this evidence.**

Note also `docs/project_plan.md`'s own backlog already anticipated this: *"Imitation
learning from downloaded top replays… **Late-season option at best.**"* It is now late
season.

---

## 6. What this contradicts, and why the contradiction is legitimate

`CLAUDE.md`'s Architecture section commits to v1 heuristic → v2 rollout search, and lists
imitation among things not to build. **That decision was made in week 1, before this
project had any observation of the top band**, and its own stated reasoning was about
action-space encoding difficulty for an RL policy — a different technique from route
execution. The three facts that would have changed it were not available then:

1. the top band converged on route replay (§1),
2. head-to-head ordering inverts bank ordering (§2),
3. our heuristic's ceiling is 2.7× below the field's top (§3).

Revisiting an architecture decision on new evidence is what the decision was for. It should
be revisited **explicitly, in `CLAUDE.md`**, not quietly worked around.

---

## 7. Reproduction

```bash
# The 3094 notebook and its decoded route (analysis only)
kaggle kernels pull salemali7/3094-score-kaggriculture -p data/external/notebooks/... -m

# The head-to-head inversion (§2)
#   data/external/reference-agents/baseline_league.csv   (head-to-head records)
#   data/external/reference-agents/agents_manifest.csv   (standalone banks)

# Our own position (§3)
uv run python docs/research/bench_reference_ladder.py 24
```

| claim | source |
|---|---|
| 3094 notebook is a replay reconstruction | its own decoded module docstring, `kernel-metadata.json` (public, competition-sourced) |
| head-to-head inverts standalone bank | `baseline_league.csv` + `agents_manifest.csv` |
| 104 teams share one route | reference-agents `NOTICE` |
| our 0–32 vs the meta line | `docs/analyzes/external-meta-analysis-2026-08-20.md` §2 |
| the heuristic's ceiling | `docs/plans/step2-layer-a-search.md` §3 |
| "rating rewards wins, not surplus coins" | "Zero to Top Meta" §4.8, quoted in the external analysis §8 |
