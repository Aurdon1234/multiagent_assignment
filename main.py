from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException, Query

from app.data import MOCK_CANDIDATES
from app.detection import ResponseDetector
from app.hiring_agent import HiringAgent
from app.internshala_client import get_internshala_client_from_env
from app.schemas import (
    AgentRunRequest,
    AgentRunResponse,
    AgentRunSummary,
    Candidate,
    DetectionRequest,
    DetectionResponse,
    HiringRunRequest,
    InterviewAnswerRequest,
    InterviewAutonomousResponse,
    InterviewSession,
    InterviewStartRequest,
    LearningUpdateResponse,
    MemoryReadResponse,
    MemoryWriteRequest,
    OutcomeFeedback,
    RankRequest,
    RankResponse,
)
from app.state import AgentState
from app.interview import InterviewEngine
from app.memory import OpenBrainMemory
from app.scoring import ScoringEngine

app = FastAPI(title="Autonomous Hiring Agent API")

state = AgentState(
    scoring=ScoringEngine(),
    interview=InterviewEngine(),
    memory=OpenBrainMemory(),
)
hiring_agent = HiringAgent(state)
agent_run_history: list[dict] = []

detector = ResponseDetector()
internshala_client = get_internshala_client_from_env(app=app)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "memory_backend": state.memory.backend,
        "candidate_pool_size": len(MOCK_CANDIDATES),
    }


