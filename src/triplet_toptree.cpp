#include <bits/stdc++.h>
using namespace std;

using ll = long long;

static inline ll C2(ll x) { return x * (x - 1) / 2; }
static inline bool spaceCh(char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; }

struct Tree {
    vector<int> lc, rc, par, sz, heavy, dep, tp, dfn;
    vector<string> label;
    unordered_map<string, int> leafMap;
    int root = 0;

    int nodes() const { return (int)lc.size() - 1; }
};

static Tree parseTree(const string& s, size_t& pos) {
    Tree t;
    t.lc.push_back(0);
    t.rc.push_back(0);
    t.label.push_back("");
    vector<int> st;
    const size_t n = s.size();
    while (pos < n) {
        char c = s[pos];
        if (spaceCh(c) || c == '(' || c == ',') { ++pos; continue; }
        if (c == ')') {
            ++pos;
            if (st.size() < 2) { cerr << "Malformed Newick\n"; exit(2); }
            int r = st.back(); st.pop_back();
            int l = st.back(); st.pop_back();
            int u = (int)t.lc.size();
            t.lc.push_back(l); t.rc.push_back(r); t.label.push_back("");
            st.push_back(u);
            while (pos < n && !spaceCh(s[pos]) && s[pos] != ',' && s[pos] != ')' &&
                   s[pos] != ';' && s[pos] != ':') ++pos;
            while (pos < n && spaceCh(s[pos])) ++pos;
            if (pos < n && s[pos] == ':') {
                ++pos;
                while (pos < n && s[pos] != ',' && s[pos] != ')' && s[pos] != ';') ++pos;
            }
            continue;
        }
        if (c == ';') { ++pos; break; }
        if (c == ':') {
            ++pos;
            while (pos < n && s[pos] != ',' && s[pos] != ')' && s[pos] != ';') ++pos;
            continue;
        }
        size_t p0 = pos;
        while (pos < n && !spaceCh(s[pos]) && s[pos] != '(' && s[pos] != ')' &&
               s[pos] != ',' && s[pos] != ':' && s[pos] != ';') ++pos;
        string name = s.substr(p0, pos - p0);
        int u = (int)t.lc.size();
        t.lc.push_back(0); t.rc.push_back(0); t.label.push_back(name);
        t.leafMap[name] = u;
        st.push_back(u);
        while (pos < n && spaceCh(s[pos])) ++pos;
        if (pos < n && s[pos] == ':') {
            ++pos;
            while (pos < n && s[pos] != ',' && s[pos] != ')' && s[pos] != ';') ++pos;
        }
    }
    if (st.size() != 1) { cerr << "Malformed Newick root\n"; exit(2); }
    t.root = st[0];
    return t;
}

static void buildParentsOrder(Tree& t) {
    int m = t.nodes();
    t.par.assign(m + 1, 0);
    t.dep.assign(m + 1, 0);
    t.sz.assign(m + 1, 0);
    t.heavy.assign(m + 1, 0);
    t.tp.assign(m + 1, 0);
    t.dfn.assign(m + 1, 0);
    vector<int> order;
    order.reserve(m);
    vector<int> stk{t.root};
    while (!stk.empty()) {
        int u = stk.back(); stk.pop_back();
        order.push_back(u);
        if (t.lc[u]) {
            t.par[t.lc[u]] = u;
            t.par[t.rc[u]] = u;
            t.dep[t.lc[u]] = t.dep[u] + 1;
            t.dep[t.rc[u]] = t.dep[u] + 1;
            stk.push_back(t.rc[u]);
            stk.push_back(t.lc[u]);
        }
    }
    for (int i = (int)order.size() - 1; i >= 0; --i) {
        int u = order[i];
        if (!t.lc[u]) t.sz[u] = 1;
        else {
            t.sz[u] = t.sz[t.lc[u]] + t.sz[t.rc[u]] + 1;
            t.heavy[u] = (t.sz[t.lc[u]] >= t.sz[t.rc[u]]) ? t.lc[u] : t.rc[u];
        }
    }
    stk.push_back(t.root);
    t.tp[t.root] = t.root;
    while (!stk.empty()) {
        int u = stk.back(); stk.pop_back();
        if (t.lc[u]) {
            int h = t.heavy[u];
            int o = (h == t.lc[u]) ? t.rc[u] : t.lc[u];
            t.tp[h] = t.tp[u];
            t.tp[o] = o;
            stk.push_back(o);
            stk.push_back(h);
        }
    }
}

