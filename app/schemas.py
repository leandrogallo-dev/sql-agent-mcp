from pydantic import BaseModel, Field


class AgentAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    max_attempts: int = Field(default=3, ge=1, le=5)


class AgentAskResponse(BaseModel):
    question: str
    sql_query: str
    attempts: int
    error: str | None
    row_count: int
    rows: list[dict]
    answer: str