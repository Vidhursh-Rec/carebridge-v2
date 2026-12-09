-- V2 Package 3: doctor's personal reminder list. Safe to run twice.
create table if not exists doctor_reminders (
  id          uuid primary key default gen_random_uuid(),
  doctor_id   text not null references doctors(id) on delete cascade,
  patient_id  text references patients(id) on delete set null,   -- optional: "call P1004 about sugar"
  text        text not null check (length(text) between 1 and 300),
  due_at      timestamptz,
  done_at     timestamptz,
  created_at  timestamptz not null default now()
);
create index if not exists idx_doctor_reminders on doctor_reminders (doctor_id, done_at, due_at);
alter table doctor_reminders enable row level security;
