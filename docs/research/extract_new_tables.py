#!/usr/bin/env python3
"""Extract the 2026-08-29 batch's NEW action tables into `route_tables/` for benching.

WHY. `scan_all_routes.py` over the refreshed corpus found **12 distinct tables, up from
the 9 the 2026-08-27 sweep called "the closed inventory"**. Three are new, and one of them
is the package `docs/analyzes/loss-anatomy-2026-08-28.md` §3/§7 specified and said we did
not have:

    7bafc27741e042fa   melon 24 / strawberry 42 / wheat 108 / carrot 0
        -- a melon flood AND strawberry-42 in one table. Appears in boatlee's V14
           (84/84 Base+Public Holdout), anasriaz, and romanrozen's Barnyard Economist.
           A SINGLE route: it has no LOW/HIGH companion, so per CLAUDE.md rule 10 it must
           be run in BOTH arms rather than split across a pair it was not derived for
           (the half-swap that measured -$49,900 on 2026-08-26).

    6fc1396cbb6664cd   melon 11 / strawberry 41 / wheat 134 / carrot 20   (LOW)
    9013fff9aa232786   melon 11 / strawberry 39 / wheat 128 / carrot 12   (HIGH)
        -- evelyn3976's Frontier V156, a genuine COHERENT PAIR (`_ACTIONS` +
           `_YARN_SECOND_ACTIONS`) from one notebook, and the only table family in the
           whole inventory that plants carrot at scale.

INTEGRITY. `bench_field._blob` documents that a table's payload is used "verbatim -- never
decoded and re-encoded". These tables arrive nested inside a base64'd main.py, sometimes
under a different coder, so a verbatim copy is not always available. Instead this writes a
fresh b85(zlib(json)) payload and **asserts the re-decoded table hashes to the digest
`scan_all_routes.py` reported**, which is a stronger guarantee than byte-copying a payload:
it checks the thing that matters (the table) rather than its envelope.

Rules basis: competition rules 6b/6c, publicly shared Competition Code on Kaggle notebooks
(`agent_route/README.md` "Rules basis"). The reference-agents dataset's `_TRACE` blob
remains excluded. Nothing here ships without a separate, measured adoption decision.
"""
from __future__ import annotations

import base64
import glob
import hashlib
import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

from scan_all_routes import scan_notebook, profile  # noqa: E402

CORPUS = os.path.join(REPO, "docs", "web-search", "notebooks-2026-08-29")
OUT_DIR = os.path.join(HERE, "route_tables")

# digest -> (output name, the source notebook dir to read it from, the table's own name)
WANTED = {
    "7bafc27741e042fa": ("BOATLEE_V14_MEL24_STR42",
                         "boatlee_84-84-base-public-holdout-v14-clone-preemption",
                         None),
    "6fc1396cbb6664cd": ("FRONTIER_V156_LOW",
                         "evelyn3976_kaggriculture-frontier-v156-coherent-liquidity-v6",
                         "_ACTIONS"),
    "9013fff9aa232786": ("FRONTIER_V156_HIGH",
                         "evelyn3976_kaggriculture-frontier-v156-coherent-liquidity-v6",
                         "_YARN_SECOND_ACTIONS"),
}


def digest_of(table):
    return hashlib.sha256(json.dumps(table, sort_keys=True).encode()).hexdigest()[:16]


def sources_in(directory):
    out = []
    for pattern in ("*.ipynb", "*.py"):
        out.extend(glob.glob(os.path.join(CORPUS, directory, pattern)))
    return sorted(out)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    written = []
    for want_digest, (out_name, directory, table_name) in WANTED.items():
        found = {}
        for path in sources_in(directory):
            found.update(scan_notebook(path))
        if not found:
            raise SystemExit(f"{out_name}: no decodable table in {directory}")

        matches = {name: table for name, table in found.items()
                   if digest_of(table) == want_digest
                   and (table_name is None or name.endswith(table_name))}
        if not matches:
            have = {name: digest_of(table) for name, table in found.items()}
            raise SystemExit(f"{out_name}: digest {want_digest} not in {directory}; "
                             f"that source carries {have}")
        name, table = sorted(matches.items())[0]

        payload = base64.b85encode(
            zlib.compress(json.dumps(table).encode(), 9)).decode()
        # Round-trip through the exact expression bench_field._decode will evaluate.
        restored = json.loads(zlib.decompress(base64.b85decode(payload)))
        if digest_of(restored) != want_digest:
            raise SystemExit(f"{out_name}: round-trip digest mismatch -- refusing to write")

        out_path = os.path.join(OUT_DIR, f"{out_name}.b85")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(payload)
        planted = profile(table)
        written.append((out_name, name, directory, want_digest, len(table), planted,
                        len(payload)))

    print(f"{'table':<26}{'source name':<24}{'sha':>18}{'turns':>7}"
          f"{'MEL':>5}{'STR':>5}{'WHE':>5}{'CAR':>5}{'b85 bytes':>11}")
    for out_name, name, directory, dgst, turns, planted, size in written:
        print(f"{out_name:<26}{name[:23]:<24}{dgst:>18}{turns:>7}"
              f"{planted.get('MELON', 0):>5}{planted.get('STRAWBERRY', 0):>5}"
              f"{planted.get('WHEAT', 0):>5}{planted.get('CARROT', 0):>5}{size:>11,}")
        print(f"{'':<26}from {directory}")
    print(f"\nwrote {len(written)} table(s) to {OUT_DIR}")


if __name__ == "__main__":
    main()
