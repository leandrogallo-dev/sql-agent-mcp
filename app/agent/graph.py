import os
import re
import requests
from langgraph.graph import END, StateGraph

from app.agent.state import AgentState
from app.mcp_server import get_schema, run_readonly_sql

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:3b") # modelo chico

def _call_ollama(system_prompt: str, user_prompt: str) -> str:
    resp = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False,
            "options": {"temperature": 0.0}
        },
        timeout=120
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"].strip()

def _extract_sql(text: str) -> str:
    # elimina los bloques sql si los devolvio el modelo
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text.strip()

def load_schema_node(state: AgentState) -> dict:
    # get schema del MCP Server
    return {
        "schema": get_schema(),
        "attempts": 0,
        "max_attempts": state.get("max_attempts", 3),
        "error": None,
    }

def generate_sql_node(state: AgentState) -> dict:
    system_prompt = """
        You are a senior PostgreSQL analyst.
        Write ONLY a single valid read-only PostgreSQL SELECT (or WITH) query.
        Rules:
        - Use ONLY the tables and columns listed in the schema.
        - Do NOT include explanations, markdown prose, or semicolons.
        - Output only the SQL query.
    """

    user_prompt = f"""
        Schema: {state['schema']}
        Question: {state['question']}
    """

    if state.get("error"):
        user_prompt += f"""
            Your previous query failed: {state['sql_query']}
            Error message: {state['error']}
            Fix the SQL query and output ONLY the corrected SQL.
        """

    raw_output = _call_ollama(system_prompt, user_prompt)
    cleaned_sql = _extract_sql(raw_output)

    return {
        "sql_query": cleaned_sql,
        "attempts": state["attempts"] + 1
    }



def execute_sql_node(state: AgentState) -> dict: 
    # ejecuta la query de forma segura desde el mcp server
    result = run_readonly_sql(state["sql_query"])
    if result.get("status") == "ok":
        return { "sql_result": result, "error": None }
    
    return { "sql_result": result, "error": result.get("message", "Unknown SQL error") }

def format_answer_node(state: AgentState) -> dict:
    # redacta la respuesta final basada estrictamente en el resultado SQL.
    result = state.get("sql_result", {})
    if result.get("status") != "ok":
        return {
            "answer": f"No pude responder la pregunta tras {state['attempts']} intentos. Último error: {state.get('error')}"
        }

    system_prompt = """
        You are a clear, concise data analyst.
        Answer the user's question ONLY using the SQL query result provided.
        Always mention exact numbers and keep the answer brief.
    """

    user_prompt = f"""
        Question: {state['question']}
        Executed SQL: {result['executed_sql']}
        Row count: {result['row_count']}
        Rows: {result['rows']}
        Answer:
    """

    answer = _call_ollama(system_prompt, user_prompt)
    return {"answer": answer}

def should_retry(state: AgentState) -> str:
    if state.get("error") and state["attempts"] < state["max_attempts"]:
        return "retry"
    
    return "done"

def build_agent_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("load_schema", load_schema_node)
    workflow.add_node("generate_sql", generate_sql_node)
    workflow.add_node("execute_sql", execute_sql_node)
    workflow.add_node("format_answer", format_answer_node)

    workflow.set_entry_point("load_schema")
    workflow.add_edge("load_schema", "generate_sql")
    workflow.add_edge("generate_sql", "execute_sql")

    workflow.add_conditional_edges(
        "execute_sql",
        should_retry,
        {
            "retry": "generate_sql",
            "done": "format_answer",
        }
    )
    workflow.add_edge("format_answer", END)

    return workflow.compile()


agent_app = build_agent_graph()