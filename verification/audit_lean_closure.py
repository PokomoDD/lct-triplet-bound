#!/usr/bin/env python3
"""Audit the transitive source-import closure of
`CslibFrontier.DataStructure.SplayTree.PatternLinear` inside a local checkout.

Usage:
    python audit_lean_closure.py --root /path/to/cslib-frontier [--check-github]

Computes:
  * transitive imports of modules in namespaces `CslibFrontier` and `Cslib`
    (parsing `import`, `public import`, `meta import`, `import all` lines with
    comments and string literals stripped), and counts external mathlib/etc.
    modules imported by that closure;
  * line counts;
  * forbidden constructs after stripping comments and strings: `sorry`, `axiom`,
    `admit`, `native_decide`, `unsafe`, `implemented_by`, `extern`;
  * with `--check-github`: fetches the git tree listing of the upstream commit via
    the GitHub REST API and verifies that every `CslibFrontier` closure file's
    local git blob SHA-1 (`sha1("blob <len>\\0" + bytes)`) equals the upstream
    blob SHA recorded on GitHub.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request

COMMIT = "f0eaf35eb76b91b54f5f62da8358e3f423a724d5"
ROOT_MOD = "CslibFrontier.DataStructure.SplayTree.PatternLinear"

IMPORT_LINE_RE = re.compile(r"^\s*(?:(?:public|meta)\s+)*import\b([^\n]*)")
MOD_TOKEN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.']*$")


def parse_imports(clean_text: str):
    deps = []
    for line in clean_text.splitlines():
        m = IMPORT_LINE_RE.match(line)
        if not m:
            continue
        rest = m.group(1).strip()
        tokens = [t for t in re.split(r"[\s,]+", rest) if t]
        for t in tokens:
            if t == "all":
                continue
            if MOD_TOKEN_RE.match(t):
                deps.append(t)
    return deps


def strip_comments_and_strings(text: str) -> str:
    # Lean block comments can nest
    out = []
    i, n = 0, len(text)
    depth = 0
    while i < n:
        if depth == 0 and text.startswith("/-", i) and not text.startswith("/--", i) or (depth == 0 and text.startswith("/--", i)):
            depth += 1
            i += 2
            continue
        if depth > 0:
            if text.startswith("/-", i):
                depth += 1
                i += 2
            elif text.startswith("-/", i):
                depth -= 1
                i += 2
            else:
                i += 1
            continue
        if text.startswith("--", i):
            j = text.find("\n", i)
            i = n if j == -1 else j
            continue
        if text[i] == '"':
            # string literal (handle escapes); keep spaces so tokens don't merge
            out.append(" ")
            i += 1
            while i < n and text[i] != '"':
                if text[i] == "\\":
                    i += 2
                else:
                    i += 1
            i += 1
            out.append(" ")
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def find_mod_file(root: Path, mod: str):
    rel = Path(*mod.split(".")).with_suffix(".lean")
    top = mod.split(".")[0]
    # Lake package directory names (check actual .lake/packages dir name case variants)
    candidates = []
    if top == "CslibFrontier":
        candidates.append(root / rel)
    else:
        candidates.append(root / rel)
        pkgs = root / ".lake" / "packages"
        if pkgs.is_dir():
            for pkg in pkgs.iterdir():
                if pkg.is_dir():
                    candidates.append(pkg / rel)
    for c in candidates:
        if c.is_file():
            return c
    return None


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="path to cslib-frontier checkout")
    ap.add_argument("--check-github", action="store_true", help="verify git blob SHA-1 against GitHub tree API")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    seen_files = set()
    seen_mods = set()
    queue = [ROOT_MOD]
    line_counts = {}
    forbidden_hits = []
    pkg_mods = {}
    lean_core_mods = set()

    while queue:
        mod = queue.pop()
        if mod in seen_mods:
            continue
        seen_mods.add(mod)
        if mod == "Init" or mod.startswith("Lean.") or mod.startswith("Init."):
            lean_core_mods.add(mod)
            continue
        p = find_mod_file(root, mod)
        if p is None:
            # non-file module root or toolchain module not shipped as source
            lean_core_mods.add(mod)
            continue
        rp = p.resolve()
        if rp in seen_files:
            continue
        seen_files.add(rp)
        raw = rp.read_text(encoding="utf-8")
        line_counts[str(rp)] = len(raw.splitlines())
        clean = strip_comments_and_strings(raw)
        top = mod.split(".")[0]
        pkg_mods.setdefault(top, set()).add(mod)
        for tok in ["sorry", "axiom", "admit", "native_decide", "unsafe", "implemented_by", "extern"]:
            if re.search(r"\b" + tok + r"\b", clean):
                # audit forbidden tokens only in cslib/cslib-frontier files
                if top in ("Cslib", "CslibFrontier"):
                    forbidden_hits.append((mod, tok))
        for dep in parse_imports(clean):
            queue.append(dep)

    csf_mods = sorted(m for m in pkg_mods.get("CslibFrontier", set()))
    cs_lib_mods = sorted(m for m in pkg_mods.get("Cslib", set()))
    total_lines = sum(line_counts.values())
    print(f"Root module: {ROOT_MOD}")
    print(f"Internal closure: {len(csf_mods)} CslibFrontier modules + {len(cs_lib_mods)} Cslib modules")
    print("All parsed source modules by package/namespace:")
    for k in sorted(pkg_mods):
        print(f"  {k}: {len(pkg_mods[k])}")
    print(f"Lean core / Init modules referenced (precompiled in toolchain, not scanned as source here): {len(lean_core_mods)}")
    print(f"Total lines across all scanned source files in closure: {total_lines}")
    print(f"Forbidden keyword hits in CslibFrontier/Cslib files (sorry/axiom/admit/native_decide/unsafe/implemented_by/extern): {len(forbidden_hits)}")
    assert not forbidden_hits, forbidden_hits

    if args.check_github:
        url = f"https://api.github.com/repos/cslib-community/cslib-frontier/git/trees/{COMMIT}?recursive=1"
        req = urllib.request.Request(url, headers={"User-Agent": "lct-triplet-bound-audit"})
        with urllib.request.urlopen(req, timeout=60) as r:
            tree = json.loads(r.read().decode("utf-8"))["tree"]
        blob_map = {item["path"]: item.get("sha") for item in tree if item.get("type") == "blob"}
        matched = 0
        mismatches = []
        for mod in csf_mods:
            rel = str(Path(*mod.split(".")).with_suffix(".lean")).replace("\\", "/")
            data = (root / rel).read_bytes()
            local_sha = git_blob_sha1(data)
            remote_sha = blob_map.get(rel)
            if local_sha == remote_sha:
                matched += 1
            else:
                mismatches.append(rel)
        print(f"GitHub commit {COMMIT}: CslibFrontier files blob-SHA1 matched={matched}, mismatches={len(mismatches)}")
        assert not mismatches, mismatches

    print("CLOSURE AUDIT PASSED.")


if __name__ == "__main__":
    main()
