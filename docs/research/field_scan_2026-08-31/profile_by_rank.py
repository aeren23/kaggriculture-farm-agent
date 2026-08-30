import csv
from collections import defaultdict
import statistics as st
D = "data/external/episodes_fresh"

team_score = {}
for r in csv.DictReader(open(f"{D}/teams.csv", encoding="utf-8", errors="replace")):
    if r["ladder_score"]: team_score[r["team_id"]] = float(r["ladder_score"])
rank = {t: i for i, (t, _) in enumerate(sorted(team_score.items(), key=lambda kv: -kv[1]), 1)}

seat_meta = {}
for r in csv.DictReader(open(f"{D}/episodes.csv", encoding="utf-8", errors="replace")):
    if r["type"] != "EPISODE_TYPE_PUBLIC": continue
    day = r["create_time"][:10]
    for s in (0, 1):
        try: rt = float(r[f"rating_{s}"])
        except (ValueError, TypeError): rt = None
        seat_meta[(r["episode_id"], str(s))] = (r[f"team_{s}"], rt, day)

FEAT = ["final_money","peak_crew","total_hires","tiles_planted","plants_wheat",
        "plants_carrot","plants_melon","plants_strawberry"]
def run(title, keyfn, order):
    acc = defaultdict(lambda: defaultdict(list)); n = defaultdict(int)
    for r in csv.DictReader(open(f"{D}/episode_features.csv", encoding="utf-8", errors="replace")):
        m = seat_meta.get((r["episode_id"], r["seat"]))
        if not m or r.get("engine_version") != "1.32.7": continue
        g = keyfn(*m)
        if g is None: continue
        n[g]+=1
        for f in FEAT:
            v=r.get(f)
            if v: 
                try: acc[g][f].append(float(v))
                except ValueError: pass
    print(f"\n=== {title} ===")
    print("n =", {k:n[k] for k in order if k in n})
    print(f"{'feature':<20}"+"".join(f"{x:>14}" for x in order))
    for f in FEAT:
        print(f"{f:<20}"+"".join(f"{st.median(acc[g][f]):>14,.1f}" if acc[g][f] else f"{'-':>14}" for g in order))

RECENT = {"2026-08-22","2026-08-23","2026-08-24","2026-08-25","2026-08-26","2026-08-27","2026-08-28"}
def by_rank(team, rt, day):
    if day not in RECENT: return None
    k = rank.get(team)
    if k is None: return None
    if k<=10: return "rank 1-10"
    if k<=50: return "rank 11-50"
    if k<=200: return "rank 51-200"
    if k<=1000: return "rank 201-1k"
    return "rank >1k"
run("BY CURRENT TEAM RANK, episodes 2026-08-22..28, engine 1.32.7",
    by_rank, ["rank 1-10","rank 11-50","rank 51-200","rank 201-1k","rank >1k"])

def by_rt(team, rt, day):
    if day not in RECENT or rt is None: return None
    if rt>=2600: return ">=2600"
    if rt>=2300: return "2300-2600"
    if rt>=2000: return "2000-2300"
    if rt>=1600: return "1600-2000"
    return "<1600"
run("BY PER-EPISODE rating_after, SAME recent window",
    by_rt, [">=2600","2300-2600","2000-2300","1600-2000","<1600"])
