import sys, os
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"
CUR={"f":None}; WATCH={"on":False}
_pm=kg._process_market
def pm(state,env):
    CUR["f"]=state[0].observation["farms"]
    if WATCH["on"]:
        print("MARK  process_market entry: p0 money=%.0f" % CUR["f"][0]["money"])
    r=_pm(state,env)
    if WATCH["on"]:
        print("MARK  process_market exit : p0 money=%.0f" % CUR["f"][0]["money"])
    return r
kg._process_market=pm
_cu=kg._commit_unit
def cu(op,item,price,farm,private,market,cap=100):
    b=farm["money"]; ok=_cu(op,item,price,farm,private,market,cap)
    if WATCH["on"] and farm is CUR["f"][0] and ok:
        print(f"MARK    p0 {op} {item} px={price:.0f} money {b:.0f} -> {farm['money']:.0f}")
    return ok
kg._commit_unit=cu

env=make("kaggriculture",configuration={"episodeSteps":720,"seed":7000,"townCenterSellInterval":24},debug=False)
env.reset(2)
import main as ours, importlib.util
spec=importlib.util.spec_from_file_location("bea",f"{REF}/broker_bea.py"); bea=importlib.util.module_from_spec(spec); spec.loader.exec_module(bea)
for step in range(719):
    WATCH["on"] = (step==500)
    if WATCH["on"]:
        print("MARK step500 pre-agent p0 money=%.0f" % env.state[0].observation["farms"][0]["money"])
    a0=ours.agent(dict(env.state[0].observation), env.configuration)
    a1=bea.agent(dict(env.state[1].observation), env.configuration)
    if WATCH["on"]:
        print("MARK step500 post-agent p0 money=%.0f" % env.state[0].observation["farms"][0]["money"])
        print("MARK step500 our market orders:", a0.get("market"))
    env.step([a0,a1])
    if WATCH["on"]:
        print("MARK step500 post-step p0 money=%.0f" % env.state[0].observation["farms"][0]["money"])
        break
