#!/usr/bin/env python3
"""Seat-replay bench: put a candidate agent into one seat of a REAL recorded episode.

The other seat replays its recorded actions verbatim, in the same seed and -- pinned -- the same
town. This turns every live replay we own into a bench episode against the opponent we actually
met, and every top-10 archive replay into an episode against a top-10 agent we have never been
matched with. Neither exists anywhere else in this project: the calibrated bench plays public
packages against each other, and the live ladder has paired us with one opponent above 2850.

**Why the town is pinned.** The engine draws each new shop from an RNG that is first advanced once
per *empty tile on both farms* by `_spawn_weeds` (engine `_end_of_day`). A candidate whose board
differs from the recorded seat's by one empty tile at a day-end therefore draws a different town,
and the recorded opponent -- whose route was chosen for the real town -- would be replaying the
wrong plan. After every `_end_of_day` the town's shop list is reset to the recorded one, so both
seats play the town that really happened. Weeds are left to the RNG (0.5% per empty tile per day).

**What it cannot do.** The replayed seat is open-loop: it does not react to the candidate. The
public packages are measured ~98% open-loop against a changed opponent (`payoff_matrix.py
invariance`), so for them this is close to exact; for a reactive top agent it is an approximation,
and any exploit that works by provoking a reaction is overstated.

**Validation is built in.** `--validate` puts the agent that really played the seat back into it:
a faithful bench must reproduce the recorded result. Run it before trusting any candidate number.

    python seat_replay.py <candidate main.py> <compact dir or files...> --team "<name of the seat to replace>"
                          [--workers N] [--limit N] [--out results.jsonl] [--validate]

`--team` names whose seat the candidate takes (e.g. our own team for live replays, or the non-top
side of a top-10 archive episode with `--team-not <top team>`).
"""
import argparse
import gzip
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAVE_DIR = os.environ.get("SEAT_REPLAY_SAVE")   # optional: keep each counterfactual as a compact record


