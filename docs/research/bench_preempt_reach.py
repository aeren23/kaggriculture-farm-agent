"""Is the HIGH table simply BETTER, or is it town-matched?

Live data (4 melon-20 submissions, n=268) says HIGH wins 67.8% and banks $97,540 while
LOW wins 51.7% and banks $90,183 -- but the expert is chosen from the town, so the whole
gap could be a world effect rather than a table effect. This separates them.

DESIGN. Only seeds where the shipped selector latches LOW are used, and the candidate
forces HIGH *from step 0*. That is NOT the W-1b postponement experiment: the two tables
are byte-identical for steps 0-167, so forcing the choice at the normal latch point
introduces no mid-stream handoff (`w1b-p1-expert-latch-2026-08-26.md` sec 4's -$39k hazard
is a *delayed* switch and cannot fire here).

RNG-matched weeds + shop-signature integrity, per CLAUDE.md rule 10's measurement
corollary. Both seats every seed. Opponents are tagged by provenance because provenance
decided the SIGN of the 55784274 answer.
"""
from __future__ import annotations
import argparse, os, shutil, statistics, sys, tempfile, warnings
from collections import defaultdict
warnings.filterwarnings("ignore")

REPO = os.environ.get("KAGG_REPO") or os.getcwd()
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs", "research"))

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg
if not hasattr(kg, "HINGE_GAIN"):
    raise SystemExit("engine is NOT 1.32.7")

def _spawn_weeds_rng_matched(farm, board_size, weed_chance, rng):
    for y in range(board_size):
        for x in range(board_size):
            roll = rng.random()
            if farm["tiles"][y][x] is None and roll < weed_chance:
                farm["tiles"][y][x] = {"kind": "WEED"}
kg._spawn_weeds = _spawn_weeds_rng_matched

import bench_field as BF
from agent import telemetry

SHIPPED = os.path.join(REPO, "agent_route", "main.py")

# Rebinds an EXISTING module-level name only, so `get_last_callable` still lands on
# `kaggriculture_e283_agent` (bench_field.verify_entry_point asserts this).
FORCE = """
def _e279_selected_expert(obs):
    return "%s"
"""

ALL_CANDS = {
    "shipped": None,
    "preempt_d30": "\n_PREEMPT_MAX_CLONE_DISTANCE = 30\n",
    "preempt_all": "\n_PREEMPT_MAX_CLONE_DISTANCE = 10**9\n",
}
CANDS = dict(ALL_CANDS)

def build(name, override, workdir):
    path = os.path.join(workdir, f"{name}.py")
    shutil.copyfile(SHIPPED, path)
    if override:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"\n\n# --- bench_forced_expert build: {name} ---\n{override}")
    BF.verify_entry_point(path, name)
    return path

def play(agent_path, opponent_path, seed, seat):
    env = make("kaggriculture", configuration={
        "episodeSteps": 720, "seed": seed, "townCenterSellInterval": 24,
        "runTimeout": 100000}, debug=False)
    agents = [agent_path, opponent_path] if seat == 0 else [opponent_path, agent_path]
    env.run(agents)
    m = telemetry.collect_episode_metrics(env, seat, strategy_tag="forced_expert",
                                          opponent=os.path.basename(opponent_path))
    ours = m.final_money[f"player{seat}"]; theirs = m.final_money[f"player{1-seat}"]
    town = env.steps[-1][0]["observation"].get("town") or {}
    return {"ours": ours, "theirs": theirs, "margin": ours - theirs,
            "plost": m.plants_lost_unwatered, "alost": m.animals_lost_unfed,
            "shops": tuple(town.get("unlocked_shops") or ())}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1,2,4,5,6,7")
    ap.add_argument("--opponents", default="clone,slotter_silas,ledger_lena,light_current_10c4s")
    ap.add_argument("--cands", default="shipped,preempt_d30,preempt_all")
    a = ap.parse_args()
    global CANDS
    CANDS = {k: ALL_CANDS[k] for k in a.cands.split(",")}
    seeds = [int(s) for s in a.seeds.split(",")]
    opponents = a.opponents.split(",")
    workdir = tempfile.mkdtemp(prefix="forced_expert_")
    paths = {n: build(n, o, workdir) for n, o in CANDS.items()}
    opp_paths = {}
    for name in opponents:
        bucket, override = BF.LADDER[name]
        if override is None:
            opp_paths[name] = BF.OPPONENT_PATHS[name]
        elif override.startswith("file:"):
            opp_paths[name] = override[len("file:"):]
        else:
            opp_paths[name] = build(f"opp_{name}", override, workdir)
    res = defaultdict(list); sigs = defaultdict(set)
    total = len(CANDS) * len(opponents) * len(seeds) * 2; done = 0
    for cand in CANDS:
        for opp in opponents:
            for seed in seeds:
                for seat in (0, 1):
                    r = play(paths[cand], opp_paths[opp], seed, seat)
                    res[(cand, opp)].append(r); sigs[(opp, seed, seat)].add(r["shops"])
                    done += 1
                    if done % 8 == 0: print(f"  {done}/{total}", flush=True)
    intact = sum(1 for v in sigs.values() if len(v) == 1)
    print(f"\nshop-draw integrity: {intact}/{len(sigs)} "
          f"({'OK' if intact == len(sigs) else 'BROKEN -- not a measurement'})")
    print(f"\n{'opponent':<24}{'prov':<8}{'cand':<12}{'W-L':>7}{'margin':>11}{'ours':>11}{'theirs':>11}")
    for opp in opponents:
        prov = "family" if BF.is_family(opp) else "EXTERNAL"
        for cand in CANDS:
            rs = res[(cand, opp)]
            W = sum(1 for r in rs if r["margin"] > 0); L = sum(1 for r in rs if r["margin"] < 0)
            print(f"{opp:<24}{prov:<8}{cand:<12}{f'{W}-{L}':>7}"
                  f"{statistics.mean(r['margin'] for r in rs):>11,.0f}"
                  f"{statistics.mean(r['ours'] for r in rs):>11,.0f}"
                  f"{statistics.mean(r['theirs'] for r in rs):>11,.0f}")
    print("\n--- pooled, EXTERNAL opponents only (the group that agreed with live) ---")
    for cand in CANDS:
        rs = [r for opp in opponents if not BF.is_family(opp) for r in res[(cand, opp)]]
        if not rs: print("  (no external opponents in this run)"); break
        W = sum(1 for r in rs if r["margin"] > 0)
        print(f"  {cand:<12} n={len(rs):<4} W-L {W}-{len(rs)-W}  margin "
              f"{statistics.mean(r['margin'] for r in rs):>10,.0f}  ours "
              f"{statistics.mean(r['ours'] for r in rs):>10,.0f}")
    print("\n--- pooled, ALL opponents ---")
    for cand in CANDS:
        rs = [r for opp in opponents for r in res[(cand, opp)]]
        W = sum(1 for r in rs if r["margin"] > 0)
        print(f"  {cand:<12} n={len(rs):<4} W-L {W}-{len(rs)-W}  margin "
              f"{statistics.mean(r['margin'] for r in rs):>10,.0f}  ours "
              f"{statistics.mean(r['ours'] for r in rs):>10,.0f}  plost "
              f"{sum(r['plost'] for r in rs)}  alost {sum(r['alost'] for r in rs)}")

if __name__ == "__main__":
    main()
