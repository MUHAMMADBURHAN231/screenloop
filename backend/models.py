from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class MetStatus(str, Enum):
    YES = "yes"
    PARTIAL = "partial"
    NO = "no"


class AdvocateStrength(str, Enum):
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"


class RoleEntry(BaseModel):
    title: str
    company: str
    duration: str = ""
    highlights: list[str] = Field(default_factory=list)


class ParsedProfile(BaseModel):
    name: str
    roles: list[RoleEntry] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    education: str = ""
    years_exp: float = 0.0
    gaps: list[str] = Field(default_factory=list)
    raw_flags: list[str] = Field(default_factory=list)


class RequirementExtraction(BaseModel):
    requirements: list[str] = Field(default_factory=list)


class RequirementScore(BaseModel):
    requirement: str
    met: MetStatus
    evidence_quote: str
    weight: float = Field(default=1.0, ge=0.5, le=2.0)
    note: str = ""


class EvaluationResult(BaseModel):
    requirements: list[RequirementScore] = Field(default_factory=list)
    score_0_100: int = Field(default=0, ge=0, le=100)
    verdict_line: str = ""
    red_flags: list[str] = Field(default_factory=list)


class AdvocateResult(BaseModel):
    case_for: str
    strength: AdvocateStrength
    overlooked_evidence: list[str] = Field(default_factory=list)
    recommend_second_look: bool = False


class AgentTrace(BaseModel):
    agent: str
    prompt: str
    response_raw: str
    parsed: dict[str, Any] | None = None
    error: str | None = None


class AgentExecutionError(ValueError):
    def __init__(self, message: str, trace: AgentTrace) -> None:
        super().__init__(message)
        self.trace = trace


class CandidateStatus(str, Enum):
    PENDING = "pending"
    PARSING = "parsing"
    EVALUATING = "evaluating"
    ADVOCATING = "advocating"
    RESCORING = "rescoring"
    COMPLETE = "complete"
    NEEDS_MANUAL_REVIEW = "needs_manual_review"
    FAILED = "failed"


class CandidateResult(BaseModel):
    candidate_id: str
    filename: str
    raw_text: str = ""
    status: CandidateStatus = CandidateStatus.PENDING
    parsed: ParsedProfile | None = None
    evaluation: EvaluationResult | None = None
    evaluation_before_rescore: EvaluationResult | None = None
    advocate: AdvocateResult | None = None
    final_score: int = 0
    rank: int | None = None
    second_look: bool = False
    traces: list[AgentTrace] = Field(default_factory=list)
    error: str | None = None


class PipelineStage(str, Enum):
    IDLE = "idle"
    PARSING = "parsing"
    EVALUATING = "evaluating"
    ADVOCATING = "advocating"
    RANKING = "ranking"
    COMPLETE = "complete"
    FAILED = "failed"


class ProgressEvent(BaseModel):
    stage: PipelineStage
    message: str
    candidate_id: str | None = None
    progress: float = 0.0
    timestamp: float = 0.0


class ScreeningRun(BaseModel):
    run_id: str
    job_description: str
    requirements: list[str] = Field(default_factory=list)
    requirements_trace: AgentTrace | None = None
    stage: PipelineStage = PipelineStage.IDLE
    candidates: list[CandidateResult] = Field(default_factory=list)
    events: list[ProgressEvent] = Field(default_factory=list)
    created_at: float = 0.0
    completed_at: float | None = None
    error: str | None = None


class OutreachDraft(BaseModel):
    candidate_id: str
    candidate_name: str
    subject: str
    body: str


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    model: str
    version: str = "1.0.0"
    demo_mode: bool = False
