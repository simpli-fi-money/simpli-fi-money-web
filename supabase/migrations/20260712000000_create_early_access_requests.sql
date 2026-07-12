create table if not exists public.early_access_requests (
  id uuid primary key default gen_random_uuid(),
  email text not null,
  company text not null default '',
  product text not null,
  source text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint early_access_email_length check (char_length(email) between 3 and 254),
  constraint early_access_company_length check (char_length(company) <= 120),
  unique (email, product)
);

alter table public.early_access_requests enable row level security;
revoke all on table public.early_access_requests from anon, authenticated;

comment on table public.early_access_requests is
  'Public-site early access requests. Server-only writes through the Vercel function.';
