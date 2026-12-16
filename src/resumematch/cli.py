from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import core

EX = Path(__file__).resolve().parents[2] / "examples"


def cmd_analyze(a) -> int:
    res = core.analyze_files(a.resume, a.jd, a.min_count)
    print(json.dumps(res, indent=2) if a.json else core.format_report(res, Path(a.resume).name))
    return 0


def cmd_rank(a) -> int:
    jd = core.read_document(a.jd)
    rows = []
    for p in sorted(Path(a.folder).iterdir()):
        if p.suffix.lower() in (".txt", ".md", ".docx", ".pdf"):
            try:
                r = core.analyze(core.read_document(p), jd, a.min_count)
                rows.append((r["keyword_coverage_pct"], p.name, len(r["missing"])))
            except core.ResumeMatchError as e:
                print(f"skipped {p.name}: {e}", file=sys.stderr)
    for cov, name, miss in sorted(rows, reverse=True):
        print(f"{cov:5.1f}%  {name}  ({miss} keywords missing)")
    return 0


def cmd_demo(a) -> int:
    jd, resumes = EX / "job_description.txt", sorted(EX.glob("resume_*.txt"))
    if not jd.is_file() or not resumes:
        print("examples not found (run from a source checkout)", file=sys.stderr)
        return 2
    print(core.format_report(core.analyze_files(resumes[0], jd), resumes[0].name))
    print("\nRanking all sample resumes:")
    for p in resumes:
        r = core.analyze_files(p, jd)
        print(f"  {r['keyword_coverage_pct']:5.1f}%  {p.name}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="resumematch", description="Keyword coverage of a resume against a job description (not an ATS score).")
    sub = p.add_subparsers(dest="cmd", required=True)
    an = sub.add_parser("analyze", help="analyze one resume")
    an.add_argument("resume")
    an.add_argument("jd")
    an.add_argument("--min-count", type=int, default=2, help="min repeats for a non-skill term to count as a keyword")
    an.add_argument("--json", action="store_true")
    an.set_defaults(fn=cmd_analyze)
    rk = sub.add_parser("rank", help="rank all resumes in a folder against one JD")
    rk.add_argument("folder")
    rk.add_argument("jd")
    rk.add_argument("--min-count", type=int, default=2)
    rk.set_defaults(fn=cmd_rank)
    d = sub.add_parser("demo", help="run on bundled samples")
    d.set_defaults(fn=cmd_demo)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except core.ResumeMatchError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
