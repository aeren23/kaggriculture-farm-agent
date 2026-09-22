#!/usr/bin/env python3
"""Compare several seat-replay runs on the SAME episodes: one row per candidate.

Every candidate is scored only on episodes that (a) all compared runs completed and (b) kept the
replayed opponent's harvest intact (>= 98%) in every run, so no row is flattered by a different
episode mix or by an opponent whose script broke. Paired against a baseline run, it also counts
episodes the candidate turns from loss to win and from win to loss -- the quantity that moves a
margin-indifferent rating.

    python seat_replay_table.py <baseline.jsonl> <candidate.jsonl> [more.jsonl ...] [--min-opp R --eps eps.json]
"""
import argparse
import json
import os
import statistics as st


def load(path):
    rows = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            rows[int(r["episode"])] = r
    return rows


def record(ms):
    w = sum(m > 0 for m in ms); l = sum(m < 0 for m in ms); t = len(ms) - w - l
    return w, l, t, 100.0 * (w + 0.5 * t) / max(1, len(ms))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--eps", help="our_live_episodes.py JSON, to filter by opponent rating")
    ap.add_argument("--min-opp", type=float, default=0.0)
    ap.add_argument("--max-opp", type=float, default=1e9)
    args = ap.parse_args()

    runs = [(os.path.basename(p).replace(".jsonl", ""), load(p)) for p in args.runs]
    common = set.intersection(*[set(r.keys()) for _, r in runs])
    common = {e for e in common if all((r[e].get("opp_harvest_ratio") or 0) >= 0.98 for _, r in runs)}
    if args.eps:
        opp = {}
        with open(args.eps, encoding="utf-8") as fh:
            for rows in json.load(fh).values():
                for x in rows:
                    opp[int(x["episode"])] = float(x.get("opp_score") or 0)
        common = {e for e in common if args.min_opp <= opp.get(e, 0) < args.max_opp}
    eps = sorted(common)
    base_name, base = runs[0]
    print("episodes compared: %d (all runs completed, replayed opponent intact in every run)" % len(eps))
    real = [base[e]["real_margin"] for e in eps]
    w, l, t, p = record(real)
    print("%-26s %4s %13s %7s %9s %9s %9s %8s %8s" % ("candidate", "n", "W-L-T", "win%", "margin md",
                                                    "bank md", "vs base", "L->W", "W->L"))
    print("%-26s %4d %4d-%3d-%3d %6.1f%% %+9.0f %9s %9s %8s %8s" % ("(recorded live)", len(eps), w, l, t, p,
                                                                   st.median(real), "-", "-", "-", "-"))
    base_m = [base[e]["sim_margin"] for e in eps]
    for name, rows in runs:
        ms = [rows[e]["sim_margin"] for e in eps]
        banks = [rows[e]["cand_bank"] for e in eps]
        w, l, t, p = record(ms)
        lw = sum(1 for b, m in zip(base_m, ms) if b <= 0 < m)
        wl = sum(1 for b, m in zip(base_m, ms) if m <= 0 < b)
        delta = [m - b for m, b in zip(ms, base_m)]
        print("%-26s %4d %4d-%3d-%3d %6.1f%% %+9.0f %9.0f %+9.0f %8d %8d"
              % (name[:26], len(eps), w, l, t, p, st.median(ms), st.median(banks),
                 st.median(delta), lw, wl))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
