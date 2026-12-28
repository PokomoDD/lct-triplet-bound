# 三叶树最终算法：精简项目笔记

> 更新：2026-12-13。
>
> 本文件只保留当前有效的算法规格、实现状态、复杂度结论和未决问题。
> 旧笔记已**完整原样**备份到 [PROJECT_NOTES_TRASH.md](PROJECT_NOTES_TRASH.md)；其中包含旧 GBT/v2/top-tree 路线、废弃公式、失败证明、探针和历史作废标记，**不是当前结论的依据**。
>
> 最终算法已经定型。除已完成的 DfnSplay 实现修复外，不得为了复杂度证明修改 LCT、事件流程、答案公式或数据结构。C++ 与 Python 必须语义一致；实测只用于正确性验收、sanity check 和反例搜索，不能代替复杂度证明。

---

## 1. 当前结论

令 `n` 为叶数，所有未特别说明的对数均以 2 为底。当前严格总账为

\[
\boxed{T=O(n\log n)+O(R_{\rm pair})},
\]

其中 `R_pair` 只统计最终 LCT 中尚未被吸收的真实 splay 双旋组合所含旋转数。

因此：

- 要证明最终算法为 `O(n log n)`，**只剩证明** `R_pair = O(n log n)`。
- 由标准 LCT 摊还界，当前无条件上界仍为
  \[
  \boxed{T=O(n\log^2 n)}.
  \]
- 尚未构造出最终合法输入上的实际超单 log 运行时间反例；已有双 log 构造只否证特定势或记账方式。

---

## 2. 最终算法与权威源码

### 2.1 文件

- 正式 C++：`newmethod/v3/final_triplet.cpp`
- 语义对齐 Python：`py/triplet_agg.py`
- 已重编译程序：`newmethod/v3/final_triplet.exe`
- 历史备份 `_good14/final_triplet.cpp` 未修改，不作为当前源码。

### 2.2 算法骨架

1. 输入是两棵叶标号集合相同的有根二叉 Newick 树，统计公共三叶拓扑。
2. 对 T1 做 heavy/light sack；重孩子取子树较大者，平局按最终实现选左。
3. 每个事件保留重组件，把轻组件的 `k_u` 片叶按 T2 的 dfn 升序批插入重组件。
4. T2 上维护当前组件的压缩虚拟树：活跃叶和必要分叉点显式存在，被压缩链用 `elen/eaddv` 等惰性信息表示。
5. LCT 维护虚拟树的 preferred-path 分解。`access`、`findCover`、插入分叉点和 `flushPend` 均按最终源码执行；分析不得另造访问流程。
6. 外置 `DfnSplay` 只负责按 dfn 有序查找前驱、后继及插入位置；它与 LCT 内部 aux-splay 是两套完全独立的数据结构。
7. 轻组件事件结束后按最终流程释放并复用对象。

### 2.3 基本计数

定义事件 `u` 的轻叶数为 `k_u`，事件开始时重组件活跃叶数为 `h_u`，并记

\[
B_u=k_u+1+\log(1+h_u)+k_u\log\!\left(1+\frac{h_u}{k_u}\right),
\]

其中 `k_u=0` 时最后一项按 0 理解。

由每片叶至多经过 `O(log n)` 次轻组件合并，

\[
K:=\sum_u k_u\le n\lfloor\log n\rfloor=O(n\log n),
\qquad
\sum_u B_u=O(n\log n).
\]

---

## 3. 实现修复与验收

### 3.1 唯一授权的源码修复

旧外置有序树插入曾采用“普通 BST 下降，再与前驱/后继根部拼接”，不是标准 splay 插入，存在合法二次构造。

现 C++ 和 Python 均改为：

1. 一次查找同时得到前驱、后继、真实空槽父结点及方向；
2. 新点作为叶挂到该空槽；
3. 对新点执行 `splay(node)`。

根为空时直接令新点为根。该修复只纠正外置 splay 模板实现，不改变算法规格。修复后正式 C++ 已用 `g++ -O2 -std=gnu++17` 重编译，后续理论工作未再修改算法源码。

### 3.2 已完成验收

