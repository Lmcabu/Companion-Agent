-- Run on existing projects after schema.sql if users table lacks profile columns.

alter table public.users
  add column if not exists display_name text,
  add column if not exists timezone text;
