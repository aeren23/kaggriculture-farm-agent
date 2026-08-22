import sys, os, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"
CUR={"farms":None}; STEP={"hook":[0.0,0.0]}
_pm=kg._process_market
def pm(state,env):
    CUR["farms"]=state[0].observation["farms"]; return _pm(state,env)
kg._process_market=pm
def pid_of(f):
    for i,x in enumerate(CUR["farms"] or []):
        if x is f: return i
    return None
_cu=kg._commit_unit
def cu(op,item,price,farm,private,market,cap=100):
    b=farm["money"]; ok=_cu(op,item,price,farm,private,market,cap)
    p=pid_of(farm)
    if ok and p is not None: STEP["hook"][p]+=farm["money"]-b
    return ok
kg._commit_unit=cu
_dh=kg._do_hire
def dh(farm,private,bs,mult=kg.FARM_HAND_COST_MULT):
    b=farm["money"]; _dh(farm,private,bs,mult); p=pid_of(farm)
    if p is not None: STEP["hook"][p]+=farm["money"]-b
kg._do_hire=dh
_dl=kg._do_buy_land
def dl(farm,bs):
    b=farm["money"]; _dl(farm,bs); p=pid_of(farm)
    if p is not None: STEP["hook"][p]+=farm["money"]-b
kg._do_buy_land=dl

env=make("kaggriculture",configuration={"episodeSteps":720,"seed":7000,"townCenterSellInterval":24},debug=False)
env.reset(2)
import main as ours
import importlib.util
spec=importlib.util.spec_from_file_location("bea", f"{REF}/broker_bea.py"); bea=importlib.util.module_from_spec(spec); spec.loader.exec_module(bea)
prev=[3000.0,3000.0]; cum=[0.0,0.0]
for step in range(719):
    obs=env.state[0].observation
    STEP["hook"]=[0.0,0.0]
    a0=ours.agent(dict(env.state[0].observation), env.configuration)
    a1=bea.agent(dict(env.state[1].observation), env.configuration)
    env.step([a0,a1])
    now=[env.state[i].observation["farms"][i]["money"] if i==0 else env.state[0].observation["farms"][i]["money"] for i in (0,1)]
    now=[env.state[0].observation["farms"][i]["money"] for i in (0,1)]
    for i in (0,1):
        actual=now[i]-prev[i]; hooked=STEP["hook"][i]
        if abs(actual-hooked)>0.5:
            print(f"MARK step={step} day={step//24} hour={step%24} p{i}: actual={actual:+.0f} hooked={hooked:+.0f} DIFF={actual-hooked:+.0f}")
        cum[i]+=actual-hooked
    prev=now
print("MARK cumulative unexplained:", [f"{c:+.0f}" for c in cum])
