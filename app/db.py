# load mcp
import os
import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "dbname": os.getenv("POSTGRES_DB", "sales_db"),
    "name": os.getenv("POSTGRES_USER", "agent_user"),
    "password": os.getenv("POSTGRES_PASSWORD", "agent_password"),
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": os.getenv("POSTGRES_PORT", "5433"),
}

def get_onlyread_connection():
    # devuelve la conexion PostgresSQL (solo lectura) y timeout
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    conn.set_session(readonly=True, autocommit=True)

    with conn.cursor() as cur:
        cur.execute("SET statement_timeout = 5000;")

    return conn