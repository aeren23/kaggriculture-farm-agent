# Project State

> Overwritten on each update - reflects current status only, not history.
> For historical record, see `docs/project_log.md`.

**Last updated:** 2026-08-31

> ## DECISION: `agent_frontier` INTO THE SECOND SLOT -- A FLOOR, NOT THE DESTINATION (2026-08-31)
>
> **Packaged:** [`agent_frontier/submission.tar.gz`](../agent_frontier/README.md) -- 23,109
> bytes, `main.py` at the archive root, contained-file sha256
> `2436d0c27891d0dab8a08f44f4e4b6fafdfedac904f34eeaf540b2dc11797222`. Verified three ways:
> extracted copy byte-identical, neutral-directory `env.run()` reaches `DONE` vs `random`
> and `starter`, archive 0.022 MiB against the 100 MiB limit. **Not yet submitted --
> submission itself is the user's action, per this project's standing risk protocol.**
>
> ### Why: the adoption-ceiling reading was wrong, and the correction is decisive
>
> **Analysis:** [`adoption-ceiling-was-wrong-2026-08-31.md`](analyzes/adoption-ceiling-was-wrong-2026-08-31.md)
>
> The earlier "v48/frontier families cap near 2,372, adoption cannot reach top-10" claim
> used `rating_after` restricted to submissions with >=10 rated episodes -- a subset that
> **tops out at 2,421** and structurally under-covers the top band (per-submission crawl
> priority). Joining the fingerprint to teams' actual `ladder_score` instead:
>
> | h100 family | teams in top 100 | best board score | ranks held |
> |---|---:|---:|---|
> | `agent_frontier`'s opening | 6 | **2,862** | **#4, #5** |
> | `agent_route`'s opening (shipped) | 2 | 2,832 | #7 |
> | `agent_v48`'s opening (live now) | 29 | 2,808 | #12 |
>
> Top-10 cut is ~2,820. **Three of the five most common openings in the top 100 are
> packages we already hold or ran.** This is circumstantial rather than proof of identical
> code (family members diverge post-turn-100, but `agent_v48` diverges from itself across
> seeds too -- the package is world-reactive, so divergence across teams in different
> worlds is what identical copies would also look like). One detail sharpens it:
> **`NIklitaCheporev` runs our own shipped `agent_route` opening and sits at #7 (2,832)**
> where we scored 1,439 with that same build -- so the opening is not the differentiator,
> the post-turn-100 behaviour is, and we hold `agent_v48`/`agent_frontier` **whole**, not
> merely their openings.
>
> ### The production arc is closed, independently, and does not change this decision
>
> **Analysis:** [`the-schedule-is-the-constraint.md`](../docs/research/idea3/the-schedule-is-the-constraint.md)
>
> Five separate production-side edits were benched after the user waived rule 10 for
> serious investigation. All five lost, none broke a dependent term (health identical to
> baseline in every arm), so none is the classic rule-10 failure:
>
> | probe | paired margin |
> |---|---:|
> | hold strawberry, sell later | -$284 |
> | cut the second melon wave | -$1,870 |
> | divert the late strawberry wave to another crop | **-$24,000** |
> | buy the 4th quadrant | -$3,987 (= the list price) |
> | 4th quadrant + idle-hand planting | -$4,889 |
>
> The late-strawberry-swap result generalises: **our supply of a contested good earns us
> revenue AND suppresses the opponent's revenue in the same good**, so reducing it loses
> both halves. And production cannot be profitably increased either -- land, seeds and idle
> hands are available at the 4th quadrant, but no hand is ever sent to walk there, because
> that is choreography, which the recorded route's schedule does not carry. **The schedule
> is squeezed from both sides.** This confirms rule 10 from five independent directions
> rather than taking it on authority -- worth what it cost, since two of the five refuted
> specific arguments made for editing the route.
>
> ### What survives, unaffected by any of the above
>
> The opponent model built this session is real and touches none of the closed levers:
>
> | piece | result | horizon |
> |---|---|---|
> | opponent's melon bucket, from cumulative plantings ([idea 4](../docs/research/idea4/findings.md)) | **99%** accurate | day 8 |
> | opponent's remaining supply, from their visible board ([idea 1](../docs/research/idea1/findings.md)) | **+36..+67%** vs "assume average" | day 10-12 |
> | price path vs persistence ([idea 2](../docs/research/idea2/findings.md)) | positive in **44/48** cells; strawberry **78%** | day 10-12 |
>
> All deterministic (board scan + engine's own tables/`market_price`), costing microseconds.
> What is missing is not the model -- it is an action inside the guard layer worth attaching
> to it, since every liquidation-side lever tried so far has been closed by the mechanism
> above (withholding a shared good helps the opponent as much as it helps us).
>
> ### The decision, stated so it cannot be misread later
>
> **`agent_frontier` is adopted whole and unmodified -- this is a floor, not the
> destination.** The user's explicit direction: continue serious development on top of it
> rather than treating adoption as final. Top-10 remains the goal. The immediate next
> question is where a genuine edge can still be built now that the liquidation-side and
> production-side levers on the CURRENT route are exhausted -- candidates include a
> different route family entirely (one whose schedule was built to leave room for
> opponent-reactive planting), or resuming the search line (`island-GA`) with the
> live-calibrated opponent panel as its fitness function instead of the stock executor that
> made it saturate before.
>
> ### NEXT
>
> 1. User submits `agent_frontier/submission.tar.gz` into the second slot (this session
>    does not submit, per the standing risk protocol).
> 2. Decide which of the two development lines to open next: a new route family search, or
>    reopening `island-GA` search against the calibrated panel.

> ## THE GRAFT: ITS INPUT SIDE WORKS, ITS OUTPUT SIDE IS CLOSED ON MECHANISM (2026-08-31)
>
> **Brainstorm + user decisions:** [`brain-storm/2026-08-31-beyond-adoption.md`](brain-storm/2026-08-31-beyond-adoption.md)
> · **Idea 4:** [`research/idea4/findings.md`](research/idea4/findings.md)
> · **Idea 1:** [`research/idea1/findings.md`](research/idea1/findings.md)
> · **Idea 2:** [`research/idea2/findings.md`](research/idea2/findings.md) +
> [`hold-policy-nogo.md`](research/idea2/hold-policy-nogo.md)
>
> The approved architecture was **Graft**: production from an adopted route, our own
> opponent-aware liquidation layer on top. The input side was built and validated. The
> output side then closed, twice, for structural reasons rather than tuning ones.
>
> ### What works, and is new
>
> | piece | result | horizon |
> |---|---|---|
> | opponent melon bucket, from cumulative plantings | **99%** accurate | **day 8** |
> | opponent remaining supply, from their visible board | **+36..+67%** vs "assume average" | day 10-12 |
> | price path, vs a persistence baseline | positive in **44 of 48** cells; strawberry **78%** | day 10-12 |
>
> All of it is **deterministic** -- a board scan plus the engine's own tables and its own
> `market_price`, not a learned model, costing microseconds. Both farms are visible every
> turn, and PLANT tiles carry `crop`/`planted_day`/`yield_units`, PASTURE tiles carry
> `animal`/`placed_day`/`pending_care_bonus`.
>
> ### Why the output side is closed
>
> The smallest policy -- defer a strawberry sell when the forecast predicts a rise -- raises
> **our** bank $830 and **theirs** $534, for a margin of **-$284**. The forecast is right
> (93% directional at +3d); the trade is still wrong:
>
> > **In a shared market, improving your own realised price by withholding cannot produce
> > margin, because the price you improve is the one your opponent also receives.**
>
> The one variant that could have produced margin -- hold a good they are *not* producing --
> was measured before being built, and is self-defeating: against a mirror our supply share
> is **exactly 0.50** on every product; against v48 only **melon** separates (p50 0.75), and
> melon is falling **~28% over three days** in exactly those windows. **Supply share and
> price appreciation are anti-correlated, structurally: your share is high because you are
> the one glutting that good.**
>
> The remaining shape -- sell *ahead* of the flood -- stays blocked by P-2 (the shed is empty
> at every hour, so we cannot sell before we harvest). Unblocking it means touching
> production, which is outside the Graft's guard-layer contract and inside rule 10.
>
> ### A trap that will bite the next behaviour-wrapping override
>
> `get_last_callable` returns the last callable **by insertion order in the module
> namespace**, and rebinding an existing name does not move it. An override that defines any
> new name *before* redefining the entry point leaves the **original** as the last callable,
> so the harness silently runs the unwrapped agent. **`verify_entry_point` cannot detect
> this** -- it compares `__name__`, and a wrapper shares its base's name. Fix: bind a
> trailing alias (`_HOLD_ENTRY = ...`). `bench_hold.py` also now **preflights** the policy on
> a real observation so a raising guard cannot impersonate the baseline.
>
> ### NEXT -- a scope decision for the user, not a task
>
> **Idea 3 (throughput) is the only untested item left, and it is the one axis the current
> top three agree on** while their portfolios disagree completely (melon 11/13/18, carrot
> 0/7/18):
>
> | | top-3 | us |
> |---|---|---|
> | hires / season | 289-303 | 277 |
> | first land day | 5 | 6 |
> | tiles planted | 199 | 187 |
>
> But hires and land purchases are **market orders inside the recorded route**, so this is
> production, not guard layer. It sits outside the Graft contract that was approved and
> touches rule 10. **Whether to open it is a decision, and no work should start before it is
> taken.**

> ## W-5 DONE: frontier adopted WHOLE, gates passed, ordering confirmed (2026-08-31)
>
> **Package:** [`agent_frontier/`](../agent_frontier/README.md) -- pristine,
> `sha256 2436d0c27891d0da...`, 36,355 bytes. **Not submitted.**
>
> W-2 ranked `frontier_v156` as evelyn3976's two tables running inside **our** executor. The
> whole package carries layers ours does not (`_front_run`, `_repay`, `_town_demand_now`,
> `_v6_route_selector`, `_enforce_three_land_boundary`), so that was a different agent.
> Re-run as the real package, 12 seeds x 2 seats per duel:
>
> | | table swap | **whole package** |
> |---|---:|---:|
> | margin vs `v48` | +10,712 (24-0-0) | **+10,014 (23-1-0)** |
> | margin vs `agent_route` | +4,731 (21-3-0) | **+4,444 (22-2-0)** |
> | our bank vs `agent_route` | 72,892 | **103,530** |
> | opponent bank | 66,220 | **98,220** |
>
> **Margins agree; economies do not.** The table swap wins by suppressing the opponent, the
> whole package by out-earning while leaving them healthy. Rule 10 bit on absolute economics
> and, unusually, **not** on the ordering -- so **W-2's frontier > v48 > agent_route stands**,
> now confirmed on an independent implementation, and its caveat is discharged.
>
> **Gates:** compiles, stdlib-only, no excluded sources, entry point `agent`, own crash
> guard, `DONE` vs both opponents, and **mean 0.15 ms/turn, p99 0.31 ms** (~2 ms at the 8x
> derate against a 1 s budget).
>
> **Live record still cannot separate frontier from v48**: frontier's family is 54
> submissions all from 27-28 Aug (teams at board ranks 22/127/196/277), only one with enough
> episodes -- 71 eps, median 1,591, **last-5 1,712 and climbing**, i.e. unconverged. v48's
> family: 15 submissions at median 1,865 / max 2,372.
>
> ### RECOMMENDATION (user decision -- nothing submitted)
>
> **Put `agent_frontier` in the second slot, displacing `agent_route`; keep `v48`.** Rank
> becomes `max(v48, frontier)`; both beat `agent_route` on the corrected bench and v48's live
> family median already beats agent_route's, so the floor surrendered is the weakest of the
> three. Downside is bounded to convergence speed, not rank, and it converts a local-vs-live
> disagreement into the only evidence that can settle it.

> ## THE 2026-08-31 BENCH THESIS WAS AN ENGINE-VERSION ARTEFACT -- RETRACTED AND REPLACED
>
> **Analysis:** [`bench-invalidation-and-the-realization-gap-2026-08-31.md`](analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md)
> (sections 0 and 4-9 retracted in place; **1-3 stand**)
> · **Plan:** [`step11-contested-market.md`](plans/step11-contested-market.md)
> · **Instrument:** [`bench_opponent_panel.py`](research/bench_opponent_panel.py)
>
> Every local measurement taken on 2026-08-31 ran under a bare `python` resolving to
> kaggle-environments **1.32.4**, not the pinned live **1.32.7**. `bench_field.py` had always
> guarded this; the new code did not. `contested_market.py` now **raises at import** if
> `HINGE_GAIN` is absent, so it cannot recur.
>
> | | claimed (1.32.4) | actual (1.32.7) |
> |---|---|---|
> | our bank, local mirror | $105,824 | **$78,594** |
> | vs live $85,345 | overstates 24% | **understates 7.9%** |
> | strawberry / milk / melon floor, local | 120 / 6 / 1 | **11 / 1 / 1** (live 1 / 1 / 1) |
> | baseline price MAE | 84.1 | **26.2** |
> | `field_*` overstatement | 1.67x | **1.18-1.29x** |
>
> **"The local market cannot crash premium goods" is false on the correct engine.** Only
> **WOOL** is genuinely uncontested locally (81 against a live 1). The contested-market shim
> is **withdrawn** -- on 1.32.7 it makes the fit worse (curve MAE 6,551 -> 11,647).
>
> ### What replaces it: the defect is opponent STRENGTH, not market mechanics
>
> | opponent | our bank | **their bank** |
> |---|---:|---:|
> | mirror (`agent_route`) | 78,594 | 91,189 |
> | `agent_v48` | 91,434 | 86,912 |
> | `field_*` (five, recorded from live opponents) | 100-110k | **72-77k** |
> | **LIVE (n=60)** | **85,345** | **~91,800** |
>
> The `field_*` set banks ~20% below the live field and inflates our own bank 18-29%. **Live
> sits between the mirror and v48**, and the mixture weight is over-determined rather than
> fitted: **0.526** from the final bank, **0.524** from gross inflow -- two independent
> quantities agreeing to 0.002.
>
> ### W-1b: the equal-weight opponent panel, no free parameter
>
> | arm | d10 | d15 | d20 | d25 | final | opp | curve MAE |
> |---|---:|---:|---:|---:|---:|---:|---:|
> | mirror | 14,712 | 19,503 | 33,466 | 63,942 | 78,594 | 91,189 | 6,551 |
> | v48 | 15,174 | 21,872 | 50,460 | 74,676 | 91,434 | 94,901 | 3,255 |
> | **PANEL** | 15,126 | 19,734 | 43,770 | 71,533 | **83,996** | 94,901 | **2,204** |
> | LIVE | 15,809 | 24,052 | 47,336 | 70,431 | 85,345 | 91,800 | - |
>
> Final within **1.6%** of live, opponent bank within **3.4%** -- and the opponent bank is
> out of sample, since the mixture was set by our own bank and inflow. **Residual: day 15
> reads 18% low and both arms are low there**, so no mid-season claim should lean on it.
> **Caveat:** scoring `agent_v48` against this panel is partly self-play; drop that arm for
> that comparison.
>
> ### Unaffected, and still the strategic picture
>
> Sections 1-3 of the analysis contain no local run. Top-10 cut **~2,820**, #1 **3,023**, we
> are **rank 1,784 at 1,439**. v48's route family reads median **1,865 / max 2,372** against
> ours at 1,790 / 1,910 -- **a real upgrade that cannot reach top-10**. The top three run
> **three different portfolios** and are **no more reactive than we are** (median first
> divergence turn 136 in every band; all three open with a single fixed day). Our own SELL
> volume is constant across every regime (3,943 live / 3,971 mirror / 3,960 v48), so the
> opponent choice decides the answer.
>
> ### NEXT
>
> 1. **W-2 re-decide the portfolio** on the panel, not the `field_*` set. Rule 10 binds: the
>    answer names which whole package to source, never which cells to edit.
> 2. **W-4 re-score the v48 adoption** with the v48 arm dropped.
> 3. **The WOOL residual** is the one genuine market gap left (local 81 against a live 1) and
>    is worth one focused look before any wool-bearing package is judged.

> ## STEP 11 W-1 DONE: THE INSTRUMENT NOW REPRODUCES LIVE (2026-08-31)
>
> **Plan:** [`step11-contested-market.md`](plans/step11-contested-market.md)
> · **Code:** [`contested_market.py`](research/contested_market.py) ·
> [`score_contested.py`](research/score_contested.py)
> · **Basis:** [`bench-invalidation-and-the-realization-gap-2026-08-31.md`](analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md)
>
> Exogenous supply is injected into the shared market by wrapping `_town_consume`. The shim
> **never prices anything** (it calls the engine's own `_refresh_prices`) and **never
> touches either player's money, shed, tiles or actions** -- it is a market calibration, not
> an opponent, so paired comparisons stay paired.
>
> **Accepted calibration: STRAWBERRY 13 / WOOL 7.8 / MILK 10.4 / MELON 6.5 units per day,
> days 18-30.** Shipped build, 8 matched seeds:
>
> | | d10 | d15 | d20 | d25 | final | curve MAE |
> |---|---:|---:|---:|---:|---:|---:|
> | baseline | 16,014 | 24,985 | 48,037 | 84,750 | 107,198 | 7,602 |
> | **with shim** | 16,014 | 24,985 | **47,313** | **70,494** | 81,974 | **919** |
> | LIVE | 15,809 | 24,052 | 47,336 | 70,431 | 85,345 | - |
>
> | product | baseline | with shim | LIVE |
> |---|---|---|---|
> | strawberry | 120/201 | **9/53** | 1/52 |
> | wool | 10/230 | **1/77** | 1/82 |
> | milk | 6/75 | **1/1** | 1/1 |
> | melon | 1/198 | **1/28** | 1/28 |
>
> **Curve MAE $7,602 -> $919. Price MAE 84.1 -> 1.8.** Day 20 is off by **$23** and day 25
> by **$63** -- and the bank curve was **never fitted against**, so it is the out-of-sample
> check and the strongest evidence the shim models the right thing.
>
> **Both controls passed first time:** an empty schedule reproduces the unpatched engine
> byte-for-byte ($115,358 both ways); WHEAT/CARROT, never injected, show **zero** floor
> drift. Start day 18 was **not fitted** -- it is forced by the prior finding that live and
> local agree within $150 through day 20.
>
> ### Two shapes rejected, recorded so they are not re-tried
>
> * **A WOOL burst that stops early** -- what live's crash-to-$1-then-recover-to-$82 implies.
>   Fitted cleanly on 4 seeds (1/93), read **1/1 on 8 seeds**. Not noise: WOOL's only shop
>   sink is YARN_STORE, so its closing price is **bimodal in the shop draw**.
> * **The last $3,371 of final bank** (3.9% low). Likely structural -- the live median pools
>   60 episodes against a *mixed* field while the shim applies one contention level to every
>   seed. The residual leaves the instrument **slightly pessimistic**, the safe direction:
>   it cannot flatter a premium-heavy portfolio.
>
> ### NEXT -- W-2/W-3/W-4 are now unblocked
>
> 1. **W-2 re-decide the portfolio** in the correct regime. Rule 10 still binds: the answer
>    names which whole package to source, never which cells to edit.
> 2. **W-3 re-open P-2 and P-3.** Both were measured in the uncontested market, where the
>    price they tried to exploit does not move. Undetermined, not closed.
> 3. **W-4 re-score the v48 adoption.** Submitting it was right on live-family evidence; the
>    *margin* was decided on the broken bench and is not established.

> ## THE BENCH MEASURES A DIFFERENT GAME (2026-08-31)
>
> **Analysis:** [`bench-invalidation-and-the-realization-gap-2026-08-31.md`](analyzes/bench-invalidation-and-the-realization-gap-2026-08-31.md)
> · **Scripts:** moved to [`tools/corpus/`](../tools/README.md) on 2026-09-10 (was `research/field_scan_2026-08-31/`)
> · **Submitted 2026-08-29:** `agent_v48` (pristine). `agent_route` held in slot 2.
>
> ### The one number
>
> The shipped build sells **3,943 units live and 3,969 local** -- 0.7% apart, product by
> product -- and banks **$85,345 live against $105,824 local**. Nothing is lost in
> production, logistics or execution. **The entire $15.6k inflow gap is realized price.**
>
> | product | LIVE min | LOCAL min | LIVE end | LOCAL end |
> |---|---:|---:|---:|---:|
> | strawberry | **1** | **120** | 52 | 188 |
> | wool | **1** | **96** | 82 | 237 |
> | milk | **1** | 6 | 1 | 75 |
> | wheat | 25 | 25 | 42 | 48 |
> | carrot | 35 | 35 | 56 | 42 |
>
> WHEAT and CARROT -- the goods that cannot crash -- read **identically** in both regimes.
> That is the internal control: the instrument works, the **contention** is missing.
>
> ### No local opponent reproduces live, and our most "realistic" ones are the worst
>
> | opponent | our final | straw min | wool min | milk min |
> |---|---:|---:|---:|---:|
> | mirror (`agent_route`) | 105,824 | 120 | 178 | 6 |
> | `agent_v48` | 137,146 | 112 | 158 | 108 |
> | `field_*` (verbatim live replays) | **132k-145k** | 110-120 | 166 | 136-160 |
> | **LIVE** | **85,345** | **1** | **1** | **1** |
>
> Against the opponents built from real live replays we bank **1.67x** the live figure. A
> recorded stream replayed into a different world under-produces, so it under-floods the
> shared market. **The more faithful the opponent's provenance, the less faithful the
> market it creates.** This explains bench saturation, the need for a handicap curve, and
> 55784274's 16W-0L local / 1279.7 live.
>
> ### What this does and does not invalidate
>
> **Undetermined, not wrong** -- any conclusion whose sign depends on the realized price of
> STRAWBERRY / WOOL / MILK / MELON: the strawberry-portfolio work, P-2, P-3, W-3's melon
> analysis, melon-20 vs melon-12, and **the 864-episode v48 evaluation**.
> **Unaffected** -- WHEAT, CARROT, crew, plant/animal health, no-op rates: identical in
> both regimes.
>
> ### The field, measured (and what it says about adoption)
>
> Top-10 cut **~2,820**, #1 is **3,023**. We are **rank 1,784 at 1,439**. In a common
> recent window, v48's route family reads median **1,865 / max 2,372**; ours reads
> 1,790 / 1,910. **v48 is a real but bounded upgrade and cannot reach top-10.**
> "Be more reactive" is refuted: median first divergence is turn **136 in every rating
> band** (an engine information horizon), and the current top-3 all open with a **single
> fixed day**, exactly as we do -- while running **three different portfolios**
> (melon 11/13/18, carrot 0/7/18). There is no single top recipe to copy.
>
> ### NEXT -- in this order, and the first one gates the rest
>
> 1. **Build the contested-market bench.** Inject a calibrated exogenous supply schedule
>    into the shared market until local `price_min`/`price_end` reproduce the live
>    distribution. **Acceptance gate: reproduce our own live $85,345 from our own shipped
>    build.** An instrument that cannot reproduce a known answer cannot be trusted on an
>    unknown one. Touches no recorded route, so rule 10 does not apply.
> 2. **Re-decide the portfolio in the correct regime.** Premium acreage has only ever been
>    priced where premium cannot crash. Rule 10 still binds: the answer tells us which
>    package to source, not which cells to edit.
> 3. **Re-run the endgame levers (P-2, P-3).** Both were measured in the uncontested
>    market, so both are undetermined rather than closed.

> ## W-2b DONE: kaitofukami v48 adopted whole, and it BEATS everything we have (2026-08-29)
>
> **Analysis:** [`route-inventory-reopened-2026-08-29.md`](analyzes/route-inventory-reopened-2026-08-29.md) sections 9-10
> · **Package:** [`agent_v48/`](../agent_v48/README.md) -- pristine, `sha256 dadee25a9840...`
> matching the notebook's own assert. **Nothing submitted; `agent_route/main.py` unchanged.**
>
> Pre-bench gates all passed: self-contained (stdlib only), no excluded `_TRACE` source,
> entry point verified, `DONE` 6/6 smoke, and **mean 0.3 ms/turn / p99 0.9 ms** -- ~7 ms p99
> even at the assumed 8x Kaggle derate, against a 1 s `actTimeout`.
>
> ### 864 episodes, 3 candidates x 12 opponents x 12 seeds x 2 seats, integrity 288/288
>
> **melon-LIGHT bucket (the hole we lose live at 19.0%):**
>
> | candidate | win @h=0 | margin |
> |---|---:|---:|
> | shipped | 27.8% | -$2,060 |
> | frontier_v156 | 88.9% | +$6,803 |
> | **v48** | **100.0%** -- 24W-0L on all three opponents | **+$13,637** |
>
> **The heavy bucket splits, and the split matters:**
>
> | heavy sub-population @h=$20k | shipped | frontier | v48 |
> |---|---:|---:|---:|
> | **FIELD\*** -- 5 verbatim replays of REAL live opponents | 81.7% | 80.0% | **80.8%** |
> | **REF** -- 4 reference-dataset bots, never a live opponent | 56.2% | 51.1% | **41.7%** |
>
> v48 - shipped is **-0.9pp +/- 5.6 on FIELD\*** (a tie) and -14.5pp on REF: the whole heavy
> deficit sits in opponents we have never faced. **This is NOT used as the argument** --
> picking the flattering sub-population is how 55784274 shipped -- and it does not need to be:
>
> ### The gate clears on the conservative reading (all 9 heavy opponents)
>
> | field mix | h=$10k | h=$20k | h=$30k |
> |---|---|---|---|
> | current band, shipped -> **v48** | 79.5% -> **97.2%** | 60.4% -> **72.0%** | 35.9% -> **47.6%** |
> | top band, shipped -> **v48** | 53.1% -> **98.6%** | 43.8% -> **86.3%** | 31.8% -> **74.3%** |
>
> **v48 beats shipped at every handicap in both mixes (+11.6..+45.5pp).** Against frontier it
> leads in the light bucket and the top band, leads at h=$10k/$30k in the current band, and is
> level at the calibrated h=$20k. **Ordering: v48 >= frontier_v156 > shipped.**
> Health: `alost` **0-2** vs live-replay and light opponents (shipped 23-25); `plost` 103,
> between shipped's 68 and frontier's 116.
>
> ### RECOMMENDATION (awaiting user approval -- no submission will be made without it)
>
> **Submit v48; keep `agent_route` in the second active slot.** Not because shipped is strong
> -- it is the weakest of the three -- but for the *kind* of evidence it carries: everything we
> know about v48 and frontier is LOCAL, and this project has been burned exactly once by local
> evidence (55784274: 16W-0L locally, 1279.7 live). Shipped is the only build with a
> live-validated ~1700, and since rank is `max(slot1, slot2)` holding it costs only
> convergence speed. Sequence: v48 in, settle ~2 days; if it lands well, frontier next.
>
> **Remaining step:** add `agent_route`'s outer entry-point try/except (pure deployment guard,
> turns an uncaught exception into PASS instead of an episode-wide ERROR), then re-hash,
> re-verify and package. Not yet applied.

> ## THE LOSSES ARE NARROW, AND THE PRIORITY WAS INVERTED (2026-08-28)
>
> **Analysis:** [`loss-anatomy-2026-08-28.md`](analyzes/loss-anatomy-2026-08-28.md) --
> 268 non-mirror live episodes pooled across the four melon-20 submissions
> (`55680246`/`55727292`/`55750947`/`55803849`), 148W-117L-3T = 55.2%.
>
> ### The one number
>
> **Median loss: $3,756 against a ~$91,800 bank -- 4.1%.** 60% of our losses are inside
> $5,000, 83% inside $10,000. A flat +$2,000 in every game moves the pooled win rate
> **55.2% -> 70.1%**; +$5,000 -> 82.5%. We are not being out-played by a distance; we are
> losing photo finishes.
>
> ### The priority was pointed at the wrong bucket
>
> Split by opponent planting profile, and showing what the first $1,000 buys:
>
> | bucket | n | share | win now | +$1k | +$2k | +$5k |
> |---|---:|---:|---:|---:|---:|---:|
> | HEAVY (19,37,143) | 95 | 35.4% | 74.7% | **84.2%** | 90.5% | 96.8% |
> | MIRROR (our own profile) | 46 | 17.2% | 34.8% | **58.7%** | **73.9%** | 84.8% |
> | scattered | 69 | 25.7% | 72.5% | 73.9% | 75.4% | 82.6% |
> | LIGHT (12,42,125) | 58 | 21.6% | 19.0% | 20.7% | 27.6% | 56.9% |
>
> **Everything opened on 2026-08-27 aimed at melon-LIGHT -- the most expensive bucket to
> move.** MIRROR+HEAVY are 53% of games and pay +8..+39pp for the first $1,000. And 17% of
> our games are against *our own planting profile*, where we lose 2:1 on a **$991** mean
> gap with every physical column matching to within noise.
>
> ### Where the money changes hands: days 15-20
>
> Net cash gained per interval: MIRROR is flat everywhere (+/-$734); HEAVY is won in
> d5-d10 (+$9,379, the melon race); **LIGHT is lost entirely in d15-d20 (-$4,832)** and is
> even elsewhere. Across all 117 losses we lead at day 15 in **70%** of them and trail by
> day 20. Mechanism, exact from `CROPS`: melon `first_yield_day = 10` one-time, so a tile
> committed to melon on day 1 frees at ~day 12 and its strawberry income starts **day 22**;
> LIGHT's 8 extra strawberry tiles start at **day 11-15**. The "RPS cycle" is that one
> dated trade -- melon acreage buys d5-d10 melon-race revenue and sells d15-d20 strawberry
> revenue -- and we commit it on day 1, twelve days before the opponent is classifiable.
>
> ### Closed by measurement today (RNG-matched, 100% shop-draw integrity)
>
> * **W-3 "widen the HIGH selector" -- CLOSED, both directions.** The `dominated`
>   carve-out reaches **2 of 40 seeds (5%)**; 72% of seeds run LOW simply because
>   YARN_STORE is not one of the first two shop draws. Forcing HIGH in a no-YARN world:
>   **0W-4L, -$40,436, `plost` 4 -> 36, `alost` 0 -> 12** (HIGH is a sheep/wool build and
>   WOOL's only shop sink is YARN_STORE). Forcing LOW in a YARN world costs **$13,830** of
>   bank. The LOW/HIGH live gap (67.8% vs 51.7%) is a **world** effect, not a table effect.
> * **Preemption reach -- NO-GO, worth ~$0.** `_PREEMPT_MAX_CLONE_DISTANCE` 6 -> 30 ->
>   unbounded over 90 episodes: W-L identical at 16-14, margins inside +/-$37.
>
> ### Both blockers CLEARED the same day
>
> **1. The rule-6 halt was never a contradiction.** `agent_route/README.md`'s
> "16.7% -> 87.5%" compared `baseline` (rescue hires ON, preemption OFF) against
> `preempt_no_rescue` (**both** changed at once; `step4-beat-the-field.md` says so
> outright), and mean margin moved -$882 -> +$915. Preemption's own marginal value on
> today's build is **+$238 vs `clone` and -$43 vs `heavy_legacy_10c4s`** -- 24 paired
> episodes each, win rate identical in both cells, health identical, signs disagreeing at
> noise scale. **The rescue-hire removal carried that result; preemption did not.** And the
> live/local gap is exactly **$1,906 of mean margin** (local clone +$1,455 / 95.8%; live
> MIRROR -$991 / 34.8%) -- mirror margins cluster inside +/-$2,500, so a $1,900 shift moves
> most of the distribution across zero. The bench is playing an opponent ~$1,900 weaker
> than the live population, which is a calibration fact, not a defect.
>
> **2. The instrument now exists:** [`bench_mirror_handicap.py`](research/bench_mirror_handicap.py).
> It reports `win_rate(h) = share of episodes with margin > h` instead of one win rate. At
> `h=0` shipped and preempt-off read **95.8% vs 95.8%** -- the saturation that blocked this
> work. At **`h=$1,000`** the same $238 difference reads **66.7% vs 54.2%**, so the bench
> discriminates at the ~$250 scale. Calibrated against the live 34.8%: **h\* = $1,906 vs
> `clone`, $1,707 vs `heavy_legacy_10c4s`** -- two independent opponents inside $200 of each
> other, and of the margin gap above. **Screen every mirror-facing candidate at h ~ $1,800.**
>
> ### Also ruled out, before anyone builds a guard for it
>
> Shed empty at game end on 3/3 seeds, **$0** stranded inventory, **1-2 units** lost to shed
> overflow across a whole season (`probe_leakage.py`). Terminal liquidation is clean.
>
> ### FOLLOW-UP 2026-08-29: milk timing measured, and THE GUARD LAYER IS EXHAUSTED
>
> Milk pull-forward was the named next candidate. It **has no fuel**, and neither does any
> other guard-layer lever that could be enumerated. Full write-up:
> [`loss-anatomy-2026-08-28.md`](analyzes/loss-anatomy-2026-08-28.md) section 7.
>
> | lever | measured budget | verdict |
> |---|---|---|
> | premium sell pull-forward | shed holds **4-30 units at dawn** on MILK/STRAWBERRY/WOOL and daily sales track it -- the route sells everything on sight | **no fuel** |
> | idle unit -> WATER | watering adds **no** yield to one-time crops (engine); ongoing already 92.4% covered | **$0** |
> | idle unit -> CARE | 12 uncared animal-days at the last hour | **~$0** |
> | idle unit -> HARVEST | 291 turns, but premature harvest is a trap and the endgame shed sits at the 100 cap | rejected on mechanism |
> | idle unit -> COLLECT_FERTILIZER | 21 turns; fertilizer realises ~$3 late | rejected |
> | fertilizer x2 bonus capture | **244 of 264** strawberry production-days already fertilized AND watered; **zero** lost | **no fuel** |
> | silent no-ops (rule 3's metric) | **0.3%** -- 34 of 12,494 unit-actions, both seats | **no fuel** |
>
> **Within rule 10 there is no $1,000 left.** The route runs at 86.9% of its own schedule's
> engine-exact bound, 0.3% no-ops, 92.4% CARE, full fertilizer capture, zero stranded stock.
> The remaining gap is in the **schedule**, which is what rule 10 protects.
>
> ### Two corrections made today, both mine to make
>
> * **A CLAUDE.md claim was wrong against the engine and is now fixed in place.**
>   "One-time crops: cap on `yield_units` accumulated via watering" -- not so: `_new_plant`
>   sets `yield_units = 1` and `_daily_refresh_plants` returns at
>   `if not cd["ongoing"]: continue`, before any yield code. Watering wheat/carrot/melon
>   affects **survival only**. That error made an idle-hand watering guard look worth ~$17k.
> * **My own idle-budget probe read the wrong state.** `probe_idle_standing.py` reported
>   WATER 37 / CARE 21 / HARVEST 291 from `env.steps`; at **agent-call time** the tile under
>   an idle unit is watered-PLANT 484x, None 76, empty PASTURE 68, LOCKED 19, and unwatered
>   plants or uncared animals **zero**. Caught by `bench_field.warn_if_could_not_vary`
>   flagging the built candidate as byte-identical -- rule 6 working as designed.
>
> ### W-1 RAN: the inventory was NOT closed (9 -> 23 tables), but the gate still rejects
>
> **Analysis:** [`route-inventory-reopened-2026-08-29.md`](analyzes/route-inventory-reopened-2026-08-29.md)
>
> The 2026-08-27 "24 notebooks, 9 distinct tables, closed" verdict described **what had been
> downloaded**, not what exists. A refreshed competition listing (33 sources pulled) plus
> **four scanner defects fixed** took it to **85 tables found, 23 distinct**:
>
> | defect | what it hid |
> |---|---|
> | globbed `*.ipynb` only | script-type kernels -- 5 of 33 sources |
> | payload split into hundreds of short quoted chunks | **all four kaitofukami notebooks** (v48, 126 votes) |
> | an extra `(` between `b85decode(` and the literal | same family |
> | decoded blob is a JSON map of route name -> table | `_V48_ROUTES`, the routes themselves |
>
> **kaitofukami runs SIX routes behind a router** where we run two behind a day-7 latch --
> an architectural difference, profiled but not benched.
>
> ### The specified target exists, and is a clear NO-GO
>
> `boatlee_v14_mel24` (melon 24 / strawberry 42) -- the melon-flood-plus-strawberry-42
> package the loss anatomy said no table carried. 144 episodes, integrity 48/48:
> **0W-8L against BOTH melon-light opponents** (-$12,753 / -$12,638) and less than half the
> shipped heavy margin (+$12,893 vs +$29,420). Rule 9's shape again -- **a profile is not a
> package**, and matching the acreage does not inherit the result.
>
> ### `frontier_v156` -- the strongest candidate ever benched here, and still REJECTED
>
> evelyn3976's Frontier V156 pair (melon 11 / strawberry 41 / **carrot 20**). 216 episodes,
> integrity 108/108: **melon-LIGHT 83.3% vs shipped's 44.4% (+38.9pp)**, +$4.8k-$7.1k margin
> where shipped is negative, and zero heavy games lost in 72 episodes.
>
> `bench_field` **suppressed** the composition-weighted headline (no informative heavy
> opponent -- all six lose by $17k-$38k). So `bench_mirror_handicap.py` was extended to the
> heavy bucket with `--target-rate 0.747`: calibrated **h\* = $17,205-$32,188, median
> $18,300**. At that handicap:
>
> | field mix | h=$10k | **h=$20k** | h=$30k |
> |---|---|---|---|
> | current band (72% heavy) | frontier +4.9pp | **shipped -1.5pp** | shipped -4.7pp |
> | top band (37% heavy) | frontier +22.2pp | **frontier +19.1pp** | frontier +17.5pp |
>
> The two mixes **disagree in sign** at the calibrated handicap. The pre-committed kill
> condition ("must beat shipped at BOTH mixes") therefore **rejects it**. The heavy
> regression is monotonic in opponent strength (-5.6 / -13.9 / -18.1pp) and its mean margin
> slip is **-$3,531** -- just beyond the -$2,132..-$2,965 band that took 55784274 from 62.0%
> to 41.0% live.
>
> **What the reject says:** `frontier_v156` is a **top-band build** -- a wash in the band we
> are in, much better above ~1700. That is the same bind as melon-12, a different corner of
> the same RPS triangle. It does not escape the ceiling.
>
> ### W-2a REVERSED THE REJECT: frontier_v156 CLEARS the gate -- GO
>
> The -13.9pp heavy regression that drove the reject was measured on **6 seeds x 6
> opponents**. Re-measured at **12 seeds x 12 opponents = 576 episodes**, integrity 288/288:
>
> | heavy bucket, frontier - shipped @ h=$20k | gap | +/- sem |
> |---|---:|---:|
> | 6 seeds x 6 opponents *(the run that drove the reject)* | **-13.9pp** | 5.8 |
> | 12 seeds x the SAME 6 opponents | -6.9pp | 4.7 |
> | 12 seeds x 9 opponents | **-3.2pp** | 5.0 |
>
> It halves on more seeds and shrinks again on more opponents. **-3.2 +/- 5.0pp is not
> separable from zero**, 4 of 9 opponents favour frontier, and the heavy margin gap is
> -$1,087 on ~$27,600 (-3.9%). Meanwhile the light bucket got BIGGER:
>
> | bucket | shipped | frontier_v156 | delta |
> |---|---:|---:|---:|
> | LIGHT win rate (3 opponents, n=24 each) | 27.8% | **88.9%** | **+61.1pp** |
> | LIGHT mean margin | -$2,060 | **+$6,803** | **+$8,863** |
> | HEAVY win rate @ h=$20k (9 opponents) | 70.4% | 67.1% | -3.2pp |
>
> Calibrated h\* = $15,541-$24,184 (median ~$20,500), so h=$20k is the justified column.
> Composition-weighted, **frontier wins BOTH mixes at every handicap**: current band
> +13.7 / +11.9 / +4.1pp, top band +37.8 / +37.0 / +33.2pp. **The pre-committed gate is met.**
>
> ### What went wrong, so it is not repeated
>
> Not a bad inference from good data -- a confident inference from **six seeds**. The bench
> had already printed the warning (`composition-weighted headline: SUPPRESSED`) and I
> reconstructed one by hand instead of reading the suppression as "this run cannot answer the
> question yet". **A gate scored on a hand-assembled weighting needs its sample size checked
> before the verdict is written.**
>
> ### RECOMMENDATION: submit frontier_v156, keep shipped in the second slot
>
> `docs/spec.md` section 4 makes this close to free, which the earlier "protect and stop"
> mis-priced: **5 submissions/day**; **only the latest 2 are active -- in matchmaking AND
> final evaluation -- and the leaderboard displays the best-scoring one**; "financial risk:
> none". Holding both means our rank is `max(shipped, frontier)`: downside is bounded to
> rating noise and slower convergence, not to rank.
>
> That two-slot rule is also the correct form of "blend them". An in-agent step-0 mixture is a
> **linear** interpolation between two pure strategies and can never beat the better one; two
> active submissions are scored on the **max**. The nonlinearity is in the slot mechanic, not
> the agent. Hand-blending shipped with frontier is impossible anyway -- they diverge at
> **day 1** (melon 20 vs 11), so there is no shared prefix to put a selector inside.
>
> Live is also the only instrument that can rank the heavy bucket: every local heavy opponent
> loses 24W-0L at h=0.
>
> ### Still open
>
> * **W-2b: port kaitofukami v48's SIX-route package with its router**
>   (`v48.fast_route_router`, 5,490 bytes, reads `unlocked_shops`; YARN_STORE x7,
>   FARMERS_MARKET x5, PET_CAFE x2). Its routes diverge at steps 88 / 120 / 153 / 185 / 216 --
>   **five staged decisions** against our one at step 168. frontier_v156 is a 2-route build
>   from that family's profiles, i.e. what we benched is a fragment of a larger system.
> * The heavy regression is **not shown to be zero**, only not detectable at n=9.
> * The light opponents are family-provenance; what supports them is that they reproduce a
>   known live result (we lose that bucket live at 19.0%, locally at 27.8%).

> ## THREE IMPROVEMENT LINES OPENED AND ALL THREE MEASURED SHUT (2026-08-27)
>
> **Shipped:** `agent_route/main.py` runs the melon-20 pair (reverted 2026-08-26).
> Submission `55803849` -- 63.3% live win rate over 60 episodes, the best this project
> has recorded, rating ~1468 and still converging toward the ~1700 band.
> **Leaderboard reality:** top-10 is **2813.2**; our best-ever 1727.1 would rank
> **~1000 of 6575**. Nothing below changes that, and the gap is 1,100 points.
>
> | line | verdict | evidence |
> |---|---|---|
> | production (search a schedule) | shut | [`route-search-feasibility`](analyzes/route-search-feasibility-2026-08-27.md) |
> | executor (build a better one) | second-order | [`executor-gap`](analyzes/executor-gap-2026-08-27.md) |
> | acquisition (take a public route) | exhausted | same, sec 1 |
> | selection (match route to opponent) | shut | [`light-bucket-autopsy`](analyzes/light-bucket-autopsy-2026-08-27.md) |
>
> ### The one statement they collapse into
>
> In the bucket we lose most (melon-LIGHT, 38.5%), **our own bank is uncorrelated with
> the result** (r = -0.08) while the opponent's explains it (r = -0.46) -- and we bank
> MORE in the games we lose ($96,076 vs $92,628). We run a fixed recording, so our output
> is a constant and all the variance is theirs. **"melon-light" is largely a proxy for
> "stronger opponent"**, which is why no selector can monetise the RPS inversion: you
> cannot out-select an opponent who is simply better.
>
> ### What was measured today
>
> * **Route search (island GA, MIT, engine-verified 1.32.7 on 126/126 price points).**
>   Built a direct-`interpreter()` evaluator (7.4-8.5x, gated on bank-for-bank identity)
>   and switched fitness from bank-vs-idle to **margin**, since the rating pays for wins
>   and both players share one market. 58 generations, 24,228 games: closed $50k of a
>   $147k gap by generation 29, then nothing for 29 more. Confirm panel **-$111,319
>   (0W-16L)**.
> * **Executor efficiency, each against its own schedule's engine-exact bound:** adopted
>   route **86.9%** ($167,582), v1 routing 74.2% ($65,597), islandga reference 28.6%
>   ($56,546). Efficiency is real but does NOT rank the banks -- v1 banks little because
>   the portfolio it picks for itself tops out at $88,442 (no strawberry at all).
> * **Composition fails.** v1's router on the GA's schedule: predicted ~$147,000,
>   measured **$6,096** -- money $0 by day 8, zero standing crops. A blueprint is not a
>   list of targets; the compiler derives its financing with it, and the bridge kept the
>   targets and dropped the financing. **CLAUDE.md rule 10 now has three demonstrations:
>   cells inside a table, the handoff joint between two tables, and the
>   schedule/financing boundary.**
> * **Route inventory is closed.** 24 notebooks scanned, 32 tables, **9 distinct**:
>   mugundhjb's advertised "ten route variants" are byte-identical to ours. boatlee
>   V16-RC5's full agent loses 16W-0L; nekkon's heuristic loses 16W-0L (+$73k).
> * **Selection is closed.** boatlee/v21-r1's step-1 cash gate looked decisive at n=24
>   (90.5% vs a 72% base rate) and **did not survive n=65** (82.1% vs 76.8% base; the
>   gate=0 sign flipped from -$4,015 to +$12,840). Nine switch rules tested, **nine
>   negative**. Note also that v21-r1 publishes the architecture with its decision tables
>   **emptied** -- the same moat destbreso keeps.
>
> ### Corrections made to my own work today, before reporting
>
> * `route_allocation` charged every planting the whole remaining season (127 wheat
>   plantings as 1,543 tile-days against ~508), under-stating our efficiency 72.5% vs
>   86.9% -- and its comment named the bias backwards.
> * A "wheat is the swing" reading from group means was refuted by the per-episode data
>   (r = +0.36, inside the noise band) and withdrawn.
> * Three silent-failure bugs caught by gates rather than by noticing odd numbers: the
>   step counter comes from `len(env.steps)` not the interpreter (every episode banked
>   $0); `env.info["seed"]` drives weeds and shop unlocks (episodes ran in a different
>   world); an arity mismatch made the sparring opponent PASS for 720 turns while
>   appearing to play.
>
> ### NEXT -- a decision, not a task
>
> The question is no longer "how do we reach top-10". It is what to do with 33 days
> (deadline 2026-09-30) given that all three improvement lines are shut and the shipped
> build is near this architecture's practical ceiling. Options to weigh deliberately:
> protect the current submission and stop; attack variance rather than ceiling; or accept
> the ~1000 rank. **No work should start on any of these before that choice is made.**

> ## REVERTED to the melon-20 tables after the 55784274 post-mortem (2026-08-26)
>
> **Diagnosis:** [`rps-cycle-and-the-55784274-drop-2026-08-26.md`](analyzes/rps-cycle-and-the-55784274-drop-2026-08-26.md)
> · **Bench rebuild + revert evidence:** [`w1-field-bench-2026-08-26.md`](analyzes/w1-field-bench-2026-08-26.md)
> · **Plan:** [`step10-rps-response.md`](plans/step10-rps-response.md) (W-1 partial, W-2 done)
>
> `agent_route/main.py` now runs the pair that scored 1657-1727 across three submissions.
> Verified after the edit: 51/51 functions preserved, both tables hash-identical to the
> previously shipped ones, entry point `kaggriculture_e283_agent`, diff exactly 23
> insertions / 2 deletions. `env.run()` clean DONE vs pass/random/clone/recorded-field
> opponent ($193k/$160k/$105k/$130k at seed 3, plost=1). **Not yet committed or submitted.**
>
> ### Why: a real rock-paper-scissors cycle, measured on 269 live episodes
>
> Opponents split into melon-HEAVY (>=19 plantings, legacy builds) and melon-LIGHT (<=12,
> the current public build), and our win rate INVERTS with which tables we run:
>
> | our build | vs melon-light | vs melon-heavy |
> |---|---:|---:|
> | melon-20 (3 submissions) | 29.4% / 37.9% / 12.0% | **68.9% / 62.0% / 66.7%** |
> | melon-12 (55784274) | **50.0%** | **41.0%** |
>
> **72% of our current matchups are melon-heavy** - the half the upgrade loses to. The
> upgrade is not defective; it was shipped against the wrong half of the field.
>
> ### The measurement lesson, which is the durable part
>
> **Self-play against our own route family INVERTS the answer.** Grouping every
> melon-heavy margin by opponent provenance: our own family ranks the upgrade better
> **4/4**; nine external opponents rank the previous pair better **9/9**; live agrees with
> the external group. The upgrade shipped on 16W-0L self-play plus `clone` (both family)
> while four external reference agents in the SAME results table showed margin falling
> (-$2,132..-$2,965) and were dismissed. **The correct signal was already there, read from
> the wrong rows.**
>
> ### W-1: the bench was rebuilt, and the gate FAILED (worst deviation 59.0pp)
>
> Win rate saturates against EVERY opponent available to us - our legacy tables, the four
> reference agents, and even **verbatim replays of live opponents that beat us** all lose
> 8W-0L. A bare recorded stream cannot adapt to a different seed's town: an opponent that
> banked $91k-$126k live banks ~$63k replayed. **The melon-heavy bucket has no local
> win-rate proxy.** What survives is margin ordering against EXTERNAL opponents, which
> agrees with live. The bench now refuses to print a misleading number rather than
> producing one.
>
> Two defects in the bench itself were found and fixed: a margin-only parity gate passes
> an 8W-0L opponent at +$1,735 (low margin is not low variance), and a
> composition-weighted headline computed over a bucket that ranks nothing reproduces the
> exact error it was built to prevent.
>
> ### Rule 10 extends to the joint BETWEEN the two tables - first measured proof
>
> Half-reverting (old LOW + upgraded HIGH) measured **-$49,900 mean / -$137,639 worst**,
> the only non-saturated cell of the day. `_e279_selected_expert` returns `None` until
> step 168, so **days 0-6 always run LOW** and HIGH inherits that board. The pair shares a
> handoff joint, and it obeys rule 10 exactly like the cells inside one table.
>
> ### Closed by measurement
>
> - **Reactive melon acreage: impossible.** We commit melon on **day 1**; the opponent is
>   not classifiable above the 72% base rate until **day 12** (heavy builds replant 1.41x,
>   so concurrent tile count carries no signal). Reactivity must live on the liquidation
>   side.
> - **W-5's most hopeful branch: closed.** All 14 tables profiled - every one is a flat
>   melon 12 or 20 with **no replanting at all**, so the field's 1.41x turnover is not
>   reachable from this notebook. Worse for W-5: the five recorded live melon-heavy
>   opponents share ONE profile (melon 19 / strawberry 37 / wheat 143) that **none of our
>   tables carries** - the field's dominant build is outside this family.
> - **A rule-6 trap, now guarded:** seeds 7000/7001/7002 (i.e. `--seeds 3`) ALL latch the
>   LOW expert, so a five-candidate run carrying three different HIGH tables measured
>   nothing about HIGH. Seeds **7003, 11, 16** latch HIGH. `bench_field.py` now has
>   `--seed-list` and `warn_if_could_not_vary()`.
>
> ### NEXT
>
> 1. Commit + push + rebuild the submission bundle (revert is tested but uncommitted).
> 2. **W-3 is now the highest-ceiling item**: OLD HIGH is the best cell in the whole
>    matrix (71.4% overall, 75.0% vs melon-heavy) and fires in only ~29% of games.
>    Establish whether that is the TABLE or the YARN_STORE condition, then consider
>    widening the selector (a selector change is not a table edit).
> 3. The revert restores the ~1700 band AND its ceiling - LOW scores 17.8% against
>    melon-light, which is what caps melon-20. That cell is the real target.

> ## LIVE POST-MORTEM: 55784274 SCORED 1279.7 - A REAL RPS CYCLE, NOT A BUG (2026-08-26)
>
> **Analysis:** [`rps-cycle-and-the-55784274-drop-2026-08-26.md`](analyzes/rps-cycle-and-the-55784274-drop-2026-08-26.md)
> · **Plan:** [`step10-rps-response.md`](plans/step10-rps-response.md)
> · 269 live episodes across 4 submissions + a controlled same-pool A/B (n=94).
>
> **The field has a rock-paper-scissors cycle in melon acreage and we changed sides.**
> Opponents split into melon-HEAVY (>=19 plantings, legacy builds) and melon-LIGHT (<=12,
> the current public build). Our win rate INVERTS with which table generation we run:
>
> | our build | vs melon-light | vs melon-heavy |
> |---|---:|---:|
> | melon-20 (55680246 / 55727292 / 55750947) | 29.4% / 37.9% / 12.0% | **68.9% / 62.0% / 66.7%** |
> | **melon-12 (55784274, shipped now)** | **50.0%** | **41.0%** |
>
> **72% of our current matchups are melon-heavy** - the half the new tables lose to.
>
> **Mechanism (measured, not inferred):** melon's sink is ~70 units/season, so it is a
> race for a bounded prize. Running melon-20, an opponent's melon flood cost THEM $6,129
> and cost us NOTHING. Running melon-12 we absorb **2.01x the damage we inflict**
> (our bank -$18,628 vs their -$9,287). Melon's min price went $2 -> $34 (we stopped
> crashing it, which helps them - they still sell ~109 units); strawberry's went
> $46 -> $22 (we moved 8 tiles into a good the field already saturates).
>
> **This corrects `replay-analyze-55680246/findings.md` #5** ("melon units 81-120 are
> near-worthless"): that priced our own revenue only - the single-seat error the Duel
> Bench exists to fix. In a bounded race, a unit we sell is headroom the opponent cannot
> use.
>
> **NEITHER TABLE DOMINATES.** Re-weighted to a common field composition: at 72%
> melon-heavy OLD projects 53.8% / NEW 43.1%; at 37% heavy OLD 32.5% / NEW 46.6%. Which
> is better is decided entirely by the composition, and composition tracks our own rating
> (melon-light opponents bank $6-9k MORE - they are the top band).
>
> **Why every local benchmark said the opposite - the important part.** The upgrade
> shipped on 16W-0L self-play and 100% ladder win rate. That measurement was
> **structurally unable to see this**: (a) we beat the ladder by $18k-21k, so the
> -$2,132..-$2,965 margin regressions it DID record were dismissed as "margin buys
> nothing once the game is won" - but the live melon-heavy population sits at **+$594
> mean margin**, where that same -$2,500 flips ~a fifth of games; (b) beating our own
> predecessor is one cell of an RPS matrix, not the field. Ladder profiling confirms 5/6
> local opponents ARE melon-heavy - the opponent *type* was right, the *strength* was
> wrong.
>
> **Reactive melon acreage is CLOSED by measurement:** we commit melon on **day 1**; the
> opponent is not classifiable above the 72% base rate until **day 12** (heavy builds
> replant 1.41x, so concurrent tile count carries no signal). Any reactive lever must
> live on the *liquidation* side.
>
> **Arm split - the upgrade helped HIGH and hurt LOW:** OLD HIGH is the best cell in the
> matrix (71.4%, n=28; 75.0% vs melon-heavy) and HIGH fires only ~29% of games; NEW LOW
> vs melon-heavy (34.5%, n=29) is where 24 of our 30 losses live, and LOW runs ~71%.
> Projected at the live composition: OLD+OLD **56.3%** / OLD+NEW 51.8% / NEW+OLD 48.3% /
> **NEW+NEW 43.8% (shipped now)**.
>
> **NEXT (step 10, in order):** W-1 rebuild the ladder with parity opponents + live
> composition weighting (BLOCKS everything - shipping on the current bench repeats the
> error); then W-2 revert both tables (stabilisation only, restores the ~1700 band AND
> its ceiling); W-3 the HIGH-selector question (highest ceiling); W-5 profile the 8
> unprofiled tables for a melon-REPLANTING one (would carry melon-20 volume on melon-12
> land); W-4 reactive melon liquidation (cheap, likely dead - check first whether melon
> is still held at day 12).
>
> **NOT YET DECIDED: the revert is not applied.** `agent_route/main.py` still runs the
> melon-12 tables. W-1 gates it.

> ## ROUTE-TABLE UPGRADE SHIPPED - `agent_route/main.py` NOW RUNS THE CURRENT PUBLIC BUILD (2026-08-26)
>
> **Finding:** [`route-table-upgrade-2026-08-26.md`](analyzes/route-table-upgrade-2026-08-26.md)
> · **Provenance:** `agent_route/README.md` "Second source" · **Standing rule added:**
> `CLAUDE.md` rule 10 ("a recorded route is a jointly-derived package")
>
> **`agent_route/main.py` was edited today** (all prior work this session was harness
> variants only). Both `_E279_LOW_ACTIONS`/`_E279_HIGH_ACTIONS` swapped from the LEGACY
> build of our route family to the CURRENT public build of the same slots (melon 20->12,
> strawberry 34->42, wheat re-derived 522->487).
>
> **Selector shape re-checked before shipping, not assumed correct.** Measured all 5
> pairings the source family offers (120 episodes): the adopted pair
> (`10C4S_3Q`+`FIRST_YARN`) is the ONLY one that wins outright (12W-0L self-play,
> +$2,313) - `SECOND_YARN` wins less (+$1,709), HIGH-only swap LOSES (-$2,180),
> `6C8S_3Q` sheep-heavy LOSES badly (-$4,488). The existing two-table selector is
> confirmed correct, not redesigned.
>
> **192-episode wide confirmation**: 16W-0L in self-play against the previously-shipped
> build (+$2,868, their D -3,788 vs our D -920 - it costs them 4x what it costs us);
> margin UP against `clone` (coupling 0.91, behind 26 of our 36 live losses,
> +1,694->+3,254); 100% win rate in every arm before and after.
>
> **`plost` 31->90 was chased and is benign** - almost all STRAWBERRY, almost all days
> 25-29 (post-4th-lifetime-production, costs nothing). `alost` improves 8->6.
>
> **Applied via exact AST line-span identification, and a real mistake was caught before
> it shipped**: a first attempt using a text-comment anchor matched a REPEATED token in
> the file and silently deleted 6 functions (355 lines). Caught by a function-count diff
> against `git show HEAD` before any test ran; reverted with `git checkout --`; redone
> correctly. Post-fix: 50/50 functions preserved, entry point re-verified against the
> real `get_last_callable`, diff is exactly the 2 table literals + docs.
>
> **`tests/test_local.py`'s one failure is pre-existing and unrelated** - it tests the
> project's OWN agent (root `main.py`+`agent/`), not `agent_route/`; reproduced on a
> clean HEAD with this change stashed out. `agent_route/main.py` itself: clean `DONE`
> vs pass/random/clone, 108 KB (limit 100 MiB).
>
> **The durable lesson, now in `CLAUDE.md` rule 10**: a recorded route is a
> jointly-derived package. Eight prior workstreams (W-B.1 x2, v2 carrot x4, W-1b, step 7
> S-1/S-3) all failed by editing one term of it by hand. This upgrade worked because its
> authors re-derived every term together; we swapped the whole package, never a cell.
>
> **Next: `docs/plans/step9-market-duel.md`'s remaining open threads** (P-4/P-5/P-7/P-8,
> unscoped pending further coupling data) or a fresh benchmark pass now that the shipped
> baseline itself has moved.

> ## ROUTE-TABLE UPGRADE - FIRST POSITIVE RESULT IN EIGHT WORKSTREAMS (2026-08-26)
>
> **Finding:** [`route-table-upgrade-2026-08-26.md`](analyzes/route-table-upgrade-2026-08-26.md)
> · **Origin:** [`route-dna-2026-08-26.md`](analyzes/route-dna-2026-08-26.md)
> · **Variants:** `docs/research/rt_*.txt` · **Harness:** `bench_duel.py --rng-matched`
>
> We were shipping the LEGACY build of our own route family. Swapped both tables to the
> current public build (melon 20->12, strawberry 34->42, wheat re-derived 522->487).
>
> ### 192-episode confirmation (8 seeds x 2 seats x 6 opponents, shop integrity 100%)
>
> | matchup | baseline | rt_both_current | record |
> |---|---:|---:|---|
> | baseline vs baseline *(sanity)* | margin 0, 12 ties | - | clean |
> | **vs OUR SHIPPED BUILD** | - | **+$2,868** | **16W-0L** |
> | vs clone (coupling 0.91, hardest) | +1,694 | **+3,254** | 16W-0L |
> | vs closer_cleo / broker_bea / ledger_lena / slotter_silas | +19.8k-21.5k | +17.7k-19.2k | 16W-0L |
>
> **100% win rate in every arm, before and after.** Margin rises against `clone` - the
> opponent behind **26 of our 36 live losses** - and falls only against opponents we
> already beat by $18k-21k, where margin buys nothing. Decomposition vs our own build:
> our D -920, **their D -3,788** - it wins by costing them 4x what it costs us.
>
> **`plost` 31->90 was chased, not waved past: it is benign.** Traced every tile->WEED
> transition: almost all STRAWBERRY, almost all on days 25-29. Strawberry is capped at 4
> lifetime productions, so a spent tile weeding after day 25 costs nothing. The new route
> carries 8 more strawberry tiles, so a proportional rise is exactly what should happen.
> Not spread through the productive window => the guard-mismatch hypothesis is refuted.
> `alost` actually improves 8 -> 6.
>
> **Why this worked where six hand-surgery attempts failed:** W-B.1 tried to reach the
> same melon-12/strawberry-42 portfolio by editing 8 plantings and broke the feed chain
> (`alost` 8->78). The rebuilt route stays coherent because its authors **re-derived
> everything downstream**. A route is a jointly-derived package; all six NO-GOs were the
> same error - changing one term of a system whose other terms were solved with it.
>
> ### Remaining before a ship decision
> - [ ] Selector shape: expects exactly 2 tables; the family offers 3x 3Q + 2x 4Q, and
>       `rt_low_8c6s` (8W-4L self-play) shows the choice among them is not free.
> - [ ] Record provenance in `agent_route/README.md` (public notebook
>       `raykkretzschmar/kaggriculture-rank-your-agent`, same basis as the 3094 adoption).
> - [ ] `python tests/test_local.py` per development rule 1.
>
> `agent_route/main.py` still unchanged - everything measured as harness variants.

> ## ROUTE DNA - WE ARE SHIPPING THE *LEGACY* BUILD OF OUR OWN ROUTE FAMILY (2026-08-26)
>
> **Finding:** [`route-dna-2026-08-26.md`](analyzes/route-dna-2026-08-26.md) ·
> **Decision context:** [`architecture-decision-2026-08-26.md`](analyzes/architecture-decision-2026-08-26.md) ·
> **Script:** `docs/research/route_dna.py`
>
> Ran the check meant to KILL the route-portfolio plan (if every public route decodes to
> ours, the plan collapses). **It passed decisively and found something bigger.**
>
> `raykkretzschmar/kaggriculture-rank-your-agent` carries a payload whose decoded source
> has the **same header as our own agent** - same lineage - but ships **ten action tables
> where we ship two**:
>
> | table | COW | SHEEP | quads | MELON | STRAWBERRY |
> |---|---:|---:|---:|---:|---:|
> | `_ACTIONS_10C4S_3Q` (current) | 10 | 4 | 3 | **12** | **42** |
> | `_ACTIONS_8C6S_3Q` | 8 | 6 | 3 | **12** | **42** |
> | `_ACTIONS_6C8S_3Q` | 6 | 8 | 3 | **12** | **42** |
> | `_ACTIONS_6C12S_4Q_FIRST_YARN` | 6 | 12 | **4** | **12** | **42** |
> | `_LEGACY_ACTIONS_10C4S_3Q` | 10 | 4 | 3 | 20 | 34 |
> | **`OURS_LOW`** | 10 | 4 | 3 | **20** | **34** |
> | **`OURS_HIGH`** | 6 | 12 | **4** | **20** | **34** |
>
> **Our LOW route matches the LEGACY profile.** The current public version of the
> identical slot is **melon 12 / strawberry 42** - precisely the change W-C measured as
> the field's target (top-5: 12.6 melon), W-B.0 priced GO, and **W-B.1 then failed to
> hand-build across six consecutive NO-GOs.**
>
> **The rebuilt route stays coherent because it re-derived everything downstream** -
> wheat bought 522 -> 487, wheat planted 127 -> 125, carrot 6 -> 5. W-B.1 broke the feed
> chain (`alost` 8 -> 78) precisely because it changed tiles without re-deriving the
> logistics that depended on them. **The correctly-integrated version already exists.**
>
> **Second finding: our HIGH already runs 4 quadrants (100 tiles); our LOW runs 3 (75).**
> Confirmed by `BUY_LAND` counts. Every land-capacity measurement this project made -
> including "all top-5 run 3 quadrants, same as us" - was taken on LOW-branch seeds. The
> 5-11 free-tile ceiling that blocked the carrot work is a property of the LOW route, not
> of the agent.
>
> **Also caught a scanner bug via a deliberate sanity check:** the first pass failed to
> decode `salemali7_3094-score` - the notebook our own agent came from, which *must*
> contain a route. That exposed two-stage encoding (base64'd `main.py` containing b85
> tables). Without that check the mostly-empty first result would have looked like a
> finding.
>
> **Next: measure, do not assume.** Newer != stronger, and our guard layer
> (`_orphan_guard`, `_weed_repair_action`, rescue tables) indexes specific turns and hand
> slots. Test on `bench_duel` vs `clone` (coupling 0.91, hardest opponent) and vs
> self-play against the current build. `agent_route/main.py` unchanged.

> ## STEP 9 P-3 FLOOR GUARD — NO-GO. BOTH DIRECTIONS OF THE TIMING AXIS NOW CLOSED (2026-08-26)
>
> **Finding:** [`p3-floor-guard-2026-08-26.md`](analyzes/p3-floor-guard-2026-08-26.md) ·
> **Code:** `docs/research/p3_floor_guard.txt`
>
> The mirror of the dead P-2: stop selling into the $1 floor, hold, release on recovery.
> The price pattern behind it is real — wool $1 at day 16-18 → **$161** by day 29; melon
> $1 at 18-21 → $28 by 29.
>
> **96 episodes (4 variants × 3 opponents × 4 seeds × 2 seats), market-orders-only so
> RNG-safe:**
>
> | variant | vs clone | their Δ | alost |
> |---|---|---:|---:|
> | baseline | **7W-1L, +789** | — | 14 |
> | p3_floor_25 | **0W-8L, −10,200** | **+5,020** | 36 |
> | p3_floor_50 | **0W-8L, −13,797** | **+7,286** | 42 |
> | p3_floor_0 (control) | 7W-1L, +583 | −78 | 14 |
>
> **The control isolates the cause**: identical code path, threshold below the floor so it
> can never hold → reproduces baseline within noise. **The damage is the holding decision
> itself, not the machinery.** Withheld supply is headroom the opponent sells into —
> exactly as W-1's probe predicted.
>
> **Two self-corrections logged:** my "150–208 units/episode sold at ≤$5" estimate counted
> **order** quantities — `SELL` reads the shed only and the route routinely orders more
> than it holds, so many of those units never existed. And the first build read the raw
> shed and never released (fixed to `_projected_shed`; worth only $113 — not the binding
> problem).
>
> **Flagged, not attributed:** `alost` 14→36→42. The obvious cash-starvation hypothesis
> was tested and **refuted** (shed WHEAT identical day by day; cash gap peaks −$1,350 then
> closes to +$312). Mechanism unknown.
>
> ### The full structural picture — four axes, all closed
> | axis | status |
> |---|---|
> | Volume | saturated (step 7 $0; W-1 probe +1 order) |
> | Crew / position | saturated (W-B.1; v2 carrot ×4) |
> | Timing — sell earlier | impossible: we never hold stock (W-3) |
> | Timing — sell later | negative: holding gifts the opponent (P-3) |
>
> **The guard layer of this recorded route has no remaining degree of freedom we have
> found.** `agent_route/main.py` unchanged throughout.

> ## STEP 9 W-3 / P-2 — THE DUEL INEQUALITY CAN'T FIRE: WE NEVER HOLD STOCK (2026-08-26)
>
> **Finding:** [`w3-p2-timing-lever-2026-08-26.md`](analyzes/w3-p2-timing-lever-2026-08-26.md)
> · **Code:** `docs/research/p2_duel.txt`
>
> Built P-2 as specified — gate generalised to `S_opp_pending > S_us_remaining`, kept as
> an **OR** with the clone gate (never replacing it, per W-1b), opponent supply inferred
> from their fully-visible tiles, plus the mandatory self-reading control.
>
> **It fires once per 720 turns.** Market orders differ on exactly 2 turns vs baseline;
> byte-identical vs clone. The trace offers **65 opportunities** in the window; it takes 1.
>
> **Cause, measured directly: the shed holds ZERO STRAWBERRY/MELON/MILK/WOOL at every
> hour of every day, all season.** The route harvests into hand inventory and sells the
> same turn — nothing is ever held. **You cannot sell earlier than you harvest.**
>
> ### The third saturation — the structural picture is now consistent
>
> | axis | already spent | measured in |
> |---|---|---|
> | **Volume** | route liquidates everything it produces | step 7 ($0); W-1 probe (+1 order) |
> | **Crew / position** | hands and positions load-bearing | W-B.1; v2 carrot revs 1–4 |
> | **Timing** | premium stock never held ⇒ sells can't be re-ordered | **W-3** |
>
> Not a run of bad luck — a property of a route recorded from an agent tuned to leave
> nothing idle.
>
> **⚠ Discrepancy flagged:** `_PREEMPT_ENABLED` is already `True` and fires ~1×/episode,
> which can't be reconciled with the quoted "clone win rate 16.7% → 87.5%". That figure
> likely belongs to the *combination* with rescue removal — **it should not be leaned on
> until re-derived.**
>
> **What survives:** the mirror move — deliberately **hold** stock and release it into
> the opponent's selling window. W-1 proved the market responds enormously to withholding
> (+$60–74k to opponents); that probe was deliberately extreme; and an empty shed means
> ~100 free slots for a selective, short, sized withhold. **Unlike P-2 it is blocked by
> none of the three saturations** — holding needs no crew, no tile, no order slot.
>
> `agent_route/main.py` unchanged.

> ## STEP 9 W-1b — DELAYING THE EXPERT LATCH: NO-GO, AND A NULL TEST (2026-08-26)
>
> **Finding:** [`w1b-p1-expert-latch-2026-08-26.md`](analyzes/w1b-p1-expert-latch-2026-08-26.md)
>
> **Recon first:** the two action tables are byte-identical for exactly steps 0-167 and
> first diverge at 168 — **the shipped latch already sits at the last free moment.** Both
> buy an identical herd through 168; first divergent herd purchase is at 216. Underneath,
> the branches are a herd decision: LOW = cow/milk (10 COW, 279 MILK), HIGH = sheep/wool
> (12 SHEEP, **271 WOOL**).
>
> **Result (vs `clone`, 6 seeds × 2 seats, RNG-matched, integrity 12/12): monotonically
> worse.** margin Δ −996 (latch 216) / −2,953 (264) / **−6,512** (312); win rate
> 100% → 83.3% in all three.
>
> **But the decision flipped in 0/6 seeds — so this was a NULL TEST of the reactive
> claim, not a refutation of it.** Isolated by seed type: LOW game = **exactly $0**
> (literal no-op), HIGH game = **−$39,133**. 100% of the loss is postponement running
> LOW's actions then jumping into HIGH's table mid-stream.
>
> **§5's kill condition does NOT fire** — the extra information was never
> decision-relevant, so "same rule, more information" was never exercised. Logged as a
> flaw in my own experiment design, not as a refutation of the plan.
>
> **⚠ Durable constraint for every future policy:** *revision must not swap plans.*
> Table-switching mid-game costs ~$39k because the new table assumes a history that
> didn't happen. **A reactive layer must ADD behaviour on top of the running plan, never
> substitute a different one.** Rules out a whole class of designs cheaply.
>
> **Prerequisite for any P-1 successor:** the post-mortem's "59% of LOW games unlock yarn
> after day 7" is a LIVE statistic and **0 of 6 local seeds reproduced it** — enumerate
> seeds by late-yarn appearance first, or the successor is again measured where it cannot
> fire. `agent_route/main.py` unchanged.

> ## STEP 9 W-1 DONE — DUEL BENCH BUILT, COUPLING MEASURED, PREMISE CONFIRMED (2026-08-26)
>
> **Finding:** [`w1-duel-bench-coupling-2026-08-26.md`](analyzes/w1-duel-bench-coupling-2026-08-26.md) ·
> **Harness:** `docs/research/bench_duel.py` · **Probe:** `docs/research/coupling_probe.txt`
>
> Built the bench: our Δ / their Δ split, per-product revenue for both seats, self-play
> (`variant:<name>` as opponent), coupling mode, RNG integrity check.
>
> **The first probe ("sell more") measured inert — 1 extra order, ~30 extra units per
> episode.** The route already liquidates everything it produces. Independent
> confirmation of step 7's S-1/S-3 $0 result, reached from a different direction.
> **The volume axis is saturated; only TIMING is left.**
>
> **Redesigned as a withholding probe — coupling is enormous:**
>
> | opponent | their Δ when we stop selling | coupling |
> |---|---:|---:|
> | closer_cleo | **+$73,636** | 0.97 |
> | **clone** | **+$60,357** | **0.91** |
> | ledger_lena / broker_bea / slotter_silas | +$67k–69k | 0.81–0.82 |
> | **rancher_rita** | +$16,514 | **0.16** |
>
> **Five of six opponents roughly DOUBLE their bank when we stop selling.** §5's first
> falsification test passed — clone is 0.91, not zero.
>
> **The real finding:** *we* are the main price-destroyer in these markets, for both
> sides. Our ~113 wool units push wool ~$740 below equilibrium — past the floor. So the
> duel isn't "can we hurt them" (we already do, massively, while hurting ourselves) —
> it's **whether we can take the high prices and leave them the crash.** P-2 must be
> applied to *ordering*, not *volume*.
>
> **⚠ Retro-finding:** `rancher_rita` (coupling 0.16) is the opponent used for **every**
> W-B.1 smoke test, **every** v2 carrot iteration, and as `bench_rng_matched.py`'s
> default. Those production results stand, but **no market-side upside could ever have
> been visible in them.** `clone` is now primary — most coupled *and* hardest by far
> (baseline 7W-1L, margin **+$789**, vs 8W-0L / +$26k–$105k elsewhere).
>
> **Next: W-1b / P-1** — un-latch the day-7 expert decision (made on 25% of the shop
> information, never revisited). `agent_route/main.py` unchanged.

> ## STEP 9 PLANNED — THE MARKET DUEL: STOP OPTIMISING OUR FARM, START OPTIMISING THE GAP (2026-08-26)
>
> **Plan:** [`docs/plans/step9-market-duel.md`](plans/step9-market-duel.md) — planning
> only, no code written. Supersedes step 8's production-side thrust as the primary line.
>
> **The user's reframe, and our own data backs it harder than expected.** Decomposed
> yesterday's measurements into *our* Δ vs *their* Δ — a split never previously surfaced:
>
> | opponent | change | our Δ | **their Δ** |
> |---|---|---:|---:|
> | `rancher_rita` | melon 20→12 | −$8,751 | **+$2** |
> | `rancher_rita` | + reactive carrot | −$12,006 | +$402 |
> | `clone` | melon 20→12 | **−$199** | **+$629** |
>
> **Two indictments of how we've been working:** (1) against `rancher_rita` the coupling
> is *zero* — and that's the opponent most of steps 7–8 were measured against, so those
> experiments could only ever measure self-harm; (2) against `clone` the margin swing is
> **76% their gain, not our loss.** The lever with the most authority over the scoreboard
> is the one we never pulled.
>
> **And the largest effect this project ever measured is already a market attack:**
> `_preempt_shift` (sell before the mirror opponent does) = **clone win rate 16.7% →
> 87.5%**. Nothing on the production side came within an order of magnitude.
>
> **This lane is also the cheap lane:** market orders are RNG-safe (the confound that
> invalidated all of W-B.1 *cannot* occur), consume no crew/positions (the wall that
> killed six consecutive production attempts), and the 10-order queue is mostly idle.
>
> **Revised same day after user correction:** the brief is a **reactive structure**, not
> one universal rule — specialised, opponent-keyed strategies are first-class, and
> whether general or specialised policies win is left as an open empirical question.
>
> **The structural gap, with a number:** our agent makes exactly one strategic decision
> all game (the LOW/HIGH latch at day 7) — on **2 of 8 shop unlocks = 25% of the
> information**, with **6 unlocks happening after it** and **0 chances to revisit**.
> We don't have wrong policies; we have no structure that can change its mind.
>
> **Four components:** shared situation model (incl. per-product `S_us`/`S_opp` inferred
> from the fully-visible opponent tiles) → opponent classifier (the hook specialised
> strategies plug into) → policy library (general *and* specialised, mixed on purpose) →
> **arbiter** for the two scarce resources (10 market slots, idle hand-turns). The
> arbiter isn't bureaucracy: invisible contention is exactly why step 7's S-1/S-3
> measured $0 and why v2's carrot lost money.
>
> **Policy library (§1.3)** seeds 8 candidates, each from something already measured:
> P-1 un-latch the expert · P-2 marginal dump/hold · P-3 endgame race · P-4 town-demand
> tracking · P-5 melon race vs clone · P-6 wheat corner · P-7 opponent shed inference ·
> P-8 herd-signature counter.
>
> **First build is W-1b / P-1** — un-latch the expert decision. Not a market policy: the
> cleanest test of the framework's one non-negotiable claim (continuous re-evaluation
> beats latching) against the largest documented gap, touching no tiles and no market
> orders. **Its kill condition is the plan's own:** if even "decide the same thing, just
> later, on more information" can't beat day-7 latching, the reactive thesis is wrong.
>
> **§5 states four things that would make the plan wrong**, all cheap and all checked
> before anything ships. `agent_route/main.py` unchanged.

