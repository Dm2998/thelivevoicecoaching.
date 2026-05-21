create extension if not exists pgcrypto;

create table if not exists voice_sessions (
  id uuid primary key default gen_random_uuid(),
  meeting_id text not null,
  user_name text,
  mode text not null default 'coach',
  user_transcript text,
  ai_transcript text,
  created_at timestamptz default now()
);

create table if not exists personal_vocabulary (
  id uuid primary key default gen_random_uuid(),
  user_id uuid,
  phrase text not null,
  notes text,
  created_at timestamptz default now()
);

create table if not exists meeting_events (
  id bigserial primary key,
  meeting_id text not null,
  event_type text not null,
  payload jsonb,
  created_at timestamptz default now()
);
