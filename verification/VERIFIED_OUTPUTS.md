# Verbatim Verification Outputs Recorded on This Machine

All blocks below were captured directly from tool stdout/stderr log files produced
while running the scripts in this directory on 2026-12-28 (Windows 10, x86_64).
They are **records of what ran**, not substitutes for rerunning the commands yourself.
Reproduction commands are in [`README.md`](README.md) and
[`run_lean_verification.sh`](run_lean_verification.sh).

---

## 1. Toolchain versions and manifest pin checks

Command environment: official release `leanprover/lean4:v4.37.0` extracted to a
standalone directory (`<REDACTED_LOCAL_TOOLCHAIN_DIR>`),
not modifying the user's other Lean projects or global git configuration.
`cslib-frontier` source at commit `f0eaf35eb76b91b54f5f62da8358e3f423a724d5`
(GitHub API commit date `2026-12-22T21:04:49Z`), all 10 manifest dependencies
fetched at the exact manifest revisions and checked by `git rev-parse HEAD`.

```text
=== lean --version ===
Lean (version 4.37.0, x86_64-w64-windows-gnu, commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d, Release)
=== lake --version ===
Lake version 5.0.0-src+8ace68f (Lean version 4.37.0)
=== cslib-frontier root files ===
manifest lean-toolchain check: leanprover/lean4:v4.37.0
cslib: manifest_rev=563b555c8d96cd552e9943adf7bf560801c12603 actual_HEAD=563b555c8d96cd552e9943adf7bf560801c12603 match=True url=https://github.com/leanprover/cslib
mathlib: manifest_rev=b19a33db3379b26e9dd8e640ee93c4f0548fca0a actual_HEAD=b19a33db3379b26e9dd8e640ee93c4f0548fca0a match=True url=https://github.com/leanprover-community/mathlib4
plausible: manifest_rev=a8bf4891aaf66ddc65658bd750547a9bf92d24e9 actual_HEAD=a8bf4891aaf66ddc65658bd750547a9bf92d24e9 match=True url=https://github.com/leanprover-community/plausible
LeanSearchClient: manifest_rev=bb1df0f7eae8bd95584b37b5f6bd33c6440d2e3c actual_HEAD=bb1df0f7eae8bd95584b37b5f6bd33c6440d2e3c match=True url=https://github.com/leanprover-community/LeanSearchClient
importGraph: manifest_rev=f0ec96a5dd1e6b3bc30b24b8d4a8654f44400fb4 actual_HEAD=f0ec96a5dd1e6b3bc30b24b8d4a8654f44400fb4 match=True url=https://github.com/leanprover-community/import-graph
proofwidgets: manifest_rev=b73b2425e20b658d63cd5ae2ed30be6348834470 actual_HEAD=b73b2425e20b658d63cd5ae2ed30be6348834470 match=True url=https://github.com/leanprover-community/ProofWidgets4
aesop: manifest_rev=ca855b22e68cfea2e5c1c10cc7df40ed293e1cc2 actual_HEAD=ca855b22e68cfea2e5c1c10cc7df40ed293e1cc2 match=True url=https://github.com/leanprover-community/aesop
Qq: manifest_rev=18f91fdfbd847b5caa9f53cab0431d61a070bb7e actual_HEAD=18f91fdfbd847b5caa9f53cab0431d61a070bb7e match=True url=https://github.com/leanprover-community/quote4
batteries: manifest_rev=18769424d1fbdc9c879be31a1c59d2f3aa5622b1 actual_HEAD=18769424d1fbdc9c879be31a1c59d2f3aa5622b1 match=True url=https://github.com/leanprover-community/batteries
Cli: manifest_rev=34f029c3662d55f9d83b8231c636030769aaa555 actual_HEAD=34f029c3662d55f9d83b8231c636030769aaa555 match=True url=https://github.com/leanprover/lean4-cli
=== cslib-frontier itself tree check ===
commit sha: f0eaf35eb76b91b54f5f62da8358e3f423a724d5
commit message first line: feat(KickTree): add VarBitArrayWrite insert and write framed contracts (#20954)
committer date from API: 2026-12-22T21:04:49Z
```

---

## 2. Kernel build of `PatternLinear` from local source

Command:
`lake --no-cache -K enableArtifactCache=false build +CslibFrontier.DataStructure.SplayTree.PatternLinear:olean`
with `LEAN_NUM_THREADS=4` (Lake 5.0 has no `-j` flag; mathlib dependency `.olean`
files came from the official `cache.mathlib.org` cache fetched for the 63 mathlib
boundary modules plus transitive `.olean` dependencies, 2103 `.ltar` files
decompressed; no mathlib `.olean` was assumed beyond what `lake build` required,
and all `CslibFrontier` / `Cslib` modules in the closure were built locally).
An earlier full build reported `Build completed successfully (4349 jobs)` and
`PatternLinear (2.4s)` with zero `sorry` warnings.

Re-check on the built state:

```text
Build completed successfully (4349 jobs).
BUILD_EXIT=0
```

