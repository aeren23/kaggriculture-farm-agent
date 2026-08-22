"""Benchmarks the shipped agent against the 10-agent Kaggriculture Reference Ladder.

This is the project's THIRD measurement arm, alongside `pass` and mirror self-play
(development rule 7). Unlike those two, it contains an opponent that actively floods
the shared market -- which `pass` and mirror both structurally cannot do at the volume
a top agent reaches. See `docs/analyzes/external-meta-analysis-2026-08-20.md`.

Prerequisite (~150 KB, MIT for tiers 0-5):
    kaggle datasets download -d raykkretzschmar/kaggriculture-reference-agents         -p data/external/reference-agents --unzip

    uv run python docs/research/bench_reference_ladder.py 24     # live tcsi
    uv run python docs/research/bench_reference_ladder.py 12     # package default
"""
import sys, os, json, time, statistics as st
sys.path.insert(0, os.path.abspath("."))
from kaggle_environments import make
REF="data/external/reference-agents"
AGENTS=["fallow_finn","wheat_walter","rotation_rosa","homestead_hana","melon_mateo",
        "rancher_rita","broker_bea","ledger_lena","slotter_silas","closer_cleo"]
SEEDS=[7000,7001,7002,7003]
TCSI=int(sys.argv[1]) if len(sys.argv)>1 else 24
out={}
for name in AGENTS:
    ours=[]; theirs=[]; wins=0; n=0
    for seed in SEEDS:
        for seat in (0,1):
            cfg={"episodeSteps":720,"seed":seed,"townCenterSellInterval":TCSI}
            env=make("kaggriculture",configuration=cfg,debug=False)
            pair=["main.py",f"{REF}/{name}.py"] if seat==0 else [f"{REF}/{name}.py","main.py"]
            env.run(pair)
            o=env.state[seat].reward; t=env.state[1-seat].reward
            ours.append(o); theirs.append(t); n+=1; wins += (o>t)
    out[name]={"ours_mean":st.mean(ours),"theirs_mean":st.mean(theirs),"wins":wins,"n":n,
               "ours_min":min(ours),"ours_max":max(ours)}
    print(f"{name:16s} ours=${st.mean(ours):>9,.0f} theirs=${st.mean(theirs):>9,.0f} "
          f"W-L={wins}-{n-wins}  ourange=[{min(ours):,.0f},{max(ours):,.0f}]", flush=True)
json.dump(out, open(f"scratch/ext/ladder_tcsi{TCSI}.json","w"), indent=1)
