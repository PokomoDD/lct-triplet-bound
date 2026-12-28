# Independent Verification of the External Splay Linearity Theorem

The final `O(n log n)` proof of the LCT triplet-counting algorithm reduces its remaining
splay rotations to the linearity of standard bottom-up splay on a fixed access word `W`
that avoids one fixed 72-element permutation pattern
`π = (213[312645])[1234]` (see the paper, Sections 4–8).

Rather than citing that external linearity theorem on trust, we:

1. **Recompiled its Lean 4 module from source** on a local machine with the official
   `leanprover/lean4:v4.37.0` release toolchain and the exact `lake-manifest.json`
   dependency pins of `cslib-frontier` commit
   `f0eaf35eb76b91b54f5f62da8358e3f423a724d5`.
2. **Audited the kernel axioms** (`#print axioms`) of the theorem and its companions:
   only `[propext, Classical.choice, Quot.sound]` — no `sorryAx` and no custom axioms.
3. **Checked exact theorem statement shapes** via standalone `example ... exact`
   elaborations (`VerifyAxioms.lean`), including `LinearOrder α` generality, `Nat`
   specialization, pattern-avoidance quantifier order, and pure-rotation bounds.
4. **Scanned the entire transitive source-import closure** (`audit_lean_closure.py`)
   for `sorry`, `axiom`, `admit`, `native_decide`, `unsafe`, `implemented_by`, `extern`
   (0 hits in the 54 `CslibFrontier` + 5 `Cslib` files), and verified that all 54
   `CslibFrontier` files match the upstream commit's Git blob SHA-1 (`54/54` match).
