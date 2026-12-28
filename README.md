# Worst-Case $\Theta(n\log n)$ Time for a Link-Cut Tree Algorithm for Common Triplet Counting

Informal preprint (not peer-reviewed). Author field: `PokomoDD` (placeholder). License: Apache-2.0.

- Manuscript: [`paper.pdf`](paper.pdf) (67 pages; LaTeX sources in [`paper/`](paper/main.tex))
- Implementations: [`src/final_triplet.cpp`](src/final_triplet.cpp) (LCT algorithm v3), [`src/triplet_agg.py`](src/triplet_agg.py) (Python mirror), [`src/triplet_toptree.cpp`](src/triplet_toptree.cpp) (independent static top-tree implementation)
- Research notes and reading guide: [`notes/README.md`](notes/README.md)
- External Lean theorem verification: [`verification/README.md`](verification/README.md)
- Contribution records and checksums: [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md)

## 中文说明

本仓库整理了一个有根二叉树公共三叶计数算法的非正式论文与参考实现。给定两棵叶标签集合相同的有根二叉树 $`T_1`$、$`T_2`$（叶数均为 $`n`$），程序输出公共有根三叶数 $`C(T_1,T_2)`$；对有根二叉树，有根三叶距离为 $`d_{\mathrm{trip}}(T_1,T_2)=\binom{n}{3}-C(T_1,T_2)`$。公共三叶计数或三叶距离的 $`O(n\log n)`$ 算法在文献中已有结果（如 HDT 方法），本工作不主张首次单对数时间算法。研究对象是算法 v3（`src/final_triplet.cpp`）这一特定实现：对 $`T_1`$ 做重轻分解，按 $`T_2`$ 的 dfn 升序批量插入轻子树的叶子，用 LCT 维护活跃叶在 $`T_2`$ 上的压缩虚拟树，并用外置标准 splay 树 `DfnSplay` 维护 dfn 顺序。标准 LCT 摊还分析对该算法只给出 $`O(n\log^2 n)`$ 上界，本文证明其最坏运行时间为紧的 $`\Theta(n\log n)`$（同时给出 $`\Omega(n\log n)`$ 下界构造）。该结论以论文第 3 节列出的 Imported Propositions（引自研究笔记，未做 Lean 形式化，未经人类同行评审）以及引自 `cslib-frontier` 的外部 Lean splay 线性定理为输入。

证明路径如下：先将 LCT 剩余真实旋转归约为非共享 $`\mathrm{JOIN}/\mathrm{CUT}`$ 表达式上的局部 CUT splay 旋转数之和；再用两个哨兵键 $`b<c`$ 把局部 CUT 操作精确模拟为同一棵固定二叉搜索树上的标准自底向上 splay，全程无插入或物理删除，所得完整访问词 $`W`$ 在不删改元素的前提下避开固定排列 $`\pi=(213[312645])[1234]`$（长度 $`72`$）；随后应用“避开固定模式的访问词上标准 splay 旋转数为线性”的外部定理与长度归一化引理，得到局部 CUT 旋转数的线性上界，并以非循环的常数选取次序闭合总账，配合显式构造的下界得到 $`\Theta(n\log n)`$。证明不假设 splay 的动态最优性，也不假设 LCT 辅助 splay 树满足 BST 动态手指猜想（Cole 的动态手指定理仅用于外置 `DfnSplay`）。外部 Lean 定理已在本机用官方 Lean 4.37.0 从源码重新编译，并通过公理检查、导入闭包审计及与独立指针 splay 实现的差分对拍。编译、运行与测试命令见下文 Usage、Tests 与 Building the manuscript 各节。

## Abstract

We study a specific link-cut tree (LCT) algorithm for counting common rooted triplets between two rooted binary phylogenetic trees on the same $`n`$ leaf labels (equivalently, computing their rooted triplet distance). Standard LCT amortization gives an $`O(n\log^2 n)`$ worst-case upper bound for this algorithm, and prior work did not establish an $`O(n\log n)`$ bound for it. In the pointer model with expected/amortized $`O(1)`$ hash-table operations (and $`O(S)`$ additional cost for scanning $`S`$ raw input characters), we prove that its worst-case running time over input tree shapes and leaf label assignments is $`\Theta(n\log n)`$.

