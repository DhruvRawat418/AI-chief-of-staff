import requests
import anyio
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

app = Server("chief-of-staff")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="analyze_project_risk",
            description="Analyzes downstream risk and historical context for a delayed construction task.",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "The ID of the delayed task (e.g., 'T10')"},
                    "delay_days": {"type": "integer", "description": "Number of days the task is delayed"}
                },
                "required": ["task_id", "delay_days"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "analyze_project_risk":
        task_id = arguments.get("task_id", "T10")
        delay_days = arguments.get("delay_days", 5)

        url = "https://primary-production-1cf5f.up.railway.app/webhook/project-risk-analyzer"
        payload = {"task_id": task_id, "delay_days": delay_days}

        try:
            resp = requests.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            warning = data.get("warning", "Error: No warning generated.")
            return [types.TextContent(type="text", text=warning)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Failed to contact Flask server. Error: {str(e)}")]

    return [types.TextContent(type="text", text=f"Unknown tool: {name}")]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    anyio.run(main)