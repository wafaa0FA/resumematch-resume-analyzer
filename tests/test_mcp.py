import asyncio
import sys

import pytest

from resumematch import mcp_server as m
from resumematch.cli import EX


def test_text_tool_needs_no_files():
    r = m.analyze_text("python sql", "Python and SQL and Docker needed")
    assert 0 < r["keyword_coverage_pct"] < 100


def test_file_tool_scope(tmp_path, tmp_path_factory):
    m.ALLOWED[:] = [tmp_path.resolve()]
    try:
        (tmp_path / "r.txt").write_text("python sql")
        (tmp_path / "j.txt").write_text("python sql docker")
        assert m.analyze_resume(str(tmp_path / "r.txt"), str(tmp_path / "j.txt"))["keywords_total"] == 3
        with pytest.raises(PermissionError):
            m.analyze_resume(str(EX / "resume_strong.txt"), str(tmp_path / "j.txt"))
    finally:
        m.ALLOWED.clear()


def test_stdio_handshake(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def run():
        params = StdioServerParameters(command=sys.executable,
                                       args=["-m", "resumematch.mcp_server", "--allow", str(tmp_path)])
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                return {t.name for t in (await s.list_tools()).tools}

    assert asyncio.run(run()) == {"analyze_resume", "analyze_text"}


def test_tool_errors_carry_the_reason():
    """mcp 2.x reports only 'Error executing tool X' unless the failure is a ToolError; _safe keeps the real reason visible to clients."""
    import pytest
    from resumematch.mcp_server import _safe

    def boom():
        raise PermissionError("/data is outside the authorized directories")
    with pytest.raises(Exception, match="PermissionError: /data is outside the authorized directories"):
        _safe(boom)()
    assert _safe(lambda: 5)() == 5
