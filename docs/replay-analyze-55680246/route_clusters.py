#!/usr/bin/env python3
"""Cluster the 82 live opponents by action-stream identity.

The portfolio table shows several opponents with byte-identical tile counts and sell
volumes, which is what a shared recorded route looks like from the outside. Portfolio
equality is only circumstantial though, so this settles it the way the reference-agents
dataset settled the same question: hash each seat's submitted-action stream at fixed
turn prefixes. Two seats sharing a hash at turn N submitted identical actions through
turn N -- an observation, not a distance threshold.

Normalisation (canonical JSON per action, NUL between turns, first 16 hex chars) is kept
byte-for-byte identical to `replays/submission-55469512/competitor/features.py` so hashes
stay comparable with the ones this project already computed for the previous submission.

Emits `route_clusters.csv`: one row per (episode, seat) with its stream hashes and bank.
"""
import csv
import glob
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(REPO, "replays", "submission-55680246", "replays_raw")
OUT = os.path.join(HERE, "route_clusters.csv")

OUR_NAME_FRAGMENT = "ali eren"
PREFIXES = (24, 100, 200, 400, 719)


def stream_hashes(steps, seat):
    """sha256 over one seat's action stream, snapshotted at each prefix turn."""
    digest = hashlib.sha256()
    out = {}
    for turn, step in enumerate(steps):
        if not turn:      # steps[0] holds the engine's opening pass; skipped by
            continue      # convention so hashes stay comparable across tools
        action = step[seat].get("action") or {}
        digest.update(json.dumps(action, sort_keys=True,
                                 separators=(",", ":")).encode())
        digest.update(b"\0")
        if turn in PREFIXES:
            out[f"h{turn}"] = digest.hexdigest()[:16]
    return out


def main():
    files = sorted(glob.glob(os.path.join(RAW, "*.json")))
    rows = []
    for n, path in enumerate(files, 1):
        episode_id = os.path.basename(path).split("-")[1]
        with open(path, encoding="utf-8") as fh:
            replay = json.load(fh)
        steps = replay["steps"]
        teams = replay.get("info", {}).get("TeamNames") or []
        rewards = replay.get("rewards") or []
        hits = [i for i, t in enumerate(teams)
                if OUR_NAME_FRAGMENT in str(t).lower()]
        mirror = len(hits) == 2
        our_seat = hits[0] if hits else None
        for seat in (0, 1):
            row = {"episode_id": episode_id, "seat": seat,
                   "is_ours": int(mirror or seat == our_seat),
                   "mirror": int(mirror),
                   "team": teams[seat] if seat < len(teams) else "",
                   "bank": rewards[seat] if seat < len(rewards) else None}
            row.update(stream_hashes(steps, seat))
            rows.append(row)
        del replay
        if n % 20 == 0:
            print(f"  parsed {n}/{len(files)}")

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"route_clusters.csv: {len(rows)} rows")


if __name__ == "__main__":
    main()
