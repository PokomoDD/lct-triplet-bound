# Reading Guide to the Research Notes (`notes/`)

The four Chinese-language research notes in this directory come from the research workspace with **all original line numbers and
line counts preserved**, plus an author-requested append-only Section 9 in `PROJECT_NOTES.md`. For privacy on this public GitHub
repository, local absolute filesystem paths are redacted **in-line** (never adding or removing lines in note files):
- `PROJECT_NOTES_ASTRA.md` and `PROJECT_NOTES_toptree.md` contain no local filesystem paths and are **byte-identical** to the original logs.
- `PROJECT_NOTES.md` has original lines 1–286 unchanged and appends Section 9 (attribution confirmation plus a public-copy redaction note);
  the identical attribution Section 9 text was also appended to the workspace original on 2026-12-28.
- `PROJECT_NOTES_TRASH.md` has 12 lines whose local disk paths were replaced in-line by `<REDACTED_LOCAL_PATH>` (see
  [`PROVENANCE_AND_CONTRIBUTIONS.md`](PROVENANCE_AND_CONTRIBUTIONS.md) for pre-redaction hashes). Workspace originals were left unredacted.
They are included so that every lemma, equation tag, and constant cited from the
LCT-side analysis in the informal paper can be checked against its original derivation
without trusting a summary.

## Files

| File | Role |
|---|---|
| `PROJECT_NOTES.md` | Condensed authoritative specification of the final algorithm (v3) in lines 1–286 (2026-12-13 snapshot; §9 appended on 2026-12-28 is a provenance addendum only and does not change the §1–§8 historical status statements): heavy/light decomposition on T1, dfn-ordered batch insertion of light components into the LCT-maintained compressed virtual tree of T2, external `DfnSplay` for dfn ordering, basic cost budget `B_u`, closed `O(n log n)` non-rotation / path-parent / external-splay budgets, and the residual `R_pair` formulation. |
| `PROJECT_NOTES_ASTRA.md` | Main 4,791-line chronological proof log (Sections 1–108). **Important:** because it was written sequentially, it contains many exploratory branches, partial bounds, counterexamples to intermediate potentials, and superseded routes **mixed with the final live proof chain**. Use the map below to locate the sections actually used by the final theorem. |
| `PROJECT_NOTES_toptree.md` | Independent derivation and implementation record of the **static top-tree sparse-merge `O(n log n)` alternative** (`src/triplet_toptree.cpp`). Included for related-work completeness and cross-checking answers; the LCT complexity proof does not depend on it. |
| `PROJECT_NOTES_TRASH.md` | Archived earlier `PROJECT_NOTE` containing abandoned GBT / v2 / early top-tree routes and early experiments. **Not** a basis for any theorem statement; archived for provenance transparency only. Public copy has 12 local disk paths replaced in-line by `<REDACTED_LOCAL_PATH>` (line numbers unchanged). |

---

## Live dependency chain used by the paper's final theorem

Let `n` be the number of leaves, `N = n log_2(2+n)`, `K = sum_u k_u`,
`Q` the number of LCT splay calls, `R` the total number of real rotations in LCT
auxiliary splay trees, and `V = sum_u V_u` the summed size of the pre-batch path unions
(Section 8 / 10.2). `X = sum_u X_u` is the residual double-rotation cost defined in
Section 12.4. Note that `R_pair` in `PROJECT_NOTES.md` (total rotations contained in
splay double-rotation pairs: `sum_splay 2 floor(d_splay/2)`) and `R` here (total real
rotations in LCT auxiliary splay trees, used from ASTRA Section 108.2 onward) satisfy
`R = R_pair + Z` with `0 <= Z <= Q`, where `Z = sum_splay (d_splay mod 2)` is the number
of terminal single zigs and `Q = O(N)` is the splay call count.

### (A) Non-rotation and non-LCT work, and standard LCT overhead: `O(N) + O(R)` total

- `PROJECT_NOTES.md` §§2.3, 4.1–4.4:
  - `K = sum_u k_u <= n floor(log n)` and `sum_u B_u = O(n log n)` where
    `B_u = k_u + 1 + log(1+h_u) + k_u log(1 + h_u/k_u)`;
  - non-LCT pointer/aggregation work, object pool reset/initialization, external
    `DfnSplay` (dynamic finger + component potential `Omega = sum_S |S| log |S|`),
    and LCT path-parent climbing/splicing quantity `H` are all `O(n log n)`;
  - splay call count `Q = O(K + H) = O(N)`; terminal single zigs `Z <= Q`;
  - remaining unaccounted rotations are only inside splay double rotations (`R_pair`).
