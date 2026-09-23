#!/usr/bin/env python3
"""Climb the live ladder from our own submissions to the top of the board, episode list by episode list.

Kaggle's `ListEpisodes` answers for any submission id, and every episode it returns names both
submissions and their ratings. So the top segment's games do not need a top-rated submission of
our own: start from one of ours, always expand the highest-rated submission not yet visited, and
within a few hops the frontier is the top of the leaderboard. Top-vs-top games are then listed
straight from those submissions.

    python ladder_crawl.py <seed submission id> [...] --out data/external/ladder_0923.json
        [--budget 60] [--top 2900] [--sleep 0.5]

Output JSON: `submissions` (id -> team, latest rating seen, visited) and `episodes` (every episode
listed, with both agents' submission, team, rating before and reward). Replays are not downloaded
here -- feed the chosen episode ids to `tools/replay/fetch_compact.py --ids`.
"""
import argparse
import heapq
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from our_live_episodes import credentials, list_episodes  # noqa: E402

RETRIES = 4
BACKOFF_S = 45           # Kaggle answers HTTP 429 after a burst of ListEpisodes calls


def _agent_row(a):
    return {"sub": a.get("submissionId"), "team": a.get("teamId"), "seat": a.get("index", 0),
            "before": float(a.get("initialScore") or 0), "after": float(a.get("updatedScore") or 0),
            "reward": float(a.get("reward") or 0)}


def crawl(seeds, budget, sleep, expand=True):
    token = credentials()
    subs, episodes = {}, {}
    frontier = [(-9999.0, int(s)) for s in seeds]
    heapq.heapify(frontier)
    visited = 0
    while frontier and visited < budget:
        neg, sub = heapq.heappop(frontier)
        if subs.get(sub, {}).get("visited"):
            continue
        eps = None
        for attempt in range(RETRIES):
            try:
                eps = list_episodes(sub, token)
                break
            except Exception as exc:                      # a failed call is reported, never silent
                wait = BACKOFF_S * (attempt + 1) if "429" in str(exc) else sleep
                print("  submission %d: %s -- retry in %.0fs" % (sub, exc, wait))
                time.sleep(wait)
        visited += 1                                      # the budget counts attempts, not successes
        if eps is None:
            subs.setdefault(sub, {})["failed"] = True
            continue
        subs.setdefault(sub, {})["visited"] = True
        best_seen = 0.0
        for ep in eps:
            agents = [_agent_row(a) for a in (ep.get("agents") or [])]
            if len(agents) != 2:
                continue
            episodes[ep.get("id")] = {"id": ep.get("id"), "end": (ep.get("endTime") or "")[:19],
                                      "agents": agents}
            for a in agents:
                if a["sub"] is None:
                    continue
                info = subs.setdefault(a["sub"], {"team": a["team"], "rating": 0.0, "last": ""})
                if ep.get("endTime", "") >= info.get("last", ""):
                    info["rating"], info["last"], info["team"] = a["after"] or a["before"], ep.get("endTime", ""), a["team"]
                if expand and not info.get("visited"):
                    heapq.heappush(frontier, (-info["rating"], a["sub"]))
                    best_seen = max(best_seen, info["rating"])
        print("  visited %3d  sub %-9d rating %6.0f  episodes %4d  best new opponent %6.0f" % (
            visited, sub, -neg if neg > -9999 else 0, len(eps), best_seen))
        time.sleep(sleep)
    return subs, episodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seeds", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget", type=int, default=60)
    ap.add_argument("--top", type=float, default=2900)
    ap.add_argument("--sleep", type=float, default=2.0)
    ap.add_argument("--no-expand", action="store_true", help="visit exactly the given submissions")
    ap.add_argument("--merge", help="an earlier output to merge into this one")
    args = ap.parse_args()
    subs, episodes = crawl(args.seeds, args.budget, args.sleep, expand=not args.no_expand)
    if args.merge:
        old = json.load(open(args.merge, encoding="utf-8"))
        for k, v in old["submissions"].items():
            subs.setdefault(int(k), v)
        for e in old["episodes"]:
            episodes.setdefault(e["id"], e)
    top_eps = [e for e in episodes.values() if all(a["before"] >= args.top for a in e["agents"])]
    top_subs = sorted(((s, v) for s, v in subs.items() if v.get("rating", 0) >= args.top),
                      key=lambda kv: -kv[1]["rating"])
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump({"submissions": {str(k): v for k, v in subs.items()}, "episodes": list(episodes.values())}, fh)
    print("\nsubmissions seen %d (visited %d), episodes %d, top-vs-top (both >= %.0f) %d" % (
        len(subs), sum(1 for v in subs.values() if v.get("visited")), len(episodes), args.top, len(top_eps)))
    print("top submissions seen:")
    for s, v in top_subs[:25]:
        print("  sub %-9s team %-9s rating %6.0f  visited %s" % (s, v.get("team"), v["rating"], bool(v.get("visited"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
