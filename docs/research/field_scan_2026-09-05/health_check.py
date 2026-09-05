"""Do our live episodes run the full 719 turns on the right engine, or are we timing out?"""
import csv, os
from collections import Counter
D="data/external/episodes_0901"
OURS={55923346:"frontier",55868012:"v48",55727292:"agent_route+sync",55750947:"W-5",
      55680246:"agent_route",55803849:"melon20-rev",55784274:"route-upg"}
ep_sub={}
for r in csv.DictReader(open(os.path.join(D,"agents.csv"),encoding="utf-8")):
    if r["submission_id"]:
        ep_sub[(int(r["episode_id"]),int(r["agent_index"]))]=int(r["submission_id"])
turns=Counter(); ourturns=[]
for r in csv.DictReader(open(os.path.join(D,"stream_hashes.csv"),encoding="utf-8")):
    sub=ep_sub.get((int(r["episode_id"]),int(r["seat"])))
    if sub in OURS: ourturns.append((OURS[sub], int(r["turns"] or 0)))
    turns[int(r["turns"] or 0)]+=1
print("our episodes, turns played:", ourturns)
print("\nfield distribution of `turns` (top 6):", turns.most_common(6))
ev=Counter(); ourev=Counter()
for r in csv.DictReader(open(os.path.join(D,"episode_features.csv"),encoding="utf-8")):
    sub=ep_sub.get((int(r["episode_id"]),int(r["seat"])))
    v=r["engine_version"]
    if sub in OURS: ourev[v]+=1
    ev[v]+=1
print("\nengine_version -- ours:", dict(ourev))
print("engine_version -- field:", ev.most_common(5))
