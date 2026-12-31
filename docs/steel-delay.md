# Five days late on structural steel

A project manager needs to know which teams to call. Use the bundled schedule to simulate a five-day delay to T10. The scenario is hypothetical, even when the retrieved records mention other delays.

## Claude Desktop with the local MCP server

1. Install the base dependencies using the README. Start the Flask service with `CHIEF_MODE=offline python orchestrator.py` in the activated environment. Keep it running.
2. Run `python -c 'import sys, pathlib; print(sys.executable); print(pathlib.Path("mcp_chief.py").resolve())'` from the repository root. These are the command and argument for the [MCP configuration](../README.md#webhook-and-mcp).
3. In Claude Desktop's developer settings, edit the local MCP configuration. Merge the `chief-of-staff` entry into any existing `mcpServers` object. Substitute both absolute paths. Keep credentials out of this configuration.
4. Quit and reopen the desktop app. Confirm that the tool is listed and ask:

> Use analyze_project_risk for task T10 and a delay of 5 days. List the teams I should contact first, separate indirect effects, and give me the source filenames. Do not infer a project completion date.

The server works offline in this setup. The desktop application may still send tool output to its model. Only use approved data. You do not need a second model call inside Flask.

## Check the answer

| First call | Task | Score |
|---|---|---:|
| Structural | T11 Roof decking and waterproofing | 0.50 |
| Architectural | T12 Exterior cladding | 0.50 |
| MEP | T13 Electrical rough-in and T14 HVAC rough-in | 0.50 each |

There are five additional tasks downstream. The [week 13 meeting](../project_docs/meeting_004.txt) mentions T11 on hold pending T10. The [supplier email](../project_docs/email_013.txt) provides historical context. A retrieved file can be unrelated to the scenario. No score measures days lost.

Try T20 next. There should be no downstream tasks. An unknown ID such as T99 should return a tool error.

## Troubleshooting

- Missing tool: check both absolute paths and restart the client. Do not launch the stdio server in the Flask terminal.
- Service error: try the README curl command first. Check whether a custom webhook URL is set.
- Missing structured data: a legacy relay may only forward text. Connect directly to the local Flask endpoint to receive the schedule.
