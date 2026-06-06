# Product Specification — Companion Agent

## Vision

A **private** AI companion and reflection app for emotional check-ins, daily journaling, supportive conversation, and lightweight proactive check-ins. The product helps one person feel seen, steadied, and gently nudged toward small next steps—not diagnosed or treated.

**Positioning:** emotional companion and reflection tool.  
**Not:** therapy, clinical diagnosis, medical treatment, crisis hotline, or licensed mental health care.

## Principles

- Spec first → tests second → implementation third → demo last.
- MVP-first; no multi-tenant SaaS, payments, or social features in v1.
- Privacy by default: single-user / personal device use; data in user-controlled Supabase project.
- Agent tone is warm and human; see [AGENT_BEHAVIOR_SPEC.md](./AGENT_BEHAVIOR_SPEC.md).

## MVP Features

### F1 — Chat with companion agent

**Requirement:** User sends text; backend returns a companion reply grounded in personality, mode, memories, and latest mood.

**Acceptance criteria:**

- `POST /chat` accepts `user_id` and non-empty `message`.
- Response includes `reply`, `mode`, and `message_id` for the assistant turn.
- User and assistant messages are persisted.
- Empty or whitespace-only messages are rejected with 400.

**Test cases:**

| ID | Case | Expected |
|----|------|----------|
| F1-1 | Valid message | 200, non-empty `reply`, valid `mode` |
| F1-2 | Empty message | 400 |
| F1-3 | After chat | Two rows in `messages` (user + assistant) |
| F1-4 | With memories | Prompt/context includes stored memories |
| F1-5 | With latest mood | Prompt/context includes latest mood log |

---

### F2 — Agent mode detection

**Requirement:** Each chat turn is classified into one conversation mode before reply generation.

**Acceptance criteria:**

- Mode is one of: `normal_mode`, `anxious_mode`, `job_search_mode`, `sleep_mode`, `coding_helper_mode`.
- Rules match [AGENT_BEHAVIOR_SPEC.md](./AGENT_BEHAVIOR_SPEC.md).
- `POST /chat` response `mode` reflects detection for that message.

**Test cases:**

| ID | Case | Expected mode |
|----|------|----------------|
| F2-1 | “今天好焦虑” | `anxious_mode` |
| F2-2 | “明天面试” | `job_search_mode` |
| F2-3 | “晚安哄我睡” | `sleep_mode` |
| F2-4 | “FastAPI bug” | `coding_helper_mode` |
| F2-5 | “今天天气不错” | `normal_mode` |

---

### F3 — Memory retrieval and injection

**Requirement:** User-scoped key/value memories are stored and loaded into the agent context before each reply.

**Acceptance criteria:**

- `POST /memory` creates/updates a memory for `user_id` + `memory_key`.
- `GET /memory` returns all memories for `user_id`.
- Chat uses memories when building the prompt.

**Test cases:**

| ID | Case | Expected |
|----|------|----------|
| F3-1 | Create memory | 200, memory retrievable |
| F3-2 | List memories | Includes seeded and user-added keys |
| F3-3 | Chat after memory write | OpenAI/prompt builder receives memory map |

---

### F4 — Mood check-in

**Requirement:** User logs mood with score, anxiety source, desired support type, and optional note.

**Acceptance criteria:**

- `POST /mood` validates `mood_score` in 1–5 and enum fields.
- `GET /mood/latest` returns most recent log for `user_id`.
- Chat includes latest mood in context when present.

**Test cases:**

| ID | Case | Expected |
|----|------|----------|
| F4-1 | Valid mood log | 201/200, persisted |
| F4-2 | `mood_score` 0 or 6 | 422/400 |
| F4-3 | Latest mood | Correct ordering by `created_at` |
| F4-4 | Chat with mood | Context includes latest mood fields |

---

### F5 — Conversation persistence

**Requirement:** All chat turns are stored for history and future context windows.

**Acceptance criteria:**

- Each `POST /chat` writes user message and assistant message to `messages`.
- Messages link to `user_id` with role `user` | `assistant`.

**Test cases:**

| ID | Case | Expected |
|----|------|----------|
| F5-1 | Single chat | 2 new message rows |
| F5-2 | Multiple chats | Ordered history available for prompt builder |

---

### F6 — Proactive check-in generation

**Requirement:** Backend can generate a short proactive check-in message by time of day, using memories (e.g. preferred name) without requiring user input.

**Acceptance criteria:**

- `POST /check-in/generate` accepts `time_of_day`: `morning` | `afternoon` | `night`.
- Response `message` uses preferred name (老婆), stays under length limit, avoids banned phrases.
- Does not send push in MVP API—generation only; scheduling/push is later.

**Test cases:**

| ID | Case | Expected |
|----|------|----------|
| F6-1 | Morning | Generated message, time-appropriate tone |
| F6-2 | Afternoon | Same |
| F6-3 | Night | Sleep-friendly tone |
| F6-4 | Content | Contains 老婆; length ≤ limit; no banned patterns |

---

### F7 — iOS settings

**Requirement:** iOS app exposes settings for API base URL, user id, and feature toggles (notifications later).

**Acceptance criteria:**

- Settings screen persists values locally.
- App uses configured base URL for API client.
- Documented in [IOS_UX_SPEC.md](./IOS_UX_SPEC.md).

**Test cases (later — XCTest):**

| ID | Case | Expected |
|----|------|----------|
| F7-1 | Change API URL | Client uses new host |
| F7-2 | Persist user id | Sent on API requests |

---

### F8 — TestFlight-ready build path

**Requirement:** Documented path from Xcode archive → TestFlight without blocking MVP backend work.

**Acceptance criteria:**

- Bundle id, signing, scheme, and release checklist documented.
- Backend deployable separately (Supabase + API host).

**Test cases:**

| ID | Case | Expected |
|----|------|----------|
| F8-1 | Release checklist | All pre-flight items verifiable |
| F8-2 | Archive build | Succeeds on device configuration |

---

## Out of scope (MVP)

- Multi-user accounts and auth UI
- Payments and subscriptions
- Voice, video, wearables
- Clinical assessment or crisis routing
- Public social features

## Related documents

- [AGENT_BEHAVIOR_SPEC.md](./AGENT_BEHAVIOR_SPEC.md)
- [API_SPEC.md](./API_SPEC.md)
- [DATA_SPEC.md](./DATA_SPEC.md)
- [IOS_UX_SPEC.md](./IOS_UX_SPEC.md)
- [TEST_PLAN.md](./TEST_PLAN.md)
- [RELEASE_CHECKLIST.md](./RELEASE_CHECKLIST.md)
