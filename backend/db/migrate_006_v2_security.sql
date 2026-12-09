-- V2 Package 1: security + login. Safe to run twice.
-- Secrets (QR keys, OTPs, invite codes, refresh tokens, device ids) are stored only as HMAC-SHA256 hashes.

-- ---------------------------------------------------------------
-- Patients: phone (set on first QR claim)
-- ---------------------------------------------------------------
alter table patients add column if not exists phone text;
alter table patients add column if not exists claimed_at timestamptz;
create unique index if not exists patients_phone_key on patients (phone) where phone is not null;

-- Hospital-issued secret key printed as the QR code. Single use; a reprint revokes the old one.
create table if not exists patient_keys (
  id          uuid primary key default gen_random_uuid(),
  patient_id  text not null references patients(id) on delete cascade,
  token_hash  text not null unique,
  created_by  text not null,                     -- admin id
  created_at  timestamptz not null default now(),
  used_at     timestamptz,
  revoked_at  timestamptz
);
create index if not exists idx_patient_keys_patient on patient_keys (patient_id);

-- ---------------------------------------------------------------
-- Family: one role, joined only through a one-time invite
-- ---------------------------------------------------------------
drop index if exists one_hub_manager_per_patient;
alter table family_members drop constraint if exists family_members_role_check;
update family_members set role = 'family' where role <> 'family';
alter table family_members add constraint family_members_role_check check (role in ('family'));
alter table family_members alter column role set default 'family';
alter table family_members add column if not exists invite_id uuid;
create unique index if not exists family_members_patient_phone_key on family_members (patient_id, phone);
create index if not exists idx_family_phone on family_members (phone);

create table if not exists family_invites (
  id          uuid primary key default gen_random_uuid(),
  patient_id  text not null references patients(id) on delete cascade,
  token_hash  text not null unique,
  created_at  timestamptz not null default now(),
  expires_at  timestamptz not null,
  used_at     timestamptz,
  used_by     uuid,                               -- family_members.id
  revoked_at  timestamptz
);
create index if not exists idx_invites_patient on family_invites (patient_id);

-- Signed dose marks: who (id + name) and when; every mark/undo also goes to audit_log.
alter table tasks drop constraint if exists tasks_marked_by_role_check;
update tasks set marked_by_role = 'family' where marked_by_role in ('hub_manager', 'viewer');
alter table tasks add constraint tasks_marked_by_role_check check (marked_by_role in ('patient', 'family'));
alter table tasks add column if not exists marked_by_id text;

-- ---------------------------------------------------------------
-- Staff: password + OTP once per day per device
-- ---------------------------------------------------------------
alter table doctors add column if not exists phone text;
alter table admins  add column if not exists phone text;

create table if not exists staff_devices (
  staff_role   text not null check (staff_role in ('doctor', 'management')),
  staff_id     text not null,
  device_hash  text not null,
  verified_at  timestamptz not null default now(),
  primary key (staff_role, staff_id, device_hash)
);

-- ---------------------------------------------------------------
-- OTPs, sessions, rate limits
-- ---------------------------------------------------------------
create table if not exists otp_codes (
  id          uuid primary key default gen_random_uuid(),
  purpose     text not null,                      -- patient_claim / login_patient / login_family / family_join / staff_login
  subject     text not null,                      -- what the code is bound to (phone, key id, staff id)
  code_hash   text not null,
  created_at  timestamptz not null default now(),
  expires_at  timestamptz not null,
  attempts    int not null default 0,
  used_at     timestamptz
);
create index if not exists idx_otp_subject on otp_codes (purpose, subject, created_at desc);

create table if not exists sessions (
  id            uuid primary key default gen_random_uuid(),   -- = JWT jti
  subject_id    text not null,
  role          text not null,
  patient_id    text,
  claims        jsonb not null,
  refresh_hash  text not null unique,
  prev_refresh_hash text,                         -- a reused old refresh token ends the session
  created_at    timestamptz not null default now(),
  last_used_at  timestamptz not null default now(),
  expires_at    timestamptz not null,
  revoked_at    timestamptz
);
create index if not exists idx_sessions_subject on sessions (role, subject_id);
create index if not exists idx_sessions_prev on sessions (prev_refresh_hash);

create table if not exists rate_events (          -- failed logins and OTP sends, per key, for limits + lockout
  key  text not null,
  at   timestamptz not null default now()
);
create index if not exists idx_rate_events on rate_events (key, at);

-- ---------------------------------------------------------------
-- Audit log (append-only: updates are blocked) and DPDP consent records
-- ---------------------------------------------------------------
create table if not exists audit_log (
  id          bigint generated always as identity primary key,
  at          timestamptz not null default now(),
  actor_id    text,
  actor_role  text,
  actor_name  text,
  action      text not null,                      -- e.g. login.ok, dose.mark, plan.view
  target_type text,
  target_id   text,
  patient_id  text,
  ip          text,
  detail      jsonb not null default '{}'
);
create index if not exists idx_audit_patient on audit_log (patient_id, at desc);
create index if not exists idx_audit_at on audit_log (at desc);

create or replace function audit_log_no_update() returns trigger language plpgsql as $$
begin
  raise exception 'audit_log is append-only';
end $$;
drop trigger if exists audit_log_append_only on audit_log;
create trigger audit_log_append_only before update on audit_log
  for each row execute function audit_log_no_update();

create table if not exists consents (
  id              uuid primary key default gen_random_uuid(),
  subject_id      text not null,
  subject_role    text not null check (subject_role in ('patient', 'family')),
  patient_id      text not null references patients(id) on delete cascade,
  purpose         text not null,                  -- care_plan / family_access
  notice_version  text not null,
  language        text not null,
  granted_at      timestamptz not null default now(),
  withdrawn_at    timestamptz
);
create index if not exists idx_consents_subject on consents (subject_role, subject_id);

alter table patient_keys   enable row level security;
alter table family_invites enable row level security;
alter table staff_devices  enable row level security;
alter table otp_codes      enable row level security;
alter table sessions       enable row level security;
alter table rate_events    enable row level security;
alter table audit_log      enable row level security;
alter table consents       enable row level security;
