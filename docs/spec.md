# Project Specification — kaggriculture-farm-agent

> **Single source of truth** for project goals, competition mechanics, and runtime
> constraints. `CLAUDE.md` references this file rather than repeating its contents —
> if a fact here conflicts with any other document, **this file wins**.
>
> Scope note: this file covers *what we are building against* (goals, rules, hardware).
> It does not cover *how the game works* (see `docs/game/kaggriculture-how-to-play.md`,
> with the engine as ground truth) or *what strategy we chose* (see
> `docs/research/strategy-analysis-critique.md`).

---

## 1. Project Goal

Build an autonomous farming/trading agent for the Kaggle **"Kaggriculture"** simulation
competition.

**Target: a consistent top-10 finish, optimized for reliable win rate — not maximum
score.** All top-10 places pay identically, and the rating system is indifferent to
margin of victory (§3), so a steady agent that wins slightly more often than it loses
out-ranks a volatile agent that alternates blowout wins and collapses. Design decisions
should be evaluated against *win probability*, never against expected coin total.

- **Competition page:** https://www.kaggle.com/competitions/kaggriculture
- **Total prize pool:** $50,000

**Timeline** (source: the official competition rules page, confirmed 2026-08-11 by the
developer). **All dates are 11:59 PM UTC on the stated day** — the one place in this
project where UTC matters, since every turn/day boundary the game itself defines is
UTC-agnostic (`CLAUDE.md`'s Game Mechanics section):

| Date | Event |
|---|---|
| July 29, 2026 | Start Date |
| **September 23, 2026** | **Entry Deadline** — competition rules must be accepted by this date to compete. Also the **Team Merger Deadline** — last day to join or merge teams. *Already satisfied for this project*: `kaggle competitions list --group entered` confirms `userHasEntered: True`. |
| **September 30, 2026** | **Final Submission Deadline** — last day agent *code* can be submitted. **This is the date every "the deadline" reference elsewhere in this project's docs means when discussing submission urgency** — not the Entry Deadline above, which is a week earlier and governs rule acceptance only. |
| October 1 – ~October 15, 2026 | Games continue running (or until leaderboard convergence) to reduce rating uncertainty — §5 below. |
| End of that window | Leaderboard is final. |

> **Correction, 2026-08-11.** This section previously stated a single "Entry deadline:
> September 23, 2026" with no distinction from the code-submission deadline. The two are
> different dates a week apart. Every place in this project's planning documents that
> used "the deadline" to argue submission urgency meant the Final Submission Deadline —
> now confirmed as September 30, 2026 — even though the date recorded at the time was
> September 23. The discrepancy was first surfaced (but left unresolved, for lack of
> certainty) during Phase 5's canary work, then confirmed here against the official rules
> page. Full record: `docs/project_log.md`.

---

## 2. Prize Structure

| Place | Prize |
|---|---|
| 1st – 10th | **$5,000 each** |

**All top-10 places pay equally.** This is not winner-take-all and not steeply tiered.
The practical consequence: there is no economic reason to pursue 1st place over 10th.
Effort is better spent reducing variance and avoiding catastrophic losses than chasing
the top of the leaderboard.

---

## 3. Scoring Mechanism

Each submission carries an **Elo-like skill rating**.

- **Win condition per episode:** most coins banked at the end of 720 turns. Ties possible.
- Wins raise the rating, losses lower it, ties pull ratings closer together.
- Rating change scales with the **rating gap** between opponents — beating a
  higher-rated agent gains more than beating a lower-rated one.
- **Coin margin has zero effect on rating.** Winning by 1 coin is identical to winning
  by 10,000.
- **Unsold inventory does not count** toward the final total — only banked money does.

**Strategic implication:** high-variance "go big or go bust" play is not rewarded. This
is the central constraint shaping the objective function: optimize consistency.

---

## 4. Submission Rules

- **Daily limit:** 5 submissions per team per day.
- **Only the latest 2 submissions are active** — in matchmaking *and* in final
  evaluation. The leaderboard displays only your best-scoring bot.
- **Maximum submission size:** 100 MiB.
- At runtime, submitted files live at `/kaggle_simulations/agent/` — set import paths
  relative to that.
- On upload, a **Validation Episode** runs (agent vs. a copy of itself). Failure marks
  the submission `Error`; agent logs are downloadable for debugging.
- Every submitted bot keeps playing episodes until the competition ends; newer bots play
  more frequently to establish a rating faster.

**Practical consequence:** do not spend the 5/day budget on small tweaks. Because only
the latest 2 count and each needs episodes to reach a stable rating, submit *meaningful*
iterations and let each settle for a day or two. Over-submitting means no version
accumulates enough episodes to reflect its true strength.

**Financial risk:** none. Prizes are determined once, at final evaluation after the
Final Submission Deadline. The only cost of over-submitting is rating noise.

---

## 5. Final Evaluation

1. At the **Final Submission Deadline (September 30, 2026, §1)**, further submissions
   are locked.
2. Episodes continue running from **October 1 through approximately October 15, 2026**
   (or until leaderboard convergence) to reduce rating uncertainty, especially for newer
   agents.
3. A final **Bradley-Terry tournament** over those episodes produces the final
   leaderboard.

---

## 6. Runtime Hardware Constraints

This is what the agent executes on during live competition. Kaggle provides all
infrastructure — no deployment or server setup is required.

| Resource | Limit |
|---|---|
| vCPUs | **1.6** (no GPU) |
| RAM | 6.5 GiB |
| HDD | 8 GiB |
| Submission size | 100 MiB |
| `actTimeout` | **~1 second per action** |

The ~1s budget applies to **every one of the 720 turns**, measured on this constrained
hardware.

> **These limits apply to inference only.** Local development and any model training are
> unconstrained — a CUDA-capable machine is available. The constraint is what the
> *submitted agent* may consume per action, not what producing it may consume.

For measured throughput of the reference engine under these constraints — and what it
implies for search feasibility — see the Runtime Constraints section of `CLAUDE.md`.

---

## 7. Local Testing Fidelity

The `kaggriculture` environment installed via `pip install kaggle-environments` is the
**real reference engine**, not a simplified approximation. The same interpreter code that
runs locally is what Kaggle's servers execute during live matches, so
`env.run(["main.py", "starter"])` is a faithful simulation of live behavior.

Two cautions:
- The package also ships a separate **`kaggriculture_beginner`** environment with
  genuinely different, simpler rules, used for tutorials. This project targets full
  `kaggriculture`. Do not confuse them.
- Prefer local Python testing and source inspection over the browser "Play in browser"
  demo. The demo's rules match the engine, but its UI is easy to misread (weed sprites
  resemble healthy plants; the inventory-vs-shed distinction is unclear).
