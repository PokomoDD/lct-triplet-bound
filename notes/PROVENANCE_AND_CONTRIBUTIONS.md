# Provenance and Model/Human Contributions (来源与模型/人类分工说明)

This repository documents work carried out jointly by the **human author** and several
**large language models** over an extended research process (2026-12), followed by an
independent local Lean verification and manuscript preparation session on
**2026-12-28**. This file records the attribution exactly as stated by the human
author, without guessing or renaming any model.

## 1. Research origin and purpose (作者原话)

On why an LCT-based algorithm was studied when `O(n log n)` methods for triplet
distances already existed, the human author stated verbatim:

> 本来公共三叶树就已经有两种单log做法了，一种是HDT，另一种是静态top tree（几年前的论文）——这个做法还是你实现出来的。我从不主张首次实现单log，我只是想出这个截然不同的LCT做法，并惊讶于没人证明出复杂度罢了。

**English translation:**

> "Common-triplet counting already had two single-log approaches — HDT and static top
> trees (a paper from a few years back). And this LCT approach was implemented by you
> (the AI). I never claimed to be the first to achieve single-log. I only wanted to
> come up with this completely different LCT approach, and I was surprised that nobody
> had proved its complexity."

Consequences for how this work is presented:
- **No claim of first `O(n log n)` for triplet counting / triplet distance.** Prior
  `O(n log n)` approaches based on hierarchical decomposition trees (HDT) and
  static top trees are acknowledged and cited. A separate static top-tree
  implementation for the same problem (`src/triplet_toptree.cpp`, with its own
  complete derivation in `PROJECT_NOTES_toptree.md`) is included in this repository
  precisely to make that landscape transparent.
- **The LCT algorithm concept was proposed by the human author** and its detailed
  implementation was developed with AI coding assistants; the open problem addressed
  here was the **worst-case running-time complexity of that specific LCT algorithm**,
  for which standard LCT amortized analysis only yields `O(n log^2 n)`.
- The final theorem of this repository is that **this specific LCT-based algorithm
  runs in `Θ(n log n)` worst-case time** (under the stated pointer/hash model and the
  external Lean-verified splay pattern-avoidance linearity theorem), not that single-log
  triplet counting itself is new.

## 2. Model-by-model attribution of the research notes (模型分工)

Stated verbatim by the human author (2026-12-28):

> 具体的贡献：全程由我（用户）与AI讨论实现，早期PROJECT_NOTE（更名为PROJECT_NOTE_TRASH）是deepseek v4.1 flash 1017（大部分）和flash 1214、minimax M4（偶尔帮忙打下手）、以及一部分kimi K3.1 pro的成果。现PROJECT_NOTE是精简了之后，kimi K3.1 pro和kimi K3.2 Flash（如果这几天你也写了的话）的成果。最重要的那个PROJECT_NOTE_ASTRA是GPT 6.3-Astra的成果。

Follow-up statement on the same day (2026-12-28), confirming the `kimi K3.2 Flash`
attribution without qualification and asking for it to be written into `PROJECT_NOTE`:

> 继续，你这些工作也是归于kimi K3.2 flash且需要写进PROJECT_NOTE的

**English summary (keeping model names exactly as given by the author):**

- **Throughout the project**: the human author discussed the mathematics,
  algorithm design, and implementation with AI models continuously (提出算法构想、
  全程与 AI 讨论实现).
- **Early `PROJECT_NOTE` (later renamed/archived as `PROJECT_NOTES_TRASH.md`,
  included here verbatim as `notes/PROJECT_NOTES_TRASH.md`)**:
  - Mostly **`deepseek v4.1 flash 1017`**;
  - also **`flash 1214`** (DeepSeek V4.1 Flash 1214 revision);
  - occasional supporting work ("打下手") by **`minimax M4`**;
  - and part by **`kimi K3.1 pro`**.
- **Current `PROJECT_NOTES.md` (`notes/PROJECT_NOTES.md`, the condensed specification)**:
  produced by condensing the earlier notes, with contributions attributed by the
  author to **`kimi K3.1 pro`** and **`kimi K3.2 Flash`**. The author's initial parenthetical
  ("如果这几天你也写了的话") was explicitly confirmed on the same day by the follow-up
  statement above ("你这些工作也是归于kimi K3.2 flash"). Per the author's request, this
  confirmation was also recorded in an **append-only Section 9** added at the end of
  `PROJECT_NOTES.md` (lines 1–286 unchanged; identical attribution text appended to the research
  workspace original, with only this public repository copy later receiving an appended
  public-copy redaction footnote documented in Section 4).
- **The decisive `PROJECT_NOTES_ASTRA.md` (`notes/PROJECT_NOTES_ASTRA.md`)** — containing
  the final reduction to non-shared JOIN/CUT expressions, the fixed 72-element
  forbidden permutation, and the final `Θ(n log n)` proof in Sections 106–108:
  produced by **`GPT 6.3-Astra`**.
- **External splay pattern-avoidance linearity theorem used in ASTRA Section 106**:
  not proved inside the ASTRA notes. It is quoted from `cslib-frontier`
  (`Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern`),
  which is labeled upstream as an **"unrefereed AI-generated Lean 4 formalization"**
  adapted from Renfei Zhou's repository `orbitingflea/dynamically-suboptimal`
  (2026-12-07, commit `cec89367d5137bf8334b522171bdb377db2ac8cf`). See the paper and
  `verification/README.md` for its provenance and kernel-verification status.

