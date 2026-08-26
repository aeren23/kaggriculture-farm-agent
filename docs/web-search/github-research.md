# GitHub / Public-Code Research — Kaggriculture Agents

**Date:** 2026-08-25
**Method:** WebSearch + WebFetch only (no authenticated Kaggle/GitHub API access). Every
claim below is either a direct quote/paraphrase of retrieved content, or explicitly
marked as a search-engine summary that could not be verified against the primary source.

## Bottom line

**No third-party GitHub repository containing a Kaggriculture agent implementation,
strategy analysis, or optimization code was found.** The only GitHub content that exists
for this competition is the official environment source in `Kaggle/kaggle-environments`
(which this project already has installed locally and treats as ground truth). Everything
else "public" for this competition lives on Kaggle itself (notebooks, a replay dataset),
and Kaggle's notebook pages are JavaScript-rendered SPAs that WebFetch could not pull
code out of — confirmed dead ends, not omissions. This is a genuine negative result.

---

## 1. Queries tried

**GitHub-targeted:**
- `github kaggriculture agent`
- `kaggriculture kaggle-environments github`
- `site:github.com kaggriculture`
- `"kaggriculture" agent.py strategy`
- `"kaggriculture" notebook agent github.com OR gist.github.com`
- `github.com/topics/kaggriculture`
- `"kaggriculture" "def agent" OR "class Agent" python`

**Kaggle / community-targeted (in case strategy write-ups exist off-GitHub):**
- `kaggle kaggriculture forum discussion strategy write-up`
- `"Kaggriculture Ladder" "What Top Bots Actually Do" kaggle`
- `kaggle.com/datasets/georgymamarin/kaggriculture-episodes`
- `"kaggriculture" reddit strategy bot code`
- `kaggriculture solution write-up top10 blog post`
- `"kaggriculture" kaggle code notebooks list submissions public`

**Direct fetches attempted:**
- `github.com/Kaggle/kaggle-environments/tree/master/kaggle_environments/envs/kaggriculture`
- `api.github.com/repos/Kaggle/kaggle-environments/contents/kaggle_environments/envs/kaggriculture`
- `raw.githubusercontent.com/.../kaggriculture/AGENTS.md`
- `raw.githubusercontent.com/.../kaggriculture/README.md`
- `kaggle.com/code/flexonafft/kaggriculture-adaptive-replay-agent`
- `kaggle.com/competitions/kaggriculture/discussion`
- `kaggle.com/code/pilkwang/kaggriculture-observable-economic-control` (with and without `?scriptVersionId=`)
- `github.com/quantiota/AI-Agent-Farm` (checked because it surfaced in results — see Dead Ends)

---

## 2. What was actually found

### 2.1 `Kaggle/kaggle-environments` — the official environment repo

URL: https://github.com/Kaggle/kaggle-environments
Path: `kaggle_environments/envs/kaggriculture/`

Confirmed via GitHub's contents API (`api.github.com/repos/.../contents/...`) to contain
exactly:
- `kaggriculture.py` (40,356 bytes) — the environment/engine source
- `kaggriculture.json` (6,002 bytes) — config
- `README.md` (26,824 bytes)
- `AGENTS.md` (13,708 bytes)
- `visualizer/` (directory, contents not enumerated)

**Important correction to expectations going in:** despite its name, `AGENTS.md` is
**not** a baseline-agent implementation or a set of shipped default agents — its content
(retrieved via `raw.githubusercontent.com`) is a "Getting Started" narrative: quadrant
unlocking, Fibonacci hire costs, watering/`FERTILIZE` mechanics, `CARE` banking, market
glut behavior, and the submission workflow (install → test locally → Kaggle CLI auth →
accept rules → submit `main.py`/tar.gz → monitor). No agent code, no default-agent
listing, no strategy recommendations. `README.md`'s retrieved content is likewise pure
mechanics documentation — action/observation schema, crop/yield tables, the market
pricing model (sqrt-scarcity / log-glut for wheat; hinge curves called out for
carrot/tomato/egg; $1-floor premium goods including strawberry/melon/wool) — no agent
code.

**Everything in both files is mechanics-reference material this project already has**
(and has already gone further than, per `docs/game/kaggriculture-how-to-play.md`'s
engine-verified changelog, which corrects several points where the doc and the live
1.32.7 engine disagree). Nothing here is new strategy content. No `starter.py`,
`random.py`, or other baseline-agent source file was surfaced by the directory listing —
if such files exist in the installed package (this project's `CLAUDE.md` references a
`starter` opponent), they were not located in this GitHub-only pass; the locally
installed package is the more reliable source for that, per the project's own
ground-truth rule.

**Caveat on how this was retrieved:** WebFetch could not render the GitHub `tree/` HTML
directory-listing page directly (returned a title-only summary); the file list above was
obtained from the GitHub REST API endpoint instead, which returns plain JSON and rendered
correctly. The two individual `.md` files were retrieved via `raw.githubusercontent.com`
and rendered as real prose, not just a title — moderately high confidence these summaries
reflect real content, though they went through WebFetch's summarizing model rather than
being read byte-for-byte.

### 2.2 Kaggle notebooks (not GitHub — noted because the task allows notebooks)

Search surfaced titles for several notebooks, but **WebFetch could not extract any code
or prose from any of them** — Kaggle's notebook viewer is a JS SPA; WebFetch's HTML→
markdown conversion only ever recovered the `<title>` tag, nothing from the rendered
body. Titles found, unverified beyond the title itself:

