-- Mycelium on Supabase, step 1: schemas, the agent role and the ops tables.
-- Draft. Apply on a Supabase branch first, never straight to production.
-- Matches "Build spec" section 6, step 1.

create schema if not exists market;    -- public companies, offerings, terms, claims, edges
create schema if not exists evidence;  -- page snapshots and proposed observations
create schema if not exists private;   -- each company's own data, row-level security by company
create schema if not exists matching;  -- candidates, consents, introductions
create schema if not exists ops;       -- runs, audit log, budgets, evals
create schema if not exists demo;      -- the synthetic company for the Atlan showcase

-- The role every agent run uses. It gets no table grants at all:
-- it can only call the ask functions that are granted to it one by one.
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'agent') then
    create role agent nologin;
  end if;
end $$;
revoke all on all tables in schema market, evidence, private, matching, ops, demo from agent;

-- One row per agent run.
create table if not exists ops.runs (
  id uuid primary key default gen_random_uuid(),
  agent text not null,
  company_scope text not null,
  product_scope int,
  prompt_version text,
  model text,
  status text not null default 'running',   -- running | done | stopped_at_budget | failed
  tokens int not null default 0,
  cost_usd numeric(10, 4) not null default 0,
  started_at timestamptz not null default now(),
  finished_at timestamptz
);

-- Every attempt by every agent, allowed or blocked. Insert-only.
create table if not exists ops.audit_log (
  id bigint generated always as identity primary key,
  at timestamptz not null default now(),
  run_id uuid references ops.runs(id),
  agent text not null,
  scope jsonb not null,
  action text not null,          -- sql | tool | write_proposal | send
  detail text,
  outcome text not null,         -- ok | blocked: <reason>
  tokens int not null default 0,
  ms int not null default 0
);
revoke update, delete, truncate on ops.audit_log from public, anon, authenticated;

create or replace function ops.refuse_change() returns trigger language plpgsql as $$
begin
  raise exception 'audit_log is insert-only';
end $$;
drop trigger if exists audit_log_insert_only on ops.audit_log;
create trigger audit_log_insert_only before update or delete on ops.audit_log
  for each row execute function ops.refuse_change();

-- Caps per agent and per company.
create table if not exists ops.budgets (
  agent text not null,
  company_scope text not null,
  max_queries int not null default 10,
  max_tokens int not null default 30000,
  primary key (agent, company_scope)
);

-- Eval cases and results, so every change is tested the same way.
create table if not exists ops.eval_cases (
  id text primary key,
  question text not null,
  certified_sql text not null,
  kind text not null default 'number'
);
create table if not exists ops.eval_results (
  id bigint generated always as identity primary key,
  case_id text references ops.eval_cases(id),
  run_id uuid references ops.runs(id),
  mode text not null,            -- schema only | with context
  correct boolean not null,
  pii_leaked int not null default 0,
  tokens int not null default 0,
  at timestamptz not null default now()
);

alter table ops.runs enable row level security;
alter table ops.audit_log enable row level security;
alter table ops.budgets enable row level security;
alter table ops.eval_cases enable row level security;
alter table ops.eval_results enable row level security;
