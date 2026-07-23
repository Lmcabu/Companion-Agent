# Bellis — Backend

Spec-driven FastAPI API aligned with `docs/API_SPEC.md`. **24 unit tests** pass with mocked OpenAI.

## Docs

- [docs/API_SPEC.md](../docs/API_SPEC.md)
- [docs/TEST_PLAN.md](../docs/TEST_PLAN.md)

## Setup

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Supabase (optional for local dev)

**You do not need Supabase to run pytest or quick local API calls** — without env vars the API uses in-memory storage with seeded memories.

When you want **real persistence**:

1. Create a project at [supabase.com](https://supabase.com).
2. In **SQL Editor**, run in order:
   - `../supabase/schema.sql`
   - `../supabase/migrations/001_users_profile.sql` (if upgrading an older DB)
   - `../supabase/seed_memories.sql` (recommended full dev memories)
   - or `../supabase/seed.sql` only (minimal legacy keys)
3. Copy **Project URL** and **service_role** key (Settings → API). Never put the service key in the iOS app.
4. Create `backend/.env` from `.env.example` and set:
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `DEV_USER_ID=00000000-0000-4000-8000-000000000001` (matches seed)
5. Restart uvicorn — `get_supabase_service()` will use Postgres automatically.

Before production: enable RLS (see comments in `schema.sql`).

## Run API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

E2E smoke (from repo root):

```bash
bash scripts/e2e_smoke.sh
```

If `SUPABASE_*` is set but tables are missing, the API **falls back to in-memory** automatically.

## Tests

```bash
pytest -v
```

All **22 unit tests** pass with mocked OpenAI (no API key needed). Integration smoke test is excluded by default:

```bash
OPENAI_API_KEY=sk-... pytest -m integration -v
SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... pytest -m integration -v
```

Requires `supabase/schema.sql` and `supabase/seed.sql` applied first.

Set `OPENAI_API_KEY` in `.env` for real replies when running uvicorn.

### LangSmith (optional)

To trace LangGraph agent runs (LLM + tools) in [LangSmith](https://smith.langchain.com):

1. Create an API key in LangSmith → Settings → API Keys.
2. Add to `.env`:

```bash
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_pt_...
LANGSMITH_PROJECT=bellis-companion
```

3. Restart uvicorn. Send a chat. Open the project in LangSmith — runs appear as `chat` / `chat_stream` / `chat_regenerate`.
4. Filter by tags like `anxious_mode` or `safety:normal`.

Traces include prompts and message content — keep the project private.

## Layout

```
app/
  main.py
  routes/     chat, mood, memory, checkin
  services/   mode_detector, prompt_builder, openai_service, supabase_service
  models/     schemas.py
  prompts/
tests/
```
