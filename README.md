<p align="center">
  <img src="docs/readme/header.svg" alt="CareBridge: From Discharge to Recovery" width="100%" />
</p>

**CareBridge** turns a synthetic hospital discharge summary into a **doctor-approved, trackable follow-up plan**:
medicines, tests, appointments and warning signs, with daily reminders and a calendar for the patient and their family.

Built after the **Acentra hackathon (Oct 2026)**: 1st of 30, then 2nd in the top-5 round for want of a demo.
This repo is **V2**: built for one hospital group whose data stays its own, with secure login, a hospital
discharge desk and a printed discharge sheet. V2 decisions and plans: [`docs/v2/`](docs/v2/).

> All patient, doctor, hospital and provider data in this project is **synthetic**. No real people.

---

## How it works

```
Discharge summary (PDF · photo · text)
        │
        ▼
 1 Read ─▶ 2 Validate ─▶ 3 Extract ─▶ 4 Verify ─▶ 5 Safety flags ─▶ 6 Doctor approves ─▶ Reminders
   OCR       is it a        gpt-oss-120b   every value     missing dose,      edit + approve,      patient +
             discharge?     (Groq)         must exist in   vague words,       one locked           family
                                           the source      duplicates         transaction
```

- **AI reads, rules decide.** Every plan item keeps the exact source line it came from.
- **Nothing reaches a patient before a doctor approves.**
- **Drug names never get translated.** Reminders come in English, Tamil and Hindi, but medicines use a fixed template:
  `Clopidogrel 75 mg` stays word for word, only "after breakfast" changes language.

## Screens

**Mobile app (Expo)**: patient, family and doctor in one role-based app

| Splash | Language | Login | Home | Map |
|:---:|:---:|:---:|:---:|:---:|
| <img src="docs/screens/mobile-splash.jpg" width="150" /> | <img src="docs/screens/mobile-language.jpg" width="150" /> | <img src="docs/screens/mobile-login.jpg" width="150" /> | <img src="docs/screens/mobile-home.jpg" width="150" /> | <img src="docs/screens/mobile-map.jpg" width="150" /> |

**Management website (React)**: for the hospital admin

| What needs you now | Doctors and workload |
|:---:|:---:|
| <img src="docs/screens/web-patients.jpg" width="420" /> | <img src="docs/screens/web-doctors.jpg" width="420" /> |
| **Summary next to the approved plan** | **Provider map** |
| <img src="docs/screens/web-plan.jpg" width="420" /> | <img src="docs/screens/web-map.jpg" width="420" /> |

## Features

| | |
|---|---|
| **Plan extraction** | Discharge summary → medicines, tests, appointments, referrals, care, warning signs |
| **Doctor review** | Edit any item (with full edit history), then approve in one locked transaction |
| **Secure login** | Patient: QR on the printed sheet (single use) + phone + OTP + consent. Family: one-time invite + OTP. Staff: password + OTP per device |
| **Discharge desk** | The nurse registers the patient, uploads the summary (patients never upload) and prints an A4 sheet with the QR |
| **Reminders** | Week strip + day timeline, "Dose taken" button, read-aloud, pill photos (family), local notifications |
| **Family hub** | One family role; every dose mark is signed ("Marked by …"); missed doses alert the family |
| **Doctor tools** | Approve plans, add / move / cancel follow-ups, personal reminders, call patient |
| **Safety** | SOS 112 / 108 on every screen, audit log, DPDP consent records, rate limits + lockout, 54 automated tests |
| **Escalation + accuracy** | Plans waiting over 12 h are flagged; the console shows how often doctors approve the AI plan unchanged |
| **Reassignment** | Mark a doctor unavailable and their pending plans move to the best available doctor |
| **Map** | The group's nearby hospitals, clinics, pharmacies and labs (OpenStreetMap), Google Maps directions |
| **Reliability** | Queued uploads with backoff, unique tasks, conditional mark-done, atomic missed-dose alerts |

## Stack

| Part | Built with |
|---|---|
| Backend | Python **FastAPI**, psycopg 3, **APScheduler**, pdfplumber + Tesseract OCR |
| AI | **Groq**: `openai/gpt-oss-120b` (extraction), `openai/gpt-oss-20b` (translation, non-medicine text only) |
| Database / files | **Supabase** Postgres + private Storage bucket |
| Mobile | **Expo SDK 58**, Expo Router, NativeWind, Reanimated, expo-notifications, expo-speech |
| Website | **React + Vite**, TypeScript, Tailwind v4, **shadcn/ui**, motion, Leaflet / OpenStreetMap |

## Project structure

```
backend/      FastAPI app: routes, pipeline, jobs, db schema + migrations + seeds
mobile/       Expo app (src/app = screens, src/components, src/lib)
management/   React admin website
Dataset/      Synthetic discharge documents used in testing
docs/         README art, screenshots, security review, V2 decisions and plans (docs/v2)
*.md          Specs: project, backend, frontend, dataset, design, decisions, testing
```

## Run it locally

Copy each `.env.example` to `.env` and fill in your own Supabase, Groq and JWT values (never commit `.env`).

```bash
# database: run backend/db/schema.sql, then migrate_002 … migrate_009 in order, then seed.sql, seed_providers.sql
# and seed_v2_biodata.sql (Supabase SQL editor, or: backend\.venv\Scripts\python scriptspply_sql.py <files>)

cd backend && python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

cd management && npm install && npm run dev        # http://localhost:5173

cd mobile && npm install && npx expo start --lan   # scan the QR in Expo Go (SDK 58)
```

Set `EXPO_PUBLIC_API_URL` in `mobile/.env` to your computer's Wi-Fi IP so the phone can reach the backend.

**Demo logins** (synthetic): staff IDs and passwords are in the header of `backend/db/seed.sql`
(nurse/admin `N001`, doctors `D101`–`D104`). OTP codes print in the backend terminal (`OTP_SENDER=log`).
Patient QR code for testing: `backend\.venv\Scripts\python backend\scripts\issue_key.py P1001`, or make a sheet at the desk.

For QR and invite links to open the app in Expo Go, start the backend with
`CLAIM_LINK_BASE=exp://<your-ip>:8081/--/claim?k=` and `INVITE_LINK_BASE=exp://<your-ip>:8081/--/join?i=`.
A release build uses `carebridge://` links.

**Tests:** `cd backend && .venv\Scripts\python -m pytest` (attack tests + a full end-to-end journey).

<p align="center">
  <img src="docs/readme/footer.svg" alt="Built by Vidhursh Kumar" width="100%" />
</p>
