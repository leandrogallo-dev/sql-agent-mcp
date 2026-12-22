import json
from collections.abc import Generator

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from app.agent.graph import agent_app
from app.db import get_readonly_connection
from app.schemas import AgentAskRequest, AgentAskResponse

app = FastAPI(
    title="SQL Agent API",
    description="Agente de Text-to-SQL. ",
    version="1.0.0"
)

@app.get("/health")
def health_check():
    try:
        conn = get_readonly_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1;") # mini test
        conn.close()
        return {
            "status": "ok",
            "database": "connected"
        }
    except Exception as httpe:
        raise HTTPException(status_code=503, detail=f"Database error: {httpe}")

@app.post("/ask", response_model=AgentAskResponse)
def ask_agent(payload: AgentAskRequest):
    # ejectua el grafo completo y devuelve en json
    res = agent_app.invoke(
        {
            "question": payload.question,
            "max_attempts": payload.max_attempts
        }
    )

    sql_result = res.get("sql_result") or {}

    return AgentAskResponse(
        question=payload.question,
        sql_query=res.get("sql_query", ""),
        attempts=res.get("attempts", 0),
        error=res.get("error"),
        row_count=sql_result.get("row_count", 0),
        rows=sql_result.get("rows", []),
        answer=res.get("answer", ""),
    )

# Gemini ... 
def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

@app.post("/ask/stream")
def ask_agent_stream(payload: AgentAskRequest):
    """Transmite en tiempo real cada nodo que ejecuta LangGraph (Server-Sent Events)."""

    def event_generator() -> Generator[str, None, None]:
        inputs = {
            "question": payload.question,
            "max_attempts": payload.max_attempts,
        }
        try:
            for step in agent_app.stream(inputs):
                for node_name, output in step.items():
                    yield _sse_event(
                        "step",
                        {
                            "node": node_name,
                            "attempts": output.get("attempts"),
                            "sql_query": output.get("sql_query"),
                            "error": output.get("error"),
                            "answer": output.get("answer"),
                        },
                    )
            yield _sse_event("done", {"status": "completed"})
        except Exception as e:
            yield _sse_event("error", {"message": str(e)})

    return StreamingResponse(event_generator(), media_type="text/event-stream")