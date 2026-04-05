from __future__ import annotations

from collections import defaultdict

from .detection import ResponseDetector
from .schemas import Candidate, RankedCandidate


class ScoringEngine:
    def __init__(self) -> None:
        self.adaptive_skill_boosts: dict[str, float] = defaultdict(float)
        self.detector = ResponseDetector()

    def score_candidate(
        self,
        candidate: Candidate,
        required_skills: list[str],
        preferred_skills: list[str],
        corpus_texts: list[str],
    ) -> RankedCandidate:
        candidate_skill_set = {skill.lower() for skill in candidate.skills}
        req = [s.lower() for s in required_skills]
        pref = [s.lower() for s in preferred_skills]

        req_hit = sum(1 for s in req if s in candidate_skill_set)
        pref_hit = sum(1 for s in pref if s in candidate_skill_set)

        req_score = (req_hit / len(req)) if req else 0.6
        pref_score = (pref_hit / len(pref)) if pref else 0.5

        resume_low = candidate.resume_text.lower()
        resume_matches = sum(1 for s in req if s in resume_low)
        resume_score = (resume_matches / len(req)) if req else 0.5

        answer_text = " ".join(candidate.answers)
        answer_len = max(1, len(answer_text.split()))
        answer_score = min(1.0, answer_len / 90)

        ai_probability, copy_probability, _ = self.detector.detect(answer_text, corpus_texts)

        # Adaptive skill learning boost; higher if candidate has skills that performed well historically.
        boost = 0.0
        if candidate.skills:
            boost = sum(self.adaptive_skill_boosts.get(skill.lower(), 0.0) for skill in candidate.skills) / len(candidate.skills)

        weighted = 0.0
        weighted += 0.45 * req_score
        weighted += 0.15 * pref_score
        weighted += 0.15 * resume_score
        weighted += 0.20 * answer_score
        weighted += 0.10 * max(0.0, min(1.0, 0.5 + boost))
        weighted -= 0.08 * ai_probability
        weighted -= 0.07 * copy_probability

        final_score = max(0.0, min(100.0, weighted * 100))

        reasons = [
            f"required_skill_match={req_hit}/{len(req) if req else 0}",
            f"preferred_skill_match={pref_hit}/{len(pref) if pref else 0}",
            f"resume_relevance={resume_score:.2f}",
            f"answer_quality={answer_score:.2f}",
            f"adaptive_boost={boost:.3f}",
        ]

        return RankedCandidate(
            candidate=candidate,
            score=round(final_score, 2),
            ai_probability=round(ai_probability, 3),
            copy_probability=round(copy_probability, 3),
            reasons=reasons,
        )

    def rank_candidates(
        self,
        candidates: list[Candidate],
        required_skills: list[str],
        preferred_skills: list[str],
        top_k: int,
        min_score: float,
    ) -> list[RankedCandidate]:
        corpus = [" ".join(c.answers) for c in candidates]
        ranked = [
            self.score_candidate(c, required_skills=required_skills, preferred_skills=preferred_skills, corpus_texts=corpus)
            for c in candidates
        ]
        ranked = [item for item in ranked if item.score >= min_score]
        ranked.sort(key=lambda x: x.score, reverse=True)
        return ranked[:top_k]

    def apply_outcome(self, candidate: Candidate, hired: bool, performance_score: float) -> dict[str, float]:
        direction = 1.0 if hired else -1.0
        magnitude = (performance_score / 100.0) * 0.08
        delta = direction * magnitude

        for skill in candidate.skills:
            skill_key = skill.lower()
            updated = self.adaptive_skill_boosts.get(skill_key, 0.0) + delta
            self.adaptive_skill_boosts[skill_key] = max(-0.35, min(0.35, updated))

        return {k: round(v, 4) for k, v in sorted(self.adaptive_skill_boosts.items())}
