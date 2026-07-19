-- Companion Guide Phase 2: pgvector index
-- Run in the Supabase SQL Editor after supabase/schema.sql.
-- The backend service-role key is required for writes. RLS blocks public access.

create extension if not exists vector with schema extensions;

create table if not exists public.companion_guide_chunks (
  chunk_id text primary key,
  source_id text not null,
  chunk_index integer not null check (chunk_index >= 0),
  title text not null,
  canonical_url text not null,
  publisher text not null,
  topics text[] not null check (cardinality(topics) > 0),
  intended_use text not null check (
    intended_use in (
      'general_support',
      'relationship_skills',
      'psychoeducation',
      'grounding_exercise',
      'boundary_guidance',
      'crisis_reference',
      'abuse_reference',
      'professional_referral',
      'companion_safety_policy'
    )
  ),
  authority_tier text not null check (
    authority_tier in ('primary', 'secondary', 'tertiary', 'review_required')
  ),
  language text not null,
  heading text,
  page_number integer check (page_number is null or page_number >= 1),
  content text not null check (length(content) > 0),
  token_count integer not null check (token_count > 0),
  content_sha256 text not null,
  source_checksum_sha256 text not null,
  embedding_model text not null,
  embedding extensions.vector(1536) not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists companion_guide_chunks_source_idx
  on public.companion_guide_chunks (source_id, chunk_index);

create index if not exists companion_guide_chunks_intended_use_idx
  on public.companion_guide_chunks (intended_use);

create index if not exists companion_guide_chunks_topics_idx
  on public.companion_guide_chunks using gin (topics);

create index if not exists companion_guide_chunks_embedding_hnsw_idx
  on public.companion_guide_chunks
  using hnsw (embedding extensions.vector_cosine_ops);

create or replace function public.set_companion_guide_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists companion_guide_chunks_updated_at
  on public.companion_guide_chunks;
create trigger companion_guide_chunks_updated_at
before update on public.companion_guide_chunks
for each row execute function public.set_companion_guide_updated_at();

create or replace function public.match_companion_guide_chunks(
  p_query_embedding extensions.vector(1536),
  p_match_count integer,
  p_similarity_threshold double precision,
  p_allowed_intended_uses text[],
  p_excluded_topics text[]
)
returns table (
  chunk_id text,
  source_id text,
  title text,
  canonical_url text,
  publisher text,
  topics text[],
  intended_use text,
  authority_tier text,
  heading text,
  page_number integer,
  content text,
  similarity double precision
)
language sql
stable
security invoker
set search_path = ''
as $$
  select
    c.chunk_id,
    c.source_id,
    c.title,
    c.canonical_url,
    c.publisher,
    c.topics,
    c.intended_use,
    c.authority_tier,
    c.heading,
    c.page_number,
    c.content,
    1 - (c.embedding <=> p_query_embedding) as similarity
  from public.companion_guide_chunks as c
  where
    c.intended_use = any(p_allowed_intended_uses)
    and not (c.topics && p_excluded_topics)
    and 1 - (c.embedding <=> p_query_embedding) >= p_similarity_threshold
  order by c.embedding <=> p_query_embedding
  limit least(greatest(p_match_count, 1), 20);
$$;

alter table public.companion_guide_chunks enable row level security;

-- No anon/authenticated policies are created intentionally. The service role
-- bypasses RLS for trusted ingestion and server-side retrieval. Never expose
-- SUPABASE_SERVICE_ROLE_KEY to the iOS app.
