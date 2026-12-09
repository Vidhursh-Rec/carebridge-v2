-- V2 Package 2: synthetic bio-data for the demo patients, from backend/data/sample_summaries/. Safe to run twice.
-- Run after migrate_007. SYNTHETIC ONLY.
update patients set age = 58, sex = 'M', ward = 'Cardiac Care 2B', admitted_on = '2026-10-02', discharged_on = '2026-10-08',
  diagnosis = 'Acute inferior wall myocardial infarction. Primary PCI done to RCA.' where id = 'P1001' and age is null;
update patients set age = 63, sex = 'F', ward = 'Medical Ward 3A', admitted_on = '2026-10-05', discharged_on = '2026-10-09',
  diagnosis = 'Type 2 Diabetes Mellitus with uncontrolled blood sugar. Urinary tract infection.' where id = 'P1002' and age is null;
update patients set age = 45, sex = 'M', ward = 'Ortho Ward 4C', admitted_on = '2026-10-06', discharged_on = '2026-10-10',
  diagnosis = 'Closed fracture of right distal radius. ORIF done.' where id = 'P1003' and age is null;
update patients set age = 39, sex = 'F', ward = 'Medical Ward 3B', admitted_on = '2026-10-04', discharged_on = '2026-10-08',
  diagnosis = 'Community acquired pneumonia, right lower lobe.' where id = 'P1004' and age is null;
update patients set age = 66, sex = 'M', ward = 'Cardiac Care 2A', admitted_on = '2026-10-03', discharged_on = '2026-10-09',
  diagnosis = 'Heart failure with reduced ejection fraction (EF 35%). Hypertension.' where id = 'P1005' and age is null;
update patients set age = 71, sex = 'F', ward = 'Gastro Ward 5A', admitted_on = '2026-10-01', discharged_on = '2026-10-07',
  diagnosis = 'Upper gastrointestinal bleed (gastric ulcer). Hypertension. Old stroke (2023).' where id = 'P1006' and age is null;
