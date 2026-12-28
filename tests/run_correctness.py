#!/usr/bin/env python3
"""Self-contained correctness tests for the common-triplet counting algorithms.

Checks (default suite):
  1. Source integrity: SHA-256 of the published C++ / Python sources (code semantics unchanged).
  2. Exact O(n^3) brute force on 500 small random pairs (n = 3..40), with diverse
     tree shapes (random splits, balanced, combs), permuted multi-character labels,
     internal node labels, branch lengths, and whitespace formatting.
  3. Three-way cross-check (LCT C++ == LCT Python == static Top Tree C++) on
     120 medium pairs (n = 50..600) plus structured comb/balanced cases.
  4. Built-in C++ invariant flags: --ref (naive reference), --check (compressed
     edge closure), --check2 (aggregate invariants).
  5. With --large: n = 131072 and n = 262144 exact cross-check between the LCT C++
     implementation and the static Top Tree C++ implementation.

No third-party Python packages are required. All binaries are built in a
temporary directory that is deleted on exit.
"""

import argparse
import hashlib
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_SHA256 = {
    "final_triplet.cpp": "701d67f2c50d73bf24b089704e81f88c53807329ff85bc547171e668498df7f4",
    "triplet_agg.py": "1d217f250b3e4c10f416c8991bb4a164f61deaeb544de02c8cd30da66304430d",
    "triplet_toptree.cpp": "31886c14cd19ccb411c0c4b6d6efd1dace270d8fec66ea9547623cb6f1dd3fcb",
}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# Newick parser for the brute-force checker (mirrors documented input grammar)
# ---------------------------------------------------------------------------

class BNode:
    __slots__ = ("l", "r", "label")

    def __init__(self, l=None, r=None, label=""):
        self.l, self.r, self.label = l, r, label


def parse_newick_brute(s: str):
    i, n = 0, len(s)
    leaves = {}

    def skip_ws():
        nonlocal i
        while i < n and s[i] in " \t\r\n":
            i += 1

    def skip_suffix():
        nonlocal i
        while i < n and s[i] not in " \t\r\n,):;":
            i += 1
        skip_ws()
        if i < n and s[i] == ":":
            i += 1
            while i < n and s[i] not in ",);":
                i += 1

    def rec():
        nonlocal i
        skip_ws()
        if s[i] == "(":
            i += 1
            l = rec()
            skip_ws()
            assert s[i] == ",", (i, s[i:i + 20])
            i += 1
            r = rec()
            skip_ws()
            assert s[i] == ")", (i, s[i:i + 20])
            i += 1
            node = BNode(l, r, "")
            skip_suffix()
            return node
        else:
            st = i
            while i < n and s[i] not in " \t\r\n(),:;":
                i += 1
            lab = s[st:i]
            skip_suffix()
            node = BNode(None, None, lab)
            leaves[lab] = node
            return node

    root = rec()
    skip_ws()
    assert i < n and s[i] == ";", (i, s[i:i + 20])
    return root, leaves


def lca_matrix(root: BNode, leaves, labels):
    """Direct ancestor-walk LCA for small n; returns (lca_node_dict, depth_dict)."""
    depth = {}
    parent = {id(root): None}

    def dfs(u, d, par):
        uid = id(u)
        parent[uid] = par
        depth[uid] = d
        if u.l is not None:
            dfs(u.l, d + 1, uid)
            dfs(u.r, d + 1, uid)

    dfs(root, 0, None)

    def lca_id(ua, ub):
        a, b = id(ua), id(ub)
        anc = set()
        cur = a
        while cur is not None:
            anc.add(cur)
            cur = parent[cur]
        cur = b
        while cur not in anc:
            cur = parent[cur]
        return cur

    lcas = {}
    for a in labels:
        for b in labels:
            if a <= b:
                lcas[(a, b)] = lca_id(leaves[a], leaves[b])
    return lcas, depth


def brute_common_triplets(s1: str, s2: str) -> int:
    r1, leaves1 = parse_newick_brute(s1)
    r2, leaves2 = parse_newick_brute(s2)
    labels = sorted(leaves1.keys())
    assert set(labels) == set(leaves2.keys())
    n = len(labels)
    lcas1, d1 = lca_matrix(r1, leaves1, labels)
    lcas2, d2 = lca_matrix(r2, leaves2, labels)

    def top(lcas, dm, a, b, c):
        x = lcas[(min(a, b), max(a, b))]
        y = lcas[(min(a, c), max(a, c))]
        z = lcas[(min(b, c), max(b, c))]
        dx, dy, dz = dm[x], dm[y], dm[z]
        # In a rooted binary tree, two LCAs coincide at the LCA of all three
        # and one is strictly deeper. Use (depth, pair) with tie-break to avoid
        # ambiguity, and verify the strict maximum is unique for binary trees.
        m = max(dx, dy, dz)
        if dx == m and dy != m and dz != m:
            return (0, 1)  # a,b together
        if dy == m and dx != m and dz != m:
            return (0, 2)  # a,c together
        if dz == m and dx != m and dy != m:
            return (1, 2)  # b,c together
        raise AssertionError(("unresolved or non-binary LCA pattern", dx, dy, dz))

    cnt = 0
    for i in range(n):
        a = labels[i]
        for j in range(i + 1, n):
            b = labels[j]
            for k in range(j + 1, n):
                c = labels[k]
                if top(lcas1, d1, a, b, c) == top(lcas2, d2, a, b, c):
                    cnt += 1
    return cnt


