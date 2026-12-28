#!/usr/bin/env python3
"""Executable checks for the pointer identities and finite combinatorial lemmas
used in the pattern-avoiding simulation of Section 6-8 of the paper
(ASTRA Sections 97.1, 107.3, 107.4, 107.5).

These are sanity / correctness checks of finite identities, NOT asymptotic proofs.
The asymptotic argument is in the paper (proofs included there).

Uses only the Python standard library. Typical runtime: < 20 seconds.
"""

from itertools import combinations, permutations
import random
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------------------
# Mutable pointer BST with standard bottom-up splay (Sleator-Tarjan zig-zig/zig-zag/zig)
# ---------------------------------------------------------------------------

class Node:
    __slots__ = ("val", "l", "r", "p")

    def __init__(self, val, l=None, r=None):
        self.val, self.l, self.r, self.p = val, l, r, None
        if l is not None:
            l.p = self
        if r is not None:
            r.p = self


class SplaySim:
    def __init__(self, root):
        self.root = root

    def rot_right(self, y):
        x = y.l
        assert x is not None
        y.l = x.r
        if x.r is not None:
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
        if y.l is not None:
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

    def splay_node(self, nd):
        rots = 0
        while nd.p is not None:
            p = nd.p
            g = p.p
            if g is None:
                if nd is p.l:
                    self.rot_right(p)
                else:
                    self.rot_left(p)
                rots += 1
            else:
                if nd is p.l and p is g.l:
                    self.rot_right(g)
                    self.rot_right(p)
                elif nd is p.r and p is g.r:
                    self.rot_left(g)
                    self.rot_left(p)
                elif nd is p.r and p is g.l:
                    self.rot_left(p)
                    self.rot_right(g)
                else:
                    self.rot_right(p)
                    self.rot_left(g)
                rots += 2
        assert self.root is nd
        return rots

    def splay_key(self, k):
        cur = self.root
        while cur is not None and cur.val != k:
            cur = cur.l if k < cur.val else cur.r
        assert cur is not None, f"key {k} not in tree"
        return self.splay_node(cur)


def tup(t):
    if t is None:
        return None
    return (t.val, tup(t.l), tup(t.r))


def build(t):
    if t is None:
        return None
    return Node(t[0], build(t[1]), build(t[2]))


def all_bsts(keys):
    if not keys:
        return [None]
    out = []
    for i, k in enumerate(keys):
        for l in all_bsts(keys[:i]):
            for r in all_bsts(keys[i + 1:]):
                out.append((k, l, r))
    return out


def rand_bst_on_keys(keys, rng):
    keys = list(keys)
    rng.shuffle(keys)
    nroot = None
    for k in keys:
        n = Node(k)
        if nroot is None:
            nroot = n
            continue
        c = nroot
        while True:
            if k < c.val:
                if c.l is None:
                    c.l = n
                    n.p = c
                    break
                c = c.l
            else:
                if c.r is None:
                    c.r = n
                    n.p = c
                    break
                c = c.r
    return tup(nroot)


def preorder(t):
    return [] if t is None else [t.val] + preorder(t.l) + preorder(t.r)


def inorder_vals(t):
    return [] if t is None else inorder_vals(t.l) + [t.val] + inorder_vals(t.r)


def check_bst_and_parent_pointers(root):
    keys = inorder_vals(root)
    assert keys == sorted(set(keys)), "BST key order violated"

    def rec(u, p):
        if u is None:
            return
        assert u.p is p, "parent pointer mismatch"
        rec(u.l, u)
        rec(u.r, u)
    rec(root, None)


def longest_strictly_increasing_subseq_length(seq):
    # patience sorting O(n log n)
    import bisect
    piles = []
    for x in seq:
        i = bisect.bisect_left(piles, x)
        if i == len(piles):
            piles.append(x)
        else:
            piles[i] = x
    return len(piles)


# ---------------------------------------------------------------------------
# 1. Eq. (167): splays at x, b, c on c(b(T,B),C) give c(b(splay(T,x),B),C)
# ---------------------------------------------------------------------------

