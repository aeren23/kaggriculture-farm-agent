# Kaggriculture — Public Strategy Research (Forum / Web)

Date: 2026-08-25
Method: `WebSearch`, plus `WebFetch` — both directly on `kaggle.com` and, once that
proved unworkable, proxied through the `r.jina.ai` headless-render reader
(`https://r.jina.ai/<target-url>`). See "Dead ends" for why the proxy was needed.

---

## 1. What was searched

- `Kaggriculture Kaggle competition discussion strategy`
- `Kaggriculture Kaggle forum`
- `site:kaggle.com kaggriculture discussion`
- `Kaggriculture top solution write-up strategy melon strawberry`
- `Kaggriculture github repo agent`
- `Kaggriculture reddit`
- `"kaggriculture" strategy tips agent hire hands`
- `"kaggriculture/discussion"`
- `kaggle kaggriculture "top 10" leaderboard rating agent strategy notebook`
- `kaggriculture bank curve compounding day early hire land`
- `"Kaggriculture Ladder" "What Top Bots Actually Do"`
- `kaggriculture "elbow_day" OR "peak_crew" OR "total_hires"`
- `Kaggriculture kaggle code notebook ladder analysis top bots`
- `"1st Place Currently - Submission Strategy for beginners" kaggriculture`
- `"End-to-End RL Is Harder Than It Looks" kaggriculture`
- `"Inferring Opponent Inventory Quantity" kaggriculture`
- Direct `WebFetch` on: the competition overview page, `/discussion`,
  `/discussion?sort=recent-comments`, `/leaderboard`, three `/code/...` notebook
  pages, and the `georgymamarin/kaggriculture-episodes` dataset page.
- `r.jina.ai`-proxied `WebFetch` on the discussion list and eight individual
  discussion threads (URLs below).

---

## 2. Dead end, stated explicitly: Kaggle is a JS SPA, `WebFetch` cannot read it directly

Every direct `WebFetch` call to a `kaggle.com` page — the competition overview,
`/discussion`, `/discussion?sort=recent-comments`, `/leaderboard`, `/code/...`
notebook pages, and the episodes dataset page — returned **only the `<title>` tag**
and nothing else (e.g. `"Kaggriculture | Kaggle"`). Kaggle renders all real content
client-side; `WebFetch` fetches raw HTML and does not execute JavaScript, so none of
the actual page body is visible to it. This is a hard, confirmed dead end for the
direct approach — not a fluke, it was consistent across ~8 separate URLs.

**Workaround used:** proxying through `https://r.jina.ai/<url>`, a headless-render
reader service that executes the target page's JS and returns rendered markdown.
This worked for the discussion list (reliably) and for roughly half of the
individual thread fetches (see §4) — the other half consistently returned empty
content even after 2-4 retries each, which looks like a size/timeout limit on the
proxy's free tier rather than anything about this project's queries. One fetch
(discussion `737038`, "RL model release (working link)") returned content that was
**obviously fabricated/hallucinated** by the summarizing model — a narrative about
a hotel suite lease in Greece, totally unrelated to Kaggriculture. That result is
flagged and excluded below; it is not real thread content and should not be trusted
as a source under any circumstance.

Kaggle's notebook (`/code/...`) pages were **not** re-tried through the `r.jina.ai`
proxy due to time budget — only direct `WebFetch` was tried on those (title-only).
This is a real, unexplored lead for a future session, not a confirmed dead end.

