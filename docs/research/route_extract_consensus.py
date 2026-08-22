"""Path B, step 1: extract a consensus field route from public replay data.

Per `docs/analyzes/top10-strategy-decision-2026-08-20.md` and the rules check appended to
it 2026-08-21: this studies PUBLIC episode replays (Kaggle's own CLI documents this use
case explicitly as "scouting strategies"), not any team's private code, and does not copy
the reference-agents dataset's own base85 `_TRACE` blob (out of scope, separately ruled).

Source: the three episodes the public `salemali7/3094-score-kaggriculture` notebook cites
as its reconstruction basis (92165990, 92185587, 92223213) -- all three are the same two
teams (Team A/B below; team names anonymized in this script's output on purpose, since the
point is the route, not the individuals), consistent with the reference-agents `NOTICE`'s
finding that this exact route is shared by ~104 public teams.

For each episode, extracts the HIGHER-SCORING seat's full 720-step action sequence
(farmer, hands, market -- raw, before any interpretation), then computes:
  - per-step exact-match agreement across all 3 traces, separately for farmer/hands/market
  - a majority-vote consensus trace (ties broken toward the highest-scoring episode)

This is analysis output (a JSON consensus trace + an agreement report), not yet an agent.

    uv run python docs/research/route_extract_consensus.py
"""
from __future__ import annotations

import collections
import json
import os

REPLAY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                          "data", "external", "replays")
EPISODES = ("92165990", "92185587", "92223213")
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route_consensus.json")


def load_winner_trace(episode_id: str) -> tuple[list[dict], float]:
    """Returns (per-step action list for the higher-scoring seat, that seat's final reward)."""
    with open(os.path.join(REPLAY_DIR, f"episode-{episode_id}-replay.json"), encoding="utf-8") as f:
        replay = json.load(f)
    rewards = replay["rewards"]
    seat = 0 if rewards[0] >= rewards[1] else 1
    actions = []
    for step in replay["steps"]:
        act = step[seat]["action"] or {"farmer": ["PASS"], "hands": [], "market": []}
        actions.append({
            "farmer": act.get("farmer") or ["PASS"],
            "hands": act.get("hands") or [],
            "market": act.get("market") or [],
        })
    return actions, rewards[seat]


def key_for(action: dict, field: str) -> str:
    return json.dumps(action.get(field), sort_keys=True)


def main() -> None:
    traces: list[tuple[list[dict], float]] = [load_winner_trace(e) for e in EPISODES]
    for eid, (trace, reward) in zip(EPISODES, traces):
        print(f"episode {eid}: winner seat final=${reward:,.0f}, {len(trace)} steps")

    n_steps = min(len(t) for t, _ in traces)
    print(f"\ncomparing over {n_steps} common steps\n")

    agreement = {"farmer": 0, "hands": 0, "market": 0}
    consensus: list[dict] = []

    # Whole-list agreement, matching each notebook cell's raw payload.
    for step in range(n_steps):
        step_actions = [trace[step] for trace, _ in traces]
        result = {}
        for field in ("farmer", "hands", "market"):
            keys = [key_for(a, field) for a in step_actions]
            counts = collections.Counter(keys)
            top_key, top_count = counts.most_common(1)[0]
            if top_count > 1:
                agreement[field] += 1
                winner_idx = keys.index(top_key)
            else:
                # No majority (all 3 differ): break toward the highest-reward episode.
                winner_idx = max(range(len(traces)), key=lambda i: traces[i][1])
            result[field] = step_actions[winner_idx][field]
        consensus.append(result)

    print("agreement rate across the 3 traces (WHOLE-LIST exact match, majority-of-3):")
    for field, count in agreement.items():
        print(f"  {field:8s} {count}/{n_steps} = {100 * count / n_steps:.1f}%")

    # Per-unit agreement for hands: a whole-list mismatch from a length difference (e.g.
    # one episode has 1 more hired hand that step) makes json.dumps disagree completely
    # even if every other hand's action matches -- compare index-by-index instead.
    hand_slots = hand_matches = 0
    farmer_unit_matches = 0
    for step in range(n_steps):
        step_actions = [trace[step] for trace, _ in traces]
        f_keys = [json.dumps(a["farmer"]) for a in step_actions]
        if len(set(f_keys)) == 1:
            farmer_unit_matches += 1
        max_hands = max(len(a["hands"]) for a in step_actions)
        for i in range(max_hands):
            vals = [json.dumps(a["hands"][i]) if i < len(a["hands"]) else None for a in step_actions]
            present = [v for v in vals if v is not None]
            if len(present) < 2:
                continue
            hand_slots += 1
            if len(set(present)) == 1 and len(present) == len(vals):
                hand_matches += 1
    print(f"\nPER-UNIT agreement (unit-index-aligned, only where >=2 traces have that hand):")
    print(f"  hands (per-slot)  {hand_matches}/{hand_slots} = {100*hand_matches/max(hand_slots,1):.1f}%")

    # Divergence sample: first 5 steps where ALL THREE disagree on market orders.
    print("\nfirst 5 steps where all 3 traces disagree on market orders:")
    shown = 0
    for step in range(n_steps):
        keys = {key_for(trace[step], "market") for trace, _ in traces}
        if len(keys) == 3:
            print(f"  step {step} (day {step // 24}, hour {step % 24}):")
            for eid, (trace, _) in zip(EPISODES, traces):
                print(f"    {eid}: {trace[step]['market']}")
            shown += 1
            if shown >= 5:
                break

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(consensus, f)
    print(f"\nconsensus trace written: {OUT_PATH} ({len(consensus)} steps)")


if __name__ == "__main__":
    main()