> ## V2 FIRST BUILD — REACTIVE CARROT MECHANISM WORKS, STILL NET NEGATIVE (2026-08-25)
>
> **Finding:** [`v2-carrot-reactive-first-build-2026-08-25.md`](analyzes/v2-carrot-reactive-first-build-2026-08-25.md) ·
> **Code:** `docs/research/v2_carrot_reactive.txt` (built on `wB1_melon_delete_only`)
>
> Built the reactive carrot layer: live `PET_CAFE` count gate (the reverse-engineered
> trigger), idle-actor seizure mirroring the shipped `_v17_feed_guard` pattern, wired
> into the inert `_w1_static_rescue` hook (nothing existing displaced). **Verified**
> `get_last_callable`-safe against the real loader after every edit. **Mechanism
> confirmed working**: 35 `PLANT CARROT` submissions/episode, up to 6/8 tracked tiles
> concurrently occupied, multiple harvest cycles per position.
>
> **Four measured iterations on `bench_rng_matched.py` (12/12 shop-draw integrity every
> time), all still negative:**
>
> | iteration | Δ vs melon-delete-only base (−$8,753) | alost |
> |---|---:|---:|
> | rev 1 (no idle-check during growth) | −$13,504 | 22 |
> | rev 2 (+ PASS-check every override) | −$12,689 | 22 |
> | rev 3 (+ evening cutoff, distance cap) | −$12,408 | 18 |
> | rev 4 (+ feed-risk snapshot gate) | −$12,138 | 18 |
>
> **Root cause isolated, not a repeat of W-B.1's direct severance**: every override
> confirmed to only fire when `orders[actor]==PASS` (never steals a scheduled action)
> — yet a hand walked toward a distant carrot tile becomes *unreachable* to
> `_v17_feed_guard`'s own nearest-idle-hand search during the evening feed window, even
> though nothing was technically taken from it. **A third, now dynamically-confirmed,
> instance of the same underlying fact**: the route's slack is committed to specific
> *positions*, not just specific actions.
>
> **Not a dead end** — two untried, well-targeted fixes remain (restrict eligible
> actors to ones already carrying zero WHEAT; or make the mechanism release/abandon a
> claim the instant any animal anywhere goes to `consecutive_unfed>=1`, not just gate
> new claims). Stopped after 4 iterations to check in rather than iterate unboundedly.
> Also **not yet measured against `clone`** (rule 7's second configuration) — these
> numbers are diagnostic, not yet ship-comparable.
>
> `agent_route/main.py` unchanged. **Open: continue fixing the hand-selection problem,
> or pause this thread.**

> ## V2 REVERSE-ENGINEERING — CARROT TRIGGER DECODED + A MEASUREMENT BUG THAT INVALIDATED OUR BENCHMARKS (2026-08-25)
>
> **Findings:** [`v2-reverse-engineered-carrot-trigger-2026-08-25.md`](analyzes/v2-reverse-engineered-carrot-trigger-2026-08-25.md) ·
> [`shop-draw-rng-confound-2026-08-25.md`](analyzes/shop-draw-rng-confound-2026-08-25.md)
> · **Harness:** `docs/research/bench_rng_matched.py` · **Data:** `docs/research/v2_carrot_trigger.csv`
>
> ### 1. The field's carrot rule is solved — it's `PET_CAFE` instance count
> `PET_CAFE` is the engine's only shop demanding exactly `["CARROT"]`; shops draw **with
> replacement** so a game ends with 0/1/2/3+ of them. Across the 3 bimodal top teams (n=43):
>
> | `PET_CAFE` count | plants carrot | mean tiles |
> |---:|---|---:|
> | 0 | **0/19 — never** | 0.0 |
> | 1 | 7/13 (54%) | 9.4 |
> | 2 | **9/9 — always** | 21.1 |
> | 3 | **2/2 — always** | 24.0 |
>
> **A monotonic quantity rule at ~10 tiles per instance** — matching the engine's demand
> math (single-product shop = 2 demand/interval vs 1). `FARMERS_MARKET` is *anti*-correlated;
> the initial "any carrot sink" hypothesis was wrong and the data corrected it. **Validated
> as knowable at decision time** (82% reliable by day 6, 97% by day 18 — checked explicitly,
> since a season-final count would have been unimplementable hindsight).
> **We are blind to it**: our carrot stays 2.7–3.0 tiles whether `PET_CAFE` count is 0 or 4.
> 55% of our live games had ≥1.
>
> ### 2. ⚠ A real measurement bug — our tile-level benchmarks were confounded
> `_spawn_weeds` draws `rng.random()` **only for empty tiles**, from the same stream
> `_end_of_day` then uses for the shop unlock. **Any occupancy change re-rolls the whole
> town.** Measured: identical 254 strawberry units, **−$95,593** apart, purely because one
> arm drew 3× `ICE_CREAM_SHOP` and the other drew none. §2.2's expert-branch check could
> never catch this (branch stays LOW either way). Fixed by patching the *instrument* —
> constant draw count — with a mandatory `shops identical N/N` integrity line.
> **Effect: sd collapsed from >$20k to $869.** W-A and step-7 results are unaffected
> (market-orders-only ⇒ already RNG-safe); W-B.1's money figures are superseded.
>
> ### 3. The corrected picture — the melon land is nearly free
> | cost of freeing the 8 melon tiles | vs `rancher_rita` (no melon) | **vs `clone` (sells melon like us)** |
> |---|---:|---:|
> | delta | −$8,753 | **−$827** |
>
> 10.6× apart, because melon's `sq`/3.60 curve collapses when a second seller dumps into it.
> **The live field is the clone case.** So W-B.1 failed on what we put *on* the land
> (strawberry → feed-chain starvation, `alost` 8→78), never on the cost of taking melon *off*.
> **Bar to clear: ~$103/tile-episode. Carrot prices at ~9× that.**
>
> **Next:** build the v2 reactive layer that can schedule carrot's 3-day cycle on those
> freed tiles — the one capability a recorded route structurally lacks (carrot's
> `max_lifespan_step` is 4 days, so it can never inherit melon's day-17 harvest slot).
> `agent_route/main.py` still unchanged.

> ## STEP 8 — W-B.1 NO-GO (both variants): FEED-CHAIN COUPLING CONFIRMED (2026-08-25)
>
> **Full plan:** [`docs/plans/step8-close-the-field-gap.md`](plans/step8-close-the-field-gap.md) ·
> **Finding:** [`docs/analyzes/wB1-field-plan-surgery-attempts-2026-08-25.md`](analyzes/wB1-field-plan-surgery-attempts-2026-08-25.md)
>
> Built and smoke-tested the melon-to-strawberry field-plan trace surgery (8 late-melon
> tiles converted, 21 orphaned wheat-replant cells retargeted to WATER). Reconnaissance
> ran the real shipped agent, extracted exact table-index/actor-slot edit points,
> verified byte-identical across two seeds before trusting them.
>
> **Result: NO-GO, mean -$17,822/episode, animals_lost_unfed 0->7.** Discovered mid-build
> that CARROT's max-lifespan clock (day+4) is far too tight to reuse melon's own day-17
> harvest timing (would decay to WEED ~6 days early) — built a different, lower-risk
> fallback instead (melon left untouched, the 21 wheat-replant cells retargeted to
> CARROT rather than WHEAT). **Also NO-GO: -$25,877/episode, alost 0->12 — worse.**
>
> **Root cause confirmed, not guessed.** Ruled out wheat-shed shortage directly (a
> +125-unit topup on existing orders had zero effect). Traced one affected hand's
> baseline route: it plants that exact tile, then a few turns later picks up shed wheat
> and feeds animals with it — **the shed's own wheat buffer already runs at ~zero
> margin in the unmodified baseline.** Removing these tiles' contribution (regardless of
> destination crop) tips it negative around day 21-23, starving multiple animals at once.
>
> **Not a refutation of W-B.0** — wheat has a second value channel (feed utility) a
> sale-revenue-only tile comparison can't see (rule 9's shape, 5th instance). Closes the
> "just swap the trace cells" execution approach, not the underlying economics. Real
> follow-ups exist (reroute the harvest->feed chain; pick non-load-bearing tiles; a
> correctly sized/timed feed adjustment) but are bigger builds than scoped here.
>
> **Third independent data point for the architecture question (step8 §5)**: static
> trace edits keep hitting invisible load-bearing dependencies a live/reactive planner
> wouldn't have. `agent_route/main.py` unchanged throughout — everything built/tested as
> benchmark variants. **Open: how to proceed on W-B — deeper fix, different tiles, or
> park it and focus on §5's architecture question / W-D.**

