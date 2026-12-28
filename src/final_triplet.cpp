// v3core.hpp -- v3.3: common-triplet solver on ONE link-cut tree whose nodes are
//                only active leaves and branch points; every suppressed T2 chain
//                is a NUMBER on the chain-bottom node (length + per-node constant),
//                split by pure arithmetic when a new branch point falls inside it.
//
// 2026-12-26 performance pass (semantics and operation counts unchanged):
//   * structures use dense local handles 1..nNodes; each live component allocates
//     O(its own size) nodes instead of a full T2-sized array;
//   * lazy reset: reset() only rewinds nNodes/root; newNode overwrites reused handles;
//   * Euler +/-1 RMQ (B=12 blocks + block sparse table) replaces O(N log N) LCA table;
//   * parser uses string_view labels, only T2 gets a label map, leaf dfn comes from
//     one preorder DFS (no tin/tout/sort), and parse buffers are released early;
//   * triplet-zero eaddv and the old used-list reset walk are removed.
//
// CHANGE LOG v3.2 -> v3.3 (PROJECT_NOTES 16.33, with the minimal correction)
// ---------------------------------------------------------------------------
// The H/B split (batch leaf / resident leaf) is GONE from the structure:
//   * there is ONE leaf count per splay (N.c) and ONE virtual-children sum
//     (N.vc); no per-leaf flag, no `cv` epoch, no `sync()`, no `bumpEpoch()`,
//     no batch-tail flip, no `commit`.
//   * "complete" (到齐) is decided by dfn only: a node v whose subtree still
//     contains the NEXT batch leaf (dfn(next) in [ldfn(v),rdfn(v)]) is not
//     complete; the settlement walk stops at the first such node.  O(1).
//   * the old/new leaf split needed by the contribution formula is read off the
//     sorted batch dfn array instead of being stored:
//         b(v)  = #batch leaves in [ldfn(v),rdfn(v)]      (a range count)
//         h_path = below - b(path child) ,  h_virt = vc - b(virt side)
//         b_virt = b(v) - b(path child)
//     Along the bottom-up settlement walk the intervals are nested, so b(v) is
//     obtained with two monotone pointers -> O(1) amortised per settled node.
//
// Why "settle once per branch point (ever)" is NOT what is implemented here:
// it is false.  Minimal counterexample (n = 4, both trees binary):
//     T1 = (4,((3,2),1))   T2 = (((1,2),3),4)   answer 3 (v2decor == brute == 3)
//   node A = (1,2) of T2 is complete for the last time at event u=3 with side
//   counts (2,1); Phi(2,1) = 1 would be added, but its true contribution over all
//   events is 0, because at u=3 the pair {1,2} is one old leaf + one new leaf
//   (old/new split matters).  "Settle once at the last completion" gives 4 = C(4,3).
//   => the per-event settlement is kept; what is removed is the *stored* H/B
//   bookkeeping, not the old/new distinction itself.
//
// This file only adds files. Nothing under newmethod/v2fast, _work/cxxport or
// newmethod/final_triplet.cpp is touched.
//
// ---------------------------------------------------------------------------
// WHAT IS COMPUTED (derivation, per T1 event u)
// ---------------------------------------------------------------------------
// T1 = sack tree, T2 = aggregation tree.  An event is an internal T1 node u with
// H = leaves(heavy(u)) (already in the structure S_h) and B = leaves(light(u))
// (the batch, inserted now).
//
// For a leaf triple, T1 resolves it at the deepest T1 node containing all three,
// and two of the three lie on one side of that node.  Hence
//
//   answer = sum_u  # { triples resolved at u in T1 and, with the SAME pair on one
//                        side, resolved consistently in T2 } .
//
// For one internal T2 node w with T2 children c1,c2 and
//   hi = #H leaves in sub(ci),  bi = #B leaves in sub(ci)
// the event contributes
//
//   contrib(w) = C2(h1)*b2 + C2(h2)*b1 + C2(b2)*h1 + C2(b1)*h2 .          (*)
//
// Every triple has exactly one T2 resolution node and one T1 resolution node, so
//     answer = sum over events u, sum over internal T2 nodes w, contrib_u(w).
//
// ---------------------------------------------------------------------------
// WHY A SUPPRESSED CHAIN IS ONE NUMBER
// ---------------------------------------------------------------------------
// The structure kept for S_u is the compressed virtual tree of S_u over T2:
// nodes = leaves of S_u + branch points ("knots"); a maximal T2 chain with no
// knot inside is NOT materialised.  Such a chain lies between a knot a and a knot
// b; every internal T2 node y of it has exactly one child with content (so
// h_other = b_other = 0) and the SAME subtree content as b.  (*) therefore gives
// the same value for every internal node of the chain:
//
//   eadd = C2(h_sub)*0 + C2(0)*h_sub + C2(h_sub)*0 + C2(0)*h_sub = 0        (**)
//
// i.e. the chain contribution is (constant) * (chain length), together with the
// length (`N[b].elen` = number of suppressed T2 nodes strictly between parent(b)
// and b).  The constant is provably 0 for triplets ((**)), so this optimized
// triplet-only version omits the eaddv field entirely; the quartet port keeps it
// (it is exactly the per-node monoid needed there, notes 16.28).
//
// ---------------------------------------------------------------------------
// SETTLEMENT ON THE ACCESS PATH (no separate query pass)
// ---------------------------------------------------------------------------
// For a fixed event, contrib(w) only needs (h1,h2,b1,b2); the h's are frozen for
// the whole event, and the b's are frozen once the LAST batch leaf inside sub(w)
// has been inserted.  So node w is settled at that moment and never again.  When
// batch leaves are inserted in ascending T2 dfn order and l = lca(x_i, x_i+1),
// the nodes that just became complete are exactly the structure nodes on the path
// from x_i up to (excluding) l.  They are settled during the access of x_i:
// after the access the whole path is one splay whose inorder is the depth order,
// so the completed part is a suffix of it and is walked bottom-up in O(#settled).
//
// On such a node z (preferred child = path child, the other child virtual):
//   h1,b1 = running counts of the path child, h2 = N[z].vc - b2,
//   contribution = (*) with those four numbers (the triplet chain term is zero).
//
// ---------------------------------------------------------------------------
// HEURISTIC MERGE OF TWO VIRTUAL TREES
// ---------------------------------------------------------------------------
// The sack keeps S_heavy and inserts the leaves of S_light one by one, in the
// dfn order of S_light's own ordered set (a splay keyed by T2 leaf dfn, the
// "global dfn ordered tree").  S_light's branch points are NOT carried over: the
// knot a batch leaf needs is created by splitting an edge of S_heavy, exactly as
// required.  The batch of an event is obtained by an inorder walk of S_light's
// ordered set (O(k), already sorted), never by re-sorting.
//
// ---------------------------------------------------------------------------
// PROJECTION POINT p (PROJECT_NOTES 16.31)
// ---------------------------------------------------------------------------
// The early-stopped access of the previous leaf leaves the preferred path that
// covers the next projection point in hand, so p is located WITHOUT any extra
// root access:
//
//   findCover(w, depP, dfnNext):
//     * the splay that contains w covers one contiguous T2 chain; its leftmost
//       node (maintained as `lm` by pull, so O(1) -- never found by walking the
//       left spine) is the top of that chain, and the leaves it covers are the
//       static T2 subtree of `lm`, i.e. the dfn interval [ldfn(lm), rdfn(lm)];
//     * 16.31 (1): when the NEXT batch leaf's dfn falls into that interval the
//       chain already reaches above LCA(x, next), so this splay is the one that
//       hosts p -> stop climbing.  One comparison, no depth descent;
//     * the path-parent must sit above p for p to be insertable here (p is a
//       strict descendant of it); when it does not, keep climbing (measured:
//       1123 / 293198 insertions of in_e_rand_rand would otherwise be placed
//       above their own path-parent -- see REPORT_1631.md 3.2);
//     * the last leaf of a batch has no "next" leaf, so it stops on the
//       path-parent test alone.
//   then an ORDINARY BST insert keyed by static depth: descend from the aux root,
//   hang p under the last node, splay(p).  p is now the aux root and its in-order
//   neighbours a (below) and b (above) give the compressed edge that is split:
//       N[p].elen = dep[p]-dep[a]-1,   N[b].elen = dep[b]-dep[p]-1 .
//
// ---------------------------------------------------------------------------
// THE PENDING DELTA (still needed; proven by the aggregate checks)
// ---------------------------------------------------------------------------
// Inserting p and hanging x under it grows one splay's total by one leaf while
// that splay is a virtual child of its path-parent par.  Every aux root above par
// is short by the same +1.  Rather than pulling that chain immediately, the delta
// is parked (pendDelta) and flushed by the very next access, at each aux root on
// the way up; the access is then forced to run to the top.  Removing it makes the
// aux-root aggregates (and hence the settlement) wrong: the splice at par has to
// subtract the NEW total while par's stored virtual sum still holds the OLD one.
//
// ---------------------------------------------------------------------------
// THE ONLY STRUCTURES ON T2
// ---------------------------------------------------------------------------
//   * LCT3      : the one link-cut tree over the compressed structure (knots and
//                 leaves only; fields: c = splay leaf count, vc = virtual-children
//                 leaf sum, lm = leftmost local node, tid = T2 node id, elen =
//                 compressed-edge length, lf = "this node is a T2 leaf").
//   * DfnSplay  : the global dfn-ordered tree of the leaves of one component
//                 (predecessor/successor, batch extraction).
//   * T2 statics: depth / preorder / leaf-dfn interval / O(1) LCA of the *static*
//                 T2 (needed for "where does this leaf attach" and lca(x,next)).
// No segment tree, no Fenwick, no second dynamic tree.
#include <bits/stdc++.h>
using namespace std;
using ll = long long;