---

## 3. `VerifyAxioms.lean` output and exit code

Command (run from `CSLF_ROOT`):
`lake --no-cache -K enableArtifactCache=false env lean <repo>/verification/VerifyAxioms.lean`

* All three `example ... exact` statement-type assertions elaborated without error
  (these check `Ordered`, key-membership, `xs.length = (elements t).card`,
  `AvoidsListPattern`, quantifier order `∃ C` before `∀ π t xs`, and both the
  `splaySeqRotations xs t + xs.length ≤ C * xs.length` and pure
  `splaySeqRotations xs t ≤ C * xs.length` bounds, for general `α` with `LinearOrder`
  and specialized to `α = Nat`).
* `#print axioms` shows ONLY Lean's three standard classical axioms
  (`propext`, `Classical.choice`, `Quot.sound`) — no `sorryAx`, no custom axioms.
* `#eval` sanity checks of splay behavior and model shape checks all returned the
  expected values (`0, 4, true, [0,1,1,1,1], 4, 5, true, 720, true`).

```text
'Cslib.DataStructure.SplayTree.exists_splaySeqRotations_le_of_avoidsPattern' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
'Cslib.DataStructure.SplayTree.exists_splayStrategy_linear_of_avoidsPattern' depends on axioms: [propext,
 Classical.choice,
 Quot.sound]
'Cslib.DataStructure.SplayTree.exists_splay_traversal_linear' depends on axioms: [propext, Classical.choice, Quot.sound]
0
4
BinaryTree.node
  5
  (BinaryTree.node
    2
    (BinaryTree.node 1 (BinaryTree.nil) (BinaryTree.nil))
    (BinaryTree.node 4 (BinaryTree.node 3 (BinaryTree.nil) (BinaryTree.nil)) (BinaryTree.nil)))
  (BinaryTree.nil)
true
[0, 1, 1, 1, 1]
4
5
true
720
true
LEAN_VERIFY_EXIT=0
```

---

## 4. Differential test: Lean splay model vs independent pointer-based splay

Command:
`python verification/check_splay_diff.py <path>/splay_cases.txt`
where `splay_cases.txt` was written by Lean's `#eval IO.FS.writeFile` from
evaluating Lean's own `splaySeq` (500 random initial BSTs, 3 access words each,
grouped into 1,500 groups; 14,634 total splay operations).

```text
groups=1500, total_splays=14634, total_rotations=31466, mismatches=0
DIFFERENTIAL TEST PASSED: Lean splay matches independent pointer-based Splay exactly.
```

---

## 5. Transitive import closure audit and GitHub blob-SHA1 integrity

Command:
`python verification/audit_lean_closure.py --root <CSLF_ROOT> --check-github`

```text
Root module: CslibFrontier.DataStructure.SplayTree.PatternLinear
Internal closure: 54 CslibFrontier modules + 5 Cslib modules
All parsed source modules by package/namespace:
  Aesop: 132
  Batteries: 75
  Cslib: 5
  CslibFrontier: 54
  ImportGraph: 42
  LeanSearchClient: 4
  Mathlib: 1810
  Plausible: 13
  ProofWidgets: 13
  Qq: 14
Lean core / Init modules referenced (precompiled in toolchain, not scanned as source here): 209
Total lines across all scanned source files in closure: 646017
Forbidden keyword hits in CslibFrontier/Cslib files (sorry/axiom/admit/native_decide/unsafe/implemented_by/extern): 0
GitHub commit f0eaf35eb76b91b54f5f62da8358e3f423a724d5: CslibFrontier files blob-SHA1 matched=54, mismatches=0
CLOSURE AUDIT PASSED.
```

---

## 6. Proof-primitive and finite combinatorial checks

Command:
`python verification/check_proof_primitives.py`

Verifies (with an independent mutable-pointer bottom-up splay implementation):
Eq. (167) (`x, b, c` splay identity), the single-splay prune identity and sentinel
renaming `(b,c) <- (v,b)`, both depth-1 repair access sequences with random unlisted
gap subtrees, the exhaustive `6!` stack-frame enumeration behind `L` avoiding
`312645`, the interleaving substitution lemma on 74,088 exhaustive permutation
interleavings plus repeated-key samples (with a positive control), and the `G`
three-non-increasing-stream bound `LIS(G) <= 3`.

```text
[1] Eq. (167) exact pointer identity: 2224/2224 passed; max extra rotations from restoring b,c in sample = 6; odd-depth skip-b counterexample confirmed (0.39s).
[2] Prune identity and sentinel update (b,c)<-(v,b): 2036/2036 passed (0.32s).
[3] Two depth-1 repair sequences with arbitrary gap subtrees: 1000/1000 trials passed (0.25s).
[4] 6! stack-frame enumeration: |push Av(213)|=132, |rel read Av(312)|=132, |composite reads|=719, unique missing=[(3, 1, 2, 6, 4, 5)] (0.05s).
[5] Substitution lemma: 74088 exhaustive permutation interleavings (all Av(213) len4 x all Av(312) len5) and 7500 repeated-key sampled interleavings all avoid alpha[beta] (|alpha[beta]|=9); positive control detected=True (1.26s).
[6] G three non-increasing stream model: 5000/5000 random histories have LIS(G) <= 3 and all three stream monotonicity invariants (0.74s).
ALL PROOF-PRIMITIVE CHECKS PASSED (0 failures).
```

