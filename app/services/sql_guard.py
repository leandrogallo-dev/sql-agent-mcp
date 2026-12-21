# valida cualquier query generada por el llm antes de tocar la base de datos (important!)

import re # regular expression

FORBIDDEN_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "GRANT",
    "REVOKE",
    "COPY",
    "EXECUTE",
    "CALL"
)

FORBIDDEN_PATTERN = re.compile(
    r"\b(" + "|".join(FORBIDDEN_KEYWORDS) + r")\b",
    flags=re.IGNORECASE,
)

def validate_query(query: str, max_limit: int = 100) -> str:
    # valida si la query es solo de lectura y agrega un LIMIT a la fuerza para evitar saturaciones por las dudas

    if not query or not query.strip():
        raise ValueError("[!] La query esta vacia. ")

    cleaned = query.strip().rstrip(";").strip() # evita qsl injetions como "SELECT 1';' DROP TABLE ..."
    if ";" in cleaned:
        raise ValueError("[!] No se permiten otras sentencias en la query. ")

    if "--" in cleaned or "/*" in cleaned:
        raise ValueError("[!] No se permiten comentarios en la query. ") 

    first_word = cleaned.split()[0].upper()
    if first_word not in {"SELECT", "WITH"}:
        raise ValueError(f"[!] La query esta incompleta. (llego: {first_word})") 


    match = FORBIDDEN_PATTERN.search(cleaned) # buscar palabras clave prohibidas
    if match:
        raise ValueError(f"[!] Key word prohibida: {match.group(1).upper()}. ")

    if not re.search(r"\bLIMIT\s+\d+\b", cleaned, flags=re.IGNORECASE): # forzar LIMIT al final
        cleaned = f"{cleaned} LIMIT {max_limit}"

    return cleaned