- 官方测试：297/297。
- 中小例 `--check/--check2/--ref`：279/279。
- 扩展测试：1824/1824。
- C++、Python、ref2 等四方交叉：297/297。

注意：`py/test_ref.py` 只比较 Python 与官方 ref2，虽定义 `FINAL` 但并不运行它；C++ 补充验收使用 `py/test_extra.py` 等实际执行正式程序的路径。

---

## 4. 已闭合的 `O(n log n)` 成本

### 4.1 非 LCT 工作

以下总计均为 `O(n log n)`：

- T1/T2 遍历、dfn、叶排序、Euler-ST 与 LCA 预处理；
- 批提取、dfn 映射、新结点创建及普通指针工作，合计 `O(K)`；
- 对象池复用时的 reset，合计 `O(K)`；
- 每个对象池生命周期内只有 `O(log n)` 个历史槽位，所有首次数组初始化合计 `O(n log n)`。

没有隐藏的逐事件清空或平方初始化项。输入字符扫描另计 `O(S)`；哈希表按通常均摊/期望 `O(1)` 模型。

### 4.2 外置 DfnSplay

标准 splay 的含插入动态手指界给出，每事件外置树成本至多

\[
O\!\left(k_u+\log h_u+k_u\log(1+h_u/k_u)\right).
\]

组件势

\[
\Omega=\sum_S |S|\log |S|
\]

吸收组件增长项，因此所有外置有序树操作和销毁/复用总计严格为 `O(n log n)`。

### 4.3 LCT 的 path-parent 量 `H`

`H` 统计 `access/findCover` 的 path-parent 爬升与拼接数。已证：

\[
\boxed{H=O(n\log n)}.
\]

证明骨架如下；动态重孩子只是为了分析，不修改实现：

1. 在事件边界按当前活跃叶数指定动态重孩子，事件内冻结。定义
   \[
   \Psi=\#\{\text{当前为虚边的重孩子边}\}.
   \]
2. 对 `q` 条根到叶路径的并，其中不同轻边数满足
   \[
   U\le q\log(s/q)+2(q-1).
   \]
3. 给每片新叶指定事件开始时的旧叶代表 `rho(x)`。幸存的初始旧边由至多 `k_u` 条代表路径覆盖，故其轻边晋升由路径并熵界支付。
4. 压缩边按端点对区分新旧。由 dfn 的“不返回”性质，同一边在 findCover、非批尾 access、批尾 access、flush 中分别至多 promote 一次，每事件总计至多 4 次。
5. 新压缩边每事件只有 `O(k_u)` 条，直接收费；动态重标号产生的正势也由同一代表路径并支付。
6. access 首轮只 demote 时可能使 `Psi` 增加 1；首轮总数为 `O(K)`，此项已计入，不能遗漏。

生命周期求和得到

\[
H=O\!\left(K+\sum_u B_u\right)=O(n\log n).
\]

由此，findCover 爬升、相关拼接及其辅助行走均不再留下独立残量。

### 4.4 早停 access 与 `E'`

非批尾 early access 只有

\[
(q,\varepsilon)=(2,0)\quad\text{或}\quad(3,1),
\]

对原 `E'` 的贡献恒为零；批尾部分由静态重轻边势支付，并已包含在上述全局账中。因此原残量 `E'` 已消去。

注意：非批尾 access“至多三轮”只限制轮数，不意味着第三轮 `splay(par)` 只有 `O(1)` 次旋转。

---

## 5. 真实旋转账：已删除部分与剩余部分

对一次初始深度为 `d` 的 splay，令 `R_pair` 为双旋组合中的真实旋转数，`Z` 为末尾单 zig，则

\[
R_{\rm pair}=2\lfloor d/2\rfloor,
\qquad Z=d\bmod 2.
\]

- 每次 splay 至多一个末尾单 zig；splay 调用数 `Q=O(K+H)`，故 `Z=O(n log n)`。
- `oldRoot` 走链和 `slotOf` 下降可由相应 splay 的初始深度吸收。
- flush 的完整 access 若有 `q` 轮，紧随其后的 final `splay(v)` 真实旋转由 `O(q)` 吸收，总数由 `H` 支付。
- 批内以刚插入前驱为起点的 findCover 起始 splay 至多两次旋转，总计 `O(K)`。

