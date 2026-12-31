"""Send a real stdio tool call to a local Flask test server."""
import asyncio
import sys
from threading import Thread

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from werkzeug.serving import make_server

from orchestrator import ROOT, app


async def exercise(url):
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_chief.py")],
                                   env={"CHIEF_WEBHOOK_URL": url})
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        assert [t.name for t in (await session.list_tools()).tools] == ["analyze_project_risk"]
        result = await session.call_tool("analyze_project_risk", {"task_id": "T10", "delay_days": 5})
        assert not result.isError
        assert (await session.list_tools()).tools[0].outputSchema
        data = result.structuredContent["schedule"]
        assert data["affected_count"] == len(data["impacts"]) == 9
        assert data["direct"] == ["T11", "T12", "T13", "T14"]
        assert data["impacts"][2]["team_affected"] == "MEP"
        assert data["impacts"][0]["new_risk_score"] == 0.5
        assert "email_013.txt" in data["sources"]
        assert "9 downstream tasks" in result.content[0].text
        assert "email_013.txt" in result.content[0].text
        for task, days in [("T99", 1), ("T10", 0)]:
            bad = await session.call_tool("analyze_project_risk", {"task_id": task, "delay_days": days})
            assert bad.isError


def test_stdio_to_http(monkeypatch):
    monkeypatch.setenv("CHIEF_MODE", "offline")
    with make_server("127.0.0.1", 0, app) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            asyncio.run(asyncio.wait_for(exercise(
                f"http://127.0.0.1:{server.server_port}/webhook/delay_report"), timeout=30))
        finally:
            server.shutdown()
            thread.join()
