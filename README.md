# Bellis

*Somewhere you can be fully known.*

Private emotional companion iOS app with a FastAPI backend.

Product spec: [docs/MASTER_SPEC.md](docs/MASTER_SPEC.md)  
API contract: [docs/API.md](docs/API.md)

## iOS screenshots

| Companion | Journal | Reflect | Plan |
| :---: | :---: | :---: | :---: |
| <img src="docs/screenshots/chat.png" width="180" alt="Bellis companion chat with sample messages"> | <img src="docs/screenshots/journal.png" width="180" alt="Journal with sample mood entries"> | <img src="docs/screenshots/reflect.png" width="180" alt="Reflect with guided reflection topics"> | <img src="docs/screenshots/plan.png" width="180" alt="Plan with sample goals"> |

### Chat themes

| 雾粉 · Blush | 鼠尾草绿 · Sage | 深夜墨 · Ink |
| :---: | :---: | :---: |
| <img src="docs/screenshots/chat-blush.gif" width="200" alt="Bellis chat with falling pink petals"> | <img src="docs/screenshots/chat-sage.gif" width="200" alt="Bellis chat with falling sage-green petals"> | <img src="docs/screenshots/chat-ink.gif" width="200" alt="Bellis chat with falling violet petals"> |

## Repository layout

```text
Companion-Agent/
├── docs/          # Product & API specs
├── ios/           # SwiftUI app
└── backend/       # FastAPI + OpenAI
```

## Quick start (Phase 2)

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set OPENAI_API_KEY in .env
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. iOS app

```bash
cd ios
xcodegen   # after changing project.yml
open CompanionAgent.xcodeproj
```

Run on simulator. In **设置**, leave **使用本地模拟** off to use the API.

Requires Xcode 15+ and [XcodeGen](https://github.com/yonaskolb/XcodeGen) (`brew install xcodegen`).

## Development phases

| Phase | Status |
|-------|--------|
| 1 — SwiftUI static UI | Done |
| 2 — FastAPI `/chat`, iOS API client | Done |
| 3 — Supabase memory + mood APIs | Done |
| 4 — Scheduler + APNs | Planned |
| 5 — TestFlight polish | Planned |

## iOS ↔ backend

- `ChatRepository` protocol; swap `MockChatRepository` ↔ `APIChatRepository` via Settings toggle.
- API keys stay on the backend only.

See [backend/README.md](backend/README.md).
