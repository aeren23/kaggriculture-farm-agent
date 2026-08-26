#!/usr/bin/env python3
"""Route DNA: are the publicly-available routes actually DIFFERENT from the one we ship?

`docs/analyzes/architecture-decision-2026-08-26.md` recommends building a route portfolio
and names this as the first, cheapest, decision-falsifying check. destbreso's public DNA
analysis already reports that several notebooks advertising "route variants" ship blobs
byte-identical to known public routes (`mugundhjb`'s 10 variants among them). If every
accessible route decodes to OUR route, the portfolio plan collapses and option (a) becomes
the fallback.

Method: pull every base85/base64+zlib blob out of each downloaded notebook, decode what
decodes, and compare the resulting action tables against `agent_route`'s own
`_E279_LOW_ACTIONS` / `_E279_HIGH_ACTIONS` -- by exact hash first, then by per-turn
agreement so "near-identical" is distinguishable from "genuinely different".

Blobs are decoded as DATA and compared. Nothing here is executed or imported.
"""
from __future__ import annotations

import base64
import glob
import hashlib
import importlib.util
import json
import os
import re
import sys
import zlib

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NB_DIR = os.path.join(REPO, "docs", "web-search", "notebooks")

# base85 blobs in this competition's notebooks are zlib-compressed JSON, emitted by the
# same tooling lineage; base64 appears too. Try both, tolerate failure silently -- most
# long strings in a notebook are not routes.
BLOB_RE = re.compile(r"['\"]([A-Za-z0-9!#$%&()*+,\-./:;<=>?@\^_`{|}~]{400,})['\"]")


def decode_blob(text):
    """Decode one blob to raw bytes (b85 or b64, zlib-decompressed when applicable)."""
    for decoder in (base64.b85decode, base64.b64decode):
        try:
            raw = decoder(text)
        except Exception:
            continue
        try:
            raw = zlib.decompress(raw)
        except Exception:
            pass
        return raw
    return None


def blobs_to_tables(text, depth=0):
    """Yield every decodable action table reachable from `text`.

    Two-stage encoding is the norm in this competition's notebooks and the first version
    of this scanner missed it -- caught because it failed to find a route inside
    `salemali7_3094-score`, which is the notebook OUR OWN agent was adopted from and
    therefore must contain one. There the whole `main.py` is base64'd as a single payload
    and the action table is a SECOND b85 blob inside that decoded source. So: decode, and
    if the result is Python source rather than JSON, recurse into it.
    """
    if depth > 2:
        return
    for blob in BLOB_RE.findall(text):
        raw = decode_blob(blob)
        if raw is None:
            continue
        try:
            decoded = raw.decode("utf-8", errors="replace")
        except Exception:
            continue
        try:
            obj = json.loads(decoded)
        except Exception:
            obj = None
        if obj is None:
            # Not JSON -- likely Python source carrying a nested blob.
            if "b85decode" in decoded or "b64decode" in decoded:
                for nested in blobs_to_tables(decoded, depth + 1):
                    yield nested
            continue
        if isinstance(obj, list):
            yield "", obj
        elif isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, list):
                    yield f".{k}", v


def notebook_text(path):
    try:
        nb = json.load(open(path, encoding="utf-8"))
    except Exception:
        return ""
    out = []
    for cell in nb.get("cells", []):
        src = cell.get("source") or []
        out.append("".join(src) if isinstance(src, list) else str(src))
    return "\n".join(out)


def table_signature(table):
    """(hash, length) for an action table; None if it doesn't look like one."""
    if not isinstance(table, list) or len(table) < 100:
        return None
    if not all(isinstance(t, dict) for t in table[:5]):
        return None
    if not any("farmer" in t or "market" in t for t in table[:5]):
        return None
    blob = json.dumps(table, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()[:16], len(table)


def agreement(a, b):
    """Fraction of turns whose full action dict matches exactly."""
    n = min(len(a), len(b))
    if not n:
        return 0.0
    same = sum(1 for i in range(n)
               if json.dumps(a[i], sort_keys=True) == json.dumps(b[i], sort_keys=True))
    return same / n


def main():
    spec = importlib.util.spec_from_file_location(
        "ours", os.path.join(REPO, "agent_route", "main.py"))
    ours = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ours)
    mine = {
        "OUR_LOW": ours._E279_LOW_ACTIONS,
        "OUR_HIGH": ours._E279_HIGH_ACTIONS,
    }
    print("OUR SHIPPED ROUTES")
    for name, tbl in mine.items():
        sig = table_signature(tbl)
        print(f"  {name:10s} hash={sig[0]} turns={sig[1]}")

    print("\nSCANNING PUBLIC NOTEBOOKS")
    found = {}
    for nb in sorted(glob.glob(os.path.join(NB_DIR, "*", "*.ipynb"))):
        label = os.path.basename(os.path.dirname(nb))
        text = notebook_text(nb)
        blobs = BLOB_RE.findall(text)
        hits = 0
        seen = set()
        for i, (suffix, tbl) in enumerate(blobs_to_tables(text)):
            sig = table_signature(tbl)
            if sig is None or sig[0] in seen:
                continue
            seen.add(sig[0])
            key = f"{label}[{i}]{suffix}"
            found[key] = tbl
            hits += 1
            print(f"  {key:52s} hash={sig[0]} turns={sig[1]}")
        if not hits:
            print(f"  {label:52s} (no decodable action table; {len(blobs)} long strings)")

    if not found:
        print("\nNo external route tables decoded.")
        return

    print("\nCOMPARISON vs OUR SHIPPED ROUTES (exact-match agreement per turn)")
    print(f"  {'external route':52s} {'vs OUR_LOW':>11} {'vs OUR_HIGH':>12}  verdict")
    for key, tbl in found.items():
        lo = agreement(tbl, mine["OUR_LOW"])
        hi = agreement(tbl, mine["OUR_HIGH"])
        best = max(lo, hi)
        verdict = ("IDENTICAL to ours" if best >= 0.999 else
                   "near-identical" if best >= 0.95 else
                   "variant (same family)" if best >= 0.60 else
                   "*** GENUINELY DIFFERENT ***")
        print(f"  {key:52s} {lo:>10.2%} {hi:>11.2%}  {verdict}")


if __name__ == "__main__":
    main()
