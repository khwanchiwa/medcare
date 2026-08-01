-- LINE Login + LINE Messaging API. No user OAuth tokens are persisted.
create table if not exists public.line_connections (
  user_id uuid primary key references auth.users(id) on delete cascade,
  line_user_id text not null unique,
  display_name text,
  picture_url text,
  status text not null default 'connected'
    check (status in ('connected', 'unfollowed', 'disconnected')),
  connected_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.line_oauth_states (
  state_hash text primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  return_path text not null,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);

create table if not exists public.line_message_deliveries (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  deduplication_key text not null unique,
  message text not null check (length(message) between 1 and 5000),
  scheduled_for timestamptz not null default now(),
  status text not null default 'pending'
    check (status in ('pending', 'processing', 'retrying', 'sent', 'failed', 'skipped')),
  attempt_count integer not null default 0 check (attempt_count between 0 and 10),
  last_error text,
  sent_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists line_oauth_states_expiry_idx
  on public.line_oauth_states(expires_at);
create index if not exists line_message_deliveries_due_idx
  on public.line_message_deliveries(scheduled_for, status)
  where status in ('pending', 'retrying');

alter table public.line_connections enable row level security;
alter table public.line_oauth_states enable row level security;
alter table public.line_message_deliveries enable row level security;

create policy "users view own line connection" on public.line_connections
for select to authenticated using ((select auth.uid()) = user_id);
create policy "users view own line deliveries" on public.line_message_deliveries
for select to authenticated using ((select auth.uid()) = user_id);

grant select on public.line_connections, public.line_message_deliveries to authenticated;
grant select, insert, update, delete
  on public.line_connections, public.line_oauth_states, public.line_message_deliveries
  to service_role;

drop trigger if exists line_connections_set_updated_at on public.line_connections;
create trigger line_connections_set_updated_at before update on public.line_connections
for each row execute function public.set_updated_at();
drop trigger if exists line_deliveries_set_updated_at on public.line_message_deliveries;
create trigger line_deliveries_set_updated_at before update on public.line_message_deliveries
for each row execute function public.set_updated_at();