`WebSearch`'s own synthesized answers repeatedly surfaced specific, technical detail
(column names, exact definitions) about the `georgymamarin/kaggriculture-episodes`
dataset that reads as genuine (Google's crawler does render JS, unlike `WebFetch`),
but this project could not independently verify that text against the live page —
direct `WebFetch` returned title-only, and the one `r.jina.ai` attempt on that
dataset page also came back empty. Treat that dataset-description material as
**second-hand, plausible-but-unverified**, not as a directly-read source.

---

## 3. What the discussion forum actually contains (verified via `r.jina.ai`)

Successfully rendered `https://www.kaggle.com/competitions/kaggriculture/discussion`
and recovered real thread titles, authors, reply counts, and URLs:

| Title | Author | Replies | URL |
|---|---|---|---|
| How to get started + Competition's Official Discord (pinned) | María Cruz | 9 | `.../discussion/730708` |
| Comment on the final evaluation for this competition (pinned) | María Cruz | 4 | (URL not captured) |
| 1st Place Currently - Submission Strategy for beginners | Ryo Hasegawa | 8 | `.../discussion/736219` |
| End-to-End RL Is Harder Than It Looks: Many Replays from Leaderboard, but Not Much to Learn From | dzjiann | 24 | `.../discussion/736567` |
| RL of Meta Agent: 960 Matchups and a PPO Plateau | dzjiann | 5 | `.../discussion/736439` |
| RL seems to have a very low ceiling and is extremely prone to noise interference | 那个男人 | 6 | `.../discussion/736917` |
| Could the game's rating system be improved? | 守银摄金难铜 | 6 | (URL not captured) |
| Is Pure Self-Play PPO viable? | NNMax | 21 | `.../discussion/734952` |
| Hello! It's nk. | nk | 1 | (URL not captured) |
| The Daily Top Episodes dumps and my API-crawled corpus stopped overlapping on Aug 9 | Georgy Mamarin | 0 | (URL not captured) |
| Discussion of the education value of my Kaggle experience | Tommy Mancino | 1 | (URL not captured) |
| Inferring Opponent Inventory Quantity and Uncertainty from Public State | dzjiann | 0 | (URL not captured) |
| RL model release (working link) | Foodle Jang | 3 | `.../discussion/737038` (fetch returned garbage — see §2) |
| Hello everyone from Japan! | nk | 4 | (URL not captured) |

This list itself is a finding: **the forum skews almost entirely toward "is RL
viable here" debate, not heuristic/portfolio strategy.** There is no thread titled
anything like "melon strategy" or "crop portfolio" — consistent with this project's
own architecture note that the top of the leaderboard runs recorded routes / RL
hybrids, not hand-tuned heuristics.

---

## 4. Content actually retrieved from individual threads

### 4a. "RL of Meta Agent: 960 Matchups and a PPO Plateau" (dzjiann, `discussion/736439`)

Fetched successfully. Author's PPO-trained meta-agent plateaued despite healthy
training statistics; their diagnosis:

- The agent must **"select and switch between high-scoring public trajectories"
  before observing opponent behavior**; once committed to an opening branch,
  **"prefix constraints remove most alternative continuations."**
- A rock-paper-scissors cycle among named opponents/openings: **"Public B85 beats
  Andrews 2883, which beats Kaito v35, which beats Public B85"** — with records
  **30-2, 21-11, 24-8** respectively.
- Diagnostic regression: **opponent identity + opening choice together predicted
  outcome at 67.5% accuracy, vs. 56.5% for either factor alone** — i.e. the
  interaction term dominates either main effect.
- Interpretation offered: the resulting policy entropy may not be a training
  failure but **"a reasonable mixed strategy"** — effectively a Nash equilibrium
  over opening choice, since no opponent information is available at turn 0.

**Read on this:** "Public B85" almost certainly refers to the same public
route-notebook lineage this project already adopted into `agent_route/`
(base85-encoded trace — matches CLAUDE.md's `_TRACE` blob description). "Kaito v35"
plausibly corresponds to the `kaitofukami` notebook this session also found via
search (`15/16 Strict-Future | v25 Meta Reset`, later re-fetched as a *different*
auto-generated title `20/20 First-16 Reset | v47 Sparse Capital Split` — the title
changes per version, consistent with a frequently-iterated route-trace submission,
not a static writeup). This corroborates the project's existing read that the
competitive field's openings are a small, enumerable set of known public
trajectories rather than emergent heuristic play — useful confirmation, not new
information for the plan.

### 4b. "Is Pure Self-Play PPO viable?" (NNMax, `discussion/734952`)

Fetched successfully. OP asks about self-play PPO and reward-shaping risk
(recovery-focused rewards trapping into local optima; long-horizon rewards risking
the same). Responses summarized by the fetch:

- Most respondents report **PPO underperforms rule-based play**. One: **"PPO model
  is stuck around 20k"** vs. their rule-based approach earning **"over 150k."**
- Another: **"my PPO isn't working well,"** only marginal improvement over a weak
  imitation-learning baseline.
- Structural point raised: **"Kaggriculture has a long 720-turn horizon"** requiring
  an estimated **"10M+ games of experience"** to discover multi-step strategies —
  sample throughput is the bottleneck, not algorithm choice.
- One participant reports **100k earnings** from a **"hybrid of both rule based and
  PPO."** Another uses two specialized policies (task selection + trading) layered
  on rule-based movement control.
- Stated consensus in the thread: hybrid (deterministic rules for clear decisions +
  learned components for ambiguous ones) is the promising direction; pure RL
  struggles with this game's characteristics.

**Read on this:** directly relevant and actionable-adjacent — it's independent
forum confirmation (not just this project's own benchmarking) that a pure-RL
approach is a known trap in this specific competition, and that money figures like
"20k" vs "150k" are the scale mid-field vs. a working rule-based/hybrid agent
operates at. It does **not** name specific crop/animal tactics.

### 4c. "1st Place Currently - Submission Strategy for beginners" (Ryo Hasegawa, `discussion/736219`)

Only partially recovered — most fetch attempts on this thread returned empty
content; one attempt succeeded and reported the thread is about **ladder/rating
meta-strategy, not in-game farming tactics**: Elo convergence patterns, submission
timing, and score interpretation vs. noise. The one directly quoted line recovered:

> **"Optimize win probability against the bots near your target rating, not mean
> coin totals."**

**Read on this — this is the single most useful finding of the whole search.** It
is the self-reported top-ranked player independently stating the exact same
correction this project already made and logged in `CLAUDE.md`'s Architecture
section: that head-to-head win-rate against the relevant part of the ladder is the
metric that matters, and it diverges from (and inverts, per this project's own
measurement) mean-bank/coin-total comparisons. This is external corroboration from
the person actually holding 1st place, for a decision this project made from its
own replay analysis — worth citing as independent confirmation, not as new
strategy information to act on.

### 4d. Pinned "How to get started + Competition's Official Discord" (María Cruz, `discussion/730708`)

Fetched successfully — standard Kaggle onboarding boilerplate. Only notable
content: an official Discord exists (`discord.gg/kaggle`); private sharing of
competition code/data outside your team is not permitted there even though general
discussion is; and the forum (not Discord) is the expected home for "important
questions, insights, writeups, and other valuable conversation" because Discord
isn't officially monitored. No strategy content.

---

## 5. Threads that could NOT be retrieved despite repeated attempts

Each of these was attempted 2-4 times through the `r.jina.ai` proxy with varied
prompts; every attempt returned empty/title-only content. Given the reply counts,
these are plausibly the most valuable remaining threads and are worth another pass
in a future session (possibly at a time when the proxy is less loaded, or via an
authenticated Kaggle API/session instead of an anonymous reader proxy):

- **`discussion/736567`** — "End-to-End RL Is Harder Than It Looks: Many Replays
  from Leaderboard, but Not Much to Learn From" (dzjiann, **24 replies** — the
  single most-discussed thread on the whole board). Title alone strongly suggests
  it directly addresses this project's own open question about learning from
  leaderboard replay data. **Unread — flagged as the top follow-up target.**
- **`discussion/736917`** — "RL seems to have a very low ceiling and is extremely
  prone to noise interference" (6 replies). Unread.
- **`discussion/736932`** — "Could the game's rating system be improved?" (6
  replies). Unread; URL not even captured, would need re-listing.
- **`discussion/737038`** — "RL model release (working link)" (3 replies). One
  fetch attempt returned clearly fabricated content (see §2) and must be
  disregarded; the real thread content is still unknown.
- Threads with URLs not captured at all: "Comment on the final evaluation for this
  competition" (pinned, 4 replies), "The Daily Top Episodes dumps..." (Georgy
  Mamarin, 0 replies — likely a dataset-maintenance note, low priority), "Inferring
  Opponent Inventory Quantity and Uncertainty from Public State" (dzjiann, 0 replies
  — title suggests it could be relevant to the project's existing melon-race
  detection logic, worth a look), and two "Hello from Japan" introduction threads
  (low priority).