def check_167(rng):
    t0 = time.perf_counter()
    cases = 0
    max_extra_rots = 0
    for T in all_bsts([2, 3, 4, 5]):
        for B in (None, (12, None, (15, None, None))):
            for C in (None, (25, (22, None, None), None)):
                init = (20, (10, T, B), C)
                for x in (2, 3, 4, 5):
                    sim = SplaySim(build(init))
                    r = sum(sim.splay_key(k) for k in (x, 10, 20))
                    lsim = SplaySim(build(T))
                    rloc = lsim.splay_key(x)
                    expected = (20, (10, tup(lsim.root), B), C)
                    assert tup(sim.root) == expected, ("(167) failed", init, x)
                    check_bst_and_parent_pointers(sim.root)
                    max_extra_rots = max(max_extra_rots, r - rloc)
                    cases += 1

    # random larger T with nontrivial B and C
    for _ in range(2000):
        nt = rng.randint(1, 30)
        Tkeys = rng.sample(range(100, 500), nt)
        T = rand_bst_on_keys(Tkeys, rng)
        bval = 600
        cval = 1000
        B = rand_bst_on_keys(rng.sample(range(650, 750), rng.randint(0, 8)), rng) if rng.random() < 0.8 else None
        C = rand_bst_on_keys(rng.sample(range(1050, 1150), rng.randint(0, 8)), rng) if rng.random() < 0.8 else None
        init = (cval, (bval, T, B), C)
        x = rng.choice(Tkeys)
        sim = SplaySim(build(init))
        r = sum(sim.splay_key(k) for k in (x, bval, cval))
        lsim = SplaySim(build(T))
        rloc = lsim.splay_key(x)
        expected = (cval, (bval, tup(lsim.root), B), C)
        assert tup(sim.root) == expected
        check_bst_and_parent_pointers(sim.root)
        max_extra_rots = max(max_extra_rots, r - rloc)
        cases += 1

    # Counterexample showing that skipping b fails (ASTRA Sec. 97.1/97.2):
    # on the 4-point left chain with preorder 4321 (c=4, b=3, r=2, x=1 as ranks),
    # initial preorder 4321 -> after x: 1423 -> after x,c (skipping b): 4123 != desired 4312.
    c4, b3, r2, x1 = 40, 30, 20, 10
    init4 = (c4, (b3, (r2, (x1, None, None), None), None), None)
    sim4 = SplaySim(build(init4))
    p_after_x = []
    sim4.splay_key(x1)
    # rank map 40->4, 30->3, 20->2, 10->1
    rmap = {40: 4, 30: 3, 20: 2, 10: 1}
    p1 = tuple(rmap[k] for k in preorder(sim4.root))
    assert p1 == (1, 4, 2, 3), p1
    sim4.splay_key(c4)  # skip b
    p2 = tuple(rmap[k] for k in preorder(sim4.root))
    assert p2 != (4, 3, 1, 2), ("skip-b unexpectedly matched", p2)
    # full x,b,c gives exact local splay
    sim_full = SplaySim(build(init4))
    for k in (x1, b3, c4):
        sim_full.splay_key(k)
    assert tup(sim_full.root.l.l) == (x1, None, (r2, None, None))  # local splay(b.left, x1)

    dt = time.perf_counter() - t0
    print(f"[1] Eq. (167) exact pointer identity: {cases}/{cases} passed; "
          f"max extra rotations from restoring b,c in sample = {max_extra_rots}; "
          f"odd-depth skip-b counterexample confirmed ({dt:.2f}s).")


# ---------------------------------------------------------------------------
# 2. Prune identity: single splay of b on c(b(v(T,R),B),C) gives b(v(T,R),c(B,C))
# ---------------------------------------------------------------------------

def check_prune(rng):
    t0 = time.perf_counter()
    cases = 0
    for T in [None, (1, None, None), (3, (1, None, None), (4, None, None))]:
        for R in [None, (6, None, (8, None, None)), (7, (6, None, None), None)]:
            for B in [None, (12, (11, None, None), (15, None, None))]:
                for C in [None, (25, (22, None, None), None)]:
                    init = (20, (10, (5, T, R), B), C)
                    sim = SplaySim(build(init))
                    sim.splay_key(10)
                    expected = (10, (5, T, R), (20, B, C))
                    assert tup(sim.root) == expected, ("prune failed", init, tup(sim.root))
                    check_bst_and_parent_pointers(sim.root)
                    cases += 1

    for _ in range(2000):
        v = 500
        b = 800
        c = 1200
        T = rand_bst_on_keys(rng.sample(range(100, 400), rng.randint(0, 15)), rng)
        R = rand_bst_on_keys(rng.sample(range(510, 700), rng.randint(0, 15)), rng)
        B = rand_bst_on_keys(rng.sample(range(850, 1000), rng.randint(0, 8)), rng)
        C = rand_bst_on_keys(rng.sample(range(1300, 1500), rng.randint(0, 8)), rng)
        init = (c, (b, (v, T, R), B), C)
        sim = SplaySim(build(init))
        sim.splay_key(b)
        expected = (b, (v, T, R), (c, B, C))
        assert tup(sim.root) == expected
        # new sentinels (b_new, c_new) = (v, b_old): c_new at root, b_new = c_new.left, working tree = b_new.left = T
        assert sim.root.val == b and sim.root.l.val == v
        assert tup(sim.root.l.l) == T
        assert v < b < c
        check_bst_and_parent_pointers(sim.root)
        cases += 1
    dt = time.perf_counter() - t0
    print(f"[2] Prune identity and sentinel update (b,c)<-(v,b): {cases}/{cases} passed ({dt:.2f}s).")


