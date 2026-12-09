-- V2 Package 2: hospital desk registers the patient, uploads the summary, prints the sheet. Safe to run twice.
alter table patients add column if not exists age           int check (age between 0 and 130);
alter table patients add column if not exists sex           text check (sex in ('M', 'F', 'O'));
alter table patients add column if not exists ward          text;
alter table patients add column if not exists admitted_on   date;
alter table patients add column if not exists discharged_on date;
alter table patients add column if not exists diagnosis     text;
alter table patients add column if not exists registered_by text;   -- admin id at the desk

-- Who uploaded each summary (desk staff only in V2).
alter table discharge_docs add column if not exists uploaded_by text;

-- Every printed sheet (each print issues a new QR key; the old one stops working).
alter table patient_keys add column if not exists printed boolean not null default false;