# ---------------------------------------------------------------------------
# Random legal tree generators (Newick strings with identical leaf label sets)
# ---------------------------------------------------------------------------

def build_flat_tree(n, shape, rng):
    """Return (lc, rc, leaf_slot) flat arrays; leaf nodes have lc[u] == -1 and slot in 0..n-1."""
    cap = max(4, 2 * n)
    lc = [-1] * cap
    rc = [-1] * cap
    slot = [-1] * cap
    used = 1
    slot[0] = 0

    if shape == "balanced":
        stack = [(0, 0, n)]
        while stack:
            u, lo, hi = stack.pop()
            if hi - lo == 1:
                slot[u] = lo
            else:
                mid = (lo + hi) // 2
                a, b = used, used + 1
                used += 2
                lc[u], rc[u] = a, b
                stack.append((a, lo, mid))
                stack.append((b, mid, hi))
        return lc, rc, slot

    leaves = [0]
    next_slot = 1
    for _ in range(1, n):
        if shape == "comb_right":
            idx = len(leaves) - 1
        elif shape == "comb_left":
            idx = 0
        elif shape == "heavy_comb":
            idx = 0 if rng.random() < 0.7 else rng.randrange(len(leaves))
        else:
            idx = rng.randrange(len(leaves))
        u = leaves[idx]
        a, b = used, used + 1
        used += 2
        lc[u], rc[u] = a, b
        s_old = slot[u]
        slot[a] = s_old
        slot[b] = next_slot
        next_slot += 1
        leaves[idx] = a
        leaves.append(b)
    return lc, rc, slot


def serialize_newick(flat, labels, rng, fancy=True):
    lc, rc, slot = flat
    leaf_txt = {}
    close_txt = {}
    order = []
    st = [0]
    while st:
        u = st.pop()
        order.append(u)
        if lc[u] != -1:
            st.append(lc[u])
            st.append(rc[u])
    for u in order:
        if lc[u] == -1:
            s = labels[slot[u]]
            if fancy and rng.random() < 0.35:
                s += f":{rng.randint(1, 99) / 10:.1f}"
            leaf_txt[u] = s
    cnt = 0
    for u in order:
        if lc[u] != -1:
            cnt += 1
            extra = ""
            if fancy and rng.random() < 0.25:
                extra += f"int{cnt}"
            if fancy and rng.random() < 0.4:
                extra += f":{rng.randint(1, 50) / 7:.3f}"
            close_txt[u] = ")" + extra

    out = []
    stack = [(0, 0)]
    while stack:
        u, phase = stack.pop()
        if isinstance(u, str):
            out.append(u)
            continue
        if lc[u] == -1:
            out.append(leaf_txt[u])
        elif phase == 0:
            out.append("(")
            stack.append((u, 2))
            stack.append((lc[u], 0))
        elif phase == 2:
            stack.append((u, 3))
            stack.append((rc[u], 0))
            stack.append((",", -1))
        else:
            out.append(close_txt[u])
    return "".join(out) + (" ;\n" if fancy and rng.random() < 0.2 else ";\n")


def gen_pair(n, rng, shape1=None, shape2=None, fancy=True):
    shapes = ["random", "balanced", "comb_right", "comb_left", "heavy_comb"]
    shape1 = shape1 or rng.choice(shapes)
    shape2 = shape2 or rng.choice(shapes)
    t1 = build_flat_tree(n, shape1, rng)
    t2 = build_flat_tree(n, shape2, rng)
    perm = list(range(n))
    rng.shuffle(perm)
    labs1 = [f"leaf{1000 + i}" for i in range(n)]
    labs2 = [labs1[perm[i]] for i in range(n)]
    s1 = serialize_newick(t1, labs1, rng, fancy=fancy)
    s2 = serialize_newick(t2, labs2, rng, fancy=fancy)
    return s1 + s2, s1, s2