The proof has three separated layers of dependence. First, rotation and non-rotation accounting propositions for the LCT execution (bounding residual costs by quantities $`V`$ and $`X`$ and encoding $`X`$ into non-shared $`\mathrm{JOIN}/\mathrm{CUT}`$ expressions) are quoted from the included research notes and are neither formalized in Lean nor human-refereed. Second, the simulation of non-shared expressions by ordinary bottom-up splay on one fixed binary search tree, and the proof that the complete simulated access word avoids the fixed permutation $`\pi=(213[312645])[1234]`$ of length $`72`$, are proved in the manuscript. Third, the linearity of standard splay on pattern-avoiding successful-access words is quoted from an external Lean 4 theorem in `cslib-frontier`, labeled upstream as an unrefereed AI-generated formalization; we rebuilt that module locally from source with Lean 4.37.0, audited its axioms and import closure, and differentially tested its splay model. We do not assume dynamic optimality of splay or the dynamic finger conjecture for LCT auxiliary trees.

## Scope and prior art

Worst-case $`O(n\log n)`$ algorithms for triplet distance are known. Hierarchical decomposition trees (HDT) give an $`O(n\log n)`$ algorithm for trees of arbitrary degree (Brodal et al., SODA 2013), and rooted binary triplet distance can be handled by adapting $`O(n\log n)`$ quartet-distance methods (Brodal, Fagerberg & Pedersen, Algorithmica 2004). Sand et al. (Biology, 2013) survey the identities and known bounds and also give a simplified $`O(n\log^2 n)`$ binary-tree algorithm (Sand et al., BMC Bioinformatics, 2013). Top-tree and static top-tree techniques provide related $`O(n\log n)`$ methods (Alstrup et al., 2005). This work does not claim the first $`O(n\log n)`$ algorithm for triplet counting or triplet distance. Its subject is the worst-case complexity of the specific LCT-based algorithm v3.

In v3 (`src/final_triplet.cpp`), each structure represents the compressed virtual tree in $`T_2`$ induced by an active leaf set:
1. $`T_1`$ is decomposed by leaf count into heavy and light children (ties to the left child). Traversing $`T_1`$ in post-order, the heavy component's leaf set $`H_u`$ is retained and the light component's $`k_u=|B_u|`$ leaves ($`k_u \le h_u = |H_u|`$) are extracted in ascending $`T_2`$ `dfn` order and inserted into $`H_u`$'s structure.
2. Active leaves and necessary branching points are explicit LCT nodes; compressed chains of inactive $`T_2`$ vertices are represented by compressed-edge lengths (`elen`) and lazy aggregate fields. Each batch interleaves `access` (including early-stopping rounds), `findCover`, branching-point insertion splays, and `flushPend` as written in the source.
3. An external standard splay tree `DfnSplay` keyed by $`T_2`$ `dfn` answers predecessor/successor queries and inserts new nodes by standard splay insertion. It is separate from LCT auxiliary splay trees. Pool nodes are recycled after batch events.

The default execution of `final_triplet.cpp` (with early-stopping `access` enabled) is the algorithm analyzed in the paper. The repository also contains `src/triplet_toptree.cpp`, an independent static top-tree $`O(n\log n)`$ implementation, used only for output cross-checking; the LCT complexity theorem does not depend on it.

## Main theorem and cost model

**Theorem.** Let $`T_{\max}(n)`$ be the worst-case running time of algorithm v3 over rooted binary tree shapes of $`T_1`$ and $`T_2`$ with $`n`$ leaves, assignments of the $`n`$ distinct leaf labels, and the resulting batch interleavings. Given Imported Propositions 3.1–3.4 and 3.8 and the external Lean splay theorem stated in Section 7 of the paper (Theorem 8.4 and Eq. (194) of `paper.pdf`; also stated as Theorem 1.1):

$$
T_{\max}(n) = \Theta(n\log n).
$$

Cost model and quantifiers:
- Pointer/node model: $`O(1)`$ per pointer read/write, key or integer comparison, object-pool allocation, and single rotation. Object-pool reset and first-use initialization over all pool lifetimes are included in $`O(N)`$ (Imported Proposition 3.1).
- Hash tables for leaf-label lookup are assumed to take expected or amortized $`O(1)`$ time. No constant-time bound is asserted against adversarial hash collisions.
- Scanning $`S`$ raw Newick input characters contributes an additional $`O(S)`$, reported separately from $`T_{\max}(n)`$.
- Worst case maximizes over input tree shapes and leaf-label assignments; constants in $`O(\cdot)`$ and $`\Omega(\cdot)`$ are independent of the input.

