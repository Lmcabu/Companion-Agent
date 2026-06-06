# Companion Agent — iOS

SwiftUI + MVVM client wired to [docs/API_SPEC.md](../docs/API_SPEC.md).

## Prerequisites

- Xcode 15+ (iOS 17+)
- Backend running (see below)

## Backend

From repo root:

```bash
bash scripts/start_backend.sh
```

Or:

```bash
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Apply Supabase (optional): `schema.sql` → `seed_memories.sql` in SQL Editor.

## Open project

```bash
cd ios
xcodegen generate
open CompanionAgent.xcodeproj
```

## Settings (in app)

| Field | Simulator | Physical iPhone |
|-------|-----------|-----------------|
| API URL | `http://127.0.0.1:8000` | `http://<mac-lan-ip>:8000` |
| User ID | `00000000-0000-4000-8000-000000000001` | same |

Turn off **本地模拟** toggles to use the real API.

## Tabs

- **聊天** — `GET /messages`, `POST /chat` (shows mode on assistant bubbles)
- **心情** — `POST /mood`, `GET /mood/latest`
- **设置** — API URL, user ID, mock toggles

## TestFlight

See [docs/RELEASE_CHECKLIST.md](../docs/RELEASE_CHECKLIST.md).
