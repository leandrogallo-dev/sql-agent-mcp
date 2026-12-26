# load mcp
import os
import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "dbname": os.getenv("POSTGRES_DB", "sales_db"),
    "user": os.getenv("POSTGRES_USER", "agent_ro"),
    "password": os.getenv("POSTGRES_PASSWORD", "agent_ro_password"), # no se loguee como super usuario
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5434"))
}

def get_readonly_connection():
    # devuelve la conexion PostgresSQL (solo lectura) y timeout
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    conn.set_session(readonly=True, autocommit=True)

    with conn.cursor() as cur:
        cur.execute("SET statement_timeout = 5000;")

    return conn