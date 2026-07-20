-- Row Level Security policies for Companion Agent
-- Run AFTER schema.sql in Supabase SQL Editor.
--
-- Strategy: backend uses the service_role key, which bypasses RLS.
-- These policies protect the tables if the anon key is ever used
-- (e.g., a misconfigured client). Anon gets nothing.
-- When Supabase Auth is added later, replace the stub user policies below.

-- ---------------------------------------------------------------------------
-- Enable RLS on every table
-- ---------------------------------------------------------------------------

alter table users                enable row level security;
alter table messages             enable row level security;
alter table memories             enable row level security;
alter table mood_logs            enable row level security;
alter table reflection_sessions  enable row level security;
alter table reflection_hypotheses enable row level security;
alter table planwise_directions  enable row level security;
alter table planwise_experiments enable row level security;
alter table device_tokens        enable row level security;
alter table scheduled_messages   enable row level security;

-- ---------------------------------------------------------------------------
-- Service role — already bypasses RLS automatically, no policy needed.
-- Anon role — deny everything (no policy = deny is the default).
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- Future: when Supabase Auth is enabled, add per-user policies like:
--
-- create policy "users: own row only"
--   on users for all
--   using (auth.uid() = id);
--
-- create policy "messages: own rows"
--   on messages for all
--   using (auth.uid() = user_id);
--
-- create policy "memories: own rows"
--   on memories for all
--   using (auth.uid() = user_id);
--
-- create policy "mood_logs: own rows"
--   on mood_logs for all
--   using (auth.uid() = user_id);
--
-- create policy "reflection_sessions: own rows"
--   on reflection_sessions for all
--   using (auth.uid() = user_id);
--
-- create policy "reflection_hypotheses: own rows"
--   on reflection_hypotheses for all
--   using (auth.uid() = user_id);
--
-- create policy "planwise_directions: own rows"
--   on planwise_directions for all
--   using (auth.uid() = user_id);
--
-- create policy "planwise_experiments: own rows"
--   on planwise_experiments for all
--   using (auth.uid() = user_id);
--
-- create policy "device_tokens: own rows"
--   on device_tokens for all
--   using (auth.uid() = user_id);
--
-- create policy "scheduled_messages: own rows"
--   on scheduled_messages for all
--   using (auth.uid() = user_id);
-- ---------------------------------------------------------------------------