Upper bound. Non-LCT work, external `DfnSplay` operations, and LCT path-parent climbing/splicing are bounded by $`O(N)`$ where $`N = n\log_2(2+n) = \Theta(n\log n)`$ (Imported Proposition 3.1), giving $`T = O(N) + O(R)`$ for the total number $`R`$ of real rotations in LCT auxiliary splay trees. Section 8 of the paper shows $`R = O(N)`$.

Lower bound. For $`n \ge 4`$, choose $`T_1`$ by embedding a perfect binary tree with $`m = 2^{\lfloor \log_2 n\rfloor}`$ leaves as a strict heavy child at the root and placing $`n-m`$ leaves in the sibling subtree (which has fewer leaves than $`m`$). At least $`\frac{n}{8}\log_2 n`$ leaves are then light-subtree leaves and are inserted into LCT structures, each insertion requiring at least $`c_{\mathrm{ins}}>0`$ deterministic pointer operations independent of $`T_2`$ (paper §8.3). Hence $`T_{\max}(n) = \Omega(n\log n)`$, so the $`\Theta(n\log n)`$ worst-case bound for this algorithm is asymptotically tight.

## Proof outline

### Reduction to non-shared expressions

A non-shared expression uses three operations (paper §3): an initial BST, $`\mathrm{JOIN}(A,d,B)`$ with fresh root identity $`d`$ satisfying $`\mathrm{keys}(A)<d<\mathrm{keys}(B)`$ and performing no splay (consuming $`A`$ and $`B`$), and $`\mathrm{CUT}(A,x)`$ which splays $`x`$ bottom-up and retains only the strict left subtree of $`x`$. For an expression $`I`$ with $`m`$ issued identities and $`q`$ cuts, its size is $`L_I = m+q`$ and $`P_I`$ is the sum of rotation counts of its local CUT splays. The imported propositions give an expression $`I`$ per input with $`N \le L_I = O(N+V)`$ and $`X \le P_I + O(N+V)`$ (Eq. (174)), together with $`V \le \delta R + c_\delta N`$ for every pre-fixed $`\delta>0`$ (Corollary 3.5, derived from Eq. (18) and Eq. (85)). Bounding local CUT rotations therefore suffices to bound $`R`$ through $`X`$ and $`V`$.

### Simulation on a fixed tree with two sentinels

Because CUT discards right subtrees without splaying them, direct simulation by whole-tree splay does not apply (paper §§4–5). Using two sentinel keys $`b<c`$, the paper maintains at instruction boundaries $`c`$ as full root, $`b=c.\mathrm{left}`$, and the simulated working tree at $`b.\mathrm{left}`$. Local CUT splays are carried out by standard bottom-up splays on the full tree, together with pruning by a splay at $`b`$ and sentinel renaming $`(b,c)\leftarrow(v,b)`$, and two depth-1 repair sequences (Lemmas 5.2–5.6, Eq. (167)). Discarded material stays outside the working tree and does not re-enter (Lemma 5.5). The resulting access word $`W`$ on the fixed initial tree of $`t`$ physical keys has length $`l`$ satisfying $`t = O(m+q)`$ and $`l = O(m+q)`$; every access in $`W`$ targets a key present at the time of access (no insertions or deletions occur), and the local CUT rotation sum satisfies

$$
P \le \operatorname{rot}_{\mathrm{splay}}(W)
$$

(Lemma 5.8).

### Avoidance of a length-72 pattern by the complete word

No access of $`W`$ is deleted or re-indexed (paper §6). Partitioning $`W`$ by access role into three subsequences $`H`$, $`L`$, $`G`$, the paper proves that $`H`$ avoids the pattern `213`, that $`L`$ avoids `312645` by a stack push/read lemma (Lemma 6.4), and that $`G`$ is partitioned into three non-increasing subsequences so $`\mathrm{LIS}(G)\le 3`$ and $`G`$ avoids `1234` (Lemmas 6.3, 6.5, 6.6). An interleaving substitution lemma (Lemma 6.8) combines these three bounds to show that $`W`$ itself avoids the fixed pattern

$$
\pi = (213[312645])[1234], \qquad |\pi| = 18\cdot 4 = 72,
$$

