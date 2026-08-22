"""Day-by-day trace of ours vs broker_bea and ours vs fallow_finn, same seed."""
import sys, os, json
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
REF="data/external/reference-agents"
GOODS=["WHEAT","MELON","MILK","WOOL","STRAWBERRY","CARROT","EGG","FERTILIZER"]

def trace(opp, seed=7000):
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24},debug=False)
    env.run(["main.py", opp])
    rows=[]
    for step in range(0,720,24):
        o=env.steps[step][0].observation
        f0,f1=o["farms"][0],o["farms"][1]
        rows.append({"day":o["day"],"m0":f0["money"],"m1":f1["money"],
                     "p":{g:o["market"]["prices"][g] for g in GOODS},
                     "i":{g:o["market"]["inventory"][g] for g in GOODS}})
    return rows, env.state[0].reward, env.state[1].reward

a,ra0,ra1=trace(f"{REF}/broker_bea.py")
b,rb0,rb1=trace(f"{REF}/fallow_finn.py")
print(f"vs broker_bea final: us={ra0:,.0f} them={ra1:,.0f}")
print(f"vs fallow_finn final: us={rb0:,.0f} them={rb1:,.0f}\n")
print(f"{'d':>2} | {'us|bea':>16} {'us|finn':>8} | prices vs bea (W/MEL/MILK/WOOL/STRAW) | inv vs bea")
for x,y in zip(a,b):
    p=x["p"]; i=x["i"]
    print(f"{x['day']:>2} | {x['m0']:>7,.0f} {x['m1']:>8,.0f} {y['m0']:>8,.0f} | "
          f"{p['WHEAT']:>4}/{p['MELON']:>4}/{p['MILK']:>4}/{p['WOOL']:>4}/{p['STRAWBERRY']:>4} | "
          f"{i['WHEAT']:>5}/{i['MELON']:>4}/{i['MILK']:>4}/{i['WOOL']:>4}/{i['STRAWBERRY']:>4}")