# ---------------------------------------------------------------------------
# 3. Two depth-1 repair access sequences (Sec. 97.1 tables) with arbitrary
#    unlisted subtrees in every inorder gap
# ---------------------------------------------------------------------------

def place_in_gaps(five_key_preorder_tree_keys, rng):
    """Build a random BST on 5 named keys {1,2,3,4,5} with a fixed PREORDER of those 5 keys,
    plus random disjoint unlisted key subtrees inserted into the 6 inorder gaps between them."""
    pre = five_key_preorder_tree_keys  # list of 5 ints, e.g. [5,4,3,2,1] or [5,4,1,2,3]
    assert sorted(pre) == [1, 2, 3, 4, 5]
    # shape of 5 keys determined uniquely by preorder via BST insert
    root = Node(pre[0])
    for k in pre[1:]:
        cur = root
        while True:
            if k < cur.val:
                if cur.l is None:
                    cur.l = Node(k); cur.l.p = cur
                    break
                cur = cur.l
            else:
                if cur.r is None:
                    cur.r = Node(k); cur.r.p = cur
                    break
                cur = cur.r

    # choose disjoint random integer keys outside {1..5}, scaled by 1000 so gap intervals are wide
    # map named key k to value 100*k; unlisted keys drawn strictly inside each gap interval
    scale_map = {}

    def relabel(u):
        if u is None:
            return
        u.val = 100 * u.val
        relabel(u.l)
        relabel(u.r)
    relabel(root)

    # compute inorder gaps: (-inf, 100), (100, 200), ..., (500, +inf)
    for g in range(6):
        lo = 100 * g
        hi = 100 * (g + 1)
        cnt = rng.choice([0, 1, 2, 4])
        if cnt == 0:
            continue
        cand = list(range(lo + 1, hi))
        chosen = rng.sample(cand, min(cnt, len(cand)))
        chosen.sort()
        # build random BST on chosen keys as a rigid subtree, then attach at the None slot of gap g
        sub = rand_bst_on_keys(chosen, rng)
        sub_node = build(sub)
        # find empty slot corresponding to gap g on current tree
        # gap g lies between named value 100*g and 100*(g+1): standard BST insert position of midpoint key lo+1
        probe = lo + 1
        # walk using gap boundaries: find node where a key in (lo,hi) would attach as None leaf
        cur = root
        while True:
            if probe < cur.val:
                if cur.l is None:
                    cur.l = sub_node
                    break
                cur = cur.l
            else:
                if cur.r is None:
                    cur.r = sub_node
                    break
                cur = cur.r
        sub_node.p = cur
    return root


def check_repair_tables(rng):
    t0 = time.perf_counter()
    trials = 0
    for pre0, visits, expected_pres in [
        ([5, 4, 3, 2, 1], [1, 3, 5], [(1, 4, 2, 3, 5), (3, 1, 2, 4, 5), (5, 4, 3, 1, 2)]),
        ([5, 4, 1, 2, 3], [3, 1, 4, 5], [(3, 2, 1, 4, 5), (1, 2, 3, 4, 5), (4, 1, 3, 2, 5), (5, 4, 1, 3, 2)]),
    ]:
        # bare 5-key exact preorder strings check (notes strings 14235 etc. are preorders on labels 1..5)
        for _ in range(500):
            root = place_in_gaps(pre0, rng)
            initial_keys = sorted(inorder_vals(root))
            sim = SplaySim(root)
            for k_named, exp_pre in zip(visits, expected_pres):
                sim.splay_key(100 * k_named)
                # relative order of the 5 named keys by their rank positions in preorder
                named_vals = {100 * j: j for j in range(1, 6)}
                sub_pre = [named_vals[v] for v in preorder(sim.root) if v in named_vals]
                exp_str_pre = list(exp_pre)
                assert sub_pre == exp_str_pre, (pre0, visits, sub_pre, exp_str_pre)
                assert sorted(inorder_vals(sim.root)) == initial_keys
                check_bst_and_parent_pointers(sim.root)
            trials += 1
    dt = time.perf_counter() - t0
    print(f"[3] Two depth-1 repair sequences with arbitrary gap subtrees: {trials}/{trials} trials passed ({dt:.2f}s).")