@app.get("/mock-internshala/candidates", response_model=list[Candidate])
def mock_internshala_candidates(
    limit: int = Query(default=100, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
) -> list[Candidate]:
    return MOCK_CANDIDATES[offset : offset + limit]


@app.get("/candidates", response_model=list[Candidate])
async def get_candidates(
    limit: int = Query(default=100, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
) -> list[Candidate]:
    # Programmatic API access (not scraping): this calls the Internshala-style API endpoint.
    return await internshala_client.get_candidates(limit=limit, offset=offset)


@app.post("/rank", response_model=RankResponse)
async def rank_candidates(request: RankRequest) -> RankResponse:
    candidates = await internshala_client.get_candidates(limit=1200, offset=0)
    ranked = state.scoring.rank_candidates(
        candidates=candidates,
        required_skills=request.required_skills,
        preferred_skills=request.preferred_skills,
        top_k=request.top_k,
        min_score=request.min_score,
    )
    return RankResponse(total_processed=len(candidates), ranked=ranked)


@app.post("/interviews/start", response_model=InterviewSession)
async def start_interview(request: InterviewStartRequest) -> InterviewSession:
    candidates = await internshala_client.get_candidates(limit=1200, offset=0)
    candidate = next((c for c in candidates if c.id == request.candidate_id), None)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    session = state.interview.start(candidate, role=request.role, total_rounds=request.total_rounds)
    state.memory.write("interviews", session.session_id, session.model_dump())
    return session


@app.post("/interviews/{session_id}/answer", response_model=InterviewSession)
def answer_interview(session_id: str, request: InterviewAnswerRequest) -> InterviewSession:
    try:
        session = state.interview.answer(session_id=session_id, answer=request.answer)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    state.memory.write("interviews", session.session_id, session.model_dump())
    return session


@app.post("/interviews/autonomous/{candidate_id}", response_model=InterviewAutonomousResponse)
async def autonomous_interview(
    candidate_id: str,
    role: str = Query(default="Software Engineering Intern"),
    rounds: int = Query(default=3, ge=1, le=5),
) -> InterviewAutonomousResponse:
    candidates = await internshala_client.get_candidates(limit=1200, offset=0)
    candidate = next((c for c in candidates if c.id == candidate_id), None)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    session = state.interview.autonomous_run(candidate, role=role, total_rounds=rounds)
    final_score = state.interview.final_score(session)
    state.memory.write("interviews", session.session_id, session.model_dump())
    return InterviewAutonomousResponse(session=session, final_score=final_score)


@app.post("/detect", response_model=DetectionResponse)
async def detect_response(request: DetectionRequest) -> DetectionResponse:
    corpus = [" ".join(c.answers) for c in MOCK_CANDIDATES]
    ai_prob, copy_prob, flags = detector.detect(request.text, corpus)
    return DetectionResponse(ai_probability=round(ai_prob, 3), copy_probability=round(copy_prob, 3), flags=flags)


@app.post("/learning/outcome", response_model=LearningUpdateResponse)
async def apply_outcome(request: OutcomeFeedback) -> LearningUpdateResponse:
    candidates = await internshala_client.get_candidates(limit=1200, offset=0)
    candidate = next((c for c in candidates if c.id == request.candidate_id), None)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    boosts = state.scoring.apply_outcome(candidate, hired=request.hired, performance_score=request.performance_score)
    state.memory.write(
        "learning",
        f"outcome-{request.candidate_id}-{int(time.time())}",
        {
            "candidate_id": request.candidate_id,
            "hired": request.hired,
            "performance_score": request.performance_score,
            "adaptive_skill_boosts": boosts,
        },
    )
    state.memory.write("learning", "adaptive_skill_boosts", boosts)
    return LearningUpdateResponse(adaptive_skill_boosts=boosts)


@app.post("/memory/write")
def memory_write(request: MemoryWriteRequest) -> dict:
    state.memory.write(request.namespace, request.key, request.value)
    return {"status": "written", "backend": state.memory.backend}


@app.get("/memory/read", response_model=MemoryReadResponse)
def memory_read(namespace: str, key: str) -> MemoryReadResponse:
    value = state.memory.read(namespace, key)
    return MemoryReadResponse(namespace=namespace, key=key, value=value)


@app.post("/pipeline/run")
async def run_autonomous_hiring(request: HiringRunRequest) -> dict:
    candidates = await internshala_client.get_candidates(limit=request.candidate_limit, offset=0)

    ranked = state.scoring.rank_candidates(
        candidates=candidates,
        required_skills=request.required_skills,
        preferred_skills=request.preferred_skills,
        top_k=max(request.shortlist_size, 1),
        min_score=0,
    )

    finalists = []
    for item in ranked[: request.shortlist_size]:
        session = state.interview.autonomous_run(
            item.candidate,
            role="Software Engineering Intern",
            total_rounds=3,
        )
        interview_score = state.interview.final_score(session)
        final_score = round((0.65 * item.score) + (0.35 * interview_score), 2)

        finalists.append(
            {
                "candidate_id": item.candidate.id,
                "name": item.candidate.name,
                "ranking_score": item.score,
                "interview_score": interview_score,
                "final_score": final_score,
                "risk": {
                    "ai_probability": item.ai_probability,
                    "copy_probability": item.copy_probability,
                },
            }
        )

        state.memory.write("interviews", session.session_id, session.model_dump())

    finalists.sort(key=lambda x: x["final_score"], reverse=True)

    run_key = f"run-{int(time.time())}"
    run_payload = {
        "required_skills": request.required_skills,
        "preferred_skills": request.preferred_skills,
        "candidate_limit": request.candidate_limit,
        "shortlist_size": request.shortlist_size,
        "top_results": finalists[:10],
    }
    state.memory.write("hiring_runs", run_key, run_payload)

    return {
        "processed_candidates": len(candidates),
        "shortlisted": len(finalists),
        "top_results": finalists[:10],
        "memory_backend": state.memory.backend,
        "memory_key": run_key,
    }


@app.post("/agent/run", response_model=AgentRunResponse)
async def run_agent(request: AgentRunRequest) -> AgentRunResponse:
    candidates = await internshala_client.get_candidates(limit=request.candidate_limit, offset=0)
    summaries: list[AgentRunSummary] = []

    for _ in range(request.episodes):
        summary = hiring_agent.run_cycle(candidates=candidates, request=request)
        agent_run_history.append(summary)
        summaries.append(AgentRunSummary.model_validate(summary))

    final_boosts = {k: round(v, 4) for k, v in sorted(state.scoring.adaptive_skill_boosts.items())}
    return AgentRunResponse(
        episodes=request.episodes,
        summaries=summaries,
        final_adaptive_skill_boosts=final_boosts,
    )


@app.get("/agent/dashboard")
def agent_dashboard(top_results_limit: int = Query(default=5, ge=1, le=20)) -> dict:
    latest = agent_run_history[-1] if agent_run_history else None
    recent_runs = agent_run_history[-5:]
    final_boosts = {k: round(v, 4) for k, v in sorted(state.scoring.adaptive_skill_boosts.items())}

    if latest is None:
        return {
            "status": "idle",
            "message": "No agent run found yet. Run POST /agent/run first.",
            "memory_backend": state.memory.backend,
            "recent_runs": [],
            "final_adaptive_skill_boosts": final_boosts,
        }

    return {
        "status": "active",
        "memory_backend": state.memory.backend,
        "latest_run": {
            "run_id": latest["run_id"],
            "processed_candidates": latest["processed_candidates"],
            "shortlisted": latest["shortlisted"],
            "hired_count": latest["hired_count"],
            "average_final_score": latest["average_final_score"],
            "top_results": latest["top_results"][:top_results_limit],
        },
        "recent_runs": [
            {
                "run_id": item["run_id"],
                "hired_count": item["hired_count"],
                "average_final_score": item["average_final_score"],
            }
            for item in recent_runs
        ],
        "final_adaptive_skill_boosts": final_boosts,
    }
