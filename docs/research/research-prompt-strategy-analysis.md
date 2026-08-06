# Research Task: Kaggriculture Strategy Analysis

## Context

You are analyzing a Kaggle simulation competition called "Kaggriculture" to produce a
strategy recommendation for an autonomous agent. This is a research and analysis task —
**do not write implementation code.** The output is a strategic design document that a
developer will use afterward to guide actual agent implementation.

**Official competition page:** https://www.kaggle.com/competitions/kaggriculture

If you have live web search available, use it — check the competition's Discussion
forum and any public notebooks for community-shared approaches, leaderboard activity,
or clarifications the organizers have posted that aren't captured in the docs below.
Community forum posts are a common source of non-obvious implementation gotchas in
Kaggle simulation competitions specifically — worth checking even if this doc set is
already thorough. If web search isn't available in this session, proceed from the local
docs alone and note in your output that live research wasn't performed.

Before doing anything else, read these files in full, in this order:

1. `docs/game/how-to-play.md` — complete game mechanics, market pricing function, turn
   processing order, observation format, and a verified inventory-flow cheat sheet
2. `docs/game/getting-started.md` — local testing and submission workflow
3. `docs/game/quick-start-agent.md` — a minimal example agent (single-tile wheat loop)
4. `docs/game/competition-mechanics-faq.md` — submission limits, ranking/rating system,
   final evaluation process, prizes, and runtime hardware constraints
5. `CLAUDE.md` — project goals, constraints, and development rules already established

Do not skim. The rules contain non-obvious mechanics (e.g., `SELL` reads from shed but
`FEED` reads from inventory; a plant's unwatered-day counter starts at 1 on the planting
day itself) that materially affect which strategies are viable. Cite the specific
mechanic when your reasoning depends on it.

## Constraints You Must Design Within

- **Hardware:** 1.6 vCPUs, no GPU, 6.5 GiB RAM, ~1 second per-action time budget, across
  a full 720-turn episode. Any proposed approach must be evaluated against whether it can
  realistically execute within this budget — say so explicitly if you're unsure and flag
  it as something to benchmark rather than assume.
- **Scoring:** the competition uses an Elo-like skill rating. Only win/loss/tie outcome
  matters — margin of victory (coin difference) has zero effect on rating. This should
  shape the objective function your strategy optimizes for: consistent win rate over
  high-variance/high-reward plays.
- **Shared market:** both players draw from and sell into the same market inventory —
  the opponent's actions move your prices. Any strategy analysis should account for this
  (it's not a single-agent optimization problem).
- **Submission budget:** 5/day, only the latest 2 submissions active. Iteration speed
  matters less than getting a small number of submissions right.

## Research Questions to Answer

### 1. Strategy space
What are the distinct classes of strategy available for this game, and what are the
real tradeoffs between them given the constraints above? At minimum, evaluate:
- Pure heuristic / rule-based (hand-tuned priority system)
- Search-based (minimax, MCTS, or other) over the farm-management + market-timing
  decision space — assess realistic search depth/breadth given the 1-second budget
- Learned approaches (RL via self-play, or a learned value function feeding a shallow
  search) — assess training cost, inference cost, and whether a policy small enough to
  fit the runtime budget is plausible
- Hybrid approaches (e.g., heuristic macro-strategy + local search for tile-level
  execution)

For each, give a genuine assessment of viability under this specific hardware/time
budget — not a generic pros/cons list copied from general game-AI literature.

### 2. Precedent from comparable competitions
Kaggle has run several past simulation/multi-agent competitions with similar structure
(e.g., Halite, Lux AI Challenge, Kore Fleets, Hungry Geese, Santa competitions). Research
what strategy classes top finishers in these competitions actually used, and what
lessons transfer to Kaggriculture specifically. Where the analogy breaks down (e.g.,
Kaggriculture's economy/market mechanic doesn't exist in most of those games), say so.

### 3. Decomposing the decision problem
Kaggriculture bundles several sub-problems: land/tile allocation, crop/animal portfolio
selection, watering/feeding scheduling, hand-hiring economics, and market timing (when
to sell, especially for premium goods that crash hard on oversupply per the price
function). Propose a decomposition — which of these are best solved independently with
simple rules, and which genuinely require joint optimization or lookahead? Justify with
the actual price function and yield mechanics from the docs, not generic assumptions.

### 4. Exploiting the shared market and opponent modeling
Given that the market is shared, is there value in modeling or reacting to opponent
behavior (e.g., diversifying away from crops the opponent seems to be flooding)? Is this
worth the complexity, or does a robust single-agent strategy dominate regardless of
opponent behavior? Reason from the price function's asymmetry (premium goods crash hard
on gluts; staples absorb them).

### 5. A concrete recommendation
Conclude with a specific, opinionated recommendation for the MVP architecture — not a
menu of options. State what the first working version should be, why, and what the
realistic next iteration after that looks like. Be concrete about the decision boundary
where you'd escalate from heuristic to search, or from search to a learned component.

## Output Format

Write the result as a markdown file suitable for `docs/research/strategy-analysis.md`.
Structure it with clear headers matching the five questions above, plus a short
executive summary at the top (5-8 sentences, the recommendation and why). Use citations
or specific references to the game mechanics (crop names, price function values, turn
budget numbers) wherever a claim depends on them — don't make claims that could apply to
any generic simulation game.

Do not hedge into a non-answer. The deliverable is a decision, with reasoning, not a
balanced survey that avoids committing.