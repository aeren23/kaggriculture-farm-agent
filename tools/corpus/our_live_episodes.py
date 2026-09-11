#!/usr/bin/env python3
"""Our own live episodes, straight from Kaggle — the public corpus does not cover them.

`georgymamarin/kaggriculture-episodes` is a **sample**, and it has never sampled our recent
submissions: as of 2026-09-11 our newest episode in it is from 09-04, four submissions ago. So
every "where do we actually lose?" question was blocked on data we could not get.

Kaggle's own episode service answers it. `POST .../competitions.EpisodeService/ListEpisodes`
with `{"submissionId": N}` returns every episode that submission has played — ours and the
opponent's reward, both teams, and the rating before and after. Authenticated with the same
`~/.kaggle/kaggle.json` credentials the CLI uses.

The request body matters: `{"teamId": ...}` is rejected with HTTP 400, and so are `TeamId`,
`teamIds` and a null `competitionId`. Only `submissionId` is accepted, so pass the submission,
not the team.

    python our_live_episodes.py <submission_id> [more ids...] [--json out.json]
"""
import base64
import json
import os
import statistics as st
import sys
import urllib.request

ENDPOINT = "https://www.kaggle.com/api/i/competitions.EpisodeService/ListEpisodes"


def credentials():
    path = os.path.expanduser("~/.kaggle/kaggle.json")
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    raw = "%s:%s" % (cfg["username"], cfg["key"])
    return base64.b64encode(raw.encode()).decode()


def list_episodes(submission_id, token):
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps({"submissionId": int(submission_id)}).encode(),
        headers={"Authorization": "Basic " + token,
                 "Content-Type": "application/json",
                 "User-Agent": "kaggle-api"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read()).get("episodes") or []


def rows_for(submission_id, episodes):
    """One row per episode, from our seat's point of view."""
    out = []
    for ep in episodes:
        agents = ep.get("agents") or []
        ours = next((a for a in agents if a.get("submissionId") == int(submission_id)), None)
        if ours is None:
            continue
        theirs = next((a for a in agents if a is not ours), None) or {}
        out.append({
            "episode": ep.get("id"),
            "end": (ep.get("endTime") or "")[:16].replace("T", " "),
            "state": ep.get("state"),
            "seat": ours.get("index", 0),
            "ours": float(ours.get("reward") or 0),
            "theirs": float(theirs.get("reward") or 0),
            "before": float(ours.get("initialScore") or 0),
            "after": float(ours.get("updatedScore") or 0),
            "opp_score": float(theirs.get("initialScore") or 0),
            "opp_team": theirs.get("teamId"),
        })
    out.sort(key=lambda r: r["end"])
    return out


def report(submission_id, rows):
    if not rows:
        print("submission %s: no episodes returned" % submission_id)
        return
    wins = [r for r in rows if r["ours"] > r["theirs"]]
    losses = [r for r in rows if r["ours"] < r["theirs"]]
    ties = [r for r in rows if r["ours"] == r["theirs"]]
    banks = [r["ours"] for r in rows]
    margins = [r["ours"] - r["theirs"] for r in rows]

    print("\n=== submission %s — %d episodes, %dW-%dL-%dT (%.0f%% wins) ==="
          % (submission_id, len(rows), len(wins), len(losses), len(ties),
             100.0 * len(wins) / max(1, len(wins) + len(losses))))
    print("    bank    p10 %s   median %s   p90 %s"
          % tuple(format(sorted(banks)[max(0, min(len(banks) - 1, int(p * len(banks))))], ",.0f")
                  for p in (.10, .50, .90)))
    print("    margin  median %s   worst %s   best %s"
          % (format(st.median(margins), "+,.0f"), format(min(margins), "+,.0f"),
             format(max(margins), "+,.0f")))
    print("    rating  first %.0f  ->  last %.0f" % (rows[0]["before"], rows[-1]["after"]))

    print("\n    %-12s%6s%12s%12s%12s%10s%9s" %
          ("episode", "seat", "our bank", "opp bank", "margin", "opp rating", "result"))
    for r in rows:
        print("    %-12s%6d%12s%12s%12s%10.0f%9s"
              % (r["episode"], r["seat"], format(r["ours"], ",.0f"),
                 format(r["theirs"], ",.0f"), format(r["ours"] - r["theirs"], "+,.0f"),
                 r["opp_score"], "WIN" if r["ours"] > r["theirs"]
                 else ("loss" if r["ours"] < r["theirs"] else "tie")))


def main():
    argv = sys.argv[1:]
    out_path = None
    ids = []
    i = 0
    while i < len(argv):
        if argv[i] == "--json" and i + 1 < len(argv):
            out_path = argv[i + 1]
            i += 2
            continue
        ids.append(argv[i])
        i += 1
    if not ids:
        raise SystemExit(__doc__.strip().splitlines()[-1])

    token = credentials()
    everything = {}
    for sub in ids:
        rows = rows_for(sub, list_episodes(sub, token))
        everything[sub] = rows
        report(sub, rows)

    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(everything, fh, indent=2)
        print("\nwrote %s" % out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