- Consequently `T = O(N) + O(R_pair) = O(N) + O(R)` (since `R_pair <= R <= R_pair + Q`
  and `Q = O(N)`).

### (B) LCT-side rotation accounting lemmas (imported propositions in paper Section 4)

| Paper reference | ASTRA location (line numbers in `PROJECT_NOTES_ASTRA.md`) | Statement used |
|---|---|---|
| First-touch / path-union bound | §10.2 (starts line 598), Eq. (18) at **line 609** | `0 <= V_u - 2 D_u^= - 2 D_u^≠ = O(Q_u^{put} + k_u)`, where `D_u^=, D_u^≠` count retained non-overlapping same-direction and opposite-direction double-rotation pairs on unvisited (white) triples |
| Reduction to `(V, X)` | §12.4 (line 753), definition of `X_u` at line 757, Eq. (25) at **line 759** | `R <= O_L(n log n) + O(V + X)` and `V + X <= 2 R + Q`. Requires fixed internal thresholds/parameter `L` chosen before asymptotics. Also `X_u <= a_u(a_u-1)` for `a_u` third-round accesses (line 762) |
| Arbitrarily small coefficient bound on `D^= + D^≠` | §§28–34 (lines 1723–2104), Eq. (80) at line 2014, Eq. (85) at **lines 2096–2098**, substitution remark at **lines 2099–2100** | `D^= + D^≠ <= ε R + O_ε(N)` for **every** fixed `ε > 0`; substituting into (18), (25) gives Eq. (80) `V = O(N+X), R = O(N+X)`. Also Eq. (86) at line 2102 records the pre-final upper bound `O(n log n [1+α^*(2+n)])` |
| Encoding `X` into a non-shared expression | §16.1 (line 946), §45.1 (line 2467), §89.1 (line 3868), §99.4 (line 4327, bound `B_0 <= c_0(N+V)` at line 4331), §101 (line 4365), Eq. (174) at **lines 4371–4372**, justification at line 4374, §108.2 item 2 (line 4736) | Per-batch hot-input strict-left cuts and `p`-insertion cuts encode into non-shared `JOIN`/`CUT` expressions with disjoint identities (`B_0 = sum_u (m_u + q_u) <= c_0(N+V)`). Merging them by final joins (no splay, line 4374) with a `ceil(N)`-key inert initial tree and one final join yields one expression with `L_I = m + q` satisfying `N <= L_I = O(N+V)` and `X <= P_I + O(N+V)`, where `P_I` is the sum of local bottom-up splay rotations |

**Important ordering note:** all of the LCT-side estimates above are derived *before*
and *without* assuming `R = O(N)`. The paper's closing step uses `V <= δ R + c_δ N` for
an arbitrarily fixed `δ > 0` (combining (18) with (85) and `Q + K = O(N)`), fixing
`δ = 1/(2 c_3)` only **after** the constants `c_2, c_3` in `R <= c_2 N + c_3 V` have been
fixed. Equation (80) alone (`V = O(N+X)`) cannot replace this step.

### (C) Expression simulation and pattern avoidance (proved in the paper, with complete proofs)

