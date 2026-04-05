from __future__ import annotations

from pydantic import BaseModel, Field


class Candidate(BaseModel):
    id: str
    name: str
    resume_text: str
    answers: list[str]
    skills: list[str]


class RankRequest(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    top_k: int = 25
    min_score: float = 0.0


class RankedCandidate(BaseModel):
    candidate: Candidate
    score: float
    ai_probability: float
    copy_probability: float
    reasons: list[str]


class RankResponse(BaseModel):
    total_processed: int
    ranked: list[RankedCandidate]


class InterviewStartRequest(BaseModel):
    candidate_id: str
    role: str = "Software Engineering Intern"
    total_rounds: int = 3


class InterviewAnswerRequest(BaseModel):
    answer: str


class InterviewTurn(BaseModel):
    round_number: int
    question: str
    answer: str
    score: float
    feedback: str


class InterviewSession(BaseModel):
    session_id: str
    candidate_id: str
    role: str
    current_round: int
    total_rounds: int
    status: str
    next_question: str | None = None
    transcript: list[InterviewTurn] = Field(default_factory=list)


class InterviewAutonomousResponse(BaseModel):
    session: InterviewSession
    final_score: float


class DetectionRequest(BaseModel):
    text: str


class DetectionResponse(BaseModel):
    ai_probability: float
    copy_probability: float
    flags: list[str]


class OutcomeFeedback(BaseModel):
    candidate_id: str
    hired: bool
    performance_score: float = Field(ge=0, le=100)


class LearningUpdateResponse(BaseModel):
    adaptive_skill_boosts: dict[str, float]


class MemoryWriteRequest(BaseModel):
    namespace: str
    key: str
    value: dict


class MemoryReadResponse(BaseModel):
    namespace: str
    key: str
    value: dict | None


class HiringRunRequest(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    candidate_limit: int = 1000
    shortlist_size: int = 30


class AgentRunRequest(HiringRunRequest):
    episodes: int = Field(default=1, ge=1, le=20)


class AgentRunSummary(BaseModel):
    run_id: str
    processed_candidates: int
    shortlisted: int
    hired_count: int
    average_final_score: float
    top_results: list[dict]
    memory_backend: str
    memory_key: str


class AgentRunResponse(BaseModel):
    episodes: int
    summaries: list[AgentRunSummary]
    final_adaptive_skill_boosts: dict[str, float]