// ===========================================================================
// 0. Newick parsing (same conventions as newmethod/v2fast/v2core.hpp)
// ===========================================================================
struct ParsedTree {
    vector<int> lc, rc;
    vector<string_view> lab;
    int root = 0, n = 0;
    unordered_map<string_view,int> leafMap;
    int nodes() const { return (int)lc.size() - 1; }
    void buildLeafMap() {
        leafMap.clear();
        leafMap.max_load_factor(0.7f);
        leafMap.reserve((size_t)n * 2 + 1);
        for (int v = 1; v <= nodes(); ++v)
            if (!lc[v]) leafMap.emplace(lab[v], v);
    }
};

static inline bool nwSpace(char c) { return c==' '||c=='\t'||c=='\r'||c=='\n'; }

static ParsedTree parseNewick(const string& s, size_t& pos) {
    ParsedTree t;
    t.lc.push_back(0); t.rc.push_back(0); t.lab.push_back({});
    vector<int> st;
    size_t len = s.size();
    while (pos < len) {
        char c = s[pos];
        if (nwSpace(c)) { ++pos; continue; }
        if (c == '(') { ++pos; continue; }
        if (c == ',') { ++pos; continue; }
        if (c == ')') {
            ++pos;
            int r = st.back(); st.pop_back();
            int l = st.back(); st.pop_back();
            int u = (int)t.lc.size();
            t.lc.push_back(l); t.rc.push_back(r); t.lab.push_back("");
            st.push_back(u);
            while (pos < len && !nwSpace(s[pos]) && s[pos]!=',' && s[pos]!=')' &&
                   s[pos]!=';' && s[pos]!=':') ++pos;
            while (pos < len && nwSpace(s[pos])) ++pos;
            if (pos < len && s[pos] == ':') {
                ++pos;
                while (pos < len && s[pos]!=',' && s[pos]!=')' && s[pos]!=';') ++pos;
            }
            continue;
        }
        if (c == ';') { ++pos; break; }
        if (c == ':') {
            ++pos;
            while (pos < len && s[pos]!=',' && s[pos]!=')' && s[pos]!=';') ++pos;
            continue;
        }
        size_t st0 = pos;
        while (pos < len && !nwSpace(s[pos]) && s[pos]!='(' && s[pos]!=')' &&
               s[pos]!=',' && s[pos]!=':' && s[pos]!=';') ++pos;
        string_view name(s.data() + st0, pos - st0);
        int u = (int)t.lc.size();
        t.lc.push_back(0); t.rc.push_back(0); t.lab.push_back(name);
        ++t.n;
        st.push_back(u);
        while (pos < len && nwSpace(s[pos])) ++pos;
        if (pos < len && s[pos] == ':') {
            ++pos;
            while (pos < len && s[pos]!=',' && s[pos]!=')' && s[pos]!=';') ++pos;
        }
    }
    if (st.empty()) return t;
    t.root = st.back();
    return t;
}

// ===========================================================================
// 1. T2 statics: depth, leaf dfn, leaf-dfn interval, O(n)-memory O(1) LCA
// ===========================================================================
// O(n)-memory O(1)-query LCA: Euler tour + +/-1 RMQ (Bender-Farach-Colton).
// Blocks of 12; each block's +/-1 pattern indexes a small precomputed table,
// and block minima use a small sparse table.
static constexpr int RMQ_B = 12;
static unsigned char g_rmqTab[1 << (RMQ_B - 1)][RMQ_B * RMQ_B];
static bool g_rmqTabBuilt = false;
static void ensureRmqTable() {
    if (g_rmqTabBuilt) return;
    for (int mask = 0; mask < (1 << (RMQ_B - 1)); ++mask) {
        int d[RMQ_B];
        d[0] = 0;
        for (int i = 0; i + 1 < RMQ_B; ++i)
            d[i + 1] = d[i] + (((mask >> i) & 1) ? 1 : -1);
        for (int l = 0; l < RMQ_B; ++l) {
            int best = l;
            for (int r = l; r < RMQ_B; ++r) {
                if (d[r] < d[best]) best = r;
                g_rmqTab[mask][l * RMQ_B + r] = (unsigned char)best;
            }
        }
    }
    g_rmqTabBuilt = true;
}

struct T2Tree {
    int N = 0, root = 0, n = 0;
    vector<int> par, lc, rc, dep, dfnOf, leafOf;
    vector<int> ldfn, rdfn;          // leaf-dfn interval [ldfn, rdfn] of the subtree
    vector<int> first, euler;
    vector<unsigned short> blockType;
    vector<int> bmin, blockLg;
    vector<vector<int>> blockSt;

