# 🚀 AI Chief of Staff: Enterprise Risk & Dependency Orchestrator

## Executive Summary

The **AI Chief of Staff** is an event-driven, multi-modal microservice designed to analyze construction project schedules, predict downstream risks from task delays, and synthesize actionable executive warnings.

Originally scoped to utilize a Graph Neural Network (GNN), an architectural review determined that standard construction critical paths (e.g., 20-node schedules) lack the data volume required for neural network training without severe overfitting. Consequently, the math layer was strategically pivoted to a **Depth-Weighted Heuristic Propagation Model** using `NetworkX`. This achieves highly accurate path-dependency risk analysis with zero compute overhead, allowing the system to run lean enough to be orchestrated in the cloud.

---

## System Architecture

This project utilizes a decoupled, hybrid cloud/local microservice architecture:

| Layer | Component | Description |
|---|---|---|
| **User Interface** | Claude Desktop App (Local) | Integrated via the Model Context Protocol (MCP) |
| **Orchestration** | n8n on Railway (Cloud) | Horizontally scaled template — Primary, Worker, Redis, Postgres |
| **Network Tunneling** | `ngrok` | Bypasses internal OS port conflicts (e.g., macOS AirPlay on port 5000) by routing traffic to port 5001 |
| **Compute & Memory** | Python Flask Server (Local) | Houses the `NetworkX` graph math engine and a `ChromaDB` local vector database for RAG context injection |
| **Synthesis Engine** | OpenAI API | Final natural language generation |

### Pipeline Flow

```
Claude Desktop (MCP)
        │
        ▼
  n8n Webhook (Railway)
        │
        ▼
   ngrok Tunnel
        │
        ▼
Flask Server (Port 5001)
   ┌────┴────┐
NetworkX   ChromaDB
(Math)    (Memory/RAG)
   └────┬────┘
        │
        ▼
   OpenAI API
  (Synthesis)
        │
        ▼
  Executive Warning
  → n8n → Claude Chat
```

---

## 🛠 Prerequisites

- Python 3.10+
- `ngrok` account and CLI installed
- Claude Desktop App
- A free [Railway.app](https://railway.app) account

---

## ⚙️ Deployment & Setup Guide

### 1. Local Compute Engine (Flask + Math + Memory)

Clone the repository and set up your virtual environment:

```bash
git clone <your-repo-url>
cd final_project
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

> **Security Note:** Ensure your OpenAI API key is securely configured via environment variables and is **never** hardcoded into the repository.

Start the compute engine on port 5001:

```bash
python3 orchestrator.py
```

---

### 2. Network Tunneling (`ngrok`)

In a separate terminal window, open a secure tunnel to expose port 5001 to the cloud:

```bash
ngrok http 5001
```

Copy the generated **Forwarding URL** (e.g., `https://xyz.ngrok-free.dev`). You will need this in the next step.

---

### 3. Cloud Orchestration (n8n on Railway)

1. Deploy the **n8n (w/ workers)** template on Railway.
2. Build a 2-node workflow:

   | Node | Type | Configuration |
   |---|---|---|
   | **Node 1** | Webhook | Method: `POST` · Path: `project-risk-analyzer` · Respond: `When Last Node Finishes` |
   | **Node 2** | HTTP Request | Method: `POST` · URL: your `ngrok` URL + `/webhook/delay_report` · Header: `ngrok-skip-browser-warning: true` · Body: pass through Webhook JSON |

3. **Activate** the workflow and copy the **Production URL**.

---

### 4. Claude Desktop MCP Integration

1. Update your `claude_desktop_config.json` to point to the `mcp_chief.py` file in this repository.
2. Inside `mcp_chief.py`, set the target URL to your n8n Production URL:

```python
url = "https://primary-production-1cf5f.up.railway.app/webhook/project-risk-analyzer"
```

3. **Restart Claude Desktop** to load the new tool.

---

## 🚀 Usage Example

With all services running, open Claude Desktop and enter a natural language prompt:

> *"The steel supplier just informed me that Task T10 is delayed by 5 days. What is the impact?"*

### Expected Pipeline Execution

```
1. Claude triggers the `analyze_project_risk` MCP tool.
           │
2. Payload is sent to the Railway n8n Webhook.
           │
3. n8n routes the data down the ngrok tunnel to the local Flask server.
           │
4. NetworkX calculates direct and cascading risk scores.
   (e.g., T11 & T12 = 0.5 risk)
           │
5. ChromaDB queries historical project data.
   (e.g., scaffolding delays, mobilization dates)
           │
6. OpenAI synthesizes the math and memory into an Executive Warning.
           │
7. The warning flows back up the tunnel → n8n → Claude chat interface.
```

---

## 🧠 How the Risk Model Works

The **Depth-Weighted Heuristic Propagation Model** traverses the project dependency graph using `NetworkX`. When a task delay is reported:

- **Direct dependencies** (depth 1) receive the highest risk score.
- **Cascading dependencies** (depth 2+) are scored with a decay function based on graph distance.
- **Critical path tasks** are weighted more heavily based on their position in the schedule.

This approach provides deterministic, explainable risk scores without requiring training data, making it ideal for standard construction schedules with 10–50 nodes.

---

## 📁 Project Structure

```
final_project/
├── orchestrator.py         # Flask server — entry point for all compute
├── mcp_chief.py            # MCP tool definition for Claude Desktop
├── graph_engine.py         # NetworkX risk propagation logic
├── memory_store.py         # ChromaDB RAG context layer
├── requirements.txt        # Python dependencies
└── README.md
```

---

## 📦 Key Dependencies

```txt
flask
networkx
chromadb
openai
```

Install all dependencies with:

```bash
pip install -r requirements.txt
```

---

## 🔐 Environment Variables

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | Your OpenAI API key for synthesis |

Set via your shell or a `.env` file.

---

## 📄 License

This project is proprietary. All rights reserved.
