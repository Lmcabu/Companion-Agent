# Bellis — Claude Instructions

## Project Overview
Bellis — private emotional companion iOS app. SwiftUI frontend + FastAPI backend + Supabase Postgres + LangGraph agent.

## Architecture
- **Backend:** FastAPI at `backend/app/`, Python venv at `backend/.venv`
- **iOS:** SwiftUI at `ios/CompanionAgent.xcodeproj` (XcodeGen — run `xcodegen generate` after adding Swift files)
- **DB:** Supabase Postgres — schema at `supabase/schema.sql`
- **Agent:** LangGraph ReAct loop — `backend/app/services/agent_service.py`
- **Deployment:** Railway — `railway.toml` + `backend/Dockerfile`

## Common Commands

### Backend
```bash
cd backend && source .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000
cd backend && source .venv/bin/activate && pytest
curl http://localhost:8000/health
```

### iOS
```bash
cd ios && xcodegen generate          # after adding new Swift files
```

## Required Environment Variables (`backend/.env`)
```
OPENAI_API_KEY=sk-...
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_ROLE_KEY=sb_secret_...
JWT_SECRET=<random 64-char string>
APPLE_BUNDLE_ID=com.companionagent.app
DEV_USER_ID=00000000-0000-4000-8000-000000000001
TAVILY_API_KEY=tvly-...        # optional — enables agent web search
AGENT_MODEL=gpt-4o-mini        # optional — default model
LANGSMITH_TRACING=true         # optional — LangGraph traces in LangSmith
LANGSMITH_API_KEY=lsv2_pt_...  # from https://smith.langchain.com
LANGSMITH_PROJECT=bellis-companion
```

## Key Files
| File | Purpose |
|---|---|
| `backend/.env` | Secrets — **never commit** |
| `backend/app/config.py` | Settings via `lru_cache` — restart server after `.env` changes |
| `backend/app/main.py` | FastAPI entry point, all routers |
| `backend/app/services/agent_service.py` | LangGraph agent — tools + graph + `run_agent()` |
| `backend/app/services/tracing.py` | LangSmith env bootstrap + run tags/metadata |
| `backend/app/services/apple_auth.py` | Verifies Apple identity tokens (RS256 + Apple JWKs) |
| `backend/app/services/supabase_service.py` | All DB logic — `SupabasePersistence` (real) + `InMemorySupabaseService` (fallback) |
| `backend/app/services/prompt_builder.py` | System prompt — language, mood, memories, feedback signals |
| `backend/app/services/proactive_service.py` | APScheduler check-ins, silence detection |
| `supabase/schema.sql` | Full DB schema — run in Supabase SQL Editor |
| `supabase/rls_policies.sql` | RLS policies — enable before multi-user production |
| `supabase/seed_memories.sql` | Dev seed data — **do not run on production** |
| `ios/project.yml` | XcodeGen config — capabilities/entitlements here |
| `ios/CompanionAgent/Core/Auth/KeychainSession.swift` | Session JWT + user_id after Apple sign-in |
| `ios/CompanionAgent/Core/Networking/APIClient.swift` | HTTP client — adds Bearer token to all requests |
| `ios/CompanionAgent/Core/Networking/APIConfig.swift` | `userID` priority: debug override → KeychainSession → device UUID |
| `ios/CompanionAgent/Core/Brand.swift` | All brand strings — `Brand.name`, `Brand.Module.*` |
| `ios/CompanionAgent/Core/Theme/AppTheme.swift` | Theme system — always use `theme.xxx`, never hardcode colors |