    void build(const ParsedTree& t) {
        N = t.nodes(); root = t.root;
        lc = t.lc; rc = t.rc;
        par.assign(N + 1, 0);
        {
            vector<int> stk; stk.push_back(root);
            while (!stk.empty()) {
                int u = stk.back(); stk.pop_back();
                if (lc[u]) { par[lc[u]] = u; par[rc[u]] = u; stk.push_back(lc[u]); stk.push_back(rc[u]); }
            }
        }
        dep.assign(N + 1, 0);
        dfnOf.assign(N + 1, 0);
        n = 0;
        for (int v = 1; v <= N; ++v) if (!lc[v]) ++n;
        leafOf.assign(n + 1, 0);
        {
            // One preorder DFS gives both depths and the left-to-right leaf dfn;
            // no second sort (or tin/tout arrays) is needed.
            vector<int> stk; stk.push_back(root);
            int dfn = 0;
            while (!stk.empty()) {
                int u = stk.back(); stk.pop_back();
                if (!lc[u]) {
                    leafOf[++dfn] = u;
                    dfnOf[u] = dfn;
                } else {
                    dep[lc[u]] = dep[u] + 1;
                    dep[rc[u]] = dep[u] + 1;
                    stk.push_back(rc[u]);
                    stk.push_back(lc[u]);
                }
            }
        }
        // leaf-dfn interval of every subtree (the leaves of a subtree are
        // contiguous in dfn order); the parser numbers children before parents,
        // so a plain ascending id scan is a valid bottom-up order
        ldfn.assign(N + 1, 0); rdfn.assign(N + 1, 0);
        for (int v = 1; v <= N; ++v) if (!lc[v]) { ldfn[v] = rdfn[v] = dfnOf[v]; }
        for (int v = 1; v <= N; ++v) if (lc[v]) { ldfn[v] = ldfn[lc[v]]; rdfn[v] = rdfn[rc[v]]; }
        first.assign(N + 1, -1);
        euler.clear(); euler.reserve(2 * N + 1);
        {
            vector<pair<int,int>> stk;
            stk.push_back({root, 0});
            while (!stk.empty()) {
                auto& f = stk.back();
                int u = f.first;
                if (f.second == 0) { first[u] = (int)euler.size(); euler.push_back(u); }
                if (f.second < 2 && lc[u]) {
                    int c = (f.second == 0) ? lc[u] : rc[u];
                    ++f.second;
                    stk.push_back({c, 0});
                } else {
                    stk.pop_back();
                    if (!stk.empty()) euler.push_back(stk.back().first);
                }
            }
        }
        ensureRmqTable();
        int E = (int)euler.size();
        int nb = (E + RMQ_B - 1) / RMQ_B;
        blockType.assign(nb, 0);
        bmin.assign(nb, 0);
        for (int b = 0; b < nb; ++b) {
            int s0 = b * RMQ_B, e0 = min(E, s0 + RMQ_B);
            unsigned mask = 0;
            for (int i = s0; i + 1 < e0; ++i)
                if (dep[euler[i + 1]] > dep[euler[i]]) mask |= (1u << (i - s0));
            blockType[b] = (unsigned short)mask;
            int best = s0;
            for (int i = s0 + 1; i < e0; ++i)
                if (dep[euler[i]] < dep[euler[best]]) best = i;
            bmin[b] = best;
        }
        blockLg.assign(nb + 1, 0);
        for (int i = 2; i <= nb; ++i) blockLg[i] = blockLg[i / 2] + 1;
        int LB = blockLg[nb] + 1;
        blockSt.assign(LB, vector<int>(nb, 0));
        blockSt[0] = bmin;
        for (int k = 1; k < LB; ++k) {
            int len = 1 << k;
            for (int i = 0; i + len <= nb; ++i) {
                int a = blockSt[k-1][i], b = blockSt[k-1][i + (len >> 1)];
                blockSt[k][i] = (dep[euler[a]] <= dep[euler[b]]) ? a : b;
            }
        }
        dep[0] = -1;          // so that depth comparisons against the null node work
#ifdef V3_DEBUG
        for (int i = 0; i + 1 < E; ++i) {
            int d = dep[euler[i + 1]] - dep[euler[i]];
            assert(d == 1 || d == -1);
        }
        if (N <= 200) {
            for (int u = 1; u <= N; ++u) for (int v = 1; v <= N; ++v) {
                int a = u, b = v;
                while (dep[a] > dep[b]) a = par[a];
                while (dep[b] > dep[a]) b = par[b];
                while (a != b) { a = par[a]; b = par[b]; }
                assert(lca(u, v) == a);
            }
        }
#endif
    }
    inline int rmqIndex(int l, int r) const {          // inclusive Euler positions
        int bl = l / RMQ_B, br = r / RMQ_B;
        if (bl == br) {
            int off = bl * RMQ_B;
            return off + g_rmqTab[blockType[bl]][(l - off) * RMQ_B + (r - off)];
        }
        int a = bl * RMQ_B + g_rmqTab[blockType[bl]][(l - bl * RMQ_B) * RMQ_B + (RMQ_B - 1)];
        int b = br * RMQ_B + g_rmqTab[blockType[br]][r - br * RMQ_B];
        int best = (dep[euler[a]] <= dep[euler[b]]) ? a : b;
        int L = bl + 1, R = br - 1;
        if (L <= R) {
            int k = blockLg[R - L + 1];
            int x = blockSt[k][L], y = blockSt[k][R - (1 << k) + 1];
            int m = (dep[euler[x]] <= dep[euler[y]]) ? x : y;
            if (dep[euler[m]] < dep[euler[best]]) best = m;
        }
        return best;
    }
    inline int lca(int u, int v) const {
        if (u == v) return u;
        int a = first[u], b = first[v];
        if (a > b) swap(a, b);
        return euler[rmqIndex(a, b)];
    }
    // does the static subtree of v contain the leaf with this dfn?
    inline bool inSub(int v, int d) const { return ldfn[v] <= d && d <= rdfn[v]; }
};

// ===========================================================================
// 2. DfnSplay -- the global dfn-ordered tree of one component's leaves
// ===========================================================================
struct DfnSplay {
    vector<array<int,2>> ch;
    vector<int> fa, key;
    int root = 0;
    void init() {
        ch.assign(1, {0,0});
        fa.assign(1, 0);
        key.assign(1, 0);
        root = 0;
    }
    inline void ensure(int x) {
        if ((int)ch.size() <= x) {
            int ns = max(x + 1, (int)ch.size() * 2);
            ch.resize(ns, {0,0});
            fa.resize(ns, 0);
            key.resize(ns, 0);
        }
    }
    void reset() { root = 0; }
    inline bool isroot(int x) const { int f = fa[x]; return f == 0 || (ch[f][0] != x && ch[f][1] != x); }
    inline void rotate(int x) {
        int y = fa[x], z = fa[y];
        int d = (ch[y][1] == x) ? 1 : 0;
        int b = ch[x][d ^ 1];
        ch[y][d] = b; if (b) fa[b] = y;
        fa[x] = z;
        if (z) { if (ch[z][0] == y) ch[z][0] = x; else if (ch[z][1] == y) ch[z][1] = x; }
        ch[x][d ^ 1] = y; fa[y] = x;
    }
    inline void splay(int x) {
        while (!isroot(x)) {
            int y = fa[x], z = fa[y];
            if (!isroot(y)) {
                bool xl = (ch[y][0] == x);
                bool yl = (ch[z][0] == y);
                rotate(xl == yl ? y : x);
            }
            rotate(x);
        }
        root = x;
    }
    inline void find(int k, int& pred, int& succ, int& parent, int& dir) const {
        pred = 0; succ = 0; parent = 0; dir = 0;
        int x = root;
        while (x) {
            if (key[x] < k) { pred = x; parent = x; dir = 1; x = ch[x][1]; }
            else if (key[x] > k) { succ = x; parent = x; dir = 0; x = ch[x][0]; }
            else { pred = succ = x; parent = 0; dir = 0; return; }
        }
    }
    void insert(int k, int node, int parent, int dir) {
        key[node] = k; ch[node] = {0,0}; fa[node] = 0;
        if (!root) { root = node; return; }
        ch[parent][dir] = node;
        fa[node] = parent;
        splay(node);
    }
    void inorder(vector<int>& out) const {      // keys, ascending; does NOT clear out
        vector<int> st;
        int x = root;
        while (!st.empty() || x) {
            while (x) { st.push_back(x); x = ch[x][0]; }
            x = st.back(); st.pop_back();
            out.push_back(key[x]);
            x = ch[x][1];
        }
    }
};

// ===========================================================================
// 3. counters
// ===========================================================================
static long long g_climb = 0;    // access/findCover loop iterations (splice points)
static long long g_stop  = 0;    // early stops taken
static long long g_extend = 0;   // insertions that extended the root (no edge split)
static long long g_split = 0;    // insertions that split a compressed edge
static long long g_prepend = 0;  // insertions that put p above the top of a path
static long long g_presentHit = 0;  // should stay 0 for binary T2 (p already there)
static long long g_settled = 0;  // nodes settled (per-node walk steps that contributed)
// --- projection-point location (16.31) ---
static long long g_coverClimb = 0;  // path-parent splices spent by findCover
static long long g_coverFree = 0;   // insertions whose splay already hosted p
static long long g_coverUp = 0;     // insertions that had to splice >=1 path-parent hop
static long long g_coverMax = 0;    // max path-parent hops in one findCover
static long long g_coverHasPP = 0;  // covering splay had a path-parent
static long long g_coverGuard = 0;  // dfn accept fired at a splay that can not host p
static long long g_stopMid = 0;     // early stops that happened below the root (fa != 0)
static long long g_forceTop = 0;    // accesses forced to run to the top to flush a parked delta
#ifdef V3ROT
static long long g_rot = 0;         // splay rotations (cost proxy; -DV3ROT to enable)
#define V3ROT_INC ++g_rot
#else
#define V3ROT_INC ((void)0)
#endif
static bool g_dbg = false;          // dump the settlement of the current event
// A/B only: stop findCover on the path-parent test alone, without the dfn accept
static bool g_ppStop = false;

// ===========================================================================
// 4. LCT3 -- the one link-cut tree over the compressed structure
//    ONE leaf count (no H/B split, no epoch, no per-leaf flag)
// ===========================================================================
struct LCT3 {
    int cap = 0;
    int nNodes = 0;                  // local handles allocated in this run (1..nNodes)
    int topRoot = 0;                 // the aux root of the top splay (answer reader)
    int sDfnNext = 0;                // stop: dfn of the next batch leaf (0 = none)
    vector<int> pend;                // leaves of the batch (cleared next event)
    const int* dep = nullptr;        // static T2 depth of the node; dep[0] == -1
    const int* ldf = nullptr;        // leaf-dfn interval of the static T2 subtree
    const int* rdf = nullptr;
    // Nodes use dense local handles 1..nNodes; tid is the corresponding T2 node.
    // This is what lets a component only allocate O(its own size) nodes instead
    // of a full T2-sized array.
    struct Nd {
        int tid = 0;                 // T2 node id (dep / ldfn / rdfn are read via tid)
        int c = 0;                   // splay-subtree leaf count (structure leaves)
        int vc = 0;                  // sum of leaf counts over VIRTUAL children
        int bc = 0;                  // ... of the CURRENT batch (splay subtree)
        int bvc = 0;                 // ... over VIRTUAL children, current batch
        int lm = 0;                  // LEFTMOST node of the splay subtree = path top
        int elen = 0;                // #suppressed T2 nodes between parent and this node
        char lf = 0;                 // 1 = this node is a T2 leaf (own leaf count 1)
        char nf = 0;                 // 1 = this leaf belongs to the current batch
        ll m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0;
        ll V = 0, vsum = 0, lsum = 0, sum = 0;
        int clink = 0, bclink = 0;
        int upC = 0; ll upS = 0;
    };
    vector<array<int,2>> ch;
    vector<int> fa;
    vector<Nd> N;
    vector<int> stk;                 // scratch stack for the settlement walk
    int lastCoverHops = 0;           // path-parent splices spent by the last findCover
    // A splay whose total grew while it was a virtual child leaves every aux root
    // above it short by the same delta.  Park it and flush it during the very next
    // access (which the caller then forces to run to the top).
    int pendNode = 0, pendC = 0;
    inline void pendDelta(int y, int dc) {
        if (!y) return;
        pendNode = y; pendC = dc;
    }

