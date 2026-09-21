#!/usr/bin/env python3
"""Rebuild a public Kaggriculture notebook into a runnable agent directory.

Every candidate this project has adopted follows the same shape: `%%writefile` cells that emit
the runtime files, plus a cell holding a base64/gzip payload of the recorded route data. This
turns a pulled `.ipynb` into a directory the bench can run, and reports any hash declarations the
notebook makes about its own files so integrity can be checked rather than assumed.

Two mechanics that have already cost time here:

* `Path.write_text` in the notebook produces LF on Kaggle's Linux workers; on Windows the same
  call writes CRLF and every declared sha256 then mismatches. Files are written with
  `newline=""` so the bytes match what the author hashed.
* the payload cell often expects a `WORK` global (the notebook's working directory), so it is
  provided rather than left to raise.

    python p8_build_candidate.py <notebook.ipynb> <output dir>
"""
import base64
import gzip
import hashlib
import json
import os
import re
import sys


def cells(path):
    nb = json.load(open(path, encoding="utf-8"))
    return [(c.get("cell_type"), "".join(c.get("source") or [])) for c in nb.get("cells", [])]


#: a base64 blob long enough to be a payload rather than a hash or a short constant
_B64_BLOB = re.compile(r"['\"]([A-Za-z0-9+/=\s]{2000,})['\"]")


def _stub_ipython():
    """Make `import IPython` succeed for notebooks that only decorate their output.

    A payload cell is being run for its side effect -- writing the agent's files -- and a
    notebook that wraps that in `IPython.display` should not fail to build over a display
    stack we do not have. Only inserted when IPython is genuinely absent, so a real install
    still wins.
    """
    if "IPython" in sys.modules:
        return
    try:
        import IPython  # noqa: F401
        return
    except ImportError:
        pass
    import types
    ip = types.ModuleType("IPython")
    display = types.ModuleType("IPython.display")
    display.display = lambda *a, **k: None
    for name in ("HTML", "Markdown", "Image", "Javascript", "FileLink", "clear_output"):
        setattr(display, name, lambda *a, **k: None)
    ip.display = display
    ip.get_ipython = lambda: None
    sys.modules["IPython"] = ip
    sys.modules["IPython.display"] = display


