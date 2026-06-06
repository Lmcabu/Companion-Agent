# API Specification

Base URL (local dev): `http://127.0.0.1:8000`

All JSON bodies use `Content-Type: application/json`.

## GET /health

**Response 200:**

```json
{
  "status": "ok"
}
```

---

## GET /messages?user_id={uuid}

**Response 200:**

```json
{
  "messages": [
    {
      "id": "uuid",
      "user_id": "uuid",
      "role": "user | assistant",
      "content": "string",
      "mode": "string or null",
      "created_at": "iso8601"
    }
  ]
}
```

- Ordered by `created_at` ascending.
- `mode` is set on assistant messages when available.

---

## POST /chat

**Request:**

```json
{
  "user_id": "string",
  "message": "string"
}
```

**Response 200:**

```json
{
  "reply": "string",
  "mode": "string",
  "message_id": "string"
}
```

- `mode`: one of `normal_mode`, `anxious_mode`, `job_search_mode`, `sleep_mode`, `coding_helper_mode`.
- `message_id`: UUID of the persisted **assistant** message.

**Errors:**

- `400` — empty `message`
- `422` — validation error
- `503` — LLM unavailable (optional)

---

## POST /mood

**Request:**

```json
{
  "user_id": "string",
  "mood_score": 1,
  "anxiety_source": "work | relationship | future | body | other",
  "desired_support": "comfort | analysis | sleep | action",
  "note": "string optional"
}
```

- `mood_score`: integer **1–5** (1 = lowest, 5 = highest).

**Response 200:** mood log object with `id`, `user_id`, fields above, `created_at`.

**Errors:** `422` for invalid `mood_score` or enum values.

---

## GET /mood/latest?user_id={uuid}

**Response 200:** latest mood log object, or `404` if none.

---

## POST /memory

**Request:**

```json
{
  "user_id": "string",
  "memory_key": "string",
  "memory_value": "string"
}
```

**Response 200:** memory object with `id`, `user_id`, `memory_key`, `memory_value`, `created_at`, `updated_at`.

Upsert semantics: same `(user_id, memory_key)` updates value.

---

## GET /memory?user_id={uuid}

**Response 200:**

```json
{
  "memories": [
    {
      "id": "uuid",
      "user_id": "uuid",
      "memory_key": "string",
      "memory_value": "string",
      "created_at": "iso8601",
      "updated_at": "iso8601"
    }
  ]
}
```

---

## POST /check-in/generate

**Request:**

```json
{
  "user_id": "string",
  "time_of_day": "morning | afternoon | night"
}
```

**Response 200:**

```json
{
  "message": "string"
}
```

**Constraints (behavioral, tested):**

- Uses `preferred_name` from memories (default 老婆).
- `message` length ≤ 200 characters.
- Must not contain banned phrases from [AGENT_BEHAVIOR_SPEC.md](./AGENT_BEHAVIOR_SPEC.md).

---

## Errors (common)

| Status | Meaning |
|--------|---------|
| 400 | Bad request (business rule) |
| 404 | Resource not found |
| 422 | Pydantic validation |
| 501 | Not implemented (skeleton only) |

## Versioning

MVP: no version prefix. Breaking changes require spec + test updates first.