def run_exe(cmd, inp: bytes):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, input=inp, capture_output=True, timeout=120)
    dt = time.perf_counter() - t0
    if p.returncode != 0:
        raise RuntimeError(f"command {cmd} failed rc={p.returncode}\nstderr:\n{p.stderr.decode(errors='replace')[:2000]}")
    out = p.stdout.decode().strip().splitlines()
    if not out:
        raise RuntimeError(f"empty stdout from {cmd}; stderr={p.stderr.decode(errors='replace')[:500]}")
    return int(out[-1].strip()), p.stderr.decode(errors="replace"), dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--large", action="store_true", help="also run n=131072 and n=262144 cross-checks")
    ap.add_argument("--skip-hash", action="store_true", help="skip strict source SHA-256 assertion")
    args = ap.parse_args()

    print("== 1. Source SHA-256 ==")
    for name, expected in EXPECTED_SHA256.items():
        h = sha256_file(ROOT / "src" / name)
        status = "OK" if h == expected else "MISMATCH"
        print(f"  {name}: {h} [{status}]")
        if not args.skip_hash:
            assert h == expected, f"unexpected SHA-256 for {name}: {h}"

    with tempfile.TemporaryDirectory(prefix="triplet_test_") as tmp:
        lct_exe = str(Path(tmp) / "final_triplet.exe")
        tt_exe = str(Path(tmp) / "triplet_toptree.exe")
        print("== Compiling C++ sources (g++ -O2 -std=gnu++17) ==")
        subprocess.run(["g++", "-O2", "-std=gnu++17", str(ROOT / "src" / "final_triplet.cpp"), "-o", lct_exe], check=True)
        # triplet_toptree.cpp calls assert() but does not include <cassert>; force-include it
        # via compiler flag so the source file itself stays byte-identical.
        subprocess.run(["g++", "-O2", "-std=gnu++17", "-include", "cassert",
                        str(ROOT / "src" / "triplet_toptree.cpp"), "-o", tt_exe], check=True)
        py_path = str(ROOT / "src" / "triplet_agg.py")

        rng = random.Random(20261228)

        print("== 2. Exact O(n^3) brute force (500 pairs, n=3..40) ==")
        t0 = time.perf_counter()
        for i in range(500):
            n = rng.randint(3, 40)
            inp, s1, s2 = gen_pair(n, rng, fancy=True)
            expected = brute_common_triplets(s1, s2)
            got, _, _ = run_exe([lct_exe, "--quiet"], inp.encode())
            assert got == expected, (i, n, got, expected, inp)
        dt = time.perf_counter() - t0
        print(f"  500/500 matched exhaustive triplet-topology brute force ({dt:.2f}s).")

        print("== 3. Three-way cross-check (120 pairs, n=50..600 + 10 structured) ==")
        t0 = time.perf_counter()
        cases = []
        for i in range(120):
            n = rng.randint(50, 600)
            cases.append(gen_pair(n, rng, fancy=True)[0].encode())
        for shape1, shape2 in [("comb_left", "comb_right"), ("comb_right", "comb_left"),
                              ("comb_left", "comb_left"), ("balanced", "comb_left"),
                              ("comb_right", "balanced")]:
            for n in (300, 600):
                cases.append(gen_pair(n, rng, shape1=shape1, shape2=shape2, fancy=False)[0].encode())
        max_n_run = max(len(c) for c in cases)
        for i, inp in enumerate(cases):
            a, _, _ = run_exe([lct_exe, "--quiet"], inp)
            b, _, _ = run_exe([tt_exe], inp)
            c, _, _ = run_exe([sys.executable, py_path], inp)
            assert a == b == c, (i, a, b, c)
        dt = time.perf_counter() - t0
        print(f"  {len(cases)}/{len(cases)} matched across LCT C++, LCT Python, and static Top Tree C++ ({dt:.2f}s).")

        print("== 4. Built-in invariant flags (--ref, --check, --check2) ==")
        t0 = time.perf_counter()
        for i in range(40):
            n = rng.randint(3, 60)
            inp = gen_pair(n, rng, fancy=True)[0].encode()
            a, se, _ = run_exe([lct_exe, "--ref", "--quiet"], inp)
            assert "MISMATCH" not in se and "decorDiff=0" in se, se
        for i in range(30):
            n = rng.randint(100, 500)
            inp = gen_pair(n, rng, fancy=True)[0].encode()
            a, se, _ = run_exe([lct_exe, "--check", "--check2", "--quiet"], inp)
            assert "CHECK2: aggregate invariant failures 0" in se, se
            assert "failures 0" in se, se
            b, _, _ = run_exe([lct_exe, "--quiet"], inp)
            assert a == b
        dt = time.perf_counter() - t0
        print(f"  --ref 40/40 passed; --check/--check2 30/30 passed with 0 failures ({dt:.2f}s).")

        if args.large:
            print("== 5. Large-scale exact cross-check (--large) ==")
            for n, sh1, sh2 in [
                (131072, "comb_right", "balanced"),
                (131072, "random", "random"),
                (262144, "random", "balanced"),
                (262144, "balanced", "balanced"),
            ]:
                inp, _, _ = gen_pair(n, rng, shape1=sh1, shape2=sh2, fancy=False)
                b = inp.encode()
                a_lct, se_lct, t_lct = run_exe([lct_exe], b)
                a_tt, _, t_tt = run_exe([tt_exe], b)
                assert a_lct == a_tt, (n, sh1, sh2, a_lct, a_tt)
                print(f"  n={n:6d} {sh1:11s}/{sh2:9s}: answer={a_lct}  LCT={t_lct:.3f}s  TopTree={t_tt:.3f}s  MATCH")


if __name__ == "__main__":
    main()