def extract_archive(src, out, written):
    """If a cell carries a base64'd tar (optionally gzipped), extract its members.

    Returns True when something was extracted. Directory structure is preserved — one
    package ships its modules in an `e776_pkg/` subdirectory and flattening it to
    basenames leaves `main.py` raising `ModuleNotFoundError` at load, which then scores
    as a maximally-different board rather than a broken build. Paths that would escape
    `out` (absolute, or containing `..`) are refused: the archive comes from an
    untrusted notebook.
    """
    import io
    import tarfile

    candidates = [re.sub(r"\s+", "", m.group(1)) for m in _B64_BLOB.finditer(src)]

    # Split literals joined by implicit concatenation inside parentheses --
    #     ARCHIVE_B64 = (
    #         'H4sIAAA...'
    #         '...more...'
    #     )
    # Taking only the first chunk yields a truncated stream that gzip rejects. This
    # project has already been bitten by exactly this shape once (`_V48_ROUTES`), so
    # every run of adjacent short literals is joined and tried as one blob too.
    for assign in re.finditer(r"=\s*\((.*?)\)", src, re.S):
        chunks = re.findall(r"['\"]([A-Za-z0-9+/=\s]*)['\"]", assign.group(1))
        joined = re.sub(r"\s+", "", "".join(chunks))
        if len(joined) >= 2000:
            candidates.append(joined)

    for blob in candidates:
        try:
            raw = base64.b64decode(blob)
        except Exception:
            continue
        if raw[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                continue
        try:
            archive = tarfile.open(fileobj=io.BytesIO(raw))
            members = archive.getmembers()
        except Exception:
            continue
        got = 0
        out_root = os.path.abspath(out)
        for member in members:
            if not member.isfile():
                continue
            name = member.name.lstrip("./")
            if not name or os.path.isabs(member.name) or ".." in name.split("/"):
                print("   refused archive member outside the output dir: %r" % member.name)
                continue
            target = os.path.abspath(os.path.join(out_root, name))
            if os.path.commonpath([out_root, target]) != out_root:
                print("   refused archive member outside the output dir: %r" % member.name)
                continue
            handle = archive.extractfile(member)
            if handle is None:
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(handle.read())
            written.append(name)
            got += 1
        if got:
            print("   extracted %d files from an embedded tar archive" % got)
            return True
    return False


def build(path, out):
    os.makedirs(out, exist_ok=True)
    written = []
    payload_cells = []
    declared = {}

    for kind, src in cells(path):
        if kind != "code":
            continue
        m = re.match(r"%%writefile\s+(\S+)\s*\n(.*)", src, re.S)
        if m:
            name = m.group(1)
            with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as fh:
                fh.write(m.group(2))
            written.append(name)
            continue
        if "expected_hashes" in src:
            found = re.search(r"expected_hashes\s*=\s*(\{[^}]*\})", src, re.S)
            if found:
                try:
                    declared = json.loads(found.group(1).replace("'", '"'))
                except Exception:
                    pass
        # a third packaging shape: the whole agent as one `AGENT_SOURCE = '...'` literal
        if re.match(r"\s*AGENT_SOURCE\s*=", src):
            ns = {"__name__": "__main__"}
            for mod in ("hashlib", "base64", "gzip", "zlib", "lzma", "json", "os", "re"):
                ns[mod] = __import__(mod)
            from pathlib import Path
            ns["Path"] = Path
            try:
                exec(compile(src, "agent_source", "exec"), ns)
            except Exception as exc:
                print("   AGENT_SOURCE cell raised (%s: %s)" % (type(exc).__name__, exc))
            body = ns.get("AGENT_SOURCE")
            if isinstance(body, str):
                with open(os.path.join(out, "main.py"), "w",
                          encoding="utf-8", newline="") as fh:
                    fh.write(body)
                written.append("main.py")
            continue

        # a fourth shape: `SETTINGS = {...}` written out to settings.json, which the
        # package's own main.py then reads at import. Three candidates in a row
        # (rescue, two-coins, most-powerfull-route) needed this written by hand because
        # the cell is neither a %%writefile nor a compressed payload; without it the
        # agent raises at load and banks exactly its starting money, which reads as a
        # working-but-useless build rather than a missing file.
        if re.match(r"\s*SETTINGS\s*=", src):
            ns = {"json": __import__("json")}
            from pathlib import Path
            ns["WORK"] = Path(out)
            try:
                exec(compile(src, "settings", "exec"), ns)
            except Exception as exc:
                print("   SETTINGS cell raised (%s: %s)" % (type(exc).__name__, exc))
            settings = ns.get("SETTINGS")
            target = os.path.join(out, "settings.json")
            if isinstance(settings, dict) and not os.path.exists(target):
                with open(target, "w", encoding="utf-8", newline="") as fh:
                    fh.write(json.dumps(settings, indent=2, sort_keys=True,
                                        ensure_ascii=False, allow_nan=False) + "\n")
                written.append("settings.json")
            continue

        # a sixth shape: the agent as a tuple of bytes literals joined and written with
        # `MAIN.write_bytes(SOURCE_BYTES)`, guarded by a sha256 the notebook asserts itself.
        # Executing the cell is both simpler than re-implementing the join and better: the
        # notebook's own integrity check runs, so a truncated paste fails loudly here instead
        # of producing an agent that loads and quietly misbehaves.
        if re.search(r"^SOURCE_BYTES\s*=", src, re.M):
            from pathlib import Path
            ns = {"__name__": "__main__", "WORKDIR": Path(out), "WORK": Path(out)}
            for mod in ("hashlib", "base64", "gzip", "zlib", "json", "os", "re", "io"):
                ns[mod] = __import__(mod)
            ns["Path"] = Path
            try:
                exec(compile(src, "source_bytes", "exec"), ns)
                written.append("main.py")
            except AssertionError as exc:
                print("   SOURCE_BYTES integrity check FAILED: %s" % exc)
            except Exception as exc:
                print("   SOURCE_BYTES cell raised (%s: %s)" % (type(exc).__name__, exc))
            continue

        # a fifth shape: the finished submission tarball, base64'd into a literal
        # (`ARCHIVE_B64 = '...'`). Decodes to gzip -> tar; extracting its members is
        # both simpler and safer than executing the notebook's own packaging cell.
        if extract_archive(src, out, written):
            continue

        if "base64" in src and ("gzip" in src or "zlib" in src):
            payload_cells.append(src)

    _stub_ipython()
    for src in payload_cells:
        cwd = os.getcwd()
        os.chdir(out)
        try:
            from pathlib import Path
            # Names the author's Kaggle session had and ours does not. `WORK` and `WORKDIR`
            # are the two spellings seen for the notebook's working directory, and a notebook
            # that merely decorates its output with `IPython.display` should not fail to build
            # over a missing display stack.
            ns = {"__name__": "__main__", "WORK": Path("."), "WORKDIR": Path("."),
                  "Path": Path, "os": os, "sys": sys, "re": re, "json": json,
                  "base64": base64, "gzip": gzip, "hashlib": hashlib}
            exec(compile(src, "payload", "exec"), ns)
        except Exception as exc:
            print("   payload cell skipped (%s: %s)" % (type(exc).__name__, exc))
        finally:
            os.chdir(cwd)

    produced = sorted(os.listdir(out))
    print("   wrote %d writefile targets, ran %d payload cells" % (len(written), len(payload_cells)))
    print("   files: %s" % produced)
    if declared:
        allok = True
        for name, want in declared.items():
            p = os.path.join(out, name)
            if not os.path.exists(p):
                print("   %-16s MISSING" % name)
                allok = False
                continue
            got = hashlib.sha256(open(p, "rb").read()).hexdigest()
            allok = allok and got == want
            print("   %-16s %-7s %s" % (name, "MATCH" if got == want else "DIFFER", got[:16]))
        print("   integrity: %s" % ("all declared hashes match"
                                    if allok else "MISMATCH -- do not ship"))
    else:
        print("   (notebook declares no hashes for its own files)")
    return produced


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    print("building %s" % sys.argv[1])
    build(sys.argv[1], sys.argv[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
