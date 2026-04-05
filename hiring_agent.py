from __future__ import annotations

import time

from .schemas import Candidate, HiringRunRequest
from .state import AgentState


class HiringAgent:
    def __init__(self, state: AgentState) -> None:
        self.state = state

    def _derive_outcome(self, final_score: float) -> tuple[bool, float]:
        # Heuristic proxy for post-hiring outcome in mock mode.
        hired = final_score >= 62.0
        performance = max(0.0, min(100.0, (final_score * 0.92) + 6.0))
        return hired, round(performance, 2)

    def run_cycle(self, candidates: list[Candidate], request: HiringRunRequest) -> dict:
        ranked = self.state.scoring.rank_candidates(
            candidates=candidates,
            required_skills=request.required_skills,
            preferred_skills=request.preferred_skills,
            top_k=max(request.shortlist_size, 1),
            min_score=0,
        )

        finalists: list[dict] = []
        outcomes: list[dict] = []

        for item in ranked[: request.shortlist_size]:
            session = self.state.interview.autonomous_run(
                item.candidate,
                role="Software Engineering Intern",
                total_rounds=3,
            )
            interview_score = self.state.interview.final_score(session)
            final_score = round((0.65 * item.score) + (0.35 * interview_score), 2)
            hired, performance = self._derive_outcome(final_score)

            updates = self.state.scoring.apply_outcome(item.candidate, hired=hired, performance_score=performance)

            finalist = {
                "candidate_id": item.candidate.id,
                "name": item.candidate.name,
                "ranking_score": item.score,
                "interview_score": interview_score,
                "final_score": final_score,
                "hired": hired,
                "predicted_performance": performance,
                "risk": {
                    "ai_probability": item.ai_probability,
                    "copy_probability": item.copy_probability,
                },
            }
            finalists.append(finalist)

            outcomes.append(
                {
                    "candidate_id": item.candidate.id,
                    "hired": hired,
                    "performance_score": performance,
                }
            )

            self.state.memory.write("interviews", session.session_id, session.model_dump())
            self.state.memory.write(
                "learning",
                f"outcome-{item.candidate.id}-{int(time.time())}",
                {
                    "candidate_id": item.candidate.id,
                    "hired": hired,
                    "performance_score": performance,
                    "adaptive_skill_boosts": updates,
                },
            )

        finalists.sort(key=lambda x: x["final_score"], reverse=True)

        hired_count = sum(1 for item in finalists if item["hired"])
        avg_final = round(sum(item["final_score"] for item in finalists) / len(finalists), 2) if finalists else 0.0

        run_key = f"agent-run-{int(time.time())}"
        run_payload = {
            "required_skills": request.required_skills,
            "preferred_skills": request.preferred_skills,
            "candidate_limit": request.candidate_limit,
            "shortlist_size": request.shortlist_size,
            "memory_backend": self.state.memory.backend,
            "metrics": {
                "processed_candidates": len(candidates),
                "shortlisted": len(finalists),
                "hired_count": hired_count,
                "average_final_score": avg_final,
            },
            "top_results": finalists[:10],
            "outcomes": outcomes,
        }
        self.state.memory.write("agent_runs", run_key, run_payload)

        return {
            "run_id": run_key,
            "processed_candidates": len(candidates),
            "shortlisted": len(finalists),
            "hired_count": hired_count,
            "average_final_score": avg_final,
            "top_results": finalists[:10],
            "memory_backend": self.state.memory.backend,
            "memory_key": run_key,
        }
