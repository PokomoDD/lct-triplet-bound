# -*- coding: utf-8 -*-
# Common rooted triplet count (public three-leaf tree, high order).
#
# Single-file, standard-library-only port of newmethod/v3/final_triplet.cpp
# (heavy/light decomposition of T1 + induced virtual tree on T2 + link-cut tree
#  with a 6-dimensional quadratic-form aggregate).
#
#   python triplet_agg.py < input.txt      # two Newick lines -> one integer
#
# Algorithm (per T1 internal node u, H = heavy side, B = light side):
#   answer = sum_u sum_{internal T2 node w} C2(h1)b2 + C2(h2)b1 + C2(b2)h1 + C2(b1)h2
# where hi/bi = #H / #B leaves below the i-th T2 child of w.  The structure is
# the virtual tree of S_u = leaves(H u B) over T2 (leaves + branch points only),
# carried in a link-cut tree whose splay aggregates a 2-variable quadratic form
# (m0..m5) so that one pull() evaluates the whole path's contribution lazily.
#
# Implementation notes / differences from the C++ (same answer everywhere):
#   * dead code removed: `settlePath` is never called by insertOne in the final
#     C++ (its `settled` counter always ends at 0 -- the whole event answer is
#     read from the top aux root's aggregate), so it and its bdf/k/t arguments,
#     the `--nostop/--oldproj/--ppstop/--ref/--check/--trace` switches and all
#     g_* diagnostics are gone; `rotate` no longer exists because its body is
#     inlined into `splay`;
#   * `elen` (compressed-edge length) never participates in the answer; the
#     assignments are kept so the port still tracks the invariant the C++'s
#     --check asserts (a reviewer can diff them against the C++ one by one);
#   * the C++ flags `Nd.lf` / `Nd.nf` are folded into three precomputed 0/1
#     arrays (`own`, `ownN`, `ownO` = own && !ownN) so that pull() does no
#     flag tests and no subtraction;
#   * every node field is a flat list indexed by T2 node id (no objects, no
#     dicts, no tuples); all traversals are iterative (no recursion at all);
#   * pull() is inlined into splay() (twice per rotation) and into access();
#     the "one pull per fresh leaf" is replaced by its closed form
#     (c=1, lm=x, m=0, V=sum=0, bc=1);
#   * the two trees are parsed in ONE pass over the raw bytes with a label
#     scan that stops at the Newick metacharacters (no split/regex/allocs);
#   * LCA is an O(1) sparse table over depth<<bits|node keys, built with
#     C-level min/list-comprehension passes.

import sys


# ---------------------------------------------------------------------------
# 0. Newick parsing (children-before-parents ids, same conventions as the C++)
# ---------------------------------------------------------------------------
def parse_tree(data, pos):
    lc = [0]
    rc = [0]
    nm = [None]
    lmap = {}
    st = []
    n = len(data)
    while pos < n:
        c = data[pos]
        if c == 32 or c == 10 or c == 9 or c == 13:   # whitespace
            pos += 1
            continue
        if c == 40:                      # '('
            pos += 1
            continue
        if c == 44:                      # ','
            pos += 1
            continue
        if c == 41:                      # ')'
            pos += 1
            r = st.pop()
            l = st.pop()
            u = len(lc)
            lc.append(l)
            rc.append(r)
            nm.append(None)
            st.append(u)
            while pos < n and data[pos] not in b' \t\r\n,);:':
                pos += 1
            while pos < n and data[pos] in b' \t\r\n':
                pos += 1
            if pos < n and data[pos] == 58:
                pos += 1
                while pos < n and data[pos] not in b',);':
                    pos += 1
            continue
        if c == 59:                      # ';'
            pos += 1
            break
        if c == 58:                      # ':'
            pos += 1
            while pos < n and data[pos] not in b',);':
                pos += 1
            continue
        st0 = pos
        while pos < n and data[pos] not in b" \t\r\n(),:;":
            pos += 1
        name = data[st0:pos]
        u = len(lc)
        lc.append(0)
        rc.append(0)
        nm.append(name)
        lmap[name] = u
        st.append(u)
        while pos < n and data[pos] in b' \t\r\n':
            pos += 1
        if pos < n and data[pos] == 58:
            pos += 1
            while pos < n and data[pos] not in b',);':
                pos += 1
    root = st[-1] if st else 0
    return lc, rc, nm, lmap, root, pos


