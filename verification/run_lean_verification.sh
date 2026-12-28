#!/usr/bin/env bash
# Reproducible local verification of the external splay pattern-avoidance theorem.
#
# Usage (with an existing cslib-frontier checkout + dependencies + built/cached mathlib):
#   CSLF_ROOT=/path/to/cslib-frontier ./run_lean_verification.sh
#
# What it does:
#   1. Runs `lake build +CslibFrontier.DataStructure.SplayTree.PatternLinear:olean`
#      (compiles the module from source using the local Lean 4.37.0 toolchain; the
#      transitive 54 CslibFrontier + 5 Cslib source modules are compiled from source
#      when not already present in .lake/build).
#   2. Runs `VerifyAxioms.lean` via `lake env lean` (prints kernel #print axioms,
#      checks exact theorem statement shapes via `example ... exact`, and evaluates
#      splay sanity checks; writes `splay_cases.txt`).
#   3. Runs `check_splay_diff.py` (independent Python pointer-based splay vs Lean output).
#   4. Runs `audit_lean_closure.py` (closure import counts, forbidden-token scan;
#      GitHub tree-API blob SHA-1 check runs when CHECK_GITHUB=1, default 0 = offline).
#
# Environment notes:
#   * Requires Lean toolchain `leanprover/lean4:v4.37.0` on PATH (or set LEAN_BIN_DIR).
#   * Lake 5.0 has no `-j` flag; parallelism is controlled by LEAN_NUM_THREADS.
#   * We pass `--no-cache -K enableArtifactCache=false` so Lake never contacts the
#     cslib-frontier / Reservoir artifact-cache infrastructure; mathlib `.olean`
#     files are expected to be present under .lake/packages/mathlib/.lake/build
#     (obtainable with `lake exe cache get`, or the offline flags documented in README).

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CSLF_ROOT="${CSLF_ROOT:-}"

if [[ -z "$CSLF_ROOT" || ! -f "$CSLF_ROOT/lakefile.lean" && ! -f "$CSLF_ROOT/lakefile.toml" ]]; then
    echo "ERROR: set CSLF_ROOT to a cslib-frontier checkout (lakefile not found at '$CSLF_ROOT')" >&2
    exit 2
fi

if [[ -n "${LEAN_BIN_DIR:-}" ]]; then
    export PATH="$LEAN_BIN_DIR:$PATH"
fi
export LEAN_NUM_THREADS="${LEAN_NUM_THREADS:-4}"
# Avoid inheriting user URL-rewrite / credential helpers for subprocess git calls:
export GIT_CONFIG_GLOBAL="${GIT_CONFIG_GLOBAL:-/dev/null}"

LAKE_FLAGS=(--no-cache -K enableArtifactCache=false)
cd "$CSLF_ROOT"

echo "== 1. Build target module from source =="
lake "${LAKE_FLAGS[@]}" build +CslibFrontier.DataStructure.SplayTree.PatternLinear:olean

echo "== 2. Run VerifyAxioms.lean =="
lake "${LAKE_FLAGS[@]}" env lean "$HERE/VerifyAxioms.lean"
mv -f "$CSLF_ROOT/splay_cases.txt" "$HERE/splay_cases.txt"

echo "== 3. Differential test: Lean splay vs Python pointer splay =="
python "$HERE/check_splay_diff.py" "$HERE/splay_cases.txt"

echo "== 4. Closure audit =="
AUDIT_ARGS=(--root "$CSLF_ROOT")
if [[ "${CHECK_GITHUB:-0}" == "1" ]]; then
    AUDIT_ARGS+=(--check-github)
fi
python "$HERE/audit_lean_closure.py" "${AUDIT_ARGS[@]}"

echo "ALL LEAN VERIFICATION STEPS PASSED."
