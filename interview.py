from __future__ import annotations

import uuid

from .schemas import Candidate, InterviewSession, InterviewTurn


class InterviewEngine:
    def __init__(self) -> None:
        self.sessions: dict[str, InterviewSession] = {}

    def _question_for_round(self, role: str, round_number: int) -> str:
        prompts = {
            1: f"Round 1 ({role}): Walk me through one project where you solved a difficult problem.",
            2: f"Round 2 ({role}): Explain a technical decision you made and tradeoffs considered.",
            3: f"Round 3 ({role}): Describe how you would handle a production issue under tight deadlines.",
        }
        return prompts.get(round_number, f"Round {round_number} ({role}): Share a relevant example from your experience.")

    def _score_answer(self, answer: str) -> tuple[float, str]:
        words = answer.split()
        word_count = len(words)
        has_numbers = any(ch.isdigit() for ch in answer)
        has_action = any(token.lower() in {"built", "designed", "implemented", "reduced", "improved"} for token in words)

        score = 45.0
        score += min(30.0, word_count * 0.35)
        score += 12.0 if has_numbers else 0.0
        score += 13.0 if has_action else 0.0
        score = max(0.0, min(100.0, score))

        if score >= 80:
            feedback = "Strong, specific response with clear impact."
        elif score >= 60:
            feedback = "Solid answer; add more concrete metrics and tradeoffs."
        else:
            feedback = "Response needs more detail and ownership of outcomes."

        return round(score, 2), feedback

    def start(self, candidate: Candidate, role: str, total_rounds: int) -> InterviewSession:
        session_id = str(uuid.uuid4())
        session = InterviewSession(
            session_id=session_id,
            candidate_id=candidate.id,
            role=role,
            current_round=1,
            total_rounds=max(1, total_rounds),
            status="in_progress",
            next_question=self._question_for_round(role, 1),
            transcript=[],
        )
        self.sessions[session_id] = session
        return session

    def answer(self, session_id: str, answer: str) -> InterviewSession:
        if session_id not in self.sessions:
            raise ValueError("Interview session not found")

        session = self.sessions[session_id]
        if session.status != "in_progress" or session.next_question is None:
            raise ValueError("Interview session is not active")

        score, feedback = self._score_answer(answer)
        turn = InterviewTurn(
            round_number=session.current_round,
            question=session.next_question,
            answer=answer,
            score=score,
            feedback=feedback,
        )
        session.transcript.append(turn)

        if session.current_round >= session.total_rounds:
            session.status = "completed"
            session.next_question = None
        else:
            session.current_round += 1
            session.next_question = self._question_for_round(session.role, session.current_round)

        self.sessions[session_id] = session
        return session

    def autonomous_run(self, candidate: Candidate, role: str, total_rounds: int) -> InterviewSession:
        session = self.start(candidate, role=role, total_rounds=total_rounds)
        for idx in range(total_rounds):
            answer = candidate.answers[idx % len(candidate.answers)]
            session = self.answer(session.session_id, answer)
            if session.status == "completed":
                break
        return session

    @staticmethod
    def final_score(session: InterviewSession) -> float:
        if not session.transcript:
            return 0.0
        avg = sum(turn.score for turn in session.transcript) / len(session.transcript)
        return round(avg, 2)
