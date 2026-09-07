# P6 — the package is the ceiling, and two of my own conclusions were wrong

**Date:** 2026-09-07 · Continues
[`p2-p3-the-draw-sets-the-bank-not-the-margin-2026-09-07.md`](p2-p3-the-draw-sets-the-bank-not-the-margin-2026-09-07.md)
· **Corrects step-13 §1 and an operational mistake I made on 2026-09-05.**

---

## 0. Two corrections first

**(a) Fingerprint clustering cannot identify an agent, and both of this project's readings of it
were wrong.** Measured on our own builds, five seeds each, self-play:

    cut    distinct hashes produced by ONE agent
    t24    1        t100   1        t200   2        t400   5        t719   5

So **t400 and t719 identify episodes, not agents** — "92 distinct routes among 94 top-100 teams"
is what that metric returns regardless of who is playing, and step-13 §1's "we match zero of the
top-100 past day 4" was measuring seed noise. But the *original* reading was not right either:
t100 is deterministic yet it is only an **opening**, and **29,716 episodes** in the corpus share
one of our four t100 hashes. Necessary, nowhere near sufficient. **There is no cut in this
dataset that establishes agent identity.**

**(b) I pushed our best build out of the active pair.** `docs/spec.md` §4: *"Only the latest 2
submissions are active — in matchmaking and in final evaluation."* Our submissions by date:

    56035225  09-05  P0 agent_route  1330.7   <- active
    55923346  08-31  frontier        1348.0   <- active
    55868012  08-29  agent_v48       1548.4   <- displaced by P0

P0 was a correct experiment and it answered its gate, but submitting it evicted `agent_v48` — the
build that both the ladder and a 20-seed head-to-head (18–2) name as our strongest. **Re-submitting
v48 recovers roughly 200 points of standing for one of five daily slots.**

## 1. The test fingerprints cannot do

Take a real episode of a high-rated team, feed **their own observations** to **our** agent, and
compare actions turn by turn. Same world state, two policies. Two mechanics the replay format
imposes, both found by reading the first three turns instead of trusting the totals:

* replays omit `observation["step"]`, and our agent advances its schedule from it — without it
  the agent repeats its day-0 action for 720 turns and reports a meaningless 0% match;
* the recorded `action` at index `t` is the action taken from the observation at `t-1`, so the
  comparison is `ours(obs[t])` against `theirs[t+1]`.

`docs/research/field_scan_2026-09-05/p6_behavioural_identity.py`.

## 2. A 2,489-rated agent is functionally our agent

Team **Bohannn Wang**, ladder **2894**, 12 sampled submissions spanning 1,672–2,513.

| their episode | their submission | its rating | identical to `agent_v48` |
|---|---:|---:|---|
| 100734409 / 100246360 | 55797090 | 1,783 | **705/719 and 707/719 (98%)** |
| 100424104 | 55793904 | **2,489** | 476/719 (66%), diverging at turn 161 |
| 105550467 | 56016009 | 2,513 | 0/719 — a different agent entirely |

The 66% row looks like a real difference until the channels are read: **market 239 turns, hands
4.** And the market channel turns out to be the same policy:

| | our `agent_v48` | their 2,489 build |
|---|---:|---:|
| HIRE / BUY_SEED / BUY_ANIMAL / BUY_LAND | 282 / 39 / 7 / 2 | 282 / 39 / 7 / 2 |
| STRAWBERRY units sold | 430 | 432 |
| MILK units sold | 335 | 335 |
| WOOL / MELON / CARROT | 179 / 72 / 57 | 179 / 72 / 57 |
| estimated gross | 180,158 | 179,354 |

Strawberry sold per day matches within one or two units on all eighteen selling days. **The 239
"differing" turns are order sequencing inside a turn** — they emit `SELL FERTILIZER` before
`SELL MILK` where we emit it after.

**So the same agent rates 1,548 in our hands and 2,489 in theirs**, and our deployment is not at
fault: the submitted bundle is byte-identical to `agent_v48/main.py`
(sha256 `dadee25a9840…`), and the episodes run `['DONE','DONE']` for 720 steps on engine 1.32.7.

## 3. What that does and does not license

Across 4,778 teams, the number of distinct sampled submissions correlates **+0.533** with team
ladder score — stronger than anything about the farm (`price_milk_min` +0.391,
`tiles_planted` +0.047):

| sampled submissions | n | median score | p90 | max |
|---|---:|---:|---:|---:|
| 1 | 1,142 | 704 | 1,432 | 2,796 |
| 2 | 772 | 882 | 1,612 | 2,723 |
| 3–4 | 847 | 1,121 | 1,906 | 2,985 |
| 5–8 | 785 | 1,420 | 2,235 | 2,856 |
| 9+ | 1,232 | **1,822** | 2,498 | 3,033 |

Teams above 2,800 have a median of **12** sampled submissions; the 1,400–1,700 band has 6; we
have 4.

> **The obvious inference — "submit more, the max rises" — is wrong, and `docs/spec.md` §4 says
> why: only the latest two submissions are active.** A team's standing is not a maximum over
> every submission it ever made, so this correlation is not a lottery effect. It is confounded
> with iteration: teams that submit more are teams that build more. I nearly recorded the
> lottery reading before checking our own rules file.

What survives is narrower and still useful: **a functionally identical agent landed 941 rating
points apart in two hands.** Whatever produces that spread — matchmaking history, the order in
which a submission meets opponents, how long it played — it is not the code, so **rating
differences under ~900 points between similar builds are not evidence about agent quality.**
That retires several comparisons this project has made, including my own reading of 1727.1 vs
1548.4 as a build ranking.

## 4. The ceiling, stated plainly

`agent_v48` is a **~1,550–2,490** agent depending on how its rating walk goes; the same team's
98%-identical clone of it settled at 1,783. Their 2,894 comes from **a different agent we have
never seen** (`105550467`, 0% behavioural match, and a visibly different board: 42 carrot against
our 20, 151 wheat against 134, first milk sale on day 8 against our day 12).

**So the package is the ceiling, and it is a package we do not have.** No guard-layer work
reaches it — this session measured nine separate levers and every one lost.

## 5. Reproduce

    .venv/Scripts/python.exe docs/research/field_scan_2026-09-05/p6_behavioural_identity.py

Replays cached under `data/external/our_replays/` (`top_*.json`, `hi_*.json`), re-pullable from
`https://www.kaggleusercontent.com/episodes/{id}.json`.
