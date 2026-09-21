#!/usr/bin/env python3
"""Among agents that opened identically, what does the winner do after turn 400?

P3 of `docs/plans-2/step16-...md`. Two facts set this question up and neither is a guess:

* **The field is concentrated at the opening and divergent late.** Clustering the top 500 by
  action-stream hash: the largest cluster holds 185 of 354 teams at 24 turns and 150 at 100
  turns, but only **6 of 354 at 400 turns**. One 200-turn cluster contains ranks 4 and 5
  alongside ranks 194-197 -- a 600-point spread on an identical opening.
* **Per-episode board features are outcomes, not causes.** The 3000+ band plants fewer tiles
  than we do, yet within an episode the seat with more tiles wins 61%. So the separator cannot
  be read off a feature table; it has to be read off the action stream, late, between two
  agents whose openings agree.

This reads `ashok205/kaggriculture-top10-replay-archive` (daily top-10 replays, parquet, one
`replay_json` per episode). For every episode it hashes both seats' first `--open` turns; when
they agree the episode is a **matched-opening pair**, and the two streams are compared only
over turns `--split`..719. What is reported is the difference between the winner's and the
loser's late game, aggregated across pairs -- never a single episode, which would be anecdote.

    python top10_lategame.py <archive dir> [--days N] [--open 100] [--split 400] [--limit N]
"""
import hashlib
import json
import os
import statistics as st
import sys
from collections import Counter, defaultdict

GOODS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
         "EGG", "MILK", "WOOL", "FERTILIZER")
UNIT_VERBS = ("WATER", "HARVEST", "PLANT", "PLACE", "FEED", "CARE",
              "PICKUP", "DROP", "DIG", "MOVE", "FERTILIZE")


def _actions(step_seat):
    """The action dict a seat emitted on one step, or an empty dict."""
    a = step_seat.get("action")
    return a if isinstance(a, dict) else {}


def stream_hash(steps, seat, upto):
    """Hash a seat's emitted actions over the first `upto` turns.

    Hashes the *unit* actions and the *shape* of the market queue, not its quantities:
    quantities respond to live prices, so including them would split packages that are in
    fact the same agent reacting to a different market.
    """
    h = hashlib.sha256()
    for t in range(min(upto, len(steps))):
        a = _actions(steps[t][seat])
        h.update(repr(a.get("farmer")).encode())
        h.update(repr(a.get("hands")).encode())
        h.update(repr([o[:2] for o in (a.get("market") or []) if isinstance(o, list)]).encode())
    return h.hexdigest()[:16]


def late_profile(steps, seat, split):
    """What one seat did from `split` to the end, as comparable scalars."""
    sells = defaultdict(int)
    sell_turns = defaultdict(list)
    orders = 0
    verbs = Counter()
    for t in range(split, len(steps)):
        a = _actions(steps[t][seat])
        for o in (a.get("market") or []):
            if not isinstance(o, list) or not o:
                continue
            orders += 1
            if o[0] == "SELL" and len(o) > 2:
                try:
                    sells[o[1]] += int(o[2])
                    sell_turns[o[1]].append(t)
                except (TypeError, ValueError):
                    pass
        f = a.get("farmer")
        if isinstance(f, str):
            verbs[f.split()[0]] += 1
        for hnd in (a.get("hands") or []):
            if isinstance(hnd, str):
                verbs[hnd.split()[0]] += 1
    prof = {"market_orders": orders, "sell_units_total": sum(sells.values())}
    for g in GOODS:
        prof["sell_" + g] = sells.get(g, 0)
        prof["firstsell_" + g] = min(sell_turns[g]) if sell_turns.get(g) else 0
    for v in UNIT_VERBS:
        prof["verb_" + v] = verbs.get(v, 0)
    return prof


def main():
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("--")]
    flags = {}
    for i, a in enumerate(argv):
        if a.startswith("--") and i + 1 < len(argv):
            flags[a[2:]] = argv[i + 1]
            if argv[i + 1] in args:
                args.remove(argv[i + 1])
    if not args:
        raise SystemExit(__doc__.strip().splitlines()[-1].strip())
    root = args[0]
    open_turns = int(flags.get("open", 100))
    split = int(flags.get("split", 400))
    limit = int(flags.get("limit", 10 ** 9))
    ndays = int(flags.get("days", 4))

    import pyarrow.parquet as pq
    files = sorted(f for f in os.listdir(root) if f.startswith("replays_"))[-ndays:]
    print("archive : %s" % root)
    print("files   : %s" % ", ".join(files))
    print("opening : first %d turns hashed     late split: turn %d\n" % (open_turns, split))

    pairs, checked, skipped = [], 0, 0
    # Streamed in small batches, never a whole day at once: one day's replays expand to
    # several GB of Python objects and reading one with `read_parquet` exhausted a 16 GB box
    # while a bench was running.
    for fn in files:
        pf = pq.ParquetFile(os.path.join(root, fn))
        for batch in pf.iter_batches(batch_size=4, columns=["replay_json"]):
            if len(pairs) >= limit:
                break
            for raw in batch.column("replay_json").to_pylist():
                if len(pairs) >= limit:
                    break
                checked += 1
                try:
                    rep = json.loads(raw)
                    steps = rep["steps"]
                    rewards = rep.get("rewards") or []
                    if len(steps) < split + 10 or len(rewards) != 2:
                        skipped += 1
                        continue
                    if rewards[0] == rewards[1] or rewards[0] is None or rewards[1] is None:
                        skipped += 1
                        continue
                    if stream_hash(steps, 0, open_turns) != stream_hash(steps, 1, open_turns):
                        continue
                    win = 0 if rewards[0] > rewards[1] else 1
                    pairs.append((late_profile(steps, win, split),
                                  late_profile(steps, 1 - win, split),
                                  abs(rewards[0] - rewards[1])))
                except Exception:
                    skipped += 1
                finally:
                    del raw
    print("episodes read           : %d  (skipped %d)" % (checked, skipped))
    print("matched-opening pairs   : %d\n" % len(pairs))
    if len(pairs) < 10:
        print("Too few matched-opening pairs to report. Either the archive's episodes are")
        print("cross-package (different openings), or --open is too strict.")
        return 0

    keys = sorted(pairs[0][0])
    rows = []
    for k in keys:
        d = [w[k] - l[k] for w, l, _ in pairs]
        nz = [x for x in d if x]
        if not nz:
            continue
        # how often the winner is the higher one, among pairs where they differ at all
        share = 100.0 * sum(1 for x in nz if x > 0) / len(nz)
        rows.append((abs(share - 50.0), share, k, st.median(d), len(nz)))
    rows.sort(reverse=True)

    print("%-26s%10s%12s%10s" % ("late-game quantity", "winner>", "median gap", "n differ"))
    print("-" * 58)
    for _, share, k, med, n in rows[:26]:
        print("%-26s%9.0f%%%12s%10d" % (k, share, format(med, "+,.0f"), n))
    print()
    print("`winner>` is the share of pairs, among those where the two sides differ at all,")
    print("in which the WINNER has the larger value. 50% is no signal; the list is sorted by")
    print("distance from 50%. A quantity near 50% is not a separator no matter how large its")
    print("median gap, and a small median gap at 80% is worth more than a big one at 52%.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