> ## STEP 8 — W-F DONE: THE FIELD (MOSTLY) DOESN'T RUN A STATIC ROUTE AT ALL (2026-08-25)
>
> **Full plan:** [`docs/plans/step8-close-the-field-gap.md`](plans/step8-close-the-field-gap.md) ·
> **Finding:** [`docs/analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md`](analyzes/route-fragmentation-and-liquidation-timing-2026-08-25.md)
>
> **Follow-up to W-E: does the field's adaptivity go beyond carrot tile counts — herd
> size, animal-buy timing, sell/liquidation timing, and (the big one) does anyone use a
> finer-grained seed-based strategy switch than our own binary day-7 latch?** Hashed the
> whole action stream at fixed turn prefixes (not just tile counts) and counted distinct
> "families" within each team's own games at day 7 — our own architecture's exact latch
> point:
>
> | team | distinct families @ day 7 | top-2 concentration |
> |---|---:|---:|
> | **us** | 6 / 86 | **95.3%** |
> | #3 junseok lee (2,966.3) | 3 / 15 | **93.3%** |
> | #1 Ryo Hasegawa (3,089.3) | 8 / 15 | 53.3% |
> | #5 Arman Tuganbaev (2,911.8) | 9 / 13 | 46.2% |
> | #2 Crop Dusta (3,031.1) | 14 / 15 | **20.0%** |
> | #4 Subramanya N (2,965.2) | 13 / 13 | **15.4%** |
>
> **Only junseok lee matches our own architecture. Crop Dusta and Subramanya N are
> already almost fully unique per episode by day 7** — not a bigger branch menu,
> continuous within-game reactivity. Confirmed two more independent ways: our own
> `BUY_ANIMAL` order count takes **exactly two values** across all 86 games (clean
> 2-branch signature); Crop Dusta/Subramanya span 6-11 distinct values with no
> clustering. Our own liquidation-timing dispersion is sd≤0.03 on every product;
> Crop Dusta/Subramanya run sd 0.08-0.12 on the same products — widest of the six.
>
> **Corrected the plan's own §1 objective in the process**: "clade ceiling ~2,600"
> describes our specific borrowed route's clone family, not the static-route
> architecture in general — junseok lee proves a well-built static route reaches
> **rank #3, 2,966.3**. Realistic static-route target is now that tier, not ~2,600;
> past it (to #1/#2) increasingly looks like it needs live reactivity, i.e. this
> project's shelved v2 rollout planner.
>
> **No change to the immediate next step**: W-B.1 (melon→strawberry static trace edit)
> is unaffected by this finding and remains next. `agent_route/main.py` still unchanged.

> ## STEP 8 — W-E DONE: CARROT DROPPED, W-B.1 = MELON→STRAWBERRY ONLY (2026-08-25)
>
> **Full plan:** [`docs/plans/step8-close-the-field-gap.md`](plans/step8-close-the-field-gap.md) ·
> **Finding:** [`docs/analyzes/static-vs-adaptive-field-allocation-2026-08-25.md`](analyzes/static-vs-adaptive-field-allocation-2026-08-25.md)
>
> **User asked a question the plan had never checked: are the top-5's tile-count
> "targets" actually static, or does each team pick them per-game (opponent/seed/market
> dependent) — in which case hardcoding a mean into our own fixed route captures the
> wrong thing?** Checked directly (`docs/research/wE_static_vs_adaptive_check.py`),
> per-episode dispersion against our own known-static agent as the baseline (cv
> 0.02-0.03, flat by opponent):
>
> | product | top-5 cv range | verdict |
> |---|---|---|
> | MELON | 0.00-0.26 (4/5 teams ≤0.11) | close to static — survives |
> | STRAWBERRY | 0.10-0.32 | close to static — survives |
> | CARROT | **0.81-1.49** | **not static — dropped** |
>
> **Carrot is bimodal, not noisy: one team's carrot peak vs the SAME opponent was
> `[0, 0, 18, 43, 25, 26]`** — an on/off decision, not a quantity. Averaging it into
> "12.1" describes neither real mode. A static hardcode can't reproduce a reactive
> policy, so **carrot is dropped as a W-B.1 target** (still a real prize, but needs a
> live daily trigger — future workstream, not this one). Melon and strawberry pass the
> same check and are unaffected.
>
> **Bonus finding for the §5 architecture question:** #3 junseok lee (2,966.3) runs a
> fully static route (cv 0.00 on melon+carrot, same architectural class as us) —
> confirms a route CAN reach top-5. The other four's carrot adaptivity confirms the
> field's very top also leans on live decisions we structurally can't make. Both cut
> the same way: execution fixes close most of the gap; the rest needs adaptivity.
>
> **W-B.1 next: convert 8 melon tiles → strawberry (carrot dropped), retarget the 8
> orphaned `PLANT WHEAT` actions, test 12 seeds × 2 seats × 6 opponents + expert-branch
> check per seed.** `agent_route/main.py` still unchanged.

> ## STEP 8 — W-B.0 DONE: **GO FOR FIELD-PLAN SURGERY** (2026-08-25)
>
> **Full plan:** [`docs/plans/step8-close-the-field-gap.md`](plans/step8-close-the-field-gap.md)
>
> W-A closed (premise refuted by true top-5 data + own smoke test). W-C done (melon
> confirmed on true top-5, carrot surfaced as a new lead, tomato refuted).
>
> **W-B.0 (the mandatory land-use economics gate) is done and reverses on
> re-derivation.** First pass (season-average melon price) said melon+wheat beats
> strawberry/carrot -- **wrong, and it was caught before being reported**: season
> average masks that the LAST melon units realize far less (rule 9, fifth occurrence
> in this project). Re-derived with marginal pricing on the specific 8 tiles:
>
> | land use | $/tile-day |
> |---|---:|
> | Marginal X (last 8 melon tiles + wheat 2nd life) | **$33.70** |
> | Y (strawberry, true top-5 real replays) | $57.90 (+72%) |
> | Z (carrot, true top-5 real replays) | $56.19 (+67%) |
>
> **GO for W-B.1 (field-plan surgery), on both candidates.** Open design decision:
> strawberry (field consensus, prices slightly higher) vs carrot (`max_yield_day=3`,
> no same-day-watering crew-contention hazard -- the specific thing that killed all
> five of `CLAUDE.md`'s own prior strawberry-portfolio attempts). Not yet chosen.
>
> `agent_route/main.py` still unchanged. Next: W-B.1 build, once the crop is chosen.

> ## STEP 8 EXECUTION — W-A CLOSED, W-C DONE, CARROT SURFACED (2026-08-25)
>
> **Full plan:** [`docs/plans/step8-close-the-field-gap.md`](plans/step8-close-the-field-gap.md)
>
> **W-A (reduce wheat purchases) CLOSED, premise refuted.** True top-5 replays pulled
> directly via the Kaggle API (`team-submissions` + `episodes` + `replay`, 71 replays)
> show wheat-buy volume has **no relation to rank at all** (#1: 1,540/ep, #5: 162/ep,
> us: 596) -- the original 6-opponent sample was misleading. Independently killed by its
> own smoke test too: money down and `alost` doubled at both 1 and 4-seed checks.
>
> **W-C (verify top-5 strategy) DONE.** Melon finding **reconfirmed on true top-5 data**:
> peak melon tiles mean 12.6 (range 10.5-14.7) vs our 19.8 -- every one of the five holds
> less than us. **New, unanticipated finding: CARROT** -- peak tiles mean 12.1 in 4 of 5
> top teams (we run 2.8). Tomato stays marginal even in the true top-5 (does not confirm
> the external claim). The "live re-planning vs scripted route" half of the claim remains
> untested (route_clusters.py not yet run against these replays).
>
> **Next: W-B.0**, the mandatory per-tile-season economics gate -- now pricing carrot
> alongside strawberry as melon-tile replacements, before any field-plan code is written.
> `agent_route/main.py` unchanged throughout.

> ## STEP 7 (LOW-BRANCH OFFENSIVE) — **ALL FOUR WORKSTREAMS CLOSED** (2026-08-25)
>
> **Full plan:** [`docs/plans/step7-low-branch-offensive.md`](plans/step7-low-branch-offensive.md)
> · **Evidence base:** [`docs/analyzes/loss-post-mortem-55727292-2026-08-24.md`](analyzes/loss-post-mortem-55727292-2026-08-24.md)
>
> Built and measured against the current shipped baseline (agent_route/main.py, includes
> the ripeness signal). **All three buildable workstreams measured $0 or closed on their
> own prerequisite, for one convergent structural reason:**
>
> | workstream | result |
> |---|---|
> | S-1 (melon ripeness) | NO-GO — $0 in all 6 arms, 144 games. Harvest lands in inventory, not shed; melon's own scripted liquidation already sweeps it near-instantly. |
> | S-3 (never-yarn wool dump) | NO-GO — $0 in all 6 arms, 144 games. `_v17_r5_counter` + the shipped ripeness signal already claim/sell WOOL unconditionally before this rule ever sees it. |
> | S-2 (late-yarn sheep purchase) | CLOSED pre-build — only 12/39 (31%) late-yarn live games ever have spare board capacity to place a purchased animal on; mean 0.59 concurrently-spare structures. |
> | S-4 (melon re-measure) | moot — depended on S-1 landing |
>
> **`agent_route/main.py` unchanged throughout — every result is a benchmark-harness
> measurement, no shipped-file edits.** One process slip (S-1 was briefly edited directly
> into the shipped file before being measured) was caught via `git diff` and reverted
> before any number was trusted; the correct build-then-measure order was used for S-3
> and for S-2's prerequisite check.
>
> **This closes the plan's entire thesis** ("fight on the sell/purchase layer, not the
> field plan"), not just its individual tactics: `agent_route/main.py`'s recorded route
> is already tight in exactly the ways each workstream tried to find slack in. **Genuine
> strategic checkpoint, not yet resolved**: continue requires either a different class of
> lever (not a sell-faster/buy-into-idle-capacity variant) or revisiting the field-plan
> constraint W-3 already closed four times, now informed by *why* the sell layer is
> saturated.

> ## W-5 SIGNAL — FINAL VALIDATION AT 12 SEEDS + MILK: **READY TO SHIP, PENDING AUTHORIZATION** (2026-08-24)
>
> **Full report:** [`docs/reports/w5-ripe-front-run-signal-2026-08-24.md`](reports/w5-ripe-front-run-signal-2026-08-24.md)
> — design, both false starts (root-caused, not just reported), and the final numbers.
>
> Re-validated `ripe_additive` at 12 seeds (up from 8) and extended it to track
> COW->MILK (`ripe_additive_milk`). 12 seeds x 2 seats x 6 opponents, 144 games/variant:
>
> | | pooled margin | pooled win rate |
> |---|---:|---|
> | baseline (`preempt_no_rescue`, shipped) | $198,329 | **137W-7L (95.1%)** |
> | `ripe_additive` (STRAWBERRY+WOOL) | $205,100 (+$6,771) | 136W-8L (94.4%) |
> | **`ripe_additive_milk`** (+COW->MILK) | **$205,896 (+$7,567)** | **137W-7L (95.1%)** |
>
> **MILK's own marginal add is +$796 pooled** (smaller than the STRAWBERRY+WOOL base
> effect, positive in 5/6 arms) and it exactly recovers the one extra clone loss
> `ripe_additive` alone introduced — pooled win-loss now matches the shipped baseline to
> the game. **`plost`/`alost` are the identical integer in every one of the 6 arms across
> all three variants** — structurally guaranteed, the mechanism only appends SELL orders.
>
> **Recommendation: ship `ripe_additive_milk`** (patch `_v17_md_counter` in
> `agent_route/main.py` with `docs/research/w5_ripe_variant_additive_milk.txt`'s body),
> then run the rule-5 pre-submission checklist against the patched file itself. **Not yet
> done — pending explicit authorization**, same standing practice as every other
> strategy change to the shipped submission this project has made.

> ## W-5 REVIEWED — RECOMMENDATION CHANGED TO `ripe_control_combined` (2026-08-24)
>
> **Full report (revised):** [`docs/reports/w5-ripe-front-run-signal-2026-08-24.md`](reports/w5-ripe-front-run-signal-2026-08-24.md)
>
> A user-requested critical review of the prior "ready to ship" finding found the
> report had **no causal control test** behind its "front-running the opponent"
> narrative. Two controls (self-only, timing-decorrelated "lagged") plus a combined
> variant were added:
>
> | variant | pooled margin (Δ vs baseline) | pooled win rate |
> |---|---:|---|
> | opponent-only (prior recommendation) | $205,896 (+$7,567) | 137W-7L |
> | self-only (control) | $204,423 (+$6,094, **81%** of opponent-only's gain) | — |
> | lagged (control, timing destroyed) | $200,138 (+$1,809, 24%) | — |
> | **combined (self + opponent) — NEW RECOMMENDATION** | **$206,618 (+$8,289)** | **137W-7L** |
>
> **81% of the opponent-only gain survives with ZERO opponent-tile reading** (the
> "self" control fires on our own harvest instead) -- most of the value was always
> about closing a latency gap in our own scripted sell timing, not front-running the
> opponent. The opponent-specific marginal value is only ~$1,473 pooled. **Combined
> beats every single-trigger variant** (the two triggers fire on different days, so
> they're complementary, not redundant) and is now the recommendation.
>
> **Also corrected: the "structurally guaranteed health-neutral" claim was wrong.**
> `ripe_control_combined` shows a real (beneficial) plost/alost deviation at
> rancher_rita, root-caused to `_v17_room_evac`/`_v17_room_guard` reading shed
> occupancy and reassigning a hand's action -- a genuine, understood interaction, not
> a bug, but proof health-neutrality is empirical (29/30 cells), not structural.
> Timing/actTimeout also checked for the first time: both shipped and patched agents
> run 3+ orders of magnitude under the 1s budget -- no concern.
>
> **Still not shipped.** `agent_route/main.py` unchanged; ship candidate is now
> `docs/research/w5_ripe_control_combined.txt`, not the earlier `..._additive_milk.txt`.

> ## W-5 SIGNAL DESIGN — LIVE OPPONENT RIPENESS FRONT-RUN: **VALIDATED LOCALLY, NOT SHIPPED** (2026-08-24)
>
> Designed a new front-run signal reading opponent STRAWBERRY/SHEEP tile `yield_units`
> directly (a same-position, same-product drop to exactly 0 is an unambiguous HARVEST
> event -- verified against engine source, no gradual decay exists). Scoped to
> STRAWBERRY/WOOL, the two products W-5 found we lag on (-0.72d / -0.77d).
>
> **First attempt (full replacement of `_v17_md_counter`) regressed the clone matchup**
> (+$799->+$365 margin, 14-2->11-5) alongside a real +$1.4-1.9k/ep gain on 4 of 5 ladder
> opponents. Root-caused by direct instrumentation, not assumed: `_v17_md_counter`'s
> EXISTING archetype gate (`_v17_is_md_family`) already fires on **560/720 steps** against
> the literal clone, using a static recorded table that closely approximates the clone's
> real behaviour -- fully redefining the function silently discarded this pre-existing,
> previously-uncredited value. (A first hypothesis -- order-budget collision with
> `_preempt_shift` -- was tested via a clone-distance gate and REJECTED; the gate left the
> regression almost unchanged.)
>
> **Corrected ("ripe_additive"): preserves the original `_v17_md_counter` body verbatim as
> a nested closure, applies the new live-ripeness logic additively on top.** Re-measured,
> 8 seeds x 2 seats x 6 opponents: clone regression nearly eliminated (+$729, 13-3, within
> one-game noise), ladder gain held: **broker_bea +$1,453, closer_cleo +$1,705, ledger_lena
> +$1,468, slotter_silas +$1,467**, rancher_rita flat. **plost/alost identical to baseline
> in every arm -- zero health cost.** Pooled 94-2 -> 93-3.
>
> **Not yet shipped.** `agent_route/main.py` is unchanged; everything ran on
> `docs/research/bench_strategy_1327.py`'s `ripe_additive` variant. Decision to patch the
> shipped file is pending explicit authorisation, per this project's standing practice for
> strategy changes to the submission (see W-1's GO-decision-not-yet-implemented precedent).
>
> Methodological note now confirmed twice this session: any benchmark-variant override
> text must never introduce a brand-new top-level callable name (`kaggle_environments`'s
> `get_last_callable` silently hijacks the entry point) -- redefine existing names in
> place, or nest new helpers as closures inside such a redefinition.

> ## W-5 FOLLOW-UP — PREEMPT CLONE-DISTANCE WIDENING MEASURED: **NO-GO, ROOT-CAUSED** (2026-08-24)
>
> Ran `preempt_wide`/`preempt_best_guess` (`_PREEMPT_MAX_CLONE_DISTANCE` 6->24) vs shipped
> `preempt_no_rescue`, 6 opponents x 8 seeds, parallelised 18-way across 12 cores. **Margin,
> worst-bank, worst-margin identical to $1-300 in every one of the 6 opponents** — not just
> win/loss (already 80-0/14-2), the actual rule-7 GO/NO-GO metrics. **Root cause, confirmed
> with a real firing counter, not just distance statistics:** `_clone_distance` only reads
> low against real (non-clone) opponents in a narrow endgame-convergence window — traced
> head-to-head vs `broker_bea`, seed 7000: distance<=6 fires **0** times all game;
> distance<=24 fires **3** times, all at turns 648/651/665 (last ~30-70 turns of 720),
> the shared liquidation window where both boards' signatures happen to converge, not a
> real "resembles a clone" state. Final money moved $46 in that seed. **The gate isn't too
> narrow — the metric is structurally the wrong signal for non-clone opponents.** Widening
> it further only reaches an accidentally low-stakes zone, not the mid-game window where
> the $12,342/ep opponent-damage ceiling (W-5 §1.4) actually lives.
>
> **Next: design a maturity-based front-run signal that reads `farms[opp]["tiles"]`
> directly (harvest/sell timing) instead of the board-signature distance proxy.** Not yet
> started.

> ## W-5 — FOUR USER-PROPOSED CLAIMS RESEARCHED AND MEASURED (2026-08-24)
>
> **Deliverable:** [`docs/analyzes/w5-four-claims-evaluation-2026-08-24.md`](analyzes/w5-four-claims-evaluation-2026-08-24.md)
> · Scripts: `docs/research/w5_four_claims_analysis.py`, `w5_frontrun_damage.py`, `w5_care_coverage.py`
> · **Measurement only. No agent code changed.**
>
> | claim | verdict |
> |---|---|
> | 1. Market front-running | **already half-shipped; the untested half is the largest open item** |
> | 2. Movement waste / TSP | **NO-GO — premise refuted, and inverted** |
> | 3. Beam-searched opening book | **NO-GO — we already open earlier and richer than the field** |
> | 4. Turn-0 saturation detection | **impossible at turn 0; strongest of the four once reframed to day 12** |
>
> **Claim 1.** MILK ends at $1 in **67.5%** of episodes (claim ~62%: confirmed) but
> **STRAWBERRY in 0.0%** — it touches the floor in 54.2% and recovers every time.
> `farms` is fully shared but **`shed` is `private`**, so opponent maturity is readable
> and their stockpile is not. `_preempt_shift` already does this against clones.
> **New, mirroring W-4's deferral study: our own acceleration gain is $1,307/ep (below
> W-4's $5,000 bar) — but the never-measured opponent-damage half is $12,342/ep at a
> 1-day window, against $12,379/ep we already take. Currently an exact wash.**
> **We lead melon by +2.03 days but LAG strawberry (−0.72 d) and wool (−0.77 d) — the
> two products the field beats us on. Strawberry alone is a $9,969/ep gap.**
>
> **Claim 2.** The 41.1% movement figure measures the **retired `agent/` path**, and even
> there opponents moved *more* (56.6%). Shipped agent measured: us PASS 9.7% / MOVE 49.8%
> / PROD 40.5% vs opp 7.2% / 46.8% / 45.9%. The gap is **opponents wasting ~344 CARE
> actions/ep** on already-cared animals — our CARE coverage is **92.6%** vs their 91.5%,
> at half the actions. Effective productive actions/ep: **us ~2,876, them ~2,782.**
>
> **Claim 3.** first `BUY_LAND` day **6.00 ± 0.00** vs field 6.16; hires/day 7.38 vs 6.73;
> day-15 bank $18,066 vs $14,047 — and **in all 32 losses we are still ahead at day 15**.
> corr(day-15 bank, final bank) = **+0.345**.
>
> **Claim 4.** **0 shops exist at turn 0 in 83/83 episodes** (`_new_town()` returns an
> empty list); composition is 50% known at day 12, 100% only at **day 24 of 30**. But
> r(shop drain, our $/unit) = **+0.77–0.86 for every product**, tercile spreads of 3x, and
> 80% predictable by day 12 — while we sell as a constant (strawberry cv **0.039** vs
> field 0.220). **The trap: r(drain, our bank) = +0.485/+0.515 but r(drain, our MARGIN) =
> +0.002/−0.114.** Shared shock — any GO bar here must be scored on margin, never bank.
>
> **⚠ CROSS-CUTTING AND BINDING: the local benchmark suite is saturated.** 94–2 pooled,
> **80–0 on every ladder opponent**, 14–2 vs clone. Widening the preemption clone gate is
> a no-op against a clone (distance ~0) and there is no ladder headroom — the ~5-hour
> sweep would return "no difference" for reasons unrelated to the idea. **Deliberately not
> run.** Next unit of work, if any: build 2–3 genuinely harder local opponents, which
> unblocks claims 1 and 4 both. Otherwise this needs a live A/B.

> ## W-4 CLOSED — Phase A NO-GO (2026-08-24)
>
> **Deliverable:** [`docs/plans/step6-w4-opponent-reactive-layer.md`](plans/step6-w4-opponent-reactive-layer.md) §6a
> **Nothing implemented. No code changed. Phase B never started.**
>
> **Phase A measured the sell-timing deferral opportunity across 83 live replays
> (8,777 premium SELL events).** Theoretical maximum gain from optimally deferring
> sells by 1 day: **$2,095/episode mean — less than half the $5,000 GO bar.**
>
> By product: MILK $878, STRAWBERRY $809, WOOL $406, **MELON $2** (drain rate
> only -0.9 units/day, structurally too slow for any deferral to help).
> **Shed headroom was measured**: mean occupancy at sell points is 17.8/100 (only
> 0.8% of sells hit >80), so shed capacity wouldn't structurally block deferral,
> but the price ceiling itself is simply too low to justify it.
>
> **The "we are a constant" finding (cv 0.017 vs field 0.529) remains, but
> market-inventory-responsive sell timing is not the mechanism to address it.**
> All three candidate mechanisms from the plan are now resolved: (1) sell-timing
> deferral: NO-GO (measured); (2) melon-race detection: NOT RECOMMENDED (measured
> at +$127 in `findings.md` §3); (3) sell-order prioritisation: already shipped
> (W-2). **W-4 is closed. No further workstreams are open for `agent_route/`.**
>
> Script: `docs/research/w4_deferral_opportunity.py`
> Results: `docs/research/w4_deferral_opportunity_results.txt`

> ## ⚑⚑⚑ W-3's REAL WHEAT SURGERY RUN (2026-08-24) — ALSO **NO-GO**, DIFFERENT REASON: CREW SCHEDULING, NOT CROP ECONOMICS
>
> **Deliverable:** [`docs/plans/step5-w3-melon-block-analysis.md`](plans/step5-w3-melon-block-analysis.md) §9-10
> · Scripts: `docs/research/bench_w3_wheat_swap.py`
> · **Nothing shipped. `agent_route/main.py` on disk is unchanged.**
>
> **Built the real trace surgery (retimed harvest, not a deletion) and it works exactly
> as designed — and still loses.** For the 8 marginal melon tiles, converted `BUY_SEED`/
> `PLANT` MELON→WHEAT and retimed each tile's harvest to fire at its last already-scripted
> `WATER` visit before WHEAT's `max_lifespan_step` (a previously-undocumented engine
> mechanic found while building this: an unharvested one-time crop decays 1 `yield_units`
> every 2 steps once `step ≥ (planted_day + max_yield_day + 1) × 24`, independent of
> watering — WHEAT's short `max_yield_day=4` means a naive crop-only swap, first tried and
> discarded, let all 8 tiles decay to WEED unharvested before the melon-tuned harvest turn
> ever fired). The corrected version verified tile-by-tile: **8/8 tiles harvest cleanly,
> 22 real WHEAT units, zero decay.**
>
> **But it still loses badly — because the retimed harvests land in days 9-11, exactly
> where the first melon batch's own day-10 harvest (12 tiles) already saturates the
> crew.** 8 seeds × 2 seats × 2 arms, engine 1.32.7:
>
> | arm | Δ mean bank | Δ worst-seed bank | Δ plost | Δ alost |
> |---|---:|---:|---:|---:|
> | uncontested | **−$21,663** | **−$34,245** | +141 | +24 |
> | contested | **−$5,927** | **−$12,419** | +145 | +30 |
>
> `plants_lost_unwatered` roughly quadrupled in both arms — traced to unrelated tiles
> across the whole board dying at the exact turns the retimed harvests fire, absent from
> baseline's own WEED-event trace at the same seed. **The wheat itself is not the
> problem; day-9-11 crew capacity is.**
>
> **Also checked (not built): planting the batch earlier instead of replacing it (§8's
> idea).** Crew slack in days 0-8 is real (15-31% idle turns, not the ~96% CLAUDE.md's
> strawberry finding reports for a different window) — but the specific hands that plant
> these 8 tiles today aren't hired until roughly turn 172, mid-game, so they structurally
> cannot plant earlier. This needs new hand assignments, not a retiming edit — a larger
> lift than the wheat surgery just completed. Not attempted this pass.
>
> **Also found and worth flagging on its own: the engine's `seed` config is not
> reproducible** — the same seed, three fresh processes, produced three different games
> (different expert selection, different money). Does not appear to invalidate this
> project's large-sample benchmarks (aggregate win rates/means stay meaningful under
> per-episode noise), but no future procedure should assume a specific seed reproduces a
> specific game exactly.
>
> **All four avenues tried for this block (tomato swap, deletion, wheat surgery, earlier-
> sale feasibility) are now closed or NO-GO, each for a different, specific reason. The
> common thread: this block's tiles collide with the game's single most crew-constrained
> window. Any future attempt should treat crew-scheduling contention as the primary
> constraint, not crop economics.**

> ## ⚑⚑⚑ W-3's CHEAP EXPERIMENT RUN (2026-08-24) — BARE DELETION IS ALSO A **NO-GO**
>
> **Deliverable:** [`docs/plans/step5-w3-melon-block-analysis.md`](plans/step5-w3-melon-block-analysis.md) §5
> · Script: `docs/research/bench_w3_marginal_melon_deletion.py`
> · **Nothing shipped. `agent_route/main.py` on disk is unchanged** — the experiment ran
> on an in-memory `importlib` copy only (`git status` confirms zero diff from this run).
>
> **The cheap first step the prior analysis recommended (§5) — delete the second melon
> batch's 6 `BUY_SEED` orders + 8 `PLANT` actions and see if `_weed_repair_action`
> backfills them with wheat — was run: 8 seeds × 2 seats × 2 arms (uncontested/contested)
> = 32 episodes per variant, engine 1.32.7.**
>
> **No backfill occurred** (predictable from reading the guard itself: it only fires on a
> `PLANT`/`BUILD_PASTURE` aimed at a tile that is currently `WEED`, and a never-planted
> tile is never `WEED`) — confirmed empirically, `melon@d20`/`wheat@d20` unchanged from
> baseline in both arms. **The tiles are simply left idle**, exactly the second of §5's
> three predicted outcomes.
>
> **But idle was not free, and the damage was not confined to the eight tiles:**
>
> | arm | Δ mean bank | Δ worst-seed bank | Δ plost | Δ alost |
> |---|---:|---:|---:|---:|
> | uncontested | **−$5,421** | **−$19,759** | +14 | +8 |
> | contested | +$387 | +$1,649 | +2 | +3 |
>
> Arms disagree in sign on mean bank (rule 7), but unlike the earlier tomato comparison
> this isn't ambiguous: **`plants_lost_unwatered`/`animals_lost_unfed` — the hard-gate
> health metrics — got WORSE in both arms**, and uncontested worst-seed bank fell nearly
> $20k, an order of magnitude past the ~$9,020 the marginal melon block is worth on its
> own. `agent_route/main.py` is a *recorded* route with no reassignment logic for a hand
> whose scheduled work was deleted — it idles and, via some not-yet-isolated interaction
> with the guard layer, destabilizes scheduling elsewhere rather than sitting inert.
>
> **Conclusion: a bare deletion is worse than doing nothing, not merely neutral. Any real
> change to this block now requires the trace surgery §4 already scoped** (retimed
> PLANT/HARVEST actions at specific turns) — the deletion-only shortcut is closed.

> ## ⚑⚑⚑ W-3 ANALYSED (2026-08-24) — TOMATO IS A **NO-GO**; TWO MEASUREMENT ERRORS FOUND AND CORRECTED
>
> **Deliverable:** [`docs/plans/step5-w3-melon-block-analysis.md`](plans/step5-w3-melon-block-analysis.md)
> · **Nothing implemented. No code changed.**
>
> **W-3 as scoped (melon → tomato) does not survive measurement, and the analysis that
> scoped it contained two errors that both flattered tomato:**
> 1. **`env.steps[t]`'s observation is POST-action**, verified directly (index 249 shows
>    `watered_today: True` on the same index whose action is `WATER`; the harvested tile
>    reads `None` at the index whose action is `HARVEST`). `melon_marginal.py` therefore
>    read each melon sale's price *after* that sale pushed it down — biased low by
>    **4.5% overall, up to 7.7%** in the very bands the argument used.
> 2. **Melon was measured in contested live games; tomato was modelled uncontested.**
>
> **Corrected, normalised to value per TILE-DAY** (the tile, not the crop, is the scarce
> resource — and every melon tile is replanted with wheat within a day of harvest, running
> 2–5 further cycles, which the earlier analysis never checked):
>
> | land use | uncontested | contested |
> |---|---:|---:|
> | **WHEAT** | **$119.8** | **$115.4** |
> | MELON, whole block | $132.3 | $78.8 |
> | MELON, marginal 8 tiles | $112.8 | **$11.8** |
> | **TOMATO** | **$31.9** | **$31.9** |
>
> **Tomato is the weakest of the three in both arms.** The melon→tomato swap gains
> +$2,122 contested but loses −$5,958 uncontested — arms disagreeing in sign, rule 7's
> stop condition. **If the melon tail is trimmed, WHEAT should replace it** (~+$8,300
> contested, ~$0 uncontested — explicitly flagged as *modelled, not measured*, rule 9's
> exact shape).
>
> **Melon revenue falls $26,458 → $15,765 (−40%) purely from opponent contest**, with our
> behaviour byte-identical. Almost all of it lands on the second batch (8 tiles, sold days
> 16–18, $9,020 → $940) — because it sells a week after the opponent floods the market,
> while the first batch sells day 10 and keeps its value. **Trimming treats the symptom;
> the mechanism is selling 40% of our melon a week too late.**
>
> **Recommended next step is deliberately the cheapest one:** delete the second melon
> batch (6 `BUY_SEED` orders + 8 `PLANT` actions) and measure whether the existing
> `_weed_repair_action` backfills the tiles — this tests most of the thesis with **no new
> action authoring at all**. Full test design, GO bar, per-option trace-surgery cost, and
> a "what NOT to do" table are in the deliverable.
>
> `step4-beat-the-field.md` §4/§W-3, `melon_marginal.py` and `findings.md`'s melon section
> all annotated as superseded at their own locations, so a later session cannot pick up
> the withdrawn numbers by accident.

> ## ⚑⚑⚑ W-1's GO DECISION IMPLEMENTED (2026-08-23/24) — `agent_route/main.py` NOW SHIPS PREEMPTION, NO RESCUE HIRES
>
> **Plan:** [`docs/plans/step4-beat-the-field.md`](plans/step4-beat-the-field.md) §3, §W-1
>
> `_PREEMPT_ENABLED: False → True`. All six rescue-hire trigger tables
> (`_LOW_RESCUE_HIRES`, `_W1_RESCUES`, `_HIGH_RESCUE_HIRES`, `_HIGH_RESCUES`,
> `_HIGH_RESCUE_EXTRA_ORDERS`, `_HIGH_FEED_RESCUES`) emptied — left as comments, not
> deleted, so `_inject_rescue_hires`/`_w1_static_rescue`/`_high_rescue`/
> `_high_feed_rescue` stay in the pipeline as structural no-ops rather than dead code.
> Tuning knobs (`_PREEMPT_FRACTION` etc.) left at shipped defaults, matching the exact
> measured configuration — not the tuned variant, which added only $81 of margin over
> it.
>
> **Post-edit verification: the shipped file, run unmodified through the same
> benchmark, reproduces the recorded `preempt_no_rescue` numbers to the dollar.** 8
> seeds × both seats × all 6 opponents: clone **14–2, margin +$799**, worst bank
> $56,819; every ladder opponent **16–0** with margins and worst-seed banks matching
> exactly; pooled **94–2 (97.9%), mean margin +$34,961** — identical to every figure
> already recorded in W-2's closure table. Smoke test `DONE` vs `random`.
>
> `agent_route/README.md` updated: the rescue-hire and preemption rows in "What this
> project changed" rewritten to record the removal/flip, old "Current status vs.
> shipped" banner replaced with a "Current status" section stating the decision is now
> implemented.
>
> **Next: W-3** — melon-tail → tomato reallocation. Flagged by the user as the largest
> item in this plan; explicit instruction to prepare it with a detailed analysis (a
> different model) before starting, not to begin executing on this session's momentum.

> ## ⚑⚑⚑ W-2 CLOSED (2026-08-23) — MARKET MODEL SHIPPED, W-1's GO DECISION RE-CONFIRMED AND IMPROVED
>
> **Plan:** [`docs/plans/step4-beat-the-field.md`](plans/step4-beat-the-field.md) §W-2
>
> `agent_route/main.py`'s own `_MARKET_PARAMS`/`_shape`/`_market_price` — previously
> still shaped for the pre-migration 1.32.6 curves — synced to the corrected `hinge`
> model (identical edit to `agent/market.py`'s W-0 fix). **Verified byte-identical to
> the installed engine's `market_price()` across 648 sampled inventory points, all nine
> products** — not spot-checked. Smoke test: `DONE` vs `random`. `agent_route/README.md`
> updated with the change, a "current status vs. shipped" banner, and the old
> "Measured status" section marked explicitly historical (1.32.6).
>
> **Re-verified W-1's GO decision with the sync baked into the shipped file, 8 seeds ×
> both seats × all 6 opponents (192 games) — holds, and improves.** `baseline` (now
> synced) actually gained on the ladder arms (16W–0L at 8 seeds on every one of the 5
> ladder opponents, up from 1 loss each pre-sync at 12 seeds) — consistent with W-2's own
> "measured neutral" expectation, not a contradiction. `preempt_no_rescue` (also synced):
> clone **14–2 (87.5%)** vs `baseline`'s 3–13 (18.8%); ladder arms **identical**
> (80W–0L both); worst-seed bank higher in **every one of the 6 arms**. Pooled:
> **83–13 (86.5%) → 94–2 (97.9%)**.
>
> **W-1's GO decision (enable `_PREEMPT_ENABLED`, remove both LOW/HIGH rescue-hire
> injections) is now doubly measured, at two different sample sizes, both confirming the
> same shape. Not yet implemented** — the code change itself is the next step, pending
> explicit authorization.

> ## ⚑⚑⚑ W-1 CLOSED (2026-08-23) — ALL 6 OPPONENTS, 12 SEEDS, GO DECISION: SHIP `preempt_no_rescue`
>
> **Plan:** [`docs/plans/step4-beat-the-field.md`](plans/step4-beat-the-field.md) §W-1
>
> Ran natively on the migrated engine (no `PYTHONPATH` override — a same-config re-check
> of clone/`closer_cleo` reproduced the override-based numbers byte-for-byte, confirming
> the override was faithful). All six opponents, 12 seeds × both seats = 144 games/variant.
>
> **Pooled: `baseline` 120W–24L (83.3%) → `preempt_no_rescue` 137W–7L (95.1%).** Per
> opponent: clone 4–20 → **21–3**; the five ladder opponents (`closer_cleo`,
> `broker_bea`, `ledger_lena`, `rancher_rita`, `slotter_silas`) show **identical
> win/loss** between the two variants — same 5 pre-existing losses, same seeds — with
> `preempt_no_rescue` winning strictly more money and a higher worst-seed bank in
> **every one of the 6 arms**.
>
> **All four GO clauses met.** Worst single-game health does not get worse (max `plost`
> 15→16 everywhere, not a new collapse); routine health cost is unchanged from the
> 8-seed characterization (pooled `plost` 91→299, `alost` 32→96 across 144 games — the
> accepted `agent_route/`-scoped trade, not new).
>
> **A finding worth keeping alongside the GO decision:** the wider sample revises
> `step3-adopt-public-agent.md`'s "24W–0L at 8 seeds" — at 12 seeds `baseline` itself
> already loses 1 game each to 4 of the 5 ladder opponents (5 pre-existing losses total).
> Not a regression from this plan; rule 7's warning confirmed once more.
>
> **Decision: GO — `preempt_no_rescue` recommended for `agent_route/main.py`.** Not yet
> implemented. **Next: W-2** (sync the agent's own stale 1.32.6-shaped market model to
> `hinge`, independent and low-risk) before any code change ships.

> ## ⚑⚑⚑ W-0 CLOSED (2026-08-22) — PROJECT MIGRATED TO ENGINE 1.32.7; TWO REAL DEFECTS FOUND AND FIXED
>
> **Plan:** [`docs/plans/step4-beat-the-field.md`](plans/step4-beat-the-field.md) §W-0
> · **Migration doc:** [`docs/architecture/engine-version-migration-1.32.6-to-1.32.7.md`](architecture/engine-version-migration-1.32.6-to-1.32.7.md)
>
> `pyproject.toml` re-pinned to `kaggle-environments==1.32.7`, `uv sync` run. The diff
> is **40 lines, market-pricing model only** — a new `hinge` scarcity curve for
> CARROT/TOMATO/EGG, no game-mechanic change. `agent/constants.py`/`agent/market.py`
> updated to match exactly (pulled from the installed engine, not hand-transcribed).
>
> **Fixing the test suite surfaced two real, previously-undetected defects in
> `agent/routing.py` — both fixed, neither a migration bug.** Seed 8 lost an animal
> under the corrected engine for the first time in this project's 8-seed history.
> Traced live, not assumed:
> 1. **Wheat-pickup race**: multiple hands assigned `FEED` simultaneously could all read
>    the same pre-turn shed snapshot and submit `PICKUP WHEAT`; the engine processes
>    `PICKUP` sequentially (confirmed against the installed engine source), so later
>    requests silently failed — indistinguishable from a legal action to this project's
>    own no-op telemetry. **Fixed** with the same turn-local reservation pattern
>    `_plant_crop` already uses for seed contention (new `wheat_reserved` param,
>    mirroring `plant_reserved`). Verified: 6/719 racing turns → 0.
> 2. **`_FEED_TOPUP_LAST_DAY`: 21 → 24.** The day-21 cutoff's own reasoning ("feed for a
>    *new* animal past day 21 can't pay back before season end") never covered feed for
>    an animal **already standing and still producing** — losing one late forfeits real
>    output, not a hypothetical one. Re-measured clean (a from-scratch script; the
>    existing `sim_feed_gate.py`'s `topup_sweep()` was found to double-apply the top-up
>    and could not be trusted for this question), 8 seeds, both arms: 24 is the first
>    value that clears the health gate (1/8 seeds lost → 0/8), agreeing in sign vs. 21 in
>    both arms (+$182 `pass`, −$604 mirror — inside this function's own noise floor).
>
> **Result: 331/331 tests pass** (was 330; +1 new `HINGE_GAIN` engine-mirror test),
> stable across two consecutive full runs. `CLAUDE.md`'s engine-version block corrected.
>
> **Deferred, not blocking:** timing baseline re-measurement (no comparable prior
> methodology to reproduce; reasoned — not measured — that a pricing-formula-only diff
> cannot move engine step cost). `bench_3094_wide_h2h.py`'s re-run rolls into W-1.
>
> **Next: W-1** — finish the wide validation of Strategy 1 (preemption + no LOW rescue)
> on the now-migrated engine; 4 of 6 ladder opponents still need the 12-seed run.

> ## ⚑⚑⚑ STRATEGY FOUND AND MEASURED (2026-08-22) — 56.2% → 91.7%, NOT SHIPPED
>
> **Plan:** [`docs/plans/step4-beat-the-field.md`](plans/step4-beat-the-field.md)
> · benchmark: `docs/research/bench_strategy_1327.py` · **engine 1.32.7**
>
> **Nothing implemented. `agent_route/main.py` and `agent/` untouched. 330 tests pass**
> (with `./.venv/Scripts/python.exe` — the system Python carries engine 1.32.4 and fails
> 4 tests for that reason alone).
>
> **STRATEGY 1 — preemption ON + rescue hires OFF. Measured, large, no regression.**
>
> | | vs clone | vs ladder | pooled (12 seeds, 96 games) |
> |---|---|---|---|
> | `baseline` | 4W–20L (16.7%) | 23W–1L, +$22,151 | **27W–21L = 56.2%** |
> | **`preempt_no_rescue`** | **21W–3L (87.5%)** | 23W–1L, **+$23,035** | **44W–4L = 91.7%** |
>
> **The distribution clause passes in the right direction** — worst-seed bank *rises* in
> both arms ($49,604→$50,632 clone, $61,085→$61,352 ladder), sd flat. It is not buying
> its mean by crashing a board. At 8 seeds the ladder arm is **48W–0L** with the margin
> ~$1,200 *better* than baseline (the hire cost we stop paying).
>
> **Why it works, in three measured steps:** (1) our health fixes are a pure cost against
> a clone; (2) removing them only buys a **tie** — the control with all our changes off
> produced **mean margin exactly $0, 10/16 literal ties**, which also validates the
> harness; (3) beating a clone needs an edge, and the adopted notebook ships one switched
> off. W-4 called `_PREEMPT_ENABLED` inert — correctly, for opponents **none of which was
> a clone**. The live field contains six. **Neither half works alone**: `no_rescue_all`
> alone ties; `preempt` with rescues still on goes 9W–7L. Tuned knobs add only $81 over
> the shipped defaults — **use the defaults**.
>
> **Cost, stated plainly:** routine health degrades (144 vs 40 `plost` over 48 games).
> Worst single-seed `plost` is 16 vs baseline's 15 — the catastrophic seeds are the same
> pre-existing weakness, not something this introduces.
>
> **⚠ ENGINE 1.32.7 — the diff is real and it is a market-model change.** New `hinge`
> curve (`HINGE_GAIN = 8.0`); **CARROT scarcity `log`/0.20 → `hinge`/1.00** (×5),
> TOMATO/EGG `linear` → `hinge`. **No game-mechanic change.** Model validated against
> live replays: error **0.24–0.26** vs **2.36–6.85** for 1.32.6.
>
> **STRATEGY 2 — exploit the scarcity regime. Designed, ceiling measured, NOT tested.**
> The field gluts melon (+149) and milk (+50) and starves tomato (−253), carrot (−290),
> egg (−249); tomato hits **$721** against a $60 base and **nobody grows it**.
> **But rule 9 cut the headline down, caught in the act:** selling into a hinge collapses
> it, so 300 tomato units yield **$22,101 total (avg $74/unit), not 300 × $900**. Per
> tile-cycle tomato ≈ $347, carrot ≈ $215, against our measured marginal melon at
> $58/unit. **Tomato roughly matches our melon tail; carrot is worse.** Worth ~$5k–15k,
> costs trace surgery — ranked below Strategy 1.
>
> **Prerequisite bug found:** the agent carries **its own 1.32.6 market model** —
> `_MARKET_PARAMS` prices CARROT/TOMATO/EGG on `log`/`linear` and `_shape` has no `hinge`
> branch, so `_impact_score` misprices exactly the three products that changed.
>
> **Closed cheaply, do not re-open:** market order queue is **not** a constraint (0.9% of
> turns hit the cap, 46.6% submit zero); the orphan guard costs nothing in clone games;
> melon-race detection stays not-worth-building (+$127).
>
> **Next (gates, not tasks):** W-0 migrate the project to 1.32.7 (blocks everything) →
> W-1 finish the wide validation (4 of 6 ladder opponents still to run at 12 seeds) →
> W-2 market-model sync → W-3 melon→tomato reallocation.

> ## ⚑⚑⚑ LIVE REPLAYS ANALYSED (2026-08-22) — 50W–32L, AND THE LOSSES HAVE A NAMED, PRICED CAUSE
>
> **Deliverable:** [`docs/replay-analyze-55680246/findings.md`](replay-analyze-55680246/findings.md)
> · data: 83 live replays, `replays/submission-55680246/`
>
> **Submission `55680246` scored 1752.1** (previous: 570.4). Live record **50W–32L =
> 61.0%** over 82 competitive games. **No agent code changed — measurement only.**
>
> **⚠ BLOCKING, FOUND BY RULE 6: the live engine is `1.32.7`, in 83 of 83 replays.**
> `CLAUDE.md` still records 1.32.6 as "CONFIRMED LIVE" and `pyproject.toml` pins it.
> **Every local number in `step3-adopt-public-agent.md` — 24W–0L on the ladder, 116W–4L
> wide h2h, the 30-seed health sweeps, the timing work — was measured on a different
> engine than the live game.** Migrate before trusting any further local A/B.
> (`townCenterSellInterval = 24` is confirmed live, unchanged.)
>
> **The central structural fact: we are a constant.** Our units sold has cv **0.017**
> against the field's 0.529; `first_land_day` sd **0.00**; we sell **exactly 120 melon
> units, first sale day 10.00 ± 0.00, centred day 12.96 ± 0.02, in all 82 games** against
> 82 different opponents. Our bank correlates with **no** opponent-behaviour feature
> (all |r| < 0.14). We post ≈$91.4k and wait to see if the draw beats it — median
> |margin| is $3,944 and **20 of 32 losses are within $5,000**.
>
> **Root cause #1 — causally established, fully priced: we lose to clones of ourselves,
> by exactly what our own health fixes cost.** Action-stream hashing finds **6 opponent
> teams byte-identical to us through turn 200**. **We are 0W–7L against them.**
> `hire_gap = +2` in all seven (our two LOW rescue hires); `their_plost = 1` in all seven;
> `our_plost = 0` in five — **the fix works, and we lose every game anyway.** Three are
> decided by **−$267, −$267, −$165** against W-3's own documented cost of *"exactly
> −$267/seed, `fib(9)` + `fib(13)`"*. **Four of 32 losses are decided by ≤ $267**;
> flipping just those gives 54W–28L (65.9%), and the seven within $1,000 give 69.5%.
> W-5 predicted this ("any net cost loses consistently in a clone match") — live confirms
> it at larger magnitude than the local 3W–21L estimate.
>
> **A strong hypothesis was TESTED AND REJECTED, and is documented rather than dropped.**
> Melon sell-collision looked decisive — corr(price, our sell lead) = **+0.857**, win rate
> **84% vs 17%**, 25/32 losses involved, and readable on **day 3** from public tiles (12.0
> melon tiles vs 5.4). **The control split killed it:** melon gross −$6,883 but milk
> +$3,339 / strawberry +$4,906 / wheat +$1,364, and **our bank moves +$127**. Only the
> opponent's bank changes (+$7,317). **Collision marks the strong archetype; it does not
> cost us money. Do not build melon-race detection on this evidence.**
>
> **Root cause #2 — our melon block is oversized.** Realized price by cumulative units
> sold: $242.4 (1–20) → $77.8 (81–100) → **$51.3 (101+)**, and **$23.2** in games we lose.
> First 40 units earn $11,026; units 81+ earn $2,330 — half the volume, 13% of the
> revenue. We sell **120** into a **~70-unit** season sink. Rule 9 again.
>
> **Root cause #3 — correlational, explicitly untested for our route.** The field's
> most-run route (**15 teams, one byte-identical stream**) banks **$100,898** vs our
> $91,402. Top opponents converge on **11–12 melon tiles**; we hold **19.8**.
>
> **Validation gap named:** W-1d closed with `plost = 0` in all 30 local seeds; live shows
> `plost > 0` in **13 of 82 (15.9%)**. The sweep was a hypothesis against weak opponents
> (rule 7), not a finding about live play.
>
> **Next, in dependency order (questions to measure, none authorized):** (1) migrate to
> engine 1.32.7 — blocks everything; (2) price the LOW rescue hires against **win rate**,
> not health — is `plost = 0` worth anything on an Elo ladder that pays only for wins?
> (3) re-derive the melon position at live absorption scale; (4) only then, strawberry.

> ## ⚑⚑ READ THIS FIRST (2026-08-20) — THE OBJECTIVE FUNCTION WE HAVE OPTIMIZED FOR EIGHT WEEKS IS THE WRONG ONE
>
> **Deliverable:** [`docs/analyzes/top10-strategy-decision-2026-08-20.md`](analyzes/top10-strategy-decision-2026-08-20.md)
>
> **1. The top of this leaderboard does not run heuristics.** The public **3094-score**
> notebook (above the ~3,050 top-10 threshold) decodes to a `main.py` whose own docstring
> reads: *"public-replay consensus route with generic execution guards… a behavioral
> reconstruction from twelve public traces."* Three replays, ~99.91% agreement on market
> decisions, most-frequent action taken at each step, thin adaptive layer on top. Matches
> the reference-agents `NOTICE` (**104 teams**, one identical 712-turn route) and the
> "Zero to Top Meta" diary exactly.
>
> **2. Head-to-head ordering INVERTS standalone-bank ordering.** Reference tiers 6–9 share
> one field plan and differ only in the SELL layer:
>
> | agent | bank | head-to-head |
> |---|---:|---|
> | `ledger_lena` | **$164,540** (highest) | loses 1–5 to cleo |
> | `broker_bea` | $164,265 | **loses to all three** |
> | `closer_cleo` | **$148,546 (LOWEST)** | **beats all three, 17–1** |
>
> **Mean bank ranks `ledger_lena` first and `closer_cleo` last. The ladder ranks them the
> other way round.** Every GO/NO-GO in this project was scored on mirror-arm mean bank.
>
> **PATH C DONE — the metric is fixed.** `docs/research/bench_h2h_winrate.py` now scores
> candidates on head-to-head win rate vs the reference ladder. **Baseline: 8W–16L =
> 33.3%** — 100% vs `rancher_rita`, **0% vs `broker_bea` and 0% vs `closer_cleo`**, no
> close games anywhere. That "perfect against what we beat, perfect-zero against what
> matters" shape is exactly why ~20 constant-tweaks and a 5-axis joint search all moved
> nothing: there is no marginal band to convert.
>
> **PATH B — awaiting the user's decision.** Adopt the field's architecture: derive a route
> from public replay data, execute it with adaptive guards, and **layer our own market
> controller on top** (finding 2 says that is where head-to-head edge lives, and it is the
> one part the shared route does not supply). **This is a competition-rules judgement about
> the user's own submission and must be checked against the rules page first** — the
> analysis §5 explicitly does not assert it is permitted. Copying the reference-agents
> base85 `_TRACE` blob remains ruled out separately and unchanged.
>
> **If Path B proceeds, `CLAUDE.md`'s architecture decision must be revised explicitly.**
> It was made in week 1 with no observation of the top band; `project_plan.md`'s own
> backlog already anticipated this as *"late-season option at best"*, and it is now late
> season (41 days to the final deadline).

> ## ⚑⚑ RULES RESOLVED + A VALIDATED PATH B ASSET EXISTS (2026-08-21) — 24W–0L against our own reference ladder
>
> **The user supplied the actual competition rules (§6).** 6b: publicly-shared Competition
> Code (Kaggle forum/notebook, competition-associated) is *deemed* OSI-licensed by the act
> of sharing. 6c: using such OSI-licensed open source code is permitted. **This directly
> covers the 3094-score notebook** (`competition_sources: ["kaggriculture"]`,
> `is_private: false`) — a materially different case from the reference-agents `_TRACE`
> blob, whose own NOTICE disclaims any single attributable author; that caution stands.
>
> **Decoded the notebook's full `main.py`** (pure string-extraction, no execution of
> untrusted code during decode; **SHA-256 verified exactly** against the packaging cell's
> own hash). 1,003 lines — a mixture-of-two-experts field plan, impact-ranked sell
> ordering, terminal liquidation, weed/room/feed guards, and a clone-detection/front-run
> system that **ships disabled**.
>
> **Validated against our own tools — decisively strong, with real caveats, not
> unconditional:**
>
> | test | result |
> |---|---|
> | vs `rancher_rita`/`broker_bea`/`closer_cleo` (4 seeds×2 seats) | **24W–0L, 100%** (our own agent: 8W–16L, 33.3%) |
> | vs `starter` | **$140,799–$198,653** (our own: $69,077) |
> | health (our own telemetry) | **`plants_lost_unwatered=1` every seed**, `animals_lost_unfed=1` in 1/4 — **not clean by our own hard gate as-is** |
> | timing | 34–104ms locally — **not yet checked against our 8× Kaggle-derate assumption** |
>
> **What is genuinely still ours to do:** (1) trace and fix the consistent `plost=1`;
> (2) verify real-hardware timing the way our own canary already does; (3) port our
> submission-safety discipline (exception guard, fallback, rule-5 checklist) onto it;
> (4) **tune the disabled clone-preemption system — `CLAUDE.md`'s own architecture
> explicitly permits this one form of opponent modelling ("melon-race detection")**, and
> doing it with our own multi-seed/health-gated rigor is real, differentiated work.
>
> **Nothing shipped yet. `agent/` unchanged. 330 tests pass.**

> ## ⚑ W-1 CLOSED (2026-08-21) — `plost=1` traced to one deterministic, one-line-fixable trace defect
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md)
>
> **A first trace attempt was wrong and caught before being reported.** A hand-rolled
> PLANT→WEED diff found **~40** transitions at seed 1 — almost all STRAWBERRY tiles
> reaching their natural lifetime yield cap (a correct, deliberate abandonment, not a
> bug). Reconciled against the real function, `telemetry._count_plants_lost` (which
> explicitly separates thirst deaths from old-age ones) replayed turn-by-turn against
> real `env.steps` — its count matched telemetry's own report **exactly (1) in all four
> seeds.**
>
> **Root cause: fully deterministic, identical across all 4 seeds** — turn 360 (day 15,
> hour 0), tile (3, 9), STRAWBERRY, planted day 12, in **every one** of seeds 1/2/3/7000.
> The recorded trace plants and waters that tile once (turns 307–308), the unit walks
> away, and **no unit ever visits it again** for 51 turns until it dies. This is baked
> into the recorded field-plan trace itself, not seed-dependent bad luck.
>
> **Two fix options, not yet chosen between:** patch the specific trace (fixes this
> instance only) or add a generic "abandoned tile" rescue guard layered the same way the
> decoded agent's own weed/feed guards are (protects against similar undiscovered
> defects; matches this project's preference for systemic fixes). **Recommended: the
> generic guard.**
>
> **`animals_lost_unfed=1` (seed 2 only) traced separately and does NOT reproduce at the
> same turn/tile in the other 3 seeds** — seed-dependent, not yet root-caused to the same
> depth, honestly flagged as needing a wider seed sample rather than swept under the rug.
>
> **Next: W-2 (timing verification) and W-3 (safety hardening), not started. `agent/`
> unchanged. 330 tests pass.**

> ## ⚑ W-1's GENERIC GUARD: THREE ITERATIONS, A REAL CONFLICT, OPEN DECISION (2026-08-21)
>
> At the user's approval, built the generic "abandoned tile rescue" guard
> (`scratch/ext/decoded/main_3094_hardened.py`), layered into the decoded agent's own
> pipeline right after `_v17_feed_guard`. **Three iterations, each fixing one problem and
> surfacing another — currently resting at a safe, verified no-op, not shipped.**
>
> 1. **Wrong threat condition** (`not watered_today`) → **82% money crash, both plost
>    AND alost got worse.** Some evenings flagged 15 of ~19 plant tiles as "threats"
>    because ongoing crops (STRAWBERRY) don't need daily watering — `watered_today=False`
>    is their normal off-day state. Fixed: use `consecutive_unwatered >= 1` (the engine's
>    real risk counter, matching `telemetry._count_plants_lost`'s own predicate).
> 2. **Correct condition, but copied `_v17_feed_guard`'s "wait for the exact last-safe
>    moment" logic** → the guard never fired at all (reproduced baseline exactly, plost
>    still 1). That logic has a real gap: a candidate is accepted only at the ONE hour
>    where its distance exactly matches the deadline; busy at that hour = permanently
>    missed. Fixed: assign the nearest reachable unit immediately. **Result: plost = 0 in
>    all 4 seeds — the known defect is fixed.**
> 3. **But immediate assignment now sometimes wins a race against `_v17_feed_guard`** for
>    a unit walking to fetch wheat for a not-yet-triggered feed rescue → **3 new cow
>    deaths (days 19–20) that do not occur in the unpatched agent.** A wheat-carrier
>    reservation check did not help (the stolen unit doesn't carry wheat yet — it's *en
>    route* to get some). The only condition that provably cannot preempt anything is
>    requiring the candidate to be genuinely idle (`orders[actor] == ["PASS"]`) — but
>    **no unit is ever idle exactly when tile (3,9) needs rescuing**, so this version is a
>    complete, safe no-op (reproduces the baseline exactly, plost back to 1).
>
> **Current file state: the safe no-op (iteration 3B).** Deliberate resting point, not
> abandoned — verified not to introduce any new regression while the harder problem
> (reconciling two guards that only see each other's *current* commitments, never their
> *future intentions*) is decided.
>
> **Three paths recorded, none chosen — this is the open decision:**
> 1. Ship as-is: accept `plost=1`, zero new risk, original goal not achieved.
> 2. Patch the specific trace directly (one `WATER` visit, tile (3,9), ~day 13–14) —
>    no cross-guard risk at all, since it's a static data edit, not a runtime guard.
>    Fixes only this one instance.
> 3. Keep hardening the generic guard — have it read `_v17_feed_guard`'s own planned
>    targets directly rather than re-deriving a prediction of them. More general if done
>    right, more validation cost before trusting it.
>
> **`agent/` unchanged. 330 tests pass.**

> ## ⚑⚑ W-1 STATIC PATCH SHIPS (LOW PATH ONLY) — HIGH PATH HAS ITS OWN, BIGGER, UNTRACED DEFECT (2026-08-21)
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md) §W-1c
>
> **The user's own recommendation request was answered directly, then executed.** Asked to
> choose among three recorded paths (ship as-is / patch the trace / keep hardening the
> generic guard), the case made and accepted: the generic guard's whole value is
> generalizing to undiscovered defects, but three iterations across 4 seeds found exactly
> **one** instance — not enough evidence to justify further investment (rule 9's shape).
> The trace patch is structurally immune to the exact cross-guard race that sank all three
> guard iterations. **Generic guard shelved**, not deleted — its specific technical idea
> (read `_v17_feed_guard`'s own future-claims state) stays available if a second real
> defect ever turns up.
>
> **The static patch — additive, not competitive.** Confirmed first (before writing any
> patch) that simply redirecting the farmer's own nearby detour to tile (3,9) would only
> relocate the bug: `(4,8)`, a sibling STRAWBERRY tile planted the same day, is what that
> detour actually rescues, and no hand is ever idle in the window either. Instead: appended
> one new `HIRE` order to the trace's own last hire batch (day 15), giving the resulting
> 9th hand a fixed walk-to-`(3,9)`-then-`WATER` errand. That hand exists **only** because of
> the added order, so it can never compete with anything the rest of the pipeline was
> already counting on — the race is structurally impossible, not just avoided.
>
> **Result — the cleanest measurement of the whole investigation:** `plost` 1→**0** in all
> 4 seeds; `alost` **completely unchanged** (0/1/0/0); money moved by **exactly −$34 in
> every seed** — precisely `fib(9)`, the 9th hire's marginal cost, and nothing else.
> Confirmed directly that the new hand reaches and waters the tile in all 4 seeds.
>
> **Follow-up surfaced a bigger, untouched problem.** The decoded agent picks between two
> experts (`_E279_LOW_ACTIONS`/`_E279_HIGH_ACTIONS`) once per game at step 168. Probed 10
> seeds: **9/10 select LOW, 1/10 (seed 5) selects HIGH** — not negligible. Seed 5's health,
> pristine and patched, is **byte-identical either way (plost=8, alost=4)** — confirming the
> patch's scope is exactly LOW-only, and that **HIGH carries its own defect an order of
> magnitude larger than LOW's single tile, completely untraced.** Recorded as an open
> problem, not folded into W-1's closure — `CLAUDE.md` rule 3's hard gate has no frequency
> exemption, and ~1 game in 10 on this sample would currently ship with `alost=4`.
>
> **`agent/` unchanged. This entire investigation lives in `scratch/ext/decoded/`, never
> the shipped codebase. 330 tests pass.**

> ## ⚑⚑⚑ SUBMISSION CANDIDATE FROZEN AND PACKAGED — `agent_route/main.py`, 116W–4L over 120 games (2026-08-22)
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md) §W-5
>
> **The finding that reshaped the decision: our own health fixes were losing games.**
> Measured against the *raw notebook we derived from* — a realistic "another competitor
> submitted the same public code" opponent — the import-time rescue hires went **2W–22L,
> −$4,051**. Cash at the earliest injection points is **$82–$428**, versus $13k–$131k
> later, so they starved the day's own scheduled hires and triggered the index-shift
> cascade. **Fixed by injecting them at runtime behind a cash gate:** ladder stays 24W–0L,
> `closer_cleo` margin recovered to +$26,012, clone cost cut 7× to −$575, and 25 of 30
> seeds stay fully health-clean.
>
> **Structural fact worth keeping:** in a clone match nothing else differs, so **any net
> cost loses consistently** — margin improved 7× while win rate barely moved. Beating a
> clone needs a real edge, which is exactly why the plan is: submit, pull the real
> replays, build the edge from observed opponents.
>
> **`CLAUDE.md` architecture decision revised explicitly** (the condition
> `top10-strategy-decision-2026-08-20.md` §6 set), including a measured justification for
> scoping development rule 3 down **for `agent_route/` only** — it stays fully binding for
> `main.py` + `agent/`.
>
> **Packaged and validated end to end:** canonical at `agent_route/main.py` (moved, not
> copied); `README.md` carries provenance, SHA-256, §6b/§6c basis and every local change;
> neutral-directory self-containment **proven non-vacuous**; bundle is **39 KB**, exactly
> `main.py` at the archive root, extracted copy byte-identical and runs `DONE` vs both
> `starter` and `random`. Full rule-5 checklist passes.
>
> **Wide h2h replaced the old 4-seed sample with 120 games** (12 seeds × 2 seats × 5
> opponents, incl. two ladder tiers never benchmarked before): **116W–4L = 96.7%**.
> **All four losses are one board (seed 16, seat 0), and it is the adopted agent's own
> inherent weakness** — the pristine notebook loses the same seat by the same margin with
> the same collapse; our build is within $267 of it there.
>
> **Pushed and submitted.** 7 commits pushed to `origin/master` (`2b84664..9392cb7`).
> `submission.tar.gz` (39,149 bytes, exactly `agent_route/main.py`) submitted as
> **`55680246`** (2026-08-22), status `PENDING`. The prior live submission (`55632617`,
> this project's own `main.py`/`agent/`, public score 569.2) is untouched — Kaggle keeps
> both; this does not replace it. 4 submissions remaining today.
>
> **Next:** once `55680246` scores, compare against 569.2 and against the ladder-derived
> expectation; pull the real match replays (per the user's own stated plan) to find an
> actual edge rather than guessing at unseen opponents.

> ## ⚑⚑ W-4 CLOSED (NO-GO) — BUT ITS MIRROR ARM FOUND A REAL STRUCTURAL DEFECT NEVER TESTED BEFORE (2026-08-22)
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md) §W-4
>
> **W-4's own question, answered cleanly:** the decoded agent's disabled clone-detection/
> front-run system never fires against any real opponent (8 seeds × mirror/pass/
> `rancher_rita`/`broker_bea`/`closer_cleo` — money identical to the dollar in every
> non-mirror arm) and has a negligible effect even in a literal mirror match (+$557 on
> ~$90k). **Stays disabled.**
>
> **Building the mirror arm was the first time this whole investigation tested ANYTHING
> against a resource-competitive opponent.** Every prior `plost=0`/`alost=0` claim (W-1,
> W-1c, W-1d, W-3) was validated only against `starter` or the reference ladder — both
> economically weak relative to this agent. Mirror self-play immediately found 6 new
> plant losses in 2 of 8 seeds, present identically in the **pristine** agent's own
> mirror match — not caused by anything in this plan.
>
> **Root cause, confirmed by direct hand-by-hand comparison:** the engine assigns the
> K-th successful `HIRE` this day to hand-index K-1, unconditionally. The trace addresses
> hands purely by that index. The first hire that fails for lack of cash on a given day
> shifts every hand hired afterward one index lower than the trace assumes, for the rest
> of that day — its per-index watering assignments silently apply to the wrong hand.
>
> **Confirmed decisively competition-relevant before investing further, at the user's
> explicit request:** two independent submitters of the same public notebook lose at
> least one plant in **16 of 16** mirror games; against genuinely different opponents
> the defect is rare (1-2/16). This is a real risk against a field this project has
> already found substantially shares public-replay-derived strategy DNA, not a
> theoretical corner case.
>
> **Fixed with a detect-and-generalize guard, not a per-tile patch — the first fix in
> this plan aimed at the mechanism, not an instance of it.** Compares the engine's own
> `farm["hires_today"]` against the trace's own precomputed issued-so-far count; the
> first divergence latches a "safe index" for the day, and only hands whose FINAL action
> (after every live-state guard has run) still matches the untouched raw trace verbatim
> get reassigned — proof nothing legitimate claimed them. Two real bugs were found and
> fixed by testing before calling it done: an off-by-one that latched on turn 0 of every
> game (silencing every hand all episode, caught immediately); and a claim-priority bug
> that let a distant hand "claim" a tile before a hand already standing on it got a turn.
>
> **Result, 30-seed mirror sweep: 4 of the original 6 known-defect tiles now clean in
> every affected seed, zero regressions** (`starter`/reference-ladder still 0/18 LOW,
> 0/12 HIGH, byte-identical). **2 tiles remain, traced to a separate, secondary knock-on
> effect** (day 10 itself has zero hire shortfall in either build — this is fallout from
> day 9's disruption, not the index-shift mechanism itself) that would need its own
> investigation to close.
>
> **Decision: stop here, at the user's explicit direction, rather than pursue a third
> round.** Recorded as substantially fixed, not fully closed. 330 tests pass; `agent/`
> unchanged throughout.

> ## ⚑⚑ W-1d CLOSED — HIGH EXPERT PATH FULLY FIXED: `plost=0, alost=0` ACROSS ALL 12 HIGH SEEDS (2026-08-21)
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md) §W-1d
>
> At the user's direction ("HIGH sorunu kaldı, çalışmaya başla ve çöz"), fixed HIGH's
> deterministic 8-tile plant defect and the 4-sheep mass death — same additive-hand
> pattern as every LOW fix, never reassigning an existing unit.
>
> **A first attempt (generic board-scan, to handle day 7's seed-dependent (6,0)/(7,1)
> alternation) failed for two compounding, empirically-found reasons**: with no hour
> gate, new hands raced toward the nearest tile simply not-yet-watered *that morning*
> (the exact false-positive shape W-1b's shelved runtime guard hit); adding an `hour>=18`
> gate to fix that then left too little travel time for distant targets, breaking a
> rescue that had been working. **Fixed targets — one hand per possible target, camping
> harmlessly on whichever isn't that seed's real threat — resolved both at once**, the
> same design already proven for LOW.
>
> **Several HIGH tiles turned out to fail MORE THAN ONCE** — watered correctly for many
> days, then one evening missed, unlike LOW's single-occurrence tiles. Each additional
> occurrence was found by re-running the 30-seed sweep after every fix (never declared
> done on the first clean result) — 3 tiles needed a second, independent rescue on a
> later day. **10 plant-rescue hands total, across 6 days.**
>
> **The mass sheep death needed a different mechanism**: `FEED` requires carrying wheat,
> unlike `WATER`. 4 new hands (day 28) each `PICKUP` wheat from the shed before
> proceeding — plus one `BUY_PRODUCT WHEAT 8` order, since the day's existing crew
> already drains the shed to zero by evening.
>
> **Final: 30-seed sweep, `plants_lost_unwatered=0` and `animals_lost_unfed=0` in all 12
> HIGH seeds** (was 12/12 nonzero on both counts). No new no-ops introduced — compared
> directly against the pristine agent, same seeds; several counts actually dropped.
> Timing re-verified after the new pipeline stages: worst turn 2.36ms local → 18.9ms at
> 8× derate, ~50× margin. LOW unaffected (still 0/18). 330 tests pass; `agent/` unchanged.
>
> **Both expert paths are now closed on the identical standard** — every one of 30
> sampled seeds passes the hard gate, except one pre-existing, unrelated LOW anomaly
> (seed 2, `alost=1`) that predates this whole plan and remains honestly flagged as open.

> ## ⚑⚑ W-3 CLOSED FOR LOW — checking the FULL rule-5 checklist found a SECOND forgotten-tile mechanism, scope-swept, and fixed (2026-08-21)
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md) §W-3
>
> **Safety logging first, per the user's approval to do W-3.** Both the inner exception
> guard and a previously-uncaught gap in the outer E279 expert-dispatch (which runs
> *before* the inner guard exists to catch it) now log unconditionally to stderr,
> matching `main.py`'s own rationale — a silent fallback is fine, an undebuggable one is
> not. **Decision: trust the decoded agent's own hardened fallback rather than wrapping
> it in `main.py`'s shell** — two unrelated codebases with nothing to reconcile.
>
> **Running rule 5's FULL checklist (not just plost/alost) found a second LOW-path
> defect the same session — proof that W-1's "closed" was a 4-seed hypothesis, not a
> finding (rule 7, again).** Seed 6 showed `plants_lost_unwatered=1` at a tile the (3,9)
> fix never touched.
>
> **Measured scope before patching blind, per explicit user direction.** 30-seed sweep
> (`bench_3094_scope_sweep.py`): **18 seeds select LOW, 12 select HIGH.** LOW has exactly
> **3 distinct forgotten tiles total** across all 18 (not a new one every time) —
> (3,9) [already fixed], (6,0), (0,3). **HIGH's defect, first found as "plost=8, one
> seed," turns out to be perfectly deterministic: the same 8 tiles die in all 12/12 HIGH
> seeds**, plus 1-2 seed-dependent extras — enumerable, not open-ended, the same
> fixable shape as everything closed here, just larger. Still deferred, per the user's
> explicit decision to handle it last.
>
> **Root-caused the two new LOW tiles — a different mechanism than (3,9).** Their raw
> trace carries no PLANT/WATER at all; `_weed_repair_action` assigns both *dynamically*
> to two different units in the same turn without controlling resolution order, so the
> WATER sometimes lands before the PLANT creates the tile and is wasted. A raw-trace edit
> could not have reached this. **Fixed with the same additive-hand pattern as (3,9)**
> (one extra `HIRE` per affected day, verified to land at the stated hand index without
> disturbing anything else) — generalized to a 3-entry table rather than duplicated code.
>
> **Caught and fixed a real cost in the fix itself before calling it done.** The first
> version had the new hands camp on repeated `WATER` while waiting for their target to
> exist — a genuine no-op every turn it fails, and the 30-seed no-op sweep caught it:
> mean `silent_no_ops` in LOW seeds jumped 3.7 → 22.7, fully attributable to the three
> waiting hands. Fixed by checking the tile's `kind` before acting (`WATER` only once it
> is really a `PLANT`, `PASS` otherwise) — no-ops back down to a mean of 1.5.
>
> **Final: `plants_lost_unwatered = 0` in all 18 LOW-expert seeds sampled** (was 4/18
> nonzero). Cost exactly **−$267/seed, every seed** — `fib(9) + fib(13)`, the two new
> hires' marginal costs, fully explained. 330 tests pass; `agent/` unchanged throughout.
>
> **HIGH remains untouched, by design — its own workstream, now much better scoped.**

> ## ⚑ W-2 CLOSED (2026-08-21) — the near-budget timing number was a GC-pause artifact, fixed with one line
>
> **Plan:** [`docs/plans/step3-adopt-public-agent.md`](plans/step3-adopt-public-agent.md) §W-2
>
> Widened the existing 4-seed timing sample to 12 (`docs/research/bench_3094_timing.py`,
> reusing `main.py`'s own canary methodology — wall-clock `agent()` itself, not just
> `interpreter()`). **First result looked genuinely concerning:** 6 of 12 seeds hit a single
> isolated turn spiking to 67–104ms — worst case **832.8ms of the 1,000ms budget at the 8×
> derate, only ~17% headroom.**
>
> **Root-caused before accepting it (rule 6).** Replaying the exact slow observation offline
> in a tight loop showed 0.9ms/call — the slowdown did not reproduce outside the live
> episode. Profiling pointed at `_copy_action`'s heavy `copy.deepcopy` use (~3,600 short-lived
> object copies/turn) — exactly the pattern that triggers CPython's periodic
> generation-2 garbage collection. **Confirmed with a direct A/B:** `gc.disable()` dropped
> the worst turn from 104.10ms to **1.50ms**, same order-of-magnitude drop in every other
> seed. This was a Python-runtime artifact, not a cost of the agent's own decision logic
> (already sub-millisecond throughout).
>
> **Shipped:** `gc.disable()` at the top of `main_3094_hardened.py`. Verified timing-only
> (health byte-identical to W-1c's numbers — plost=0, alost=0/1/0/0, money to the dollar).
> **Worst turn across all 12 seeds is now 1.54ms local → 12.3ms at 8× derate — ~80× margin**,
> up from ~17%. 330 tests pass.
>
> **What's still open, stated plainly:** the 8× derate itself remains unverified against
> real Kaggle hardware — the same standing gap this project already carries for `main.py`,
> unchanged by this work. What changed is the size of the number being derated.
>
> **Next: W-3 (safety hardening) or scope the HIGH-expert defect as its own workstream —
> not yet decided.**

> ## ⚑ PATH B ATTEMPTED (2026-08-21) — two sub-tries, both closed; the real lead is untried
>
> Approved by the user ("Yol B kurmaya başla onaylıyorum!"). **Rules check done first**
> (analysis doc §4's inserted box): could not read the literal rules text (JS-rendered,
> login-gated), but Kaggle's own CLI docs state the replay-download feature's intended use
> is *"scouting strategies or understanding the metagame"* — strong evidence, not a
> login-verified reading. Recommend the user do a final personal Rules-tab check before
> anything built this way is *submitted*.
>
> **Sub-attempt 1 — literal consensus-trace extraction: harder than expected, not
> completed.** Downloaded the 3094-notebook's own three source episodes and extracted
> each higher-scorer's action sequence. Whole-payload agreement (87.5% farmer / 67.8%
> market / 49.4% hands) fell to **7.9%** under a fair per-slot comparison — because the
> three episodes run on **three different seeds**, so pathfinding genuinely diverges
> turn to turn even under an identical strategy. Reconciled against the earlier
> (seemingly contradictory) finding that the reference-agents' frozen `_TRACE` performs
> well across our own seeds 7000–7003: that trace is engineered to be seed-tolerant at
> the field-plan level; reconstructing an equivalent one from raw human replays via
> majority vote is a harder problem, not pursued further.
>
> **Sub-attempt 2 — the crew-ramp shape the meta blueprint's own structure motivates,
> tested properly: decisive NO-GO, both shapes, both arms.**
> `docs/research/sim_crew_ramp.py`, 8 seeds. `ramp_gentle` (4→6→8→10, settles day 6):
> mirror −$244 (near-flat) but **`animals_lost_unfed=1`** — a real violation — and
> `pass` −$9,123. `ramp_fast` (settles day 3): loses both arms outright, mirror sd
> exploding to $6,745. **`hire_hands=10` flat from day 0 is now confirmed optimal
> against three independent shapes** — flat increases (`crew-ceiling.md`), flat
> decreases (`step2-layer-a-search.md`), and a day-indexed ramp (here).
>
> **What Path B's own motivating finding (§2's head-to-head inversion) actually points
> to, and this session has NOT yet tried: the market/SELL layer.** `closer_cleo` beat
> higher-banking siblings purely by reordering *when* sells happen; our own sell-timing
> work was measured under `pass`/mirror, which the same logic says cannot detect this —
> no opponent contests the market there. **Recommended next step, not started.**
>
> **Nothing shipped. `agent/` unchanged. 330 tests pass.**