    static inline ll C2i(ll x) { return x * (x - 1) / 2; }
    static inline ll Phi(ll x, ll y) { return x * y * (x + y - 2) / 2; }

    void bindDep(const int* d, const int* lf, const int* rf) { dep = d; ldf = lf; rdf = rf; }
    void init() {
        cap = 0; nNodes = 0;
        ch.clear(); fa.clear(); N.clear();
        topRoot = 0; sDfnNext = 0; pend.clear();
        lastCoverHops = 0; pendNode = 0; pendC = 0;
        stk.clear(); stk.reserve(64);
    }
    void grow(int newCap) {
        cap = newCap;
        ch.resize(cap + 1, {0,0});
        fa.resize(cap + 1, 0);
        N.resize(cap + 1);
    }
    // Fresh node: allocate a dense handle for T2 node tid.  The old arrays are
    // not cleared on reset; newNode overwrites every field of each reused handle.
    inline int newNode(int tid, bool isT2Leaf) {
        if (nNodes == cap) grow(cap ? cap * 2 : 64);
        int x = ++nNodes;
        ch[x] = {0,0}; fa[x] = 0;
        N[x] = Nd();
        N[x].tid = tid;
        N[x].lf = isT2Leaf ? 1 : 0;
        N[x].c = isT2Leaf ? 1 : 0;
        N[x].lm = x;
        return x;
    }
    void reset() {
        nNodes = 0; topRoot = 0; sDfnNext = 0;
        pend.clear(); lastCoverHops = 0; pendNode = 0; pendC = 0;
        stk.clear();
    }
    inline bool isT2Leaf(int x) const { return N[x].lf != 0; }
    inline int tidOf(int x) const { return x ? N[x].tid : 0; }
    inline int depOf(int x) const { return dep[tidOf(x)]; }
    inline bool inSubTid(int tid, int d) const { return ldf[tid] <= d && d <= rdf[tid]; }