static inline ll localCross(ll aH, ll bH, ll aL, ll bL) {
    return C2(aH) * bL + C2(bH) * aL + aH * C2(bL) + bH * C2(aL);
}

enum TType { RAW = 0, SIDE_WRAP = 1, SIDE_MERGE = 2, RAKE = 3, COMPRESS = 4 };

struct Skeleton {
    vector<int> typ, ca, cb, cp, dep, len, wt;
    int root = 0, H = 0;
    vector<int> rawBase, chainRoot;

    int addNode(int type, int a, int b, int l, int w) {
        int id = (int)typ.size();
        typ.push_back(type); ca.push_back(a); cb.push_back(b); cp.push_back(0);
        len.push_back(l); wt.push_back(w); dep.push_back(0);
        if (a) { cp[a] = id; dep[id] = max(dep[id], dep[a] + 1); }
        if (b) { cp[b] = id; dep[id] = max(dep[id], dep[b] + 1); }
        return id;
    }

    static int splitWeight(const vector<ll>& pref, int l, int r) {
        ll total = pref[r + 1] - pref[l];
        int lo = l, hi = r - 1, k = l;
        while (lo <= hi) {
            int mid = (lo + hi) >> 1;
            if (pref[mid + 1] - pref[l] <= total / 2) { k = mid; lo = mid + 1; }
            else hi = mid - 1;
        }
        return k;
    }

    int makeRaw() { return addNode(RAW, 0, 0, 1, 1); }
    int makeSideWrap(int a) { return addNode(SIDE_WRAP, a, 0, 0, wt[a]); }
    int makeSideMerge(int a, int b) { return addNode(SIDE_MERGE, a, b, 0, wt[a] + wt[b]); }
    int makeRake(int a, int b) { return addNode(RAKE, a, b, len[a], wt[a] + wt[b]); }
    int makeCompress(int a, int b) { return addNode(COMPRESS, a, b, len[a] + len[b], wt[a] + wt[b]); }

    int sideRange(const vector<int>& v, const vector<ll>& pref, int l, int r) {
        assert(l >= 0 && l <= r && r < (int)v.size());
        if (l == r) return v[l];
        int k = splitWeight(pref, l, r);
        int a = sideRange(v, pref, l, k);
        int b = sideRange(v, pref, k + 1, r);
        return makeSideMerge(a, b);
    }

    int compressRange(const vector<int>& v, const vector<ll>& pref, int l, int r) {
        assert(l >= 0 && l <= r && r < (int)v.size());
        if (l == r) return v[l];
        int k = splitWeight(pref, l, r);
        int a = compressRange(v, pref, l, k);
        int b = compressRange(v, pref, k + 1, r);
        return makeCompress(a, b);
    }

    void build(const Tree& b) {
        typ.assign(1, -1); ca.assign(1, 0); cb.assign(1, 0); cp.assign(1, 0);
        dep.assign(1, 0); len.assign(1, 0); wt.assign(1, 0);
        int n = b.nodes();
        rawBase.assign(n + 1, 0);
        chainRoot.assign(n + 1, 0);
        vector<vector<int>> chains;
        vector<int> heads;
        for (int v = 1; v <= n; ++v)
            if (v == b.root || b.heavy[b.par[v]] != v) heads.push_back(v);
        sort(heads.begin(), heads.end(), [&](int x, int y) { return b.dep[x] > b.dep[y]; });
        for (int h : heads) {
            vector<int> ch;
            for (int u = h; u; u = b.heavy[u]) ch.push_back(u);
            chains.push_back(move(ch));
        }

        for (const auto& ch : chains) {
            int m = (int)ch.size();
            vector<int> items(m);
            vector<ll> pref(m + 1, 0);
            for (int i = 0; i < m; ++i) {
                int v = ch[i];
                int raw = makeRaw();
                rawBase[v] = raw;
                int cur = raw;
                vector<int> sideItems;
                for (int c : {b.lc[v], b.rc[v]}) {
                    if (!c || c == b.heavy[v]) continue;
                    if (!chainRoot[c]) { cerr << "Light chain order error\n"; exit(2); }
                    sideItems.push_back(makeSideWrap(chainRoot[c]));
                }
                if (!sideItems.empty()) {
                    vector<ll> sidePref(sideItems.size() + 1, 0);
                    for (size_t j = 0; j < sideItems.size(); ++j)
                        sidePref[j + 1] = sidePref[j] + wt[sideItems[j]];
                    int sideGroup = sideRange(sideItems, sidePref, 0, (int)sideItems.size() - 1);
                    cur = makeRake(raw, sideGroup);
                }
                items[i] = cur;
                pref[i + 1] = pref[i] + wt[cur];
            }
            int cr = compressRange(items, pref, 0, m - 1);
            chainRoot[ch[0]] = cr;
            if (ch[0] == b.root) root = cr;
            if (wt[cr] != b.sz[ch[0]]) { cerr << "Skeleton owned-size error\n"; exit(2); }
        }
        if (!root || cp[root]) { cerr << "Skeleton root error\n"; exit(2); }
        H = dep[root];
    }
};

