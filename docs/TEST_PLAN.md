# Test Plan

Order of execution: **spec → pytest (backend) → implementation → XCTest (iOS) → manual demo**.

## Backend unit tests (pytest + httpx)

Location: `backend/tests/`

| Module | Tests | Purpose |
|--------|-------|---------|
| `test_health.py` | `test_health_returns_ok` | API up |
| `test_mode_detector.py` | anxious, job, sleep, coding, normal | Rule-based mode detection |
| `test_chat.py` | empty reject, mock reply, mode in response, persistence | Chat contract |
| `test_memory.py` | create, list, chat loads memories | Memory API + injection |
| `test_mood.py` | create, invalid score, latest, chat context | Mood API + injection |
| `test_checkin.py` | morning/afternoon/night, 老婆, length | Proactive copy constraints |

### Running

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```

### Mocking

- **OpenAI:** always mocked in unit tests (`unittest.mock` or dependency override). No live API calls in CI/default pytest.
- **Supabase:** use in-memory fake or mock `supabase_service` until integration tests are added.

### Expected failure phase (current)

Skeleton returns `501` or stub logic → most tests **fail** except:

- Health OK
- Possibly empty-message validation and invalid mood score (Pydantic)

## LLM behavior tests (constraint-based)

Separate module or marked `@pytest.mark.llm` (optional, still mocked):

- Reply contains **老婆** when `preferred_name` memory is set.
- Reply length under limit.
- Reply does **not** contain banned substrings (`作为一个AI`, etc.).
- Do **not** assert exact full message text.

## Integration tests (later)

- Supabase test project + migrations applied.
- One end-to-end chat with mocked OpenAI only.

## iOS tests (later — XCTest)

| Area | Tests |
|------|-------|
| ChatViewModel | send message, loading state, error mapping |
| APIClient | encode/decode per API_SPEC |
| Mood | form validation (score 1–5, required pickers) |
| UI | send message flow (XCUITest) |

## Coverage goals (MVP)

- All API endpoints have at least one happy-path and one validation test.
- Mode detector: 100% branch coverage on keyword rules.
- No real network in default `pytest` run.

## CI (future)

- GitHub Action: `pytest` on push
- iOS: `xcodebuild test` on macOS runner when project is wired

## Traceability

Each test function name maps to [PRODUCT_SPEC.md](./PRODUCT_SPEC.md) feature IDs (F1–F6).
