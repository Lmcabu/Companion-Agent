-- Companion Agent — Supabase Postgres schema
-- Run in Supabase SQL Editor after creating a project.
-- MVP: backend uses service role key. Enable RLS before production.

create extension if not exists "pgcrypto";

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  display_name text,
  timezone text,
  apple_sub text unique,  -- stable Apple user identifier (Sign in with Apple)
  created_at timestamptz not null default now()
);

-- Migration: run if table already exists
-- alter table users add column if not exists apple_sub text unique;

-- ---------------------------------------------------------------------------
-- messages
-- ---------------------------------------------------------------------------
create table if not exists messages (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  mode text check (
    mode is null
    or mode in (
      'normal_mode',
      'anxious_mode',
      'job_search_mode',
      'sleep_mode',
      'coding_helper_mode'
    )
  ),
  created_at timestamptz not null default now()
);

create index if not exists messages_user_created_idx
  on messages (user_id, created_at);

-- ---------------------------------------------------------------------------
-- memories (key/value per user)
-- ---------------------------------------------------------------------------
create table if not exists memories (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  memory_key text not null,
  memory_value text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, memory_key)
);

create index if not exists memories_user_key_idx
  on memories (user_id, memory_key);

-- ---------------------------------------------------------------------------
-- mood_logs
-- ---------------------------------------------------------------------------
create table if not exists mood_logs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  mood_score smallint not null check (mood_score between 1 and 5),
  anxiety_source text not null check (
    anxiety_source in ('work', 'relationship', 'future', 'body', 'other')
  ),
  desired_support text not null check (
    desired_support in ('comfort', 'analysis', 'sleep', 'action')
  ),
  note text,
  -- Phase 1 additions (all optional, backwards-compatible)
  emotion_label text,
  body_sensations text[],
  energy_level smallint check (energy_level between 1 and 5),
  tags text[],
  ai_structure jsonb,
  ai_structure_accepted boolean,
  created_at timestamptz not null default now()
);

create index if not exists mood_logs_user_created_idx
  on mood_logs (user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- reflection_sessions
-- ---------------------------------------------------------------------------
create table if not exists reflection_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  journey_type text not null check (
    journey_type in ('limiting_belief', 'patterns', 'outside_view', 'future_self', 'avoided_question')
  ),
  status text not null default 'active' check (
    status in ('active', 'paused', 'completed', 'stopped')
  ),
  messages jsonb not null default '[]',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists reflection_sessions_user_idx
  on reflection_sessions (user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- reflection_hypotheses
-- ---------------------------------------------------------------------------
create table if not exists reflection_hypotheses (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references reflection_sessions (id) on delete cascade,
  user_id uuid not null references users (id) on delete cascade,
  statement text not null,
  evidence jsonb not null default '[]',
  counter_evidence jsonb not null default '[]',
  alternative_explanations jsonb not null default '[]',
  confidence text check (confidence in ('low', 'medium', 'high')),
  user_response text check (
    user_response in ('confirmed', 'partly_confirmed', 'rejected', 'not_reviewed')
  ) default 'not_reviewed',
  created_at timestamptz not null default now()
);

create index if not exists reflection_hypotheses_user_idx
  on reflection_hypotheses (user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- device_tokens (APNs — future push)
-- ---------------------------------------------------------------------------
create table if not exists device_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  token text not null,
  platform text not null default 'ios' check (platform in ('ios')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, token)
);

-- ---------------------------------------------------------------------------
-- scheduled_messages (proactive messages — scheduler + reactive triggers)
-- content: JSON array of bubble strings e.g. '["嗯…","今天怎么样？"]'
-- trigger_type: what caused the message
-- context: JSONB metadata used at generation time (mood score, silence hours, etc.)
-- ---------------------------------------------------------------------------
create table if not exists scheduled_messages (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  scheduled_for timestamptz not null,
  trigger_type text not null default 'morning' check (
    trigger_type in ('morning', 'afternoon', 'night', 'silence', 'mood_followup', 'random_caring', 'agent_reminder')
  ),
  time_of_day text check (
    time_of_day is null or time_of_day in ('morning', 'afternoon', 'night')
  ),
  content text not null,
  context jsonb,
  status text not null default 'pending' check (
    status in ('pending', 'sent', 'cancelled')
  ),
  created_at timestamptz not null default now()
);

create index if not exists scheduled_messages_user_scheduled_idx
  on scheduled_messages (user_id, scheduled_for);

create index if not exists scheduled_messages_status_idx
  on scheduled_messages (status, scheduled_for);

-- ---------------------------------------------------------------------------
-- planwise_directions
-- ---------------------------------------------------------------------------
create table if not exists planwise_directions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  direction text not null,
  user_defined_meaning text,
  status text not null default 'active' check (status in ('active', 'paused', 'archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists planwise_directions_user_idx
  on planwise_directions (user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- planwise_experiments
-- ---------------------------------------------------------------------------
create table if not exists planwise_experiments (
  id uuid primary key default gen_random_uuid(),
  direction_id uuid not null references planwise_directions (id) on delete cascade,
  user_id uuid not null references users (id) on delete cascade,
  description text not null,
  optional boolean not null default true,
  status text not null default 'not_started' check (
    status in ('not_started', 'in_progress', 'done', 'skipped')
  ),
  reflection text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists planwise_experiments_direction_idx
  on planwise_experiments (direction_id);

-- ---------------------------------------------------------------------------
-- message_feedback  (RL signal collection — thumbs, corrections, regenerate)
-- ---------------------------------------------------------------------------
create table if not exists message_feedback (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null references users(id) on delete cascade,
  message_id      uuid references messages(id) on delete set null,
  message_content text,
  rating          int  not null check (rating in (-1, 1)),
  correction      text,
  trigger         text not null default 'thumbs'
                  check (trigger in ('thumbs', 'regenerate', 'correction')),
  created_at      timestamptz default now()
);

create index if not exists message_feedback_user_idx
  on message_feedback(user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- api_usage  (per-user daily message tracking for rate limiting)
-- ---------------------------------------------------------------------------
create table if not exists api_usage (
  user_id uuid not null references users (id) on delete cascade,
  date date not null default current_date,
  message_count int not null default 0,
  primary key (user_id, date)
);

create index if not exists api_usage_user_date_idx
  on api_usage (user_id, date desc);

-- Atomic upsert-and-increment; called by the backend rate limiter
create or replace function increment_api_usage(p_user_id uuid, p_date date)
returns int
language plpgsql
security definer
as $$
declare v_count int;
begin
  insert into api_usage (user_id, date, message_count)
  values (p_user_id, p_date, 1)
  on conflict (user_id, date)
  do update set message_count = api_usage.message_count + 1
  returning message_count into v_count;
  return v_count;
end;
$$;

-- ---------------------------------------------------------------------------
-- Migration: run these if the table already exists from a previous schema
-- ---------------------------------------------------------------------------
-- alter table scheduled_messages
--   alter column time_of_day drop not null,
--   drop constraint if exists scheduled_messages_time_of_day_check,
--   add column if not exists trigger_type text not null default 'morning'
--     check (trigger_type in ('morning','afternoon','night','silence','mood_followup','random_caring')),
--   add column if not exists context jsonb;

-- ---------------------------------------------------------------------------
-- RLS (enable before production — policies TBD with auth)
-- ---------------------------------------------------------------------------
-- alter table users enable row level security;
-- alter table messages enable row level security;
-- alter table memories enable row level security;
-- alter table mood_logs enable row level security;
-- alter table device_tokens enable row level security;
-- alter table scheduled_messages enable row level security;
