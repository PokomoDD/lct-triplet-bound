# Worst-Case $\Theta(n\log n)$ Time for a Link-Cut Tree Algorithm for Common Triplet Counting

**An informal preprint with an explicitly delineated proof boundary and local Lean re-verification.**
Prepared for GitHub only — **not submitted to arXiv**.

- **Manuscript (PDF):** [`paper.pdf`](paper.pdf) (67 pages, compiled from [`paper/main.tex`](paper/main.tex), Sections 1–10 in `paper/sec1.tex`–`paper/sec10.tex`, bibliography in `paper/references.bib`)
- **Algorithm source (authoritative):** [`src/final_triplet.cpp`](src/final_triplet.cpp) (LCT algorithm v3), with a pure-Python mirror [`src/triplet_agg.py`](src/triplet_agg.py) and an independent static-top-tree oracle [`src/triplet_toptree.cpp`](src/triplet_toptree.cpp)
- **Research notes (original Chinese logs):** [`notes/`](notes/) — reading guide in [`notes/README.md`](notes/README.md)
- **Model and human contributions (exact attributions and author quotes):** [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md)
- **Independent verification of the external Lean theorem:** [`verification/README.md`](verification/README.md), verbatim outputs in [`verification/VERIFIED_OUTPUTS.md`](verification/VERIFIED_OUTPUTS.md)

---

## 中文快速上手（Quickstart in Chinese）

### 这个仓库做了什么、没主张什么

1. **研究对象**：作者（人类）提出并实现（与 AI 协作）的一种特定 LCT 三叶树算法 **v3**（`src/final_triplet.cpp`）：对 $T_1$ 做重轻分解，按 $T_2$ 的 dfn 升序批量插入轻子树叶，用 LCT 维护活跃叶在 $T_2$ 上的压缩虚拟树，并用外置标准 splay 树 `DfnSplay` 做 dfn 顺序查询。
2. **结论**：在指针模型、哈希表期望/均摊 $O(1)$（原始输入字符扫描另计 $O(S)$）下，证明**该算法本身**的最坏情况运行时间为 $\Theta(n\log n)$。程序输出公共有根三叶数 $C(T_1,T_2)$；二叉树的 rooted triplet distance 为 $\binom{n}{3}-C(T_1,T_2)$。
3. **明确不主张“首次单 log”**：公共三叶计数/三叶距离的 $O(n\log n)$ 算法早已存在（HDT 方法、借鉴四叶距离的方法；无根四叶单 log 更早）。本仓库附带独立的静态 top tree 实现（`src/triplet_toptree.cpp`）仅供交叉对拍与说明技术背景，复杂度证明不依赖它。标准 LCT 摊还分析对该算法只给出 $O(n\log^2 n)$，此前其是否为最坏 $O(n\log n)$ 是开放的。
4. **信任边界必须看清**（详见下文英文表格与论文 Table 2）：
   - **Imported LCT 侧命题**（预算闭合、式 (18)(25)(85) 与式 (174) 的非共享 `JOIN/CUT` 编码）来自 AI 参与的研究笔记：**未在 Lean 中形式化、未经人类同行评审、本文未从头重证**；
   - **外部 splay 模式回避线性定理**引自 `cslib-frontier`（上游原文标注 `"unrefereed AI-generated Lean 4 formalization"`，源自 Renfei Zhou 的仓库）：**已在本机用官方 Lean 4.37.0 从源码重新编译**，内核公理只有 `[propext, Classical.choice, Quot.sound]`，传递闭包扫描无 `sorry`/自定义公理，54/54 个源文件 GitHub blob SHA-1 匹配，并通过 14,634 次 splay 的独立指针对拍（0 不一致）；
   - **本文完整写出的数学证明**（事件和恒等式、单树与双哨兵模拟、访问词 $W$ 本身避固定长度 72 模式 $\pi=(213[312645])[1234]$、长度归一化、闭账常数次序与下界构造）给出完整推导，但**未做 Lean 形式化**；其中有限指针恒等式附带可运行脚本验证。
   - **不使用** splay 动态最优性，也不假设 LCT 辅助 splay 树满足 BST 动态手指猜想（Cole 的动态手指定理只用于外置 `DfnSplay`）。