# ---------------------------------------------------------------------------
# 4. Lemma 107.3 exhaustive 6! stack-frame check
# ---------------------------------------------------------------------------

def avoids_len3(word, pattern):
    for triple in combinations(word, 3):
        rank = tuple(sorted(triple).index(x) + 1 for x in triple)
        if rank == pattern:
            return False
    return True


def check_stack_lemma():
    t0 = time.perf_counter()
    P = list(permutations(range(1, 7)))
    push = [a for a in P if avoids_len3(a, (2, 1, 3))]
    read = [b for b in P if avoids_len3(b, (3, 1, 2))]
    possible = {tuple(a[i - 1] for i in b) for a in push for b in read}
    missing = set(P) - possible
    assert len(push) == 132 and len(read) == 132
    assert len(possible) == 719 and missing == {(3, 1, 2, 6, 4, 5)}
    dt = time.perf_counter() - t0
    print(f"[4] 6! stack-frame enumeration: |push Av(213)|={len(push)}, |rel read Av(312)|={len(read)}, "
          f"|composite reads|={len(possible)}, unique missing={sorted(missing)} ({dt:.2f}s).")


# ---------------------------------------------------------------------------
# 5. Interleaving substitution lemma (Sec. 107.5):
#    Av(alpha) interleaved with Av(beta) avoids alpha[beta]
# ---------------------------------------------------------------------------

def rank_perm(word):
    # distinct keys only
    s = sorted(word)
    return tuple(s.index(x) + 1 for x in word)


def contains_pattern(word, pat):
    m = len(pat)
    if len(word) < m:
        return False
    # precompute positions for pruning recursion (DFS with pruning)
    idxs = [i for i, x in enumerate(word)]
    # simple backtracking over pattern positions, pruning by current partial order consistency
    def bt(pi, start, chosen):
        if pi == m:
            return True
        # candidate values allowed by already chosen positions
        for i in range(start, len(word) - (m - pi) + 1):
            ok = True
            for j in range(pi):
                # relation in pat between j and pi
                a, b = pat[j], pat[pi]
                val_a, val_b = word[chosen[j]], word[i]
                if a < b and not (val_a < val_b):
                    ok = False; break
                if a > b and not (val_a > val_b):
                    ok = False; break
            if ok:
                chosen.append(i)
                if bt(pi + 1, i + 1, chosen):
                    return True
                chosen.pop()
        return False
    return bt(0, 0, [])


def substitution(alpha, beta):
    m = len(beta)
    out = []
    for pos in alpha:
        base = (pos - 1) * m  # alpha is a permutation with values in 1..len(alpha)
        out.extend(base + b for b in beta)
    return tuple(out)


def interleavings(w1, w2):
    # yields all order-preserving interleavings as tuples of (source, val)
    n1, n2 = len(w1), len(w2)

    def rec(i, j, acc):
        if i == n1 and j == n2:
            yield tuple(acc)
            return
        if i < n1:
            acc.append(w1[i])
            yield from rec(i + 1, j, acc)
            acc.pop()
        if j < n2:
            acc.append(w2[j])
            yield from rec(i, j + 1, acc)
            acc.pop()
    yield from rec(0, 0, [])


