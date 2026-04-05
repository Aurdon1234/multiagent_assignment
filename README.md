# Autonomous Hiring Agent (End-to-End MVP)

This project includes a true autonomous hiring agent that can execute full hiring cycles (screening, interviews, risk checks, learning, and memory writes) in one command.

Capabilities:

1. Access Internshala programmatically (API call, no scraping) via a mock Internshala API endpoint.
2. Score and rank 1000+ applicants automatically.
3. Run multi-round autonomous chat interviews.
4. Detect AI-generated and copied responses.
5. Learn from outcomes and improve scoring over episodes.
6. Connect to Open Brain memory (Supabase-compatible with in-memory fallback).

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Swagger docs:

- `http://127.0.0.1:8000/docs`

## Run the autonomous agent (single endpoint)

Use this endpoint to run the full agent loop end-to-end:

```http
POST /agent/run
Content-Type: application/json

{
  "required_skills": ["Python", "FastAPI", "SQL"],
  "preferred_skills": ["AWS", "Docker"],
  "candidate_limit": 1000,
  "shortlist_size": 20,
  "episodes": 3
}
```

What it does per episode:

- Pulls candidates through Internshala-style API call.
- Ranks applicants.
- Runs autonomous 3-round interviews for shortlisted candidates.
- Produces final score and risk signals.
- Simulates outcomes and updates adaptive skill boosts (learning loop).
- Persists run and interview artifacts in memory backend.

## View agent dashboard

After running the agent, view a compact dashboard summary:

```http
GET /agent/dashboard?top_results_limit=5
```

It returns:

- latest run metrics
- top candidates
- recent run trend
- learned adaptive skill boosts

## CLI-style local test (no server needed)

```bash
python run_agent.py
```

This calls `/agent/run` via FastAPI TestClient and prints the full result JSON.

## Useful endpoints for inspection

- `GET /health`
- `GET /candidates?limit=1000&offset=0`
- `POST /rank`
- `POST /interviews/autonomous/{candidate_id}`
- `POST /detect`
- `POST /learning/outcome`
- `POST /pipeline/run`
- `POST /memory/write`
- `GET /memory/read`

## Open Brain (Supabase MCP-compatible memory)

The app auto-selects memory backend:

- Uses Supabase when credentials are present.
- Falls back to in-memory store otherwise.

Environment variables:

- `OPEN_BRAIN_MODE=auto|supabase`
- `SUPABASE_URL=<your_supabase_url>`
- `SUPABASE_SERVICE_ROLE_KEY=<service_role_key>` or `SUPABASE_ANON_KEY=<anon_key>`

If using Supabase, create table:

- `agent_memory(namespace text, key text, value jsonb)`

Recommended unique constraint:

- `(namespace, key)`