剩余真实旋转写成

\[
R_{\rm pair}
=R_{\rm cs}+R_{\rm cov}+R_{\rm ins}+R_{\rm acc},
\]

分别对应：

- `R_cs`：冷 findCover 起点；
- `R_cov`：findCover 的 pp-splay；
- `R_ins`：新分叉点插入 splay；
- `R_acc`：access 内部 splay。

当前唯一未决问题就是这四项之和的全局单 log 上界，而不是 `H`、单 zig、外置树或对象池。

---

## 6. 最新动态手指局部分解

### 6.1 episode 限制

每次插入后，`access(x,1)` 第二轮会执行 `ch[p][1]=x`，改变 aux 成员关系。因此不能把整批 `p`-插入视为同一固定 aux episode，也不能对整批直接套一次固定树上的动态手指定理。

### 6.2 已摘出的暖前驱费用

对零跳、以立即前驱为手指的两操作 episode，记操作点与上一手指的实际对称序距离为 `delta(w_i,p_i)`，则

\[
\sum_i\delta(w_i,p_i)=O(k),
\qquad
\sum_i\left[1+\log(1+\delta(w_i,p_i))\right]=O(k).
\]

这部分暖动态手指费用已经由 `B_u` 吸收。

### 6.3 当前充分条件

把其余费用分为：

- `Cold`：aux episode 或 splice 后的冷启动；
- `Warm_other`：尚未摘出的其他暖手指费用；
- `Gamma_net`：跨 episode/splice 的**带符号净势跳变**。

若用标准动态手指常数 `a` 记账，则只需证明

\[
\boxed{
 a(\mathrm{Cold}+\mathrm{Warm}_{\rm other})+\Gamma_{\rm net}
 =O\!\left(\sum_u B_u\right)
}
\]

即可闭合 `R_pair`。

使用动态手指定理时必须遵守：

- 冷启动不能擅自把手指距离设为 1；
- 距离必须是操作发生时的物化 aux 对称序距离，不是静态深度差；
- `Gamma_net` 必须带符号，不能只保留正部后要求它单独单 log。

平衡 T1 × 右梳 T2 中，暖项已为 `O(h)`，但黑盒 Cold 为 `Theta(h log h)`，而 `B_u=Theta(h)`。这只否证该黑盒记账方式，不是实际运行时间下界。

### 6.4 已闭合的稀疏事件情形

若存在固定 `epsilon>0`，使所有事件满足

\[
k_u\le h_u^{1-\varepsilon},
\]

则标准完整 LCT 摊还界已足以给出总复杂度 `O(n log n)`。一般稠密批仍未闭合。

---

## 7. 不要重复走的路线

详细构造和历史推导均在垃圾备份中，主笔记只保留否定结论：

| 路线 | 当前结论 |
|---|---|
| 独立要求 `Delta_+ = O(n log n)` | 错。splay 被访问点的秩变化非负，故 `Delta_+=Delta`；平衡 T1 × 同叶序右梳 T2 可使其达到 `Theta(n log^2 n)`。这不是实际时间下界。 |
| 独立要求正结构势 `G_+ = O(n log n)` | 错。平衡 T1 × 左深毛毛虫 T2 中，splice 正势可达 `Omega(n log^2 n)`；必须使用带符号净账。 |
| 逐事件 active-finger 界 `C_u=O(B_u)` | 错。单叶冷路径可有 `C_u=Theta(log n)` 而 `B_u=Theta(log log n)`；全局 `H` 已由跨事件动态重轻势闭合。 |
| 用标准 access/workset 界直接代替真实旋转 | 不够。它至多给出 `O(n log^2 n)`，且不能自动处理跨 splice 的手指和净势。 |
| 用实测旋转数、势值或性能曲线作为证明 | 不允许；实测只用于验收和反例搜索。 |
| 重新引用旧 GBT、旧 v2、旧 top-tree 或事故前代码的结论 | 不允许；它们不能替代最终 v3 的语义和证明。 |

---

## 8. 后续唯一主线