def check_interleaving_lemma(rng):
    t0 = time.perf_counter()
    alpha = (2, 1, 3)
    beta = (3, 1, 2)
    pat = substitution(alpha, beta)
    assert len(pat) == 9

    # Exhaustive over ALL permutations of length 4 avoiding alpha and length 5 avoiding beta,
    # and ALL of their interleavings (word lengths 9; containment of length-9 pattern <=> rank_perm == pat)
    def perms_avoiding(n, p):
        return [perm for perm in permutations(range(1, n + 1)) if not contains_pattern(list(perm), p)]

    A = perms_avoiding(4, alpha)
    B = perms_avoiding(5, beta)
    cnt_inter = 0
    for a in A:
        for b in B:
            for w in interleavings(a, b):
                assert not contains_pattern(list(w), pat), (a, b, w)
                cnt_inter += 1

    # Also with repeated keys: random words over {1,2,3} avoiding alpha / beta, random interleavings
    def rand_word_avoiding(length, alphabet, p):
        while True:
            w = [rng.choice(alphabet) for _ in range(length)]
            if not contains_pattern(w, p):
                return w

    cnt_rep = 0
    for _ in range(300):
        w1 = rand_word_avoiding(rng.randint(4, 7), [1, 2, 3], alpha)
        w2 = rand_word_avoiding(rng.randint(4, 7), [1, 2, 3, 4], beta)
        inters = list(interleavings(w1, w2))
        # sample up to 25 interleavings per pair to keep runtime bounded
        rng.shuffle(inters)
        for w in inters[:25]:
            assert not contains_pattern(w, pat), (alpha, beta, w1, w2, w)
            cnt_rep += 1

    # Deterministic positive control: a word with relative order pat itself must contain pat,
    # and specific interleavings that place alpha[beta] positions in pattern order are detected.
    control = list(pat)
    assert contains_pattern(control, pat) and rank_perm(control) == pat
    dt = time.perf_counter() - t0
    print(f"[5] Substitution lemma: {cnt_inter} exhaustive permutation interleavings (all Av(213) len4 x all Av(312) len5) "
          f"and {cnt_rep} repeated-key sampled interleavings all avoid alpha[beta] (|alpha[beta]|=9); "
          f"positive control detected=True ({dt:.2f}s).")


# ---------------------------------------------------------------------------
# 6. G avoidance of 1234 via three non-increasing streams (Sec. 107.4)
# ---------------------------------------------------------------------------

def check_g_lis(rng):
    t0 = time.perf_counter()
    trials = 5000
    for _ in range(trials):
        b, c = rng.randint(50, 200), rng.randint(250, 400)
        if b >= c:
            b, c = c, b
        prev_v = None
        s_b, s_c, s_v, G = [], [], [], []
        for _step in range(rng.randint(10, 150)):
            op = rng.choice(["b", "c", "v_prune", "b_only", "c_only"])
            if op in ("b", "c"):
                # access inner or outer sentinel then restore via (b, c) splays: values unchanged
                if op == "b":
                    s_b.append(b); G.append(b)
                    # b,c accesses in table: b then c
                    s_c.append(c); G.append(c)
                else:
                    # row with c at end after some p: e.g. repair row p,x,c accesses c only (b untouched)
                    s_c.append(c); G.append(c)
            elif op == "v_prune":
                # v = current working root < b; access [v, b, c] then prune via b: v is in s_v, b,c in s_b,s_c
                v = b - rng.randint(1, max(1, b // 2))
                if v <= 0:
                    continue
                if prev_v is not None and v >= prev_v:
                    continue
                # Note: in general prunings not of this specific sweep type need not keep s_v decreasing unless
                # all v's in G come from the sweep loop; we test the model where they do (as in Sec. 107.4).
                prev_v = v
                s_v.append(v); G.append(v)
                s_b.append(b); G.append(b)
                s_c.append(c); G.append(c)
                s_b.append(b); G.append(b)  # subsequent prune b access
                # prune renames (b, c) <- (v, b)
                old_b = b
                b, c = v, old_b
            else:
                # standalone prune of current working root w < b via single access b: s_b gets b then rename (b,c)<-(w,b)
                w = b - rng.randint(1, max(1, b // 2))
                if w <= 0:
                    continue
                s_b.append(b); G.append(b)
                old_b = b
                b, c = w, old_b

        assert all(s_b[i] >= s_b[i + 1] for i in range(len(s_b) - 1))
        assert all(s_c[i] >= s_c[i + 1] for i in range(len(s_c) - 1))
        assert all(s_v[i] >= s_v[i + 1] for i in range(len(s_v) - 1))
        assert longest_strictly_increasing_subseq_length(G) <= 3
    dt = time.perf_counter() - t0
    print(f"[6] G three non-increasing stream model: {trials}/{trials} random histories have LIS(G) <= 3 and "
          f"all three stream monotonicity invariants ({dt:.2f}s).")


def main():
    rng = random.Random(20261228)
    check_167(rng)
    check_prune(rng)
    check_repair_tables(rng)
    check_stack_lemma()
    check_interleaving_lemma(rng)
    check_g_lis(rng)
    print("ALL PROOF-PRIMITIVE CHECKS PASSED (0 failures).")


if __name__ == "__main__":
    main()
