# server mcp
from mcp.server.mcpserver import MCPServer

from app.db import get_readonly_connection
from app.services.sql_guard import validate_query

mcp = MCPServer("sales-sql-mcp")

@mcp.tool()
def get_schema() -> str:
    # devuelve el esquema de datos(fils y cols) de la db de ventas 
    sql = """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position;
    """
    
    conn = get_readonly_connection() # app/db.py

    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    finally:
        conn.close()

    tables: dict[str, list[str]] = {}
    for row in rows:
        table = row["table_name"]
        tables.setdefault(table, []).append(f"{row['column_name']} ({row['data_type']})")

    lines = [f"- {table}: {', '.join(cols)}" for table, cols in tables.items()] # imprimir esto dsp
    return "\n".join(lines)

@mcp.tool()
def run_readonly_sql(query: str) -> dict:
    # valida la query y devuelve un diccionario si todo va bien
    try:
        safe_sql = validate_query(query, max_limit=100)
        print("[+] MCP Server -> ok query. ")
    except ValueError as ve:
        return {
            "status": "error",
            "error_type": "guardrail",
            "message": str(ve)
        }

    conn = get_readonly_connection() # app/db.py

    try:
        with conn.cursor() as cur:
            cur.execute(safe_sql)
            rows = cur.fetchmany(100)
            columns = [desc[0] for desc in cur.description] if cur.description else []

            # pasar los valores a string/float serializable
            serializable_rows = [
                {k: (float(v) if hasattr(v, "as_tuple") else str(v) if not isinstance(v, (int, float, bool, type(None))) else v) for k, v in dict(r).items()}
                for r in rows
            ]

        return {
            "status": "ok",
            "executed_sql": safe_sql,
            "columns": columns,
            "row_count": len(serializable_rows),
            "rows": serializable_rows,
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": "sql_execution",
            "executed_sql": safe_sql,
            "message": str(e),
        }

    finally:
        conn.close()

if __name__ == "__main__":
    mcp.run()