## Backend Routes
| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/apple` | Sign in with Apple → 30-day session JWT |
| POST | `/chat` | Main LangGraph agent chat |
| POST | `/chat/regenerate` | Re-run agent on last user message |
| GET | `/messages` | Load message history |
| POST | `/feedback` | Thumbs up/down or correction (RL signal) |
| GET | `/feedback/export` | JSONL export for fine-tuning |
| * | `/memory/*` | Memory CRUD |
| * | `/mood/*` | Mood log CRUD |
| * | `/reflection/*` | Reflection sessions + hypotheses |
| * | `/planwise/*` | Life directions + experiments |
| GET | `/check-in/pending` | Undelivered proactive messages |
| GET | `/health` | `{ store: "supabase" \| "memory" }` |

## Database Tables
| Table | Key columns |
|---|---|
| `users` | id, display_name, timezone, apple_sub |
| `messages` | id, user_id, role, content, mode |
| `memories` | id, user_id, memory_key, memory_value |
| `mood_logs` | id, user_id, mood_score, anxiety_source, desired_support, note |
| `scheduled_messages` | id, user_id, scheduled_for, trigger_type, bubbles (jsonb), status |
| `reflection_sessions` | id, user_id, journey_type, messages (jsonb), status |
| `reflection_hypotheses` | id, session_id, user_id, statement, evidence, confidence |
| `planwise_directions` | id, user_id, direction, user_defined_meaning |
| `planwise_experiments` | id, direction_id, user_id, description, status |
| `message_feedback` | id, user_id, message_id, rating (+1/-1), correction, trigger |

## iOS Features
| Feature | Tab / Sheet | Entry point |
|---|---|---|
| Auth | Gate (before everything) | `SignInView` — Sign in with Apple |
| Onboarding | Gate (after auth) | `LanguagePickerView` — language pick |
| Chat | Tab 1 "Companion" | `ChatView` → `ChatViewModel` |
| Journal | Tab 2 "Journal" | `MoodJournalView` |
| Reflect | Tab 3 "Reflect" | `ReflectionView` → `ReflectionSessionViewModel` |
| Plan | Tab 4 "Plan" | `PlanwiseView` → `PlanwiseViewModel` |
| Mood entry | Sheet | `MoodView` |
| Profile | Sheet | `ProfileView` |
| Settings | Sheet | `SettingsView` |

## Chat / Agent pipeline (iOS)
```
ChatViewModel.sendMessage()
  → APIChatRepository.send(text)
      POST /chat { user_id, message, language }
      ← { bubbles, bubble_ids, mode, message_id, memory_proposals }
  → animates bubbles with typing delay
  → RL: 👍/👎 per bubble, ↺ regenerate last, long-press → CorrectionSheet
```

## Agent Design (LangGraph ReAct)
```
START → agent (LLM decides: reply or call tool)
             ↓ tool_calls
           tools (execute)
             ↓ result
           agent  →  … repeat …  →  final reply
```

### Agent tools (`agent_service.py` — all close over `store` + `user_id`)
| Tool | When used |
|---|---|
| `search_memories(query)` | Look up what the user has shared before |
| `update_memory(key, value)` | Save a new persistent fact (dot-notation keys) |
| `log_mood(score, note)` | Record mood without user going to Mood tab |
| `schedule_reminder(message, delay_minutes)` | Follow-up that actually fires |
| `search_web(query)` | Live web lookup (needs TAVILY_API_KEY) |
| `list_planwise_directions()` | Read user's life directions |
| `create_planwise_direction(direction, meaning)` | Add a new direction |
| `start_reflection(journey_type)` | Begin a reflection session |
| `get_mood_history(days)` | Read recent mood trend |

Output: always `["bubble1", "bubble2"]` JSON array (1–3 strings). `_parse_bubbles()` extracts it.

## Auth Flow
```
Sign in with Apple → identity_token (RS256)
  → POST /auth/apple
  → verify with Apple JWKs → extract apple_sub
  → find/create user row
  → issue HS256 session JWT (30 days) { sub: user_id }
  → KeychainSession.save(token, userID)
  → APIClient adds: Authorization: Bearer <token>
```

## RL Feedback
- 👍/👎 per bubble → `POST /feedback` → `message_feedback` table
- ↺ on last bubble → `POST /chat/regenerate`  
- Long-press → `CorrectionSheet` → feedback with `correction` text
- Recent feedback injected into every agent system prompt as style signals
- `GET /feedback/export` → JSONL for OpenAI fine-tuning prep

## Proactive Messaging
- APScheduler runs hourly — windows: morning/afternoon/night/silence/mood_followup/random_caring/agent_reminder
- iOS polls `/check-in/pending` on foreground → delivers with typing animation
- Pause: `@AppStorage("proactive_pause_until")` — client-side gate with calculated expiry

## iOS Conventions
- **Theme:** always `theme.xxx` from `AppTheme` — never hardcode colors
- **ViewModels:** `@Observable` (not `ObservableObject`)
- **New files:** run `xcodegen generate` after adding any `.swift` file
- **Sheets:** drag indicator + dismiss button, `.presentationDragIndicator(.visible)`
- **Dev user ID:** `00000000-0000-4000-8000-000000000001`

## Backend Conventions
- **Store:** `get_supabase_service()` probes on startup, falls back to in-memory
- **Health:** `"store": "supabase"` = real DB; `"store": "memory"` = fallback
- **lru_cache:** restart server after any `.env` / `config.py` change
- **Language:** `preferred_language` in chat request overrides message-content detection

## Rules
- **Never commit `backend/.env`**
- **Never hardcode colors** in iOS
- **Always `xcodegen generate`** after adding Swift files
- **Always `pytest`** before pushing backend changes
- **Restart server** after config changes

## LangSmith (agent monitoring)
Optional. Off unless `LANGSMITH_TRACING=true` + `LANGSMITH_API_KEY` are set.
Traces cover `/chat`, `/chat/stream`, `/chat/regenerate` (LLM + tool calls).
Filter in LangSmith by tags `mode`, `safety:*`, or run names `chat` / `chat_stream` / `chat_regenerate`.
Privacy: prompts and chat content are sent to LangSmith when enabled — use a private project.

## Deployment
- Backend: Railway — `railway.toml`, env vars set in Railway dashboard
- iOS: TestFlight — see `docs/RELEASE_CHECKLIST.md`
- Required Railway secrets: `OPENAI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `JWT_SECRET`
- Optional Railway: `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`
