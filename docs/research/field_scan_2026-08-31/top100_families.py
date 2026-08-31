#!/usr/bin/env python3
"""Which route families populate the CURRENT top of the board, and do we hold any of them?

The fingerprint map built earlier was only ever pointed at our own builds. This points it at
the leaderboard: for every team in the top N, find the dominant `stream_h100` of their latest
submission, group teams by that fingerprint, and cross-reference against the fingerprints of
the packages we can actually run.

Two outcomes, both decisive:

* a family that is **active, high-rated, and one we hold** -> an adoption target;
* no such family -> **the published field is exhausted for us**, and the remaining month goes
  into original search knowingly rather than by default.

Coverage caveat, stated because it bounds everything below: the corpus crawls per submission
under a time budget, so a top team often has only one or two episodes stored for its current
submission. A fingerprint read off one episode is still exact -- identical actions to turn 100
is identical actions -- but the *absence* of a team from a family is weak evidence.
"""
import csv
import os
import sys
from collections import Counter, defaultdict

D = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))), "data", "external", "episodes_fresh")

#: Fingerprints of packages we can run, measured locally (5 seeds each).
OURS = {
    "1d2f338d76feabc4": "agent_route (shipped, melon-20)",
    "eb87e7254ef1fe1e": "agent_v48 (LIVE NOW)",
    "ea7d40dcf32b3980": "agent_v48 (alt seed)",
    "1150e561cee76840": "agent_frontier (gated)",
    "b6092398b75bdf7b": "boatlee_v14_mel24 (NO-GO)",
}


def load():
    teams = {}
    for r in csv.DictReader(open(os.path.join(D, "teams.csv"),
                                 encoding="utf-8", errors="replace")):
        if r["ladder_score"]:
            teams[r["team_id"]] = (r["team_name"], float(r["ladder_score"]))

    seat = {}
    for r in csv.DictReader(open(os.path.join(D, "episodes.csv"),
                                 encoding="utf-8", errors="replace")):
        if r["type"] != "EPISODE_TYPE_PUBLIC":
            continue
        day = r["create_time"][:10]
        for s in (0, 1):
            seat[(r["episode_id"], str(s))] = (r["sub_%d" % s], r["team_%d" % s], day)

    sub_h = defaultdict(Counter)
    sub_team, sub_last = {}, {}
    for r in csv.DictReader(open(os.path.join(D, "stream_hashes.csv"),
                                 encoding="utf-8", errors="replace")):
        m = seat.get((r["episode_id"], r["seat"]))
        if not m or r["turns"] != "719":
            continue
        sub, tid, day = m
        sub_team[sub] = tid
        if sub not in sub_last or day > sub_last[sub]:
            sub_last[sub] = day
        if r["stream_h100"]:
            sub_h[sub][r["stream_h100"]] += 1
    return teams, sub_h, sub_team, sub_last


def main():
    top_n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    teams, sub_h, sub_team, sub_last = load()
    ranked = sorted(teams.items(), key=lambda kv: -kv[1][1])[:top_n]

    by_team = defaultdict(list)
    for sub, tid in sub_team.items():
        by_team[tid].append(sub)

    fam = defaultdict(list)          # h100 -> [(rank, team, score, last_seen)]
    missing = 0
    for rank, (tid, (name, score)) in enumerate(ranked, 1):
        subs = by_team.get(tid)
        if not subs:
            missing += 1
            continue
        latest = max(subs, key=lambda s: int(s))
        counts = sub_h.get(latest)
        if not counts:
            missing += 1
            continue
        fam[counts.most_common(1)[0][0]].append(
            (rank, name, score, sub_last.get(latest, "?")))

    covered = sum(len(v) for v in fam.values())
    print("top %d teams; %d have a fingerprintable latest submission, %d do not\n"
          % (top_n, covered, missing))

    print("%-18s%7s%10s%10s  %s" % ("h100 family", "teams", "best", "median", "note"))
    print("-" * 78)
    rows = sorted(fam.items(), key=lambda kv: -len(kv[1]))
    for h, members in rows:
        scores = sorted(s for _, _, s, _ in members)
        note = OURS.get(h, "")
        if len(members) == 1 and not note:
            continue
        print("%-18s%7d%10.0f%10.0f  %s"
              % (h, len(members), scores[-1], scores[len(scores) // 2], note))

    singles = [(h, m[0]) for h, m in rows if len(m) == 1 and h not in OURS]
    print("\n%d further families appear exactly once in the top %d (one team each)."
          % (len(singles), top_n))

    print("\n=== do we hold any family that is in the top %d? ===" % top_n)
    hit = False
    for h, label in OURS.items():
        members = fam.get(h)
        if members:
            hit = True
            best = max(s for _, _, s, _ in members)
            print("  YES  %-34s %d team(s), best board score %.0f"
                  % (label, len(members), best))
        else:
            print("  no   %-34s absent from the top %d" % (label, top_n))
    if not hit:
        print("\n  None of the packages we hold appears in the top %d at all." % top_n)

    print("\n=== the highest-scoring teams and what they run ===")
    print("%5s%9s  %-18s %s" % ("rank", "score", "h100", "team"))
    for rank, (tid, (name, score)) in enumerate(ranked[:15], 1):
        subs = by_team.get(tid)
        h = "-"
        if subs:
            latest = max(subs, key=lambda s: int(s))
            counts = sub_h.get(latest)
            if counts:
                h = counts.most_common(1)[0][0]
        mark = "  <== we hold this" if h in OURS else ""
        print("%5d%9.1f  %-18s %s%s" % (rank, score, h, name[:28], mark))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