    inline bool isroot(int x) const { int f = fa[x]; return f == 0 || (ch[f][0] != x && ch[f][1] != x); }
    inline void pull(int x) {
        int l = ch[x][0], r = ch[x][1];
        N[x].c = N[l].c + N[r].c + N[x].vc + (N[x].lf ? 1 : 0);
        N[x].lm = l ? N[l].lm : x;
        const ll vcz = N[x].vc, bvz = N[x].bvc, rr = N[r].c, br = N[r].bc;
        const ll so = rr - br, sn = br;
        const ll vo = vcz - bvz, vn = bvz;
        ll c0 = N[r].m0, c1 = N[r].m1, c2 = N[r].m2, c3 = N[r].m3, c4 = N[r].m4, c5 = N[r].m5;
        c0 += vn * so * so + vn * (vn - 2) * so;
        c1 += 2 * vn * so + vn * (vn - 2);
        c3 += vn;
        c0 += vo * sn * sn + vo * (vo - 2) * sn;
        c2 += 2 * vo * sn + vo * (vo - 2);
        c5 += vo;
        if (l) {
            const ll lfn = (N[x].lf && N[x].nf) ? 1 : 0;
            const ll lfo = (N[x].lf && !N[x].nf) ? 1 : 0;
            const ll dO = (rr - br) + vo + lfo;
            const ll dN = br + vn + lfn;
            const ll l0 = N[l].m0, l1 = N[l].m1, l2 = N[l].m2;
            const ll l3 = N[l].m3, l4 = N[l].m4, l5 = N[l].m5;
            c0 += l0 + l1 * dO + l2 * dN + l3 * dO * dO + l4 * dO * dN + l5 * dN * dN;
            c1 += l1 + 2 * l3 * dO + l4 * dN;
            c2 += l2 + l4 * dO + 2 * l5 * dN;
            c3 += l3; c4 += l4; c5 += l5;
        }
        N[x].m0 = c0; N[x].m1 = c1; N[x].m2 = c2;
        N[x].m3 = c3; N[x].m4 = c4; N[x].m5 = c5;
        N[x].V = N[l].V + N[r].V + N[x].vsum;
        N[x].sum = N[x].m0 / 2 + N[x].V;
        N[x].bc = N[l].bc + N[r].bc + bvz + ((N[x].lf && N[x].nf) ? 1 : 0);
    }
    inline void rotate(int x) {
        V3ROT_INC;
        int y = fa[x], z = fa[y];
        int d = (ch[y][1] == x) ? 1 : 0;
        int b = ch[x][d ^ 1];
        ch[y][d] = b;
        if (b) fa[b] = y;
        fa[x] = z;
        if (z) {
            if (ch[z][0] == y) ch[z][0] = x;
            else if (ch[z][1] == y) ch[z][1] = x;
        }
        ch[x][d ^ 1] = y; fa[y] = x;
        pull(y); pull(x);
    }
    inline void splay(int x) {
        int oldRoot = x;
        while (!isroot(oldRoot)) oldRoot = fa[oldRoot];
        const int e1 = N[oldRoot].clink, e2 = N[oldRoot].bclink;
        const ll e3 = N[oldRoot].lsum;
        const int eu = N[oldRoot].upC; const ll es = N[oldRoot].upS;
        while (!isroot(x)) {
            int y = fa[x], z = fa[y];
            if (!isroot(y)) {
                bool xl = (ch[y][0] == x);
                bool yl = (ch[z][0] == y);
                rotate(xl == yl ? y : x);
            }
            rotate(x);
        }
        if (x != oldRoot) {              // the entry belongs to the virtual edge
            N[x].clink = e1; N[x].bclink = e2; N[x].lsum = e3;
            N[x].upC = eu; N[x].upS = es;
            N[oldRoot].clink = 0; N[oldRoot].bclink = 0; N[oldRoot].lsum = 0;
            N[oldRoot].upC = 0; N[oldRoot].upS = 0;
        }
    }
    // full access; the whole root..x path becomes one preferred path.
    // depL >= 0 turns this into the early-stopping access: climb only while
    // dep[y] > depL.
    inline void access(int x, int carry = 0) {
        int last = 0, y = x;
        while (y) {
            splay(y);
            ++g_climb;
            int oldr = ch[y][1];
            if (oldr && oldr != last) {
                N[oldr].clink = N[oldr].c; N[oldr].bclink = N[oldr].bc;
                N[y].vc += N[oldr].c; N[y].bvc += N[oldr].bc;
                N[oldr].lsum = N[oldr].sum; N[y].vsum += N[oldr].lsum;
            }
            if (last && last != oldr) {
                const int flushedC = N[last].upC;
                const bool flushed = (N[last].upC || N[last].upS);
                if (flushed) {
                    N[y].vc += N[last].upC; N[y].bvc += N[last].upC;
                    N[y].vsum += N[last].upS;
                    N[last].lsum += N[last].upS;
                    N[last].upC = 0; N[last].upS = 0;
                }
                int sub = N[last].clink, subb = N[last].bclink;
                if (flushed) { sub += flushedC; subb += flushedC; }
                N[y].vc -= sub; N[y].bvc -= subb;
                N[y].vsum -= N[last].lsum;
            }
            ch[y][1] = last;
            if (last) fa[last] = y;
            pull(y);
            if (last && sDfnNext && inSubTid(tidOf(N[last].lm), sDfnNext)) {
                ++g_stop;
                if (fa[y]) ++g_stopMid;
                N[last].upC += carry;
                N[last].upS += N[last].sum - N[last].lsum;
                return;
            }
            last = y; y = fa[y];
        }
        topRoot = last;
    }
    // Settle the bottom-up suffix of the preferred path whose splay root is x
    // (x must be the aux root; call splay(x)).  The walk stops at the first node
    // whose static T2 subtree still contains the next batch leaf (dfnNext), i.e.
    // at the first node that is not "complete" for this event.
    //
    // bdf[0..k) = dfns of the whole batch, ascending; t = index of the leaf just
    // inserted (so the current node's own interval starts with bdf[t]).
    // Batch counts are read off this array with two monotone pointers, because the
    // walked intervals are nested: O(1) amortised per settled node, no B/H flags.
    ll settlePath(int x, int dfnNext, const int* bdf, int k, int t) {
        ll res = 0;
        ll below = 0, bpath = 0;       // path-child totals: all leaves / batch leaves
        int L = t, R = t + 1;          // batch range [L,R) of the current node
        stk.clear();
        int cur = x;
        while (true) {
            while (cur) { stk.push_back(cur); cur = ch[cur][1]; }
            if (stk.empty()) break;
            cur = stk.back(); stk.pop_back();
            const int tid = tidOf(cur);
            if (dfnNext && ldf[tid] <= dfnNext && dfnNext <= rdf[tid]) break;  // not complete
            while (L > 0 && bdf[L-1] >= ldf[tid]) --L;        // intervals are nested
            while (R < k && bdf[R] <= rdf[tid]) ++R;
            const int bz = R - L;                             // batch leaves in sub(cur)
            if (N[cur].lf) {                                  // a leaf contributes nothing
                below = 1; bpath = bz;
                cur = ch[cur][0];
                continue;
            }
            const ll bvirt = bz - bpath;
            const ll hpath = below - bpath;
            const ll hvirt = (ll)N[cur].vc - bvirt;
            ++g_settled;
            if (g_dbg)
                fprintf(stderr, "   settle z=%d dep=%d below=%lld vir=%d "
                                "h=(%lld,%lld) b=(%lld,%lld) elen=%d add=%lld\n",
                        tid, dep[tid], below, N[cur].vc, hpath, hvirt, bpath, bvirt,
                        N[cur].elen, Phi(hpath, bvirt) + Phi(hvirt, bpath));
            res += Phi(hpath, bvirt) + Phi(hvirt, bpath);
            below += N[cur].vc;                               // no own leaf for a knot
            bpath = bz;
            cur = ch[cur][0];
        }
        return res;
    }
    // attach y (aux root) as a virtual child of p (p must be an aux root)
    // used leaves of the last batch become old (the shift is not needed: the
    // aggregate's own term only depends on the batch counts, see notes 16.56)
    void flushPend() {
        if (pend.empty()) return;
        int save = sDfnNext; sDfnNext = 0;
        for (int v : pend) {
            access(v);
            splay(v);
            N[v].nf = 0;
            pull(v);
        }
        sDfnNext = save;
        pend.clear();
    }
    inline void attachVirtual(int y, int p) {
        fa[y] = p;
        N[y].clink = N[y].c; N[y].bclink = N[y].bc;
        N[p].vc += N[y].c; N[p].bvc += N[y].bc;
        N[y].lsum = N[y].sum; N[p].vsum += N[y].lsum;
        pull(p);
    }
    // -----------------------------------------------------------------------
    // 16.31 (1): climb to the splay that hosts p -- O(1) test per splay, no
    // depth descent.  The splay containing `start` covers one contiguous chain;
    // N[root].lm is its top, so the covered leaves are the static T2 subtree of
    // N[root].lm = the dfn interval [ldf, rdf].  The next batch leaf's dfn inside
    // that interval means the chain already reaches above LCA(x, next).
    //
    // p can be inserted here only when it is a strict descendant of the
    // path-parent pp (dep[pp] < dep[p]).  When the dfn test fires but pp is below
    // p the chain is still too shallow: keep climbing.
    // -----------------------------------------------------------------------
    int findCover(int start, int depP, int dfnNext) {
        int y = start;
        int hops = 0;
        splay(y);
        for (;;) {
            int pp = fa[y];
            bool host = (pp == 0) || (depOf(pp) < depP);
            bool dfnHit = (dfnNext != 0) && inSubTid(tidOf(N[y].lm), dfnNext);
            lastCoverHops = hops;
            if (host) {
                if (dfnHit || dfnNext == 0 || g_ppStop || pp == 0) return y;
            } else if (dfnHit) {
                ++g_coverGuard;          // the dfn accept fired, but this splay can
                                         // not host p (p is above its path-parent)
            }
            splay(pp);
            ++g_climb; ++g_coverClimb; ++hops;
            int orr = ch[pp][1];                // pp's old preferred child
            if (orr && orr != y) {              // demote it to a virtual child
                N[orr].clink = N[orr].c; N[orr].bclink = N[orr].bc;
                N[orr].lsum = N[orr].sum;
                N[pp].vc += N[orr].c; N[pp].bvc += N[orr].bc;
                N[pp].vsum += N[orr].lsum;
            }
            if (y && y != orr) {                // promote y
                const int flushedC = N[y].upC;
                const bool flushed = (N[y].upC || N[y].upS);
                if (flushed) {
                    N[pp].vc += N[y].upC; N[pp].bvc += N[y].upC;
                    N[pp].vsum += N[y].upS;
                    N[y].lsum += N[y].upS;
                    N[y].upC = 0; N[y].upS = 0;
                }
                int sub = N[y].clink, subb = N[y].bclink;
                if (flushed) { sub += flushedC; subb += flushedC; }
                N[pp].vc -= sub; N[pp].bvc -= subb;
                N[pp].vsum -= N[y].lsum;
            }
            ch[pp][1] = y; fa[y] = pp;
            pull(pp);
            y = pp;
        }
    }
    // ordinary BST search keyed by static depth: a = in-order predecessor (the
    // deepest node shallower than p), b = in-order successor, last/dir = the
    // child slot p hangs in, found = p is already materialised (unreachable for
    // binary T2; kept as a proper branch).
    struct Slot { int a = 0, b = 0, last = 0, dir = 0, found = 0; };
    Slot slotOf(int auxroot, int depP) const {
        Slot s;
        s.last = auxroot;
        int cur = auxroot;
        while (cur) {
            s.last = cur;
            int d = depOf(cur);
            if (d < depP) { s.a = cur; s.dir = 1; cur = ch[cur][1]; }
            else if (d > depP) { s.b = cur; s.dir = 0; cur = ch[cur][0]; }
            else { s.found = cur; break; }
        }
        return s;
    }
};

// ===========================================================================
// 5. Struct3 -- one evolving S_u on top of LCT3
// ===========================================================================
struct Struct3 {
    T2Tree* t2 = nullptr;
    LCT3 lct;
    DfnSplay ord;
    int root = 0;                    // local handle of the structure root
    ll ans = 0;
    // diagnostics
    ll nIns = 0, nPresentHit = 0, nExtend = 0, nSplit = 0, nPrepend = 0, nSettled = 0;

    void init(T2Tree* t2_) {
        t2 = t2_;
        lct.init();
        lct.bindDep(t2->dep.data(), t2->ldfn.data(), t2->rdfn.data());
        ord.init();
        root = 0; ans = 0;
    }
    void reset() {
        // Nodes are dense handles 1..nNodes, so the next run's newNode() overwrites
        // every field it reuses.  No per-node clearing walk is needed.
        lct.reset();
        ord.reset();
        root = 0; ans = 0;
        nIns = nPresentHit = nExtend = nSplit = nPrepend = nSettled = 0;
    }
    inline int allocNode(int tid, bool isT2Leaf) {
        int x = lct.newNode(tid, isT2Leaf);
        ord.ensure(x);
        return x;
    }

    void start(int leafTid) {
        int x = allocNode(leafTid, true);
        root = x;
        ord.insert(t2->dfnOf[leafTid], x, 0, 0);
    }