- `kaggle.com/code/bovard/kaggriculture-getting-started` — appears to be the official
  Kaggle-authored starter notebook (matches this project's own reference to a "getting
  started" doc). Title only; body unreachable.
- `kaggle.com/code/flexonafft/kaggriculture-adaptive-replay-agent` — title suggests a
  replay-based/imitation approach. **Note:** two separate WebFetch calls against the same
  URL returned two different titles ("Adaptive Replay Agent" vs. "Multi-Route Farming
  Agent"), which is either a notebook that was renamed between fetches or a caching/
  rendering inconsistency in the fetch tool — flagging this explicitly rather than
  picking one. Body unreachable either way.
- `kaggle.com/code/pilkwang/kaggriculture-observable-economic-control` — returned HTTP
  404 on direct fetch (both with and without the `scriptVersionId` query parameter seen
  in the search snippet). Could not confirm this notebook currently exists at that URL.
- A notebook search-snippet referenced a companion analysis notebook, **"Kaggriculture
  Ladder: What Top Bots Actually Do"**, described (per the search engine's summary of it,
  not a direct fetch — could not locate/fetch the notebook itself to verify) as reporting
  bank curves of top submissions, comparisons of top vs. mid-ladder bots, and regressions
  of final bank on early-game choices (first crop planted, first `HIRE`, first
  `BUY_LAND`). This is a **secondhand description of a description** — treat as a lead
  worth revisiting with an authenticated Kaggle session, not as a finding.

### 2.3 `kaggle.com/datasets/georgymamarin/kaggriculture-episodes`

A dataset (not code) of full public replays pulled from Kaggle's episode API, refreshed
daily. Per its retrieved description: one row per episode in `episodes.csv`
(`episode_id`, `create_time`/`end_time`, `state`, `type` —
`EPISODE_TYPE_PUBLIC`/`EPISODE_TYPE_VALIDATION` — plus per-seat `sub_N`/`team_N`/
`bank_N`/`rating_N`). Suggested uses in its own description: plotting bank curves,
comparing top vs. mid-ladder strategies, regressing final bank on early-game choices,
training an imitation model on (observation, action) pairs. This is a **dataset
description, not an analysis** — no actual strategy conclusions were retrieved, only the
dataset's own pitch for what could be done with it. It corroborates, but does not add to,
this project's existing `CLAUDE.md` note that a top-scoring public notebook "decodes to a
route reconstructed from public replay data."

---

## 3. Dead ends (explicit)

- **No GitHub repo, gist, or code snippet implementing a Kaggriculture agent was found
  anywhere**, under any of the query variants tried (name variants, `def agent`/`class
  Agent` code-search phrasing, topic-page lookup, reddit/blog write-up search).
- `github.com/topics/kaggriculture` does not exist as a topic page (search fell back to
  unrelated `agriculture-*` topics).
- `github.com/quantiota/AI-Agent-Farm` — surfaced by the first search — is **confirmed
  unrelated**: it's a physical/infra project (a homelab cluster of refurbished HP
  ProLiant MicroServers for distributed AI/crypto-quant workloads), not a Kaggriculture
  agent. Verified by direct fetch, not just the misleading name.
- The `pilkwang/kaggriculture-observable-economic-control` notebook 404'd on direct
  fetch — either private, deleted, renamed, or the URL from the search snippet was stale.
- `kaggle.com/competitions/kaggriculture/discussion` — the discussion forum index page —
  returned no extractable thread titles or URLs; WebFetch only got the page `<title>`.
  Same JS-rendering wall as the notebooks.
- No repository doing market-model analysis, price-curve reverse-engineering, or
  search/optimization for this specific game was found on GitHub. (This project's own
  `docs/research/` and `agent/market.py` already represent more market-model analysis
  than anything located in this search.)

---

## 4. Reliability assessment

- **High confidence:** the `Kaggle/kaggle-environments` file listing (via the GitHub
  REST API, structured JSON, not summarized HTML) and the raw-file fetches of `AGENTS.md`
  / `README.md` (plain markdown, not a rendered SPA) — these are as reliable as WebFetch
  retrieval gets.
- **Low confidence / unverified:** anything reported only as a search-engine snippet
  summary (the "Kaggriculture Ladder" notebook's described contents, the
  `adaptive-replay-agent` notebook's actual content) — none of these were confirmed by
  reading the primary source directly, because Kaggle's notebook pages would not render
  through WebFetch. **Do not cite these as findings in project docs** without an
  authenticated re-fetch (e.g., `kaggle kernels pull` via the Kaggle CLI, which this
  project already has set up for submission) to actually read the notebook `.ipynb`
  source.
- **Net assessment:** this was a genuine, thorough search across the plausible
  GitHub-indexed surface for this competition, and it came back essentially empty of
  third-party strategy code. The most likely explanation, given the competition's
  September 2026 deadline and small size, is that competitors are keeping agent code on
  Kaggle (notebooks/submissions) rather than mirroring it to GitHub, and that Kaggle's
  own notebook surface is not crawlable by a plain HTML fetcher. **If actual competitor
  code is wanted, the productive next step is the Kaggle CLI/API against the
  `kaggriculture-episodes` dataset and the specific notebook slugs identified above**
  (`bovard/kaggriculture-getting-started`,
  `flexonafft/kaggriculture-adaptive-replay-agent`), not further web search — this
  research pass has likely exhausted what plain search+fetch can surface.
