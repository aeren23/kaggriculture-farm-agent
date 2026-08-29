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
    # Added 2026-08-29. The two corpora above were pulled 2026-08-25, and the 08-27 sweep
    # concluded "route inventory is closed" from them. Re-listing the competition showed
    # that verdict described what had been DOWNLOADED, not what exists: several high-vote
    # route-bearing notebooks had never been pulled at all -- kaitofukami sits on disk only
    # at v27 while v20 / v21.1 / v43 / v48 exist, v48 at 126 votes.
    os.path.join(REPO, "docs", "web-search", "notebooks-2026-08-29"),
]

# `kaggle kernels pull` yields a .py for script-type kernels and a .ipynb for notebooks.
# Globbing only *.ipynb silently skipped 5 of the 33 sources in the 2026-08-29 batch,
# which is the same shape of miss that produced the stale verdict above.
SOURCE_GLOBS = ("*.ipynb", "*.py")
CROPS = ("WHEAT", "CARROT", "MELON", "TOMATO", "STRAWBERRY")
HEAVY_THRESHOLD = 19
LIGHT_THRESHOLD = 12

# Encoded-payload shapes seen across this competition's notebooks. Tables are usually a
# nested blob inside a base64'd main.py -- a single-level scan misses them, which cost
# one wrong "no decodable table" result during the route-DNA work.
# `(?:\(\s*)*` after the decode call: kaitofukami wraps the payload in its own
# parenthesised group on a separate line --
#     base64.b85decode(
#     (
#         'c-rl~...'
#         '...'
#     ))
# -- and a bare `\s*` cannot step over that `(`. Without it every kaitofukami notebook
# reported "no decodable action table" (found 2026-08-29).
BLOB_RE = re.compile(
    r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:json\.loads\(\s*)?"
    r"(?:zlib\.decompress\(\s*)?base64\.(b85decode|b64decode)\(\s*(?:\(\s*)*"
    r"['\"]([A-Za-z0-9+/=!#$%&()*+\-;<=>?@^_`{|}~]{200,})['\"]",
)
OUTER_RE = re.compile(
    r"['\"]([A-Za-z0-9+/=!#$%&()*+\-;<=>?@^_`{|}~]{5000,})['\"]"
)


# Second silent-miss mode, found 2026-08-29. kaitofukami's notebooks (v20 / v21.1 / v43 /
# v48, the last at 126 votes) store the payload as HUNDREDS of short quoted chunks joined
# by Python's implicit string concatenation:
#
#     payload = (
#     'c-'
#     'pLdTi2?{mgRf?iZm5U^q2!gP)kL?8+cbh#2y856BPjkxd`fSZ}a5#tJB@pJ$j7p{ql)K#0*v})|zugxc~'
#     ...
#
# Both regexes below require ONE literal of >=200 / >=5000 characters, so every one of
# those notebooks reported "no decodable action table" -- the same shape of miss as the
# .ipynb-only glob. Removing the seams before matching costs nothing: the joined text is
# used for blob DETECTION only and is never executed, compiled or imported.
SEAM_RE = re.compile(r"['\"]\s*\+?\s*['\"]")


def _join_split_literals(source):
    """Collapse `'abc'\\n'def'` and `'abc' + 'def'` seams so one literal is visible."""
    return SEAM_RE.sub("", source)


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
    source = _join_split_literals(source)
    for name, coder, payload in BLOB_RE.findall(source):
        try:
            raw = _decode(payload, coder)
        except Exception:
            continue
        table = _as_table(raw)
        if table is not None:
            out[name] = table
            continue
        # Nested form 1: the blob decoded to a JSON MAP of module name -> module source.
        # kaitofukami's v48 bundles its whole package this way (`_V48_MODULES`), so the
        # routes sit one level below any Python source the scanner can see. Missing this
        # is why four kaitofukami notebooks -- the top-voted route family in the
        # competition -- reported "no decodable action table" until 2026-08-29.
        for n2, t2 in _tables_in_source_map(raw, seen).items():
            out.setdefault(f"{name}:{n2}", t2)
        # Nested form 2: the blob decoded to more Python source carrying its own tables.
        try:
            inner = raw.decode("utf-8")
        except Exception:
            continue
        if "b85decode" in inner or "b64decode" in inner:
            for n2, t2 in tables_in_source(inner, seen).items():
                out[n2] = t2
    return out


def _is_table_obj(obj):
    """Same test as `_as_table`, but on an already-parsed object."""
    if isinstance(obj, list) and 600 <= len(obj) <= 800:
        return any(isinstance(t, dict) and ("farmer" in t or "hands" in t)
                   for t in obj[:50])
    return False