    // Insert one batch leaf x of event u.
    //   xTid   = T2 leaf id; lNext = the next batch leaf's T2 id (0 if last)
    //   bdf[0..bk) = dfns of the whole batch in ascending order; bt = index of x
    //   elenCheck[0..1] = old elen[b] / (elen[p]+1+elen[b]) for the split check
    // Returns the contribution settled by this insertion.
    ll insertOne(int xTid, int lNext, bool earlyStop = true, int* elenCheck = 0,
                 bool oldProj = false, const int* bdf = 0, int bk = 0, int bt = 0) {
        T2Tree& T = *t2;
        int dfnx = T.dfnOf[xTid];
        int predNode = 0, succNode = 0, hook = 0, hookDir = 0;
        ord.find(dfnx, predNode, succNode, hook, hookDir);
        int predTid = predNode ? lct.tidOf(predNode) : 0;
        int succTid = succNode ? lct.tidOf(succNode) : 0;
        int p = 0;
        if (predTid) p = T.lca(xTid, predTid);
        if (succTid) { int c = T.lca(xTid, succTid); if (!p || T.dep[c] > T.dep[p]) p = c; }
        int depP = T.dep[p];
        int w = (predNode && T.inSub(p, T.dfnOf[predTid])) ? predNode : succNode;
        int xNode = 0;
        if (oldProj) {
            // ---- v3.0: climb to the root, then binary search the big splay ----
            lct.access(w);
            lct.splay(w);
            int a = 0, b = 0, cur = w, lastSearch = w, found = 0;
            while (cur) {
                lastSearch = cur;
                int d = lct.depOf(cur);
                if (d < depP) { a = cur; cur = lct.ch[cur][1]; }
                else if (d > depP) { b = cur; cur = lct.ch[cur][0]; }
                else { found = cur; break; }
            }
            lct.splay(lastSearch);
            if (found) { ++nPresentHit; ++g_presentHit; }
            if (a == 0) {
                // p lies above the current structure root: p becomes the new root
                ++nExtend; ++g_extend;
                lct.splay(root);
                int pNode = allocNode(p, false);
                lct.N[root].elen = T.dep[lct.tidOf(root)] - T.dep[p] - 1;
                lct.attachVirtual(root, pNode);
                xNode = allocNode(xTid, true);
                lct.N[xNode].elen = T.dep[xTid] - T.dep[p] - 1;
                lct.attachVirtual(xNode, pNode);
                root = pNode;
            } else {
                ++nSplit; ++g_split;
                int bp = found ? found : b;  // node directly below p on the path
                if (elenCheck) elenCheck[0] = lct.N[bp].elen;
                // detach bp from a (the edge a->bp is split at p)
                lct.splay(bp);
                int L = lct.ch[bp][0];
                lct.ch[bp][0] = 0; if (L) lct.fa[L] = 0;
                lct.pull(bp);
                lct.splay(a);
                int pNode = allocNode(p, false);
                lct.N[pNode].elen = T.dep[p] - lct.depOf(a) - 1;
                lct.N[bp].elen = lct.depOf(bp) - T.dep[p] - 1;
                lct.attachVirtual(bp, pNode);
                xNode = allocNode(xTid, true);
                lct.N[xNode].elen = T.dep[xTid] - T.dep[p] - 1;
                lct.attachVirtual(xNode, pNode);
                lct.attachVirtual(pNode, a);
                if (elenCheck) elenCheck[1] = lct.N[pNode].elen + 1 + lct.N[bp].elen;
            }
        } else {
            // -------------------------------------------------------------
            // 16.31 (1)+(2): find the splay that hosts p with one O(1) test per
            // splay (no descent), then an ORDINARY splay insert of p keyed by
            // static depth, arithmetic edge split, x attached as a virtual child.
            // -------------------------------------------------------------
            int dfnNext = lNext ? T.dfnOf[lNext] : 0;
            int auxroot = lct.findCover(w, depP, dfnNext);
            if (lct.fa[auxroot]) ++g_coverHasPP;
            if (g_dbg)
                fprintf(stderr, "ins x=%d dfn=%d dep=%d pred=%d succ=%d p=%d depP=%d w=%d "
                                "next=%d hops=%d root=%d par=%d\n",
                        xTid, dfnx, T.dep[xTid], predTid, succTid, p, depP, lct.tidOf(w), dfnNext,
                        lct.lastCoverHops, auxroot, lct.fa[auxroot] ? lct.fa[auxroot] : 0);
            if (lct.lastCoverHops == 0) ++g_coverFree;
            else {
                ++g_coverUp;
                if (lct.lastCoverHops > (int)g_coverMax) g_coverMax = lct.lastCoverHops;
            }
            LCT3::Slot sl = lct.slotOf(auxroot, depP);
            int par = lct.fa[auxroot];       // path-parent of the hosting splay
            if (sl.found) {
                // p is already materialised (impossible for binary T2; this is the
                // honest non-binary branch): hang x on it, add the count, done.
                ++nPresentHit; ++g_presentHit;
                lct.splay(sl.found);
                xNode = allocNode(xTid, true);
                lct.N[xNode].elen = T.dep[xTid] - lct.depOf(sl.found) - 1;
                lct.N[xNode].nf = 1; lct.pull(xNode);
                lct.attachVirtual(xNode, sl.found);
                lct.pend.push_back(xNode);
            } else {
                // --check: in the split/prepend cases the old edge a->b (or pp->b)
                // is cut at p, so elen[p]+1+elen[b] must reproduce the old elen[b].
                bool edgeSplit = (sl.a != 0) || (par != 0);
                if (elenCheck && edgeSplit) elenCheck[0] = lct.N[sl.b].elen;
                int pNode = allocNode(p, false);
                lct.ch[sl.last][sl.dir] = pNode; lct.fa[pNode] = sl.last;
                lct.pull(sl.last);
                lct.splay(pNode);            // p is the aux root; fa[p] == par
                // 16.60(2): pure structural insert; splay(p) already moved the
                // edge entry onto p (16.53(3)); copying b's entry would clobber it.
                if (sl.a) {                  // p strictly inside the covered chain
                    ++nSplit; ++g_split;
                    lct.N[pNode].elen = T.dep[p] - lct.depOf(sl.a) - 1;
                    lct.N[sl.b].elen = lct.depOf(sl.b) - T.dep[p] - 1;
                } else if (par) {            // p above the top: prepend to this path
                    ++nPrepend; ++g_prepend;
                    lct.N[pNode].elen = T.dep[p] - lct.depOf(par) - 1;
                    lct.N[sl.b].elen = lct.depOf(sl.b) - T.dep[p] - 1;
                } else {                     // p above the structure root: new root
                    ++nExtend; ++g_extend;
                    lct.N[sl.b].elen = lct.depOf(sl.b) - T.dep[p] - 1;
                    root = pNode;
                }
                if (elenCheck && edgeSplit)
                    elenCheck[1] = lct.N[pNode].elen + 1 + lct.N[sl.b].elen;
                // x hangs under p as a virtual child: O(1), no access
                xNode = allocNode(xTid, true);
                lct.N[xNode].elen = T.dep[xTid] - T.dep[p] - 1;
                lct.N[xNode].nf = 1; lct.pull(xNode);
                lct.attachVirtual(xNode, pNode);
                lct.pend.push_back(xNode);
            }
        }
        // one access, carrying this leaf; the stop parks the delta when it fires
        lct.sDfnNext = lNext ? T.dfnOf[lNext] : 0;
        lct.access(xNode, 1);
        ord.insert(dfnx, xNode, hook, hookDir);
        ++nIns;
        return 0;
    }
};

// ===========================================================================
// 6. pool
// ===========================================================================
struct Struct3Pool {
    T2Tree* t2 = nullptr;
    vector<Struct3*> freeList;
    int made = 0;
    void init(T2Tree* t2_) { t2 = t2_; freeList.clear(); made = 0; }
    Struct3* acquire() {
        if (freeList.empty()) {
            Struct3* s = new Struct3();
            s->init(t2);
            ++made;
            return s;
        }
        Struct3* s = freeList.back(); freeList.pop_back();
        s->reset();
        return s;
    }
    void release(Struct3* s) { freeList.push_back(s); }
};
// ---- end of v3core.hpp ----

// v3.cpp -- v3.3 driver: common-triplet solver on the "compressed edge = one number"
//           link-cut tree.  Reads the same stdin as newmethod/satt_triplet.cpp
//           (two Newick trees, T1 = sack tree, T2 = aggregation tree) and prints
//           one integer answer.
//
// Build:
//   g++ -O2 -std=gnu++17 -o final_triplet.exe final_triplet.cpp
//   -DV3ROT adds the rotation counter (cost proxy) to the stderr line.
//
// Modes:
//   (default)   answer only
//   --nostop    disable the early-stopping access (for A/B)
//   --ref       additionally compute the same per-event formula with an O(N L)
//               naive pass over T2 and refuse to answer if the two disagree
//   --check     assert the elen (compressed edge length) invariants / closure
//   --check2    assert, after every event, the single-count aggregates: every aux
//               root's c == #structure leaves in its T2 subtree, lm == leftmost,
//               and every node's vc == sum of its virtual children's c
//   --oldproj   use the pre-16.30 projection location (access(w) to the root +
//               depth binary search) -- A/B against the new one
//   --ppstop    A/B: stop the projection search on the path-parent test alone
//   --trace     per-event got vs the naive reference
//   --dumpev=U  dump the settlement of T1 event U (debug)
//   --quiet     no stderr
//
#include <chrono>

static bool gNoStop = false;     // --nostop
static bool gQuiet  = false;     // --quiet
static bool gCheck  = false;     // --check
static bool gOldProj = false;    // --oldproj (v3.0 projection location, A/B)
static bool gTrace  = false;     // --trace (per-event got vs naive reference)
static bool gCheck2 = false;     // --check2 (single-count aggregate invariants)

