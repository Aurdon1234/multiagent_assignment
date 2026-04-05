from __future__ import annotations

import os
from typing import Any

import httpx
from fastapi import FastAPI

from .schemas import Candidate


class InternshalaClient:
    def __init__(
        self,
        base_url: str,
        api_key: str = "",
        timeout_seconds: int = 20,
        app: FastAPI | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.app = app

    async def get_candidates(self, limit: int = 1200, offset: int = 0) -> list[Candidate]:
        headers: dict[str, str] = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        params = {"limit": limit, "offset": offset}

        client_kwargs: dict[str, Any] = {"timeout": self.timeout_seconds}
        if self.app is not None:
            client_kwargs["transport"] = httpx.ASGITransport(app=self.app)
            client_kwargs["base_url"] = "http://internal-internshala"
            path = "/mock-internshala/candidates"
        else:
            client_kwargs["base_url"] = self.base_url
            path = "/mock-internshala/candidates"

        async with httpx.AsyncClient(**client_kwargs) as client:
            response = await client.get(path, params=params, headers=headers)
            response.raise_for_status()
            payload = response.json()

        if not isinstance(payload, list):
            raise ValueError("Internshala API response must be a list of candidate objects")

        return [Candidate.model_validate(item) for item in payload]


def get_internshala_client_from_env(app: FastAPI | None = None) -> InternshalaClient:
    return InternshalaClient(
        base_url=os.getenv("INTERNSHALA_BASE_URL", "http://127.0.0.1:8000"),
        api_key=os.getenv("INTERNSHALA_API_KEY", ""),
        timeout_seconds=int(os.getenv("INTERNSHALA_TIMEOUT_SECONDS", "20")),
        app=app,
    )