5. **模型归属**：本次 2026-12-28 的整理、证明展开、Lean 本地重建与审计、测试与论文/仓库构建，经作者明确确认归属于 **`kimi K3.2 Flash`**，且已按作者要求以纯末尾追加方式写入 `PROJECT_NOTES.md` 第 9 节（原件第 1–286 行一字未动）。各笔记模型分工原话与确认原话见 [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md)。
6. **公开副本隐私脱敏与仓库状态**：公开仓库中的所有本机绝对路径已做**同行内**脱敏（`PROJECT_NOTES_TRASH.md` 中 12 行本地磁盘路径替换为 `<REDACTED_LOCAL_PATH>`，`src/final_triplet.cpp` 注释行 1048 的本地编译器路径替换为 `g++`，日志中的工具链目录路径替换为 `<REDACTED_LOCAL_TOOLCHAIN_DIR>`），**不增删任何一行、代码语义不变**，因此论文引用的所有行号仍然准确；脱敏前后的 SHA-256 对照见下文英文第 6 节与 `notes/PROVENANCE_AND_CONTRIBUTIONS.md` §4。工作区原始文件未做脱敏（仅 `PROJECT_NOTES.md` 有作者要求的第 9 节归属追加）。论文 PDF 已更新且作者栏仍为占位 `PokomoDD`；本仓库已上传至 GitHub 公开仓库（后续脱敏版本同步更新远端），不提交 arXiv。

### 编译与运行算法

输入：标准输入连续读入两棵**有根二叉** Newick 树（以 `;` 结尾），叶标签可以是任意非空字符串（不含空白与 `( ) , : ;`），两树叶子集合必须完全相同；内节点名与 `:分支长` 可选并会被跳过。输出：单个整数 $C(T_1,T_2)$（$n<3$ 时输出 `0`）。默认模式（不加任何 flag）就是被分析的 v3 算法（保留 early-stopping `access`）。

```bash
# 编译 LCT v3（C++17）
g++ -O2 -std=gnu++17 src/final_triplet.cpp -o final_triplet

# 运行示例（已实测输出 4 和 0）
printf '((a,b),(c,d));\n((a,b),(c,d));\n' | ./final_triplet --quiet    # -> 4
printf '((a,b),(c,d));\n((a,c),(b,d));\n' | ./final_triplet --quiet    # -> 0

# Python 语义镜像（只用标准库，同样从 stdin 读两棵 Newick）
printf '((a,b),(c,d));\n((a,c),(b,d));\n' | python src/triplet_agg.py  # -> 0

# 独立静态 top tree（仅作正确性 oracle；文件内用了 assert 但未 include <cassert>，故加 -include cassert）
g++ -O2 -std=gnu++17 -include cassert src/triplet_toptree.cpp -o triplet_toptree
printf '((a,b),(c,d));\n((a,b),(c,d));\n' | ./triplet_toptree           # -> 4
```

`final_triplet.cpp` 常用内置校验 flag（**不改变算法语义，只增加自检**）：
- `--quiet`：不输出 stderr 诊断；
- `--ref`：额外跑逐事件朴素参考公式，打印 `ref=... decorDiff=...`，不一致时返回码 `3`；
- `--check` / `--check2`：检查压缩边长度闭包不变量 / 逐事件单重计数聚合不变量；
- （源码里另有 `--nostop`、`--oldproj`、`--ppstop`、`--trace` 等调试/消融 flag，其中 `--nostop` 会关掉被分析的 early-stopping access，**不是**本文证明的默认算法流程。）

### 跑正确性测试与证明基元检查

只需 Python 3、标准库和 `g++`（测试脚本在系统临时目录编译，不在仓库内留 `.exe`）：

```bash
# 严格核对 3 个源码 SHA-256 + 500 组精确暴力对拍 + 130 组三方对拍 + --ref/--check/--check2 自检
python tests/run_correctness.py

# 额外跑 n=131072 与 n=262144 的 LCT C++ vs 静态 Top Tree 大规模精确对拍
python tests/run_correctness.py --large

# 有限指针恒等式与组合基元检查（无需 Lean，约 3 秒；种子 20261228）
python verification/check_proof_primitives.py
```

