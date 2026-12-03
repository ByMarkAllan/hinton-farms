create table public.inquiries (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(),
 category text not null check(category in ('general','stay','tour','education','partnership')),
 name text not null check(char_length(name) between 1 and 120),
 email text not null check(char_length(email) between 3 and 254),
 message text not null check(char_length(message) between 1 and 4000),
 environment text not null default 'preview' check(environment in ('preview','development','production')),
 notification_status text not null default 'pending' check(notification_status in ('pending','sent','failed')),
 confirmation_status text not null default 'pending' check(confirmation_status in ('pending','sent','failed'))
);
alter table public.inquiries enable row level security;
revoke all on public.inquiries from public, anon, authenticated;
grant select, insert, update on public.inquiries to service_role;
create index inquiries_created_at_idx on public.inquiries(created_at desc);