struct State {
    ll cnt = 0, A = 0, Q = 0, B = 0, D = 0;
};

struct Cross {
    ll X = 0, U = 0, V = 0;
};

struct CrossResult {
    int root = 0;
    State us;
    Cross c;
    ll bh = 0, bl = 0;
};

template<class F>
static Cross makeCross(F r) {
    Cross c;
    c.X = r(0, 0);
    c.U = r(1, 0) - c.X;
    c.V = r(0, 1) - c.X;
    return c;
}

struct Solver {
    const Skeleton& sk;
    struct Node { int l = 0, r = 0, sid = 0; State s; };
    vector<Node> pool;
    ll overlapCalls = 0;

    explicit Solver(const Skeleton& s) : sk(s) { pool.emplace_back(); }

    State flowState(State s, int sid, ll x) const {
        ll len = sk.len[sid];
        s.Q += x * s.A + C2(x) * len;
        s.A += x * len;
        return s;
    }

    State getState(int sid, int p) const {
        assert(!p || pool[p].sid == sid);
        return p ? pool[p].s : State{};
    }

    State combineState(int sid, const State& l, const State& r) const {
        State z;
        switch (sk.typ[sid]) {
            case RAW:
                z.cnt = l.cnt + r.cnt;
                z.B = l.B + r.B;
                z.D = C2(z.B);
                return z;
            case SIDE_WRAP: {
                const State& c = sk.ca[sid] ? l : r;
                z.cnt = c.cnt;
                return z;
            }
            case SIDE_MERGE:
                z.cnt = l.cnt + r.cnt;
                return z;
            case RAKE: {
                z = l;
                ll s = r.cnt;
                z.cnt += s;
                z.D += l.B * s + C2(s);
                z.B += s;
                return z;
            }
            case COMPRESS: {
                State a = flowState(l, sk.ca[sid], r.cnt);
                z.cnt = l.cnt + r.cnt;
                z.A = a.A + r.A;
                z.Q = a.Q + r.Q;
                z.B = a.B + r.B;
                z.D = a.D + r.D;
                return z;
            }
        }
        return z;
    }

    int newSparse(int sid, int l, int r, const State& s) {
        pool.push_back({l, r, sid, s});
        return (int)pool.size() - 1;
    }

    int makeSingleton(int baseTemplate) {
        vector<int> path;
        for (int t = baseTemplate; t; t = sk.cp[t]) path.push_back(t);
        int sp = 0;
        for (int t : path) {
            if (!sp) {
                State s; s.cnt = 1; s.B = 1;
                sp = newSparse(t, 0, 0, s);
            } else {
                int csid = pool[sp].sid;
                bool left = (sk.ca[t] == csid);
                bool right = (sk.cb[t] == csid);
                if (!left && !right) { cerr << "Non-path parent in singleton\n"; exit(2); }
                State l = left ? pool[sp].s : State{};
                State r = right ? pool[sp].s : State{};
                State us = combineState(t, l, r);
                sp = newSparse(t, left ? sp : 0, right ? sp : 0, us);
            }
        }
        return sp;
    }

    static inline ll evalCross(const CrossResult& r, ll x, ll y) {
        return r.c.X + r.c.U * x + r.bl * C2(x) + r.c.V * y + r.bh * C2(y);
    }

