# Idea 4: when is the opponent's melon commitment actually readable?

**Date:** 2026-08-31 · **Script:** [`early_opponent_classification.py`](early_opponent_classification.py)
**Data:** 71 replays / 142 seats from `docs/web-search/top5_replays/`
**Brainstorm:** [`../../brain-storm/2026-08-31-beyond-adoption.md`](../../brain-storm/2026-08-31-beyond-adoption.md)

---

## 0. Two results, one of which corrects a foundational number

1. **The corpus's `plants_<crop>` column counts PLANT *actions*, not plantings.** The
   dataset's own `features.py` increments on every `PLANT` order in the action stream, and
   the engine rejects some of them. **21 of 142 seats issued melon requests the engine
   refused — 67 requests in total, worst seat 11 requested against 7 actually planted.**
   Every melon-19 / melon-12 bucket boundary this project uses is therefore a count of
   *requests*.
2. **The "not classifiable until day 12" finding is wrong, but so was my guess of day 2–3.**
   The real answer is **day 6 for a usable call and day 8 for a near-certain one.**

## 1. Method, and why tiles rather than actions

Every `PLANT` tile carries its own `crop` and `planted_day`, and **both farms are visible to
both players every turn**. Collecting the set of `(y, x, crop, planted_day)` across the
episode therefore recovers every planting event — including tiles that were harvested and
replanted later — with no diffing and no inference. (Verified directly: one seat replanted
position `(2, 0)` on day 0 and again on day 11, and both events are captured.)

The prior finding used **concurrent** tile counts. Heavy builds replant ~1.41×, so an
instantaneous count genuinely carries little signal — that part of the old analysis was
right about its own quantity. Cumulative plantings are a different quantity.

**Why the engine refuses plantings, exactly:** `_apply_unit_action` needs a seed in
`private["seeds"]`, and the interpreter's atomic validation drops **all** PLANT requests for
a crop when that turn's demand exceeds the seeds held. Traced on one seat: at turn 14 it
held **1** melon seed and issued **2** requests, so both were dropped; at turns 17, 248 and
281 it held **0** seeds and requested anyway.

**Gate:** a planting cannot exist without a request, so `tiles <= actions` is mechanically
necessary. It holds on **142/142** seats. (The first version of this script demanded
*equality* and correctly refused to print the analysis — the gate was right, the gate's
definition was mine and it was wrong.)

## 2. The result

Sample: 104 labelled seats (**31 HEAVY ≥19, 73 LIGHT ≤12**); 38 fall in the ambiguous 13–18
band and are excluded. Base rate — always guess the majority — is **70.2%**.

| day the call is made | best accuracy | vs base | HEAVY mean melons | LIGHT mean melons |
|---:|---:|---:|---:|---:|
| 0–5 | 70.2% | **+0.0pp** | 6.1 | **8.4** |
| 6 | 85.6% | +15.4pp | 11.0 | 8.4 |
| 7 | 85.6% | +15.4pp | 11.5 | 8.4 |
| **8** | **99.0%** | **+28.8pp** | 15.6 | 8.4 |
| 10 | 99.0% | +28.8pp | 18.0 | 8.8 |
| 11 | 100.0% | +29.8pp | 20.5 | 10.0 |

**Days 0–5 carry no signal at all, and the sign is inverted:** by day 5 the LIGHT builds have
planted *more* melon (8.4) than the HEAVY ones (6.1). Light builds front-load their melon;
heavy builds add theirs between days 6 and 11. Anyone trying to read melon intent on day 1
would read it **backwards**.

## 3. What this does and does not unlock

**It does not** let us change our own melon acreage. We commit melon on day 0–1 and melon's
`first_yield_day` is 10, so a day-8 call arrives after the tiles are spent.

**It does** land squarely inside the layer we are actually building. The melon race runs
days 10–20; a confident call at day 8 gives **two or more days of lead on the flood**, which
is a liquidation decision, not a planting one — exactly the Graft architecture's surface.
It also gives Idea 1 its trigger: day 8 is early enough to switch to a family-specific
supply forecast for the whole second half of the season.

## 4. Limits to state whenever this is cited

* **The threshold is fitted in-sample, per day, to maximise accuracy.** That is an
  optimistic ceiling — the right way to ask *"is the signal there at all"* — and **not a
  deployable rule.** A real rule needs a holdout.
* **The sample is not the ladder.** 142 seats from 71 replays of five top teams; those five
  teams' own seats are five distinct agents repeated many times, so they are
  over-represented. The opponent seats are more varied.
* **38 of 142 seats sit in the 13–18 band** and are excluded entirely. A deployed classifier
  has to do something with them.
* Melon is one axis. The same tile-derived method extends to strawberry, wheat and carrot,
  and to route-family identification, which is the more valuable target.

## 5. Next

The natural follow-up is not more melon work. It is: **using only observable state (cumulative
plantings per crop, first land day, hires, quadrant unlocks), how early can the opponent's
*route family* be identified?** Family identity implies the whole future supply schedule,
which is what Idea 1 needs and what the liquidation layer would consume.
