from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=6)

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("question must not be empty")
        return stripped


class SourceItem(BaseModel):
    id: int
    title: str
    reference: str | None = None
    page: int | None = None
    date: str | None = None
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    grounded: bool
    language: Literal["fr", "en"]
    sources: list[SourceItem]


class HealthResponse(BaseModel):
    status: str
    chunks: int


class ManifestSource(BaseModel):
    id: str
    title: str
    date: str | None = None
    language: str
    domain: list[str]
    summary: str