1. 直接证明剩余真实旋转 `R_pair=O(n log n)`，或证明第 6 节的 Cold/Warm_other/signed-net 充分条件。
2. 可以继续做不改变结论的局部放缩，并摘出能严格应用动态手指定理的子项。
3. 不得把势的正增长、秩的正增长或 Cold 的黑盒上界误当成实际运行时间下界。
4. 不得再修改算法规格；若发现 C++ 与 Python 语义不同，应按实现错误处理并交叉验收。
5. 在一般稠密批闭合前，权威结论保持为
   \[
   T=O(n\log n)+O(R_{\rm pair}),
   \qquad
   T=O(n\log^2 n)\ \text{无条件成立}.
   \]

---

## 9. 贡献归属确认与后续状态补记（2026-12-28 追加）

> 本节应人类作者明确要求，以**纯末尾追加（append-only）**方式写入，用于记录模型贡献归属及后续证明进展的时间点；上文第 1–286 行（2026-12-13 精简版原文）一字未改，所有针对旧行号与节号的引用保持有效。

### 9.1 模型分工归属（作者原话确认）

人类作者于 2026-12-28 先后给出两段原话说明：

第一段（模型分工原话，保留当时括注原貌）：

> 具体的贡献：全程由我（用户）与AI讨论实现，早期PROJECT_NOTE（更名为PROJECT_NOTE_TRASH）是deepseek v4.1 flash 1017（大部分）和flash 1214、minimax M4（偶尔帮忙打下手）、以及一部分kimi K3.1 pro的成果。现PROJECT_NOTE是精简了之后，kimi K3.1 pro和kimi K3.2 Flash（如果这几天你也写了的话）的成果。最重要的那个PROJECT_NOTE_ASTRA是GPT 6.3-Astra的成果。

第二段（对 `kimi K3.2 Flash` 归属的明确确认及写入本笔记的要求，原话）：

> 继续，你这些工作也是归于kimi K3.2 flash且需要写进PROJECT_NOTE的

据此，各模型贡献归属确定如下（模型名称严格保留作者写法）：

- **全程算法构想与讨论实现**：由人类作者提出 LCT 算法构想，全程与人类作者讨论、实现；人类作者明确指出不主张“首次实现单 log 三叶树计数/距离”（HDT 与静态 top tree 早已有单 log 做法），本工作的核心是证明**这一特定 LCT 算法**自身的最坏情况复杂度。
- **早期 `PROJECT_NOTE`（现 `PROJECT_NOTES_TRASH.md`）**：主要为 `deepseek v4.1 flash 1017`，另有 `flash 1214`、偶尔打下手的 `minimax M4`，以及一部分 `kimi K3.1 pro`。
- **精简版现 `PROJECT_NOTE`（即本文件第 1–286 行）**：由 `kimi K3.1 pro` 与 `kimi K3.2 Flash` 的成果精简而成；第一段原话中关于 `kimi K3.2 Flash` 的“如果这几天你也写了的话”括注，已由第二段原话**明确确认为肯定归属**。
- **`PROJECT_NOTES_ASTRA.md`（含 §106–§108 非共享表达式归约、长度 72 禁模式与最终闭账）**：`GPT 6.3-Astra` 的成果。
- **2026-12-28 Qoder Desktop 会话中的整理、证明展开、外部 Lean 定理本地重建与核验、测试验证、论文与仓库构建**：归属于 **`kimi K3.2 Flash`**（由人类作者布置任务、指导并明确确认归属）。具体包括：
  1. 在本机隔离环境使用官方 Lean 4.37.0 工具链，从源码构建 `cslib-frontier` 的 `PatternLinear` 模块（固定提交及 10 个依赖版本逐一核对），核验内核公理仅为 `[propext, Classical.choice, Quot.sound]`、定理类型签名、传递导入闭包（0 处 `sorry`/自定义 `axiom` 等）、54/54 文件 GitHub blob SHA-1 一致，并完成 14,634 次 splay（31,466 次旋转）与独立 Python 指针 splay 的差分对拍（0 不一致），闭合了 ASTRA 第 4634 行“未在本机重新编译整套 Lean 库”的核验缺口（ASTRA 原文件保持逐字节不动）。
  2. 将 ASTRA §§95–97、§§106–108 的模拟与禁模式归约展开为完整书面证明（替代引理、单哨兵边界修复、双哨兵不变量与式 (167)、剪枝换称、两个修复宏、外部材料不回流、`P <= rot_splay(W)` 的严格深度计数证明、`H` 避 `213`、`L` 避 `312645`、`G` 的 `LIS<=3`、代入保持性、长度归一化式 (189)、收尾代数与下界构造式 (194)），同时把 LCT 侧五条核心命题显式列为 Imported Propositions 而不冒充已形式化或已重新证明。
  3. 撰写非正式英文预印本 `paper/main.tex`（`sec1`–`sec10` 与 `references.bib`）并编译 `paper.pdf`，建立仓库测试脚本（`tests/run_correctness.py`，含至 `n=262,144` 的 LCT 与静态 top tree 精确对拍）、证明基元检查脚本与复现文档，并整理本地 Git 仓库（不推送 GitHub、不提交 arXiv）。