---

## 7. Algorithm correctness and cross-implementation tests

> Privacy note: Section 7 below records the pre-redaction source hashes (taken before replacing the
> comment-only compiler path in `src/final_triplet.cpp` with `g++` on the public copy). For the current
> published source hashes and a fresh passing rerun, see Section 8.

Command:
`python tests/run_correctness.py --large`

* `src/final_triplet.cpp` SHA-256 equals the authoritative optimized source hash
  `2c3d0f6ee0e39c73aa95422a4a40d7b128328a81be12d64f4950fedaf0ce1bd7`
  (byte-identical copy of the audited C++ implementation; no semantic changes).
* 500/500 exact `O(n^3)` brute-force comparisons (n = 3..40) passed.
* 130/130 three-way cross-checks (LCT C++, LCT Python, static Top Tree C++) passed.
* `--ref` 40/40 and `--check`/`--check2` 30/30 with 0 invariant failures.
* Four large pairs up to n = 262,144 matched exactly between LCT C++ and the
  independent static Top Tree C++ route.

```text
== 1. Source SHA-256 ==
  final_triplet.cpp: 2c3d0f6ee0e39c73aa95422a4a40d7b128328a81be12d64f4950fedaf0ce1bd7 [OK]
  triplet_agg.py: 1d217f250b3e4c10f416c8991bb4a164f61deaeb544de02c8cd30da66304430d [OK]
  triplet_toptree.cpp: 31886c14cd19ccb411c0c4b6d6efd1dace270d8fec66ea9547623cb6f1dd3fcb [OK]
== Compiling C++ sources (g++ -O2 -std=gnu++17) ==
== 2. Exact O(n^3) brute force (500 pairs, n=3..40) ==
  500/500 matched exhaustive triplet-topology brute force (11.69s).
== 3. Three-way cross-check (120 pairs, n=50..600 + 10 structured) ==
  130/130 matched across LCT C++, LCT Python, and static Top Tree C++ (18.80s).
== 4. Built-in invariant flags (--ref, --check, --check2) ==
  --ref 40/40 passed; --check/--check2 30/30 passed with 0 failures (1.91s).
== 5. Large-scale exact cross-check (--large) ==
  n=131072 comb_right /balanced : answer=125098070687773  LCT=1.234s  TopTree=1.497s  MATCH
  n=131072 random     /random   : answer=125105571749768  LCT=2.162s  TopTree=1.224s  MATCH
  n=262144 random     /balanced : answer=1000782225809693  LCT=4.343s  TopTree=4.025s  MATCH
  n=262144 balanced   /balanced : answer=1000790157847865  LCT=5.460s  TopTree=3.771s  MATCH
```


---

## 8. Fresh rerun on published sources after comment-path redaction

After replacing the local compiler path on comment line 1048 of `src/final_triplet.cpp`
with plain `g++` (and updating `EXPECTED_SHA256` in `tests/run_correctness.py` to match
the published file's hash), we reran the full suite including `--large`:

Command:
`python tests/run_correctness.py --large`

```text
== 1. Source SHA-256 ==
  final_triplet.cpp: 701d67f2c50d73bf24b089704e81f88c53807329ff85bc547171e668498df7f4 [OK]
  triplet_agg.py: 1d217f250b3e4c10f416c8991bb4a164f61deaeb544de02c8cd30da66304430d [OK]
  triplet_toptree.cpp: 31886c14cd19ccb411c0c4b6d6efd1dace270d8fec66ea9547623cb6f1dd3fcb [OK]
== Compiling C++ sources (g++ -O2 -std=gnu++17) ==
== 2. Exact O(n^3) brute force (500 pairs, n=3..40) ==
  500/500 matched exhaustive triplet-topology brute force (11.94s).
== 3. Three-way cross-check (120 pairs, n=50..600 + 10 structured) ==
  130/130 matched across LCT C++, LCT Python, and static Top Tree C++ (20.60s).
== 4. Built-in invariant flags (--ref, --check, --check2) ==
  --ref 40/40 passed; --check/--check2 30/30 passed with 0 failures (2.13s).
== 5. Large-scale exact cross-check (--large) ==
  n=131072 comb_right /balanced : answer=125098070687773  LCT=1.262s  TopTree=1.497s  MATCH
  n=131072 random     /random   : answer=125105571749768  LCT=2.102s  TopTree=1.365s  MATCH
  n=262144 random     /balanced : answer=1000782225809693  LCT=5.396s  TopTree=3.490s  MATCH
  n=262144 balanced   /balanced : answer=1000790157847865  LCT=5.761s  TopTree=3.767s  MATCH
```
