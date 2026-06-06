-- Run in Supabase SQL Editor (Phase 3)
-- https://supabase.com/dashboard → your project → SQL

create table if not exists users (
  id text primary key,
  created_at timestamptz not null default now()
);

create table if not exists messages (
  id uuid primary key default gen_random_uuid(),
  user_id text not null references users(id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  text text not null,
  created_at timestamptz not null default now()
);

create index if not exists messages_user_created_idx on messages (user_id, created_at);

create table if not exists memories (
  id uuid primary key default gen_random_uuid(),
  user_id text not null references users(id) on delete cascade,
  content text not null,
  created_at timestamptz not null default now()
);

create index if not exists memories_user_created_idx on memories (user_id, created_at desc);

create table if not exists mood_logs (
  id uuid primary key default gen_random_uuid(),
  user_id text not null references users(id) on delete cascade,
  level text not null,
  note text not null default '',
  created_at timestamptz not null default now()
);

create index if not exists mood_logs_user_created_idx on mood_logs (user_id, created_at desc);

-- Single-user MVP seed (optional)
insert into users (id) values ('local-dev') on conflict (id) do nothing;