    CrossResult merge(int p, int q, int sid) {
        if ((p && pool[p].sid != sid) || (q && pool[q].sid != sid)) {
            cerr << "Sparse/template mismatch\n"; exit(2);
        }
        State hs = getState(sid, p), ls = getState(sid, q);
        if (!p || !q) {
            int out = p ? p : q;
            State us = p ? hs : ls;
            Cross c;
            if (!p && !q) {
                c = makeCross([](ll, ll) { return 0LL; });
            } else if (!p) {
                c = makeCross([&](ll x, ll) { return ls.D * x + ls.B * C2(x); });
            } else {
                c = makeCross([&](ll, ll y) { return hs.D * y + hs.B * C2(y); });
            }
            return {out, us, c, hs.B, ls.B};
        }

        ++overlapCalls;
        int ca = sk.ca[sid], cb = sk.cb[sid];
        int pl = pool[p].l, pr = pool[p].r;
        int ql = pool[q].l, qr = pool[q].r;

        State hL = ca ? getState(ca, pl) : State{};
        State lL = ca ? getState(ca, ql) : State{};
        State hR = cb ? getState(cb, pr) : State{};
        State lR = cb ? getState(cb, qr) : State{};

        CrossResult L, R;
        if (ca) L = merge(pl, ql, ca);
        if (cb) R = merge(pr, qr, cb);

        State us;
        if (sk.typ[sid] == RAW) us = combineState(sid, hs, ls);
        else us = combineState(sid, L.us, R.us);
        pool[p].l = L.root;
        pool[p].r = R.root;
        pool[p].s = us;

        Cross c;
        if (sk.typ[sid] == RAW) {
            c = makeCross([&](ll x, ll y) {
                State a = flowState(hs, sid, x);
                State b = flowState(ls, sid, y);
                return localCross(a.A, a.B, b.A, b.B);
            });
        } else if (sk.typ[sid] == COMPRESS) {
            c = makeCross([&](ll x, ll y) {
                return evalCross(L, x + hR.cnt, y + lR.cnt) + evalCross(R, x, y);
            });
        } else if (sk.typ[sid] == RAKE) {
            c = makeCross([&](ll x, ll y) {
                State aH = flowState(hL, ca, x);
                State aL = flowState(lL, ca, y);
                ll sH = hR.cnt, sL = lR.cnt;
                ll delta = localCross(aH.A, aH.B + sH, aL.A, aL.B + sL)
                         - localCross(aH.A, aH.B, aL.A, aL.B);
                return evalCross(L, x, y) + evalCross(R, 0, 0) + delta;
            });
        } else {
            c = makeCross([&](ll, ll) {
                ll value = 0;
                if (ca) value += evalCross(L, 0, 0);
                if (cb) value += evalCross(R, 0, 0);
                return value;
            });
        }
        return {p, us, c, hs.B, ls.B};
    }
};

int main(int argc, char** argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    bool stats = false;
    for (int i = 1; i < argc; ++i) if (string(argv[i]) == "--stats") stats = true;

    string data((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());
    if (data.empty()) { printf("0\n"); return 0; }
    size_t pos = 0;
    Tree A = parseTree(data, pos);
    Tree B = parseTree(data, pos);
    buildParentsOrder(A);
    buildParentsOrder(B);
    if (A.leafMap.size() != B.leafMap.size() || A.leafMap.empty()) {
        printf("0\n");
        return 0;
    }

    Skeleton sk;
    sk.build(B);
    Solver solver(sk);

    vector<int> comp(A.nodes() + 1, 0);
    ll answer = 0;
    for (int u = 1; u <= A.nodes(); ++u) {
        if (!A.lc[u]) {
            auto it = B.leafMap.find(A.label[u]);
            if (it == B.leafMap.end()) { cerr << "Label missing from T2\n"; return 2; }
            int leafB = it->second;
            comp[u] = solver.makeSingleton(sk.rawBase[leafB]);
        } else {
            CrossResult r = solver.merge(comp[A.lc[u]], comp[A.rc[u]], sk.root);
            answer += r.c.X;
            comp[u] = r.root;
        }
    }

    printf("%lld\n", answer);
    if (stats) {
        fprintf(stderr, "template=%zu depth=%d sparse_nodes=%zu overlap=%lld pool_bytes~=%llu\n",
                sk.typ.size() - 1, sk.H, solver.pool.size() - 1, solver.overlapCalls,
                (unsigned long long)((solver.pool.size() - 1) * sizeof(Solver::Node)));
    }
    return 0;
}