## 3. Work done in the 2026-12-28 Qoder Desktop session (本次整理与核验)

Performed by **`kimi K3.2 Flash`** inside **Qoder Desktop** on 2026-12-28, directed by the
human author's instructions and explicitly attributed by the human author to
**`kimi K3.2 Flash`** (see the author's verbatim follow-up in Section 2):

1. Downloaded and used official `leanprover/lean4:v4.37.0` release toolchain locally
   (without modifying the user's other Lean projects or global git config).
2. Checked out `cslib-frontier` commit `f0eaf35eb76b91b54f5f62da8358e3f423a724d5`,
   fetched all 10 manifest dependencies at their exact manifest revisions (verified
   via `git rev-parse HEAD`), fetched official `cache.mathlib.org` build cache for the
   pinned mathlib commit `b19a33db...`, and **built
   `CslibFrontier.DataStructure.SplayTree.PatternLinear` from local source**
   (`Build completed successfully (4349 jobs)`).
3. Audited kernel axioms (`[propext, Classical.choice, Quot.sound]` only), checked
   exact theorem statement types (`VerifyAxioms.lean`), computed the transitive
   import closure (54 `CslibFrontier` + 5 `Cslib` modules; 0 `sorry`/`axiom`/etc.
   hits), verified all 54 `CslibFrontier` files against GitHub blob SHA-1, and ran a
   differential test of Lean's `splay` against an independent Python pointer-based
   splay (14,634 splays, 31,466 rotations, 0 mismatches).
   This closes the caveat in ASTRA line 4634 ("未在本机重新编译整套 Lean 库") on this
   machine. The ASTRA notes file itself is kept byte-identical as a historical record.
4. Verified bibliography metadata via CrossRef (before rate limit), OpenAlex,
   NCBI E-utilities / PMC JATS XML, and the arXiv API (all DOIs, volumes, page numbers,
   and author lists in `paper/references.bib` checked against live records).
5. Expanded the ASTRA §§95–97 and §§106–108 simulation and pattern-avoidance chain into
   full written proofs (substitution lemma, boundary repairs, sentinel invariants,
   prune rename, repair macros, `P <= rot_splay(W)`, avoidance of `213` by `H`,
   `312645` by `L`, `LIS(G) <= 3` for `G`, substitution for pattern interleaving
   giving fixed pattern `(213[312645])[1234]` of length 72, length normalization,
   non-circular closing constants, and lower-bound construction), while explicitly
   labeling the five LCT-side propositions as imported rather than re-proved or
   formalized. Wrote the informal English manuscript (`paper/main.tex`, `sec1`–`sec10`,
   `references.bib`, compiled to `paper.pdf` with 0 overfull boxes), repository
   build/test scripts, and verification scripts. No algorithm semantics of `final_triplet.cpp`
   were changed (one local compiler path inside a comment was replaced by plain `g++` on
   the public copy); the SHA-256 of each published source file is asserted by `tests/run_correctness.py`.
6. This session also ran fresh correctness tests (`500` brute-force pairs,
   `130` three-way cross-checks, `40` `--ref` and `30` `--check/--check2` runs, and
   large-scale LCT vs static Top Tree cross-checks up to `n = 262,144`, all matching).

## 4. Note and source integrity (SHA-256, public-copy path redaction)

For privacy on this public GitHub repository, **local absolute filesystem paths** were
redacted **in-line** (no line added or removed in any source file or research note, so every
cited line number is unchanged):
- `notes/PROJECT_NOTES_TRASH.md`: 12 lines containing local disk paths (work directory,
  downloaded reference text path, compiler path, old experiment source paths) had those
  path strings replaced by `<REDACTED_LOCAL_PATH>`; all 4,020 line-feed bytes are unchanged.
  Workspace original was not redacted.
- `src/final_triplet.cpp`: on comment line 1048, the local compiler invocation path was
  replaced by plain `g++`; all executable code, semantics, and line numbers are unchanged.
- `notes/PROJECT_NOTES_ASTRA.md` and `notes/PROJECT_NOTES_toptree.md`: contain no local
  filesystem paths and remain **byte-identical** to the workspace originals.
- `notes/PROJECT_NOTES.md`: lines 1–286 are unchanged original 2026-12-13 text; Section 9
  carries the attribution confirmation (appended identically to the workspace original)
  plus an appended public-copy redaction footnote at the end.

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

**Pre-redaction / historical reference hashes (for audit cross-check with local originals):**
- `src/final_triplet.cpp` (workspace original, unredacted comment): `2c3d0f6ee0e39c73aa95422a4a40d7b128328a81be12d64f4950fedaf0ce1bd7`
- `notes/PROJECT_NOTES_TRASH.md` (unredacted original): `40f8a09102961eaab7f4f070a4cab3e75c9a4eee7cb80c24083599f982863c29`
- `notes/PROJECT_NOTES.md` (original 2026-12-13 file before Section 9): `c6a3994416e9b2d85aea65a10344376cea737c6ef4a25d7f87a0040f6df3169b`
- `notes/PROJECT_NOTES.md` (after Section 9 attribution text, before public redaction footnote): `d3c56f5e8ea9a61754fdd9d24d0007e7a8ab810530ffae9501c30a86164f814f`
