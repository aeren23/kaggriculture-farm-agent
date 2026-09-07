#!/usr/bin/env python3
"""Is a high-rated team that shares our opening actually running our agent?

Fingerprint clustering cannot answer this, and both of this project's previous answers were
wrong for the same reason. Measured on our own builds, five seeds each:

    cut     distinct hashes from ONE agent
    t24     1        t100    1
    t200    2        t400    5        t719    5

So **t400 and t719 identify episodes, not agents** -- "92 distinct routes among 94 top-100
teams" is what that metric returns no matter who is playing. And t100, which *is* deterministic,
is only an OPENING: 29,716 episodes in the corpus share one of our four t100 hashes. Necessary,
nowhere near sufficient.

The direct test needs no fingerprints. Take a real episode of theirs, feed **their own
observations** to **our** agent, and compare the actions turn by turn. Same world state, two
policies.

Two mechanics the replay format imposes, both found by reading the first three turns rather than
trusting the totals:

* replays omit `observation["step"]`, and the agent advances its schedule from it -- without it
  our agent repeats its day-0 action for all 720 turns and reports a meaningless 0% match;
* the recorded `action` at index t is the action taken **from the observation at index t-1**, so
  the comparison is `ours(obs[t])` against `theirs[t + 1]`.
"""
import json
import os
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO)

from kaggle_environments.agent import get_last_callable    # noqa: E402

REPLAYS = os.path.join(REPO, "data", "external", "our_replays")
BUILDS = {"agent_v48": os.path.join(REPO, "agent_v48", "main.py"),
          "agent_route": os.path.join(REPO, "build", "p0_agent_route", "main.py")}


def fresh(path):
    """A brand-new agent instance: these builds hold per-episode state in closures."""
    for name in [n for n in list(sys.modules) if n.startswith(("v48.", "v23.", "v24.", "v44."))]:
        sys.modules.pop(name, None)
    return get_last_callable(open(path, encoding="utf-8").read(), path=path)


def compare(agent, path, seat, offset=1):
    d = json.load(open(path, encoding="utf-8"))
    names = (d.get("info") or {}).get("TeamNames") or []
    steps = d["steps"]
    same = diff = 0
    first = None
    where = Counter()
    for t in range(len(steps) - offset):
        obs = steps[t][seat].get("observation")
        theirs = steps[t + offset][seat].get("action")
        if not isinstance(obs, dict) or not isinstance(theirs, dict):
            continue
        obs = dict(obs)
        obs["player"] = seat
        if obs.get("step") is None:
            obs["step"] = t
        try:
            ours = agent(obs)
        except Exception:
            continue
        if not isinstance(ours, dict):
            continue
        if (json.dumps(ours, sort_keys=True, separators=(",", ":"))
                == json.dumps(theirs, sort_keys=True, separators=(",", ":"))):
            same += 1
        else:
            diff += 1
            if first is None:
                first = t
            for key in ("farmer", "hands", "market"):
                if (json.dumps(ours.get(key), sort_keys=True)
                        != json.dumps(theirs.get(key), sort_keys=True)):
                    where[key] += 1
    total = same + diff
    return {"team": names[seat] if seat < len(names) else "?", "same": same, "total": total,
            "pct": 100.0 * same / max(1, total), "first": first, "where": dict(where)}


def main():
    targets = [("top_100734409.json", 1), ("top_100246360.json", 0)]
    for fname, seat in targets:
        path = os.path.join(REPLAYS, fname)
        if not os.path.exists(path):
            print("%s not cached -- pull it from the episode CDN first" % fname)
            continue
        print("\n=== %s  seat %d ===" % (fname, seat))
        for name, build in BUILDS.items():
            r = compare(fresh(build), path, seat)
            print("   %-12s vs %-16s  identical %3d/%3d (%.0f%%)  first divergence turn %s"
                  % (name, r["team"], r["same"], r["total"], r["pct"], r["first"]))
            if r["where"]:
                print("                 channels that differ: %s" % r["where"])
    print("\nA team running our package matches for the whole episode; one that only shares the")
    print("opening matches early and then walks away, and the turn it walks away is the finding.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
