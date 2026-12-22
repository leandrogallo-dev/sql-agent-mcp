import json
import os
from html import escape
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
EVAL_PATH = Path(__file__).resolve().parent.parent / "data" / "eval_results.json"

SAMPLES = [
    "¿Cuál es el monto total de órdenes completadas?",
    "¿Cuántos clientes hay en cada ciudad?",
    "¿Qué segmento tiene más clientes?",
    "¿Cuál es el precio unitario del producto más caro?",
]

st.set_page_config(page_title="SQL Agent", page_icon="🗄️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
:root { --surface:#162235; --line:#26364F; --muted:#8FA1BA; --accent:#F2B544; --ok:#4CC38A; --err:#F07167; }
html, body, .stApp, button, input, textarea { font-family:'IBM Plex Sans', system-ui, sans-serif; }
code, pre { font-family:'IBM Plex Mono', monospace !important; }
.block-container { max-width:1060px; padding-top:3rem; }
header[data-testid="stHeader"] { background:transparent; }
#MainMenu, footer { visibility:hidden; }
section[data-testid="stSidebar"] { border-right:1px solid var(--line); }

.top { display:flex; justify-content:space-between; align-items:flex-end; gap:16px; flex-wrap:wrap;
       border-bottom:1px solid var(--line); padding-bottom:18px; margin-bottom:12px; }
.top h1 { font-size:1.9rem; font-weight:700; letter-spacing:-.02em; padding:0; margin:0; }
.top p { color:var(--muted); margin:4px 0 0; }
.status { font-size:.82rem; border:1px solid var(--line); border-radius:6px; padding:6px 12px; background:var(--surface); }
.status i { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:8px; }

.stButton > button { background:var(--surface); border:1px solid var(--line); border-radius:8px;
       justify-content:flex-start; text-align:left; min-height:3.4rem; transition:border-color .15s; }
.stButton > button:hover { border-color:var(--accent); color:var(--accent); }

div[data-testid="stChatMessage"] { background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:16px; }

.trace { margin:2px 0 12px 6px; border-left:2px solid var(--line); }
.step { position:relative; padding:4px 0 4px 18px; font-size:.86rem; color:var(--muted); }
.step::before { content:""; position:absolute; left:-6px; top:11px; width:10px; height:10px; border-radius:50%; background:var(--ok); }
.step.err::before { background:var(--err); }
.step b { color:#E8EEF7; font-weight:500; margin-right:8px; }

div[data-testid="stMetric"] { background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:16px 18px; }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=10, show_spinner=False)
def check_api_health() -> bool:
    try:
        return requests.get(f"{API_URL}/health", timeout=2).status_code == 200
    except requests.RequestException:
        return False


def step_html(data: dict) -> str:
    err, att = data.get("error"), data.get("attempts")
    detail = str(err) if err else (f"intento {att}" if att else "")
    cls = "step err" if err else "step"
    return f'<div class="{cls}"><b>{escape(str(data.get("node", "")))}</b>{escape(detail)}</div>'


def show_result(msg: dict):
    st.markdown(msg["content"])
    if msg.get("rows"):
        st.dataframe(pd.DataFrame(msg["rows"]), use_container_width=True, hide_index=True)
    if msg.get("sql_query"):
        with st.expander("Consulta SQL", expanded=True):
            st.code(msg["sql_query"], language="sql")
    if msg.get("trace"):
        with st.expander(f"Recorrido del agente · {msg.get('attempts', 0)} intento(s)"):
            st.markdown(f'<div class="trace">{msg["trace"]}</div>', unsafe_allow_html=True)


def ask_agent(question: str, max_attempts: int) -> dict:
    msg = {"role": "assistant", "content": "", "sql_query": "", "rows": None, "trace": "", "attempts": 0}
    with st.status("Analizando tu pregunta…", expanded=True) as status:
        trace_box, sql_box = st.empty(), st.empty()
        try:
            with requests.post(
                f"{API_URL}/ask/stream",
                json={"question": question, "max_attempts": max_attempts},
                stream=True,
                timeout=180,
            ) as resp:
                resp.raise_for_status()
                resp.encoding = "utf-8"
                event = None
                for line in resp.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    if line.startswith("event:"):
                        event = line[6:].strip()
                    elif line.startswith("data:") and event == "step":
                        data = json.loads(line[5:].strip())
                        msg["attempts"] = data.get("attempts") or msg["attempts"]
                        if data.get("sql_query"):
                            msg["sql_query"] = data["sql_query"]
                            sql_box.code(msg["sql_query"], language="sql")
                        msg["content"] = data.get("answer") or msg["content"]
                        msg["rows"] = data.get("rows") or msg["rows"]
                        msg["trace"] += step_html(data)
                        trace_box.markdown(f'<div class="trace">{msg["trace"]}</div>', unsafe_allow_html=True)
            if msg["content"]:
                status.update(label="Respuesta lista", state="complete", expanded=False)
            else:
                msg["content"] = "No se obtuvo una respuesta. Revisá el recorrido o reformulá la pregunta."
                status.update(label="Sin respuesta", state="error")
        except (requests.RequestException, json.JSONDecodeError) as e:
            msg["content"] = f"No se pudo consultar la API: {e}"
            status.update(label="Error de conexión", state="error")
    return msg


def queue_question(q: str):
    st.session_state.pending = q


def clear_chat():
    st.session_state.history = []


st.session_state.setdefault("history", [])
online = check_api_health()

with st.sidebar:
    st.markdown("### Configuración")
    max_attempts = st.slider("Intentos de autocorrección", 1, 5, 3)
    st.button("Nueva conversación", on_click=clear_chat, use_container_width=True)
    st.divider()
    with st.expander("Arquitectura"):
        st.markdown(
            "- **Orquestador:** LangGraph\n"
            "- **Protocolo:** FastMCP\n"
            "- **Seguridad:** solo `SELECT/WITH`, `LIMIT`, timeout 5 s\n"
            "- **Modelo:** Ollama `qwen2.5:3b`\n"
            "- **Base:** PostgreSQL 16 `sales_db`"
        )

color, label = ("var(--ok)", "API en línea") if online else ("var(--err)", "API sin conexión")
st.markdown(
    f'<div class="top"><div><h1>SQL Agent</h1><p>Consultá tu base de ventas en lenguaje natural.</p></div>'
    f'<div class="status"><i style="background:{color}"></i>{label}</div></div>',
    unsafe_allow_html=True,
)
if not online:
    st.warning("Levantá la API con uvicorn en el puerto 8000 y recargá la página.")

tab_chat, tab_eval = st.tabs(["Consultas", "Evaluación"])

with tab_chat:
    conversation = st.container()
    typed = st.chat_input("Preguntá sobre ventas, clientes o productos")
    prompt = st.session_state.pop("pending", None) or typed

    with conversation:
        if not st.session_state.history and not prompt:
            st.markdown("#### ¿Qué querés saber?")
            cols = st.columns(2)
            for i, q in enumerate(SAMPLES):
                cols[i % 2].button(q, key=f"s{i}", on_click=queue_question, args=(q,), use_container_width=True)

        for m in st.session_state.history:
            with st.chat_message(m["role"]):
                show_result(m)

        if prompt:
            user_msg = {"role": "user", "content": prompt}
            with st.chat_message("user"):
                show_result(user_msg)
            with st.chat_message("assistant"):
                answer = ask_agent(prompt, max_attempts)
                show_result(answer)
            st.session_state.history += [user_msg, answer]

with tab_eval:
    if not EVAL_PATH.exists():
        st.info("Todavía no hay resultados. Corré `python -m test.eval_agent` para generarlos.")
    else:
        ev = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
        metrics = [
            ("Precisión de ejecución", f'{ev["execution_accuracy"]}%'),
            ("Resueltas al primer intento", f'{ev["first_pass_rate"]}%'),
            ("Latencia promedio", f'{ev["avg_latency_ms"] / 1000:.1f} s'),
            ("Casos evaluados", ev["total_cases"]),
        ]
        for col, (name, value) in zip(st.columns(4), metrics):
            col.metric(name, value)

        df = pd.DataFrame(ev["results"])
        st.markdown("#### Latencia por caso (ms)")
        st.bar_chart(df.set_index("id")["latency_ms"], color="#F2B544")

        st.markdown("#### Detalle por consulta")
        st.dataframe(
            df[["id", "question", "passed", "attempts", "latency_ms", "sql_query"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "id": "Caso",
                "question": st.column_config.TextColumn("Pregunta", width="large"),
                "passed": st.column_config.CheckboxColumn("Correcta"),
                "attempts": "Intentos",
                "latency_ms": st.column_config.NumberColumn("Latencia", format="%d ms"),
                "sql_query": st.column_config.TextColumn("SQL", width="large"),
            },
        )