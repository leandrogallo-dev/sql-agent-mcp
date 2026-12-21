from typing import TypedDict


class AgentState(TypedDict):
    question: str
    schema: str
    sql_query: str
    sql_result: dict
    error: str | None
    attempts: int
    max_attempts: int
    answer: str