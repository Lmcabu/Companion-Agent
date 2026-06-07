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
  created_at timestamptz not null default now()
);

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
  created_at timestamptz not null default now()
);

create index if not exists mood_logs_user_created_idx
  on mood_logs (user_id, created_at desc);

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
    trigger_type in ('morning', 'afternoon', 'night', 'silence', 'mood_followup', 'random_caring')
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
