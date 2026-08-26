#!/usr/bin/env python3
"""Turn a live opponent's recorded action stream into a local sparring partner.

WHY. W-1 established that NO opponent available to us can discriminate in the
melon-heavy bucket -- 72% of our live matchups. The route family's own legacy tables
lose 8W-0L to both candidates, and so do all four reference agents (at $20k-26k margins).
Live melon-heavy opponents are not older copies of us: they plant 194 tiles and sell 488
wheat where our legacy build sells ~1,214, and they beat us 38-59% of the time.

The fix uses a structural fact about this game. `CLAUDE.md`: **the two players farm
physically separate boards** -- `interpreter()` only ever applies player i's actions to
`farms[i]`, and the ONLY shared mutable state is the market and the town. So an
opponent's recorded action stream stays almost entirely valid no matter how we play; the
only divergence is market-dependent (what a BUY costs, whether a SELL had stock). That
makes replay playback a faithful sparring partner rather than a fragile recording.

RULES BASIS. These are replays of OUR OWN episodes, downloaded through the official
Kaggle API. The opponent's actions are used **only as a benchmark opponent, never as a
source of shipped behaviour** -- the same boundary `agent_route/README.md` already draws
for the reference-agents dataset. Nothing here is decoded into `agent_route/main.py`.

OUTPUT. One self-contained agent file per opponent in `docs/research/field_opponents/`,
each a bare replayer: no guard layer, no market model, no selector. A faithful playback
is the point; wrapping the stream in OUR guards would measure our guards, not the field.
"""
import base64
import json
import os
import sys
import zlib
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(REPO, "replays", "field_opponents")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "field_opponents")
OUR_NAME_FRAGMENT = "ali eren"
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")

PLAYER_TEMPLATE = '''"""Recorded field opponent -- BENCHMARK SPARRING PARTNER ONLY.

Source episode {episode} of submission 55784274; this is the OPPONENT seat's recorded
action stream, replayed verbatim. Built by docs/research/build_field_opponents.py.

Profile: melon {melon} plantings, strawberry {straw}, wheat {wheat}, final bank ${bank:,}.

NOT shipped behaviour and never imported by agent_route/. See that file's build script
for the rules basis.
"""
import base64
import json
import zlib

_STREAM = json.loads(zlib.decompress(base64.b85decode(
    {blob!r}
)))


def agent(obs, config):
    """Replay the recorded action for this step; PASS once the recording runs out."""
    step = obs.get("step")
    if step is None:
        step = obs.get("day", 0) * 24 + obs.get("hour", 0)
    if not isinstance(step, int) or step < 0 or step >= len(_STREAM):
        return {{}}
    return _STREAM[step] or {{}}
'''


def extract(path):
    """-> (episode_id, opponent action stream, profile dict) for the non-us seat."""
    with open(path, encoding="utf-8") as fh:
        replay = json.load(fh)
    steps = replay["steps"]
    teams = replay.get("info", {}).get("TeamNames") or []
    rewards = replay.get("rewards") or []
    hits = [i for i, n in enumerate(teams) if OUR_NAME_FRAGMENT in str(n).lower()]
    if len(hits) != 1:
        return None
    them = 1 - hits[0]

    stream = []
    planted = Counter()
    for step in steps:
        action = step[them].get("action")
        stream.append(action if isinstance(action, dict) else {})
        if isinstance(action, dict):
            for unit in [action.get("farmer")] + list(action.get("hands") or []):
                if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                    if unit[1] in CROPS:
                        planted[unit[1]] += 1
    episode = os.path.basename(path).split("-")[1]
    profile = {
        "melon": planted.get("MELON", 0),
        "straw": planted.get("STRAWBERRY", 0),
        "wheat": planted.get("WHEAT", 0),
        "bank": int(rewards[them]) if them < len(rewards) else 0,
    }
    return episode, stream, profile


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for name in sorted(os.listdir(RAW)):
        if not name.endswith(".json"):
            continue
        got = extract(os.path.join(RAW, name))
        if not got:
            print(f"  skip {name}: could not resolve our seat")
            continue
        episode, stream, profile = got
        blob = base64.b85encode(
            zlib.compress(json.dumps(stream, separators=(",", ":")).encode(), 9)
        ).decode()
        source = PLAYER_TEMPLATE.format(episode=episode, blob=blob, **profile)
        path = os.path.join(OUT, f"field_{episode}.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(source)

        # Verify the file loads and its entry point resolves, before it is ever used as
        # a measurement -- a sparring partner that silently PASSes every turn would read
        # as "we win everything", which is exactly the failure this whole exercise is
        # about.
        from kaggle_environments.agent import get_last_callable
        fn = get_last_callable(source)
        if getattr(fn, "__name__", "") != "agent":
            raise SystemExit(f"{path}: entry point is {getattr(fn,'__name__','?')!r}")
        non_empty = sum(1 for a in stream if a)
        made.append((episode, profile, len(stream), non_empty, len(source)))

    print(f"{'episode':>12s} {'melon':>6s} {'straw':>6s} {'wheat':>6s} {'bank':>10s} "
          f"{'turns':>6s} {'non-empty':>10s} {'file KB':>8s}")
    for episode, profile, turns, non_empty, size in made:
        print(f"{episode:>12s} {profile['melon']:>6d} {profile['straw']:>6d} "
              f"{profile['wheat']:>6d} {profile['bank']:>10,d} {turns:>6d} "
              f"{non_empty:>10d} {size/1024:>8.0f}")
    print(f"\n{len(made)} opponents written to {OUT}")


if __name__ == "__main__":
    main()
