"""Optional MCP server (stdio): pip install "resumematch[mcp]"; run `resumematch-mcp --allow DIR`.

Read-only. Documents are read only from allowed directories. Nothing is written, so no confirmation is needed.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from . import core

ALLOWED: list[Path] = []


def _check(path: str) -> Path:
    p = Path(path).resolve()
    if not ALLOWED:
        raise ValueError("no allowed directories configured (use --allow)")
    if not any(p == r or r in p.parents for r in ALLOWED):
        raise PermissionError(f"{p} is outside the authorized directories")
    return p


def analyze_resume(resume_path: str, job_description_path: str, min_count: int = 2) -> dict:
    """Keyword coverage of a resume vs a job description (txt/md/docx/pdf). Not an official ATS score."""
    return core.analyze_files(_check(resume_path), _check(job_description_path), min_count)


def analyze_text(resume_text: str, job_description_text: str, min_count: int = 2) -> dict:
    """Same analysis on raw text passed directly (no file access)."""
    return core.analyze(resume_text, job_description_text, min_count)


def _safe(fn):
    """Report the real reason a tool failed (e.g. 'outside the authorized directories') instead of a generic error."""
    import functools
    try:
        from mcp.server.fastmcp.exceptions import ToolError
    except ImportError:
        from mcp.server.mcpserver.exceptions import ToolError

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except Exception as e:  # noqa: BLE001 - deliberately broad: every failure becomes a readable tool error
            raise ToolError(f"{type(e).__name__}: {e}") from None
    return wrapper


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        from mcp.server.mcpserver import MCPServer as FastMCP
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow", action="append", default=[])
    a = ap.parse_args()
    env = [x for x in os.environ.get("RESUMEMATCH_ALLOWED_DIRS", "").split(os.pathsep) if x]
    ALLOWED[:] = [Path(x).resolve() for x in a.allow + env]
    mcp = FastMCP("resumematch")
    for fn in (analyze_resume, analyze_text):
        mcp.tool()(_safe(fn))
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
