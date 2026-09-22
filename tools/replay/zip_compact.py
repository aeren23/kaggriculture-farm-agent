#!/usr/bin/env python3
"""Compact the official daily replay dataset straight out of its zip, one member at a time.

`kaggle/kaggriculture-episodes-YYYY-MM-DD` holds the day's highest-rated ~640 episodes as ~33 MB
JSON files -- about 21 GB unpacked, which does not fit on a working disk. The downloaded zip is
~650 MB, so this reads each member from the zip, keeps its `resim_ledger` compact record (~20 KB)
and never writes the raw JSON anywhere.

    python zip_compact.py <dataset.zip> <out dir> [--limit N]
"""
import gc
import json
import os
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    import resim_ledger as rl
    argv = sys.argv[1:]
    limit = 0
    if "--limit" in argv:
        k = argv.index("--limit")
        limit = int(argv[k + 1])
        del argv[k:k + 2]
    src, out_dir = argv[0], argv[1]
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    n = n_new = 0
    with zipfile.ZipFile(src) as zf:
        names = [m for m in zf.namelist() if m.endswith(".json") and m[:-5].isdigit()]
        for name in names:
            if limit and n >= limit:
                break
            n += 1
            dst = os.path.join(out_dir, name[:-5] + ".json.gz")
            if os.path.exists(dst):
                continue
            try:
                with zf.open(name) as fh:
                    rec = rl.compact(json.load(fh))
                rl.save_compact(rec, dst)
                n_new += 1
            except Exception as exc:
                print("  %s failed: %r" % (name, exc), flush=True)
            if n % 50 == 0:
                gc.collect()
                print("  %d/%d  %d new  %.0fs" % (n, len(names), n_new, time.time() - t0), flush=True)
    print("done: %d members, %d new, %.0fs" % (n, n_new, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
