#!/usr/bin/env python3
"""Inventory every action table reachable from the public notebooks we have on disk.

WHY. The 2026-08-27 strategic review established three things: the architecture is not
the problem (junseok lee runs a fully static route at #3 / 2966.3 while our lineage
averages 1749); our own hardening is not the problem (measured today at +$1,328 against
the raw notebook head-to-head and within noise against recorded field opponents); so
**the route itself is the ceiling**. The field also has a measured rock-paper-scissors
structure, and the route that beats our lineage 24-8 (`kaitofukami`) is already on disk.

This scans every downloaded notebook for encoded action tables, decodes them AS DATA
ONLY (b85/b64 -> zlib -> json; nothing is exec'd, compiled or imported), and profiles
each one on the axes that the RPS analysis showed actually decide matchups.

Rules basis: competition rules 6b/6c cover publicly shared Competition Code on Kaggle's
own notebooks. The reference-agents dataset's `_TRACE` blob remains excluded -- see
agent_route/README.md "Rules basis". Nothing here is shipped without a separate,
explicit adoption decision and provenance record.
"""
import base64
import glob
import hashlib
import json
import os
import re
import zlib
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTEBOOK_DIRS = [
    os.path.join(REPO, "data", "external", "notebooks"),
    os.path.join(REPO, "docs", "web-search", "notebooks"),
]
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
HEAVY_THRESHOLD = 19
LIGHT_THRESHOLD = 12

# Encoded-payload shapes seen across this competition's notebooks. Tables are usually a
# nested blob inside a base64'd main.py -- a single-level scan misses them, which cost
# one wrong "no decodable table" result during the route-DNA work.
BLOB_RE = re.compile(
    r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:json\.loads\(\s*)?"
    r"(?:zlib\.decompress\(\s*)?base64\.(b85decode|b64decode)\(\s*"
    r"['\"]([A-Za-z0-9+/=!#$%&()*+\-;<=>?@^_`{|}~]{200,})['\"]",
)
OUTER_RE = re.compile(
    r"['\"]([A-Za-z0-9+/=!#$%&()*+\-;<=>?@^_`{|}~]{5000,})['\"]"
)


def _decode(payload, coder):
    raw = base64.b85decode(payload) if coder == "b85decode" else base64.b64decode(payload)
    try:
        raw = zlib.decompress(raw)
    except zlib.error:
        pass
    return raw


def _as_table(raw):
    """Return a decoded action table if `raw` is one, else None."""
    try:
        obj = json.loads(raw)
    except Exception:
        return None
    if isinstance(obj, list) and 600 <= len(obj) <= 800:
        if any(isinstance(t, dict) and ("farmer" in t or "hands" in t) for t in obj[:50]):
            return obj
    return None


def tables_in_source(source, seen):
    """-> {name: table} for every decodable action table in one Python source string."""
    out = {}
    for name, coder, payload in BLOB_RE.findall(source):
        try:
            raw = _decode(payload, coder)
        except Exception:
            continue
        table = _as_table(raw)
        if table is not None:
            out[name] = table
            continue
        # Nested: the blob decoded to more Python source carrying its own tables.
        try:
            inner = raw.decode("utf-8")
        except Exception:
            continue
        if "b85decode" in inner or "b64decode" in inner:
            for n2, t2 in tables_in_source(inner, seen).items():
                out[n2] = t2
    return out


def scan_notebook(path):
    """-> {name: table} for one .ipynb, decoding two-stage payloads as data only."""
    with open(path, encoding="utf-8", errors="ignore") as fh:
        raw = fh.read()
    found = tables_in_source(raw, set())
    if found:
        return found
    # Fall back: the notebook base64s its whole main.py as one long literal.
    for payload in OUTER_RE.findall(raw):
        for coder in ("b85decode", "b64decode"):
            try:
                decoded = _decode(payload, coder)
                source = decoded.decode("utf-8")
            except Exception:
                continue
            if "def agent" in source or "b85decode" in source or "b64decode" in source:
                found.update(tables_in_source(source, set()))
        if found:
            break
    return found


def profile(table):
    planted = Counter()
    for turn in table:
        if not isinstance(turn, dict):
            continue
        for unit in [turn.get("farmer")] + list(turn.get("hands") or []):
            if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                if unit[1] in CROPS:
                    planted[unit[1]] += 1
    return planted


def main():
    notebooks = []
    for root in NOTEBOOK_DIRS:
        notebooks.extend(glob.glob(os.path.join(root, "**", "*.ipynb"), recursive=True))
    print(f"scanning {len(notebooks)} notebooks\n")

    rows = []
    by_hash = {}
    for path in sorted(notebooks):
        owner = os.path.basename(os.path.dirname(path))
        try:
            found = scan_notebook(path)
        except Exception as exc:                      # pragma: no cover - diagnostic
            print(f"  ! {owner}: {exc}")
            continue
        if not found:
            print(f"  -- {owner}: no decodable action table")
            continue
        for name, table in found.items():
            digest = hashlib.sha256(
                json.dumps(table, sort_keys=True).encode()).hexdigest()[:16]
            planted = profile(table)
            rows.append((owner, name, digest, len(table), planted))
            by_hash.setdefault(digest, []).append(f"{owner}:{name}")
        print(f"  ok {owner}: {len(found)} table(s)")

    # Ours, for comparison -- the lineage measured at ~1749.
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_ar", os.path.join(REPO, "agent_route", "main.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ours = {}
    for label, table in (("SHIPPED_LOW", mod._E279_LOW_ACTIONS),
                         ("SHIPPED_HIGH", mod._E279_HIGH_ACTIONS)):
        ours[hashlib.sha256(
            json.dumps(table, sort_keys=True).encode()).hexdigest()[:16]] = label

    print(f"\n{'owner':34s} {'table':32s} {'sha':>16s} {'MEL':>4s} {'STR':>4s} "
          f"{'WHE':>4s} {'CAR':>4s} {'TOM':>4s}  bucket  note")
    print("-" * 128)
    for owner, name, digest, turns, planted in sorted(
            rows, key=lambda r: (-planted.get("MELON", 0), r[0])):
        melon = planted.get("MELON", 0)
        bucket = ("HEAVY" if melon >= HEAVY_THRESHOLD
                  else "light" if melon <= LIGHT_THRESHOLD else "mid")
        note = ""
        if digest in ours:
            note = f"<-- WE SHIP THIS ({ours[digest]})"
        elif len(by_hash[digest]) > 1:
            note = f"dup x{len(by_hash[digest])}"
        print(f"{owner[:34]:34s} {name[:32]:32s} {digest:>16s} {melon:>4d} "
              f"{planted.get('STRAWBERRY',0):>4d} {planted.get('WHEAT',0):>4d} "
              f"{planted.get('CARROT',0):>4d} {planted.get('TOMATO',0):>4d}  "
              f"{bucket:6s}  {note}")

    distinct = {r[2] for r in rows}
    print(f"\n{len(rows)} tables found, {len(distinct)} distinct.")
    print("Live field reference: the melon-heavy population we face is melon 19 / "
          "strawberry 37 / wheat 143 -- a profile none of OUR tables carries.")


if __name__ == "__main__":
    main()