# ---------------------------------------------------------------------------
# 1. T2 statics: depth, leaf-dfn order, subtree leaf-dfn interval, O(1) LCA
# ---------------------------------------------------------------------------
class T2(object):
    __slots__ = ('N', 'n', 'root', 'dep', 'dfnOf', 'leafOf', 'ldfn', 'rdfn',
                 'first', 'lg', 'st', 'shift')

    def __init__(self, lc, rc, root):
        N = len(lc) - 1
        self.N = N
        self.root = root
        dep = [0] * (N + 1)
        dfnOf = [0] * (N + 1)
        order = []
        stk = [root]
        while stk:
            u = stk.pop()
            order.append(u)
            l = lc[u]
            if l:
                r = rc[u]
                dep[l] = dep[u] + 1
                dep[r] = dep[u] + 1
                stk.append(r)
                stk.append(l)
        leafOf = [0]
        for v in order:
            if lc[v] == 0:
                leafOf.append(v)
        n = len(leafOf) - 1
        for i in range(1, n + 1):
            dfnOf[leafOf[i]] = i
        ldfn = [0] * (N + 1)
        rdfn = [0] * (N + 1)
        for v in range(1, N + 1):
            if lc[v] == 0:
                d = dfnOf[v]
                ldfn[v] = d
                rdfn[v] = d
            else:
                ldfn[v] = ldfn[lc[v]]
                rdfn[v] = rdfn[rc[v]]
        # Euler tour (length 2N-1) + first occurrence
        first = [0] * (N + 1)
        euler = [root]
        first[root] = 0
        stk = [(root, 0)]
        while stk:
            u, i = stk[-1]
            if i == 0:
                if lc[u]:
                    stk[-1] = (u, 1)
                    c = lc[u]
                    first[c] = len(euler)
                    euler.append(c)
                    stk.append((c, 0))
                    continue
                stk.pop()
                if stk:
                    euler.append(stk[-1][0])
                continue
            if i == 1:
                stk[-1] = (u, 2)
                c = rc[u]
                first[c] = len(euler)
                euler.append(c)
                stk.append((c, 0))
                continue
            stk.pop()
            if stk:
                euler.append(stk[-1][0])
        # sparse table over depth*shift+node (min = shallower, ties are the same
        # node in an Euler tour); node = key & (shift-1)
        shift = 1
        while shift <= N:
            shift <<= 1
        mask = shift - 1
        E = len(euler)
        ek = [dep[v] * shift + v for v in euler]
        lg = [0] * (E + 1)
        for i in range(2, E + 1):
            lg[i] = lg[i >> 1] + 1
        st = [ek]
        k = 1
        half = 1
        while (half << 1) <= E:
            prev = st[-1]
            step = half
            L = E - (half << 1) + 1
            cur = [a if a < b else b
                   for a, b in zip(prev, prev[step:step + L])]
            st.append(cur)
            half <<= 1
            k += 1
        self.n = n
        self.dep = dep
        self.dfnOf = dfnOf
        self.leafOf = leafOf
        self.ldfn = ldfn
        self.rdfn = rdfn
        self.first = first
        self.lg = lg
        self.st = st
        self.shift = mask
        dep[0] = -1

    def lca(self, u, v):
        if u == v:
            return u
        first = self.first
        a = first[u]
        b = first[v]
        if a > b:
            a, b = b, a
        k = self.lg[b - a + 1]
        row = self.st[k]
        x = row[a]
        y = row[b - (1 << k) + 1]
        return (x if x < y else y) & self.shift


