# Kaggriculture — Competition Mechanics & FAQ

> Covers how submissions work, how ranking/scoring works, final evaluation, prizes, and runtime hardware constraints. This content was discussed early in the project (before the formal "How to Play" doc existed) plus the official FAQ — combined here since they're all part of the same "how the competition actually works" picture.

---

## Submission Mechanics

- Each day your team can submit up to **5 agents (bots)** to the competition.
- Each submission plays **Episodes (games)** against other bots on the ladder with a similar skill rating.
- Skill ratings go up with wins, down with losses, and pull closer together on ties.
- To reduce the number of bots playing and ensure high-quality matching, **only the latest 2 submissions are tracked** (active in matchmaking).
- The latest 2 submissions are also what's used for **final leaderboard evaluation**.
- Every bot submitted continues to play episodes until the end of the competition — newer bots play a much more frequent number of episodes (to establish their rating faster).
- The leaderboard only shows your **best-scoring bot**; you can track all submissions individually on your Submissions page.
- When you upload a submission, a **Validation Episode** runs (agent plays against a copy of itself) to check it runs without errors. If it fails, the submission is marked `Error` — you can download agent logs to debug. Otherwise, it's initialized with a default rating and joins the matchmaking pool.

### Submission Limits (from FAQ)
- Submissions must be **at most 100 MiB**.
- **Daily submission limit: 5.**
- Only your **most recent 2** submissions are active (matchmaking + final eval).
- Your files are located in `/kaggle_simulations/agent/` at runtime — ensure all file imports are set appropriately relative to this path.

### Practical takeaway
Don't treat the 5/day limit as "use one per small tweak." Since only your last 2 submissions matter and each needs episodes played to establish a meaningful rating, it's better to submit meaningful iterations and let the rating stabilize for a day or two before submitting the next version. Over-frequent submitting means no version accumulates enough episodes to reflect its true strength.

---

## Ranking System

Each submission is assigned a **skill rating** (Elo-like system).

- **Winning** a match (having the most coins in the bank at the end of 720 turns) **increases** your skill rating; **losing decreases** it.
- The amount your rating changes depends on the **rating difference** between you and your opponent — beating a highly-rated agent boosts your rating more than beating a lower-rated one.
- **Ties** generally pull ratings closer together.
- **The actual coin difference in a match does NOT affect the rating change** — only the win/loss/tie outcome matters. Winning by 1 coin counts the same as winning by 10,000.

### Strategic implication
Because only the win/loss/tie outcome matters (not margin), high-variance "go big or go bust" strategies are not rewarded by the rating system itself. **Consistent, reliable win rate matters more than maximizing blowout margins.** A steadier, lower-risk agent that wins slightly more often than it loses will out-rate a volatile agent that sometimes wins huge and sometimes collapses.

---

## Final Evaluation

- At the submission deadline, additional submissions are **locked**.
- Games continue to run for **approximately two weeks** afterward to further reduce rating uncertainty, especially for newer agents.
- A **final Bradley-Terry tournament** is run on those episodes to produce the final leaderboard.

---

## Prizes

| Place | Prize |
|---|---|
| 1st | $5,000 |
| 2nd | $5,000 |
| 3rd | $5,000 |
| 4th | $5,000 |
| 5th | $5,000 |
| 6th | $5,000 |
| 7th | $5,000 |
| 8th | $5,000 |
| 9th | $5,000 |
| 10th | $5,000 |

**Note:** all top-10 places pay equally — this is not winner-take-all or steeply tiered. The realistic goal is **top 10**, not necessarily 1st place.

---

## Runtime Hardware Constraints (FAQ)

This is what your agent actually runs on during live competition — fully provided by Kaggle, **no deployment or server setup required on your end.** You submit code (`main.py` + optional extra files); Kaggle's infrastructure executes it against opponents automatically.

| Resource | Limit |
|---|---|
| HDD Space | 8 GiB |
| RAM | 6.5 GiB |
| vCPUs | 1.6 |
| Submission Size Limit | 100 MiB |

Also relevant (confirmed via local `kaggle_environments` config): `actTimeout` — roughly a **1-second time budget per action**, measured on this constrained hardware.

### What this means for strategy choice

| Approach | Fit under these constraints |
|---|---|
| Simple heuristic / rule-based | Comfortable — microseconds per decision |
| Lightweight search (shallow minimax, bounded MCTS) | Comfortable, but tune depth/rollout count to fit the ~1s/action budget |
| Heavy MCTS (large rollout counts) | Risky — 1.6 vCPUs may not sustain deep search within budget across all 720 turns |
| Deep RL | **Training** can happen offline on your own (GPU-equipped) machine. **Inference** at competition time must run fast on this weak CPU — keep the policy network small (e.g. a compact MLP), not a large/heavy architecture, or risk action timeouts |

---

## Local Testing vs. Live Competition

**Confirmed: the `kaggriculture` package installed via `pip install kaggle-environments` is the real reference engine — not a simplified test approximation.** The same interpreter code that runs locally (`kaggriculture.py`) is what Kaggle's servers execute during live matches. Local testing via `env.run(["main.py", "random"])` is a faithful simulation of live behavior.

> Note: the package also ships a separate `kaggriculture_beginner` environment — genuinely simpler/different rules, used for tutorial purposes. Don't confuse the two; this project targets full `kaggriculture`.

The **browser "Play in browser" demo**, by contrast, turned out to be visually confusing during hands-on testing (weed sprites easy to misread as healthy plants, unclear inventory-vs-shed distinction in the UI) even though its underlying rules matched the reference engine exactly once verified against source. Recommendation: prefer local Python testing + source inspection over the browser demo for anything non-trivial — it's faster and removes UI-driven misinterpretation risk.

---

## Money / Risk Clarification

Submitting or updating your agent carries **no financial risk** — prizes are determined only once, at final evaluation, after the deadline. Submitting isn't tied to money at all during the season; the only real cost of over-submitting is diluting your daily submission budget and not giving any one version enough episodes to reach a stable, representative rating.
