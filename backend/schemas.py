"""Pydantic models that validate requests and shape responses."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Status = Literal["todo", "in_progress", "done"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BoardInput(BaseModel):
    name: Name
    description: Description = ""


class ListInput(BaseModel):
    name: Name
    status: Status = "todo"


class CardInput(BaseModel):
    title: Title
    description: Description = ""


class CardMove(BaseModel):
    list_id: int
    position: int = Field(ge=0)


class CardOut(ORMModel):
    id: int
    list_id: int
    title: str
    description: str
    position: int


class ListOut(ORMModel):
    id: int
    board_id: int
    name: str
    status: Status
    position: int
    cards: list[CardOut]


class BoardOut(ORMModel):
    id: int
    name: str
    description: str


class BoardDetail(BoardOut):
    lists: list[ListOut]


class TaskCounts(BaseModel):
    total: int
    completed: int
    pending: int
    in_progress: int


class SummaryText(BaseModel):
    """The written part of a summary. The AI model must reply in this shape."""

    progress_summary: str
    current_status: str
    blockers: list[str]
    recommendations: list[str] = Field(min_length=3, max_length=3)


class BoardSummary(SummaryText):
    counts: TaskCounts
    source: Literal["ai", "fallback"]
