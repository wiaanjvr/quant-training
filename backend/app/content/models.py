"""Typed curriculum content. Content files are data; these models are their contract."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Independence = Literal["guided", "scaffolded", "specified", "open", "defended"]
ChallengeType = Literal[
    "programming_puzzle",
    "data",
    "mathematical",
    "research",
    "ml",
    "architecture",
    "debugging",
    "production",
    "boss",
    "review",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ----------------------------------------------------------------------------- curriculum map


class LessonRef(Strict):
    """A lesson as declared in the curriculum map (authored or still planned)."""

    id: str
    name: str
    kind: Literal["lesson", "boss", "project", "capstone"] = "lesson"
    topics: list[str] = Field(default_factory=list)
    concepts: dict[str, str] = Field(default_factory=dict)  # introduced here: id -> display name
    revisits: list[str] = Field(default_factory=list)
    context: str = ""
    milestone: int | None = None
    requires: list[str] | None = None  # lesson ids; default is the previous lesson in the module


class Module(Strict):
    id: str
    name: str
    summary: str = ""
    tier: int
    stage: int
    milestone: int
    location: str
    requires: list[str] = Field(default_factory=list)
    independence: Independence = "guided"
    outcome: str = ""
    environment: str | None = None  # workstation backdrop; defaults to the track's
    lessons: list[LessonRef] = Field(default_factory=list)
    track: str = ""


class Capstone(Strict):
    id: str
    name: str
    stage: int
    tier: int
    requires: list[str] = Field(default_factory=list)
    independence: Independence = "specified"
    brief: str = ""
    deliverables: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    assessed_on: list[str] = Field(default_factory=list)
    improves_with: list[str] = Field(default_factory=list)
    milestone: int | None = None
    environment: str | None = None  # workstation backdrop; default: the track of the most advanced required module


# ----------------------------------------------------------------------------- authored lessons


class Question(Strict):
    """A concept check or interpretation question, graded on the server."""

    id: str
    type: Literal["mcq", "numeric", "predict"]
    prompt: str
    code: str | None = None
    options: list[str] | None = None
    answer: Any
    tolerance: float = 1e-6
    explain: str
    concept: str | None = None
    # False when `code` is illustrative and depends on files or on the player's own functions, so the
    # test suite cannot run it to confirm the answer key.
    runnable: bool = True


class DialogLine(Strict):
    who: str  # cast id, or "player"
    text: str


class Ticket(Strict):
    subject: str
    summary: str
    dialog: list[DialogLine]


class Experiment(Strict):
    id: str  # also the id of the check in explore_checks.py that detects it
    prompt: str
    insight: str = ""  # shown once the experiment is detected


class Explore(Strict):
    intro: str
    widget: str | None = None
    widget_params: dict[str, Any] = Field(default_factory=dict)
    starter: str = ""
    experiments: list[Experiment] = Field(default_factory=list)
    checks_source: str = ""
    language: Literal["python", "sql"] = "python"
    datasets: list[str] = Field(default_factory=list)
    files: dict[str, str] = Field(default_factory=dict)  # workspace name -> absolute source path
    sandbox: dict[str, bool] = Field(default_factory=dict)
    setup_sql: str = ""


class Capability(Strict):
    id: str
    name: str
    description: str


class Challenge(Strict):
    id: str
    lesson_id: str | None = None
    stage: str  # implement | apply | master | partN | review
    title: str
    type: ChallengeType = "programming_puzzle"
    brief_mode: Independence = "guided"
    independent: bool = False  # hints capped, no solution reveal before a pass
    npc: str | None = None
    concepts: list[str] = Field(default_factory=list)
    revisits: list[str] = Field(default_factory=list)
    brief: str
    acceptance: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    understanding: list[Question] = Field(default_factory=list)
    xp: int | None = None
    limits: dict[str, float] = Field(default_factory=dict)
    datasets: list[str] = Field(default_factory=list)
    quality: dict[str, bool] = Field(default_factory=dict)
    language: Literal["python", "sql"] = "python"
    files: dict[str, str] = Field(default_factory=dict)  # workspace name -> absolute source path
    sandbox: dict[str, bool] = Field(default_factory=dict)  # e.g. {processes: true}
    setup_sql: str = ""  # SQL challenges: tables and rows created before the player's script runs
    check_after_error: bool = False  # run the checks even when the player's code or SQL raised (s.error holds it)
    starter: str = ""
    solution: str = ""
    checks_source: str = ""
    debrief: str = ""  # shown after a pass: what a professional would notice


class StageDef(Strict):
    id: str
    kind: Literal["understand", "explore", "challenge"]
    label: str
    challenge_id: str | None = None


class Lesson(Strict):
    id: str
    module_id: str
    kind: Literal["lesson", "boss", "project", "capstone"] = "lesson"
    title: str
    npc: str
    location: str
    estimated_minutes: int = 45
    ticket: Ticket
    understand: str = ""
    questions: list[Question] = Field(default_factory=list)
    explore: Explore | None = None
    stages: list[StageDef] = Field(default_factory=list)
    challenges: dict[str, Challenge] = Field(default_factory=dict)  # by stage id
    capability: Capability | None = None
    debrief: list[DialogLine] = Field(default_factory=list)
