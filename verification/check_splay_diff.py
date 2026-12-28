#!/usr/bin/env python3
"""Differential test of the Lean splay model against an independent pointer-based splay.

Usage:
    python check_splay_diff.py [path/to/splay_cases.txt]

If no path is given, looks for `splay_cases.txt` next to this script and then in the
current working directory. The case file is produced by running `VerifyAxioms.lean`
inside the Lean project, which evaluates Lean's own pure-functional `splaySeq` on
500 random initial BSTs (12 distinct keys drawn from 0..39, random insertion order)
and 3 access words of lengths determined by each tree size, recording per-access
rotation counts and final trees in S-expression form.
"""

from pathlib import Path
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class Node:
    __slots__ = ("val", "l", "r", "p")

    def __init__(self, val, l=None, r=None, p=None):
        self.val, self.l, self.r, self.p = val, l, r, p


def parse_sexp(s, i=0):
    while s[i] == " ":
        i += 1
    if s.startswith("nil", i):
        return None, i + 3
    assert s[i] == "(", (i, s[i:i + 30])
    i += 1
    j = i
    while s[j] != " ":
        j += 1
    val = int(s[i:j])
    l, i = parse_sexp(s, j + 1)
    r, i = parse_sexp(s, i + 1)
    assert s[i] == ")"
    t = Node(val, l, r)
    if l:
        l.p = t
    if r:
        r.p = t
    return t, i + 1


def to_sexp(t):
    if t is None:
        return "nil"
    return f"({t.val} {to_sexp(t.l)} {to_sexp(t.r)})"


def find_node(t, x):
    while t is not None and t.val != x:
        t = t.l if x < t.val else t.r
    return t


class SplaySim:
    """Classic mutable-pointer bottom-up splay with parent pointers."""

    def __init__(self, root):
        self.root = root

    def rot_right(self, y):
        x = y.l
        assert x is not None
        y.l = x.r
        if x.r:
            x.r.p = y
        x.p = y.p
        if y.p is None:
            self.root = x
        elif y is y.p.l:
            y.p.l = x
        else:
            y.p.r = x
        x.r = y
        y.p = x
        return x

    def rot_left(self, x):
        y = x.r
        assert y is not None
        x.r = y.l
        if y.l:
            y.l.p = x
        y.p = x.p
        if x.p is None:
            self.root = y
        elif x is x.p.r:
            x.p.r = y
        else:
            x.p.l = y
        y.l = x
        x.p = y
        return y

    def splay(self, node):
        rot = 0
        while node.p is not None:
            p = node.p
            g = p.p
            if g is None:
                if node is p.l:
                    self.rot_right(p)
                else:
                    self.rot_left(p)
                rot += 1
            else:
                if node is p.l and p is g.l:
                    self.rot_right(g)
                    self.rot_right(p)
                elif node is p.r and p is g.r:
                    self.rot_left(g)
                    self.rot_left(p)
                elif node is p.r and p is g.l:
                    self.rot_left(p)
                    self.rot_right(g)
                else:
                    self.rot_right(p)
                    self.rot_left(g)
                rot += 2
        assert self.root is node
        return rot


def main():
    here = Path(__file__).resolve().parent
    candidates = []
    if len(sys.argv) > 1:
        candidates.append(Path(sys.argv[1]))
    else:
        candidates.extend([here / "splay_cases.txt", Path.cwd() / "splay_cases.txt"])
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        raise SystemExit(f"splay_cases.txt not found in {candidates}; run VerifyAxioms.lean first")

    lines = path.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) % 3 == 0, len(lines)

    groups = len(lines) // 3
    total_splays = 0
    total_rots_py = 0
    mismatches = 0

    for g in range(groups):
        tree_s, xs_s, out_s = lines[3 * g], lines[3 * g + 1], lines[3 * g + 2]
        xs = [int(x) for x in xs_s.split()]
        parts = out_s.split(",")
        rots_lean = [int(x) for x in parts[:-1]]
        final_lean = parts[-1]

        t, _ = parse_sexp(tree_s)
        sim = SplaySim(t)
        rots_py = []
        for x in xs:
            nd = find_node(sim.root, x)
            assert nd is not None and nd.val == x
            rots_py.append(sim.splay(nd))
            total_splays += 1
        total_rots_py += sum(rots_py)
        final_py = to_sexp(sim.root)
        if rots_py != rots_lean or final_py != final_lean:
            mismatches += 1
            if mismatches <= 3:
                print("MISMATCH at group", g, rots_py, rots_lean, final_py, final_lean)

    print(f"groups={groups}, total_splays={total_splays}, total_rotations={total_rots_py}, mismatches={mismatches}")
    assert mismatches == 0
    print("DIFFERENTIAL TEST PASSED: Lean splay matches independent pointer-based Splay exactly.")


if __name__ == "__main__":
    main()