### 9.2 后续证明状态补记（区分时间点，不改写上文历史快照）

- 上文第 1 节与第 8 节记录的“`R_pair=O(n log n)` 未闭合、无条件上界 `O(n log^2 n)`”是 **2026-12-13** 的状态。
- 其后 `GPT 6.3-Astra` 在 `PROJECT_NOTES_ASTRA.md`（尤其 §§95–97、§101、§§106–108）给出了从剩余真实旋转 `R` 到单棵固定初始树上的非共享 `JOIN/CUT` 表达式局部 CUT 旋转和 `P_I`、再到固定长度 72 模式 `pi = (213[312645])[1234]` 回避访问词 `W` 上的标准自底向上 splay 线性界的归约；其中访问词本身避固定模式（而非其子序列避模式），且不依赖 LCT 辅助树的动态最优性或 BST 动态手指猜想（Cole 动态手指定理仅用于外置 `DfnSplay`）。
- 2026-12-28 的非正式预印本在上述归约下给出最坏情况时间 `Theta(n log n)`（指针模型、哈希表期望/均摊 `O(1)`、原始字符扫描另计 `O(S)`），其信任边界为：
  - **Imported LCT Propositions**：预算闭合（含 `K`、`B_u`、外置 `DfnSplay`、`H`）、式 (18)、式 (25)、式 (85) 与式 (174) 编码来自研究笔记，**未在 Lean 中形式化，亦未经人类同行评审**；
  - **外部 Lean 定理**：来自 `cslib-frontier`，上游明确标注为 `"unrefereed AI-generated Lean 4 formalization"`（改自 Renfei Zhou 的仓库）；本机源码重建与公理/闭包/差分核验如上所述，数学归纳库 `.olean` 取自官方缓存，未在 Windows 上运行 `lake comparator`（需 Linux bubblewrap）；
  - **本文/本仓库内完整给出的证明**：事件和恒等式、模拟与哨兵修复、模式回避拼接、长度归一化、闭账非循环常数次序与下界构造。
- 按作者决定，该成果仅整理为非正式 GitHub 预印本（作者栏占位为 `PokomoDD`），**暂不提交 arXiv**；算法源码 `final_triplet.cpp` 等保持逐字节未改动。
- 本文件在研究工作区原件与发布仓库 `notes/PROJECT_NOTES.md` 中同步追加了完全相同的本节内容，二者逐字节一致；`PROJECT_NOTES_ASTRA.md`、`PROJECT_NOTES_toptree.md`、`PROJECT_NOTES_TRASH.md` 均未做任何改动。

- **公开仓库副本脱敏补记（2026-12-28，仅追加于发布仓库副本）**：应作者要求，公开发布仓库中的 `notes/PROJECT_NOTES_TRASH.md` 有 12 行包含本机绝对路径（本地工作目录、下载目录下的论文文本、编译器与旧实验源码路径），已在**同一行内**统一替换为占位符 `<REDACTED_LOCAL_PATH>`（总行数与所有行号不变，研究工作区原件保持未脱敏原样）。`PROJECT_NOTES_ASTRA.md` 与 `PROJECT_NOTES_toptree.md` 本身不含本机绝对路径，在公开仓库中仍与原件逐字节一致；本文件第 1–286 行亦不含本机路径、一字未改。公开仓库副本的当前 SHA-256 见根目录 `README.md` 与论文第 9.1 节。
