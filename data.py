from __future__ import annotations

import random

from .schemas import Candidate

FIRST_NAMES = [
    "Aarav", "Nisha", "Rohan", "Ishita", "Karan", "Priya", "Arjun", "Meera", "Kabir", "Ananya",
    "Dev", "Sanya", "Rahul", "Aditi", "Vihaan", "Myra", "Aditya", "Sneha", "Tanvi", "Yash",
]
LAST_NAMES = [
    "Mehta", "Verma", "Iyer", "Sharma", "Rao", "Gupta", "Patel", "Reddy", "Nair", "Singh",
]
SKILL_POOL = [
    "Python", "FastAPI", "SQL", "PostgreSQL", "NLP", "Machine Learning", "React", "TypeScript",
    "AWS", "Docker", "Git", "Data Analysis", "Problem Solving", "Communication", "Node.js", "Pandas",
]

ACTION_LINES = [
    "Built an internal dashboard and reduced manual effort by 40%.",
    "Optimized API latency by introducing caching and query tuning.",
    "Led a mini-team during hackathon prototype delivery.",
    "Automated reporting workflows with Python and SQL.",
    "Implemented structured logging and issue triage process.",
]

GENERIC_AI_STYLE = (
    "I am passionate about leveraging innovative solutions and synergistic collaboration "
    "to drive impactful outcomes while maintaining excellence."
)


def _make_candidate(idx: int, rng: random.Random) -> Candidate:
    name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
    skills = sorted(rng.sample(SKILL_POOL, k=rng.randint(4, 7)))
    resume_text = (
        f"Candidate has project experience in {', '.join(skills[:4])}. "
        f"Internship work focused on scalable systems and measurable outcomes."
    )

    answers = [
        rng.choice(ACTION_LINES),
        rng.choice(ACTION_LINES),
        f"I used {skills[0]} and {skills[1]} to solve a production-like challenge.",
    ]

    if idx % 37 == 0:
        answers.append(GENERIC_AI_STYLE)
    if idx % 53 == 0:
        answers.append("I built the same project exactly as my teammate and submitted identical results.")

    return Candidate(
        id=f"cand-{idx:04d}",
        name=name,
        resume_text=resume_text,
        answers=answers,
        skills=skills,
    )


def generate_mock_candidates(count: int = 1200, seed: int = 42) -> list[Candidate]:
    rng = random.Random(seed)
    return [_make_candidate(idx + 1, rng) for idx in range(count)]


MOCK_CANDIDATES: list[Candidate] = generate_mock_candidates()
