#!/usr/bin/env python3
"""Download live replays and keep only their compact form -- the raw file is ~30 MB each.

A live replay is 30-35 MB of JSON (the full observation at every one of 720 steps, twice), so
360 of them do not fit on a working disk. `resim_ledger.compact` keeps the seed, both action
streams and the money trace -- everything re-simulation needs -- at ~20 KB gzipped, and the raw
file is deleted as soon as it is compacted.

Replays come from the episode CDN, which answers with a 301 to
`https://www.kaggle.com/competitions/episodes/<id>/replay.json`; follow it.

    python fetch_compact.py <episodes.json from our_live_episodes.py> <out dir> [--workers N]
    python fetch_compact.py --ids 111,222,333 <out dir>

Memory: `json.load` of one raw replay peaks at several hundred MB, so keep `--workers` small on
a machine with little free RAM (2 is the default).
"""
import json
import os
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CDN = "https://www.kaggleusercontent.com/episodes/%d.json"


def fetch_one(episode_id, out_dir):
    """Download, compact, delete. Returns (episode_id, status)."""
    import resim_ledger  # imported in the worker so the parent stays light
    dst = os.path.join(out_dir, "%d.json.gz" % episode_id)
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return episode_id, "cached"
    tmp = os.path.join(out_dir, "_raw_%d.json" % episode_id)
    try:
        for attempt in range(3):
            try:
                req = urllib.request.Request(CDN % episode_id, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=180) as resp, open(tmp, "wb") as fh:
                    while True:
                        chunk = resp.read(1 << 20)
                        if not chunk:
                            break
                        fh.write(chunk)
                break
            except Exception as exc:  # network hiccup: retry, then report
                if attempt == 2:
                    return episode_id, "download failed: %r" % (exc,)
                time.sleep(3)
        with open(tmp, encoding="utf-8") as fh:
            replay = json.load(fh)
        rec = resim_ledger.compact(replay)
        del replay
        resim_ledger.save_compact(rec, dst)
        return episode_id, "ok"
    except Exception as exc:
        return episode_id, "failed: %r" % (exc,)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def main():
    argv = sys.argv[1:]
    workers = 2
    if "--workers" in argv:
        k = argv.index("--workers")
        workers = int(argv[k + 1])
        del argv[k:k + 2]
    if argv and argv[0] == "--ids":
        ids = [int(x) for x in argv[1].split(",") if x.strip()]
        out_dir = argv[2]
    else:
        with open(argv[0], encoding="utf-8") as fh:
            data = json.load(fh)
        ids = sorted({int(r["episode"]) for rows in data.values() for r in rows
                      if r.get("state") == "COMPLETED"})
        out_dir = argv[1]
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    done = 0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fetch_one, e, out_dir) for e in ids]
        for fut in as_completed(futures):
            eid, status = fut.result()
            done += 1
            if status not in ("ok", "cached") or done % 10 == 0:
                print("  %4d/%d  %6.0fs  %s %s" % (done, len(ids), time.time() - t0, eid, status),
                      flush=True)
    print("done: %d episodes in %.0fs" % (len(ids), time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
