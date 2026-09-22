#!/usr/bin/env python3
"""Compact the top-10 replay archive's shards into `resim_ledger` records, one row at a time.

`ashok205/kaggriculture-top10-replay-archive` stores each replay as a ~30 MB JSON string in a
parquet column. Reading shards in multi-row batches raised MemoryError on this machine before
(step16 §9), so this reads **one row per batch** and keeps only the compact record.

**Run it on a copy of the archive outside the OneDrive-synced project directory** -- a scan over
the synced copy stalled for 13 hours at near-zero CPU (step16 §9); the same scan from a
non-synced path took minutes.

    python archive_compact.py <archive dir> <out dir> <shard.parquet> [more shards...]
"""
import gc
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    import pyarrow.parquet as pq
    import resim_ledger as rl
    root, out_dir, shards = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    n = n_new = 0
    for shard in shards:
        pf = pq.ParquetFile(os.path.join(root, shard))
        for batch in pf.iter_batches(batch_size=1, columns=["episode_id", "replay_json"]):
            eid = batch.column("episode_id")[0].as_py()
            n += 1
            dst = os.path.join(out_dir, "%d.json.gz" % eid)
            if not os.path.exists(dst):
                raw = batch.column("replay_json")[0].as_py()
                try:
                    rec = rl.compact(json.loads(raw))
                    rl.save_compact(rec, dst)
                    n_new += 1
                except Exception as exc:
                    print("  %s failed: %r" % (eid, exc), flush=True)
                del raw
            del batch
            if n % 50 == 0:
                gc.collect()
                print("  %s  %d rows  %d new  %.0fs" % (shard, n, n_new, time.time() - t0), flush=True)
    print("done: %d rows, %d new, %.0fs" % (n, n_new, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