## 6. Other dead ends

- **Kaggle notebooks named as strategy-relevant** (`kaggriculture-adaptive-replay-agent`,
  `kaggriculture-observable-economic-control`, `kaitofukami/15-16-strict-future-v25-meta-reset`)
  — direct `WebFetch` returned title-only for all three; `pilkwang`'s notebook
  404'd outright on a later fetch (may have been deleted, superseded, or the
  `scriptVersionId` in the URL expired). The `kaitofukami` notebook's title
  changed between two fetches minutes apart, indicating an actively-versioned
  submission rather than a static writeup — not re-fetched via the proxy due to
  time budget.
- **No independent blog/writeup content found.** The only non-Kaggle article
  surfaced repeatedly was a marketing piece ("Kaggriculture: Win $5,000 by Teaching
  an AI to Run a Farm? Yes, It's Real." — HustleAI Lab) which is announcement-level
  content with no strategy substance.
- **No Reddit discussion found.** Search returned only Kaggle/X/Twitter links.
- **GitHub search turned up nothing project-specific** — no public repo of a
  Kaggriculture agent implementation was found.

---

## 7. Assessment of source reliability

| Source | Reliability | Notes |
|---|---|---|
| Discussion thread list (titles/authors/URLs) | **High** | Directly rendered via proxy, internally consistent across two separate fetches. |
| Thread 736439 content (PPO plateau) | **Medium-high** | Retrieved cleanly once; content is internally coherent and consistent with this project's own read of the field (recorded-route openings). Not independently cross-checked against a second fetch of the same thread. |
| Thread 734952 content (self-play PPO) | **Medium-high** | Same caveat — one clean fetch, plausible and specific (named numbers like "20k" vs "150k"), not cross-checked. |
| Thread 736219 quote (win-probability framing) | **Medium** | Only one short quote recovered from several attempts; the surrounding claims (Elo mechanics discussion) are a paraphrase by the fetch tool's summarizing model, not a verbatim transcript. The one quoted sentence is short and specific enough to trust as close-to-verbatim. |
| Thread 730708 (Discord/onboarding) | **High** | Boilerplate, low-stakes, internally consistent with known Kaggle norms. |
| Thread 737038 fetch result | **Do not use** | Confirmed fabricated/hallucinated by the fetch tool — unrelated content about a hotel lease. Treated as noise, not evidence. |
| `WebSearch`-synthesized claims about the `georgymamarin` dataset's columns | **Low-medium, unverified** | Plausible and specific, appeared consistently across multiple independent queries (suggesting it reflects real indexed page text), but never directly read from the source page myself. |
| Everything else (marketing article, X/Twitter posts, general search summaries) | **Low** | Announcement-level only; no strategic content. |

---

## 8. Bottom line for the project

The forum does **not** contain a "here is the winning crop/animal portfolio" thread
— the entire visible discussion is about whether RL works at all in this game, not
about heuristic tuning. The two actionable, load-bearing findings from sources
actually read in this pass:

1. **Independent confirmation from the current 1st-place player** that the
   competitive metric that matters is win probability against nearby-rated
   opponents, not mean coin/bank totals — the same correction already adopted in
   this project's architecture (§"Architecture — Decided" in `CLAUDE.md`).
2. **Forum consensus (from `734952`) that pure self-play PPO underperforms
   rule-based/hybrid agents** in this specific game, citing the 720-turn horizon
   and huge sample requirement as the structural reason — external corroboration
   for this project's own "do not build an RL policy over the raw action space"
   decision, from a different angle (training cost/sample-efficiency rather than
   action-space encoding difficulty).

Nothing found here contradicts or should change this project's current plan. The
most promising unexplored lead is `discussion/736567` (24 replies, directly titled
around "replays from leaderboard, but not much to learn from") — worth a dedicated
retry in a future session.