// ---------------------------------------------------------------------------
// T1: leaf counts + heavy child (same rule as v2fast.cpp: heavy = larger half,
// ties -> lc)
// ---------------------------------------------------------------------------
struct T1Data {
    int m = 0, root = 0, n = 0;
    vector<int> lc, rc, par, lf, heavy;
    vector<char> isLeaf;
    vector<int> dfn;
};

static T1Data prepT1(const ParsedTree& t) {
    T1Data a;
    a.m = t.nodes(); a.root = t.root;
    a.lc = t.lc; a.rc = t.rc;
    a.par.assign(a.m + 1, 0);
    a.isLeaf.assign(a.m + 1, 0);
    a.lf.assign(a.m + 1, 0);
    a.heavy.assign(a.m + 1, 0);
    a.dfn.assign(a.m + 1, 0);
    for (int v = 1; v <= a.m; ++v) if (!a.lc[v]) a.isLeaf[v] = 1;
    vector<int> stk; stk.push_back(a.root);
    int timer = 0;
    while (!stk.empty()) {
        int u = stk.back(); stk.pop_back();
        a.dfn[++timer] = u;
        if (a.lc[u]) { a.par[a.lc[u]] = u; a.par[a.rc[u]] = u; stk.push_back(a.rc[u]); stk.push_back(a.lc[u]); }
    }
    for (int i = a.m; i >= 1; --i) {
        int u = a.dfn[i];
        if (a.isLeaf[u]) { a.lf[u] = 1; a.heavy[u] = 0; continue; }
        int x = a.lc[u], y = a.rc[u];
        a.lf[u] = a.lf[x] + a.lf[y];
        a.heavy[u] = (a.lf[x] >= a.lf[y]) ? x : y;
    }
    for (int v = 1; v <= a.m; ++v) if (a.isLeaf[v]) ++a.n;
    return a;
}

// ---------------------------------------------------------------------------
// naive per-event reference for the SAME formula, only for small n.
//   sum over internal T2 nodes w of  C2(h1)b2 + C2(h2)b1 + C2(b2)h1 + C2(b1)h2
// where hi/bi = #H / #B leaves below the i-th T2 child of w.
// ---------------------------------------------------------------------------
struct NaiveRef {
    const T2Tree* t2 = nullptr;
    vector<int> nhc, nbc;
    vector<char> hm, bm;
    vector<int> touched;
    void init(const T2Tree* t2_) {
        t2 = t2_;
        nhc.assign(t2_->N + 1, 0);
        nbc.assign(t2_->N + 1, 0);
        hm.assign(t2_->N + 1, 0);
        bm.assign(t2_->N + 1, 0);
    }
    static inline ll C2(ll x) { return x * (x - 1) / 2; }
    ll event(const vector<int>& H, const vector<int>& B) {
        const T2Tree& T = *t2;
        for (int x : H) hm[x] = 1;
        for (int x : B) bm[x] = 1;
        // the parser creates children before parents, so ascending id order is a
        // valid bottom-up order
        for (int v = 1; v <= T.N; ++v) {
            if (!T.lc[v]) { nhc[v] = hm[v]; nbc[v] = bm[v]; }
            else { nhc[v] = nhc[T.lc[v]] + nhc[T.rc[v]]; nbc[v] = nbc[T.lc[v]] + nbc[T.rc[v]]; }
        }
        ll s = 0;
        for (int v = 1; v <= T.N; ++v) {
            if (!T.lc[v]) continue;
            int c1 = T.lc[v], c2 = T.rc[v];
            ll h1 = nhc[c1], h2 = nhc[c2], b1 = nbc[c1], b2 = nbc[c2];
            s += C2(h1) * b2 + C2(h2) * b1 + C2(b2) * h1 + C2(b1) * h2;
        }
        for (int x : H) hm[x] = 0;
        for (int x : B) bm[x] = 0;
        return s;
    }
};

// ---------------------------------------------------------------------------
// --check2: after an event every structure leaf is counted exactly once, so for
// every aux root r (fa[r] not a splay parent, or 0):
//   (a) N[r].c == #active leaves in the static T2 subtree of top = leftmost(r)
//   (b) N[r].lm == top
// and for every structure node z:
//   (c) N[z].vc == sum of N[y].c over the aux roots y whose path-parent is z
// Independent of the structure's own bookkeeping (computed from the static T2
// parent chain and from the fa pointers).
// ---------------------------------------------------------------------------
static long long gAggBad = 0;
static void checkAggregates(Struct3* sh, const T2Tree& t2, const vector<int>& active) {
    if (t2.N > 4000) return;
    static vector<int> cnt, stamp, vsum;
    static int st = 0;
    if ((int)cnt.size() < t2.N + 1) {
        cnt.assign(t2.N + 1, 0); stamp.assign(t2.N + 1, 0); vsum.assign(t2.N + 1, 0);
        st = 0;
    }
    ++st;
    for (int x : active)
        for (int v = x; v && stamp[v] != st; v = t2.par[v]) { stamp[v] = st; cnt[v] = 0; }
    for (int x : active)
        for (int v = x; v && stamp[v] == st; v = t2.par[v]) ++cnt[v];
    const int nn = sh->lct.nNodes;
    for (int v = 1; v <= nn; ++v) {
        int f = sh->lct.fa[v];
        bool auxroot = (f == 0) || (sh->lct.ch[f][0] != v && sh->lct.ch[f][1] != v);
        if (!auxroot) continue;
        int top = v;                              // leftmost node = top of the path
        while (sh->lct.ch[top][0]) top = sh->lct.ch[top][0];
        const int topTid = sh->lct.tidOf(top);
        if (sh->lct.N[v].lm != top) {
            if (gAggBad < 5)
                fprintf(stderr, "LM BUG splayroot=%d lm=%d(true %d)\n",
                        v, sh->lct.N[v].lm, top);
            ++gAggBad;
        }
        if (sh->lct.N[v].c != cnt[topTid]) {
            if (gAggBad < 5)
                fprintf(stderr, "CNT BUG splayroot=%d top=%d dep=%d c=%d(true %d) fa=%d\n",
                        v, top, t2.dep[topTid], sh->lct.N[v].c, cnt[topTid], f);
            ++gAggBad;
        }
    }
    for (int v = 1; v <= nn; ++v) vsum[v] = 0;
    for (int y = 1; y <= nn; ++y) {
        int f = sh->lct.fa[y];
        if (!f) continue;
        if (sh->lct.ch[f][0] != y && sh->lct.ch[f][1] != y) vsum[f] += sh->lct.N[y].c;
    }
    for (int v = 1; v <= nn; ++v) {
        if (sh->lct.N[v].vc != vsum[v]) {
            if (gAggBad < 5)
                fprintf(stderr, "VC BUG node=%d vc=%d(true %d) fa=%d\n",
                        v, sh->lct.N[v].vc, vsum[v], sh->lct.fa[v]);
            ++gAggBad;
        }
    }
}