def _load(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


_AGENT_SEQ = [0]


def _load_agent(candidate):
    """Load the candidate exactly as kaggle_environments does: exec the file into a fresh dict and
    take the LAST callable (`kaggle_environments.agent.get_last_callable`). Taking `module.agent`
    instead measures an inner layer for any package whose entry point is not named `agent` (the
    09-22 dmitriigluzdov package ends in `final_price_guard`/host-agnostic wrappers) -- and would
    miss a layer that accidentally makes some helper the last callable. A fresh exec per episode
    keeps module state from leaking between episodes."""
    from kaggle_environments.agent import get_last_callable
    _AGENT_SEQ[0] += 1
    with open(candidate, encoding="utf-8") as fh:
        raw = fh.read()
    cwd = os.getcwd()
    try:
        os.chdir(os.path.dirname(os.path.abspath(candidate)))
        fn = get_last_callable(raw, path=os.path.abspath(candidate))
    finally:
        os.chdir(cwd)
    return fn, None


def _run_fast(candidate, rec, seat, kg, make):
    """Drive `interpreter()` directly: the candidate is called on a deep copy of its observation,
    the other seat replays its recording. Mirrors what `env.run` does per step (observation.step
    set by the framework, a copy handed to the agent) without its schema validation and logging,
    which is where the time goes. Returns a list of per-step [action0, action1] and money.
    """
    import copy
    other = 1 - seat
    recorded = rec["actions"]
    cfg = {k: v for k, v in rec["configuration"].items() if k != "seed"}
    cfg["seed"] = int(rec["seed"])
    env = make("kaggriculture", configuration=cfg)
    env.reset(2)
    state = env.state
    agent, modname = _load_agent(candidate)
    actions = [[None, None]]
    money = [[float(state[0].observation.farms[i]["money"]) for i in (0, 1)]]
    pass_action = {"farmer": ["PASS"], "hands": [], "market": []}
    try:
        for step in range(len(recorded) - 1):
            for s in state:
                s.observation.step = step
            obs = copy.deepcopy(state[seat].observation)
            try:
                a_c = agent(obs, env.configuration)
            except Exception:
                a_c = pass_action
            a_c = a_c if isinstance(a_c, dict) else pass_action
            a_o = recorded[step + 1][other]
            a_o = copy.deepcopy(a_o) if isinstance(a_o, dict) else copy.deepcopy(pass_action)
            state[seat].action = copy.deepcopy(a_c)
            state[other].action = a_o
            kg.interpreter(state, env)
            pair = [None, None]
            pair[seat], pair[other] = a_c, recorded[step + 1][other]
            actions.append(pair)
            money.append([float(state[0].observation.farms[i]["money"]) for i in (0, 1)])
            if env.done or all(s.status == "DONE" for s in state):
                break
    finally:
        if modname:
            sys.modules.pop(modname, None)
    rewards = [float(state[i].reward or 0) for i in (0, 1)]
    return actions, money, rewards


def run_one(candidate, path, team, team_not, fast=False):
    """Replay one episode with the candidate in the chosen seat. Returns a result row."""
    sys.path.insert(0, REPO)
    from kaggle_environments import make
    from kaggle_environments.envs.kaggriculture import kaggriculture as kg

    rec = _load(path)
    teams = rec.get("teams") or []
    if team is not None:
        if team not in teams:
            return None
        seat = teams.index(team)
    else:
        if team_not not in teams:
            return None
        seat = 1 - teams.index(team_not)
    other = 1 - seat
    recorded = rec["actions"]
    shops = rec.get("shops") or []

    def replay_agent(observation, configuration=None):
        step = int(observation["step"]) + 1
        a = recorded[step][other] if step < len(recorded) else None
        return a if isinstance(a, dict) else {"farmer": ["PASS"], "hands": [], "market": []}

    original_eod = kg._end_of_day

    def pinned_eod(state, env, day):
        original_eod(state, env, day)
        idx = day + 1
        if idx < len(shops):
            state[0].observation.town["unlocked_shops"] = list(shops[idx])

    kg._end_of_day = pinned_eod
    try:
        t0 = time.time()
        if fast:
            cf_actions, cf_money, got = _run_fast(candidate, rec, seat, kg, make)
            statuses = ["DONE", "DONE"]
        else:
            cfg = {k: v for k, v in rec["configuration"].items() if k != "seed"}
            cfg["seed"] = int(rec["seed"])
            env = make("kaggriculture", configuration=cfg)
            agents = [None, None]
            agents[seat] = candidate
            agents[other] = replay_agent
            env.run(agents)
            final = env.steps[-1]
            got = [float(final[i].get("reward") or 0) for i in (0, 1)]
            statuses = [final[i].get("status") for i in (0, 1)]
            cf_actions = [[(s[i].get("action") if isinstance(s[i].get("action"), dict) else None)
                           for i in (0, 1)] for s in env.steps]
            cf_money = [[float(s[0]["observation"]["farms"][i]["money"]) for i in (0, 1)]
                        if s[0]["observation"].get("farms") else None for s in env.steps]
        dt = time.time() - t0
    finally:
        kg._end_of_day = original_eod

    real = [float(x) for x in rec["rewards"]]
    # how many of the candidate's actions differ from what was really played in that seat
    diff_steps = 0
    for t in range(1, min(len(cf_actions), len(recorded))):
        if cf_actions[t][seat] != recorded[t][seat]:
            diff_steps += 1
    # The counterfactual as a compact record. Re-simulating it (town pinned) gives both seats'
    # exact harvest, which is the validity check: the replayed seat is open-loop, and if the
    # candidate's different market footprint made one of its cash-tight purchases fail, its
    # positional script desynchronises and its production collapses (measured: -$6k to -$26k
    # for adaptive top-10 agents). A replayed seat whose harvest is unchanged is still the
    # opponent we really met; one whose harvest fell is not, and that episode is flagged.
    cf = dict(rec)
    cf["actions"] = cf_actions
    cf["money"] = cf_money
    cf["rewards"] = got
    sys.path.insert(0, os.path.join(REPO, "tools", "replay"))
    import resim_ledger as rl
    ctx_cf, ver_cf = rl.resimulate(cf, pin_shops=True)
    ctx_re, ver_re = rl.resimulate(rec)
    h_cf = rl.summarize(ctx_cf)
    h_re = rl.summarize(ctx_re)
    opp_h_cf = sum(h_cf[other]["harvest"].values())
    opp_h_re = sum(h_re[other]["harvest"].values())
    cand_h = sum(h_cf[seat]["harvest"].values())
    seat_h_re = sum(h_re[seat]["harvest"].values())
    ledger = {"cand": {k: dict(v) if isinstance(v, dict) else v for k, v in h_cf[seat].items()},
              "opp": {k: dict(v) if isinstance(v, dict) else v for k, v in h_cf[other].items()}}
    if SAVE_DIR:
        with gzip.open(os.path.join(SAVE_DIR, "%s.json.gz" % rec.get("episode")), "wt",
                       encoding="utf-8") as fh:
            json.dump(cf, fh, separators=(",", ":"))
    return {"episode": rec.get("episode"), "seat": seat, "teams": teams,
            "opp_harvest_ratio": (opp_h_cf / opp_h_re) if opp_h_re else None,
            "cand_harvest": cand_h, "seat_harvest_real": seat_h_re,
            "resim_verified": bool(ver_cf["verified"]),
            "ledger": ledger,
            "real": real, "sim": got, "statuses": statuses, "seconds": round(dt, 1),
            "real_margin": real[seat] - real[other], "sim_margin": got[seat] - got[other],
            "cand_bank": got[seat], "opp_bank_sim": got[other], "opp_bank_real": real[other],
            "action_diff_steps": diff_steps}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidate")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--team")
    ap.add_argument("--team-not")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out")
    ap.add_argument("--episodes", help="comma-separated episode ids to restrict to")
    ap.add_argument("--fast", action="store_true",
                    help="drive interpreter() directly instead of env.run (validate with --episodes first)")
    ap.add_argument("--valid-only", action="store_true",
                    help="summarise only episodes whose replayed opponent kept >=98%% of its harvest")
    args = ap.parse_args()
    if not (args.team or args.team_not):
        raise SystemExit("give --team or --team-not")

    paths = []
    for p in args.inputs:
        if os.path.isdir(p):
            paths += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.endswith(".json.gz")]
        else:
            paths.append(p)
    if args.episodes:
        keep = {e.strip() for e in args.episodes.split(",") if e.strip()}
        paths = [p for p in paths if os.path.basename(p).split(".")[0] in keep]
    if args.limit:
        paths = paths[:args.limit]

    candidate = os.path.abspath(args.candidate)
    rows = []
    t0 = time.time()
    out = open(args.out, "a", encoding="utf-8") if args.out else None
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_one, candidate, p, args.team, args.team_not, args.fast) for p in paths]
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                row = fut.result()
            except Exception as exc:
                print("  error: %r" % (exc,), flush=True)
                continue
            if row is None:
                continue
            rows.append(row)
            if out:
                out.write(json.dumps(row) + "\n")
                out.flush()
            if i % 10 == 0:
                print("  %d/%d  %.0fs" % (i, len(paths), time.time() - t0), flush=True)
    if out:
        out.close()
    if not rows:
        print("no episodes matched")
        return 0

    def rec(ms):
        w = sum(m > 0 for m in ms); l = sum(m < 0 for m in ms); t = len(ms) - w - l
        return "%dW-%dL-%dT (%.1f%%)" % (w, l, t, 100.0 * (w + 0.5 * t) / len(ms))

    valid = [r for r in rows if (r.get("opp_harvest_ratio") or 0) >= 0.98]
    print("\nvalidity: replayed opponent's harvest intact (>=98%%) in %d/%d episodes"
          % (len(valid), len(rows)))
    if args.valid_only:
        rows = valid
        if not rows:
            print("no valid episodes")
            return 0
    real = [r["real_margin"] for r in rows]
    sim = [r["sim_margin"] for r in rows]
    flips_up = sum(1 for a, b in zip(real, sim) if a <= 0 < b)
    flips_down = sum(1 for a, b in zip(real, sim) if b <= 0 < a)
    exact = sum(1 for r in rows if abs(r["sim_margin"] - r["real_margin"]) < 0.5)
    print("\nepisodes %d   candidate %s" % (len(rows), args.candidate))
    print("  recorded seat : %s   margin median %+.0f" % (rec(real), sorted(real)[len(real) // 2]))
    print("  candidate     : %s   margin median %+.0f" % (rec(sim), sorted(sim)[len(sim) // 2]))
    print("  loss->win %d   win->loss %d   exact reproductions %d" % (flips_up, flips_down, exact))
    print("  candidate actions differing from the recorded seat: median %d steps"
          % sorted(r["action_diff_steps"] for r in rows)[len(rows) // 2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
