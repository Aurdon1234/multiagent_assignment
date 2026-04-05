from __future__ import annotations

import os
from dataclasses import dataclass, field

import httpx


class MemoryStore:
    def write(self, namespace: str, key: str, value: dict) -> None:
        raise NotImplementedError

    def read(self, namespace: str, key: str) -> dict | None:
        raise NotImplementedError


@dataclass
class InMemoryStore(MemoryStore):
    _data: dict[str, dict[str, dict]] = field(default_factory=dict)

    def write(self, namespace: str, key: str, value: dict) -> None:
        self._data.setdefault(namespace, {})[key] = value

    def read(self, namespace: str, key: str) -> dict | None:
        return self._data.get(namespace, {}).get(key)


class SupabaseStore(MemoryStore):
    def __init__(self, url: str, key: str, table: str = "agent_memory") -> None:
        self.url = url.rstrip("/")
        self.key = key
        self.table = table

    def write(self, namespace: str, key: str, value: dict) -> None:
        endpoint = f"{self.url}/rest/v1/{self.table}"
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates",
        }
        payload = [{"namespace": namespace, "key": key, "value": value}]
        response = httpx.post(endpoint, headers=headers, json=payload, timeout=15)
        response.raise_for_status()

    def read(self, namespace: str, key: str) -> dict | None:
        endpoint = f"{self.url}/rest/v1/{self.table}"
        headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
        }
        params = {
            "namespace": f"eq.{namespace}",
            "key": f"eq.{key}",
            "select": "value",
            "limit": "1",
        }
        response = httpx.get(endpoint, headers=headers, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        if not data:
            return None
        return data[0].get("value")


class OpenBrainMemory:
    def __init__(self) -> None:
        mode = os.getenv("OPEN_BRAIN_MODE", "auto").lower()
        supabase_url = os.getenv("SUPABASE_URL", "")
        supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "") or os.getenv("SUPABASE_ANON_KEY", "")

        if mode == "supabase" and supabase_url and supabase_key:
            self.store: MemoryStore = SupabaseStore(supabase_url, supabase_key)
            self.backend = "supabase"
        elif mode == "auto" and supabase_url and supabase_key:
            self.store = SupabaseStore(supabase_url, supabase_key)
            self.backend = "supabase"
        else:
            self.store = InMemoryStore()
            self.backend = "in_memory"

    def write(self, namespace: str, key: str, value: dict) -> None:
        self.store.write(namespace, key, value)

    def read(self, namespace: str, key: str) -> dict | None:
        return self.store.read(namespace, key)
