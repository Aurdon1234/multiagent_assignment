from __future__ import annotations

import json

from fastapi.testclient import TestClient

import main


if __name__ == "__main__":
    client = TestClient(main.app)

    payload = {
        "required_skills": ["Python", "FastAPI", "SQL"],
        "preferred_skills": ["AWS", "Docker"],
        "candidate_limit": 1000,
        "shortlist_size": 20,
        "episodes": 3,
    }

    response = client.post("/agent/run", json=payload)
    response.raise_for_status()

    data = response.json()
    print(json.dumps(data, indent=2))
