-- Dev bootstrap — run after schema.sql
-- Full companion memories: run seed_memories.sql (recommended for local dev)

insert into users (id, display_name, timezone)
values (
  '00000000-0000-4000-8000-000000000001',
  '老婆',
  'America/New_York'
)
on conflict (id) do update set
  display_name = excluded.display_name,
  timezone = excluded.timezone;

-- Legacy minimal keys (optional if you skip seed_memories.sql)
insert into memories (user_id, memory_key, memory_value)
values
  (
    '00000000-0000-4000-8000-000000000001',
    'preferred_name',
    '老婆'
  ),
  (
    '00000000-0000-4000-8000-000000000001',
    'tone',
    'stable boyfriend, warm, direct, lightly humorous'
  ),
  (
    '00000000-0000-4000-8000-000000000001',
    'avoid',
    'robotic analysis, generic therapy tone, excessive logic'
  ),
  (
    '00000000-0000-4000-8000-000000000001',
    'core_topics',
    'job search, coding, AI agents, emotional support, sleep'
  )
on conflict (user_id, memory_key) do update
set
  memory_value = excluded.memory_value,
  updated_at = now();