int main(int argc, char** argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    bool useRef = false;
    int dbgU = -1;
    for (int i = 1; i < argc; ++i) {
        string s = argv[i];
        if (s == "--nostop") gNoStop = true;
        else if (s == "--quiet") gQuiet = true;
        else if (s == "--ref") useRef = true;
        else if (s == "--check") gCheck = true;
        else if (s == "--oldproj") gOldProj = true;
        else if (s == "--ppstop") g_ppStop = true;
        else if (s == "--trace") gTrace = true;
        else if (s == "--check2") gCheck2 = true;
        else if (s.rfind("--dumpev=", 0) == 0) dbgU = atoi(s.c_str() + 9);
    }
    string data((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());
    if (data.empty()) { printf("0\n"); return 0; }
    size_t pos = 0;
    ParsedTree A1 = parseNewick(data, pos);
    ParsedTree B2 = parseNewick(data, pos);
    if (A1.n == 0 || A1.n != B2.n) { printf("0\n"); return 0; }
    if (A1.n < 3) { printf("0\n"); return 0; }

    auto tStart = chrono::steady_clock::now();
    T1Data t1 = prepT1(A1);
    T2Tree t2;
    t2.build(B2);
    B2.buildLeafMap();
    if (t2.n != A1.n) { fprintf(stderr, "FATAL: T2 leaves %d != T1 leaves %d\n", t2.n, A1.n); return 2; }

    vector<int> t2leaf(t1.m + 1, 0);
    for (int u = 1; u <= t1.m; ++u) if (t1.isLeaf[u]) {
        auto it = B2.leafMap.find(A1.lab[u]);
        if (it == B2.leafMap.end()) {
            fprintf(stderr, "FATAL: leaf %.*s not in T2\n", (int)A1.lab[u].size(), A1.lab[u].data());
            return 2;
        }
        int v = it->second;
        if (t2.lc[v]) { fprintf(stderr, "FATAL: T1 leaf maps to T2 internal\n"); return 2; }
        t2leaf[u] = v;
    }
    // The parsed copies are no longer needed after t1/t2 have copied their arrays
    // and all leaf labels have been matched.
    B2.leafMap.clear(); B2.leafMap.rehash(0);
    vector<string_view>().swap(B2.lab);
    vector<int>().swap(B2.lc); vector<int>().swap(B2.rc);
    vector<string_view>().swap(A1.lab);
    vector<int>().swap(A1.lc); vector<int>().swap(A1.rc);
    string().swap(data);
    auto tPrep = chrono::steady_clock::now();

    Struct3Pool pool;
    pool.init(&t2);
    NaiveRef ref;
    if (useRef) ref.init(&t2);

    vector<int> batch, bstk, active, bnode, batchDfn;
    ll answer = 0, answerRef = 0;
    double tIns = 0, tFlip = 0;
    ll events = 0, sumK = 0; ll nClosureChecked = 0, nClosureBad = 0;

    struct Frame { int u; int stage; Struct3* sh; };
    vector<Frame> fs;
    fs.push_back({t1.root, 0, nullptr});
    Struct3* ret = nullptr;

    while (!fs.empty()) {
        Frame& f = fs.back();
        int u = f.u;
        g_dbg = (u == dbgU);
        if (t1.isLeaf[u]) {
            Struct3* s = pool.acquire();
            s->start(t2leaf[u]);
            ret = s;
            fs.pop_back();
            continue;
        }
        if (f.stage == 0) {
            f.stage = 1;
            fs.push_back({t1.heavy[u], 0, nullptr});
            continue;
        }
        if (f.stage == 1) {
            f.sh = ret;
            f.stage = 2;
            int light = (t1.heavy[u] == t1.lc[u]) ? t1.rc[u] : t1.lc[u];
            fs.push_back({light, 0, nullptr});
            continue;
        }
        Struct3* sh = f.sh;
        Struct3* sl = ret;
        // batch = the leaves of sl in ascending T2 dfn order, straight out of
        // sl's own ordered set (no sort: heuristic merge of two virtual trees)
        batch.clear();
        sl->ord.inorder(batch);
        int k = (int)batch.size();
        for (int& v : batch) v = t2.leafOf[v];
        batchDfn.clear();
        batchDfn.reserve(k);
        for (int v : batch) batchDfn.push_back(t2.dfnOf[v]);
        ++events; sumK += k;
        ll evRef = 0;
        if (useRef) {
            active.clear();
            sh->ord.inorder(active);
            for (int& v : active) v = t2.leafOf[v];
            evRef = ref.event(active, batch);
            answerRef += evRef;
        }
        // --check (small n): the compressed-edge numbers must account for exactly
        // the suppressed T2 nodes, i.e. sum_{x in structure} (1 + elen[x]) plus the
        // root's depth is the size of the T2 closure of the structure's leaves.
        ll closureCheck = -1; ll closure = 0, comp = 0;
        auto a0 = chrono::steady_clock::now();
        sh->ans = 0;
        ll elenBad = 0;
        sh->lct.flushPend();
        sl->lct.flushPend();
        for (int bi = 0; bi < k; ++bi) {
            int nxt = (bi + 1 < k) ? batch[bi + 1] : 0;
            int ec[2] = {0,0};
            sh->insertOne(batch[bi], nxt, !gNoStop, gCheck ? ec : nullptr, gOldProj,
                          batchDfn.data(), k, bi);
            if (gCheck && ec[1] != ec[0]) ++elenBad;
        }
        // the batch's answer: the top splay root's sum
        if (sh->lct.topRoot) sh->ans = sh->lct.N[sh->lct.topRoot].sum;
        if (gCheck2) {
            active.clear();
            sh->ord.inorder(active);
            for (int& v : active) v = t2.leafOf[v];
            checkAggregates(sh, t2, active);
        }
        auto a1 = chrono::steady_clock::now();
        if (gCheck && A1.n <= 512) {
            // structure now == V(H u B); validate the compressed-edge numbers
            active.clear();
            sh->ord.inorder(active);
            for (int& v : active) v = t2.leafOf[v];
            static vector<int> stamp; static int st = 0;
            if ((int)stamp.size() < t2.N + 1) stamp.assign(t2.N + 1, 0);
            ++st;
            for (int x : active)
                for (int v = x; v && stamp[v] != st; v = t2.par[v]) { stamp[v] = st; ++closure; }
            for (int x = 1; x <= sh->lct.nNodes; ++x) comp += 1 + sh->lct.N[x].elen;
            closureCheck = closure - (comp + t2.dep[sh->lct.tidOf(sh->root)]);
        }
        auto a2 = chrono::steady_clock::now();
        if (gTrace)
            fprintf(stderr, "ev u=%d k=%d got=%lld ref=%lld %s\n",
                    u, k, sh->ans, evRef, (useRef && sh->ans != evRef) ? "MISMATCH" : "");
        if (gCheck && elenBad)
            fprintf(stderr, "ELEN BUG: %lld split(s) broke elen[p]+1+elen[b] == old elen[b] (event %d)\n",
                    elenBad, u);
        if (closureCheck != -1) {
            ++nClosureChecked;
            if (closureCheck != 0) {
                ++nClosureBad;
                if (nClosureBad <= 2) {
                    fprintf(stderr, "COMPRESSED EDGE BUG: closure - (comp+dep(root)) = %lld at event %d "
                                    "[closure=%lld comp=%lld depRoot=%d nUsed=%d H=%d B=%d]\n",
                            closureCheck, u, closure, comp, t2.dep[sh->lct.tidOf(sh->root)],
                            sh->lct.nNodes, (int)active.size(), (int)batch.size());
                    int shown = 0;
                    for (int x = 1; x <= sh->lct.nNodes; ++x) {
                        if (shown++ < 12)
                            fprintf(stderr, "   node %d tid=%d dep=%d elen=%d lf=%d el=%d\n",
                                    x, sh->lct.N[x].tid, t2.dep[sh->lct.N[x].tid],
                                    sh->lct.N[x].elen, (int)sh->lct.N[x].lf,
                                    t2.lc[sh->lct.N[x].tid] ? 1 : 0);
                    }
                }
            }
        }
        tIns += chrono::duration<double, milli>(a1 - a0).count();
        tFlip += chrono::duration<double, milli>(a2 - a1).count();
        answer += sh->ans;
        pool.release(sl);
        ret = sh;
        fs.pop_back();
    }
    auto tEnd = chrono::steady_clock::now();
    double msPrep = chrono::duration<double, milli>(tPrep - tStart).count();
    double msSack = chrono::duration<double, milli>(tEnd - tPrep).count();

    printf("%lld\n", answer);
    if (!gQuiet) {
        char rotbuf[32] = "";
#ifdef V3ROT
        snprintf(rotbuf, sizeof rotbuf, " rot=%lld", g_rot);
#endif
        fprintf(stderr, "n=%d T1=%d T2=%d events=%lld sumK=%lld prep=%.2fms sack=%.2fms "
                        "ins=%.1fms check2=%.1fms pool=%d climb=%lld stop=%lld "
                        "split=%lld prepend=%lld extend=%lld settled=%lld pHit=%lld "
                        "coverFree=%lld coverUp=%lld coverClimb=%lld coverMax=%lld "
                        "coverHasPP=%lld coverGuard=%lld stopMid=%lld forceTop=%lld%s%s%s\n",
                A1.n, t1.m, t2.N, events, sumK, msPrep, msSack, tIns, tFlip, pool.made,
                g_climb, g_stop, g_split, g_prepend, g_extend, g_settled, g_presentHit,
                g_coverFree, g_coverUp, g_coverClimb, g_coverMax, g_coverHasPP, g_coverGuard,
                g_stopMid, g_forceTop, rotbuf,
                gNoStop ? " (nostop)" : "", gOldProj ? " (oldproj)" : "");
    }
    if (useRef) {
        fprintf(stderr, "ref=%lld decorDiff=%lld\n", answerRef, answer - answerRef);
        if (answerRef != answer) { fprintf(stderr, "MISMATCH vs naive reference\n"); return 3; }
    }
    if (gCheck2)
        fprintf(stderr, "CHECK2: aggregate invariant failures %lld\n", gAggBad);
    if (gCheck)
        fprintf(stderr, "CHECK: compressed-edge closure tests %lld, failures %lld\n",
                nClosureChecked, nClosureBad);
    return 0;
}