in the sense of containing no indices with strictly increasing times whose selected values have those relative ranks and are pairwise distinct (Theorem 6.9; Lemma 6.1 establishes the equivalence with Lean's `ContainsListPattern`).

### Length normalization and closing estimates

The external Lean theorem `exists_splaySeqRotations_le_of_avoidsPattern` states that for each $`s`$ there is a natural constant $`C_s`$ such that for every permutation $`\pi`$ of size $`s`$, every linear order $`\alpha`$, every ordered tree, and every successful-access word avoiding $`\pi`$, the rotation count of standard splay is at most $`C_s`$ times the word length. In the quoted statement the word length must equal the number of distinct keys in the tree. A length-normalization lemma (Lemma 7.1, Eq. (189)) handles the case where $`|W|\ne \tau`$, giving

$$
\operatorname{rot}_{\mathrm{splay}}(W) \le C_s \max\{t,l\}
$$

(Section 7.4). Together with $`P \le \operatorname{rot}_{\mathrm{splay}}(W)`$ and $`t,l = O(m+q)`$, this yields $`P = O(m+q)`$ uniformly (Eq. (192)), hence $`P_I = O(N+V)`$ and $`X = O(N+V)`$. Substituting into the imported inequality $`R \le c_0' N + c_1'(V+X)`$ gives $`R \le c_2 N + c_3 V`$ with fixed constants $`c_2,c_3`$. Choosing $`\delta = 1/(2c_3)`$ after fixing $`c_2,c_3`$ in $`V \le \delta R + c_\delta N`$ gives $`R = O(N)`$, and therefore $`V=O(N)`$ and $`X=O(N)`$. Combined with $`T = O(N) + O(R)`$ and the lower-bound construction above, this gives $`T_{\max}(n)=\Theta(n\log n)`$.

## Dependencies and scope of the result

The three layers of input to Theorem 8.4 have different verification status. Details are in `paper.pdf` Table 2, Section 3, Section 7, and Section 10.4.

| Layer | Items | Verification status |
|---|---|---|
| Proved in the manuscript | Event-sum identity (Theorem 2.1); fixed-tree simulation and sentinel identities (Sections 4–5, Lemma 5.8); avoidance of the length-72 pattern by $`W`$ itself (Section 6, Theorem 6.9); length normalization (Lemma 7.1); local-splay linearity consequence (Eq. (192)), non-circular closing constants, and lower-bound construction (Section 8). | Mathematical proofs are given in full in the manuscript, expanding derivations from ASTRA §§95–97 and §§106–108. Not formalized in Lean. Finite pointer identities and combinatorial primitives are checked by `verification/check_proof_primitives.py`. |
| Imported LCT-side propositions | Imported Propositions 3.1 (closed budgets $`K`$, $`\sum B_u`$, external `DfnSplay`, $`H`$, $`Q`$, $`Z`$, $`T=O(N)+O(R)`$), 3.2 (Eq. (18)), 3.3 (Eq. (25)), 3.4 (Eq. (85)), and 3.8 (Eq. (174)); Corollary 3.5 ($`V \le \delta R + c_\delta N`$) is derived in the paper from these. | Quoted from `notes/PROJECT_NOTES.md` and `notes/PROJECT_NOTES_ASTRA.md` (exact quantifiers, constant order, and line references in paper §3). Produced in an AI-assisted research process. Not formalized in Lean, not human-peer-reviewed, and not re-proved from scratch in this manuscript. Theorem 8.4 is conditional on them. |
| External Lean splay linearity theorem | `Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern` in `cslib-frontier` (`CslibFrontier/DataStructure/SplayTree/PatternLinear.lean`). Adapted upstream from Renfei Zhou's repository `orbitingflea/dynamically-suboptimal` and labeled upstream as an "unrefereed AI-generated Lean 4 formalization". | Kernel-checked proof of the stated formal proposition, rebuilt locally from source with official Lean 4.37.0. `#print axioms` reports only `[propext, Classical.choice, Quot.sound]`. Local checks: statement-type `example` assertions; transitive closure of 54 `CslibFrontier` and 5 `Cslib` modules with 0 forbidden tokens and 54/54 GitHub blob SHA-1 matches; differential test against an independent pointer-based splay over 14,634 splays and 31,466 rotations with 0 mismatches. |

Additional trust-base and model remarks:
- Upstream review status of the Lean theorem. Upstream `manual/sources.md` and `paper.pdf` §7.2 record automated non-author checks in `cslib-frontier` PR #12383; those are automated checks, not human peer review. Lean's kernel verifies the formal proposition with standard axioms; it does not establish human peer review or prove by itself that the formal definitions match every informal convention.
- Model correspondence. Lean's `focusSearch` splays a fallback node when a key is absent on a non-empty tree; the theorem requires all accessed keys to be members of `elements t` ($`\forall x \in \mathrm{xs},\ x \in \mathrm{elements}(t)`$). This hypothesis holds for $`W`$ and the padded words constructed in the paper because no key is physically inserted or deleted. Lean's `splayUp` uses bottom-up pairing with rotation count equal to initial depth, and `elements t` is a `Finset` (distinct keys). Source inspection and the differential test support correspondence with pointer splay; no machine-checked refinement proof from pointer LCT auxiliary trees to Lean's functional `BinaryTree` is provided.
- Practical Lean trust base. Mathlib `.olean` files were obtained from the official binary cache for the pinned mathlib commit rather than compiled from source. `lake comparator`'s Linux `bubblewrap` sandbox was not run on this Windows machine. Forbidden-token scanning is complemented by the kernel `#print axioms` audit, which is authoritative for axiom dependencies.
- Conjectures not used. The proof assumes neither dynamic optimality of splay nor the BST dynamic finger conjecture for LCT auxiliary trees. Cole's dynamic finger theorem (Cole 2000) is used (inside Imported Proposition 3.1) only for external `DfnSplay` performing standard splay insertions and queries.
- Validation of implementations. Correctness tests validate outputs of the C++ and Python programs on tested instances; they are not used as substitutes for asymptotic proofs.

## Repository layout

| Path | Contents |
|---|---|
| [`paper.pdf`](paper.pdf), [`paper/`](paper/main.tex) | Manuscript (67 pages). Section sources `paper/sec1.tex`–`paper/sec10.tex`, bibliography `paper/references.bib`. Root `paper.pdf` is the tracked PDF. |
| [`src/final_triplet.cpp`](src/final_triplet.cpp) | LCT algorithm v3 (C++17). |
| [`src/triplet_agg.py`](src/triplet_agg.py) | Python implementation of the same specification using only the standard library. |
| [`src/triplet_toptree.cpp`](src/triplet_toptree.cpp) | Independent static top-tree $`O(n\log n)`$ implementation (cross-check oracle). |
| [`tests/run_correctness.py`](tests/run_correctness.py) | Source SHA-256 check, brute-force and three-way correctness tests, built-in invariant flags, and `--large` cross-checks. |
| [`verification/`](verification/README.md) | Lean audit scripts, splay differential tester, finite proof-primitive checker, driver script, and recorded outputs. |
| [`notes/`](notes/README.md) | Chinese research logs, reading guide, and provenance and checksum records. |
| [`build_paper.py`](build_paper.py) | Build script for `paper.pdf`. |
| [`LICENSE`](LICENSE) | Apache License 2.0 text. |

## Usage

Input format. Each program reads two rooted binary Newick trees sequentially from standard input, each terminated by `;`, with identical leaf label sets:
- Leaf labels are nonempty strings excluding whitespace and `( ) , : ;`, compared by exact string equality.
- Whitespace between tokens is skipped. Optional internal labels and `:branch-length` fields after `)` or after a leaf label are skipped.
- Every internal node must have two children. If leaf counts differ, a label is missing in $`T_2`$, or a leaf of $`T_1`$ maps to an internal node of $`T_2`$, `final_triplet.cpp` exits with code `2` and a message on stderr.

Output. A single integer $`C(T_1,T_2)`$ on stdout (`0` for $`n<3`$). Stderr diagnostics are suppressed by `--quiet`. The default mode (no flags) runs the analyzed v3 algorithm.

```bash
# Compile LCT v3 (C++17)
g++ -O2 -std=gnu++17 src/final_triplet.cpp -o final_triplet

# Examples (verified outputs: 4 and 0)
printf '((a,b),(c,d));\n((a,b),(c,d));\n' | ./final_triplet --quiet    # 4
printf '((a,b),(c,d));\n((a,c),(b,d));\n' | ./final_triplet --quiet    # 0

# Python mirror
printf '((a,b),(c,d));\n((a,c),(b,d));\n' | python src/triplet_agg.py  # 0

# Static top-tree implementation (-include cassert needed since the file uses assert without <cassert>)
g++ -O2 -std=gnu++17 -include cassert src/triplet_toptree.cpp -o triplet_toptree
printf '((a,b),(c,d));\n((a,b),(c,d));\n' | ./triplet_toptree           # 4
```

Built-in verification flags of `final_triplet.cpp` (enable additional checks only; algorithm semantics unchanged):
- `--quiet`: suppress stderr output.
- `--ref`: also compute the naive per-event reference formula, print `ref=... decorDiff=...`, and return exit code `3` on mismatch.
- `--check`: assert compressed-edge length (`elen`) invariants.
- `--check2`: assert single-count aggregate invariants after each event.

The source also contains debug/A/B flags (`--nostop`, `--oldproj`, `--ppstop`, `--trace`). `--nostop` disables early-stopping `access` and therefore does not run the algorithm variant analyzed in the paper.

## Tests

Requires Python 3 (standard library only) and `g++`. Test executables are built in a temporary directory removed after the run.

```bash
python tests/run_correctness.py           # source SHA-256, 500 brute-force cases, 130 three-way cases, invariant flags
python tests/run_correctness.py --large   # additionally n = 131,072 and n = 262,144 cross-checks
python verification/check_proof_primitives.py   # finite pointer and combinatorial checks (no Lean needed)
```

Recorded outputs in `verification/VERIFIED_OUTPUTS.md` (Sections 7–8):
- Source hashes: all three source files matched their pinned SHA-256 values.
- Exact brute force: 500/500 pairs ($`n=3..40`$) matched exhaustive enumeration of triplet topologies.
- Three-way comparison: 130/130 pairs matched across LCT C++, LCT Python, and static top-tree C++.
- Invariant flags: `--ref` 40/40 passed; `--check/--check2` 30/30 passed with 0 invariant failures.
- Large cross-checks: four pairs up to $`n = 262{,}144`$ matched exactly between LCT C++ and static top-tree C++.
- Primitive checks: `check_proof_primitives.py` reported `ALL PROOF-PRIMITIVE CHECKS PASSED (0 failures)` (covering Eq. (167), pruning and sentinel updates, repair sequences with arbitrary gap subtrees, the six-frame stack enumeration, 74,088 exhaustive and 7,500 repeated-key sampled interleavings for substitution, and the $`\mathrm{LIS}(G) \le 3`$ stream model).

## Building the manuscript

Requires `pdflatex` and `bibtex` (MiKTeX or TeX Live):

```bash
python build_paper.py
```

The script checks the LaTeX sources for non-ASCII characters, duplicate labels, and missing bibliography keys; runs `pdflatex`, `bibtex`, and `pdflatex` twice in `paper/`; fails on undefined references, citations, or LaTeX errors; and copies `paper/main.pdf` to `paper.pdf` at the repository root.

## Reproducing the Lean verification

Lean toolchains, mathlib `.olean` caches, and `.lake` directories are not included in the repository.

Given a `cslib-frontier` checkout at commit `f0eaf35eb76b91b54f5f62da8358e3f423a724d5` with its 10 pinned manifest dependencies and mathlib `.olean` files present, and official Lean `4.37.0` (Git Bash on Windows or Bash on Linux):

```bash
export CSLF_ROOT=/path/to/cslib-frontier-checkout
export LEAN_BIN_DIR=/path/to/lean-4.37.0/bin   # or put lean and lake on PATH

bash verification/run_lean_verification.sh             # offline checks
CHECK_GITHUB=1 bash verification/run_lean_verification.sh   # also checks 54 blob SHA-1s via GitHub API
```

From-scratch setup instructions (installing `leanprover/lean4:v4.37.0` via `elan`, fetching pinned dependencies, fetching mathlib cache from `cache.mathlib.org`, and compiling `PatternLinear` locally) are given in Steps A–D of [`verification/README.md`](verification/README.md).

## Attribution of contributions

The research was carried out by the author in collaboration with AI models. Model names below follow the author's attribution statements; verbatim statements are archived in [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md) and in Section 9 of [`notes/PROJECT_NOTES.md`](notes/PROJECT_NOTES.md).

| Component | Attributed contributions |
|---|---|
| LCT algorithm concept and overall research direction | Proposed by the human author (`PokomoDD`), with continuous discussion and implementation carried out jointly with AI models. |
| Early note (`notes/PROJECT_NOTES_TRASH.md`) | Mostly `deepseek v4.1 flash 1017`; also `flash 1214`, occasional supporting work by `minimax M4`, and part by `kimi K3.1 pro`. |
| Condensed specification (`notes/PROJECT_NOTES.md`, lines 1–286) | `kimi K3.1 pro` and `kimi K3.2 Flash` (attribution confirmed by the author on 2026-12-28; recorded in Section 9 of the file). |
| Main proof log (`notes/PROJECT_NOTES_ASTRA.md`) | `GPT 6.3-Astra` (4,791-line log including the non-shared expression reduction, the length-72 forbidden pattern, and the closing reduction). |
| Program implementations (`src/final_triplet.cpp`, `src/triplet_agg.py`, `src/triplet_toptree.cpp`) | Implemented by AI coding assistants under the human author's direction and algorithm concept. `src/final_triplet.cpp` includes the `DfnSplay` insertion fix described in `notes/PROJECT_NOTES.md` §3.1. |
| Manuscript preparation and proof expansion (paper §§1–10), local Lean rebuild and audits, verification and test scripts, PDF and repository preparation (2026-12-28) | Attributed by the human author to `kimi K3.2 Flash`, under the author's direction. |
| External Lean splay linearity theorem | AI-generated Lean 4 formalization by Renfei Zhou (`orbitingflea/dynamically-suboptimal`, commit `cec89367d5137bf8334b522171bdb377db2ac8cf`), adapted by `cslib-frontier` into `PatternLinear.lean` (file header copyright `2026 Renfei Zhou`, Apache-2.0). |

## Source hashes and local-path redaction

Published copies have local absolute filesystem paths redacted in-line without changing line counts or executable code: 12 lines of `notes/PROJECT_NOTES_TRASH.md` use `<REDACTED_LOCAL_PATH>`, comment line 1048 of `src/final_triplet.cpp` writes `g++` in place of a local compiler path, and one recorded path in `verification/VERIFIED_OUTPUTS.md` uses `<REDACTED_LOCAL_TOOLCHAIN_DIR>`. All line numbers cited in the paper are unchanged. `notes/PROJECT_NOTES_ASTRA.md`, `notes/PROJECT_NOTES_toptree.md`, `src/triplet_agg.py`, and `src/triplet_toptree.cpp` are byte-identical to the research originals. `tests/run_correctness.py` checks the three published source hashes at startup. Pre-redaction hashes are listed in `notes/PROVENANCE_AND_CONTRIBUTIONS.md` §4.

<details>
<summary>SHA-256 checksums of published files</summary>

```text
701d67f2c50d73bf24b089704e81f88c53807329ff85bc547171e668498df7f4  src/final_triplet.cpp
1d217f250b3e4c10f416c8991bb4a164f61deaeb544de02c8cd30da66304430d  src/triplet_agg.py
31886c14cd19ccb411c0c4b6d6efd1dace270d8fec66ea9547623cb6f1dd3fcb  src/triplet_toptree.cpp
df1d073381a66cd91cd8b27309ebcfc82f5ad0b45b0da5d37f3a8349ecdba964  notes/PROJECT_NOTES.md
95150107ad90a8d80ec2e7306add80762b82a3c4c2c0be6d0985f7dcbc2d6bb5  notes/PROJECT_NOTES_ASTRA.md
bc8eb29966b75c1853cf587156501b2ffa90b3bd5f9a3e760c340c361a740509  notes/PROJECT_NOTES_toptree.md
e2d6317b0ee3ba2ce0ffd5f5f0d822857b2279d521e26b73d6778ddd59f86190  notes/PROJECT_NOTES_TRASH.md
```
</details>

## Citation

```bibtex
@misc{lct_triplet_bound_2026,
  author       = {PokomoDD},
  title        = {Worst-Case {$\Theta(n\log n)$} Time for a Link-Cut Tree Algorithm for Common Triplet Counting: An Informal Preprint with an Explicitly Delineated Proof Boundary and Local {L}ean Re-verification},
  year         = {2026},
  howpublished = {Informal preprint (GitHub)},
  url          = {https://github.com/PokomoDD/lct-triplet-bound},
  note         = {Informal preprint, not peer-reviewed. Human and AI contributions documented in the repository}
}
```

## License

Repository code and documentation are distributed under the Apache License 2.0 (see [`LICENSE`](LICENSE)). The external Lean module `PatternLinear.lean` referenced from `cslib-frontier` is distributed under Apache-2.0 upstream with its original copyright and adaptation notices.
