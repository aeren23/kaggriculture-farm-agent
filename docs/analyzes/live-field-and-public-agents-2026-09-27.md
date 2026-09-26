# Live field, the public-agent crowd, and a cha22 variant that beats its own clones (2026-09-27)

Question (user, 09-26/27): hold the best current public notebook in one slot for a medal; keep scanning; find what
actually moves the live rating.

## 1. Where we stand

* Leaderboard (downloaded 09-26 23:39, 10,054 teams): **cha22 (our copy) 2121 = rank 1125 (top 11.2%)**. Cut-offs: top 10%
  (rank ~1005) 2160, top 5% (~502) 2372, rank 100 2639, rank 30 2792, rank 10 2887. A dmitrii-class 2450 would be rank ~328.
  (Medal thresholds are Kaggle's standard ones as I remember them -- bronze top 10%, silver top 5%, gold ~top 10 + 0.2% of teams;
  confirm on the competition page.)
* cha22 live (submission 56566703, 143 episodes): rating 2020 after 20 games, 2193 after 60, then drifting to 2121; last 60
  games vs opponents ~2150: W15 L30 T15. **20% of all its games are exact ties.**
* The team's leaderboard entry is its best bot only (spec sec. 4): a second slot cannot hurt the first.

## 2. The crowd effect, measured

`tools/replay/behavioural_identity.compare` replays an opponent's OWN observations through a public build and counts turns
with identical actions. Run on cha22's 36 most recent live opponents rated >=1900 (19 public builds as the panel):

| identified as | games | cha22 W/L/T |
|---|---:|---|
| **cha22 itself (>=90% identical)** | 14 | **0 / 4 / 10** |
| variant of cha22 (70-90%) | 2 | 0 / 2 / 0 |
| guru-v4 (+2 variants) | 7 | 4 / 3 / 0 |
| unknown (<70%: private agents) | 3 | 1 / 2 / 0 |
| xuanzhang, dmitrii family, hybrid2965, thomas metav4, leoprovorov | 10 | 3 / 7 / 0 |

Roughly 44% of its opponents at this rating are copies of the same agent. A mirror game is an exact tie or a coin flip, so
the rating is pinned to the crowd mean (~2100-2200) whatever the agent's strength. The public-team standings decay the
same way: aurax7's submission peaked at 2904 (09-22), goodpjw2008's 2855 (09-20), abhinav0370's 2741 (09-16).
Author teams' current scores (their own best of two, often a private build): aurax7 2737 (rank 41), shiiin9 2500, georgymamarin
2442, nathanjacob 2434, alperen 2399, jaxa623 2374, goodpjw 2355, yhay81 2355, abhinav0370 (cha22's author) 2290.
Identity checks show these teams' live agents are NOT their public notebooks (aurax7's 2904 agent matches no public build;
goodpjw's matches dmitrii-more-wheat 86%).

## 3. Local screen of 142 public notebooks (closed loop, town pinned)

66 agent-like, 48+13 distinct builds, six that need missing files bank exactly $3,000. Top of the round robin (15 agents, 6
games a pair): **cha22 80-4**, herd-safe-sovereign 77%, guru v4 68%, pioneers 68%, dmitrii 63%. aurax7 reactive-v7 (public since
09-17) is bimodal: +$9k..+$14k vs pioneers / guru v4 / hybrid2965 / shiiin9-orderbook / dmitrii, -$2k..-$4.4k vs sovereign,
herd-safe-ca20, 7-turn rescue, tetsu, thomas metav4 and cha22 (30/55 overall). **Local ranking did not predict the live
rating** (cha22 95% locally, ~50% live), because the live field is 44% clones plus private agents.

## 4. A market-only layer that beats the clone

`tools/candidates/market_layers.py eager:STRAWBERRY:0` appended to cha22's `main.py` (market orders only; unit actions and route
data untouched, rule 10): sells strawberries the turn they are in the shed. Against a plain cha22 (both seats, 20 fresh
seeds): **28/40 wins, mean margin +$152** (seat 0: 14/20 +$154, seat 1: 14/20 +$150). Against ten other public agents
(both seats, 4 seeds): 62/88 wins like plain cha22 (62/88), mean margin +$1,290 vs +$1,536.
Rejected on the same tests: eager MILK+WOOL+STRAWBERRY (23/40 vs the clone), eager FERTILIZER (-$2.4k: fertilizer feeds the
strawberry beds), eager MELON (identical to plain), the chassis' own `front_run` layer with a mirrored plan (0/20, -$1.5k), and
six cha22 knobs (`V9_COURIER_FROM_HOUR`, `V9_FERT_FIRST_DAY`, `V9_CARROT_FIRST_DAY`, `V9_HERD_MIN_*`): inert or within +-$50.

Expected live effect: ties are 71% of mirror games; converting them into 70% wins is worth ~+0.2 score per clone game, i.e.
~+9% overall win rate at a 44% clone share (~+60 rating). Modest and unproven: needs ~100 live games.

## 5. TOPRAK (own agent), same date

Live 123 episodes: wins 80% vs opponents rated 600-700, 33% vs 700-800, 22% vs 800-1000 (true rating ~720-750). Ledger gap to
cha22 $33k, all crew productivity (work 45% vs 50% of unit-turns; extra cash does not help: vs pass $149k with $3k, $160k with
$12k and lowered gates). A background hill-climb of 34 policy numbers (`tools/bench/agent2_tune.py`, 5 workers, vs cha22, 8
seeds) had accepted 3 moves after 72 evaluations (URGENT_HOUR 15, STRAWBERRY_BED_CREW_COST 100, STRAWBERRY_ALT_VALUE 200:
-$37.3k -> -$33.7k on the training seeds, not validated) when it was stopped to free the CPU; not adopted.

### 5b. Walking efficiency (duel seeds 4001/4003/4006, days 12-26, hands only)

Moves per unit-day against an MST lower bound over the tiles the unit worked (spawn included): **TOPRAK 11.6 vs 7.9 (ratio
1.46, 5.2 tiles); cha22 9.5 vs 8.3 (ratio 1.15, 6.3 tiles).** cha22's hands walk almost the minimum; ours 46% more.
An exact bitmask-DP tour of each zone's tiles (cheapest order, urgent tiles weighted) cut walking 50.6% -> 47.7% (46.3% without
the urgency weight) but PASS rose 6.8% -> 8.9-10.0% and the margin fell $4.4k / $6.9k (animals lost 10 / 17 because the tour
did not include pick-up legs): once walking is shorter the tasks, not the crew, bind. Removed. The remaining production gap is
therefore not crew time alone: cha22 keeps every strawberry bed watered and fertilized on every production (7.5 units a bed vs
~4.8) and starts the 33 beds by day 8.

## 6. Decisions left to the user

0. (09-27 update) The variant `build/cha22_eagerS_submission.py` was submitted 09-26 22:0x (56589848); `build/toprak_v22.tar.gz`
   (current TOPRAK, presubmit ALL PASS, sha256 1825a7cb...) is ready as the possible last submission.
1. Slot 2 for the last three days: TOPRAK v2.1 (no medal contribution, keeps the own agent alive on the ladder) or
   `build/cha22_eagerS_submission.py` (the medal-oriented A/B against plain cha22). TOPRAK can go back in as the LAST
   submission on 09-30 at no cost to the best bot.
2. Before the last submission: re-run the public scan (`pull_authors.py` / `pub_screen.py`) and the clone-share estimate.