> ## ⚑ CURRENT STATUS (2026-08-20) — a third measurement arm now exists, and it changes how every prior NO-GO should be read
>
> **Deliverable:** [`docs/analyzes/external-meta-analysis-2026-08-20.md`](analyzes/external-meta-analysis-2026-08-20.md)
> — the execution of `strategic_gap_analysis.md` §4.1, the last open item in that document.
> **No agent code, constant, or test changed. 330 tests pass.**
>
> **What is new.** The Kaggle reference-agents dataset turned out to be a **runnable 10-tier
> opponent ladder**, not a data refresh. Measured with the shipped `main.py` (engine 1.32.6,
> `townCenterSellInterval=24`, seeds 7000–7003, both seats):
>
> | | result |
> |---|---|
> | vs reference tiers 0–5 | **8–0 each** (we beat `rancher_rita` $47,205 to $24,942) |
> | vs reference tiers 6–9 (the shared public meta line) | **0–32**, $40,751 vs $125,435 |
> | our bank vs a do-nothing opponent | **$70,078** |
> | our bank vs the meta line | **$40,751** — on *byte-identical* unit production |
>
> **The consequence is methodological, not tactical.** 100% of that $20,232 swing is
> realized price (wool $5,287 → **$40**; melon's late units $212 → $4). Development rule 7
> names two arms, `pass` and mirror self-play, and **neither can contain an opponent that
> floods the shared market at top-agent volume.** Every NO-GO this project has recorded —
> strawberry (W2f), sheep ratios (P5-2), sell timing (P4), the crew ceiling (C-1/C-2) —
> was decided without observing a contested market, which is the condition that decides
> our live games (0W–12L vs opponents ≥$65k). **Those verdicts are not overturned; their
> arm is now known to be incomplete.**
>
> **Next step taken and completed, same day:**
> [`docs/plans/contested-market-benchmark.md`](plans/contested-market-benchmark.md) —
> **CLOSED in full (W-0, W-1, W-2a, W-2, W-2b).**
>
> - **W-0** — the ladder is now a standing third measurement arm, routine pair
>   `broker_bea` + `rancher_rita`.
> - **W-1** (`bench_idle_audit.py`) — the 35–39% PASS rate is "task-starved," with
>   **exactly 0 silent no-ops** across three full episodes. That is CLAUDE.md rule 3's
>   named highest-value health check, asked for since the project's founding rules and
>   run for real here for the first time. It is clean.
> - **W-2a** (`bench_starvation_breakdown.py`) — **corrected one of W-1's own readings**
>   (`A_NOTHING_TO_DO = 0` was a `scan_tasks` artifact, not a finding) and narrowed the
>   cause to a single constant: **100% of idle unit-turns are plant-gated, and 76.6% of
>   those refusals are `hour > _LAST_PLANTING_HOUR (=9)` alone.** The crop-tile and
>   water-flow caps barely bind (1.2%, 4.2%).
> - **W-2** (`sim_w2_planting_window.py`) — built and measured the fix. Sweep 9/12/15/18/21,
>   8 seeds, both arms, control reproducing the baseline **to the dollar**. **Decisive
>   NO-GO: −11.8% / −44.0% / −60.7% / −67.8% mirror, monotonic, both arms agreeing in
>   sign** — *while the mechanism worked exactly as designed* (idle 36.5% → 18.6%,
>   plantings 139 → 244). Even the least-bad cell more than doubles mirror sd and drops
>   the worst seed to $25,122, failing W2g's distribution clause on its own.
> - **W-2b** (`sim_w2_planting_window_why.py`) — attribution: the extra watering (+60%)
>   displaces the whole animal-husbandry tier (FEED, CARE, COLLECT_FERTILIZER all −53%,
>   peak herd 10 → 8/6), so the crew produces **wheat, the cheapest good in the game**,
>   instead of milk (−47%) and wool (−88%). A value swap, not a capacity gain.
>
> **Settled: the 35–39% idle rate is not a defect — it is a correctly-tuned constraint,
> now measured in both directions.** `_LAST_PLANTING_HOUR = 9` was a Phase 3 value resting
> on a premise Phase 4 removed (git-verified) and had never been re-derived; it was right
> to challenge, and it survives. Its comment in `agent/routing.py` now carries the dated
> correction, the full evidence table, the mechanism, and an explicit "do not re-sweep"
> (comment-only change; **no behaviour change, 330 tests pass**).
>
> **Recorded but NOT started** (plan §4.6): a *smaller* crew (a cost reduction, untouched
> by W-2 and distinct from C-1/C-2's rejected increases); afternoon logistics work that
> does not add next-day watering load; the meta line's crew-ramp shape.

> ## ⚑ THE STRATEGIC FINDING (2026-08-20) — we are at a local optimum, and it is measured
>
> **Deliverable:** [`docs/analyzes/local-optimum-analysis-2026-08-20.md`](analyzes/local-optimum-analysis-2026-08-20.md)
>
> Prompted by the user asking why ~20 experiments produced one shipped constant. **The
> answer is that six axes have now been swept, several in both directions, and every
> result was negative — the definition of a local optimum.** At a local optimum, further
> one-factor tests have zero prior, not a bad one.
>
> **Proved with a number, not asserted.** The first factorial experiment in this project's
> history (`sim_j1_wheat_strawberry_factorial.py`, wheat tiles × strawberry, 3 seeds, both
> arms): wheat alone −$5,299, strawberry alone −$2,612, additive prediction −$7,911,
> **actual joint −$27,132 → interaction −$19,221, i.e. 41% of the whole baseline bank**,
> and it flips to **+$7,610** at another cell. **When the interaction exceeds both main
> effects combined, single-factor results cannot predict joint outcomes** — and every prior
> NO-GO was measured with the other five axes pinned.
>
> **One factorial found a structural deadlock twenty sweeps could not.** `wheat=0` gave
> peak herd of *exactly* 0.0 on every seed. Cause (`sim_j1_feed_supply_trace.py`): one
> guard, `routing._wheat_topup_order`'s `if herd == 0: return None`. **The farm cannot buy
> feed until it owns an animal, and cannot buy an animal until feed exists.** Grown wheat
> is the only bootstrap — so `_WHEAT_TILES` is not a crop allocation, it is the foundation
> of the entire animal revenue engine, and the strawberry question was blocked behind the
> **feed pipeline**, not behind crew throughput where two weeks were spent looking.
>
> **A recorded figure is materially wrong.** Strawberry is recorded everywhere as costing
> −$8,158 to −$24,204. Measured now at 16 tiles: **−$2,612** shipped substrate, **+$346**
> on the bootstrap-corrected substrate. 3 seeds, scoping-grade, still costs 1 animal — but
> **do not cite the recorded range again without re-derivation.**
>
> **The path (analysis §6), in dependency order:** (1) **unpin the plumbing** — the feed
> bootstrap deadlock, `_FEED_TOPUP_MONEY_FRACTION`/`_FEED_TOPUP_LAST_DAY`, and 10-slot
> queue contention are not strategy bets but constraints that make a whole region of
> portfolio space unreachable; (2) **replace one-factor sweeps with an offline joint search
> over Layer A's ~8 constants** — affordable per `CLAUDE.md`'s own Runtime Constraints, and
> explicitly *not* the rejected in-game Layer C planner; (3) **validate on the reference
> ladder**, not `pass`/mirror alone.
>
> **Nothing shipped. No agent behaviour changed. 330 tests pass.**

> ## ⚑ STEP 1 EXECUTED AND CLOSED (2026-08-20) — the blocker was none of the three we listed
>
> **Plan:** [`docs/plans/step1-unpin-plumbing.md`](plans/step1-unpin-plumbing.md)
>
> All three suspected plumbing blockers were built as togglable substrates
> (`sim_s1_plumbing.py`) and measured **crossed with the portfolio**, per the analysis's own
> method commitment. 3 seeds, both arms, mirror decisive.
>
> | blocker | verdict |
> |---|---|
> | **Q** — 10-slot market queue truncation | **INERT.** `B+C+Q` byte-identical to `B+C` everywhere. Truncation fires **6–10 times per episode**, not per turn. Closed for the third and final time. |
> | **C** — feed-purchase caps (0.25 / day 21) | **Real, biggest mechanical move in weeks — herd 9.3 → 11.7 — but does not pay.** mirror **+$1,045**, `pass` **−$2,005**. **Rule 7's sign-disagreement clause fires**, and the mirror gain is inside the 8-seed baseline sd. Held, not shipped. |
> | **B** — feed bootstrap deadlock (`if herd == 0`) | **Real but only binds at `wheat = 0`**, which nothing wants. −$1,199 at usable portfolios. Recorded as a latent defect. |
>
> **The result that matters: the portfolio did not move by one tile.** Every shifted cell
> realized `peak_straw = 2.0` against an ask of 8, identically on all four substrates —
> **so the feed plumbing was never what pinned the portfolio.**
>
> **Rule 6 applied to that exact-2.0 produced the real finding (S-1b).** Instrumenting the
> live `_seed_orders`: **16 strawberry seeds are bought per episode and ~2 are ever planted.
> BUDGET-limited fires 0 times — money was never the constraint.** The seeds sit unplanted,
> and `_seed_orders`' own `have` count treats them as satisfying the target, so buying stops.
>
> **Mechanism — `agent/routing.py::_plant_crop` awards each scarce planting slot to the
> largest ABSOLUTE deficit.** With MELON at 15 and STRAWBERRY at 8, melon's deficit exceeds
> strawberry's from day 0 and stays there, so strawberry is never planted and its deficit
> never shrinks. **Absolute-deficit-first structurally starves the crop with the smallest
> target.** Its docstring claims *"largest **proportional** deficit … interleaves crops"* —
> **the code computes absolute.** Documented and implemented behaviour differ on exactly
> this question.
>
> **This reframes five prior NO-GOs:** strawberry's small allocations were *never planted*
> (lost the deficit race) while the large ones *displaced melon and wheat* — two different
> mechanisms, both recorded as "strawberry loses".
>
> **S-2 executed, same day — NO-GO, and the 3-seed reading did not survive to 8.**
> `sim_s2_planting_priority.py` crossed the priority rule (absolute vs the docstring's own
> claimed proportional) with the portfolio. **At 3 seeds, `proportional`/shipped (straw
> untouched) looked like a clean win in both arms with lower sd** (mirror $47,128 →
> $51,579, `pass` $65,558 → $69,119). **At 8 seeds it reverses**: mirror $48,274 (−$1,560),
> sd **$2,814 → $7,807**, worst seed **$43,898 → $28,598** — below the baseline's own
> worst, in both arms. W2g's distribution clause exists for exactly this. The control cell
> still reproduced the recorded baseline to the dollar, so the harness was never in
> question — the exciting 3-seed reading was small-sample luck.
>
> **A second thing 3 seeds missed, unrelated to the priority rule:** the `shifted`
> portfolio (wheat=8, straw=8) itself — the identical cell S-1's 3-seed run certified
> CLEAN — shows `animals_lost_unfed=3` at 8 seeds under the shipped rule. **The defect was
> present in 5 of the 8 seeds the 3-seed scoping never sampled.**
>
> **What survives:** `peak_straw` moves 2.0 → 5.0 at both 3 and 8 seeds, confirming S-1b's
> mechanism is real. The interaction term is still large at 8 seeds (+$10,820, even larger
> than at 3), so the local-optimum analysis's central claim holds — **the specific fix
> just does not pay, and is not shipped.**
>
> **Recorded, not scheduled:** the `shifted` portfolio needs its own health investigation
> before any future plan uses it as a baseline.

> ## ⚑ S-3 / S-3b EXECUTED (2026-08-20) — the targeted fix works, and still loses, decisively
>
> At the user's direction ("onaylıyorum tasarla"), designed and measured a **narrower** fix
> than S-2's rejected global rule: leave wheat/carrot/melon's competition completely
> untouched, and reserve a small, bounded number of daily planting slots for STRAWBERRY
> specifically.
>
> **S-3, on the (already-known-defective) `shifted` test portfolio, 8 seeds:** the fix
> works exactly as designed. Every reserve level ≥1 reaches the full strawberry ask (8
> tiles), gains **$4,400–$6,740 mirror**, and **cures an `animals_lost_unfed=3` defect**
> that S-2 found in the control cell. On its own terms this was the strongest result of
> the whole investigation.
>
> **S-3b — the test that actually decides it: the same reservation, layered on the
> UNMODIFIED shipped portfolio (wheat=16), vs the real shipped baseline. Decisive NO-GO.**
> Every cell **loses in the `pass` arm** (−$6,323 to −$15,415) — the arm that normally
> flatters candidates. **Two cells carry severe hard-gate violations,
> `animals_lost_unfed = 7 and 17`**, an order of magnitude past anything else measured in
> this project. The one cell with a nominal mirror gain does it by crashing its worst seed
> **$12,097 below the baseline's own worst**.
>
> **Mechanism: every cell drops peak melon from 12.0 tiles to 5–7.** Reserving any planting
> throughput for strawberry comes almost entirely out of melon — the second-highest-value
> line in the shipped portfolio — not out of idle capacity, because none exists (crew is
> saturated through hour 9, `contested-market-benchmark.md`).
>
> **The strawberry-planting line is closed for a third, independently confirmed reason:**
> (1) silent starvation — S-1b, now fixed; (2) melon/wheat displacement at scale — the
> original 5/8/15/25/40-tile sweep; (3) **melon cannibalization even at a small, correctly
> targeted allocation — S-3b.** `CLAUDE.md`'s standing note — *"the prize is real and we
> cannot currently reach it — it needs Layer B throughput, not a Layer A constant"* — is
> confirmed by an independent path: real Layer B throughput was supplied, and it still does
> not reach. The open, unstarted question this investigation leaves behind: **why melon
> specifically yields, and not wheat or carrot.**
>
> **Nothing shipped. `agent/` unchanged. 330 tests pass.**

> ## ⚑ STEP 2 EXECUTED (2026-08-20) — the systematic search found no new winner, and that is itself the answer
>
> **Plan:** [`docs/plans/step2-layer-a-search.md`](plans/step2-layer-a-search.md). Live
> ladder check: both shipped submissions **dropped** since last check (575.0→**569.4**,
> 600.2→**594.3**) — likely settling noise, but neither has shown a rating gain yet.
>
> At a strategic checkpoint ("muhtemelen bir şeyler yanlış gidiyor... birileri bizden çok
> daha iyi optimizasyonlar yapıyor"), built and ran **the first systematic joint search
> this project has done** — coordinate descent over 5 Layer A constants together (wheat
> tiles, melon tiles, cow target, sheep target, hire_hands), replacing the one-factor
> testing this session's own local-optimum analysis diagnosed as blind here.
>
> **Result: no new winner.** The descent converged on exactly one accepted change
> (`sheep_target` 2→4) and it is **not new** — full 8-seed/both-arm verification reproduces
> `docs/plans/priority-5/sheep-allocation.md`'s P5-2 result **to the dollar**
> (mirror +$447, `pass` −$1,364, `alost=3` — already diagnosed there as the shipped feed
> gate's double-spend wearing a portfolio costume, and closed). Every other axis's
> alternatives underperformed or failed health at the screen. `cow_target` was **exactly
> flat** at 12/16/20 — the ask isn't binding, something else caps the realized herd.
>
> **A previously-open item is now closed: a smaller crew, decisively NO-GO both
> directions.** `contested-market-benchmark.md` §4.6 flagged this as untested; measured
> here at hire_hands 8 and 6, 8 seeds, both arms: **both lose money and both introduce
> severe hard-gate violations** (`animals_lost_unfed` 8–19 — comparable to
> `crew-ceiling.md`'s worst *increase*-direction failures, now confirmed in the *decrease*
> direction too). `hire_hands = 10` is bracketed as correct from both sides.
>
> **What this means:** a method built specifically to escape the local-optimum blindness
> re-derived an already-known dead end and closed one open question, rather than finding
> something new. That is a real, decision-relevant negative — the shipped point is
> confirmed near-optimal for these five constants at these tested values. It does not rule
> out a wider/continuous search, axes not tried here (melon posture thresholds, sell
> timing), or a structurally different lever (§9's melon-cannibalization mechanism —
> **why melon specifically absorbs displacement remains the one open, unstarted
> question** from this whole investigation).
>
> **Nothing shipped. `agent/` unchanged. 330 tests pass.**
>
> **Boundaries that hold** (analysis §11): we do **not** copy the meta line — its embedded
> action trace is excluded from the dataset's MIT grant *and* §6 of the gap analysis already
> rejects copying a static blueprint; `CLAUDE.md`'s ban on predictive opponent modelling
> stands; the retired numbered priority list stays retired. And per external testimony
> (analysis §8), a rank-9 competitor plateaued below 3000 while going **83–5 with a
> +$14,196 mean margin** — **bank gap is not rating gap.**
>
> **Also live:** submission `55632617` (2026-08-19), still maturing on the ladder.

> ## ✔ PRIORITY 2 CLOSED (2026-08-19) -- strawberry line is NO-GO; the safety mechanisms it drove ship on their own merits
>
> **MERGED to `master` 2026-08-19** — fast-forward `45056c6` → `3cfa5a8`, 46 files,
> 330 tests pass on `master`. (Branch `priority2-strawberry-portfolio` retained.)
> Shipped: `_count_plants_lost` telemetry fix, W2a (WATER-tier urgency triage), W2b
> (crop-weighted + same-day water-flow cap), a need-based hire-reserve/feed-reserve
> mechanism, W2d (need-based land deferral), W2g (corrected `_market_orders` docstring --
> documentation only, ordering unchanged), and W2f-0 (ongoing-crop planting-cutoff fix).
> **330 tests pass.**
>
> **The strawberry line is closed, NO-GO, decisively measured.** W2f screened
> `sim_strawberry_portfolio.py`'s existing `ROUND2` candidates at 3 seeds: additive
> funding (`S5 add`/`S8 add`) never planted a single strawberry tile once land/crew were
> already saturated by the baseline's own crops (confirms the known finding), and
> melon-displacement (`S8 <- melon(7)`, `S15 <- melon(0)`) was catastrophic -- large money
> loss **and** hard-gate violations (`plants_lost_unwatered=12`, `animals_lost_unfed=3`) in
> both arms. The sole survivor, `S5 no carrot` (carrot-displacing, the smallest and most
> cash-conservative allocation in the sweep), was promoted to the full 8-seed test:
>
> | | mean | sd | worst seed | health |
> |---|---|---|---|---|
> | baseline, mirror | $49,834 | $3,311 | $43,898 | 0/0 |
> | S5 no carrot, mirror | $44,789 (−$5,045) | $8,847 | $29,829 | 0/0 |
> | baseline, pass | $68,221 | $4,874 | $61,852 | 0/0 |
> | S5 no carrot, pass | $64,960 (−$3,261) | $5,472 | $51,432 | 0/0 |
>
> **Fully health-clean (0 losses of any kind across all 16 episodes) but loses money in
> both arms**, mirror's loss exceeding baseline's own sd and mirror variance more than
> doubling -- fails every clause of the GO bar (beat baseline; sd ≤ $5,000; worst seed
> ≥ $40,000). Two seeds (2 and 6) account for essentially the entire loss and variance
> increase; three of eight seeds actually beat baseline outright. **This result used the
> corrected planting cutoff (W2f-0)** -- every strawberry number before 2026-08-19 in this
> project's history ran with a defect that under-planted strawberry's true production
> window, so this is the first strawberry measurement not biased pessimistic, and it still
> loses. Full account: `docs/plans/priority-2-w2f-strawberry-sweep.md`'s W2f-1/W2f-2 result
> boxes; `docs/project_log.md`'s `[2026-08-19 08:00:00]` entry.
>
> **W2e's redesign is moot** -- its whole justification was conditional on a strawberry
> portfolio shipping, which will not happen. D2's residual `animals_lost_unfed` (measured
> at S15, an allocation now known to never ship) is closed as a non-issue rather than left
> open.
>
> **What ships:** W2a, W2b, W2d, W2g, and W2f-0 are all independently verified, closed, and
> ahead of the live submission on the decisive arm -- `pass` $68,221 (`master`: $70,915,
> −$2,694, inside `master`'s own $3,473 sd), `mirror` $49,834 at sd $3,311, worst seed
> $43,898 (the pre-merge `master`: $49,212 at sd **$14,132**, worst seed **$30,926** --
> it collapsed to ~$31k on 3 of 8 mirror seeds). **MERGED to `master` 2026-08-19**
> (fast-forward `45056c6` → `3cfa5a8`, 46 files, 330 tests pass on `master`). Nothing
> further is gated on strawberry.
>
> **Priority 3 (opening sequence) is now CLOSED — decisively, faster than expected.** Plan:
> `docs/plans/priority-3/opening-sequence.md`. Verified before planning that ~80% was
> already settled (crew ramp dead — measured 2026-08-15, `hire flat 12/14` byte-identical
> to 10, "top agents ramp" was a peak-vs-mean misreading, they hire 8.8/day vs. our 9.9;
> land deferral mostly closed — blanket day-7 reverted as W2d, `LAND_TARGET_QUADRANTS = 3`
> measured and loses). **P3-1 (`= 1` vs. shipped `= 2`) ran 2026-08-19: decisive NO-GO.**
> `animals_lost_unfed = 22` across 8 seeds in **both** arms (every seed lost 2–5 animals),
> mirror money −$2,833 with sd more than tripling ($3,311 → $11,238) and worst seed
> dropping $18,136, `pass` money −$6,660. `peak_used` pins at exactly 25 (a single
> quadrant) vs. `= 2`'s 37 — capping to 25 tiles clips **load-bearing** capacity, not idle
> margin as the earlier utilization finding might have suggested in isolation. **The land
> axis is now fully swept in both directions (1 loses decisively, 3 loses, 2 is the
> confirmed optimum) — no further land-target work is warranted.**
> `agent/constants.py`'s `LAND_TARGET_QUADRANTS` evidence block extended with this result.
>
> **P3-2 (multi-turn HIRE spikes) also ran 2026-08-19, at the user's request to close
> Priority 3 fully: implemented, measured, and reverted.** `_hire_spike_orders` fired
> under the exact condition `_can_plant` uses to refuse further planting
> (`_growing_tile_weight >= n_units × _CROP_TILES_PER_UNIT`) — 8 seeds, both arms, result
> **byte-identical to control in every figure**, `peak_used` pinned at 37 with or without
> the spike, and `spikes=[0]×8` in both arms: the mechanism never fired. Traced why
> (`sim_priority3_p32_trigger_trace.py`) rather than accepting the null result at face
> value: the trigger came within 1 unit of firing on exactly 1 of 30 days, and even then
> was blocked by the same early-game cash scarcity W2d already diagnosed — every other day
> ran 14–44 units of slack. **This refutes the working hypothesis behind P3-2 itself:
> `_CROP_TILES_PER_UNIT` was never the mechanism producing the 37-tile plateau.** That
> figure (plants + structures) is a natural equilibrium of crop targets, per-crop planting
> cutoffs, and replant-cycle timing — not a crew ceiling more hands could relieve. (P3-1's
> catastrophic result at `= 1` is not in tension with this: that failure was animal
> structures losing physical *area*, not crew throughput — two different constraints.)
> Reverted rather than kept as insurance (unlike W2a/W2b, which protect a still-live S15
> stress scenario): with Priority 2 closed and P3-1 done, there is no live scenario left
> for this trigger to ever fire in. `git checkout` restored all four touched files to
> `d5f27d2` exactly; 330 tests pass.
>
> **Priority 3 is CLOSED, in full, both halves.** No further work is warranted here without
> a change elsewhere that makes crew throughput — rather than targets, cutoffs, or land
> area — the actual binding constraint.
>
> **Priority 4 (sell timing) is CLOSED, no code shipped.** Shop-phase alignment (P4-2) is
> NO-GO on arithmetic (<$500/season mistiming cost, mirror). Floor-activation timing
> (P4-3) was superseded by the liquidation-day finding below rather than run separately.
> **Liquidation-day sweep (P4-4) briefly shipped `LIQUIDATION_DAY = 22` on a measurement
> that did not reproduce — found and reverted the same session.** A `dataclasses.replace`
> planning-pass harness looked self-consistent but was not equivalent to genuinely
> changing the constant in mirror self-play; corrected (monkeypatch the module attribute
> directly, verified to the dollar per seed) result is +$145 (22) / +$111 (27) against an
> 8-seed mirror sd of ~$3,300–3,500 — noise, not a finding, and 22's own worst seed was
> *below* the unmodified baseline's. `LIQUIDATION_DAY` reverted to 25. Full account:
> `docs/plans/priority-4/sell-timing.md`, `docs/research/simulation-results-sell-timing.md`.
>
> **Priority 5 (sheep allocation) CLOSED, 2026-08-20, no code shipped — Open Question 9
> answered.** Unlike Priorities 2–4, the premise survived: cow/sheep split was genuinely
> unmeasured at the current herd size (~10 vs. the 5–6 the last measurement used). It is
> now measured, decisively, and the shipped **2 sheep / 16 cow split is confirmed
> correct.**
>
> **P5-1** found and characterized a real mechanism: the feed gate
> (`feedable_herd_growth`) is spent once per *species* per turn, not once per turn (2
> over-approval events/season/seed at shipped targets, 0 animal losses from them — benign
> at this scale). A correction was implemented, measured in both directions (mirror
> −$2,181, `pass` −$3,310, worst-seed regression), found to lose, and reverted via
> `git checkout` — `agent/routing.py` is back to shipped, byte-identical.
>
> **P5-2's ratio sweep (2/4/6/8 sheep, 8 seeds, both arms) is what closes the question,
> and it disagrees by substrate for an informative reason.** Under the real **shipped**
> feed gate, sheep>2 looks like a mirror win (+$447) but produces `animals_lost_unfed = 3`
> in the `pass` arm on every single cell — a deterministic hard-gate violation,
> disqualifying regardless of mirror. Under the **corrected** gate (kept only as a
> controlled research substrate, never shipped), the hard gate holds throughout but the
> mirror "win" evaporates (flat to −$263) — composition data shows the shipped-gate herd
> was *growing* at sheep≥4 (exploiting the double-spend) while the corrected-gate herd
> stays flat and genuinely trades cows for sheep ~1:1, for no net gain. **The apparent win
> was the feed-gate defect wearing a portfolio costume.** Phase 2b (cow-target axis) and
> P5-3 (sheep start day) were both conditional on the sheep sweep moving; it did not, so
> neither ran. Full account: `docs/plans/priority-5/sheep-allocation.md`.
>
---

> ## ⬤ SUBMITTED 2026-08-19, AND THE ROADMAP IS RE-SCOPED
>
> **`55632617` is live** — the first submission in seven days, and the first carrying the
> variance-reduction work. Bundle rebuilt from the working tree (66.2 KiB, `__pycache__`
> excluded — the previous bundle shipped stale bytecode), validated against CLAUDE.md rule
> 5's full checklist from a neutral directory: self-containment test confirmed
> non-vacuous, `env.run` vs `random` and `starter` both `DONE`, **$69,077 vs starter's
> $3,418** against the $25,000 gate, worst turn **2.95 ms** of 1,000 ms, 330 tests pass,
> and all ten bundled files byte-identical to the working tree.
>
> **What it carries that `55469512` did not:** `ANIMAL_FETCHERS = 2`, W2a/W2b (watering
> safety), W2d (need-based land deferral), the need-based hire/feed reserve, W2f-0
> (planting-cutoff fix), and the `_count_plants_lost` telemetry fix. Measured effect,
> 8 seeds:
>
> | | `pass` | `mirror` | mirror sd | mirror worst |
> |---|---|---|---|---|
> | `55469512` (was live) | $70,915 | $49,212 | **$14,132** | **$30,926** |
> | **`55632617` (now live)** | $68,221 | $49,834 | **$3,311** | **$43,898** |
>
> **Mirror sd cut 4.3×, worst seed up $12,972**, at a slightly higher mirror mean — which
> is what an Elo-like rating indifferent to coin margin should reward. **Whether that
> converts into rating is unverified** and only becomes answerable as `55632617`
> accumulates episodes; do not record it as a rating gain before then.
>
> **The gap-analysis priority list is RETIRED — see
> `docs/plans/roadmap-retrospective-2026-08-20.md`.** Five priorities closed at ~$750
> shipped, and the retrospective traces why: a coupled bundle was decomposed into
> independent priorities and each tested alone; a prerequisite (Priority 6) was ranked
> below what it gates; Priorities 2 and 3 each closed by citing the other's closure; and
> **`hire_hands > 10` was never actually measured** — "flat 12/14 byte-identical to 10"
> happened because `_hire_orders` caps at `MAX_MARKET_ORDERS_PER_TURN = 10`, so both
> candidates were the control. The *evidence base* (`ladder-performance-analysis-55469512.md`,
> `competitor-strategy-analysis.md`) is retained and still cited; only the numbered list
> and its ordering are retired.
>
> **`docs/plans/priority-3-reopened/crew-ceiling.md` — CLOSED, 2026-08-20. C-0/C-1/C-2 all
> done. Decisive NO-GO across every tested mechanism; no code shipped.**
>
> **C-0** built and validated an ungated multi-turn HIRE substrate (monkeypatching
> `routing._hire_orders`, following the P4-4/P5 pattern) — all three done-when checks
> passed, including an assertion that would have failed loudly had two candidates come
> back identical (they did not).
>
> **C-1 (flat crew 10/12/14/16) — NO-GO, with a new safety finding.** 12: −60% mirror
> money **and** `plants_lost_unwatered = 112`/8 seeds; 14: −79%; 16: total bankruptcy ($0,
> all 8 seeds). Traced: an ungated *everyday* ask above 10 craters opening cash to $0 for
> a sustained multi-day stretch, during which the crew cannot hire even one hand, so
> tiles planted before the crater are abandoned and turn to `WEED`. Zero queue truncation
> — a pure cash-cost effect.
>
> **C-2 (three day-indexed spikes: days 0–2, 2–4, 15–17, all target 14) — NO-GO on every
> candidate, three distinct mechanisms.** d0–2: same cash crater as C-1 (plost=48, money
> hits exactly $0 in all 8 seeds). d2–4: delaying past day 0 *attenuates but does not
> eliminate* the crater (plost=31, mirror sd explodes to $15,002). d15–17: cash is
> abundant (min $11k–13k in-window) so plost=0, but a **new** mechanism appears —
> `alost=6`, from colliding with `_STEADY_STATE_DAY`'s portfolio transition (sheep target
> activates, carrot drops out) at the same moment as the hiring spike. `pass` arm is
> markedly more forgiving throughout — mirror is decisive per rule 7, and the `pass`
> numbers do not change the verdict.
>
> **The crew-ceiling investigation is closed on real evidence, not a default.**
> `hire_hands = 10` is now the winner of five independently-designed challenges (a
> permanent lift at three levels, plus three spike placements spanning early/delayed/
> mid-season), not a value that survived because nothing better was tried. Both documents
> that had cited the invalid 2026-08-15 byte-identical result —
> `docs/plans/priority-3/opening-sequence.md` §2.1 and `CLAUDE.md`'s Action economy
> section — corrected in place to state the real mechanism. C-3 (strawberry re-test) does
> not proceed; its precondition was never met. Priority 6 folded into this plan and
> confirmed moot (zero queue-truncation events across 128 combined C-1/C-2 episodes).
> Priority 7 (Layer C) stays dead.
>
> **Next: check `55632617`'s score**, or move to a different axis of the retired gap
> analysis's evidence base. The crew line is fully closed and should not be revisited
> without a materially different mechanism than the five already tested.

---

> **Do not**: reopen the strawberry line without a materially different funding mechanism
> than additive or melon-displacement (both eliminated) or a materially different
> allocation shape than carrot-displacing S5 (the smallest, safest allocation already
> lost); relax `animals_lost_unfed == 0` (attempted three times across this work item, all
> reverted); reuse `simulation-results-strawberry-portfolio.md`'s pre-2026-08-19
> `plants_lost` or money figures (measured through the broken counter and/or the wrong
> planting cutoff, both now fixed and both biased pessimistic in different ways); or
> restore `master`'s market-queue ordering to chase its mean (W2g: it reintroduces a
> 3-of-8-seed mirror collapse).
---

> ## ✔ MERGED, REBUILT, AND SUBMITTED — repository, `master`, and the live ladder agree
>
> **`phase-4c-feed-gate-topup` was merged to `master` 2026-08-13.** `submission.tar.gz`
> was rebuilt from the merged tree (105,741 bytes, ~103 KiB) and validated the same way
> as every prior bundle: self-containment from a neutral working directory (`import
> agent` fails first, so the test isn't vacuous), `env.run()` smoke tests for both
> `random` and `starter` against the extracted `main.py`, both `DONE`, health checklist
> clean (0 no-ops, 0 plant/animal losses, 0 shed discards, worst turn 19.5 ms against the
> 1,000 ms `actTimeout`).
>
> **The developer has since submitted it.** `kaggle competitions submissions` confirms
> three submissions, all `COMPLETE`:
>
> | submission | date | portfolio | public score |
> |---|---|---|---|
> | `55434445` | 2026-08-11 | geese-centric (pre-Phase 4b) | 509.3 |
> | `55444516` | 2026-08-12 | cows (Phase 4b) | 592.6 |
> | **`55469512`** | **2026-08-13** | **cows + feed top-up (Phase 4c) — current** | **589.2** |
>
> **What is live, what is in the repository, and what is built now agree** — no
> outstanding gap between `master` and the ladder. (Public score is the ladder's own
> metric, not this project's local acceptance mean; the two measure different things and
> are not compared here.)

## ✔ Priority 1 IMPLEMENTED: `ANIMAL_FETCHERS` set to 2 (2026-08-16)
- **Bottleneck lifted**: Replaced hardcoded single animal fetcher logic with `constants.ANIMAL_FETCHERS = 2`.
- **Validation**: Simulation showed placement backlog dropped from ~212 to ~156 turns, saving ~100 wasted turns of productivity during the mid-game peak scale-up. Peak herd grew slightly (10.0 to 10.5).
- **Economic Impact**: In mirror matches, this yields a solid ~$750 gain in endgame money, matching or exceeding prior baseline. Tested fully with zero safety regressions (no dropped primary assignments).
- **Artifact**: Full analysis at `docs/research/simulation-results-animal-fetchers.md`. Currently on branch `priority1-animal-fetchers`.

## ✔ ENGINE VERSION GAP CLOSED (2026-08-15) — local now matches live

**`kaggle-environments` 1.32.6 installed and `pyproject.toml` pinned to `==1.32.6`.**
The prior 1.32.4→1.32.6 gap contained four behavioural changes, all now migrated:

| # | change | status |
|---|---|---|
| 1 | shop unlock **with replacement** (`MAX_SHOP_INSTANCES = 8`) | `constants.py` updated, tests pass |
| 2 | `TOWN_CENTER_DEMAND_SCHEDULE` **deleted** — flat 1/interval | `constants.py`, `market.py` updated |
| 3 | `townCenterSellInterval` default **12 → 24** | `constants.py` corrected; local defaults now match live |
| 4 | `PLACE` resolves **before** `LOCKED` guard | documented; no agent code change needed |

**Melon absorption is ~30 units/season (not ~70).** `_MELON_TILES = 15` stands — cutting
tiles loses money because melon's early-sale revenue funds the animal operation.
Full migration record: `docs/architecture/engine-version-migration-1.32.4-to-1.32.6.md`.

**Melon fertilization — REJECT, and free capacity would not help.**
Melon reaches its `max_yield` cap **during day 10** unfertilized and `HARVEST` is illegal
until age 10, so fertilizer buys **+0 units** (verified against 112 live melon tiles).
Measured anyway: **−$6,811 mirror (1/8 seeds) / −$18,634 vs `pass`, with 8 animals
starved** — not null but actively harmful.

## ✔ ALL THREE COMPETITOR-DERIVED GAPS TESTED AND REJECTED (2026-08-15) — planning pass, no code changed

**Full evidence: `docs/research/simulation-results-strawberry-portfolio.md`; script
`docs/research/sim_strawberry_portfolio.py`.** Config: `townCenterSellInterval: 24`,
shipped `portfolio.decide` with only `crop_targets`/`hire_hands` rewritten, both arms,
round 2 at 8 seeds. **`agent/portfolio.py` and `agent/routing.py` are unmodified.**

| gap | verdict | mirror (decisive) |
|---|---|---|
| **strawberry into `_crop_targets`** | **REJECT** as a Layer A change | every allocation **−$8,158 to −$24,204**, best 1/8 seeds, **32–240 plants lost** |
| **`FERTILIZE` tier** | **REJECT** (inert) | **byte-identical, +$0** — no ongoing crops exist to fertilize |
| **hire ramp / raise `_HIRE_HANDS`** | **REJECT**, premise was wrong | `>10` **structurally unreachable**; every downward ramp lost |

**The strawberry market case is NOT refuted — our crew simply cannot service it.**
Strawberry still ends at $295–314 even when we plant 25 tiles. Two shipping-code gates
bind first, both diagnosed rather than just reported:
1. **Same-day watering.** A tile planted and not watered that day is a `WEED` next morning
   (rule 3), and all planting is confined to hours 0–9 — the window measured at **96.4%
   crew utilisation**. The 54.6% afternoon idle arrives too late to help.
2. **The 10-slot market queue.** `_market_orders` builds `land → animals → seeds → wheat
   top-up → sells` and truncates from the end, so a fourth `BUY_SEED` order pushes §6.9's
   wheat top-up out of the budget — **a crop-target addition silently disables a feed
   mechanism**, and the herd falls 10.0 → 7.6.

**Three corrections to the 2026-08-14 competitor analysis, from this pass's own measurement:**
- **`hire_hands > 10` is unreachable, not untuned.** `_hire_orders` fires only at hour 0
  and caps at 10; flat 12/14 were byte-identical to baseline. Worse, the premise was a
  **peak-vs-mean misreading** — hands reset nightly, so the field's `peak_crew 14` is a
  one-day spike. On mean hands/day the top band is **8.8** and **we are 9.9**: we already
  hire more. 14 hands would cost **$29,580/season**, 58% of our output.
- **Carrot is not harmful.** `no carrot only` measured **−$6,915**. The `−0.373`
  correlation is confounded — `starter` is a single-tile carrot loop, so carrot-planting
  proxies for weak agents. **Only the control candidate caught this**; a sweep without it
  would have cut carrot on a spurious signal.
- **A second live-vs-local engine divergence found.** The installed engine unlocks shops
  **without replacement** (always 8 distinct → strawberry always exactly 4 slots); **live
  draws WITH replacement — 12 of 12 replays contain duplicates**, giving strawberry **2–6
  slots (12–36 units/day, not 24)**. Local sim cannot produce the downside case at all.
  Same shape as the `townCenterSellInterval` error. **Any future simulation of a
  shop-served good must patch this**; only melon and fertilizer are immune.
  `CLAUDE.md`'s absorption table now carries both warnings.

**`CLAUDE.md`'s strawberry reasoning is corrected** (rule 9's fifth instance): the "~$480,
a trap" line valued 4 units at the **$120 base** when strawberry realizes **$272**. The
count stays 0 — for the crew reason, not the market reason.

**Next:** the `_ANIMAL_FETCHERS` throughput experiment now clearly outranks the portfolio
work — items 1–2 above are the *same* crew ceiling from a different angle. If it moves that
ceiling, re-run `sim_strawberry_portfolio.py` unchanged.

## ⚑ PORTFOLIO HOLE FOUND (2026-08-14) — we do not plant strawberry; every agent above rating ~1500 does

**Full analysis: `docs/research/competitor-strategy-analysis.md`.** This supersedes the
"top-10 is not reachable by constant-tuning" framing below as a *settled* conclusion —
that was an extrapolation made without any observation of top-tier play. We now have one.

**A public dataset changed what is knowable.** `georgymamarin/kaggriculture-episodes`
(CLI-accessible; the *pages* are still JS-rendered and unreadable, as previously recorded)
ships `episode_features.csv` — **66,000 seat-rows across the whole competition**, joinable
to per-episode ratings, with its feature definitions published so our own replays can be
measured **identically**. Kaggle also publishes official daily episode dumps
(`kaggle/kaggriculture-episodes-2026-08-XX`). The project did not know these existed.

| feature (same definitions, both measured) | **OURS** | **TOP ≥3000** | our band <700 |
|---|---|---|---|
| final money | $50,650 | **$89,222** | $36,498 |
| **strawberry plantings** | **0.0** | **41.7** | 16.1 |
| **carrot plantings** | **33.9** | **0.0** | 25.3 |
| wheat plantings | 82.1 | 107.4 | 57.8 |
| **peak crew** | **10.0 (flat)** | **14.0 (ramped)** | 7.3 |
| first land day | **0.0** | **7.0** | 6.5 |

**Every agent rated ≥1500 plants strawberry (100% at ≥5 tiles; 99.6-100% at ≥20). We
plant zero and structurally cannot** — `portfolio.py`'s `_crop_targets` only ever returns WHEAT/CARROT/MELON.
`corr(peak_crew, rating) = +0.679` — the strongest single feature; `strawberry +0.358`;
**`carrot −0.373`**.

**Why strawberry was excluded, and why that was wrong (rule 9, fifth instance).**
`CLAUDE.md`'s "strawberry is a trap, ~$480/tile" prices 4 units at the **$120 base**.
Verified against the engine, the *mechanic* is right (4 productions, or **8 fertilized**)
but strawberry does not trade at base: measured over our own 39 episodes it ends at
**$272 (2.26× base), 350 units below `I0`, scarce in 39/39** — the most under-supplied
good in the game and the only one whose price **rises monotonically all season**. The
"62 units to the $1 floor" figure in `CLAUDE.md`'s table is a **standing-oversupply**
threshold, not a season cap: strawberry is in **4 of 8 shops**, giving ~**720 units** of
season absorption — a ~12× understatement, the same conflation already recorded for
`townCenterSellInterval`, milk (76) and wool (59).

> **Rule 6 check, which cut against the finding and is recorded rather than buried:**
> strawberry's premium is **bracket-dependent**. At rating ≥3000 it is fully contested and
> hits the $1 floor in **62.4%** of episodes (median min **$1**); in our band it floors in
> **3.9%** (median min $120). Top agents still plant ~42 tiles, so it is worth planting
> under contention — but **the premium shrinks as we climb.** Expect a real gain now, not
> a shortcut to 3,000.

**Two smaller gaps found alongside it:**
- **We never `FERTILIZE`.** `routing.py`'s `_TIER_ORDER` has `COLLECT_FERTILIZER` but no
  `FERTILIZE`. We sell fertilizer into the one market we personally glut, realizing **$47
  against a $100 base**, while one application **doubles** a production event — worth
  ~$240 on a strawberry tile in our bracket.
- **The scoped `_HIRE_HANDS` sweep points the wrong way.** Top band peaks at **14**
  concurrent hands while making *fewer* total hires than us (264 vs 298) — they **ramp**;
  we hold a flat 10 from day 0. The 8/10/12 sweep should become **10/12/14/16 with a ramp
  axis**.

**Revised experiment order** (supersedes the ladder analysis's ordering):
1. **Strawberry into Layer A** — sweep 0/15/25/40 tiles, funded by cutting
   `_CARROT_TILES_OPENING` 14 → 0; last useful planting ~**day 12**; seed cost $4,000 vs a
   $3,000 opening bank, so **land-purchase timing (`_LAND_TARGET_QUADRANTS`, currently day
   0 vs the top band's day 7) is part of this experiment**; sell discipline is
   load-bearing (62-unit standing threshold vs ~160 units produced).
2. **`FERTILIZE` tier** — only meaningful *with* (1).
3. **`_HIRE_HANDS` 10/12/14/16 + ramp** (revised).
4. Animal-placement throughput (`_ANIMAL_FETCHERS`) — still valid, now ranked below the
   portfolio work.

All: ~8 seeds, interval 24, **mirror-decisive** (the `pass` arm will flatter strawberry),
health-gated. Projected size **+14% to +50%** is *arithmetic from realized prices, not
simulation* — rule 9 applies.

**Part 2 — reachability, now measured rather than extrapolated.** Score **625.0, rank
2,659 of 4,484**; rank 10 is **3,049.0** (**4.88×**). **All 39 of our opponents matched to
the leaderboard: 0 are top-100, median rank 2,682 ≈ our own 2,659.** The opponents that
out-earned us 2:1 ($108,617 / $103,442) are ranked 2,151 / 2,273 — the rating is
indifferent to coin margin, so beating everyone we have played is *not* a path to top-10.
Our single direct observation of near-top play is episode `92479266` vs **tyz123456**
(rank 136) — a loss, and they ran 47 strawberry tiles.

## ⬤ CURRENT STANDING (2026-08-14, 40 episodes of `55469512`) — below median, and the field is outpacing us

**Full analysis: `docs/research/ladder-performance-analysis-55469512.md`.** Supersedes
`ladder-performance-analysis.md` (20 episodes, geese-era `55434445`) where they conflict.

| | value |
|---|---|
| Record | **20W–19L–0T (51.3%)**, all 40 `DONE` |
| Our final money | **$50,650** mean, sd 18% |
| Opponent final money | **$53,670** mean, sd 42% |
| Public score | **605.3** (was 589.2 on 2026-08-13) |
| **Leaderboard rank** | **2,702 of 4,405 — below the field median of 739.8** |
| Score at rank 10 | **3,059.1** — roughly **5×** our rating |
| vs opponents scoring ≥$65k | **0W–12L** |
| `actTimeout` violations | **0** in 28,760 turns; worst turn 108 ms of 1,000 |

**The feed-gate top-up worked, and it is visible live.** Output +64% vs the geese-era
ladder ($30,835 → $50,650; local acceptance predicted +74%, same order — rule 6 clean).
Win rate against *competent* opponents (≥$15k) rose **9% → 50%**.

**Three of the earlier analysis's findings are reversed:**
- **Our late game now accelerates** — $902/day (d10–20) → **$2,957/day (d20–29)**, where
  it previously *decayed* $1,954 → $1,117. The compounding engine that was missing now
  exists. It is still only **56%** of a strong opponent's $5,261/day.
- **We now score more in wins than losses** (+$4,993). But **86% of the win/loss swing is
  still the opponent**, so the "flat output, opponent decides" finding holds in substance.
- **Contested melon now costs nothing** ($50,968 vs $50,451, curves identical at every
  checkpoint). We are no longer melon-dependent. Melon-heavy opponents are simply weaker
  opponents — `corr(opp melon, opp money) = +0.002` against `corr(opp animals, opp money)
  = +0.645`.

**But the field improved faster than we did: +74% against our +64%.** Underdeveloped
opponents collapsed from 30% of matchups to 2.6%, so the earlier 45% record was inflated
by free wins that no longer exist. **Milk's premium is eroding as the field converges on
cows — mean end price $310 → $203 (base $160).**

> **A data-integrity correction was required before any of this could be trusted.**
> Our agent played **player index 1 in 15 of 40 episodes**; the collection pass requested
> index 0 unconditionally, which is why 15 agent-log downloads returned 403 (it was asking
> for the *opponent's* log) — and, far worse, why **15 of 40 results were mislabeled
> win↔loss** in the first manifest. Naive index-0 reading gives 15W–24L with our sd at
> **37%**; the corrected figures are 20W–19L at **18%**. Index is now resolved per episode
> from `info.TeamNames` and independently cross-checked against the canary's own
> `player=` line — **40/40 agree**. All 15 logs re-downloaded at index 1; **0 genuine
> failures remain.** Any future collection must resolve the index per episode.

**Next experiment, scoped by this data — the target moved.** The idle-crew investigation
Phase 6's review sequenced is confirmed worth running, but its primary target is **not**
`hire_hands`:

1. **PRIMARY — animal-placement throughput (Layer B).** `agent/routing.py:645`'s
   `_fetch_animal_from_shed` is **farmer-only**. Measured: **29.1% of turns hold a
   bought-but-unplaced animal while an empty structure stands ready**, alongside a
   **54.6%-idle afternoon crew** and a herd (10.1) **3.1 below the strong-opponent mean
   (13.2)**. Sweep a new `_ANIMAL_FETCHERS` over 1/2/3. **Keep the "no other assignment
   this turn" condition** — removing it previously left animals unfed for whole days.
2. **SECONDARY — `_HIRE_HANDS` (Layer A, `portfolio.py:81`), swept two-sided 8/10/12.**
   This analysis predicts **8 will lose**: the morning is **96.4% utilised** (idle is
   3.6% in hours 1–10 and 54.6% in hours 11–23), and at 9 units the crop-tile cap falls to
   36 against observed day-1/2 planting of 36.8. The whole prize is **~$89/day ≈
   $2,670/season**. This also explains Phase 6's `hire_hands=8` preference as the
   artifact its review suspected.

Both: ~8 seeds, `townCenterSellInterval: 24`, **mirror-decisive**, health-gated.

**Honest framing:** both experiments together plausibly address **single-digit
percentages**, against a gap to the top tier of ~2× in output and ~5× in rating.
**`docs/spec.md` §3's top-10 target is not reachable by constant-tuning from here** — a
fact worth stating deliberately rather than discovering at the deadline. This is *not* an
argument to revive Layer C, which lost on its own merits.

> **⚑ REVISED 2026-08-14 by `competitor-strategy-analysis.md` — read that first.** The
> paragraph above was written **without any observation of top-tier play** (none of our 39
> opponents is top-100) and treated the gap as opaque. It is not: the top band's play is
> now measured across 66,000 seat-rows, and the difference is a **specific list** — ~42
> strawberry tiles, zero carrot, 14 ramped hands, first land day 7. The two experiments
> scoped above are **no longer the highest-value work**; a portfolio hole outranks them.
> The 4.88× rating gap is confirmed and is genuinely *categorical* (beating every opponent
> we have faced would not approach top-10) — but "not reachable by constant-tuning" was an
> extrapolation from an unobserved target and should not be cited as settled.

## ⭑ STRATEGIC RECOMMENDATION (2026-08-14 review) — stop investing in search

**Direct answer: stop investing in Layer C. Treat v1 (planner disabled, ~$69,700) as the
baseline to refine and defend for the rest of the competition. Pivot the next unit of
effort to the idle-crew / `hire_hands` question — but sequence it *after* the ladder
analysis, not before.**

### Why not another Phase 6 iteration

**There is no clearly-scoped next experiment.** The remaining defect is that the terminal
score cannot value production maturing after the rollout horizon. Closing it needs an
estimate of unharvested future growth — which is a value function, and §4.2 defers those
to v3 while §4.4 forbids hand-rolled economic models. Anything cheaper is another
accounting patch, and that path has already been walked: crediting capital and standing
yield recovered roughly a third of the hole **against `pass`** and none of it against a
real opponent. The residual (`hire_hands=8` winning 88 of 120 picks) is the same myopia on
the labour axis, and it is the half that *cannot* be fixed by accounting.

Phase 6 has now had one complete design → implement → review cycle and lost 6W–44L.
A second cycle would be open-ended exploration with an uncertain payoff, against a
component that is already known to need a v3-class mechanism to work.

### Why the idle-crew question instead — with a caution

Two independent signals point at the same place:

- §2.4a measured the crew idling **31.7–41.4%** of unit-actions.
- The planner preferred `hire_hands = 8` over Layer A's 10 in **88 of 120 picks, across
  every scoring variant tried**.

**Weight these unequally.** §2.4a is the strong signal — a direct measurement of the
shipped agent. The planner's preference is *weak* evidence and possibly an artifact: it
was produced by an objective that systematically undervalues labour, so "the planner
fired hands" is close to what that bias predicts regardless of whether 8 is actually
better. It is worth treating as a **pointer**, not as a result.

The experiment itself is cheap, low-risk and squarely within this project's established
method: one Layer A constant, ~8 seeds, mirror-decisive, health-gated — the same shape as
the cow, sheep and feed-gate passes. Hours, not days, and no architectural risk. If it
wins it is a direct gain on the *shipped* agent rather than on a disabled one.

### Why it must come after the ladder analysis

Self-play has now twice produced a conclusion that did not transfer: the feed-gate top-up's
`pass`-arm result and Phase 6's `pass`-arm result both evaporated under contention. The
scheduled ladder analysis (34+ real competitive episodes) is the highest-information,
lowest-cost next step available, and running a `hire_hands` sweep before it risks
optimising against the wrong target — the same error one layer up.

### Sequencing

1. **Ladder analysis** (already the next task). Real competitive data.
2. **Idle-crew / `hire_hands` investigation**, scoped by what the ladder shows.
3. **Phase 7** — resubmit with the canary removed, on whatever wins.
4. **Layer C: dormant.** Revisit only if the ladder identifies a gap that search uniquely
   addresses *and* time remains after 2–3.

### Timeline

The Final Submission Deadline is **2026-09-30**, roughly 6.5 weeks out, with Phase 7
(resubmission, canary removal) and ongoing monitoring still ahead. That is enough runway
for a focused Layer A/B experiment and a resubmission; it is not enough to build and
validate a v3-class value function for a component that has already lost once. §3.2's own
guidance applies — if the agent holds a stable top-10 rating, stop, because all top-10
places pay identically and further work only adds regression risk to a working submission.


## Current Phase

### **Phase 6 — planning/search layer (Layer C, v2). IMPLEMENTED and DEEP-REVIEW-PASSED 2026-08-14. Approved for merge, SHIPPED DISABLED, and now DORMANT by strategic ruling (above).**

> **The 2026-08-14 review re-verified every safety claim against the shipped code rather
> than accepting the report, and all of them hold.** It also found **two unguarded
> mechanisms the implementation's own testing missed** — `plan` could have passed
> `deadline_ms=None` (silently unwiring the intra-rollout deadline in production) and the
> `_planner_state` reset in `main.py` could have been deleted, both with the suite fully
> green. Two regression tests were added during the review and both holes are now proven
> closed. Three further **silent-fault paths** were found by triggering them: an
> engine-import failure is counter-for-counter indistinguishable from a normal timeout, a
> malformed `configuration` silently reverts rollouts to package defaults, and
> `fault_events` is written but never read in shipping code. None is a live risk while the
> flag is off; **all three are prerequisites for ever turning it on.** Detail and the
> ruling on all six implementation-time decisions: `docs/project_plan.md`'s Phase 6
> "Review outcome (2026-08-14)".
>
> Independent numbers: disabled path **byte-identical to `master` on 6/6 seeds**; watchdog
> stressed with inflation injected *inside* the rollout loop (stricter than the
> implementation's method, which could not exercise checkpoint 3 at all) — **0
> `actTimeout` violations**, worst 458.3 ms of 1,000; **5,033 turns timed across 7 seeds
> of the evaluation set, 0 over budget**; **319 tests** pass against `master`'s 296.

**Every mechanical requirement passed. The primary gate failed decisively, so Layer C is
off by default and `main.py` behaves exactly as v1.**

| | result | |
|---|---|---|
| `actTimeout` violations (50 episodes, ~36,000 turns) | **0** — worst full turn 437.4 ms of 1,000 | PASS |
| Watchdog under 100x injected cost inflation | worst **360.7 ms**; the 100x case declines to plan in 0.0 ms | PASS |
| Candidates per decision | **14.4** (target ≥14) | PASS |
| Guards proven to discriminate | **5/5** (each deleted, its test went red) | PASS |
| no-ops / plant losses / shed discards | 0 / 0 / 0 | PASS |
| Animal losses | **68** across 50 episodes (v1: 0) | **FAIL** |
| **v2 beats v1 in ≥60% of 50+ episodes** | **6W–44L–0T = 12.0%, mean −$5,696** | **FAIL** |

**The planner is not broken — its objective is.** Any rollout horizon short enough to fit
a 450 ms budget is shorter than this game's 2–10 day production lead times, so the score
cannot see an investment pay back and systematically prefers cash retention. The first
implementation picked `land_target=1` 48 times, `hire_hands=8` 57 times and
`sheep_target-1` 7 times — *every* choice a disinvestment — and lost by $11,312.
Crediting capital at cost and standing `yield_units` at marginal price (accounting
corrections, not forecasts) recovers most of it and is the only arm to beat v1 at all:
**+$2,054, 3/4 seeds vs `PASS`** — which then **evaporates under mirror play** (−$5,696,
6/50). That is the **fourth** time a `pass`-arm gain has failed to survive a real opponent
in this project.

**Shipped behind `main._PLANNER_ENABLED = False`**, with a test asserting it stays off
until a fresh ≥50-episode head-to-head says otherwise. With the switch off, `main.py`
reproduces v1's per-seed figures **byte-identically** ($65,231 / $70,441 / $66,840 / …),
so the disabled path is a true no-op. The watchdog, state threading, rollout plumbing and
discriminating tests are correct and measured — a v2.1 that fixes the *objective* flips
one constant.

**Two defects in shipping code found and fixed:** `_CanaryEnv` was missing `info`
(`_end_of_day` reads it; latent until a rollout crossed a day boundary), and **`agent(obs)`
was silently discarding the live `configuration`** — the harness truncates arguments to
`co_argcount`, so rollouts would have run `townCenterSellInterval: 12` against a live 24,
doubling melon absorption inside the search. `agent(obs, configuration=None)` now receives it.

**Six implementation-time decisions the design pass did not specify are flagged for
review** (candidate deduplication, hour-0-only search, `_ROLLOUT_DAYS = 2` which overrides
Phase 6's own Non-scope, two extra scoring terms, an unmeasured drift window, and the
disable switch). Full evidence: `docs/research/simulation-results-planner-scoring.md`.

**317 tests pass** (was 296; +21).

#### The 2026-08-13 design pass, kept for context — its projections vs what shipped

Superseded by the implementation figures above where the two differ. Evidence:
`docs/research/simulation-results-planner-budget.md`, script
`docs/research/sim_planner_budget.py`; decisions in `agent-design.md` §2.3/§5.3.

| | design pass projected | **implementation measured** |
|---|---|---|
| worst planner turn under stress | 445.9 ms (44.6%) | **360.7 ms (36.1%)** — fewer candidates after dedup |
| candidates offered | 17 | **~15** after duplicate removal |
| candidates per decision | ~20 affordable | **14.4** actual |
| rollout depth | 1 day (Non-scope forbade 2) | **2 days** — 1-day measured −$11,312 |
| terminal score | money + shed liquidation | **+ capital + standing yield** |
| does it beat v1? | *not measured* | **no: 6W–44L–0T** |

**The design pass measured cost and never measured decision quality** — which is the gap
this implementation closed, and the reason the result is a null rather than a win.

**The watchdog is the headline deliverable, and it is validated, not argued.** Three
layers: a 450 ms planner budget (45% of the 1,000 ms `actTimeout`, the remaining 550 ms
being deliberate slack); three runtime checks (cold gate before the first candidate,
between-candidate check, and an **intra-rollout deadline checked every turn**); and
planner-level exception containment. Stress-tested with per-candidate cost inflated up to
**100x** above estimate:

| scenario | candidates evaluated | planner total | over `actTimeout`? |
|---|---|---|---|
| normal | 17/17 | 163–218 ms | **no** |
| 5x slower than estimated | 7–11 | 359–420 ms | **no** |
| 30x slower | 1 | 335–457 ms | **no** |
| 100x (absurd) | **0** — cold gate declines to plan | **0.002 ms** | **no** |
| **worst across all scenarios** | | **445.9 ms (44.6% of budget)** | **no** |

**The safety property:** `best_intent` starts as Layer A's unmodified intent and candidate
0 *is* that intent, so bailing at any point — cold gate, between candidates, mid-rollout,
or on an exception — degrades to **exactly v1's shipped, currently-live behaviour**.
Watchdog overhead is 0.06–0.07 µs/turn, which is what licenses checking every turn rather
than amortising (an earlier draft checking every 4 turns produced a **1,171 ms
`actTimeout` violation** under stress — that measurement is why `check_every = 1` is a
requirement, not a preference).

**Three stale items corrected, each of which would have caused a real defect:**

1. **The day-intent shape was geese-era.** `n_geese_to_buy` is a dead axis
   (`geese_target` is 0 unconditionally since Phase 4b), and `plant_mix`/`buy_land`/
   `sell_schedule` name nothing Layer B reads. Perturbing them would have produced
   byte-identical candidates — the exact clamping artifact the cow and sheep passes each
   had to diagnose after the fact. Corrected to the real `routing.DayIntent` with 16 live
   perturbation axes.
2. **The rollout budget was overstated 3–5x.** §2.3's "~170 day-rollouts/turn" counted
   `interpreter()` and one `deepcopy` but **omitted `route_turn`** — Layer B *is* the
   rollout policy, so it runs on every rolled turn. Measured end to end: **12–27 ms per
   candidate**, i.e. **~20 candidates at 1-day depth**, not 170. Still clears the ~10–20
   the design needs, but with a 4x margin rather than 40x.
3. **The v2 money gate was already beaten by v1 by +74%.** ≥$40,000 was set when v1
   measured $40,065; v1 now measures $69,692. That bar would have certified a planner that
   made the agent substantially worse. Re-derived to **≥$76,700 (+10%, ≈2 sd)** — and
   demoted to a regression floor, with the ≥60% head-to-head against v1 named as the
   primary gate.

**Also found: cost scales with herd size, not tile count.** A 6-plant/10-animal board
costs more to roll forward than a 30-plant/0-animal one, and a synthetic 43-plant dense
board is *not* the worst case. Since §6.9 raised the herd to ~8–10, rollout cost rose with
it — **re-measure the budget if the herd target moves again** (Open Question 9).

**One latent defect in shipping code, filed not fixed:** `main.py`'s `_CanaryEnv` has no
`info` attribute, which `_end_of_day` needs (`env.info.get("seed", 0)`). Not a live bug —
the canary never crosses a day boundary and its probe is already exception-wrapped — but
**`agent/planner.py`'s env stub must carry it**, since a planner crosses a boundary on
every rollout. Recorded as an implementation requirement in Phase 6's Scope.

**No production code changed in this pass.** `agent/`, `main.py` and `tests/` are
untouched; 296 tests pass.

### **Phase 4c — feed-gate wheat top-up (resolves Known Risk R1, §6.9). Implemented 2026-08-12, DEEP REVIEW PASSED 2026-08-13, MERGED to `master` 2026-08-13 and SUBMITTED as `55469512`.**

> **Numbered 4c, not 6.** It was briefly labelled "Phase 6" because R1's original Known
> Risks entry named Phase 6 as its owner, on the assumption that answering "how large a
> herd is sustainable" would need the rollout planner. It did not — a simulation pass
> answered it, and this is Layer B/portfolio economics in the same lineage as Phase 4b.
> **Phase 6 (the search/planning layer) has not started**; `agent/planner.py` is still an
> 8-line docstring stub. Corrected during the 2026-08-13 review.

One market `BUY_PRODUCT WHEAT` order/turn (`agent/routing.py`'s new `_wheat_topup_order`)
relaxes feed *supply*; `feedable_herd_growth` and every other gate/reserve function are
byte-for-byte unchanged, per the planning pass's finding that four flow-based gate
redesigns all lost money and the stock test was never the problem
(`docs/research/simulation-results-feed-gate.md`). Fresh acceptance run at the live
`townCenterSellInterval: 24`: **$69,692 mean vs `starter` / $69,567 mean vs `random`,
20/20 above the $25,000 gate, zero animal losses across all 40 episodes** — supersedes
Phase 4b's $59,644/$59,386 baseline below, and is now what `master` and the live
submission both run. 296 tests pass (was 286; +10 for the top-up, including the
load-bearing regression test confirmed to fail on pre-fix `master`).
**The 2026-08-13 deep review re-derived every load-bearing claim from its own runs and
approved the merge**, fixing three minor defects (the Phase 6 → 4c mislabel, a "6 of 8"
miscount in the log that is really 5 of 8, and two constants presented as if measured
when the sweep never varied them) and recording two non-blocking follow-ups. Two findings
worth carrying: the branch's endgame liquidation is **more** complete than `master`'s
(zero sellable goods left unsold on every seed checked, against 5–15 stranded WHEAT on
`master`), and the rise in SELL truncation is an **hour-0 artifact** of the pre-existing
10-`HIRE` queue fill, fully recovered at hour 1, not the top-up displacing sells. Full
detail: `docs/project_plan.md`'s **Phase 4c** section and Known Risks R1 entry, plus
`agent-design.md` §6.9.

### **Phase 4b — MERGED to `master` 2026-08-12 after a full review pass.** Replaces geese with cows as v1's core animal engine per §1.6's 2026-08-11 reversal (below). Fresh acceptance run at the live `townCenterSellInterval: 24`: **$59,644 mean vs `starter` / $59,386 vs `random`, 20/20 episodes above the $25,000 gate, zero animal losses across all 40 episodes** — supersedes Phase 4's $40,065 geese-centric baseline, not an additional data point alongside it. Full detail in `docs/project_plan.md`'s Phase 4b section and `agent-design.md` §1.9. 286 tests pass.

**The review verified rather than accepted the implementation's claims.** Independently: a 4,860-state sweep confirmed `geese_target` is 0 in every reachable state; a real episode confirmed the coop path is not merely deprioritized but never fires (0 coops, 0 `BUILD_COOP`, 0 goose purchases, 0 geese in shed — against a working control of 7 pastures built); the engine source was re-read to confirm `fertilizer_available` is set with no species check; and the animal-loss counter was proven to **discriminate** by running the superseded geese policy through the same detector and same seeds, which reported 5 losses where cows report 0. Four minor documentation/test defects were found and fixed during the review (below).

### **Phase 5 — CLOSED 2026-08-13. Derate measured, rollout budget recomputed, sandbox import confirmed, three submissions on the ladder. This is the canonical derate figure — cite it directly for Phase 6 planning.**

> **Canonical: `interpreter()` 1.46x, `deepcopy` 3.16x** (80 probes, geese-era build
> `55434445`). **Re-confirmed 2026-08-13** on the structurally different Phase 4c build
> (`55469512`, cows + feed top-up): 16 fresh probes gave 1.27x/2.62x, both within rule
> 6's tolerance (12.8%/17.0% deviation, threshold 100%) — treated as corroboration that
> the derate is a hardware property, not re-derived as a second canonical number. Full
> method and both samples: `agent-design.md` §6.1. Recomputed rollout budget: ~~**~170
> day-rollouts/turn**~~ **superseded the same day by Phase 6's design pass, which measured
> the real end-to-end cost (that figure omitted `route_turn`): **~20 candidates at 1-day
> depth** (`agent-design.md` §2.3).
> Vendor-or-import: `CANARY_ENGINE_IMPORT=OK` on 24/24 sampled episodes across both
> builds — import works live, vendoring is still recommended for upstream-pinning, not
> because import fails. All five of Phase 5's Done Means items are closed; see
> `docs/project_plan.md`'s Phase 5 section.

Submission `55434445` ("v1 heuristic + canary") is `COMPLETE`. Three episodes have run:
the Validation episode (91997046) and two public ladder matches (91997638, 91998588).
**285 tests pass**; the canary wiring is behaviour-neutral (seeds 1-5 vs `starter` finish
at exactly their pre-canary totals).

**Ladder results — 9W-11L over 20 public episodes.** Rating 600.0 → 415.4 (after two
opening losses) → **502.2** now. All 20 finished `DONE` on both sides; no crash, timeout
or error. Full analysis: `docs/research/ladder-performance-analysis.md`.

> **⚠ Everything in this Phase 5 block describes the geese-era build `55434445` and is
> retained as the historical record only. It is SUPERSEDED for all current purposes by
> `docs/research/ladder-performance-analysis-55469512.md`** (39 public episodes of the
> shipped Phase 4c build) and by the **Current Standing** section at the top of this file.
> Three of the findings below are **actively reversed** there: the late-game decay, the
> "we score more in our losses" result, and the contested-melon cost. Do not cite the
> numbers below as current.

**The single most important number in that dataset:**

| | mean | sd | sd as % of mean |
|---|---|---|---|
| **Our** final money | $30,835 | $4,844 | **16%** |
| **Opponent** final money | $30,821 | $18,716 | **61%** |

**Our score barely moves; theirs varies hugely — so outcomes are decided by which
opponent we drew, not by how we played.** We score *more* in our losses ($31,427) than in
our wins ($30,112), and our money curve is statistically identical in both at every
checkpoint. We beat underdeveloped bots **6-0** and competent ones **1-10**
(animal-heavy 1-5, melon-heavy 0-4, wheat-heavy 0-1).

**Where losses happen: the late game.** Even in games we lost we were **ahead at day 20
by +$5,425**, lost the lead at day 24, and finished −$10,704. Our income rate *falls*
from $1,954/day (d10-20) to $1,117/day (d20-29); strong opponents accelerate to
**$4,066/day**. Our economy is a front-loaded one-shot melon harvest plus a thin
egg/fertilizer trickle, with no compounding late-game engine.

**Canary answers — both of §6.1's open questions resolved, now across all 20 episodes.**

| | measured over 20 episodes / 80 probes |
|---|---|
| `CANARY_ENGINE_IMPORT=OK` | **20/20** |
| `interpreter()` derate vs dev machine | **1.46x** (range 0.79-3.05x) |
| `deepcopy` derate | **3.16x** (range 1.53-6.58x) |
| worst p95 / worst single turn | **1.13 ms / 102.7 ms** (budget 1,000 ms) |
| `actTimeout` violations | **0** |

The engine **is** importable live, so Phase 6 is not *forced* to vendor it — but vendoring
is still the recommended default (pins behaviour against upstream `kaggle-environments`
updates; ~50 KB against the 100 MiB limit), per `agent-design.md` §6.1. The assumed **8x
derate was pessimistic** — the derate itself runs the favourable way. ~~At the measured
rates a 24-turn day-rollout costs ~5.7 ms, giving on the order of **170
day-rollouts/turn**~~ — **that budget was corrected on 2026-08-13 by Phase 6's design
pass**: the 5.7 ms figure counts `interpreter()` and one `deepcopy` but omits
`route_turn`, which runs on every rolled turn because Layer B is the rollout policy.
Measured end to end, one candidate costs **12–27 ms**, giving **~20 candidates at 1-day
depth**. The derate finding stands; only the budget derived from it changed. Timing safety
is a confirmed pattern, not a two-episode assumption, and was independently re-confirmed
on the Phase 4c build (see the closure box above).

### The configuration finding, and the re-validation it forced (2026-08-11)

**The live competition runs `townCenterSellInterval: 24`. Every simulation this project
has ever run used the pip package's default of 12, because none of them set it.** Found
by reading the live replay's configuration block. Now recorded permanently in
`agent-design.md` **§6.8**, alongside the full live-vs-default config table — a record
the project previously did not have.

Why it matters: that parameter halves town-centre absorption, and **melon is the only
product whose sole market sink is the town centre**. Live melon absorption is **~30
units/season** (1.32.6 flat drain), not the ~140 that every prior melon decision was
measured against, and not the ~70 that 1.32.4+interval-24 produced.

**Re-validated, and both §1.7 decisions survived — no code change warranted.** 192
episodes, shipped `portfolio.py` as base Layer A, 8 seeds, both opponents, both intervals,
health gate clean in all 24 cells. Evidence:
`docs/research/simulation-results-town-interval.md`.

- **"Always replant" holds** — wins all four arms. **But its margin under live contention
  is now inside the seed spread**: mirror × interval 24 gives +$755 over never-replanting
  against a per-seed sd of $2,318 (6/8 seeds), down from +$4,146 at the old interval.
  Reported as inside-noise rather than dressed up. Still the right call — it is never the
  loser and an empty tile earns nothing — but a weak preference under contention now.
- **~15-tile first cycle holds decisively.** The intuition that halved absorption should
  favour a smaller position is **refuted in all four arms** (live `pass`: $38,103 at 15
  tiles vs $28,024 at 10 vs $21,475 at 6).
- **Fertilizer is unaffected, and structurally so** — it is excluded from
  `TOWN_CENTER_PRODUCTS` entirely, so the parameter has no path to it at any value. §1.6a
  needed no numeric change; its table and the 493-unit figure reproduce exactly.
- **§1.3's numbers needed no correction either** — they are pure price-curve properties
  with no interval term, verified rather than assumed.

The interval correction's predicted effect is **visible in live play**: against opponents
committing ≥16 melon tiles (6 episodes) we average $27,372 and go 2W-4L; against the rest
(14 episodes) $32,319 and 7W-7L. Melon finished at or near the $1 floor in 4 of 20.

### RESOLVED 2026-08-11: cows replace geese as the core engine. §1.6 is overturned.

The open question below was tested by simulation the same day it was raised. **Verdict:
the field is right and §1.6 was wrong.**

Measured with the shipped `portfolio.py` as the base Layer A (only the animal allocation
varying), driving shipped `routing.py`, 8 seeds, **`townCenterSellInterval: 24`**, health
gate clean in every cell:

| candidate | vs `pass` | **MIRROR (decisive)** | vs ladder cow archetype |
|---|---|---|---|
| baseline: 20 geese, 0 cows (shipped) | $38,103 | **$26,413** | $27,239 |
| 20 geese + 5 cows | $34,654 | $26,041 *(inside noise)* | $26,683 |
| 8 geese + 12 cows | $34,654 | $26,041 *(inside noise)* | $26,683 |
| **0 geese, 16 cows** | **$60,247** | **$48,172** | **$48,172** |
| | +$22,144, 8/8 | **+$21,759, 8/8, SEPARATED** | +$20,933, 8/8 |

**The free-rider hypothesis is refuted, and not narrowly.** Mirror self-play is exactly
the scenario that should have collapsed milk through its 76-unit floor, and it does not:
both players running cows still finishes with milk **194 units *below* `I0`** — scarce,
not glutted. The feed gate caps every player at ~5–6 animals (~111 milk units) against
~520 units of season absorption. Break-even against eggs needs an opponent fielding
**~26 cows**; the ladder maximum ever observed is 11.

**Mechanism:** at the *same* herd size (~5–6), 111 milk units at ~$290 beats 167 eggs at
~$43. Milk's base is $160 vs egg's $50, cows cost ~⅓ the harvest actions (interval 2 /
`max_held` 6 vs 1/4), and animal losses fall **2.4 → 0.0**.

**Root cause of the original error:** "milk floors at 76 units" is a *standing oversupply*
threshold, not a season cap — and milk's absorption drains **7.4× faster than melon's**.
This is the same standing-oversupply-vs-flow conflation behind the
`townCenterSellInterval` error, now the second time it has produced a wrong portfolio
conclusion.

**Critical implementation note:** adding cows *alongside* geese does not work — geese are
purchased first and consume the feed gate's allowance, so both middle candidates measured
inside noise. The change **replaces** geese (`geese_target` → 0), it does not supplement
them.

**Implemented 2026-08-12 (Phase 4b, branch `phase-4b-cow-portfolio`, merged to `master`).**
`DayIntent.cow_target` shipped as a retry-safe standing quantity; `geese_target` is 0
unconditionally, `cow_target` gated to `constants.COW_TARGET = 16` from day 4; the two
`routing.py` patches (`_animal_orders`, `_market_orders`) landed. A fresh acceptance run
(`docs/research/sim_phase4b_acceptance.py`, real `env.run(["main.py", opponent])`, 20
episodes each vs `starter`/`random`, live `townCenterSellInterval: 24`) confirmed the
research figures reproduce end-to-end through the actual submission path, not just the
research harness: **$59,644 mean vs `starter` / $59,386 vs `random`, 20/20 above the
$25,000 gate, zero animal losses across all 40 episodes** (research sweep had projected
2.4 → 0.0; the full acceptance run landed at exactly 0). 286 tests pass. Full detail:
`docs/project_plan.md`'s Phase 4b section, `agent-design.md` §1.9/§5.3.

### RESOLVED AND IMPLEMENTED 2026-08-12: Known Risk R1 — and the diagnosis inverts. Do not redesign the gate; buy the feed.

> **Not yet on `master`.** Committed on branch `phase-4c-feed-gate-topup`. Per this
> project's standing boundary, this changes core portfolio economics again and gets the
> same depth of review as the Phase 4b cow-portfolio change, not a short confirmation
> pass — the developer's go/no-go, not a solo merge.

R1 held that `feedable_herd_growth` tests a shed **stock** where it should test a **flow**,
and that this was the binding constraint on the whole animal portfolio. **Four gate
redesigns were built and measured. Every one lost money in both arms.** What works is
leaving the gate exactly as shipped and relaxing the wheat *supply* with one
`BUY_PRODUCT WHEAT` order per day.

| | **mirror (decisive)** | vs `pass` | vs ladder archetype |
|---|---|---|---|
| shipped baseline | $48,172 | $60,247 | $48,332 |
| **+ wheat top-up (lookahead 4, to day 21)** | **$54,907** | **$69,295** | **$57,383** |
| | **+$6,734, 8/8** | **+$9,048, 8/8** | **+$9,051, 8/8** |
| peak herd | 6.5 → **10.0** | 7.2 → **10.1** | 6.5 → **10.0** |
| animal losses | 0.00 → **0.00** | 0.00 → **0.00** | 0.00 → **0.00** |

Health gate clean on all 24 episodes (0 postcondition failures, 0 shed discards, 0 plant
losses). Configuration: shipped `portfolio.decide` as Layer A, seeds 1–8,
`townCenterSellInterval: 24`. Evidence: `docs/research/simulation-results-feed-gate.md`,
script `docs/research/sim_feed_gate.py`. Decision + implementation scope:
`agent-design.md` **§6.9**.

**Why R1's diagnosis was half wrong, and it was the load-bearing half.** Sustained wheat
production is **~5.5 units/day against a herd of 5 eating 5/day** — the gate's negative
headroom is *accurate*, not an artifact of reading the wrong variable. Production is also
**bursty** (one `HARVEST` per tile per ~5 days; standing tiles swing 1↔13), so a trailing
3-day mean swings 0.0↔10.0 where shed stock moves smoothly 8→18. **Shed stock is the
running integral of that flow and `_FEED_DAYS_BUFFER` is its time constant** — the stock
test is a well-calibrated low-pass filter. Flow gates deadlock on the raw signal: the
hybrid candidate sat at herd 0 for eight straight days on seed 1.

**Three sub-results worth not rediscovering.** §6.5's original
`shed + standing_wheat_yield` formula is the *worst* candidate tested (−$19,273 mirror, 6.8
animals lost) and should be read as refuted, not "dropped for convenience".
`_FEED_DAYS_BUFFER` is now measured at 1/2/3/4 and **3 wins** — a stock parameter cannot fix
this in either direction, question closed. Widening `_sell_orders`' wheat reserve is not
merely null (§2.1a) but **negative** — −$5,888 mirror with animal losses back to 2.62 —
because retaining stock converts it into a herd the flow cannot feed, which is R1's original
failure mode returning.

**§1.5 nearly blocked this and should not have.** "Growing beats buying by ~$19,000" is an
*all-or-nothing* comparison (500 units) misapplied to a *marginal* one (~163 units at
$35–42 ≈ $840/cow-season against ~$9,700 of milk). That is the **fourth** instance of this
project substituting an aggregate figure for a marginal one. §1.5 now carries a warning box.

**The symptom is fixed where it can be.** `cow_target` 8 vs 16 now produce different
episodes for the first time (peak herd 9.4 vs 10.0); 16 vs 24 stay identical because the
achievable herd tops out near 10. What binds above that is **animal placement throughput**
(`_fetch_animal_from_shed` is farmer-only, one animal at a time, each needing a pasture) —
a Layer B/C problem, consistent with §2.4a.

**Implemented the same day.** Four module constants and `_wheat_topup_order` added to
`agent/routing.py`, inserted into `_market_orders` ahead of the sells;
`feedable_herd_growth`, `_FEED_DAYS_BUFFER`, `_sell_orders` and `agent/portfolio.py` are
all untouched, per the scope above. **CLAUDE.md rule 9 added** (aggregate-vs-marginal
figures), naming this pass's §1.5 near-miss as its fourth occurrence.

**The regression test was confirmed to fail on pre-fix `master` before the fix landed** —
`tests/test_raising_the_cow_target_changes_the_realized_herd`
(`tests/test_routing.py`), with `agent/routing.py`'s fix stashed out: `cow_target` 8 and
16 produced byte-identical peak herds on all 8 seeds checked (7,8,8,6,6,9,6,8, pairwise
equal), matching the planning pass's finding exactly. Restored and passing. **296 tests
pass** (was 286; 10 new — the regression test plus 9 covering the top-up's guards:
cutoff day, no-target, shed-already-sufficient, post-buy pricing, shed-room clamp,
sell-order sequencing, market-order cap, and a characterization test pinning
`feedable_herd_growth`'s formula unchanged).

**Fresh 20-episode acceptance run** (`docs/research/sim_feed_topup_acceptance.py`,
`env.run(["main.py", opponent])`, live `townCenterSellInterval: 24`, `agent/portfolio.py`
unchanged from Phase 4b so the delta is attributable to the top-up alone):

| | Phase 4b (no top-up) | **With feed top-up** |
|---|---|---|
| vs `starter` | $59,644 mean, min $51,895 | **$69,692 mean, min $61,672** |
| vs `random` | $59,386 mean, min $50,535 | **$69,567 mean, min $60,048** |
| both | 20/20 above $25,000 gate | **20/20 above gate** |
| animal losses | 0, all 40 episodes | **0, all 40 episodes — unchanged** |
| herd (final) | ~5-6 | **8.0 mean, range 7-9** |
| worst turn / p95 | — | **134.5 ms / 1.37 ms, no `actTimeout` violations** |

**+$10,048 / +$10,181 (+17%), landing within a few percent of the planning pass's
mirror-arm prediction (+$6,734) and its `pass`-arm prediction (+$9,048)** — `starter`/
`random` are not `pass`, but the same order of magnitude was expected and is what
happened. This is now the shipped v1 baseline in `agent-design.md` §1.9/§5.3, superseding
Phase 4b's figure, not merely supplementing it.

**Sheep/wool — RESOLVED 2026-08-12, Open Question 8 closed. The shipped 1-2 allocation
stands; no production change.** Tested with the same method and the same mirror-decisive
standard cows got. No allocation beats the baseline under mirror (4/6/8 sheep: −$62, 0/8
seeds; 2 sheep from day 4: +$106, 4/8 — noise; 6 from day 4: −$708). The one separated
result runs the *other* way: **removing sheep costs −$1,688**, because the recovered slots
(5.4 cows + 1.4 sheep → 7.0 cows) buy cows worth less than the sheep they replace.

**Raising the sheep target is inert, not merely under-delivered** — asks of 2/4/6/8 all
buy exactly one sheep on day 27. `feedable_herd_growth` is a whole-herd cap
(`shed_wheat // 3 − herd`) whose headroom is already **negative from day 15**, and
`_animal_orders` serves SHEEP before COW. The binding constraint is wheat throughput, not
wool's market. **§1.6's stated reason was wrong for the third time in the same way** — "59
units of headroom, a third sheep sells into the floor" reads standing oversupply as a
season cap; wool's actual absorption is **142-394 units/season** (seed-dependent, because
YARN_STORE's unlock day is a random draw) and wool finishes 200-277 units *below* `I0` at
~$246, scarce all season even against a 7-sheep competitor. This time the conflation did
not change the answer. Evidence: `docs/research/simulation-results-sheep-portfolio.md`.

---

### The open question as originally raised (2026-08-11, now resolved above)

**The entire competitive field has inverted our portfolio, and milk is trading at double
its base price.** Not one opponent in 20 episodes ran 4+ geese (mean 0.7, max 3); 9 of 20
ran 4+ cows, and the top scorers run 6-11. Measured across all 20 episodes, **milk ends
the season at a mean $310 against its $160 base** (below `I0` in 20/20 — chronically
under-supplied), wool at $229 vs $200, while egg sits at $55 vs $50. At realized ladder
prices a cow is worth roughly **4x a goose per animal**, for fewer actions.

`agent-design.md` §1.6 sets cow = 0 and geese ≈ 20. **This is not yet evidence that §1.6
is wrong** — milk floors at just +76 units of oversupply, so the premium may be a
free-rider effect that vanishes the moment we compete for it (one episode already shows
wool at $1), and the under-supply may be an artifact of a field that is hours old. But
the project has never tested a cow, and this is the biggest unexplained gap in the data.
**Recommended next step is a measurement, not a portfolio change** — see the analysis
doc's §9.

**Two previously-held beliefs are refuted by the 20-episode data:**
- **R1's herd cap is not why we lose.** It reproduces exactly (peak geese mean 6.6, range
  5-8) but does **not** separate wins from losses (6.8 vs 6.5). It caps our level; it does
  not decide games.
- **Coop overbuilding does not steal crop tiles.** Behaviour is sharply bimodal (9
  episodes peak at 5-8 coops, 11 at 45-50), but a tile census shows **25-35 tiles sit
  empty every day** even in low-coop episodes. Tiles were never the constraint — crew
  throughput and the hour-9 planting cutoff are (§2.4a).

**Kaggle CLI, auth, membership — done, with one real bug found and fixed.** `kaggle` was
already a pinned dev dependency and credential files already existed, but auth failed
with a `UnicodeEncodeError`. Root cause: `~/.kaggle/access_token` was UTF-16-encoded with
a BOM (a classic PowerShell `Out-File`/`Set-Content` default-encoding trap), not a
missing or invalid credential. Decoded, confirmed the underlying token was the expected
plain-ASCII string, rewrote the file as clean ASCII. Auth then succeeded immediately.
`kaggle competitions list --group entered` shows `userHasEntered: True` — the competition
was already joined in an earlier session.

**Bundle — built and validated three independent ways.** `tar -czf submission.tar.gz
main.py agent/` produces **41.3 KiB** (99.96 MiB of headroom). Reproducibility confirmed
(two builds, byte-identical contents). Self-containment confirmed by extracting to a temp
directory and running `env.run()` from a **neutral working directory** — neither the
project root nor the extraction directory — using an absolute path to the extracted
`main.py`; confirmed `import agent` genuinely fails first (so the test isn't vacuous),
then confirmed both `env.run([..., "random"])` and `env.run([..., "starter"])` succeed,
`starter` reproducing the project-directory run's exact $47,123 seed-1 figure. Full
health checklist re-run against those same bundle-driven episodes: zero no-ops, zero
plant/animal losses, zero shed discards, worst turn 103.2 ms / 8.2 ms against the 1,000
ms `actTimeout`.

**Canary instrumentation — implemented in `main.py`, in a clearly delimited, removable
block.** Answers the two questions `agent-design.md` §6.1 has left open since the design
was written:
- **Engine-import probe.** Attempts `from kaggle_environments.envs.kaggriculture.
  kaggriculture import interpreter` at module load, reports lazily (`CANARY_ENGINE_
  IMPORT=OK`/`FAILED: <error>`) on `agent()`'s first call rather than at import time —
  Kaggle's per-turn stdout/stderr capture wraps the call to the agent function itself
  (traced in `kaggle_environments/agent.py`), not module-level import code.
- **Timing probe.** At 4 sampled turns (steps 100/300/500/700 of ~719), times
  `_CANARY_PROBE_CALLS = 10` real `interpreter()` calls on a deep-copied engine-format
  state, with deepcopy and interpreter cost timed **separately** so each can be compared
  against `agent-design.md` §2.3's two dev-machine baselines (0.39 ms deepcopy, 0.129
  ms/step interpreter-only) independently. Reuses our own private state as a structural
  stand-in for the opponent's, since theirs is never visible to us.
- **Cost measured before the design was trusted, not after.** A standalone benchmark on
  a real mirror self-play episode found worst observed probe cost ~22 ms at 10 calls
  (one noisy outlier hit ~108 ms at 20 calls) — shipped with 10. Re-confirmed once wired
  into the real `agent()` path: worst combined cost 14.9 ms on a full mirror episode.
- **A real local-testing gotcha found and worked around:** `env.run(..., debug=True)`
  takes a code path that does *not* redirect stdout/stderr into `env.logs` at all — 0
  canary lines captured that way vs 35 with `debug=False`, which is the mode that
  matches what `kaggle competitions logs` actually downloads.
- `tests/test_canary.py` (11 tests): local import baseline, log-once guard, well-formed
  output, cost bounded under 300 ms, **the probe never mutates the live observation**
  (a direct property test), interpreter failures inside the probe are caught not
  propagated, and canary code cannot change what `agent()` returns even if every canary
  function is made to raise.

**One finding flagged during Phase 5, resolved the same day.** The live Kaggle API had
reported the deadline as `2026-09-30` against `docs/spec.md`'s then-stated `2026-09-23`.
Confirmed against the official competition rules page: both dates are real. September 23
is the **Entry Deadline** (rule acceptance, already satisfied) and Team Merger Deadline;
September 30 is the separate **Final Submission Deadline** that actually governs code
submission — a week later than this project had planned against. `docs/spec.md` §1 now
carries the full timeline (Start Date, Entry/Team Merger Deadline, Final Submission
Deadline, the post-deadline evaluation window). This does not change Phase 5's urgency or
any submission-cadence recommendation — flagged for Phase 6 planning in
`docs/project_plan.md`'s Phase 5 section instead of silently adjusted.

**What's left, and why it stopped here:** the actual `kaggle competitions submit` call,
per explicit instruction not to run it this session — this is the project's first
externally-visible action on a live competition ladder, and every prior phase's mistakes
were recoverable by reverting a branch; a bad submission consumes a day's budget and
produces real ladder noise. Full handoff (exact commands, what to check, what to record)
is in `docs/project_plan.md`'s Phase 5 "Handoff" section.

---

**Superseded — Phase 4's closeout, kept for context (see the current-phase section above
for the Phase 4b figures that replace the $40,065 headline below):**

Phase 4 (Layer A / portfolio) reviewed and approved for merge 2026-08-11; v1 is
feature-complete and clears its gate. Measured over 20 episodes vs `starter` and 20 vs
`random`: mean $40,065 / $40,261, 20/20 above the $25,000 gate, 20W-0L-0T both arms,
zero no-ops/shed-discards/plant-losses, 57 animal losses total (2.85/episode, the one
unmet Done Means item). The merge review re-derived every load-bearing claim from its own
runs and corrected three diagnoses without changing any shipping decision: **R1** the
animal-loss regression's real cause is a feed gate that tests shed *stock* rather than
*flow*, not wheat's planting cutoff (now under Known Risks, owner Phase 6); **R2** §1.8's
melon sell floor is live (capped sells on 201 turns of mirror self-play) — only the
opponent-driven *variation* of it is inert; **R3** §1.9's volume figures were undercounted
~25% by a shed-delta metric, corrected to eggs ~144 / melon ~115 / fertilizer ~89.
A same-session housekeeping pass closed six follow-ups: `CLAUDE.md` moved to the
repository root, `main.py` gained an exception guard so a raising turn degrades to `PASS`
instead of forfeiting the episode, five duplicated policy thresholds were consolidated
into `constants.py` (CLAUDE.md rule 4), the assignment-order re-measurement harness was
fixed to use a genuine pre-fix baseline, a p95 double-multiplication bug was finished
being fixed, and Phase 3/4's header checkboxes were marked complete — with a new CLAUDE.md
rule 8 making that checkbox-marking step explicit so it doesn't recur.

**Superseded further — Phase 3's closeout:** three review passes, approved for merge with
245 tests passing. 15-seed measured state: animal losses 52 → 22, plant losses 11 → 9,
mean money $15,082 → $20,086, `postcondition_failures`/`shed_discard_events` 0/15. Phase
3.5 then shipped the land-purchase retry and deliberately withheld the assignment-order
fix pending real portfolio logic — the incident that produced CLAUDE.md rule 7.

## What's Done

**Game mechanics — verified against ground truth**
- Reference docs compiled under `docs/game/`; the real engine
  (`kaggle_environments/envs/kaggriculture/kaggriculture.py`, 1,063 lines) read in full
  and used as ground truth. **5 factual errors corrected** in
  `kaggriculture-how-to-play.md`, each with a source-line citation in its Changelog.

**Strategy and architecture — decided**
- `docs/research/strategy-analysis-critique.md` is authoritative where it conflicts with
  `strategy-analysis.md`. Key reversals: the two players farm *physically separate
  boards*; the engine runs at **0.129 ms/step full-board**, making search affordable;
  melon is a bounded prize, tomato/strawberry are traps. (Its "geese/eggs are the
  scalable engine" call was itself overturned 2026-08-11 — cows are; see §1.6.)
- `docs/architecture/agent-design.md` — the implementation document: committed portfolio,
  the three-layer module design, per-tier "done" definitions, non-goals, open risks.
- `docs/project_plan.md` — nine review-gated phases, updated in place.

**Code — Phases 0-4 and 4b merged to `master`; Phase 5 canary instrumentation on
`master`. The submitted bundle is older than `master` — see the banner at the top.**
- `agent/constants.py` — every engine constant, covered by `tests/test_constants.py`
  (assertions import the engine's own objects), plus the project's own policy
  thresholds in a separately-verified section.
- `agent/state.py` — `parse_observation` and `build_engine_state`; round-trip proven
  against the real `interpreter()` mid-episode.
- `agent/market.py` — price replica matching `market_price()` bit-for-bit across all 9
  products; sell sizing; validated opponent-volume reconstruction.
- `agent/actions.py` — all 15 guard-table rows, each recording rejections rather than
  failing silently.
- `agent/routing.py` (Layer B) — the priority loop, persistent greedy-nearest dispatch,
  shed-outward clustering, wheat-pickup-then-feed logistics, market orders, and (Phase 4)
  the two-pass distance-0 assignment order. **Plus (Phase 4c, merged 2026-08-13):
  `_wheat_topup_order` — a market `BUY_PRODUCT WHEAT` order that relaxes feed supply per
  §6.9; `feedable_herd_growth` itself is unchanged.**
- `agent/portfolio.py` (Layer A, Phase 4; animal engine reversed in Phase 4b) — standing
  quantities only, never one-shot flags; **ask 16 cows from day 4, geese target 0
  unconditionally** (Phase 4b, 2026-08-12; was 20 geese / 0 cows through Phase 4); always
  replant melon; `land_target = 2`; melon posture; the §2.5 liquidation schedule.
- `main.py` — the real Layer A → Layer B pipeline, behind an exception guard that
  degrades a raising turn to `PASS` rather than forfeiting the episode, plus (Phase 5)
  temporary canary instrumentation clearly delimited for later removal. **The live
  submission (`55469512`) now matches `master`** — cows plus the Phase 4c feed top-up.
- `agent/telemetry.py` — episode metrics, `run_log.jsonl`, the two-source no-op counter,
  board inspector.
- `submission.tar.gz` — **rebuilt 2026-08-13 from `master` after the Phase 4c merge**,
  105,741 bytes (~103 KiB), validated by fresh extraction (self-containment, both
  opponent smoke tests, full health checklist) and **submitted as `55469512`**, which is
  now the live agent on the ladder.
- **296 tests pass** (`uv run pytest`) on `master` — 286 from Phase 4b, +10 for the Phase
  4c feed top-up (regression test plus 9 guard/characterization tests).

## What's In Progress / Unfinished

- ~~Record the canary results into the design docs.~~ **Done 2026-08-13.**
  `agent-design.md` §6.1 and §2.3 now carry the measured derate (1.46x/3.16x, 80 probes,
  re-confirmed at 1.27x/2.62x on Phase 4c). All five of Phase 5's Done Means items are
  checked. **Note the rollout budget that closure recorded (~170 day-rollouts/turn) was
  itself corrected the same day by Phase 6's design pass** — it was derived from
  `interpreter()` cost alone and omitted `route_turn`. The real figure is **~20 candidates
  at 1-day depth**; see the current-phase section and §2.3.
- **Phase 6 is designed but not implemented.** `agent/planner.py` is an 8-line stub. The
  next action is porting `sim_planner_budget.py`'s validated reference implementations
  into it; nothing in the design remains open.
- **`docs/architecture/observability.md` not written.** `agent/telemetry.py`'s docstring
  documents the schema meanwhile.
- ~~Deadline discrepancy flagged, not resolved.~~ **Resolved** — see the current-phase
  section above. `docs/spec.md` §1 now states the full timeline.
- ~~**R1's feed-flow gate**~~ **Decided, implemented, reviewed and merged — Phase 4c,
  2026-08-13 (§6.9).** Four module constants, one `_wheat_topup_order` function, one
  insertion in `_market_orders` — `feedable_herd_growth`, `_FEED_DAYS_BUFFER`,
  `_sell_orders` and `portfolio.py` explicitly unchanged, exactly as scoped. The
  load-bearing regression test was confirmed to fail on pre-fix `master` (cow_target 8
  vs 16 byte-identical, 8/8 seeds) before the fix landed, and passes now. On `master`
  and live as `55469512`.
- **§1.8's unexercised posture rows** (needs a real melon opponent, which the ladder will
  provide) remain open by design, not overlooked.
- **A latent defect found incidentally during R1's pass, tracked not fixed:** nothing
  consults a plant's `max_lifespan_step`, so the router waters plants that are already
  decaying into `WEED`s. One wasted action per affected tile; cost unmeasured, so a
  hypothesis about the size, not a finding. Under Known Risks in `project_plan.md`.

## Next Steps

1. ~~Portfolio re-evaluation experiment.~~ **DONE 2026-08-11 — cows win decisively.**
2. ~~SUBMIT TO KAGGLE.~~ **DONE — three times over.** `55434445` (geese, 2026-08-11),
   `55444516` (Phase 4b cows, 2026-08-12), and `55469512` (Phase 4c cows + feed top-up,
   2026-08-13 — current). All `COMPLETE`. The repository, `master`, and the live
   submission now agree; see the top banner.
3. ~~Implement the cow portfolio.~~ **DONE and MERGED 2026-08-12 — Phase 4b.**
   `DayIntent.cow_target`, the two `routing.py` patches, `geese_target → 0` /
   `cow_target = 16` in `portfolio.py`, the `constants.py` entry with its rule 7
   evidence, test coverage, and a fresh acceptance baseline at
   `townCenterSellInterval: 24` all landed, reviewed and verified end-to-end through the
   real submission path.
4. ~~Close out Phase 5's bookkeeping.~~ **DONE 2026-08-13.** Measured derate (1.46x/3.16x,
   re-confirmed at 1.27x/2.62x on Phase 4c) written into `agent-design.md` §6.1, the
   rollout budget into §2.3, the vendor-or-import decision recorded, and Phase 5's Done
   Means all checked in `project_plan.md`. **The budget figure that closure recorded
   (~170 day-rollouts/turn) was superseded the same day** by Phase 6's design pass, which
   measured it end to end at **~20 candidates at 1-day depth** — see item 7.
5. ~~**R1's feed-flow gate**~~ **DECIDED, IMPLEMENTED AND MERGED — Phase 4c, 2026-08-13.**
   The wheat top-up shipped in `agent/routing.py`, reviewed at Phase 4b depth, merged to
   `master`, and is now what the live submission (`55469512`) runs: **$69,692 vs
   `starter` / $69,567 vs `random`, 20/20 above gate, 0 animal losses across all 40
   episodes**, up from Phase 4b's $59,644 / $59,386. The gate, `_FEED_DAYS_BUFFER`,
   `_sell_orders` and `portfolio.py` were left alone, as scoped — each was tested and
   each is worse.
6. ~~Test sheep/wool the way cows were just tested.~~ **DONE 2026-08-12 — Open Question 8
   closed, no production change.** The shipped 1-2 allocation stands; raising it was inert
   because the feed gate had no headroom left by day 15. **Its stated condition for
   reopening is now met** (item 5 lifts the herd to ~10), so the sheep-vs-cow split is a
   live question again — tracked as **Open Question 9**, together with whether
   `COW_TARGET = 16` is still right. Do not tune either target on §6.9's data: that pass
   varied the wheat supply, not the allocation, and its 8-vs-16 cells are $12 apart. The
   sheep doc's per-slot numbers were measured at a herd of 5-6 and may not hold at 10.
7. **Layer C / Phase 6 — DORMANT, do not resume by default.** Implemented, reviewed and
   approved 2026-08-14, but **shipped disabled**: v2 loses to v1 6W-44L-0T. The strategic
   ruling at the top of this file recommends **stopping investment in search**. Revisit
   only if the ladder analysis identifies a gap search uniquely addresses and time
   remains. If it is ever revived, three silent-fault paths are **prerequisites for
   enabling the flag** (see `project_plan.md`'s Phase 6 review outcome), and
   `_ROLLOUT_DAYS = 2` plus the two extra scoring terms must be re-derived in the
   **mirror** arm — their current evidence is 4 seeds in the `pass` arm.
8. **Phases 7-8 — second submission (canary removed), conditional v3.**

## Blockers / Open Questions

- ~~Unverified: the 8x hardware derate.~~ **RESOLVED by the canary, and written into
  §6.1/§2.3 2026-08-13.** Canonical: 1.46x `interpreter()`, 3.16x `deepcopy` (80 probes,
  geese-era), re-confirmed at 1.27x/2.62x on the Phase 4c build (16 fresh probes).
  Engine import works live (24/24); vendoring still recommended for upstream-pinning.
  (The 1.79x/5.00x figure this entry previously cited was the early 2-episode read, since
  superseded by the 80-probe figure — not a different measurement of the same thing.)
- **Local simulation still defaults to `townCenterSellInterval: 12` unless a harness sets
  24.** §6.8 records the live value, but nothing enforces it — any future melon work that
  forgets is measuring a game the competition is not running. The v1 acceptance numbers
  in §1.9/§5.3 were all taken at 12.
- **What is the right animal target and sheep/cow split at a herd of ~10? (Open Question 9,
  raised 2026-08-12.)** Every prior allocation result — including Question 8's per-slot
  wool-vs-milk comparison — was measured at a herd of 5–6, which R1's resolution moves. Do
  not tune `COW_TARGET` or `_SHEEP_TARGET` on §6.9's data: that pass varied supply, not
  allocation, and its 8-vs-16 cells are $12 apart under mirror.
- ~~Is §1.6's portfolio right?~~ **RESOLVED 2026-08-11: no — cows replace geese**
  (+$21,759, 8/8 seeds, mirror-decisive), **and implemented 2026-08-12** (Phase 4b,
  `phase-4b-cow-portfolio`, $59,644/$59,386 mean, 20/20 gate, 0 animal losses across 40
  acceptance episodes — merged 2026-08-12, not yet resubmitted). The cow rejection *did*
  rest on reading milk's 76-unit standing-oversupply threshold as a season cap.
  **Sheep/wool now tested too — Open Question 8 closed 2026-08-12, decision unchanged**
  (the same conflation was found in the sheep row's reasoning, but it did not change the
  answer; the real cap is the feed gate, i.e. R1 below).
- ~~**The feed gate is a stock test, not a flow test (R1).**~~ **RESOLVED, IMPLEMENTED
  AND MERGED — Phase 4c, 2026-08-13, and the framing was wrong.** The gate's negative
  headroom is *accurate* — wheat production is ~5.5 units/day against a herd of 5 eating
  5/day — so every flow-based redesign measured worse in both arms. The fix, shipped in
  `agent/routing.py` and now on `master`, is to buy the shortfall on the market, leaving
  the gate untouched: fresh acceptance confirms **$69,692 vs `starter` /
  $69,567 vs `random`, 0 animal losses across 40 episodes**, up from Phase 4b's $59,644 /
  $59,386. **The binding constraint was wheat supply, not the test that rationed it.**
  Decision, implementation and acceptance results in `agent-design.md` §6.9; see the
  resolved section above. Above a herd of ~8-10 the constraint becomes animal
  *placement* throughput — Layer B/C, not Layer A.
- ~~**Our late game has no engine.**~~ **REFUTED 2026-08-14 by 39 public episodes of
  `55469512`.** Income now **accelerates** $902/day (d10–20) → **$2,957/day (d20–29)**,
  where the geese-era build decayed $1,954 → $1,117. The cow herd plus the feed top-up
  built the compounding engine. **What remains open is its size:** strong opponents run
  $5,261/day, so we are at 56% of their late-game rate.
- **Animal placement throughput is the new binding constraint — and it is now measured.**
  `agent/routing.py:645` restricts `_fetch_animal_from_shed` to the farmer, one animal at
  a time. Live: **29.1% of turns hold a bought-but-unplaced animal while an empty
  structure stands ready**, mean backlog 1.38, against a 54.6%-idle afternoon crew. This
  is exactly what §6.9 predicted would bind once supply was relaxed; nobody had measured
  its size until now. **Primary next experiment** — see Current Standing above.
- ~~**Melon-race dynamics**~~ **RESOLVED 2026-08-14; the earlier finding no longer
  holds.** Contested melon (opp ≥16 tiles, n=15) now costs **nothing measurable**:
  $50,968 vs $50,451 uncontested, with our money curve identical at every checkpoint.
  Melon still crashes when contested (end price $7 vs $60) — we simply no longer depend on
  it. **Open Question 6 is weakly resolved in favour of always-replant.** The apparent
  83% win rate vs melon-heavy opponents is a **selection effect**, not a melon effect:
  those opponents field 6.5 animals against everyone else's 10.2.
- **Field maturity is no longer a hypothesis — it is happening, and it is outpacing us.**
  Between the two ladder datasets the field's mean output rose **+74%** against our
  **+64%**; underdeveloped opponents fell from **30% of matchups to 2.6%**; and **milk's
  mean end price fell $310 → $203** (base $160) as the field converged on cows. The cow
  decision remains correct, but the margin that justified it is thinner and still moving.
  **Rule 9 applies to every animal-allocation figure measured on 2026-08-11 prices.**
- **We have never beaten a top-tier opponent: 0W–12L against opponents scoring ≥$65k.**
  Their mean herd is 13.2 animals against our 10.1, and `corr(opp animals, opp money) =
  +0.645` is the strongest predictor in the dataset.
- ~~**No competitive intelligence.**~~ **PARTIALLY RESOLVED 2026-08-14.** The forum and
  notebook *pages* remain JS-rendered and unreadable (re-confirmed) — but the **Kaggle CLI
  reaches dataset files without JS**, and the competition has a public episode ecosystem
  this project did not know about: `georgymamarin/kaggriculture-episodes` (analysis-ready
  CSVs + a 4 GB replay parquet, refreshed daily, **66,000 seat-rows with per-episode
  ratings and published feature definitions**), Kaggle's own daily dumps
  (`kaggle/kaggriculture-episodes-2026-08-XX`, ~400–500 MB/day), and
  `raykkretzschmar/kaggriculture-reference-agents`. **We can now observe top-tier play
  directly instead of inferring it from our own rating-matched opponents.**
- **`STRAWBERRY` is absent from Layer A and this is now the largest known gap.**
  `portfolio.py`'s `_crop_targets` returns only WHEAT/CARROT/MELON. Every agent rated
  ≥1500 plants strawberry (100% at ≥5 tiles, 99.6–100% at ≥20); we plant 0. See the
  Portfolio Hole section at the top.
- **`CLAUDE.md`'s crop-portfolio guidance needs correcting once the experiment settles it.**
  "Skip tomato and strawberry" and the "62 units to the $1 floor" row are the load-bearing
  claims, and the second is a standing-oversupply threshold being read as a season cap —
  rule 9's fifth instance. **Not yet corrected in `CLAUDE.md`**, because the fix should
  land with measured evidence rather than on this analysis alone.
- **Is the top band's 100% strawberry adoption independent convergence, or one shared
  public-notebook lineage?** `stream_hashes.csv` in the same dataset (sha256 of each
  seat's action stream cut at turns 24/100/200/400/719) could settle it and was not
  pulled. Does not change whether the strategy wins — it is at the top of the ladder
  either way — but changes how much independent evidence the unanimity represents.