本机最近一次 `--large` 结果（原样日志见 [`verification/VERIFIED_OUTPUTS.md`](verification/VERIFIED_OUTPUTS.md) §7）：源码哈希全 `[OK]`；精确暴力 **500/500**；LCT C++ / LCT Python / Top Tree 三方对拍 **130/130**；`--ref` **40/40**、`--check/--check2` **30/30**（0 内部不变量失败）；大规模至 $n=262{,}144$ 四组精确整数完全一致。上述实测只用于正确性验证，**不**作为渐近复杂度证明依据。

### 重新编译论文 PDF

需要 LaTeX 发行版（MiKTeX 或 TeX Live，含 `pdflatex` 与 `bibtex`）：

```bash
python build_paper.py
```

该脚本先检查 `paper/*.tex` 纯 ASCII、`\label` 无重复、`\cite` 键都在 `paper/references.bib` 中，然后在 `paper/` 内执行 `pdflatex → bibtex → pdflatex → pdflatex`，检查无未定义引用/文献/编译错误后，把 `paper/main.pdf` 复制为根目录 `paper.pdf`（仓库跟踪的正式 PDF 是根目录的 `paper.pdf`）。也可手动在 `paper/` 下依次运行上述四条命令。

### 以后由作者本人发布到 GitHub（助手未执行推送）

本仓库已完成本地提交（提交身份仅用单条命令参数指定为 `PokomoDD <362578435+PokomoDD@users.noreply.github.com>`，**未修改任何全局或仓库 git config 文件**）。如果之后你想推到自己的 GitHub（建议先确认 `paper/main.tex` 中 `\author` 的占位 `PokomoDD` 是否要换成正式署名/单位，以及是否与你在推进的更正式项目冲突）：

```bash
# 方式 A：已安装并登录 GitHub CLI（gh auth login），一条命令建远程仓库并推送当前 main
gh repo create PokomoDD/lct-triplet-bound --public --source=. --remote=origin --push

# 方式 B：你先在 GitHub 网页建好空仓库，再手动关联并推送
# git remote add origin https://github.com/PokomoDD/lct-triplet-bound.git
# git push -u origin main
```

如果之后还想修改提交署名（只影响本仓库以后的新提交）：

```bash
git config user.name "你想要的署名"
git config user.email "你的邮箱或 GitHub noreply 邮箱"
```

---

## English Overview

### 1. Scope and non-claims

We study one specific algorithm (v3, `src/final_triplet.cpp`) for counting common rooted triplets between two rooted binary phylogenetic trees $T_1, T_2$ on the same $n$ leaf labels:
- heavy/light decomposition on $T_1$ (`heavy` = child with larger leaf count, ties to the left child);
- batched insertion of light-subtree leaves ($B_u$, $|B_u| = k_u \le h_u = |H_u|$) in ascending $T_2$ depth-first order into a link-cut tree (LCT) maintaining the compressed virtual tree of the active leaves in $T_2$;
- an external standard splay tree (`DfnSplay`) maintaining active nodes in $T_2$ dfn order for predecessor/successor queries and standard splay insertions.

The program outputs the common-triplet count $C(T_1,T_2)$ (equivalently $A(T_1,T_2)$). For binary trees the rooted triplet distance is
$$d_{\mathrm{trip}}(T_1,T_2) = \binom{n}{3} - C(T_1,T_2).$$

We prove that, **relative to the explicitly imported LCT-side propositions and the quoted external Lean splay theorem stated below**, the worst-case running time of **this LCT algorithm** over all rooted binary tree shapes and leaf-label permutations is $\Theta(n\log n)$.