| Paper section | ASTRA location |
|---|---|
| Non-shared expression model (`init`, `JOIN(A,d,B)`, `CUT(A,x)`, identities `m`, cuts `q`, local CUT splay rotation sum `P`) | §16.1, lines 946–963; terminology at §106 line 4619 |
| Projection splay / local pairing preservation | §7.2 (line 475), §12.2 (line 724), §45.1 (lines 2471–2477), §95 (line 4094), §95.1 (line 4102) |
| Single-tree simulation with external root `p`, frozen left `P`, optional upper material `(z,Z)`; prunings remove suffixes; substitution into never-searched initial empty slots; at most 3 extra single rotations per JOIN and at most 2 per CUT; Eq. (165) `P+q` rotations in full-tree splays | §96.1–96.4, lines 4114–4152 (also target condition (166) at §96.5 line 4158, not needed for final proof) |
| Two upper sentinels `b < c`; exact identity `c(b(splay(T,x),B),C)` after standard splays at `x,b,c` (Eq. 167, line 4187, 4-point preorder table lines 4193–4197); pruning by one `b` splay and renaming sentinels `(b,c)<-(v,b)`; two depth-1 repair access sequences (3-point preorder table lines 4208–4212); Eq. (168) `P <= rot(W) <= P + O(m+q)` | §97–97.1, lines 4183–4217 |
| External pattern-avoidance linearity theorem; statement and length normalization from word length `l` to initial key count `t` giving `rot(W) <= C_s max(t,l)` (Eq. 189, line 4640) | §106, lines 4617–4641. **Note:** line 4634 says the Lean library was not compiled locally at writing time; we **have since compiled it from source on this machine** — see `verification/VERIFIED_OUTPUTS.md` |
| Full-word decomposition into `H, L, G` (Table 107.1, lines 4657–4667); `H` avoids `213` (Eq. 190, lines 4676–4681, invariant proof lines 4683–4687); `L` avoids `312645` via stack discipline and Lemma 107.3 (lines 4689–4699); `G` avoids `1234` via 3 non-increasing subsequences (lines 4701–4703); interleaving substitution lemma and `π = (213[312645])[1234]` of length 72 (Eq. 191, lines 4705–4713) | §107, lines 4643–4713 |
| Linear local-splay lemma `P = O(m+q)` (Eq. 192, line 4722); closing algebra giving `R <= c_2 N + c_3 V` (Eq. 193) and `R = O(N)` (lines 4731–4745); `T_max(n) = Θ(n log n)` lower and upper bounds (Eq. 194, lines 4747–4755) | §108.1–108.3, lines 4715–4755 |

### (D) Parts of ASTRA **not** used by the final theorem (historical branches / intermediate milestones)

- §§13–15 and Eq. (28), (31), (52): partial single-log results for restricted batch
  shapes (sparse, bounded direction changes) and the `O(n log n [1+α^*(n)])` inverse-Ackermann
  bound via Pettie (2008) Lemma 4.4. Superseded in generality by the final chain.
- §§17–27, 35–44, 46–88 (except where §45.1 and §89.1 feed the `B_0` bound cited above):
  intermediate multiscale marking, segmenting, and partner-pairing lemmas supporting
  Eq. (80) and Eq. (174). They matter only insofar as they prove (80)/(85) and (174).
- **§§98–100 and Eq. (172)–(173), and §§103–105 and Eq. (179)–(188)**:
  conditional equivalences involving offline BST executions, word-pair cost comparisons
  `C(U_I) <= K C(U_I^+)`, continuous-finger cross-pairing estimates. **Explicitly
  bypassed by the final proof** — see ASTRA line 4619 ("以下证明独立于第 103–105 节") and
  §108.1 line 4729 ("这里既不使用第 98–100 节的离线算法，也不需要把 W 换成第 96.5 节的短子序列").
  Dynamic optimality of splay is **not** assumed anywhere.

---

## Numerical checks reported in the ASTRA log vs scripts in this repository

ASTRA records several finite numerical checks (e.g. §96.6 with seed 357499, §97.2 with
2,041,463 accesses / 4,425,826 rotations, and §108.4 with seed 107312645 over 3,600
random expressions). Those original scripts were run in memory and **are not preserved
as standalone files on disk**, so this repository does **not** claim to include them.

Instead, we include scripts we wrote and ran end-to-end in this repository:
- `verification/check_proof_primitives.py` verifies Eq. (167), the prune/sentinel
  identity, both depth-1 repair tables with arbitrary gap subtrees, the exact `6!`
  stack lemma enumeration (the exact code of ASTRA lines 4773–4788), the substitution
  lemma on exhaustive small permutation interleavings, and `LIS(G) <= 3`.
- `verification/VerifyAxioms.lean` and `verification/check_splay_diff.py` verify the
  Lean external theorem and its splay model against a pointer implementation.
- `tests/run_correctness.py` verifies the C++/Python algorithms (unchanged code semantics; comment-only path redaction on one source) against
  exhaustive triplet brute force, each other, and built-in invariants up to `n = 262,144`.
