"""Full money-flow audit per player: every credit and debit the engine can make."""
import sys, os, collections
sys.path.insert(0,os.path.abspath("."))
from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
REF="data/external/reference-agents"

CUR = {"farms": None}
LOG = collections.defaultdict(lambda: collections.defaultdict(lambda: [0,0.0]))
_pm = kg._process_market
def process_market(state, env):
    CUR["farms"] = [s.observation["farms"][i] if False else None for i,s in enumerate(state)]
    # farms list lives on player-0 observation
    CUR["farms"] = state[0].observation["farms"]
    return _pm(state, env)
kg._process_market = process_market

def pid_of(farm):
    fs = CUR["farms"] or []
    for i,f in enumerate(fs):
        if f is farm: return i
    return "?"

_cu = kg._commit_unit
def commit_unit(op,item,price,farm,private,market,shed_capacity=100):
    before = farm["money"]
    ok=_cu(op,item,price,farm,private,market,shed_capacity)
    if ok:
        d=farm["money"]-before
        e=LOG[pid_of(farm)][f"{op} {item}"]; e[0]+=1; e[1]+=d
    return ok
kg._commit_unit = commit_unit

_dh = kg._do_hire
def do_hire(farm, private, board_size, mult=kg.FARM_HAND_COST_MULT):
    b=farm["money"]; _dh(farm,private,board_size,mult); d=farm["money"]-b
    if d: e=LOG[pid_of(farm)]["HIRE"]; e[0]+=1; e[1]+=d
kg._do_hire = do_hire

_dl = kg._do_buy_land
def do_land(farm, board_size):
    b=farm["money"]; _dl(farm,board_size); d=farm["money"]-b
    if d: e=LOG[pid_of(farm)]["BUY_LAND"]; e[0]+=1; e[1]+=d
kg._do_buy_land = do_land

def report(tag,a,b,seed=7000):
    LOG.clear()
    env=make("kaggriculture",configuration={"episodeSteps":720,"seed":seed,"townCenterSellInterval":24},debug=False)
    env.run([a,b])
    print(f"MARK ===== {tag} (seed {seed}) =====")
    for pid in list(LOG.keys()):
        rows=LOG[pid]; net=sum(v[1] for v in rows.values())
        print(f"MARK  player{pid} final=${(env.state[pid].reward if pid in (0,1) else 0):,.0f}  start=$3,000  audited_net=${net:,.0f}  resid=${env.state[pid].reward-3000-net:,.0f}")
        for k,(u,m) in sorted(rows.items(), key=lambda kv:-kv[1][1]):
            print(f"MARK    {k:22s} n={u:>5} net=${m:>11,.0f}")
report("OURS vs BROKER_BEA","main.py",f"{REF}/broker_bea.py")
