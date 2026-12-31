"""Expose the delay service over MCP stdio."""
import os
from pathlib import Path
from typing import Annotated

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent / ".env")
app = FastMCP("chief-of-staff")
LOCAL = "http://127.0.0.1:5001/webhook/delay_report"


class Impact(BaseModel):
    task_id: str
    task_name: str
    team_affected: str
    hops_away: int = Field(gt=0)
    new_risk_score: float = Field(ge=0, le=1)


class Schedule(BaseModel):
    task_id: str
    task: str
    delay_days: int
    mode: str
    affected_count: int
    direct: list[str]
    impacts: list[Impact]
    sources: list[str]


class Report(BaseModel):
    warning: str
    # A legacy n8n relay can return just the warning.
    schedule: Schedule | None = None


def tool_result(data, task_id, delay_days):
    if not isinstance(data, dict) or not isinstance(data.get("warning"), str) or not data["warning"].strip():
        raise ValueError("Missing warning")
    report = Report(warning=data["warning"])
    if Schedule.model_fields.keys() & data.keys():
        schedule = Schedule.model_validate(data, strict=True)
        if (schedule.task_id != task_id or schedule.delay_days != delay_days
                or schedule.affected_count != len(schedule.impacts)):
            raise ValueError("Mismatched report")
        report.schedule = schedule
    return CallToolResult(content=[TextContent(type="text", text=report.warning)],
                          structuredContent=report.model_dump())


@app.tool()
async def analyze_project_risk(
    task_id: Annotated[str, Field(strict=True, min_length=1)],
    delay_days: Annotated[int, Field(strict=True, gt=0)],
) -> Annotated[CallToolResult, Report]:
    """Find affected tasks and project evidence for a delay, e.g. T10 and 5 days."""
    try:
        async with httpx.AsyncClient(timeout=45, trust_env=False) as client:
            response = await client.post(os.getenv("CHIEF_WEBHOOK_URL", LOCAL),
                                         json={"task_id": task_id, "delay_days": delay_days})
        if response.status_code == 400:
            raise ValueError("Check the task ID and delay")
        response.raise_for_status()
        return tool_result(response.json(), task_id, delay_days)
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        raise RuntimeError("Check the delay service, task ID and delay days.") from None


if __name__ == "__main__":
    app.run(transport="stdio")
