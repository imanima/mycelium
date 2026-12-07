-- Mycelium on Supabase, step 2: the synthetic company in the demo schema.
-- Same tables and traps as mycelium/synth.py. Rows come from mycelium/load.py.
-- Run after 001_schemas.sql, on a branch.

create table if not exists demo.accounts (
  id int primary key, name text, segment text, industry text,
  status text,               -- 'trial', 'paying' or 'churned': all called "customers" in the UI
  created_at date
);
create table if not exists demo.contacts (
  id int primary key, account_id int references demo.accounts(id),
  full_name text, email text, phone text, role text
);
create table if not exists demo.products (id int primary key, name text, category text);
create table if not exists demo.plans (
  id int primary key, product_id int references demo.products(id), tier text, list_price int
);
create table if not exists demo.purchases (
  id int primary key, account_id int references demo.accounts(id), plan_id int references demo.plans(id),
  start_date date, end_date date,
  rev int                    -- gross: list price for the term, before discounts
);
create table if not exists demo.invoices (
  id int primary key, purchase_id int references demo.purchases(id), issued_on date,
  rev int                    -- net: after discounts and refunds
);
create table if not exists demo.tickets (
  id int primary key, account_id int references demo.accounts(id),
  product_name text,         -- free text: old and new product names both appear
  topic text, body text, created_at date
);
create table if not exists demo.survey_answers (
  id int primary key, account_id int references demo.accounts(id),
  biggest_need text, score int, answered_at date
);

-- Nobody reads these tables directly: not agents, not the public API.
-- The ask functions in step 3 will be the only door.
do $$
declare t text;
begin
  foreach t in array array['accounts','contacts','products','plans','purchases','invoices','tickets','survey_answers'] loop
    execute format('alter table demo.%I enable row level security', t);
    execute format('revoke all on demo.%I from agent, anon, authenticated', t);
  end loop;
end $$;
