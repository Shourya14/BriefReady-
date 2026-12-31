-- Supabase Row-Level Security (RLS) lockdown for BriefReady.
-- Run this in Supabase SQL Editor AFTER running Django migrations against Postgres.
-- Re-run whenever new tables (e.g. from future migrations) are added to public.
--
-- WHY NO POLICIES?
-- The frontend uses Supabase ONLY for Google login. All application data is read
-- and written through the Django backend (which enforces owner checks in
-- backend/core/permissions.py on every request).
--
-- Enabling RLS on EVERY table in the public schema (all BriefReady tables
-- including project_tasks, plus Django's auth, admin, session, contenttype,
-- and migration tables) with NO policies denies all direct PostgREST / anon /
-- authenticated client access by default.

do $$
declare
  tbl record;
  pol record;
begin
  -- Drop any existing policies in public schema so no direct client access remains.
  for pol in
    select schemaname, tablename, policyname
    from pg_policies
    where schemaname = 'public'
  loop
    execute format(
      'drop policy if exists %I on %I.%I',
      pol.policyname, pol.schemaname, pol.tablename
    );
  end loop;

  -- Enable RLS on every table in public schema (BriefReady + Django system tables).
  for tbl in
    select schemaname, tablename
    from pg_tables
    where schemaname = 'public'
  loop
    execute format(
      'alter table %I.%I enable row level security',
      tbl.schemaname, tbl.tablename
    );
  end loop;
end $$;
