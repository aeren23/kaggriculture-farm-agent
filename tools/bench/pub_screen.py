#!/usr/bin/env python3
"""Screen many public agents in closed-loop duels against reference opponents (town pinned).

For every candidate main.py, plays `--seeds` games against each reference on one seat (seats are
symmetric once `agent2_kpi.pin_town` removes the shop-draw confound) and reports the candidate's
mean bank, mean margin against each reference, wins, and its slowest turn. Every game runs in a
fresh worker process (`max_tasks_per_child=1`): public agents keep module-level state and some
import their own helper modules, which must never leak from one candidate to the next.

    python pub_screen.py --cands cands.json --refs a/main.py,b/main.py --seeds 4000-4003 --out screen.json

`cands.json`: a list of {"name": ..., "path": <dir or main.py>}.
"""
import argparse
import json
import os
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _agent(path):
    return path if path.endswith(".py") else os.path.join(path, "main.py")


def one(cand, ref, seed, seat=0):
    import agent2_kpi as K
    try:
        r = K.episode(_agent(cand), _agent(ref), seed, seat)
        return {"cand": cand, "ref": ref, "seed": seed, "seat": seat, "ours": r["ours"], "theirs": r["theirs"],
                "slowest_ms": r["slowest_ms"], "err": None}
    except Exception as exc:                                 # reported, never dropped
        return {"cand": cand, "ref": ref, "seed": seed, "seat": seat, "ours": None, "theirs": None, "slowest_ms": None,
                "err": "%s: %s" % (type(exc).__name__, str(exc)[:100])}


def _seeds(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            out += list(range(int(lo), int(hi) + 1))
        elif part:
            out.append(int(part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cands", required=True)
    ap.add_argument("--refs", required=True)
    ap.add_argument("--seeds", default="4000-4003")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--seats", default="0", help="candidate seats to play, e.g. 0,1")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    cands = json.load(open(args.cands, encoding="utf-8"))
    refs = [r for r in args.refs.split(",") if r]
    seeds = _seeds(args.seeds)
    seats = [int(x) for x in args.seats.split(",")]
    jobs = [(c["path"], r, s, st_) for c in cands for r in refs for s in seeds for st_ in seats
            if os.path.abspath(_agent(c["path"])) != os.path.abspath(_agent(r))]      # a round robin skips self-play
    print("%d candidates x %d refs x %d seeds = %d games" % (len(cands), len(refs), len(seeds), len(jobs)), flush=True)
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers, max_tasks_per_child=1) as pool:
        futs = [pool.submit(one, *j) for j in jobs]
        for i, f in enumerate(futs, 1):
            rows.append(f.result())
            if i % 20 == 0:
                print("  %d/%d" % (i, len(jobs)), flush=True)
    json.dump(rows, open(args.out, "w"), indent=1)
    names = {c["path"]: c["name"] for c in cands}
    print("\n%-58s %8s %9s %5s %8s  %s" % ("candidate", "bank", "margin", "wins", "slow ms", "per ref margin"))
    table = []
    for c in cands:
        mine = [r for r in rows if r["cand"] == c["path"] and r["err"] is None]
        errs = [r for r in rows if r["cand"] == c["path"] and r["err"]]
        if not mine:
            table.append((-1e9, "%-58s ERROR %s" % (c["name"][:58], errs[0]["err"] if errs else "")))
            continue
        m = [r["ours"] - r["theirs"] for r in mine]
        per = []
        for ref in refs:
            mm = [r["ours"] - r["theirs"] for r in mine if r["ref"] == ref]
            per.append("%+.0f" % st.mean(mm) if mm else "-")
        table.append((st.mean(m), "%-58s %8.0f %+9.0f %2d/%-2d %8.0f  %s%s" % (
            c["name"][:58], st.mean(r["ours"] for r in mine), st.mean(m), sum(x > 0 for x in m), len(m),
            max(r["slowest_ms"] for r in mine), " ".join(per), "  (%d errors)" % len(errs) if errs else "")))
    for _, line in sorted(table, key=lambda t: -t[0]):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
