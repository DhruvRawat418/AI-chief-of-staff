# AI Chief of Staff

**If structural steel arrives five days late, which crews should the project manager call first?**

This construction scheduling prototype follows task dependencies, retrieves related project records and returns a brief through a command line, Flask webhook or Model Context Protocol (MCP) tool. The included Greenfield schedule has 20 tasks, 29 dependencies and 15 supporting documents.

## A delay on T10

The steel erection task has four direct successors. A project manager can check roofing, cladding, electrical and HVAC plans first, then review five more tasks further downstream.

| Distance from T10 | Tasks exposed | Score for five days |
|---|---|---:|
| 1 step | T11 roofing, T12 cladding, T13 electrical, T14 HVAC | 0.50 |
| 2 steps | T16 partitions, T17 electrical fit-out, T18 commissioning, T19 paving | 0.25 |
| 3 steps | T20 inspection and handover | 0.17 |

Compare the [supplier email](project_docs/email_013.txt) with the [site meeting notes](project_docs/meeting_004.txt). These documents provide historical context. The five-day scenario is a user input.

## Try it locally

Use Python 3.12 or 3.14. The default demo needs no keys, model downloads or running services after installation.

```bash
git clone https://github.com/DhruvRawat418/AI-chief-of-staff.git
cd AI-chief-of-staff
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python orchestrator.py --demo T10 --days 5
```

The JSON includes all nine affected tasks, their teams, hop counts, scores and retrieved filenames. Try T20 to see a valid task with no successors. The demo always runs offline, even if live mode is configured for Flask.

## How it works

```mermaid
flowchart TD
    A[MCP client] --> B[Python stdio tool]
    B --> C[Flask delay webhook]
    C --> D[Validate task and delay]
    E[Offline CLI] --> D
    D --> F[NetworkX dependency traversal]
    F --> G{Retrieval mode}
    G -->|Offline| H[Keyword search and fixed summary]
    G -->|Live| I[Task ID + Chroma search and OpenAI draft]
    H --> J[Report with scores and source filenames]
    I --> J
```

- [Graph engine](graph_engine.py) reads whitespace or quoted comma-separated predecessors and rejects unknown references, duplicate IDs and cycles. A single traversal visits each reachable task once at its shortest distance.
- [Retrieval](rag_pipeline.py) ranks keyword overlap with extra weight on document titles in offline mode. Live mode updates the local Chroma index when documents change or disappear.
- [Reporting](orchestrator.py) calculates scores before generating text. Each score is `min(1, delay_days / (10 × hops))`, rounded to two decimals. A task reached along multiple paths appears once.

Scores prioritize review. They do not estimate probability, available slack, critical path or the final completion date. The graph uses the supplied dependencies and ignores task duration.

## Webhook and MCP

Run `python orchestrator.py` and use a second terminal to query the local service.

```bash
curl -sS http://127.0.0.1:5001/webhook/delay_report \
  -H 'Content-Type: application/json' \
  -d '{"task_id":"T10","delay_days":5}'
```

The endpoint returns HTTP 400 for invalid input and 503 if analysis is unavailable. It binds to localhost and has no authentication. Keep it local.

For an MCP client, replace both paths with absolute paths on your machine. Keep Flask running.

```json
{
  "mcpServers": {
    "chief-of-staff": {
      "command": "/path/to/AI-chief-of-staff/.venv/bin/python",
      "args": ["/path/to/AI-chief-of-staff/mcp_chief.py"]
    }
  }
}
```

Call `analyze_project_risk` with the same two fields. The tool returns the warning and filenames. Use the webhook for the full structured report. To reuse an existing n8n relay, set `CHIEF_WEBHOOK_URL` in the MCP process to a trusted endpoint accepting this payload and returning a JSON `warning` string. The relay receives task IDs and delays.

## Optional live mode

Install `python -m pip install -r requirements-live.txt`. Copy `.env.example` to `.env` if needed. Set `CHIEF_MODE=live` and `OPENAI_API_KEY` locally, then restart Flask. The default model is `gpt-4o-mini`.

Chroma downloads its embedding model on first use and maintains a local `chroma_db/` directory. The live workflow sends the task details, impacts and up to three retrieved documents to OpenAI. Use approved data only. Calls may incur charges. Review generated statements against the cited documents before acting.

## Verification

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python evaluate.py
# Optional after installing the live dependencies, no OpenAI key needed
python evaluate.py --vector
python evaluate.py --hybrid
```

The offline suite covers graph validation, score calculations, document updates, API failures and a real MCP stdio round trip through Flask. Tests use doubles for external inference. The [evaluation script](evaluate.py) checks whether one designated supplier email appears in the first three results for each of five sample tasks.

| Search method | Target found in top three |
|---|---:|
| Offline keyword search | 5 of 5 |
| Chroma alone | 2 of 5 |
| Exact task ID in title, then Chroma | 5 of 5 |

The five queries come from the bundled schedule. Chroma alone missed the steel supplier email even though its title contains T10. Live mode now places titles mentioning the exact task ID first and fills remaining slots with unique semantic results. Keyword search tied it on this small development set. These results measure retrieval only. They do not establish performance on new projects or the accuracy of generated warnings.

The vector comparison used Chroma 1.5.9 with its default local embedding model. The live requirements pin the tokenizer to a compatible version. Embedding models may truncate long documents.

**Regression caught during review.** The original parser split only on commas, treating space-separated IDs as extra tasks. It found two successors for T10 across all distances. The [regression test](tests/test_analysis.py) now checks all nine and their scores.

## License

This project is proprietary. All rights reserved.
