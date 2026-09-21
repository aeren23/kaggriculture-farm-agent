#!/usr/bin/env python3
"""Score candidates against a PANEL of third parties, on win rate, never against the incumbent.

This is P1's first component (`docs/plans-2/step16-...md`). It exists because two gates this
project used before it were both measuring the wrong thing:

* **Benching against the incumbent or a mirror measures specialisation, not strength.** v48
  beats v45 16-0-0 and scores +$564 against v42 where v45 scores +$8,248 (step15 §9).
* **Bank margin does not move rating.** Across 1,179 teams with 25+ live episodes, the 2900+
  band's mean bank is 89,854 against the 1500-2000 band's 87,143 -- **3% across 1,400 rating
  points**. So the reported figure here is **win rate**; margin is printed only as context.

Every pairing is played **on both seats**, because `_spawn_weeds` draws per farm from one
shared RNG and the two seats do not see the same weeds from the same seed -- a one-seat
measurement carries that asymmetry as if it were an effect.

Arms are isolated in subprocesses for the reason `paired_measure.py` documents: a four-arm
single-process run produced one episode that took 2,173 seconds and the cause was never found.

    python panel_bench.py --panel build/n_v45,build/n_v42,build/n_v41 \
                          --candidates build/c21_x,build/c21_y --seeds 6
"""
import json
import os
import subprocess
import sys
import statistics as st

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

SEED0 = 4000


def _agent(path):
    """Accept either a directory holding main.py or the main.py itself."""
    return path if path.endswith(".py") else os.path.join(path, "main.py")


def _worker(left, right, seeds):
    from kaggle_environments import make
    rows = []
    for s in seeds:
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(s)})
        env.reset(2)
        env.run([left, right])
        rows.append((int(s), float(env.state[0].reward or 0), float(env.state[1].reward or 0)))
    print("@@" + json.dumps(rows))


def run_arm(left, right, seeds, label, timeout=2400):
    cmd = [sys.executable, os.path.abspath(__file__), "--worker",
           left, right, ",".join(str(s) for s in seeds)]
    try:
        proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        print("    %-44s TIMED OUT -- arm dropped" % label, file=sys.stderr, flush=True)
        return []
    for line in proc.stdout.splitlines():
        if line.startswith("@@"):
            return [tuple(r) for r in json.loads(line[2:])]
    tail = (proc.stderr or "").strip().splitlines()[-1:] or ["no output"]
    print("    %-44s FAILED: %s" % (label, tail[0][:60]), file=sys.stderr, flush=True)
    return []


def pairing(cand, opp, seeds):
    """Play cand against opp on both seats. Returns (wins, losses, ties, margins)."""
    w = l = t = 0
    margins = []
    for swap in (False, True):
        left, right = (opp, cand) if swap else (cand, opp)
        rows = run_arm(_agent(left), _agent(right), seeds,
                       "%s vs %s seat%d" % (os.path.basename(cand), os.path.basename(opp),
                                            1 if swap else 0))
        for _, r0, r1 in rows:
            ours, theirs = (r1, r0) if swap else (r0, r1)
            margins.append(ours - theirs)
            if ours > theirs:
                w += 1
            elif ours < theirs:
                l += 1
            else:
                t += 1
    return w, l, t, margins


def main():
    argv = sys.argv[1:]
    if argv and argv[0] == "--worker":
        return _worker(argv[1], argv[2], [int(x) for x in argv[3].split(",")])
    flags = {}
    for i, a in enumerate(argv):
        if a.startswith("--") and i + 1 < len(argv):
            flags[a[2:]] = argv[i + 1]
    panel = [p for p in flags.get("panel", "").split(",") if p]
    cands = [c for c in flags.get("candidates", "").split(",") if c]
    if not panel or not cands:
        raise SystemExit(__doc__.strip().splitlines()[-2].strip())
    nseeds = int(flags.get("seeds", 6))
    seeds = [SEED0 + i for i in range(nseeds)]
    episodes = len(cands) * len(panel) * nseeds * 2

    print("panel      : %s" % ", ".join(os.path.basename(p) for p in panel))
    print("candidates : %s" % ", ".join(os.path.basename(c) for c in cands))
    print("seeds      : %s  (both seats -> %d episodes)\n" % (seeds, episodes))

    results = {}
    for c in cands:
        for p in panel:
            if os.path.abspath(c) == os.path.abspath(p):
                continue
            results[(c, p)] = pairing(c, p, seeds)

    name = lambda x: os.path.basename(x).replace("c21_", "")[:30]
    hdr = "%-32s" % "candidate" + "".join("%18s" % name(p)[:17] for p in panel) + "%14s" % "OVERALL"
    print("\n" + "=" * len(hdr))
    print("WIN RATE vs panel  (ties count half)")
    print("=" * len(hdr))
    print(hdr)
    print("-" * len(hdr))
    ranked = []
    for c in cands:
        cells, W = [], [0, 0, 0]
        for p in panel:
            r = results.get((c, p))
            if not r:
                cells.append("%18s" % "-")
                continue
            w, l, t, _ = r
            n = w + l + t
            cells.append("%18s" % ("-" if not n else "%d-%d-%d %5.0f%%" % (w, l, t, 100.0 * (w + 0.5 * t) / n)))
            W[0] += w; W[1] += l; W[2] += t
        n = sum(W)
        overall = 100.0 * (W[0] + 0.5 * W[2]) / n if n else 0.0
        ranked.append((overall, n, c, W))
        print("%-32s" % name(c) + "".join(cells) + ("%13.0f%%" % overall if n else "%14s" % "-"))

    print("\n" + "=" * 52)
    print("RANKING  (win rate against the panel, ties half)")
    print("=" * 52)
    for i, (o, n, c, W) in enumerate(sorted(ranked, reverse=True), 1):
        med = st.median([m for p in panel for m in (results.get((c, p)) or (0, 0, 0, []))[3]] or [0])
        print("%2d. %-32s %5.1f%%  (%d-%d-%d, n=%d)  margin med %s"
              % (i, name(c), o, W[0], W[1], W[2], n, format(med, "+,.0f")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