# ---------------------------------------------------------------------------
# 2. One evolving structure: link-cut tree + dfn-ordered set, all fields flat
# ---------------------------------------------------------------------------
class Comp(object):
    __slots__ = (
        'ch0', 'ch1', 'fa', 'c', 'vc', 'bc', 'bvc', 'lm', 'elen', 'own', 'ownN',
        'ownO',
        'm0', 'm1', 'm2', 'm3', 'm4', 'm5', 'V', 'vsum', 'lsum', 'sum',
        'clink', 'bclink', 'upC', 'upS',
        'och0', 'och1', 'ofa', 'okey',
        'used', 'root', 'ans', 'sDfnNext', 'pend', 'ordroot', 'topRoot',
        't2',
    )

    def __init__(self, N, t2):
        z = [0] * (N + 2)
        self.ch0 = z[:]
        self.ch1 = z[:]
        self.fa = z[:]
        self.c = z[:]
        self.vc = z[:]
        self.bc = z[:]
        self.bvc = z[:]
        self.lm = z[:]
        self.elen = z[:]
        self.own = z[:]
        self.ownN = z[:]
        self.ownO = z[:]
        self.m0 = z[:]
        self.m1 = z[:]
        self.m2 = z[:]
        self.m3 = z[:]
        self.m4 = z[:]
        self.m5 = z[:]
        self.V = z[:]
        self.vsum = z[:]
        self.lsum = z[:]
        self.sum = z[:]
        self.clink = z[:]
        self.bclink = z[:]
        self.upC = z[:]
        self.upS = z[:]
        self.och0 = z[:]
        self.och1 = z[:]
        self.ofa = z[:]
        self.okey = z[:]
        self.used = []
        self.pend = []
        self.root = 0
        self.ans = 0
        self.sDfnNext = 0
        self.ordroot = 0
        self.topRoot = 0
        self.t2 = t2

    # -- nodes ------------------------------------------------------------
    def clear_node(self, x):
        self.ch0[x] = 0
        self.ch1[x] = 0
        self.fa[x] = 0
        self.c[x] = 0
        self.vc[x] = 0
        self.bc[x] = 0
        self.bvc[x] = 0
        self.lm[x] = 0
        self.elen[x] = 0
        self.own[x] = 0
        self.ownN[x] = 0
        self.ownO[x] = 0
        self.m0[x] = 0
        self.m1[x] = 0
        self.m2[x] = 0
        self.m3[x] = 0
        self.m4[x] = 0
        self.m5[x] = 0
        self.V[x] = 0
        self.vsum[x] = 0
        self.lsum[x] = 0
        self.sum[x] = 0
        self.clink[x] = 0
        self.bclink[x] = 0
        self.upC[x] = 0
        self.upS[x] = 0
        self.och0[x] = 0
        self.och1[x] = 0
        self.ofa[x] = 0
        self.okey[x] = 0

    def newnode(self, x, isleaf):
        self.clear_node(x)
        if isleaf:
            self.c[x] = 1
            self.own[x] = 1
            self.ownO[x] = 1
        self.lm[x] = x

    def reset(self):
        for x in self.used:
            self.clear_node(x)
        del self.used[:]
        del self.pend[:]
        self.root = 0
        self.ans = 0
        self.ordroot = 0
        self.topRoot = 0
        self.sDfnNext = 0

    # -- the aggregate ----------------------------------------------------
    def pull(self, x):
        ch0 = self.ch0
        ch1 = self.ch1
        c = self.c
        vc = self.vc
        bvc = self.bvc
        bc = self.bc
        lm = self.lm
        own = self.own
        ownN = self.ownN
        ownO = self.ownO
        m0 = self.m0
        m1 = self.m1
        m2 = self.m2
        m3 = self.m3
        m4 = self.m4
        m5 = self.m5
        V = self.V
        vsum = self.vsum
        S = self.sum
        l = ch0[x]
        r = ch1[x]
        rr = c[r]
        vcz = vc[x]
        bvz = bvc[x]
        lfn = ownN[x]
        c[x] = c[l] + rr + vcz + own[x]
        lm[x] = lm[l] if l else x
        br = bc[r]
        so = rr - br
        vn = bvz
        vo = vcz - bvz
        c0 = m0[r]
        c1 = m1[r]
        c2 = m2[r]
        c3 = m3[r]
        c4 = m4[r]
        c5 = m5[r]
        if vn:
            t = vn * (vn - 2)
            c0 += vn * so * so + t * so
            c1 += 2 * vn * so + t
            c3 += vn
        if vo:
            t = vo * (vo - 2)
            c0 += vo * br * br + t * br
            c2 += 2 * vo * br + t
            c5 += vo
        if l:
            dO = so + vo + ownO[x]
            dN = br + vn + lfn
            l0 = m0[l]
            l1 = m1[l]
            l2 = m2[l]
            l3 = m3[l]
            l4 = m4[l]
            l5 = m5[l]
            c0 += l0 + l1 * dO + l2 * dN + l3 * dO * dO + l4 * dO * dN + l5 * dN * dN
            c1 += l1 + 2 * l3 * dO + l4 * dN
            c2 += l2 + l4 * dO + 2 * l5 * dN
            c3 += l3
            c4 += l4
            c5 += l5
        m0[x] = c0
        m1[x] = c1
        m2[x] = c2
        m3[x] = c3
        m4[x] = c4
        m5[x] = c5
        V[x] = V[l] + V[r] + vsum[x]
        S[x] = (c0 >> 1) + V[x]
        bc[x] = bc[l] + br + bvz + lfn

    # -- splay ------------------------------------------------------------
    # pull() is inlined here (twice per rotation) because this loop is >90% of
    # the running time: 700k pulls for n = 5000.
    #
    # The double-rotation pairing is expressed with a one-bit `pending` flag so
    # that the rotate block exists only once:
    #   * zig-zig  -> rotate(parent), then force rotate(x)
    #   * zig-zag  -> rotate(x),      then force rotate(x)
    #   * zig      -> rotate(x)
    def splay(self, x):
        ch0 = self.ch0
        ch1 = self.ch1
        fa = self.fa
        oldRoot = x
        while True:
            f = fa[oldRoot]
            if f == 0 or (ch0[f] != oldRoot and ch1[f] != oldRoot):
                break
            oldRoot = f
        if oldRoot == x:
            return
        clink = self.clink
        bclink = self.bclink
        lsum = self.lsum
        upC = self.upC
        upS = self.upS
        e1 = clink[oldRoot]
        e2 = bclink[oldRoot]
        e3 = lsum[oldRoot]
        eu = upC[oldRoot]
        es = upS[oldRoot]
        c = self.c
        vc = self.vc
        bc = self.bc
        bvc = self.bvc
        lm = self.lm
        own = self.own
        ownN = self.ownN
        ownO = self.ownO
        m0 = self.m0
        m1 = self.m1
        m2 = self.m2
        m3 = self.m3
        m4 = self.m4
        m5 = self.m5
        V = self.V
        vsum = self.vsum
        S = self.sum
        pending = 0
        while True:
            f = fa[x]
            if f == 0 or (ch0[f] != x and ch1[f] != x):
                break
            if pending:
                pending = 0
                a = x
            else:
                y = f
                z = fa[y]
                if z and (ch0[z] == y or ch1[z] == y):
                    if (ch0[y] == x) == (ch0[z] == y):
                        a = y
                    else:
                        a = x
                    pending = 1
                else:
                    a = x
            # ---- rotate a ------------------------------------------------
            ya = fa[a]
            za = fa[ya]
            if ch1[ya] == a:
                b = ch0[a]
                ch1[ya] = b
                if b:
                    fa[b] = ya
                fa[a] = za
                if za:
                    if ch0[za] == ya:
                        ch0[za] = a
                    elif ch1[za] == ya:
                        ch1[za] = a
                ch0[a] = ya
            else:
                b = ch1[a]
                ch0[ya] = b
                if b:
                    fa[b] = ya
                fa[a] = za
                if za:
                    if ch0[za] == ya:
                        ch0[za] = a
                    elif ch1[za] == ya:
                        ch1[za] = a
                ch1[a] = ya
            fa[ya] = a
            # ---- pull(ya) ------------------------------------------------
            l = ch0[ya]
            r = ch1[ya]
            rr = c[r]
            vcz = vc[ya]
            bvz = bvc[ya]
            lfn = ownN[ya]
            c[ya] = c[l] + rr + vcz + own[ya]
            lm[ya] = lm[l] if l else ya
            br = bc[r]
            so = rr - br
            vn = bvz
            vo = vcz - bvz
            c0 = m0[r]
            c1 = m1[r]
            c2 = m2[r]
            c3 = m3[r]
            c4 = m4[r]
            c5 = m5[r]
            if vn:
                t = vn * (vn - 2)
                c0 += vn * so * so + t * so
                c1 += 2 * vn * so + t
                c3 += vn
            if vo:
                t = vo * (vo - 2)
                c0 += vo * br * br + t * br
                c2 += 2 * vo * br + t
                c5 += vo
            if l:
                lfo = ownO[ya]
                dO = so + vo + lfo
                dN = br + vn + lfn
                l0 = m0[l]
                l1 = m1[l]
                l2 = m2[l]
                l3 = m3[l]
                l4 = m4[l]
                l5 = m5[l]
                c0 += l0 + l1 * dO + l2 * dN + l3 * dO * dO + l4 * dO * dN + l5 * dN * dN
                c1 += l1 + 2 * l3 * dO + l4 * dN
                c2 += l2 + l4 * dO + 2 * l5 * dN
                c3 += l3
                c4 += l4
                c5 += l5
            m0[ya] = c0
            m1[ya] = c1
            m2[ya] = c2
            m3[ya] = c3
            m4[ya] = c4
            m5[ya] = c5
            V[ya] = V[l] + V[r] + vsum[ya]
            S[ya] = (c0 >> 1) + V[ya]
            bc[ya] = bc[l] + br + bvz + lfn
            # ---- pull(a) -------------------------------------------------
            l = ch0[a]
            r = ch1[a]
            rr = c[r]
            vcz = vc[a]
            bvz = bvc[a]
            lfn = ownN[a]
            c[a] = c[l] + rr + vcz + own[a]
            lm[a] = lm[l] if l else a
            br = bc[r]
            so = rr - br
            vn = bvz
            vo = vcz - bvz
            c0 = m0[r]
            c1 = m1[r]
            c2 = m2[r]
            c3 = m3[r]
            c4 = m4[r]
            c5 = m5[r]
            if vn:
                t = vn * (vn - 2)
                c0 += vn * so * so + t * so
                c1 += 2 * vn * so + t
                c3 += vn
            if vo:
                t = vo * (vo - 2)
                c0 += vo * br * br + t * br
                c2 += 2 * vo * br + t
                c5 += vo
            if l:
                lfo = ownO[a]
                dO = so + vo + lfo
                dN = br + vn + lfn
                l0 = m0[l]
                l1 = m1[l]
                l2 = m2[l]
                l3 = m3[l]
                l4 = m4[l]
                l5 = m5[l]
                c0 += l0 + l1 * dO + l2 * dN + l3 * dO * dO + l4 * dO * dN + l5 * dN * dN
                c1 += l1 + 2 * l3 * dO + l4 * dN
                c2 += l2 + l4 * dO + 2 * l5 * dN
                c3 += l3
                c4 += l4
                c5 += l5
            m0[a] = c0
            m1[a] = c1
            m2[a] = c2
            m3[a] = c3
            m4[a] = c4
            m5[a] = c5
            V[a] = V[l] + V[r] + vsum[a]
            S[a] = (c0 >> 1) + V[a]
            bc[a] = bc[l] + br + bvz + lfn
        clink[x] = e1
        bclink[x] = e2
        lsum[x] = e3
        upC[x] = eu
        upS[x] = es
        clink[oldRoot] = 0
        bclink[oldRoot] = 0
        lsum[oldRoot] = 0
        upC[oldRoot] = 0
        upS[oldRoot] = 0

    # -- access -----------------------------------------------------------
    def access(self, x, carry=0):
        ch1 = self.ch1
        fa = self.fa
        c = self.c
        bc = self.bc
        vc = self.vc
        bvc = self.bvc
        lsum = self.lsum
        vsum = self.vsum
        S = self.sum
        clink = self.clink
        bclink = self.bclink
        upC = self.upC
        upS = self.upS
        lm = self.lm
        ch0 = self.ch0
        own = self.own
        ownN = self.ownN
        ownO = self.ownO
        m0 = self.m0
        m1 = self.m1
        m2 = self.m2
        m3 = self.m3
        m4 = self.m4
        m5 = self.m5
        V = self.V
        ldf = self.t2.ldfn
        rdf = self.t2.rdfn
        sD = self.sDfnNext
        last = 0
        y = x
        while y:
            self.splay(y)
            oldr = ch1[y]
            if oldr and oldr != last:
                co = c[oldr]
                clink[oldr] = co
                bclink[oldr] = bc[oldr]
                vc[y] += co
                bvc[y] += bc[oldr]
                lsum[oldr] = S[oldr]
                vsum[y] += lsum[oldr]
            if last and last != oldr:
                uC = upC[last]
                uS = upS[last]
                if uC or uS:
                    vc[y] += uC
                    bvc[y] += uC
                    vsum[y] += uS
                    lsum[last] += uS
                    upC[last] = 0
                    upS[last] = 0
                    sub = clink[last] + uC
                    subb = bclink[last] + uC
                else:
                    sub = clink[last]
                    subb = bclink[last]
                vc[y] -= sub
                bvc[y] -= subb
                vsum[y] -= lsum[last]
            ch1[y] = last
            if last:
                fa[last] = y
            l = ch0[y]
            r = ch1[y]
            rr = c[r]
            vcz = vc[y]
            bvz = bvc[y]
            lfn = ownN[y]
            c[y] = c[l] + rr + vcz + own[y]
            lm[y] = lm[l] if l else y
            br = bc[r]
            so = rr - br
            vn = bvz
            vo = vcz - bvz
            c0 = m0[r]
            c1 = m1[r]
            c2 = m2[r]
            c3 = m3[r]
            c4 = m4[r]
            c5 = m5[r]
            if vn:
                t = vn * (vn - 2)
                c0 += vn * so * so + t * so
                c1 += 2 * vn * so + t
                c3 += vn
            if vo:
                t = vo * (vo - 2)
                c0 += vo * br * br + t * br
                c2 += 2 * vo * br + t
                c5 += vo
            if l:
                lfo = ownO[y]
                dO = so + vo + lfo
                dN = br + vn + lfn
                l0 = m0[l]
                l1 = m1[l]
                l2 = m2[l]
                l3 = m3[l]
                l4 = m4[l]
                l5 = m5[l]
                c0 += l0 + l1 * dO + l2 * dN + l3 * dO * dO + l4 * dO * dN + l5 * dN * dN
                c1 += l1 + 2 * l3 * dO + l4 * dN
                c2 += l2 + l4 * dO + 2 * l5 * dN
                c3 += l3
                c4 += l4
                c5 += l5
            m0[y] = c0
            m1[y] = c1
            m2[y] = c2
            m3[y] = c3
            m4[y] = c4
            m5[y] = c5
            V[y] = V[l] + V[r] + vsum[y]
            S[y] = (c0 >> 1) + V[y]
            bc[y] = bc[l] + br + bvz + lfn
            if last and sD:
                t = lm[last]
                if ldf[t] <= sD <= rdf[t]:
                    upC[last] += carry
                    upS[last] += S[last] - lsum[last]
                    return
            last = y
            y = fa[y]
        self.topRoot = last

    def flushPend(self):
        pend = self.pend
        if not pend:
            return
        save = self.sDfnNext
        self.sDfnNext = 0
        for v in pend:
            self.access(v)
            self.splay(v)
            self.ownN[v] = 0
            self.ownO[v] = 1
            self.pull(v)
        self.sDfnNext = save
        del pend[:]

    def findCover(self, start, depP, dfnNext):
        ch1 = self.ch1
        fa = self.fa
        dep = self.t2.dep
        ldf = self.t2.ldfn
        rdf = self.t2.rdfn
        lm = self.lm
        c = self.c
        bc = self.bc
        vc = self.vc
        bvc = self.bvc
        lsum = self.lsum
        vsum = self.vsum
        S = self.sum
        clink = self.clink
        bclink = self.bclink
        upC = self.upC
        upS = self.upS
        y = start
        self.splay(y)
        while True:
            pp = fa[y]
            host = (pp == 0) or (dep[pp] < depP)
            top = lm[y]
            dfnHit = dfnNext != 0 and ldf[top] <= dfnNext <= rdf[top]
            if host:
                if dfnHit or dfnNext == 0 or pp == 0:
                    return y
            self.splay(pp)
            orr = ch1[pp]
            if orr and orr != y:
                co = c[orr]
                clink[orr] = co
                bclink[orr] = bc[orr]
                lsum[orr] = S[orr]
                vc[pp] += co
                bvc[pp] += bc[orr]
                vsum[pp] += lsum[orr]
            if y != orr:
                uC = upC[y]
                uS = upS[y]
                if uC or uS:
                    vc[pp] += uC
                    bvc[pp] += uC
                    vsum[pp] += uS
                    lsum[y] += uS
                    upC[y] = 0
                    upS[y] = 0
                    sub = clink[y] + uC
                    subb = bclink[y] + uC
                else:
                    sub = clink[y]
                    subb = bclink[y]
                vc[pp] -= sub
                bvc[pp] -= subb
                vsum[pp] -= lsum[y]
            ch1[pp] = y
            fa[y] = pp
            self.pull(pp)
            y = pp

    def slotOf(self, auxroot, depP):
        ch0 = self.ch0
        ch1 = self.ch1
        dep = self.t2.dep
        a = 0
        b = 0
        cur = auxroot
        last = auxroot
        d = 0
        found = 0
        while cur:
            last = cur
            dd = dep[cur]
            if dd < depP:
                a = cur
                d = 1
                cur = ch1[cur]
            elif dd > depP:
                b = cur
                d = 0
                cur = ch0[cur]
            else:
                found = cur
                break
        return a, b, last, d, found

    # -- one batch leaf ---------------------------------------------------
    # Mirrors Struct3::insertOne (default / non---oldproj path):
    #   dfn predecessor/successor -> projection point p = lca(x,pred|succ)
    #   findCover (16.31 (1))     -> the splay that hosts p, in O(1) per splay
    #   slotOf (ordinary BST by depth) -> a (deeper-than-p neighbour), b, slot
    #   arithmetic edge split + splay(p) + x hung as a virtual child of p
    #   one early-stopping access that carries x, then the dfn set insert
    def insertOne(self, x, lNext):
        T = self.t2
        dfnx = T.dfnOf[x]
        predD, succD, hook, hookDir = self.dfind(dfnx)
        lca = T.lca
        dep = T.dep
        p = 0
        if predD:
            p = lca(x, predD)
        if succD:
            c = lca(x, succD)
            if not p or dep[c] > dep[p]:
                p = c
        depP = dep[p]
        ldf = T.ldfn
        rdf = T.rdfn
        if predD and ldf[p] <= T.dfnOf[predD] <= rdf[p]:
            w = predD
        else:
            w = succD
        dfnNext = T.dfnOf[lNext] if lNext else 0
        auxroot = self.findCover(w, depP, dfnNext)
        a, b, last, d, found = self.slotOf(auxroot, depP)
        par = self.fa[auxroot]
        if found:
            self.splay(found)
            self.newnode(x, True)
            self.elen[x] = dep[x] - dep[found] - 1
            self.ownN[x] = 1
            self.ownO[x] = 0
            # pull() of a fresh leaf is c=1, lm=x, m=0, V=sum=0, bc=1
            self.bc[x] = 1
            self.fa[x] = found
            self.clink[x] = 1
            self.bclink[x] = 1
            self.vc[found] += 1
            self.bvc[found] += 1
            self.pull(found)
            self.pend.append(x)
        else:
            self.newnode(p, False)
            if d:
                self.ch1[last] = p
            else:
                self.ch0[last] = p
            self.fa[p] = last
            self.pull(last)
            self.splay(p)
            elen = self.elen
            if a:
                elen[p] = dep[p] - dep[a] - 1
                elen[b] = dep[b] - dep[p] - 1
            elif par:
                elen[p] = dep[p] - dep[par] - 1
                elen[b] = dep[b] - dep[p] - 1
            else:
                elen[b] = dep[b] - dep[p] - 1
                self.root = p
            self.newnode(x, True)
            elen[x] = dep[x] - dep[p] - 1
            self.ownN[x] = 1
            self.ownO[x] = 0
            # attachVirtual(x, p), specialised for a fresh leaf:
            #   c[x] = bc[x] = 1, lm[x] = x, m[x] = V[x] = sum[x] = 0
            self.bc[x] = 1          # pull() of a fresh leaf
            self.fa[x] = p
            self.clink[x] = 1       # clink = c[x] = 1
            self.bclink[x] = 1      # bclink = bc[x] = 1
            self.vc[p] += 1
            self.bvc[p] += 1
            # lsum[x] = sum[x] = 0  and  vsum[p] += 0
            self.pull(p)
            self.pend.append(x)
        self.sDfnNext = dfnNext
        self.access(x, 1)
        self.dinsert(dfnx, x, hook, hookDir)

    # -- dfn-ordered set (DfnSplay) ---------------------------------------
    def dfind(self, k):
        och0 = self.och0
        och1 = self.och1
        okey = self.okey
        pred = 0
        succ = 0
        parent = 0
        direction = 0
        x = self.ordroot
        while x:
            kx = okey[x]
            if kx < k:
                pred = x
                parent = x
                direction = 1
                x = och1[x]
            elif kx > k:
                succ = x
                parent = x
                direction = 0
                x = och0[x]
            else:
                return x, x, 0, 0
        return pred, succ, parent, direction

    def drotate(self, x):
        och0 = self.och0
        och1 = self.och1
        ofa = self.ofa
        y = ofa[x]
        z = ofa[y]
        if och1[y] == x:
            b = och0[x]
            och1[y] = b
            if b:
                ofa[b] = y
            ofa[x] = z
            if z:
                if och0[z] == y:
                    och0[z] = x
                elif och1[z] == y:
                    och1[z] = x
            och0[x] = y
            ofa[y] = x
        else:
            b = och1[x]
            och0[y] = b
            if b:
                ofa[b] = y
            ofa[x] = z
            if z:
                if och0[z] == y:
                    och0[z] = x
                elif och1[z] == y:
                    och1[z] = x
            och1[x] = y
            ofa[y] = x

    def dsplay(self, x):
        och0 = self.och0
        och1 = self.och1
        ofa = self.ofa
        while True:
            f = ofa[x]
            if f == 0 or (och0[f] != x and och1[f] != x):
                break
            y = f
            z = ofa[y]
            if not (z == 0 or (och0[z] != y and och1[z] != y)):
                if (och0[y] == x) == (och0[z] == y):
                    self.drotate(y)
                else:
                    self.drotate(x)
            self.drotate(x)
        self.ordroot = x

    def dinsert(self, k, node, parent, direction):
        self.okey[node] = k
        self.och0[node] = 0
        self.och1[node] = 0
        self.ofa[node] = 0
        if self.ordroot == 0:
            self.ordroot = node
            return
        if direction:
            self.och1[parent] = node
        else:
            self.och0[parent] = node
        self.ofa[node] = parent
        self.dsplay(node)

    def inorder(self):
        och0 = self.och0
        och1 = self.och1
        okey = self.okey
        out = []
        st = []
        x = self.ordroot
        while st or x:
            while x:
                st.append(x)
                x = och0[x]
            x = st.pop()
            out.append(okey[x])
            x = och1[x]
        return out

    def start(self, leaf):
        self.used.append(leaf)
        self.newnode(leaf, True)
        self.root = leaf
        self.dinsert(self.t2.dfnOf[leaf], leaf, 0, 0)


