-- Apply only in a new dedicated Supabase project. No public API grants.
create schema if not exists trading_desk;
revoke all on schema trading_desk from public, anon, authenticated;
create table if not exists trading_desk.feed_status (
  venue text not null, symbol text not null, run_id uuid not null,
  updated_at timestamptz not null default now(), status text not null,
  book_received_at timestamptz, trade_received_at timestamptz,
  book_updates integer not null, trade_updates integer not null,
  ccxt_version text not null, error text, primary key (venue,symbol)
);
create table if not exists trading_desk.market_samples (
  venue text not null, symbol text not null, stream text not null check (stream in ('book','trade')),
  received_at timestamptz not null, event_time_ms bigint, run_id uuid not null,
  payload_hash text not null, payload jsonb not null, ccxt_version text not null,
  primary key (venue,symbol,stream,received_at,payload_hash)
);
create table if not exists trading_desk.desk_state (
  desk_id text primary key, execution_mode text not null check (execution_mode='PAPER'),
  live_enabled boolean not null check (not live_enabled),
  initial_equity_usd numeric not null, paper_enabled boolean not null check (not paper_enabled),
  status text not null
);
insert into trading_desk.desk_state values ('main','PAPER',false,10000,false,'BLOCKED_CONTINUOUS_ENGINE') on conflict do nothing;
alter table trading_desk.feed_status enable row level security;
alter table trading_desk.market_samples enable row level security;
alter table trading_desk.desk_state enable row level security;
revoke all on all tables in schema trading_desk from public, anon, authenticated;
-- Provision a dedicated login via the dashboard/admin session, using a secret
-- never pasted in chat. Grant USAGE on this schema and SELECT/INSERT/UPDATE
-- on feed_status, SELECT/INSERT/DELETE on market_samples only. Add RLS policies
-- for that specific role; grant no permissions on desk_state.