def _walk_json(obj, seen, prefix="", depth=0):
    """Tables anywhere inside a decoded JSON container.

    Two shapes both occur in the wild and neither is a bare table:
      * a MAP of module name -> module source  (kaitofukami's `_V48_MODULES`), where the
        value is Python source to be re-scanned;
      * a MAP of route name -> table          (kaitofukami's `_V48_ROUTES`), where the
        value already IS the action list.
    An earlier version of this handled only the first and therefore still found nothing.
    """
    out = {}
    if depth > 4:
        return out
    if _is_table_obj(obj):
        out[prefix or "table"] = obj
        return out
    items = []
    if isinstance(obj, dict):
        items = [(str(k), v) for k, v in obj.items()]
    elif isinstance(obj, list):
        items = [(str(i), v) for i, v in enumerate(obj)]
    for key, value in items:
        name = f"{prefix}:{key}" if prefix else key
        if isinstance(value, str):
            if len(value) >= 200:
                for n2, t2 in tables_in_source(value, seen).items():
                    out.setdefault(f"{name}:{n2}", t2)
        elif isinstance(value, (dict, list)):
            out.update(_walk_json(value, seen, name, depth + 1))
    return out


def _tables_in_source_map(raw, seen):
    """Tables inside a decoded JSON container, whatever shape it takes."""
    try:
        obj = json.loads(raw)
    except Exception:
        return {}
    return _walk_json(obj, seen)


def cell_sources(path, raw):
    """Python source per cell for a .ipynb, or the whole file for a .py.

    A notebook stores `source` as a LIST of lines, so scanning the raw file text sees each
    line as its own JSON string. That is harmless for a payload written on one line -- the
    b85 alphabet contains no quote or backslash, so JSON escaping is the identity -- but it
    hides a payload that the Python source itself split across lines. Joining each cell's
    lines first is what makes `_join_split_literals` able to see the seams.
    """
    if not path.endswith(".ipynb"):
        return [raw]
    try:
        notebook = json.loads(raw)
    except Exception:
        return [raw]
    out = []
    for cell in notebook.get("cells", []) or []:
        source = cell.get("source")
        if isinstance(source, list):
            out.append("".join(str(line) for line in source))
        elif isinstance(source, str):
            out.append(source)
    return out or [raw]


def loose_payloads(source):
    """-> {name: table} for long free-standing literals, not just `base64.xdecode('...')`.

    `BLOB_RE` only matches a literal sitting directly inside a decode call. kaitofukami's
    notebooks instead do `payload = ('c-' 'pLdT...' ...)` and decode it many lines later,
    so the payload is a bare literal and BLOB_RE never sees it. This decodes any long
    literal as DATA, exactly as the rest of this file does -- nothing is exec'd.
    """
    out = {}
    for payload in OUTER_RE.findall(_join_split_literals(source)):
        for coder in ("b85decode", "b64decode"):
            try:
                decoded = _decode(payload, coder)
            except Exception:
                continue
            table = _as_table(decoded)
            if table is not None:
                out.setdefault(f"loose_{len(out)}", table)
                continue
            try:
                inner = decoded.decode("utf-8")
            except Exception:
                continue
            if "def agent" in inner or "b85decode" in inner or "b64decode" in inner:
                out.update(tables_in_source(inner, set()))
                out.update({f"loose_{len(out)}_{k}": v
                            for k, v in _archive_tables(decoded).items()})
    return out


def _archive_tables(decoded):
    """Tables inside a tar/gzip payload -- some notebooks ship main.py as an archive."""
    import io
    import tarfile
    out = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(decoded)) as tar:
            for member in tar.getmembers():
                if not member.isfile():
                    continue
                handle = tar.extractfile(member)
                if handle is None:
                    continue
                try:
                    text = handle.read().decode("utf-8", errors="ignore")
                except Exception:
                    continue
                out.update(tables_in_source(text, set()))
                out.update(loose_payloads(text))
    except Exception:
        pass
    return out


def scan_notebook(path):
    """-> {name: table} for one notebook/script, decoding payloads as data only."""
    with open(path, encoding="utf-8", errors="ignore") as fh:
        raw = fh.read()
    found = {}
    for source in cell_sources(path, raw):
        found.update(tables_in_source(source, set()))
    if found:
        return found
    for source in cell_sources(path, raw):
        found.update(loose_payloads(source))
    if found:
        return found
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
        for pattern in SOURCE_GLOBS:
            notebooks.extend(glob.glob(os.path.join(root, "**", pattern), recursive=True))
    notebooks = sorted(set(notebooks))
    print(f"scanning {len(notebooks)} notebook/script sources\n")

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