# ---------------------------------------------------------------------------
# 3. driver
# ---------------------------------------------------------------------------
def solve(data):
    if not data:
        return 0
    lc1, rc1, nm1, lmap1, root1, pos = parse_tree(data, 0)
    lc2, rc2, nm2, lmap2, root2, pos = parse_tree(data, pos)
    n1 = len(lmap1)
    if n1 == 0 or n1 != len(lmap2):
        return 0
    if n1 < 3:
        return 0

    t2 = T2(lc2, rc2, root2)
    if t2.n != n1:
        return 0

    m = len(lc1) - 1
    isLeaf = [0] * (m + 1)
    dfn = [0] * (m + 1)
    stk = [root1]
    timer = 0
    while stk:
        u = stk.pop()
        timer += 1
        dfn[timer] = u
        l = lc1[u]
        if l:
            stk.append(rc1[u])
            stk.append(l)
    for v in range(1, m + 1):
        if lc1[v] == 0:
            isLeaf[v] = 1
    lf = [0] * (m + 1)
    heavy = [0] * (m + 1)
    for i in range(m, 0, -1):
        u = dfn[i]
        if isLeaf[u]:
            lf[u] = 1
        else:
            x = lc1[u]
            y = rc1[u]
            lf[u] = lf[x] + lf[y]
            heavy[u] = x if lf[x] >= lf[y] else y

    t2leaf = [0] * (m + 1)
    for u in range(1, m + 1):
        if isLeaf[u]:
            v = lmap2.get(nm1[u])
            if v is None or lc2[v]:
                return 0
            t2leaf[u] = v

    N = t2.N
    pool = []

    def acquire():
        if pool:
            s = pool.pop()
            s.reset()
            return s
        return Comp(N, t2)

    answer = 0
    frames = [[root1, 0, None]]
    ret = None
    dfnOf = t2.dfnOf
    leafOf = t2.leafOf
    while frames:
        f = frames[-1]
        u = f[0]
        if isLeaf[u]:
            s = acquire()
            s.start(t2leaf[u])
            ret = s
            frames.pop()
            continue
        if f[1] == 0:
            f[1] = 1
            frames.append([heavy[u], 0, None])
            continue
        if f[1] == 1:
            f[2] = ret
            f[1] = 2
            light = rc1[u] if heavy[u] == lc1[u] else lc1[u]
            frames.append([light, 0, None])
            continue
        sh = f[2]
        sl = ret
        batch = sl.inorder()
        k = len(batch)
        for i in range(k):
            v = leafOf[batch[i]]
            batch[i] = v
        sh.flushPend()
        sl.flushPend()
        for i in range(k):
            sh.insertOne(batch[i], batch[i + 1] if i + 1 < k else 0)
        if sh.topRoot:
            sh.ans = sh.sum[sh.topRoot]
        answer += sh.ans
        pool.append(sl)
        ret = sh
        frames.pop()

    return answer


def main():
    data = sys.stdin.buffer.read()
    sys.stdout.write(str(solve(data)) + '\n')


if __name__ == '__main__':
    main()
