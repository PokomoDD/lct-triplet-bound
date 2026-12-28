# Worst-Case $\Theta(n\log n)$ Time for a Link-Cut Tree Algorithm for Common Triplet Counting

An informal preprint with an explicitly delineated proof boundary and local Lean re-verification.

**Author:** PokomoDD (joint human–AI research; see [Contributions and provenance](#human-and-ai-contributions))
**Status:** Informal preprint (not peer-reviewed) · **License:** Apache-2.0

**Key links:** [Read the paper (`paper.pdf`, 67 pages)](paper.pdf) · [LaTeX sources](paper/main.tex) · [Algorithm C++ source](src/final_triplet.cpp) · [Notes reading guide](notes/README.md) · [Lean verification record](verification/README.md) · [Provenance & SHA-256 archive](notes/PROVENANCE_AND_CONTRIBUTIONS.md)

---

## 中文导读：这个项目在解决什么问题，妙在哪里？

- **研究的问题**：给定两棵有 $n$ 片叶子、叶标签相同的有根二叉树 $T_1, T_2$，统计它们的公共有根三叶数 $C(T_1,T_2)$（等价地，有根三叶距离为 $\binom{n}{3}-C(T_1,T_2)$）。
- **为什么不是“又一个单 $\log$ 算法”**：三叶距离/计数做到 $O(n\log n)$ 的方法早已存在（如基于 HDT 的 Brodal 等 2013 方法，以及由四叶距离改编的路线）。本仓库**不主张首次实现单 $\log$**。这里研究的是**作者构想的一种特定 LCT 算法 v3 本身的最坏情况时间复杂度**：对 $T_1$ 做重轻分解，按 $T_2$ 的深度优先序（dfn）批量插入轻子树的叶子，用 link-cut tree（LCT）维护活跃叶在 $T_2$ 上诱导的压缩虚拟树，并用一个外置标准 splay 树 `DfnSplay` 维护 dfn 顺序。
- **此前的空白与本文结论**：对这种自然的 LCT 实现，标准 LCT 摊还分析只能给出 $O(n\log^2 n)$ 上界，跨 `access`/splice 区间直接套动态手指定理又会遇到跨区间指针与净势跳变障碍，其最坏运行时间是否为 $O(n\log n)$ 此前未被证明。本文证明：**在不改变算法的前提下，它的最坏情况时间就是紧的 $\Theta(n\log n)$**（定理 1.1 / 定理 8.4，含匹配的 $\Omega(n\log n)$ 下界构造）。
- **证明的四个特点（也是最值得读的部分）**：
  1. **化归到非共享 `JOIN/CUT` 表达式**：把 LCT 剩余真实旋转归结为“无分支复用、CUT 只做局部自底向上 splay 并只保留左子树”的代数表达式上的局部旋转数，而不去直接控制整个 LCT 的全局势。
  2. **固定树上的精确模拟**：用两个哨兵键 $b<c$ 把上述局部 CUT 操作精确模拟为**同一棵固定初始 BST 上的标准自底向上 splay**——全程无插入、无物理删除，每次模拟访问都命中真实存在的键，并满足局部 CUT 旋转数 $P \le \operatorname{rot}_{\mathrm{splay}}(W)$。
  3. **完整访问词本身避固定长度 72 模式**：访问词 $W$ 不做任何删减或重排编号。按来源标签把 $W$ 分成三股 $H,L,G$，证明 $H$ 避 `213`、$L$ 避 `312645`（栈帧纪律）、$G$ 的最长上升子序列 $\mathrm{LIS}(G)\le 3$，再用模式代入证明 **$W$ 本身**避开固定排列 $\pi=(213[312645])[1234]$（长度为 $72$）。
  4. **靠“避模式 $\Rightarrow$ splay 线性”绕开动态最优性**：外部 Lean 定理证明标准 splay 在避开固定模式的访问词上是线性的（常数只依赖模式长度 $s$）。配合长度归一化与严格非循环的常数选取次序闭账 $R=O(N)$。**全程不假设 splay 动态最优性，也不假设 LCT 辅助 splay 树满足 BST 动态手指猜想**（Cole 动态手指定理只用于外置 `DfnSplay`）。
- **信任边界（务必知道）**：最终定理建立在两类外部输入之上——(a) LCT 侧五条归约/记账命题（论文中的 Imported Propositions 3.1–3.4、3.8），引自 AI 参与的研究笔记，**未做 Lean 形式化、未经人类同行评审、本文未从头重证**；(b) 引自 `cslib-frontier` 的外部 splay 模式回避线性定理，上游标注为 *"unrefereed AI-generated Lean 4 formalization"*，我们已在本地用官方 Lean 4.37.0 从源码重新编译，核查内核公理与传递闭包，并做了 14,634 次 splay 的独立差分对拍（0 不一致）。论文完整给出证明的部分（事件和、模拟、模式回避、长度归一化、闭账与下界）也**未做 Lean 形式化**。
- **跑代码**：编译与测试命令见下文 [Quick start](#quick-start)（中英文通用）。

---

## Overview and main result (English)

### 1. Problem and positioning

Given two rooted binary phylogenetic trees $T_1$ and $T_2$ on the same set of $n$ leaf labels, the program counts the number $C(T_1,T_2)$ of three-leaf subsets inducing the same rooted triplet topology in both trees. For binary trees the rooted triplet distance is

$$d_{\mathrm{trip}}(T_1,T_2) = \binom{n}{3} - C(T_1,T_2).$$

**Prior art and what is *not* claimed.** Worst-case $O(n\log n)$ algorithms for triplet distance already exist: the hierarchical decomposition tree (HDT) approach of Brodal et al. (SODA 2013), and adaptation of quartet-distance techniques going back to Brodal, Fagerberg & Pedersen (Algorithmica 2004); see Sand et al. (2013, *Biology*) for a survey and triplet identities, and Sand et al. (2013, *BMC Bioinformatics*) for a simplified $O(n\log^2 n)$ practical variant. Top-tree and static top-tree techniques also provide $O(n\log n)$ approaches (Alstrup et al., 2005). We claim **no priority on achieving $O(n\log n)$ triplet distance or counting**.

**What is new here: complexity of one specific LCT algorithm.** The object of study is the LCT-based algorithm **v3** (`src/final_triplet.cpp`), whose design originated with the human author and whose complexity under standard LCT amortization was previously unknown beyond $O(n\log^2 n)$:

1. Heavy/light decomposition on $T_1$ (larger leaf-count child is `heavy`, ties to the left child). Each internal node $u$ of $T_1$ is one batch event: the heavy component's leaf set $H_u$ is retained, and the light component's $k_u = |B_u|$ leaves ($h_u = |H_u| \ge k_u$) are extracted in ascending $T_2$ depth-first (`dfn`) order and inserted into $H_u$'s structure.
2. Each structure maintains the **compressed virtual tree** in $T_2$ induced by its active leaves: active leaves and branching points are explicit LCT nodes, compressed chains are represented lazily by compressed-edge lengths (`elen`) and lazy aggregate fields, and batches interleave LCT `access` (with early stopping), `findCover`, branching-point insertion splay, and `flushPend`.
3. An **external standard splay tree (`DfnSplay`)** keyed by $T_2$ `dfn` supports predecessor/successor and insertion-position queries via standard splay insertions; it is completely separate from the LCT auxiliary splay trees.

### 2. Main theorem and cost model

**Theorem (Theorem 8.4 / Eq. (194) in the paper; stated in the introduction as Theorem 1.1).** Let $T_{\max}(n)$ be the worst-case running time of algorithm v3 maximized over rooted binary tree shapes of $T_1, T_2$ with $n$ leaves, assignments of the $n$ distinct leaf labels, and resulting batch interleavings. Then, **given the imported LCT-side propositions and the quoted external Lean splay theorem delimited below**,

$$T_{\max}(n) = \Theta(n\log n).$$

- **Upper bound:** all non-rotation LCT costs and external work already sum to $O(N)$ where $N = n\log_2(2+n) = \Theta(n\log n)$, so total time $T = O(N) + O(R)$ for the total real LCT auxiliary rotation count $R$. The proof shows $R = O(N)$.
- **Matching lower bound ($\Omega(n\log n)$):** for every $n \ge 4$, embedding a perfect binary tree with $m = 2^{\lfloor \log_2 n\rfloor}$ leaves as a strict heavy child (and $n-m$ leaves in the sibling subtree) forces at least $\frac{n}{8}\log_2 n$ light-leaf insertions, each costing a positive constant amount of deterministic pointer work. Thus $\Omega(n\log n)$ is unavoidable for v3 on such inputs, and the upper bound is tight for the algorithm itself (so the $\Theta(n\log n)$ worst-case asymptotic bound is tight for v3 itself).
- **Cost model:** pointer/node model ($O(1)$ per pointer read/write, comparison, pool allocation, or single rotation); hash tables for leaf-label lookup assumed **expected or amortized $O(1)$** under non-adversarial hashing (no worst-case $O(1)$ guarantee under adversarial hash collisions); scanning the $S$ raw input characters contributes a separate additive $O(S)$. Hidden constants are uniform over inputs.

An independent **static top-tree** $O(n\log n)$ implementation (`src/triplet_toptree.cpp`, derivation in `notes/PROJECT_NOTES_toptree.md`) is included in the repository as a cross-check oracle and to keep the prior-art landscape transparent. Nothing in the LCT complexity proof depends on it.

### 3. Proof architecture: why the bound holds without dynamic optimality

Standard approaches that try to bound LCT rotations directly via global potentials or per-episode dynamic finger bounds run into $\Theta(n\log^2 n)$ potential terms (e.g. positive rank-change $\Delta_+$ or positive structure potential $G_+$ on balanced-versus-comb families) and cross-`access`/splice episode boundaries. Instead, the proof routes through **splay pattern avoidance**:

1. **Non-shared `JOIN/CUT` expressions (paper §3, building on imported reductions).**
   Non-shared expressions have three instruction types on BSTs with issued identities: an initial tree, $\mathrm{JOIN}(A,d,B)$ (root $d$ fresh, $\mathrm{keys}(A)<d<\mathrm{keys}(B)$, **no splay**, consumes $A,B$), and $\mathrm{CUT}(A,x)$ (bottom-up splay at $x$, **keep only the strict left subtree** of $x$). With size $L_I = m+q$ ($m$ issued identities, $q$ cuts) and local CUT rotation sum $P_I$, the imported reductions give a non-shared expression $I$ per input with $N \le L_I = O(N+V)$ and $X \le P_I + O(N+V)$ (Eq. (174)), where $V$ and $X$ bound residual LCT costs and the arbitrarily small coefficient inequality $V \le \delta R + c_\delta N$ (Corollary 3.5, from Eq. (85)) is available for any pre-fixed $\delta>0$. Local CUT rotations, not whole-tree `access` histories, become the single remaining quantity to bound.

2. **Simulation on one fixed BST with two sentinels (paper §§4–5, full proofs in the manuscript).**
   Non-shared CUTs splice away right subtrees, which standard splay cannot do directly. The paper simulates each CUT on **one fixed initial tree** of $t = O(m+q)$ physical keys using two sentinel keys $b<c$ sitting above the current working tree $b.\mathrm{left}$, so that instruction boundaries always satisfy
   $$c \text{ is the full root},\qquad b=c.\mathrm{left},\qquad \text{working tree}=b.\mathrm{left}.$$
   The core identity (Eq. (167), Lemma 5.2) turns working-tree splays into consecutive standard splays on the full tree with $O(1)$ overhead; pruning renames sentinels $(b,c)\leftarrow(v,b)$ by one splay; discarded outside material never re-enters the working tree; two explicit depth-1 repair macros handle boundary cases with 3 and 4 standard splays. Consequently the full access word $W$ (length $l = O(m+q)$, no insertions or deletions, every access a present physical key) satisfies
   $$P \le \operatorname{rot}_{\mathrm{splay}}(W) \quad (\text{Lemma 5.8}).$$

3. **The complete, unsplit word $W$ avoids one fixed permutation of length 72 (paper §6, full proof in the manuscript).**
   Rather than deleting "bad" accesses to obtain a subsequence, the proof keeps $W$ intact and colors each access by its role into three streams:
   - $H$ avoids `213` (preorder/search-tree monotonicity across working-tree boundaries and prunings);
   - $L$ avoids `312645` (a stack-frame push/read lemma: a push sequence avoiding `213` has top-of-stack read sequence avoiding `312645`);
   - $G$ is a shuffle of three non-increasing subsequences, so $\mathrm{LIS}(G) \le 3$ and $G$ avoids `1234`.

   An interleaving-substitution lemma (`α[β]`) then combines tag-wise avoidance into avoidance of the single fixed pattern
   $$\pi = (213[312645])[1234],\qquad |\pi| = 18 \times 4 = 72$$
   **by $W$ itself** (Theorem 6.9). Repeated keys in $W$ cause no trouble because Lean's pattern definition uses `StrictMono key`.

4. **Pattern-avoiding splay linearity + non-circular closing (paper §§7–8, full proofs in the manuscript).**
   The external Lean theorem gives one constant $C_s$ (depending only on $s$) bounding rotations of standard bottom-up splay on *every* successful-access word avoiding *any* pattern of size $s$, on *every* linearly ordered type. A length-normalization lemma (Lemma 7.1, Eq. (189)) pads or extends words to length $\tau = |\mathrm{elements}(t)|$ while preserving pattern avoidance and not decreasing rotation counts, bridging the length mismatch $l$ vs. $t$. This yields $P = O(m+q)$ with a universal constant (Eq. (192)). Substituting $X \le P_I + O(N+V)$ and $L_I = O(N+V)$ into $R \le c_0'N + c_1'(V+X)$ gives $R \le c_2 N + c_3 V$ with fixed constants $c_2, c_3$; **only then** setting $\delta = 1/(2c_3)$ in $V \le \delta R + c_\delta N$ yields $R = O(N)$ (and $V = O(N)$, $X = O(N)$) without circular absorption. Combined with $T = O(N) + O(R)$ and the explicit $\Omega(n\log n)$ construction, this proves Theorem 8.4.

## Trust boundary and epistemic status

Table 2 and Section 10.4 of `paper.pdf` give the extended discussion. In summary, there are **three distinct trust layers**, and readers should not conflate them:

| Layer | Components | Status and evidence |
|---|---|---|
| **1. Proved in this manuscript** | Combinatorial event-sum identity (Theorem 2.1, §2.4); fixed-tree substitution and boundary repair (§4); two-sentinel simulation and $P \le \operatorname{rot}_{\mathrm{splay}}(W)$ (§5); avoidance of the length-72 pattern by $W$ itself (§6); length normalization (Lemma 7.1, §7.4); non-circular closing algebra and $\Omega(n\log n)$ lower bound (§8). | **Full mathematical proofs are written out in the paper**, expanding ASTRA §§95–97 and §§106–108. They are **not** formalized in Lean. Supporting finite pointer identities and combinatorial primitives are checked by a runnable Python script (`verification/check_proof_primitives.py`). |
| **2. Imported LCT-side propositions** | Imported Propositions **3.1** (closed non-rotation budgets `K`, `sum B_u`, external `DfnSplay`, path-parent quantity `H`, `Q=O(K+H)`, `Z<=Q`, `T=O(N)+O(R)`), **3.2** (Eq. (18)), **3.3** (Eq. (25)), **3.4** (Eq. (85)), **3.8** (Eq. (174) encoding of `X` into a non-shared expression; Corollary 3.5 derives `V <= δR + c_δ N`). | **Assumed as inputs**, quoted from the research notes `notes/PROJECT_NOTES.md` and `notes/PROJECT_NOTES_ASTRA.md` with exact quantifiers, constant-fixing order, and line numbers in paper §3. Produced in an AI-assisted research process; **not Lean-formalized, not human-peer-reviewed, and not re-proved from scratch here**. If an imported proof were flawed, the theorem would depend on repairing it. |
| **3. External Lean splay linearity theorem** | `Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern` from `cslib-frontier` (`PatternLinear.lean`), stated verbatim with all binders in paper §7.1. Upstream provenance: adapted from Renfei Zhou's `orbitingflea/dynamically-suboptimal` and explicitly labeled upstream **"unrefereed AI-generated Lean 4 formalization"**. Upstream PR #12383 has automated non-author checks, which are **not** human peer review. | **Locally rebuilt from source** with official Lean `4.37.0` (commit `8ace68f1…`, 4,349 jobs, exit code 0). Audits performed locally: `#print axioms` yields only `[propext, Classical.choice, Quot.sound]`; exact statement-type `example` elaborations pass; transitive closure (54 `CslibFrontier` + 5 `Cslib` files) has 0 forbidden tokens (`sorry`, `axiom`, `admit`, `native_decide`, `unsafe`, etc.) and **54/54 GitHub blob SHA-1 matches**; differential test against an independent pointer-based Python splay: **14,634 splays, 31,466 rotations, 0 mismatches**. Remaining trust-base notes: mathlib `.olean`s came from the official binary cache (not built from source here), and `lake comparator`'s Linux `bubblewrap` sandbox was not run on Windows. Full logs in `verification/VERIFIED_OUTPUTS.md`. |

**Model-fidelity and conjecture boundary.**
- Kernel verification checks Lean's formal statement, not its informal interpretation. We inspected Lean's definitions (`focusSearch` fallback on absent keys—avoided here by the membership hypothesis `∀ x ∈ xs, x ∈ elements t`; strict BST `Ordered`; `elements` as a `Finset`; `splayUp` bottom-up pairing with rotation count equal to initial path depth) and backed model fidelity with the differential test above. Connecting pointer LCT auxiliary trees to Lean's functional `BinaryTree` by a machine-checked simulation is **not** done here; the paper's simulation bridge (Layers 1) is a mathematical proof.
- **No dynamic optimality** and **no BST dynamic finger conjecture for LCT auxiliary trees** are assumed anywhere. Cole's dynamic finger theorem (Cole 2000) is used (inside Imported Proposition 3.1) **only** for the external `DfnSplay` tree doing standard splay insertions and queries.
- Correctness tests (including large random and structured instances up to $n = 262{,}144$) validate the *implementation's output* and runtime behavior on samples; they are **not** evidence used in place of the asymptotic proof.

## Repository contents

| Path | Contents |
|---|---|
| [`paper.pdf`](paper.pdf), [`paper/`](paper/main.tex) | The 67-page informal preprint (Sections 1–10 in `paper/sec1.tex`–`paper/sec10.tex`, bibliography `paper/references.bib`). Root `paper.pdf` is the tracked PDF. |
| [`src/final_triplet.cpp`](src/final_triplet.cpp) | Authoritative LCT algorithm v3 (C++17). The theorem analyzes its **default** execution. |
| [`src/triplet_agg.py`](src/triplet_agg.py) | Standard-library-only Python mirror of the same specification (reads two Newick trees from stdin). |
| [`src/triplet_toptree.cpp`](src/triplet_toptree.cpp) | Independent static top-tree $O(n\log n)$ implementation, used only as a cross-check oracle. |
| [`tests/run_correctness.py`](tests/run_correctness.py) | SHA-256 source integrity check, $O(n^3)$ brute-force comparison, three-way cross-check, built-in invariant flags, and `--large` tests. |
| [`verification/`](verification/README.md) | Lean rebuild/axiom/statement/closure scripts (`VerifyAxioms.lean`, `audit_lean_closure.py`), pointer-splay differential tester (`check_splay_diff.py`), finite proof-primitive checker (`check_proof_primitives.py`), driver (`run_lean_verification.sh`), and recorded outputs. |
| [`notes/`](notes/README.md) | Original Chinese research logs (`PROJECT_NOTES.md`, `PROJECT_NOTES_ASTRA.md`, `PROJECT_NOTES_toptree.md`, archived `PROJECT_NOTES_TRASH.md`) with a reading guide separating live proof steps from superseded branches, plus provenance and checksum records. |
| [`build_paper.py`](build_paper.py) | Rebuilds `paper.pdf` from `paper/*.tex` and `references.bib`. |
| [`LICENSE`](LICENSE) | Apache License 2.0. |

## Quick start

### Input, output, and compiling

Each program reads **two rooted binary Newick trees** sequentially from standard input, each ending with `;`, on the same set of leaf labels:
- Leaf labels are arbitrary nonempty strings excluding whitespace and `( ) , : ;`, matched by exact string equality.
- Whitespace is skipped between tokens; optional internal-node labels and `:branch-length` values after `)` or after a leaf label are skipped.
- Internal nodes must be binary (each `)` combines two subtrees). On mismatched leaf sets, missing labels, or a leaf mapping to an internal node, the C++ program aborts on stderr with exit code `2`.
- Output is a single integer, the common-triplet count $C(T_1,T_2)$ ($0$ if $n<3$). Diagnostics go to stderr unless `--quiet` is passed.

**Use the default invocation (no mode flags)** when testing the algorithm proved here: default mode includes the early-stopping `access` analyzed in the paper.

```bash
# Compile LCT v3 (C++17)
g++ -O2 -std=gnu++17 src/final_triplet.cpp -o final_triplet

# Two verified examples (outputs 4 and 0)
printf '((a,b),(c,d));\n((a,b),(c,d));\n' | ./final_triplet --quiet    # -> 4
printf '((a,b),(c,d));\n((a,c),(b,d));\n' | ./final_triplet --quiet    # -> 0

# Python mirror (standard library only)
printf '((a,b),(c,d));\n((a,c),(b,d));\n' | python src/triplet_agg.py  # -> 0

# Static top-tree oracle (-include cassert is needed because the unmodified file uses assert without <cassert>)
g++ -O2 -std=gnu++17 -include cassert src/triplet_toptree.cpp -o triplet_toptree
printf '((a,b),(c,d));\n((a,b),(c,d));\n' | ./triplet_toptree           # -> 4
```

Built-in verification flags of `final_triplet.cpp` (add self-checks only; they do not change algorithm semantics):
- `--quiet`: suppress stderr diagnostics.
- `--ref`: also compute the naive per-event reference formula, print `ref=... decorDiff=...`, and exit with code `3` on disagreement.
- `--check`: assert compressed-edge length (`elen`) invariants.
- `--check2`: assert single-count aggregate invariants after every event.

Debug/A/B flags present in the source (`--nostop`, `--oldproj`, `--ppstop`, `--trace`) change or instrument the execution path; in particular `--nostop` disables the early-stopping access and is **not** the algorithm variant analyzed in the paper.

### Running tests and proof-primitive checks

Requires Python 3 (standard library only) and `g++`. C++ binaries are compiled into a temporary directory that is deleted on exit.

```bash
# Source SHA-256 check + 500 exact brute-force pairs + 130 three-way pairs + built-in invariant flags
python tests/run_correctness.py

# Also run exact LCT C++ vs static Top Tree cross-checks at n = 131,072 and n = 262,144
python tests/run_correctness.py --large

# Finite pointer identities and combinatorial lemma checks (no Lean needed, ~3 seconds, seed 20261228)
python verification/check_proof_primitives.py
```

Recorded runs on this machine (`verification/VERIFIED_OUTPUTS.md`, Sections 7–8): 500/500 exact brute-force pairs matched, 130/130 three-way cross-checks (LCT C++, LCT Python, static top tree) matched, `--ref` passed 40/40 and `--check/--check2` passed 30/30 with zero invariant failures, and all four large cross-check pairs up to $n = 262{,}144$ matched exactly. `check_proof_primitives.py` reports `ALL PROOF-PRIMITIVE CHECKS PASSED (0 failures)`.

### Rebuilding `paper.pdf`

Requires a LaTeX distribution with `pdflatex` and `bibtex` (MiKTeX or TeX Live):

```bash
python build_paper.py
```

`build_paper.py` checks `paper/*.tex` for non-ASCII characters, duplicate labels, and missing bibliography keys, runs `pdflatex → bibtex → pdflatex → pdflatex` inside `paper/`, fails on undefined references/citations or LaTeX errors, and copies `paper/main.pdf` to the root `paper.pdf`.

### Rerunning the Lean verification

Lean toolchains, mathlib `.olean` caches, and `.lake` build directories are intentionally **not** committed to this repository.

On an existing `cslib-frontier` checkout at commit `f0eaf35eb76b91b54f5f62da8358e3f423a724d5` with its 10 `lake-manifest.json` dependencies at their pinned revisions and mathlib `.olean` files present, using official Lean `4.37.0` (Git Bash on Windows or Bash on Linux):

```bash
export CSLF_ROOT=/path/to/cslib-frontier-checkout
export LEAN_BIN_DIR=/path/to/lean-4.37.0/bin   # or put lean and lake on PATH

# Offline by default (builds target from source if needed, checks axioms & types,
# runs pointer-splay differential test, scans closure & forbidden tokens):
bash verification/run_lean_verification.sh

# Optional: also query GitHub's tree API once to verify 54/54 blob SHA-1s:
CHECK_GITHUB=1 bash verification/run_lean_verification.sh
```

For step-by-step from-scratch setup (installing `leanprover/lean4:v4.37.0` via `elan`, checking out the pinned commit and all 10 dependencies at exact revisions, fetching mathlib's official `.olean` cache, and compiling `PatternLinear` locally from source), follow **Steps A–D** in [`verification/README.md`](verification/README.md).

## Human and AI contributions

This project was carried out jointly by the human author and AI systems. Model names below are recorded **exactly as stated by the author**; verbatim author statements are archived in [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md) and in Section 9 of [`notes/PROJECT_NOTES.md`](notes/PROJECT_NOTES.md) (kept there as provenance archives rather than reproduced on this page).

| Part of the work | Attributed contributors / tools |
|---|---|
| LCT algorithm concept, overall direction, and continuous discussion of mathematics and implementation | The human author (`PokomoDD`), working and discussing throughout with AI systems. |
| Early research note (`notes/PROJECT_NOTES_TRASH.md`) | Mostly `deepseek v4.1 flash 1017`; also `flash 1214`, occasional supporting help from `minimax M4`, and part by `kimi K3.1 pro`. |
| Condensed specification (`notes/PROJECT_NOTES.md`, lines 1–286) | `kimi K3.1 pro` and `kimi K3.2 Flash` (attribution confirmed by the author on 2026-12-28 and recorded in Section 9). |
| Main proof log (`notes/PROJECT_NOTES_ASTRA.md`, 4,791 lines, including the final non-shared expression reduction, length-72 pattern, and closing argument) | `GPT 6.3-Astra`. |
| Algorithm implementations (`src/final_triplet.cpp`, `src/triplet_agg.py`, `src/triplet_toptree.cpp`) | Written by AI coding tools under the human author's algorithm concept and direction. `src/final_triplet.cpp` includes the `DfnSplay` standard-splay-insertion fix documented in `notes/PROJECT_NOTES.md` §3.1. |
| Manuscript preparation and proof expansion (paper §§1–10, Sections 4–8 full write-ups), local Lean source rebuild and audits, verification and test scripts, PDF and repository setup (2026-12-28) | `kimi K3.2 Flash`, directed by the human author and explicitly attributed to `kimi K3.2 Flash` by the author. |
| External splay pattern-avoidance linearity theorem (Lean 4) | Renfei Zhou's AI-generated Lean 4 formalization in `orbitingflea/dynamically-suboptimal` (commit `cec89367d5137bf8334b522171bdb377db2ac8cf`), adapted into `cslib-frontier` (`PatternLinear.lean`, copyright header `2026 Renfei Zhou`, Apache 2.0). Quoted externally by the research notes, not derived inside them. |

## Integrity checksums and local-path redaction

For privacy on this public repository, local absolute filesystem paths are redacted **in-line** in the published copies: 12 lines of `notes/PROJECT_NOTES_TRASH.md` replace local disk paths with `<REDACTED_LOCAL_PATH>`, comment line 1048 of `src/final_triplet.cpp` writes plain `g++` in place of a local compiler path, and one recorded toolchain directory in `verification/VERIFIED_OUTPUTS.md` is replaced by `<REDACTED_LOCAL_TOOLCHAIN_DIR>`. No line is added or removed in any source file or research note, so every line number cited in the paper remains exact, and no executable code or semantics changed. `notes/PROJECT_NOTES_ASTRA.md`, `notes/PROJECT_NOTES_toptree.md`, `src/triplet_agg.py`, and `src/triplet_toptree.cpp` are byte-identical to the research originals.

`tests/run_correctness.py` asserts the published source hashes below at startup. Pre-redaction original hashes for cross-checking are listed in [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md) §4.

<details>
<summary>SHA-256 checksums of published files (click to expand)</summary>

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

## Citation and license

This manuscript is an informal preprint hosted on GitHub and is not peer-reviewed. When citing it, please specify that status and the commit hash you read:

```bibtex
@misc{lct_triplet_bound_2026,
  author       = {PokomoDD},
  title        = {Worst-Case {$\Theta(n\log n)$} Time for a Link-Cut Tree Algorithm for Common Triplet Counting: An Informal Preprint with an Explicitly Delineated Proof Boundary and Local {L}ean Re-verification},
  year         = {2026},
  howpublished = {Informal preprint (GitHub)},
  url          = {https://github.com/PokomoDD/lct-triplet-bound},
  note         = {Joint human--AI research; model and human contributions are documented in the repository}
}
```

Substantive corrections or updates will be recorded transparently in the repository's commit history and noted in this README.

Repository code and documentation are released under the **Apache License 2.0** ([`LICENSE`](LICENSE)). The external Lean module `PatternLinear.lean` quoted from `cslib-frontier` is Apache-2.0 upstream, with its copyright notices and adaptation attribution retained by its respective authors as documented in `paper.pdf` §7.2 and `verification/README.md`.
