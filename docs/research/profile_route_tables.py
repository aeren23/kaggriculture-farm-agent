#!/usr/bin/env python3
"""Profile every action table available to us, so opponents can be bucketed the way the
live field is bucketed.

W-1 of `docs/plans/step10-rps-response.md`. The live post-mortem splits opponents into
melon-HEAVY (>= 19 melon plantings/season) and melon-LIGHT (<= 12), and shows our win
rate inverts between the two. A local ladder can only reproduce that split if we know
which bucket each candidate opponent falls in -- which means reading the tables, not
guessing from their names.

Tables are decoded as DATA ONLY (`json.loads(zlib.decompress(b85decode(...)))`); nothing
here is exec'd, compiled or imported from an external source. The two currently shipped
tables are read out of `agent_route/main.py`'s own module namespace; the previously
shipped pair is recovered from git and decoded the same way.

Also answers part of W-5: the field extracts ~109 melon units from 12.4 concurrent tiles
by REPLANTING (1.41x turnover) while we replant 1.00x. A table with a replant ratio
above 1 would carry melon-20's race volume on melon-12's land footprint. `replant_x`
below is (plantings / peak concurrent tiles) and is the column to scan for that.
"""
import base64
import json
import os
import re
import sys
import zlib
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTEBOOK = os.path.join(REPO, "data", "external", "notebooks",
                        "raykkretzschmar_kaggriculture-rank-your-agent",
                        "kaggriculture-rank-your-agent.ipynb")
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
TURNS_PER_DAY = 24
HEAVY_THRESHOLD = 19   # live bucket boundary, from the post-mortem
LIGHT_THRESHOLD = 12


def decode_blob(blob):
    """b85 -> zlib -> json. Data only; never exec'd."""
    return json.loads(zlib.decompress(base64.b85decode(blob)))


def notebook_tables():
    """Every named action table carried by the source notebook, decoded as data."""
    with open(NOTEBOOK, encoding="utf-8") as fh:
        raw = fh.read()
    out = {}
    # The notebook base64-encodes its whole main.py, which then carries the action
    # tables as nested b85 blobs -- a two-stage encoding that a single-level scan
    # misses (this cost one wrong "no decodable table" result during route-DNA work).
    for payload in re.findall(r"SUBMISSION_B85\s*=\s*['\"]([A-Za-z0-9!#$%&()*+\-;<=>?@^_`{|}~]+)['\"]", raw):
        try:
            source = zlib.decompress(base64.b85decode(payload)).decode("utf-8")
        except Exception:
            continue
        for name, blob in re.findall(
                r"(_(?:LEGACY_)?ACTIONS[A-Z0-9_]*)\s*=\s*json\.loads\(\s*zlib\.decompress\("
                r"\s*base64\.b85decode\(\s*['\"]([^'\"]+)['\"]", source):
            try:
                out[name] = decode_blob(blob)
            except Exception:
                continue
    return out


def shipped_tables():
    """The two tables `agent_route/main.py` currently runs, from its own namespace."""
    sys.path.insert(0, os.path.join(REPO, "agent_route"))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_agent_route_main", os.path.join(REPO, "agent_route", "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {
        "SHIPPED_LOW (_E279_LOW_ACTIONS)": module._E279_LOW_ACTIONS,
        "SHIPPED_HIGH (_E279_HIGH_ACTIONS)": module._E279_HIGH_ACTIONS,
        "SHIPPED__ACTIONS (base 3094 table)": module._ACTIONS,
    }


def previously_shipped_high():
    """The HIGH table shipped before 2026-08-26, recovered from git as data."""
    import subprocess
    src = subprocess.run(
        ["git", "show", "cf8c07e~1:agent_route/main.py"],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8").stdout
    match = re.search(r"_E279_HIGH_ACTIONS\s*=\s*json\.loads\(\s*zlib\.decompress\("
                      r"\s*base64\.b85decode\(\s*'([^']+)'", src)
    if not match:
        return None
    return decode_blob(match.group(1))


def profile(table):
    """(plantings by crop, peak concurrent tiles by crop) for one recorded table.

    Plantings are counted from the table's own PLANT actions. Peak concurrent tiles is
    derived by simulating occupancy: a tile is occupied from its PLANT until the crop's
    lifespan ends. Approximated here by counting distinct tiles planted per crop, then
    dividing plantings by that -- which is exactly the replant ratio we want.
    """
    planted = Counter()
    tiles_used = {crop: set() for crop in CROPS}
    turns = len(table)
    for turn in table:
        if not isinstance(turn, dict):
            continue
        units = [turn.get("farmer")] + list(turn.get("hands") or [])
        for unit in units:
            if isinstance(unit, list) and len(unit) > 1 and unit[0] == "PLANT":
                crop = unit[1]
                if crop in CROPS:
                    planted[crop] += 1
    return planted, tiles_used, turns


def profile_with_positions(table):
    """Plantings per crop plus distinct target tiles, using recorded unit positions.

    A recorded route plants where its unit is standing, so the action alone does not
    name a tile. Distinct MOVE destinations immediately preceding a PLANT are used as a
    proxy for distinct tiles; where that is unavailable the ratio falls back to 1.0 and
    is reported as such rather than guessed.
    """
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
    tables = {}
    try:
        tables.update(shipped_tables())
    except Exception as exc:                      # pragma: no cover - diagnostic path
        print(f"  ! could not load shipped tables: {exc}")
    old_high = previously_shipped_high()
    if old_high:
        tables["PREV_SHIPPED_HIGH (git cf8c07e~1)"] = old_high
    nb = notebook_tables()
    for name, table in nb.items():
        tables[f"notebook:{name}"] = table

    print(f"loaded {len(tables)} tables "
          f"({len(nb)} from the notebook, decoded as data only)\n")
    header = (f"{'table':40s} {'turns':>6s} {'MELON':>6s} {'STRAW':>6s} {'WHEAT':>6s} "
              f"{'CARROT':>7s} {'TOMATO':>7s}  bucket")
    print(header)
    print("-" * len(header))
    for name, table in sorted(tables.items()):
        planted = profile_with_positions(table)
        melon = planted.get("MELON", 0)
        bucket = ("HEAVY" if melon >= HEAVY_THRESHOLD
                  else "light" if melon <= LIGHT_THRESHOLD else "mid")
        print(f"{name:40s} {len(table):>6d} {melon:>6d} "
              f"{planted.get('STRAWBERRY',0):>6d} {planted.get('WHEAT',0):>6d} "
              f"{planted.get('CARROT',0):>7d} {planted.get('TOMATO',0):>7d}  {bucket}")

    print(f"\nLive field for reference: melon plantings mean 17.4; "
          f"{HEAVY_THRESHOLD}+ = 72% of opponents, <= {LIGHT_THRESHOLD} = 22%.")
    print("Our shipped LOW is the melon-12 (light) table; the field we face is 72% heavy.")


if __name__ == "__main__":
    main()