We explicitly do **not** claim:
- the first $O(n\log n)$ algorithm for triplet counting / triplet distance (HDT and related single-log methods existed, and quartet single-log methods predated them; see `tab:prior-art` / Table 1 of the paper and references `[BrodalEtAl2013SODA, BrodalFagerbergPedersen2004, SandEtAl2013Biology, SandEtAl2013BMC, AlstrupEtAl2005TopTrees]`);
- dynamic optimality of splay, or the BST dynamic finger conjecture for LCT auxiliary trees (Cole's dynamic finger theorem is used **only** for the external `DfnSplay` tree performing standard splay insertions/queries);
- a full Lean formalization of the theorem, or human peer review of the AI-generated research notes and of the external formalization.

**Cost model.** Pointer/node model ($O(1)$ pointer field read/write, comparison, node allocation from object pools, single rotation); hash tables for leaf-label lookup assumed **expected/amortized $O(1)$** (no worst-case guarantee under adversarial hash collisions); scanning the $S$ input characters of the two Newick strings adds a separate $O(S)$ term. Worst case $T_{\max}(n)$ maximizes over input tree shapes and leaf-label assignments, with constants independent of $n$ and the input.

### 2. Trust boundary and epistemic map (the most important table in this README)

| Component | Status | Where | What was independently checked |
|---|---|---|---|
| Combinatorial identity $C(T_1,T_2)=\sum_{u\text{ internal}} E_{\text{event}}(H_u,B_u)$ | Proved in full in this paper | Thm. 2.1 (`sec2.tex`) | Also cross-checked against naive $O(n^3)$ brute force and built-in `--ref` |
| Closed non-rotation / external-splay / path-parent budgets (`K`, `sum B_u`, `DfnSplay`, `H`, `Q`, `Z`); `T = O(N) + O(R)` | **Imported Proposition 3.1** from research notes | `sec3.tex` (`imp:basic-budgets`); `PROJECT_NOTES.md` §§2.3, 4.1–5 | Summarized in notes and paper; **not** Lean-formalized, **not** human-refereed, not re-proved here |
| First-touch / path-union inequality (18), reduction `R <= c_0' N + c_1'(V+X)`, `V <= δR + c_δ N` for arbitrary pre-fixed `δ > 0` (from Eq. (85)), and encoding of residual `X` into a non-shared `JOIN/CUT` expression (`N <= L_I = O(N+V)`, `X <= P_I + O(N+V)`, Eq. (174)) | **Imported Propositions 3.2, 3.3, 3.4, 3.8** from ASTRA notes | `sec3.tex` (`imp:eq18`, `imp:eq25`, `imp:eq85`, `imp:eq174`); `PROJECT_NOTES_ASTRA.md` §§10, 12, 34, 45, 89, 99, 101, 108 | Exact quantifier and constant-fixing order stated in `sec3.tex`; **not** Lean-formalized, **not** human-refereed |
| Substitution lemma, boundary repair, interface, two-sentinel invariants, Eq. (167) (`full CUT rotations = P + q`), skip-`b` counterexample, prune rename `(b,c)<-(v,b)`, outside-material non-reentry, repair macros A & B, simulation correctness, `P <= rot_splay(W)` with `t,l = O(m+q)` | **Proved in full in this paper**, expanding ASTRA §§95–97 and §107 | Sections 4–5 (`sec4.tex`, `sec5.tex`) | Finite pointer identities verified by `verification/check_proof_primitives.py` (2,224/2,224 for (167), 2,036/2,036 for prune, 1,000/1,000 for each repair macro, plus explicit trees with gap markers during preparation) |
| Pattern avoidance of the **full unsplit access word `W` itself** (no access deletion, no re-ranking): `H` avoids `213`, `L` avoids `312645`, `LIS(G) <= 3`, interleaving substitution `alpha[beta]`, giving avoidance of fixed `π = (213[312645])[1234]` of length 72 | **Proved in full in this paper**, following ASTRA §107 | Section 6 (`sec6.tex`) | Finite six-frame stack check (`|push Av(213)|=132`, 719 composite reads, unique missing `312645`) and exhaustive 74,088 interleavings of small patterns + repeated-key tests + positive control in `check_proof_primitives.py` |
| Linearity of standard bottom-up splay on pattern-avoiding successful-access words of length `τ` (allows repeated keys in word, word length = distinct key count `τ`; single constant `C_s` uniform over all patterns `π` of size `s` and all linear orders `α`) | **External theorem quoted from `cslib-frontier`** (`Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern`) | Section 7 (`sec7.tex`), exact statement transcribed verbatim | **Local source rebuild** with official Lean 4.37.0 (commit `8ace68f1...`, `4349 jobs`, `BUILD_EXIT=0`); `#print axioms` = `[propext, Classical.choice, Quot.sound]` only; `example ... exact` statement-type checks; closure of 54 `CslibFrontier` + 5 `Cslib` files has 0 `sorry`/`axiom`/`admit`/`native_decide`/`unsafe`/`implemented_by`/`extern` tokens and **54/54 GitHub blob SHA-1 match**; differential test vs independent Python pointer splay: 14,634 splays, 31,466 rotations, **0 mismatches** |
| Length normalization (`l < τ` or `l > τ` padding into words of length `τ` without changing pattern avoidance or decreasing rotation counts), giving Eq. (189) `rot(W) <= C_s max{t,l}` | Proved in full in this paper | Section 7.4 (`lem:length-norm`) | Uses substitution lemma (`lem:subst`) and injectivity-preserving tree copy; pure mathematical proof |
| Non-circular closing constants (`δ = 1/(2 c_3)` fixed **after** `c_2, c_3` from `R <= c_2 N + c_3 V`) giving `R = O(N)`, `V = O(N)`, `X = O(N)`; constructive `Ω(n log n)` lower bound (`(n/8) log_2 n` forced light-leaf insertions) giving `T_max(n) = Θ(n log n)` (Eq. (194)) | Proved in full in this paper (given the imported propositions and external Lean theorem above) | Section 8 (`sec8.tex`, `thm:theta`) | Algebra and quantifier order checked explicitly; lower-bound construction stated geometrically |

**Provenance and review status of the external Lean theorem (stated without upgrading):**
- Originates in Renfei Zhou's repository `orbitingflea/dynamically-suboptimal` (commit `cec89367d5137bf8334b522171bdb377db2ac8cf`, 2026-12-07, Apache 2.0), adapted into `cslib-frontier` (`CslibFrontier/DataStructure/SplayTree/PatternLinear.lean`, checkout commit `f0eaf35eb76b91b54f5f62da8358e3f423a724d5`, header `Copyright (c) 2026 Renfei Zhou`).
- Upstream manual (`manual/sources.md`, anchor `zhou2026dynamicallysuboptimal`) labels it verbatim: **"unrefereed AI-generated Lean 4 formalization"**.
- Upstream PR #12383 contains **automated non-author review checks**, which we explicitly distinguish from human peer review.
- Kernel verification establishes that the formal statement follows from Lean's logic with only `propext`, `Classical.choice`, `Quot.sound`. It does **not** by itself prove that (a) the formal definitions match every informal convention, or (b) Lean's functional `BinaryTree` splay refines pointer LCT auxiliary splay trees by a machine-checked simulation proof. For (a) we inspected the source definitions (`focusSearch` fallback behavior, `Ordered` strict BST, `elements` `Finset`, `AvoidsListPattern`/`ContainsListPattern` with `StrictMono time` and `StrictMono key`) and ran the 14,634-splay differential test; for (b) the bridge from pointer splays to local bottom-up splays is the paper's mathematical proof in Sections 4–5.
- Practical trust base caveats recorded honestly: mathlib `.olean` artifacts were fetched from the official `cache.mathlib.org` binary cache for the pinned mathlib commit rather than compiling all of mathlib from source; `lake comparator`'s Linux `bubblewrap` sandbox was **not** run on this Windows machine; forbidden-keyword scanning is token-based and complemented by the authoritative `#print axioms` audit. See `sec7.tex` §7.3 and `sec10.tex` §10.4 (`sec:limitations`).

### 3. Human and AI contributions (exact model names, verbatim author statements)

Full details and verbatim Chinese quotes: [`notes/PROVENANCE_AND_CONTRIBUTIONS.md`](notes/PROVENANCE_AND_CONTRIBUTIONS.md) and appended Section 9 of [`notes/PROJECT_NOTES.md`](notes/PROJECT_NOTES.md).

Author's first attribution statement (2026-12-28, verbatim):

> 具体的贡献：全程由我（用户）与AI讨论实现，早期PROJECT_NOTE（更名为PROJECT_NOTE_TRASH）是deepseek v4.1 flash 1017（大部分）和flash 1214、minimax M4（偶尔帮忙打下手）、以及一部分kimi K3.1 pro的成果。现PROJECT_NOTE是精简了之后，kimi K3.1 pro和kimi K3.2 Flash（如果这几天你也写了的话）的成果。最重要的那个PROJECT_NOTE_ASTRA是GPT 6.3-Astra的成果。

Author's follow-up on the same day (verbatim), resolving the parenthetical and requesting entry into `PROJECT_NOTE`:

> 继续，你这些工作也是归于kimi K3.2 flash且需要写进PROJECT_NOTE的

Summary of confirmed attribution:
- **Algorithm concept and overall research direction:** the human author (proposed the LCT approach; never claimed first single-log triplet distance/counting).
- **Early `PROJECT_NOTE` (now `notes/PROJECT_NOTES_TRASH.md`):** mostly **`deepseek v4.1 flash 1017`**, also **`flash 1214`**, occasional supporting help by **`minimax M4`**, and part by **`kimi K3.1 pro`**.
- **Condensed `PROJECT_NOTES.md` (lines 1–286):** **`kimi K3.1 pro`** and **`kimi K3.2 Flash`** (confirmed unconditionally by the follow-up quote above). The attribution confirmation was appended as Section 9 of `PROJECT_NOTES.md` (identical attribution text appended to the workspace original and to this repository's copy; lines 1–286 are unchanged). This public repository copy later received one additional redaction footnote at the end of Section 9 documenting the path redactions in Section 6.
- **`notes/PROJECT_NOTES_ASTRA.md` (4,791 lines, Sections 1–108, final reduction to non-shared expressions and the length-72 forbidden pattern):** **`GPT 6.3-Astra`**. Contains no local filesystem paths and is kept **byte-identical** to the workspace original (never edited). (`PROJECT_NOTES_TRASH.md` in this public copy has local disk paths redacted in-line; see Section 6.)
- **2026-12-28 Qoder Desktop session** (manuscript writing and full proof expansion of Sections 4–8, external Lean theorem local source rebuild and audits, bibliography verification, correctness and primitive test scripts, PDF build, local Git repository setup, and this provenance documentation): attributed explicitly by the human author to **`kimi K3.2 Flash`**, working under the human author's direction and task instructions.
- **Algorithm implementations (`src/final_triplet.cpp`, `src/triplet_agg.py`, `src/triplet_toptree.cpp`):** implemented jointly by the human author and AI coding assistants under the human author's concept (author notes the top-tree implementation was also produced with AI assistance); `src/final_triplet.cpp` includes the one authorized `DfnSplay` insertion repair documented in `PROJECT_NOTES.md` §3.1.
- **External Lean splay linearity theorem:** Renfei Zhou's AI-generated Lean 4 formalization (`orbitingflea/dynamically-suboptimal`), adapted by `cslib-frontier` — **not** written by `GPT 6.3-Astra` inside ASTRA (ASTRA quoted it externally).

### 4. Repository map

```text
lct-triplet-bound/
├── README.md                     # This file (Chinese quickstart + full English reference)
├── LICENSE                       # Apache-2.0
├── .gitignore                    # Ignores LaTeX intermediates, *.exe, __pycache__, splay_cases.txt
├── .gitattributes                # Keeps src/ and original notes/ line endings untouched so SHA-256s hold everywhere
├── paper.pdf                     # Compiled informal preprint (canonical PDF, tracked in Git)
├── build_paper.py                # Pre-checks + pdflatex/bibtex/pdflatex×2 + copies paper/main.pdf -> paper.pdf
├── paper/
│   ├── main.tex                  # Preamble, macros, theorem environments, abstract, \input{sec1..10}
│   ├── sec1.tex ... sec10.tex    # Ten sections (pure ASCII LaTeX sources)
│   └── references.bib            # Verified bibliography entries (DOIs/venues checked against live APIs)
├── src/                          # Algorithm sources (code/semantics unchanged; 1 comment path redacted in final_triplet.cpp)
│   ├── final_triplet.cpp         # LCT v3 algorithm (C++17)
│   ├── triplet_agg.py            # Python mirror of the same specification (stdlib only)
│   └── triplet_toptree.cpp       # Independent static top-tree O(n log n) oracle (C++17; compile with -include cassert)
├── tests/
│   └── run_correctness.py        # SHA-256 check + brute force + 3-way cross-check + --ref/--check/--check2 (+ --large)
├── verification/                 # Local verification of the external Lean theorem and proof primitives
│   ├── README.md                 # Full from-scratch Lean reproduction instructions and epistemic caveats
│   ├── VERIFIED_OUTPUTS.md       # Verbatim stdout logs recorded on this machine
│   ├── VerifyAxioms.lean         # #print axioms, exact statement-type `example` checks, #eval cases
│   ├── check_splay_diff.py       # Independent Python pointer splay for differential testing
│   ├── audit_lean_closure.py     # Transitive import closure, forbidden tokens, GitHub blob SHA-1 check
│   ├── check_proof_primitives.py # Pure-Python checks of (167), prune, repairs, stack lemma, substitution, LIS(G)
│   └── run_lean_verification.sh  # One-command driver on an existing cslib-frontier checkout
└── notes/                        # Research notes and reading/provenance guides
    ├── README.md                 # Guide to live vs superseded branches in the ASTRA log
    ├── PROVENANCE_AND_CONTRIBUTIONS.md  # Verbatim Chinese author quotes, model attribution, SHA-256s
    ├── PROJECT_NOTES.md          # Condensed spec (lines 1–286 unchanged + §9 attribution and redaction note)
    ├── PROJECT_NOTES_ASTRA.md    # Main 4,791-line proof log by GPT 6.3-Astra (byte-identical to original)
    ├── PROJECT_NOTES_toptree.md  # Static top-tree derivation notes (byte-identical to original)
    └── PROJECT_NOTES_TRASH.md    # Archived early PROJECT_NOTE (12 local disk paths redacted in-line; line numbers unchanged)
```

### 5. Reproducing the Lean verification

We intentionally do **not** commit multi-gigabyte Lean toolchains, mathlib `.olean` caches, or `.lake` build directories.

**Quick checks without Lean installed:**
```bash
python verification/check_proof_primitives.py
python verification/audit_lean_closure.py --help   # see flags for running against a local checkout
```

**Full Lean checks on an existing checkout** of `cslib-frontier` at commit `f0eaf35eb76b91b54f5f62da8358e3f423a724d5` (with its 10 `lake-manifest.json` dependencies checked out at exact revisions and mathlib `.olean` cache present), using official Lean `4.37.0` (from Git Bash on Windows, or Bash on Linux):

```bash
export CSLF_ROOT=/path/to/cslf-src
export LEAN_BIN_DIR=/path/to/lean-4.37.0-windows/bin   # directory containing lean/lake (or put them on PATH)
# Default runs offline; optional CHECK_GITHUB=1 also queries the GitHub tree API once
# to verify the 54 CslibFrontier GitHub blob SHA-1s:
CHECK_GITHUB=1 bash verification/run_lean_verification.sh
```

For **building the checkout from scratch** (installing `leanprover/lean4:v4.37.0` via `elan`, cloning `cslib-frontier` and pinned dependencies without touching global git config, fetching mathlib cache from `cache.mathlib.org`, building `PatternLinear` locally with `lake --no-cache -K enableArtifactCache=false build +CslibFrontier.DataStructure.SplayTree.PatternLinear:olean`), follow Step A–Step D in [`verification/README.md`](verification/README.md). Note that `verification/run_lean_verification.sh` defaults subprocess `GIT_CONFIG_GLOBAL` to `/dev/null` when invoking `git` and never edits git config files.

### 6. Integrity hashes (SHA-256)

**Privacy redaction on this public copy (line numbers and code semantics unchanged).** All local absolute filesystem paths have been redacted **in-line** (no line added or removed in source files or research notes, so every line number cited in the paper is unchanged):
- `src/final_triplet.cpp`: only comment line 1048 had a local compiler path replaced by plain `g++`; all executable code and semantics are identical to the workspace original. `tests/run_correctness.py` asserts the **published** file's SHA-256 on startup (`--skip-hash` exists but was never used).
- `notes/PROJECT_NOTES_TRASH.md`: 12 lines had local disk paths replaced in-line by `<REDACTED_LOCAL_PATH>`; line count (4,020 LFs) and all line numbers are unchanged.
- `notes/PROJECT_NOTES.md`: original lines 1–286 are unchanged; Section 9 holds the author-requested attribution confirmation (also appended to the workspace original) plus a public-copy redaction footnote at the end.
- `notes/PROJECT_NOTES_ASTRA.md` and `notes/PROJECT_NOTES_toptree.md`: contain no local filesystem paths and are **byte-identical** to the workspace originals (SHA-256s unchanged below).
- `src/triplet_agg.py` and `src/triplet_toptree.cpp` are also **byte-identical** to the workspace originals.

Workspace originals were left unredacted (except for the append-only Section 9 attribution text in workspace `PROJECT_NOTES.md`).

**Current SHA-256 of the published repository files:**

```text
701d67f2c50d73bf24b089704e81f88c53807329ff85bc547171e668498df7f4  src/final_triplet.cpp
1d217f250b3e4c10f416c8991bb4a164f61deaeb544de02c8cd30da66304430d  src/triplet_agg.py
31886c14cd19ccb411c0c4b6d6efd1dace270d8fec66ea9547623cb6f1dd3fcb  src/triplet_toptree.cpp
df1d073381a66cd91cd8b27309ebcfc82f5ad0b45b0da5d37f3a8349ecdba964  notes/PROJECT_NOTES.md
95150107ad90a8d80ec2e7306add80762b82a3c4c2c0be6d0985f7dcbc2d6bb5  notes/PROJECT_NOTES_ASTRA.md
bc8eb29966b75c1853cf587156501b2ffa90b3bd5f9a3e760c340c361a740509  notes/PROJECT_NOTES_toptree.md
e2d6317b0ee3ba2ce0ffd5f5f0d822857b2279d521e26b73d6778ddd59f86190  notes/PROJECT_NOTES_TRASH.md
```

**Pre-redaction / original reference hashes** (so a reader with access to the original workspace files can cross-check what was redacted):
- Original `src/final_triplet.cpp` (before redacting the comment path): `2c3d0f6ee0e39c73aa95422a4a40d7b128328a81be12d64f4950fedaf0ce1bd7`
- Original `notes/PROJECT_NOTES_TRASH.md` (before redacting the 12 path lines): `40f8a09102961eaab7f4f070a4cab3e75c9a4eee7cb80c24083599f982863c29`
- Original `notes/PROJECT_NOTES.md` before Section 9: `c6a3994416e9b2d85aea65a10344376cea737c6ef4a25d7f87a0040f6df3169b` (after Section 9 attribution, before public redaction footnote: `d3c56f5e8ea9a61754fdd9d24d0007e7a8ab810530ffae9501c30a86164f814f`)

### 7. What would be needed for a formal peer-reviewed publication

Stated explicitly in Section 10.4 of the paper:
1. Independent human expert refereeing of the imported LCT-side propositions (Imported Propositions 3.1, 3.2, 3.3, 3.4, 3.8 and their full proofs in `PROJECT_NOTES.md` / `PROJECT_NOTES_ASTRA.md`), and independent human review of the expanded simulation and pattern-avoidance proofs in Sections 4–6.
2. Optionally (or alternatively), mechanizing the LCT-side accounting and non-shared encoding in Lean, and running `lake comparator` with `bubblewrap` on Linux against an external challenge statement for `PatternLinear`.
3. Replacing the placeholder author `PokomoDD` by the author's chosen name/affiliation/contact, and checking overlap with the author's more formal projects before any journal/conference/arXiv submission (the author has chosen **not** to submit to arXiv at this time).

### 8. Citation and errata policy

This is an informal preprint shared as a GitHub repository. If you refer to it, please cite it explicitly as an informal preprint (not peer-reviewed and not on arXiv) and include the commit hash you read:

```bibtex
@misc{lct_triplet_bound_2026_preprint,
  author       = {PokomoDD},
  title        = {Worst-Case {$\Theta(n\log n)$} Time for a Link-Cut Tree Algorithm for Common Triplet Counting: An Informal Preprint with an Explicitly Delineated Proof Boundary and Local {L}ean Re-verification},
  year         = {2026},
  howpublished = {Informal preprint, GitHub repository (not submitted to arXiv)},
  note         = {Joint work of the human author with AI systems; see notes/PROVENANCE\_AND\_CONTRIBUTIONS.md for exact model attributions}
}
```

**Errata / version policy:** this preprint is an informal record of an AI-assisted research process. Any substantive mathematical or implementation error discovered after release will be documented prominently in this `README.md` (and, where relevant, in a new note or revision log) with the affected theorem numbers and commit hashes, rather than silently rewriting history.

### 9. License

Repository code and original documentation are released under the **Apache License 2.0** (see [`LICENSE`](LICENSE)). The quoted external Lean module `PatternLinear.lean` in `cslib-frontier` (adapted from Renfei Zhou's `orbitingflea/dynamically-suboptimal`) is likewise Apache-2.0 upstream; its copyright notices and attribution belong to their respective authors as recorded in Section 7.2 of the paper and `verification/README.md`.