5. **Tested the Lean splay model against an independent pointer-based splay**
   (`check_splay_diff.py` vs `VerifyAxioms.lean`'s Lean `#eval` output): 1,500
   tree/sequence groups, 14,634 splay calls, 31,466 rotations, **0 mismatches**
   in per-splay rotation counts and final tree shapes.
6. **Verified finite proof primitives** in `check_proof_primitives.py`
   (pointer identities (167), pruning/sentinel identities, depth-1 repair tables,
   the `6!` stack lemma enumeration, the substitution lemma on 74,088 exhaustive
   permutation interleavings, and the `G` LIS ≤ 3 bound).

Verbatim outputs of all these runs are recorded in
[`VERIFIED_OUTPUTS.md`](VERIFIED_OUTPUTS.md).

---

## 1. Epistemic status and provenance caveats (read this first)

- **What the Lean kernel certificate proves**: given the definitions in the Lean
  modules (`BinaryTree`, `Ordered`, `elements`, `splay`, `splaySeqRotations`,
  `AvoidsListPattern`), the stated linear bound follows from Lean's logic with only
  `propext`, `Classical.choice`, `Quot.sound`. This is machine-checked proof, not an
  empirical or probabilistic claim.
- **Provenance of the formalization is explicitly non-refereed and AI-generated.**
  The upstream `cslib-frontier` manual (`manual/sources.md`, anchor
  `zhou2026dynamicallysuboptimal`, and `references.bib` key `Zhou2026DynamicallySuboptimal`)
  describes the upstream work verbatim as:
  - Author: Renfei Zhou.
  - Title: *Dynamically Suboptimal: Lean 4 Proofs of Linear Upper Bounds for Splay and
    Greedy Binary Search Trees*.
  - Location: GitHub repository `orbitingflea/dynamically-suboptimal`, commit
    `cec89367d5137bf8334b522171bdb377db2ac8cf` (2026-12-07 UTC, Apache 2.0).
  - Verbatim label: **"unrefereed AI-generated Lean 4 formalization"**.
  - The `cslib-frontier` adaptation `PatternLinear.lean` carries file header
    `Copyright (c) 2026 Renfei Zhou` and states it is adapted from that repository.
    `manual/sources.md` records automated non-author reviews of
    `exists_splaySeqRotations_le_of_avoidsPattern` in PR #12383 (2026-12-08 UTC).
- **Why we still rely on it and how we bridge the model gap**: because the theorem is
  kernel-checked with standard axioms, trust rests on (a) the Lean kernel + standard
  library foundations and (b) whether the formal model matches real splay trees.
  For (b), we read the model definitions (`splayUp` bottom-up pairing, `splay`,
  `splayCost`, `splaySeqRotations`, `elements`, `Ordered`, `AvoidsListPattern` /
  `ContainsListPattern` with `StrictMono time` and `StrictMono key` on distinct
  selected keys) and ran the differential test against an independently written
  pointer-based splay implementation.
- **What is NOT Lean-formalized**: the LCT algorithm's reduction from its real
  auxiliary-tree splay history to the non-shared `JOIN`/`CUT` expression language
  (the imported LCT propositions in Section 3 of the paper, with the simulation bridge
  in Sections 4–5) and the pattern-avoidance
  construction itself are proved by mathematical argument in the paper and in the
  accompanying Chinese research log `notes/PROJECT_NOTES_ASTRA.md`; they are **not**
  formalized in Lean here. Likewise, the unproved-in-general *dynamic optimality
  conjecture* is **not** assumed anywhere.
- **We did NOT run `lake comparator` sandboxing**: Lake 5.0 includes `lake comparator`
  (statement definitional-equality comparison against a challenge module plus
  `permitted_axioms` and kernel checks; full sandbox mode requires Linux `bubblewrap`).
  On this Windows machine we did not run its bubblewrap sandbox; instead we used
  direct source compilation of the module, `#print axioms` audit, and `example`
  definitional/statement type assertions. Users on Linux who want an additional
  cross-check can run `lake comparator` with a minimal challenge file stating only
  the theorem with `by sorry`.

---

## 2. Files in this directory

| File | Purpose | Needs Lean? |
|---|---|---|
| `VerifyAxioms.lean` | `#print axioms`, exact statement checks, `#eval` model checks, writes `splay_cases.txt` | Yes (inside checkout) |
| `check_splay_diff.py` | Independent pointer-based splay differential test on `splay_cases.txt` | No (Python 3 stdlib) |
| `audit_lean_closure.py` | Transitive import closure count, forbidden-token scan, GitHub blob SHA-1 check | No |
| `check_proof_primitives.py` | Pointer identities and finite combinatorial lemma checks | No |
| `run_lean_verification.sh` | One-command driver for steps 1–4 above on an existing checkout | Bash + checkout |
| `VERIFIED_OUTPUTS.md` | Verbatim outputs captured on our machine | — |

Quick checks without installing Lean at all:

```bash
python verification/check_proof_primitives.py
# To test the Lean-vs-pointer differential model on archived data, generate
# splay_cases.txt using the Lean step below, or run your own Lean session.
```

---

## 3. Reproducing the full Lean check from scratch

### Step A — Toolchain

Install official Lean `leanprover/lean4:v4.37.0` (matching `cslib-frontier`'s
`lean-toolchain` at commit `f0eaf35e...`), e.g. via `elan`:

```bash
elan toolchain install leanprover/lean4:v4.37.0
elan default leanprover/lean4:v4.37.0   # or prepend its bin directory to PATH for this shell only
lean --version
# Expected: Lean (version 4.37.0, ..., commit 8ace68f13a4e75a6379035dc8cb6366221ca8c1d, ...)
```

### Step B — Fetch `cslib-frontier` and its 10 pinned dependencies

Use a fresh directory; do not touch your other Lean projects. If your global git
config rewrites GitHub URLs through a proxy that stalls large fetches, you can
bypass global git config **for these commands only** by prefixing commands with
`GIT_CONFIG_GLOBAL=/dev/null` (we had to do this locally because a global
`url.https://gh-proxy.com/...insteadOf` rule stalled `mathlib` fetching; this does
not modify your git config files).

```bash
export GIT_CONFIG_GLOBAL=/dev/null   # optional: only if you have URL-rewrite config issues

mkdir cslf-repro && cd cslf-repro
git init repo && cd repo
git remote add origin https://github.com/cslib-community/cslib-frontier
git fetch --depth 1 origin f0eaf35eb76b91b54f5f62da8358e3f423a724d5
git checkout --detach f0eaf35eb76b91b54f5f62da8358e3f423a724d5
cd ..

# Read lake-manifest.json and fetch each dependency at its exact pinned rev into .lake/packages/<name>:
python3 - <<'PY'
import json, subprocess
from pathlib import Path
root = Path("repo").resolve()
manifest = json.loads((root / "lake-manifest.json").read_text())
pkgs_dir = root / ".lake" / "packages"
pkgs_dir.mkdir(parents=True, exist_ok=True)
for p in manifest["packages"]:
    name, url, rev = p["name"], p["url"], p["rev"]
    dst = pkgs_dir / name
    if dst.exists():
        continue
    subprocess.run(["git", "init", str(dst)], check=True)
    subprocess.run(["git", "-C", str(dst), "remote", "add", "origin", url], check=True)
    subprocess.run(["git", "-C", str(dst), "fetch", "--depth", "1", "origin", rev], check=True)
    subprocess.run(["git", "-C", str(dst), "checkout", "--detach", rev], check=True)
    got = subprocess.check_output(["git", "-C", str(dst), "rev-parse", "HEAD"], text=True).strip()
    assert got == rev, (name, got, rev)
    print("OK", name, rev)
PY
cd repo
```

Exact manifest pins we verified (for reference):
- `cslib`: `563b555c8d96cd552e9943adf7bf560801c12603`
- `mathlib`: `b19a33db3379b26e9dd8e640ee93c4f0548fca0a`
- `plausible`: `a8bf4891aaf66ddc65658bd750547a9bf92d24e9`
- `LeanSearchClient`: `bb1df0f7eae8bd95584b37b5f6bd33c6440d2e3c`
- `importGraph`: `f0ec96a5dd1e6b3bc30b24b8d4a8654f44400fb4`
- `proofwidgets`: `b73b2425e20b658d63cd5ae2ed30be6348834470`
- `aesop`: `ca855b22e68cfea2e5c1c10cc7df40ed293e1cc2`
- `Qq`: `18f91fdfbd847b5caa9f53cab0431d61a070bb7e`
- `batteries`: `18769424d1fbdc9c879be31a1c59d2f3aa5622b1`
- `Cli`: `34f029c3662d55f9d83b8231c636030769aaa555`

### Step C — Obtain mathlib `.olean` cache

At `f0eaf35e` (2026-12-22), `cslib-frontier`'s own remote `.ltar` caches returned
404 (MIT) / 403 (GCS) for that commit, so we fetched **official mathlib build cache**
matching mathlib pin `b19a33db...` from `https://cache.mathlib.org/mathlib4-master`.

If you keep the cache off your system drive (recommended; `.olean` trees are tens of
GBs unpacked, so reserve ~15–30 GB free space for mathlib build artifacts and source):

```bash
export MATHLIB_CACHE_DIR="$PWD/../mathlib_cache"
mkdir -p "$MATHLIB_CACHE_DIR"

# Standard mathlib cache fetch (works on normal setups):
lake exe cache get

# Alternative that we used when cslib-frontier's artifact-cache settings interfered:
# fetch only the mathlib modules imported by our closure boundary, disabling Lake's
# remote artifact cache infrastructure so mathlib oleans come from cache.mathlib.org:
# lake --no-cache -K enableArtifactCache=false exe cache get <boundary_mathlib_modules>
```

(If `lake exe cache get` fails to build the `cache` executable because other packages'
`.olean` dependencies are needed first, run the offline-flags variant
`lake --no-cache -K enableArtifactCache=false exe cache get` or build the target
directly in the next step — Lake will compile any non-cached dependency from source.)

### Step D — Build `PatternLinear` from source and run the checks

```bash
export LEAN_NUM_THREADS=4   # Lake 5.0 uses LEAN_NUM_THREADS, not `lake build -j`
lake --no-cache -K enableArtifactCache=false build +CslibFrontier.DataStructure.SplayTree.PatternLinear:olean
```

Then from this repository run:

```bash
CSLF_ROOT="$PWD" bash /path/to/lct-triplet-bound/verification/run_lean_verification.sh
```

(The wrapper is offline by default; prefix with `CHECK_GITHUB=1` to also query the GitHub tree API once for the 54-file blob-SHA-1 match.)

(Or run inside the `cslib-frontier` checkout manually:)
```bash
lake --no-cache -K enableArtifactCache=false env lean /path/to/lct-triplet-bound/verification/VerifyAxioms.lean
python /path/to/lct-triplet-bound/verification/check_splay_diff.py ./splay_cases.txt
python /path/to/lct-triplet-bound/verification/audit_lean_closure.py --root "$PWD" --check-github
```

### Expected resource use

- Transitive build job graph reported by Lake: **4,349 jobs** (`Build completed
  successfully (4349 jobs)`). With mathlib `.olean` cache present, the local
  `CslibFrontier`/`Cslib` source compilation takes roughly a few minutes (on our
  machine, dominated by mathlib-dependent tactic modules; `PatternLinear` itself
  compiled in 2.4 s).
- Closure source sizes: 54 `CslibFrontier` + 5 `Cslib` files, plus transitive parsed
  source modules from `Mathlib` (1,810), `Aesop` (132), `Batteries` (75),
  `ImportGraph` (42), `Plausible` (13), `ProofWidgets` (13), `Qq` (14),
  `LeanSearchClient` (4). All counts reproducible with `audit_lean_closure.py`.
