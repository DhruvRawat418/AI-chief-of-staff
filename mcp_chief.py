"""Expose the delay service over MCP stdio."""
import os
from pathlib import Path
from typing import Annotated

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from pydantic import Field

load_dotenv(Path(__file__).resolve().parent / ".env")
app = FastMCP("chief-of-staff")
LOCAL = "http://127.0.0.1:5001/webhook/delay_report"


@app.tool()
async def analyze_project_risk(
    task_id: Annotated[str, Field(strict=True, min_length=1)],
    delay_days: Annotated[int, Field(strict=True, gt=0)],
) -> str:
    """Find affected tasks and project evidence for a delay, e.g. T10 and 5 days."""
    try:
        async with httpx.AsyncClient(timeout=45, trust_env=False) as client:
            response = await client.post(os.getenv("CHIEF_WEBHOOK_URL", LOCAL),
                                         json={"task_id": task_id, "delay_days": delay_days})
        if response.status_code == 400:
            raise ValueError("Check the task ID and delay")
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get("warning"), str) or not data["warning"].strip():
            raise ValueError("Missing warning")
        return data["warning"]
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        raise RuntimeError("Check the delay service, task ID and delay days.") from None


if __name__ == "__main__":
    app.run(transport="stdio")
