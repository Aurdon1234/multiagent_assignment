from __future__ import annotations

from dataclasses import dataclass

from .interview import InterviewEngine
from .memory import OpenBrainMemory
from .scoring import ScoringEngine


@dataclass
class AgentState:
    scoring: ScoringEngine
    interview: InterviewEngine
    memory: OpenBrainMemory
