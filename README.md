# sql-agent-mcp

Production-style **Text-to-SQL AI Agent** built with **LangGraph**, **MCP (*Model Context Protocol*)**, **FastAPI (SSE Streaming)**, **PostgreSQL 16**, and **Ollama**, featuring multi-layer read-only **SQL guardrails**, automatic **self-correction loops**, unit tests (`pytest`), and an automated **Execution Accuracy** benchmark.

---
![Demo del agente](assets/vid1.gif)
---

## Architecture

```mermaid
flowchart TB
    classDef user fill:#7c2d12,stroke:#fb923c,color:#f8fafc,stroke-width:1.5px;
    classDef api fill:#14532d,stroke:#4ade80,color:#f8fafc,stroke-width:1.5px;
    classDef agent fill:#581c87,stroke:#c084fc,color:#f8fafc,stroke-width:2px;
    classDef mcp fill:#713f12,stroke:#facc15,color:#f8fafc,stroke-width:1.5px;
    classDef db fill:#0f4c81,stroke:#38bdf8,color:#f8fafc,stroke-width:2px;

    USER(("User / Client")):::user

    subgraph API ["FastAPI Backend (app/main.py)"]
        ASK["POST /ask (JSON)"]:::api
        STREAM["POST /ask/stream (SSE)"]:::api
        HEALTH["GET /health"]:::api
    end

    subgraph GRAPH ["LangGraph Agent (app/agent/graph.py)"]
        SCHEMA["1. load_schema"]:::agent
        GEN["2. generate_sql\n(Ollama qwen2.5:3b)"]:::agent
        EXEC["3. execute_sql"]:::agent
        FMT["4. format_answer"]:::agent

        SCHEMA --> GEN --> EXEC
        EXEC -->|"Error & attempts < max"| GEN
        EXEC -->|"OK or max attempts"| FMT
    end

    subgraph MCP ["MCP Server (app/mcp_server.py)"]
        T1["get_schema()"]:::mcp
        T2["run_readonly_sql(query)"]:::mcp
        GUARD["sql_guard.py\n(SELECT/WITH only, no DDL/DML,\nno comments, forced LIMIT)"]:::mcp
    end

    DB[("PostgreSQL 16\nsales_db (readonly session,\n5s statement_timeout)")]:::db

    USER <--> API
    ASK --> SCHEMA
    STREAM -.->|"Real-time step events"| SCHEMA
    SCHEMA <--> T1
    EXEC <--> T2
    T2 --> GUARD --> DB
    T1 --> DB
    FMT --> API
```

### Key Features
- **Agentic Self-Correction (`LangGraph`):** Cyclic state graph that reads PostgreSQL execution errors, fixes the generated SQL query, and retries automatically (`max_attempts`).
- **Standardized Tooling (`MCP`):** Exposes `get_schema` and `run_readonly_sql` through `FastMCP`.
- **Defense-in-Depth Security:**
  1. Application-level guardrail (`app/services/sql_guard.py`): enforces `SELECT`/`WITH`, blocks DDL/DML, comments, and multi-statement queries, and injects a `LIMIT`.
  2. Database-level enforcement (`app/db.py`): `readonly=True` PostgreSQL sessions with a `5000 ms` `statement_timeout`.
- **Real-Time Streaming (`FastAPI` + SSE):** `POST /ask/stream` emits each graph node event as it runs.
- **Automated Testing & Evaluation:** `pytest` suite covering SQL injection/guardrail edge cases, plus `eval_agent.py` measuring **Execution Accuracy**, **First-Pass Rate**, and **Average Latency**.

---

## Project Structure

```text
sql-agent-mcp/
├── docker-compose.yml          # PostgreSQL 16 (port 5433)
├── pyproject.toml              # pytest configuration
├── sql/
│   └── init.sql                # E-commerce schema & seed data
├── app/
│   ├── db.py                   # Read-only PostgreSQL connection + timeout
│   ├── mcp_server.py           # FastMCP server (get_schema, run_readonly_sql)
│   ├── schemas.py              # Pydantic request/response models
│   ├── main.py                 # FastAPI app (/health, /ask, /ask/stream)
│   ├── agent/
│   │   ├── state.py            # LangGraph TypedDict state
│   │   └── graph.py            # Cyclic workflow with SQL self-correction
│   └── services/
│       └── sql_guard.py        # SQL safety validator
├── data/
│   ├── eval_questions.json     # Benchmark questions & expected values
│   └── eval_results.json       # Automated evaluation output
└── test/
    ├── test_sql_guard2.py      # pytest unit tests for guardrails
    └── eval_agent.py           # Execution Accuracy benchmark
```

---

## Quick Start

### 1. Start PostgreSQL
```bash
docker compose up -d
```

### 2. Pull the Local LLM (Ollama)
```bash
ollama pull qwen2.5:3b
```

### 3. Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install psycopg2-binary python-dotenv mcp langgraph requests fastapi uvicorn pydantic pytest
```

### 4. Run Tests & Evaluation
```bash
# Security guardrail unit tests
python -m pytest test/test_sql_guard2.py -v

# Execution Accuracy benchmark
python -m test.eval_agent
```

### 5. Start the API
```bash
uvicorn app.main:app --reload --port 8000
```
- Interactive docs: `http://localhost:8000/docs`
- SSE Streaming example:
```bash
curl -N -X POST http://localhost:8000/ask/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "¿Cuál fue el total de ventas completadas?"}'
```

---
![Demo del agente](assets/vid2.gif)
---
## Evaluation Results

Tested locally with `qwen2.5:3b` via Ollama (CPU) over `sales_db`:

| Metric | Value |
| :--- | :---: |
| **Execution Accuracy** | `87.5%` *(7/8 — fix case #2 expected sum `11620.0` for `100%`)* |
| **First-Pass Rate** | `87.5%` *(7/8)* |
| **Avg Latency** | `7,711 ms` *(includes initial Ollama cold start on case #1)* |

## License

MIT License — feel free to use, adapt, and build on top of this project.
