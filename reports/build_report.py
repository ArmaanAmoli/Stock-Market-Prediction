"""Build the LaTeX technical report and record verifiable PDF metadata."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
LATEX = REPORTS / "latex"
CACHE = REPORTS / ".report-cache" / "latex"
OUTPUT = REPORTS / "Stock_Market_Prediction_Technical_Report.pdf"
VERIFICATION = REPORTS / "verification" / "report.json"


def run(command: list[str], *, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, cwd=cwd, check=True, text=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tectonic", default=os.getenv("TECTONIC") or shutil.which("tectonic"))
    parser.add_argument("--skip-figures", action="store_true", help="Reuse existing report figures")
    args = parser.parse_args()
    if not args.tectonic:
        parser.error("Tectonic was not found; pass --tectonic /path/to/tectonic or set TECTONIC")
    tectonic = Path(args.tectonic).expanduser().resolve()
    if not tectonic.is_file():
        parser.error(f"Tectonic binary does not exist: {tectonic}")

    if not args.skip_figures:
        run([sys.executable, str(REPORTS / "generate_figures.py")])
    expected_figures = list((REPORTS / "figures").glob("*.png"))
    if len(expected_figures) < 33:
        raise RuntimeError(f"Expected at least 33 report figures, found {len(expected_figures)}")

    run([sys.executable, str(REPORTS / "generate_report.py")])
    CACHE.mkdir(parents=True, exist_ok=True)
    run([
        str(tectonic),
        "--keep-logs",
        "--keep-intermediates",
        "--reruns",
        "2",
        "--outdir",
        str(CACHE),
        "main.tex",
    ], cwd=LATEX)

    built_pdf = CACHE / "main.pdf"
    if not built_pdf.is_file():
        raise RuntimeError(f"Tectonic completed without creating {built_pdf}")
    shutil.copy2(built_pdf, OUTPUT)

    reader = PdfReader(OUTPUT)
    page_text = [(page.extract_text() or "").strip() for page in reader.pages]
    blank_pages = [index + 1 for index, text in enumerate(page_text) if len(text) < 10]
    unresolved_pages = [index + 1 for index, text in enumerate(page_text) if "??" in text]
    if not reader.pages:
        raise RuntimeError("Compiled PDF has no pages")
    if blank_pages:
        raise RuntimeError(f"Compiled PDF has blank or nearly blank pages: {blank_pages}")
    if unresolved_pages:
        raise RuntimeError(f"Compiled PDF contains unresolved '??' markers on pages: {unresolved_pages}")

    logs = "\n".join(path.read_text(errors="replace") for path in CACHE.glob("*.log"))
    unresolved_log_markers = [
        marker for marker in ("undefined references", "undefined citations", "Citation", "Reference")
        if marker in logs and "undefined" in logs.lower()
    ]
    if unresolved_log_markers:
        raise RuntimeError("LaTeX log reports undefined references or citations")

    compiler = subprocess.run(
        [str(tectonic), "--version"], check=True, text=True, capture_output=True
    ).stdout.strip()
    result = {
        "verification_date": datetime.now(timezone.utc).isoformat(),
        "scope": "methodology and aggregate results draft",
        "compiler": compiler,
        "pdf": str(OUTPUT.relative_to(ROOT)),
        "pages": len(reader.pages),
        "file_size_bytes": OUTPUT.stat().st_size,
        "sha256": sha256(OUTPUT),
        "pdf_title": reader.metadata.title if reader.metadata else None,
        "figures_available": len(expected_figures),
        "figures_included": sum(
            path.read_text(encoding="utf-8").count("\\fullfigure")
            for path in (LATEX / "chapters").glob("*.tex")
        ),
        "latex_chapters": len(list((LATEX / "chapters").glob("*.tex"))),
        "blank_pages": blank_pages,
        "unresolved_reference_pages": unresolved_pages,
        "figure_generation_skipped": args.skip_figures,
    }
    VERIFICATION.parent.mkdir(parents=True, exist_ok=True)
    VERIFICATION.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
