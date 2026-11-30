"""Pydantic models enforcing the strict data/study_data.json schema."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TaskStatus = Literal["pending", "in_progress", "done"]
PaperStatus = Literal["not_started", "reading", "read"]
AgentProvider = Literal["antigravity", "claude", "cursor", "codex"]
SummaryProvider = Literal["gemini", "claude", "openai"]


class Task(BaseModel):
    """Represents a single study task inside a day entry."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    description: str = ""
    comments: str = ""
    status: TaskStatus = "pending"
    time_spent_minutes: int = Field(default=0, ge=0)

    @field_validator("id", "title")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        """Ensure required identifiers and titles are not whitespace-only."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class StudyDay(BaseModel):
    """Represents a calendar day containing study tasks and daily notes."""

    model_config = ConfigDict(extra="forbid")

    date: str
    hidden: bool = False
    comments: str = ""
    tasks: list[Task] = Field(default_factory=list)

    @field_validator("date")
    @classmethod
    def validate_iso_date(cls, value: str) -> str:
        """Validate strict YYYY-MM-DD calendar date formatting."""
        if len(value) != 10:
            raise ValueError("Date must use exact YYYY-MM-DD format.")
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError(f"Invalid calendar date: {value}") from exc
        return value


class StudyMeta(BaseModel):
    """Top-level project metadata and Pomodoro defaults."""

    model_config = ConfigDict(extra="forbid")

    project_name: str = Field(..., min_length=1)
    last_updated: str
    pomodoro_minutes: int = Field(default=25, ge=1, le=180)

    @field_validator("project_name")
    @classmethod
    def validate_project_name(cls, value: str) -> str:
        """Ensure project_name is non-empty after stripping whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("project_name cannot be blank.")
        return cleaned


class StudyData(BaseModel):
    """Root study tracker document persisted to data/study_data.json."""

    model_config = ConfigDict(extra="forbid")

    meta: StudyMeta
    days: list[StudyDay] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_integrity_and_sort(self) -> "StudyData":
        """Enforce unique day dates, unique task IDs, and chronological day order."""
        seen_dates: set[str] = set()
        seen_task_ids: set[str] = set()

        for day in self.days:
            if day.date in seen_dates:
                raise ValueError(f"Duplicate day date found: {day.date}")
            seen_dates.add(day.date)

            for task in day.tasks:
                if task.id in seen_task_ids:
                    raise ValueError(f"Duplicate task id found: {task.id}")
                seen_task_ids.add(task.id)

        # Keep days strictly sorted from oldest to newest per AGENT_RULES.md
        self.days.sort(key=lambda item: item.date)
        return self


class PaperItem(BaseModel):
    """Represents a paper reading item in the references tracker."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    status: PaperStatus = "not_started"
    optional: bool = False


class ChecklistItem(BaseModel):
    """Represents a boolean checklist item for success criteria or book chapters."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    done: bool = False


class ReferencesData(BaseModel):
    """Companion data persisted to data/references_data.json (papers, criteria, book, doubts)."""

    model_config = ConfigDict(extra="forbid")

    papers: list[PaperItem] = Field(default_factory=list)
    criteria: list[ChecklistItem] = Field(default_factory=list)
    book_title: str = "Livro de referência (paralelo)"
    book_chapters: list[ChecklistItem] = Field(default_factory=list)
    doubts: str = ""
    decision_question: str = ""
    decision_families: str = ""


class PlanSummary(BaseModel):
    """Metadata entry for a single study plan inside data/plans.json."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    subtitle: str = "Plano de Estudos integrado ao NotebookLM"
    created_at: str


class PlansIndex(BaseModel):
    """Multi-plan registry persisted to data/plans.json."""

    model_config = ConfigDict(extra="forbid")

    active_plan_id: str = Field(..., min_length=1)
    plans: list[PlanSummary] = Field(default_factory=list)


class CreatePlanRequest(BaseModel):
    """Payload to create a new study plan."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    subtitle: str = "Plano de Estudos integrado ao NotebookLM"
    starter_template: bool = False


class ActivatePlanRequest(BaseModel):
    """Payload to switch the currently active study plan."""

    model_config = ConfigDict(extra="forbid")

    plan_id: str = Field(..., min_length=1)


class UpdatePlanRequest(BaseModel):
    """Payload to rename or update the subtitle of an existing study plan."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    subtitle: str | None = None


class ApiKeyStatus(BaseModel):
    """Safe API key status returned to the frontend (never exposes the raw key)."""

    provider: SummaryProvider = "gemini"
    configured: bool
    masked: str = ""
    model: str
    providers_configured: dict[str, bool] = Field(default_factory=dict)


class ApiKeyUpdateRequest(BaseModel):
    """Payload to save or remove an optional Summary API key and default model in .env."""

    model_config = ConfigDict(extra="forbid")

    provider: SummaryProvider | None = None
    api_key: str | None = None
    model: str | None = None
    clear_key: bool = False


class OpenAgentRequest(BaseModel):
    """Payload to launch the user's preferred local AI agent inside the Folio workspace."""

    model_config = ConfigDict(extra="forbid")

    agent: AgentProvider | None = None


class UiPreferences(BaseModel):
    """Persistent desktop/web UI preferences stored on disk in data/ui_prefs.json."""

    model_config = ConfigDict(extra="forbid")

    palette: Literal["terracota", "carmin", "botanico", "citrico"] = "terracota"
    mode: Literal["light", "dark"] = "light"
    glass: Literal["liquid", "subtle"] = "liquid"
    motion: bool = True
    tutorial_dismissed: bool = False
    preferred_agent: AgentProvider = "antigravity"
