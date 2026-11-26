-- Feedback: messages people send from the Feedback button in the app.
--
-- Run ONCE against production in the Supabase SQL editor, BEFORE deploying
-- the feedback code. It only adds a new table, so the code that's live now
-- is unaffected. Read the messages with query 11 in backend/analytics.sql.
--
-- Deleting an account deletes its feedback too (on delete cascade).
--
-- Safe to re-run: the table is only created if it isn't there yet.

create table if not exists feedback (
  id         bigserial primary key,
  user_id    bigint not null references users(id) on delete cascade,
  message    text   not null,
  page       text,  -- the app path it was sent from, e.g. "/topic/run"
  user_agent text,
  created_at timestamptz not null default now()
);

alter table feedback enable row level security;
