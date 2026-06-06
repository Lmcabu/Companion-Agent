# Data Specification (Supabase Postgres)

## Overview

PostgreSQL on Supabase stores users, messages, memories, mood logs, device tokens (future push), and scheduled proactive messages. MVP backend uses **service role key**; **RLS must be enabled before production** with policies tied to authenticated user id.

## Tables

### users

| Field | Type | Why |
|-------|------|-----|
| `id` | UUID PK | Stable identity for all child rows |
| `display_name` | text nullable | Companion-facing name (e.g. 老婆) |
| `timezone` | text nullable | Proactive check-in scheduling (e.g. America/New_York) |
| `created_at` | timestamptz | Audit / ordering |

One row per app user (MVP: single dev user). Full memory keys: `supabase/seed_memories.sql`.

---

### messages

| Field | Type | Why |
|-------|------|-----|
| `id` | UUID PK | Referenced as `message_id` in chat API |
| `user_id` | UUID FK → users | Scopes conversation |
| `role` | text (`user` \| `assistant`) | Chat history and prompt assembly |
| `content` | text | Message body |
| `mode` | text nullable | Assistant-only: detected mode for that turn |
| `created_at` | timestamptz | History ordering |

Indexes: `(user_id, created_at)`.

---

### memories

| Field | Type | Why |
|-------|------|-----|
| `id` | UUID PK | Row identity |
| `user_id` | UUID FK | Per-user preferences and facts |
| `memory_key` | text | Stable key (`preferred_name`, `tone`, …) |
| `memory_value` | text | Value injected into prompts |
| `created_at` | timestamptz | Audit |
| `updated_at` | timestamptz | Upsert tracking |

Unique: `(user_id, memory_key)`.

---

### mood_logs

| Field | Type | Why |
|-------|------|-----|
| `id` | UUID PK | Row identity |
| `user_id` | UUID FK | Per-user mood timeline |
| `mood_score` | smallint 1–5 | Check-in scale |
| `anxiety_source` | text enum | Context for agent tone |
| `desired_support` | text enum | comfort / analysis / sleep / action |
| `note` | text nullable | Freeform context |
| `created_at` | timestamptz | Latest mood queries |

Check constraints on enums and score range.

---

### device_tokens

| Field | Type | Why |
|-------|------|-----|
| `id` | UUID PK | Row identity |
| `user_id` | UUID FK | Push target |
| `token` | text | APNs device token |
| `platform` | text default `ios` | Future multi-platform |
| `created_at` | timestamptz | Audit |
| `updated_at` | timestamptz | Token refresh |

Unique: `(user_id, token)`.

---

### scheduled_messages

| Field | Type | Why |
|-------|------|-----|
| `id` | UUID PK | Row identity |
| `user_id` | UUID FK | Owner |
| `scheduled_for` | timestamptz | When to send |
| `time_of_day` | text | morning / afternoon / night |
| `content` | text | Generated or templated body |
| `status` | text | pending / sent / cancelled |
| `created_at` | timestamptz | Audit |

For F6 scheduling and push pipeline (post-MVP execution).

---

## Relationships

```mermaid
erDiagram
  users ||--o{ messages : has
  users ||--o{ memories : has
  users ||--o{ mood_logs : has
  users ||--o{ device_tokens : has
  users ||--o{ scheduled_messages : has
```

## Seed data

See `supabase/seed.sql`: one dev user + default memories for agent personality.

## Environment

- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` — backend access.
- `DEV_USER_ID` — matches seeded user for local tests.

## Security note

Before production: enable RLS on all tables; restrict service key to server only; never embed service key in iOS app.
