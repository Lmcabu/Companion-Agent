# iOS UX Specification (MVP — planned)

> **Status:** Spec only for this phase. Implementation follows backend green tests. See `ios/README.md` for build path.

## App structure (SwiftUI + MVVM)

| Tab / area | Purpose |
|------------|---------|
| Chat | Primary companion conversation |
| Mood | Check-in form + recent entry summary |
| Settings | API URL, user id, about, notifications (later) |

## Chat screen

- Message list: user bubbles right, assistant left.
- Composer: text field + send; disable send while loading.
- Show subtle **mode** label on assistant messages (debug or subtle chip)—optional in MVP UI.
- Empty state: one line from agent (“老婆，我在呢。”) or load from API later.
- Error: toast or inline banner on network failure.

## Mood check-in screen

Fields aligned with `POST /mood`:

- Mood score: 1–5 segmented control or slider
- Anxiety source: picker (`work`, `relationship`, `future`, `body`, `other`)
- Desired support: picker (`comfort`, `analysis`, `sleep`, `action`)
- Note: optional text

Submit → `POST /mood`; show confirmation and latest from `GET /mood/latest`.

## Settings screen

- **API base URL** (default `http://127.0.0.1:8000` for Simulator)
- **User ID** (default `DEV_USER_ID` from docs / seed)
- Link to TestFlight / version (read-only)
- Notifications toggle (disabled until push implemented)

Physical device: user enters Mac LAN IP (documented in README).

## Visual tone

- Calm palette; soft corners; readable dynamic type.
- Not clinical; not gamified streak pressure.

## Accessibility

- VoiceOver labels on send, mood controls, and settings fields.
- Minimum tap targets 44pt.

## Navigation

- `TabView` with Chat, Mood, Settings.

## API client

- `APIClient` uses configurable base URL and encodes bodies per [API_SPEC.md](./API_SPEC.md).
- No service role key on device—only public backend URL.

## Out of scope (iOS MVP UI)

- On-device LLM
- iMessage-style extensions
- Widgets

## Test mapping (later XCTest)

See [TEST_PLAN.md](./TEST_PLAN.md) — ChatViewModel, APIClient, mood validation, UI send flow.
