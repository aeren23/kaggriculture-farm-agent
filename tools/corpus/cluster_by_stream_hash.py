import csv
from collections import Counter, defaultdict
D = "data/external/episodes_fresh"

teams = {}
for r in csv.DictReader(open(f"{D}/teams.csv", encoding="utf-8", errors="replace")):
    if r["ladder_score"]:
        teams[r["team_id"]] = (r["team_name"], float(r["ladder_score"]))
ranked = sorted(teams.items(), key=lambda kv: -kv[1][1])
rank_of = {tid: i for i, (tid, _) in enumerate(ranked, 1)}

seat_team, seat_sub = {}, {}
for r in csv.DictReader(open(f"{D}/episodes.csv", encoding="utf-8", errors="replace")):
    if r["type"] != "EPISODE_TYPE_PUBLIC": continue
    for s in (0, 1):
        seat_team[(r["episode_id"], str(s))] = r[f"team_{s}"]
        seat_sub[(r["episode_id"], str(s))] = r[f"sub_{s}"]

COLS = ["stream_h24", "stream_h100", "stream_h200", "stream_h400", "stream_h719"]
# team -> latest submission
team_latest = {}
for k, sub in seat_sub.items():
    t = seat_team[k]
    if t not in team_latest or int(sub) > int(team_latest[t]): team_latest[t] = sub

fp = {c: defaultdict(Counter) for c in COLS}   # col -> team -> Counter(hash)
for r in csv.DictReader(open(f"{D}/stream_hashes.csv", encoding="utf-8", errors="replace")):
    k = (r["episode_id"], r["seat"])
    t = seat_team.get(k)
    if t is None or seat_sub[k] != team_latest.get(t): continue
    for c in COLS:
        if r[c]: fp[c][t][r[c]] += 1

for TOPN in (50, 100, 200, 500):
    print(f"\n########## TOP {TOPN} TEAMS ##########")
    sel = [tid for tid, _ in ranked[:TOPN]]
    for c in COLS:
        groups = defaultdict(list)
        covered = 0
        for tid in sel:
            cc = fp[c].get(tid)
            if not cc: continue
            covered += 1
            groups[cc.most_common(1)[0][0]].append(tid)
        sizes = sorted((len(v) for v in groups.values()), reverse=True)
        share = sum(s for s in sizes if s >= 2) / covered * 100 if covered else 0
        print(f"  {c:<12} teams w/ data {covered:>3}  distinct {len(groups):>3}  "
              f"largest clusters {sizes[:6]}  in-a-cluster {share:.0f}%")

# name the big h200 clusters in the top 200
print("\n=== named clusters at stream_h200, top 200 ===")
sel = [tid for tid, _ in ranked[:200]]
groups = defaultdict(list)
for tid in sel:
    cc = fp["stream_h200"].get(tid)
    if cc: groups[cc.most_common(1)[0][0]].append(tid)
for h, mem in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    if len(mem) < 3: continue
    rs = sorted(rank_of[t] for t in mem)
    scores = [teams[t][1] for t in mem]
    print(f"  {h}  n={len(mem):>2}  ranks {rs[:14]}{'...' if len(rs)>14 else ''}")
    print(f"      score {min(scores):.0f}-{max(scores):.0f}, median {sorted(scores)[len(scores)//2]:.0f}")
    print(f"      e.g. {', '.join(teams[t][0][:18] for t in mem[:5])}")
