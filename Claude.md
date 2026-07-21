# Bellis — Claude Instructions

## Project Overview
Bellis — private emotional companion iOS app. SwiftUI frontend + FastAPI backend + Supabase Postgres + OpenAI API.

## Architecture
- **Backend:** FastAPI at `backend/app/`, Python venv at `backend/.venv`
- **iOS:** SwiftUI at `ios/CompanionAgent.xcodeproj`
- **DB:** Supabase Postgres — schema at `supabase/schema.sql`
- **Docs:** `docs/`, deployment config in `fly.toml`

## Common Commands

### Backend
```bash
# Start backend (kills port 8000, activates venv, starts uvicorn)
./scripts/start_backend.sh

# Run tests
cd backend && source .venv/bin/activate && pytest

# Run a single test file
cd backend && source .venv/bin/activate && pytest tests/test_chat.py -v

# Health check
curl http://localhost:8000/health
```

### iOS
- Open `ios/CompanionAgent.xcodeproj` in Xcode
- Simulator: set API base URL to `http://127.0.0.1:8000` in Settings tab
- Real device: set API base URL to Mac LAN IP, e.g. `http://192.168.1.x:8000`
- Dev user ID: `00000000-0000-4000-8000-000000000001`

### Git
- Main branch: `main`
- Always merge feature branches into `main`, resolve conflicts, then push

## Key Files
| File | Purpose |
|---|---|
| `backend/.env` | Secrets — never commit |
| `backend/app/config.py` | Settings via `lru_cache` — restart server after `.env` changes |
| `backend/app/main.py` | FastAPI app, all routes |
| `backend/app/services/supabase_service.py` | All DB logic (real + in-memory fallback) |
| `backend/app/services/prompt_builder.py` | System prompt construction |
| `backend/app/services/proactive_service.py` | Scheduled check-ins, silence detection |
| `supabase/schema.sql` | Full DB schema — run in Supabase SQL Editor |
| `supabase/seed_memories.sql` | Dev seed data (47 memories) |
| `scripts/start_backend.sh` | One-command backend start |

## Database Schema (key columns)
- `messages`: id, user_id, role, content, mode, created_at
- `memories`: id, user_id, memory_key, memory_value, created_at, updated_at
- `mood_logs`: id, user_id, mood_score, anxiety_source, desired_support, note, created_at
- `scheduled_messages`: id, user_id, scheduled_for, trigger_type, content, context, status, created_at

## iOS Architecture
- **Theme system:** `AppTheme.swift` — always use `theme.xxx` colors, never hardcode colors
- **No tab bar:** single full-screen `ChatView` with floating menu for navigation
- **Sheets:** Mood, Profile, Settings all presented as sheets with drag indicator + dismiss button
- **ViewModels:** use `@Observable` (not `ObservableObject`)
- **API client:** `APIClient` in `Features/Chat/Repositories/`

## Backend Conventions
- **Store selection:** `get_supabase_service()` probes Supabase on startup; falls back to in-memory if unreachable
- **Health check:** `"store": "supabase"` = real DB connected; `"store": "memory"` = fallback
- **Multi-bubble responses:** AI returns JSON array of 1–3 short strings; each bubble saved as a separate message row
- **Supabase key format:** `sb_secret_...` = service role key (not a JWT)

## Rules
- **Never commit `backend/.env`** — it contains real API keys
- **Never hardcode colors** in iOS — use the theme system (`AppTheme` / `ThemeOption`)
- **Always run `pytest` before pushing** backend changes
- **Restart the server** after any `.env` or `config.py` changes (lru_cache won't pick them up otherwise)
- **Dev user ID** for local testing: `00000000-0000-4000-8000-000000000001`

## Deployment
- Backend hosted on Fly.io — see `fly.toml` and `docs/RELEASE_CHECKLIST.md`
- Env vars set on server only (not in repo)
- iOS release via TestFlight — see `docs/RELEASE_CHECKLIST.md`
