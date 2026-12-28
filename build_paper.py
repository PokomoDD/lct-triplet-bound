#!/usr/bin/env python3
"""Build the informal paper PDF from paper/main.tex and copy it to ./paper.pdf.

Usage:
    python build_paper.py

Finds pdflatex and bibtex on PATH (with MiKTeX per-user fallback on Windows),
runs pdflatex -> bibtex -> pdflatex -> pdflatex inside paper/, checks the final
log for errors, undefined references/citations, and reports overfull boxes,
then copies paper/main.pdf to the repository root as paper.pdf.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PAPER_DIR = ROOT / "paper"


def find_tool(name: str) -> str:
    exe = shutil.which(name)
    if exe:
        return exe
    fallback = Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64")) / f"{name}.exe"
    if fallback.is_file():
        return str(fallback)
    sys.exit(f"ERROR: could not find {name} on PATH or standard MiKTeX location")


def run(cmd, cwd):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    res = subprocess.run([str(c) for c in cmd], cwd=str(cwd), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-60:])
        print(tail, file=sys.stderr)
        sys.exit(f"ERROR: command failed with exit code {res.returncode}: {' '.join(cmd)}")
    return res.stdout


def main():
    pdflatex = find_tool("pdflatex")
    bibtex = find_tool("bibtex")
    tex_files = sorted(PAPER_DIR.glob("*.tex"))
    labels = {}
    refs = []
    cites = []
    for f in tex_files:
        t = f.read_text(encoding="utf-8")
        bad = [ch for ch in t if ord(ch) > 127]
        if bad:
            sys.exit(f"ERROR: non-ASCII characters in {f.name}: {sorted(set(bad))}")
        # strip comments for label/ref scan (naive: % not preceded by backslash)
        lines = []
        for ln in t.splitlines():
            out = []
            i = 0
            while i < len(ln):
                if ln[i] == "%" and (i == 0 or ln[i - 1] != "\\"):
                    break
                out.append(ln[i])
                i += 1
            lines.append("".join(out))
        clean = "\n".join(lines)
        import re
        for m in re.finditer(r"\\label\{([^}]+)\}", clean):
            lab = m.group(1)
            if lab in labels:
                sys.exit(f"ERROR: duplicate label {lab} in {f.name} and {labels[lab]}")
            labels[lab] = f.name
        for m in re.finditer(r"\\(?:ref|eqref|pageref|autoref)\{([^}]+)\}", clean):
            refs.extend(m.group(1).split(","))
        for m in re.finditer(r"\\cite(?:\[[^\]]*\])*\{([^}]+)\}", clean):
            cites.extend(k.strip() for k in m.group(1).split(",") if k.strip())

    bib_text = (PAPER_DIR / "references.bib").read_text(encoding="utf-8")
    import re
    bibkeys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib_text))
    missing_bib = sorted(set(cites) - bibkeys)
    if missing_bib:
        sys.exit(f"ERROR: citation keys missing from references.bib: {missing_bib}")
    # Note: labels defined via \tag or inside included files are all in *.tex; allow standard sectioning refs too.
    missing_ref = sorted(set(r.strip() for r in refs if r.strip() and r.strip() not in labels))
    if missing_ref:
        print("WARNING: refs not found among \\label{} commands (check if valid or external):", missing_ref)

    pdflatex_cmd = [pdflatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
    run(pdflatex_cmd, PAPER_DIR)
    run([bibtex, "main"], PAPER_DIR)
    run(pdflatex_cmd, PAPER_DIR)
    run(pdflatex_cmd, PAPER_DIR)

    log = (PAPER_DIR / "main.log").read_text(encoding="utf-8", errors="replace")
    problems = []
    for pat in ["There were undefined references", "Citation", "Reference", "multiply defined", "! LaTeX Error"]:
        for line in log.splitlines():
            if pat in line and ("undefined" in line.lower() or "multiply" in line.lower() or "LaTeX Error" in line):
                problems.append(line.strip())
    overfull = [ln.strip() for ln in log.splitlines() if "Overfull \\hbox" in ln or "Overfull \\vbox" in ln]

    if problems:
        print("Log problems detected:")
        for p in sorted(set(problems)):
            print("  ", p)
        sys.exit(1)

    out_pdf = PAPER_DIR / "main.pdf"
    if not out_pdf.is_file() or out_pdf.stat().st_size == 0:
        sys.exit("ERROR: paper/main.pdf missing or empty")

    dest = ROOT / "paper.pdf"
    shutil.copyfile(out_pdf, dest)
    print(f"OK: built {out_pdf} and copied to {dest} ({dest.stat().st_size} bytes).")
    print(f"Overfull box warnings: {len(overfull)} (informational; inspect PDF layout)")
    for ln in overfull[:40]:
        print("  ", ln)


if __name__ == "__main__":
    main()
