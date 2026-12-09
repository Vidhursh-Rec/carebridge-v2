# CareBridge v2: the Security Layer

The v1 MVP proved the product works. v2 makes it safe to put in front of strangers. Below, every common attack on a
"vibe-coded" app (from the list Vidhursh collected), checked against CareBridge's actual code on 2026-11-27.

Legend: ✅ already safe · ⚠️ gap to fix · ➖ not applicable today (no such feature)

## 1. Accounts and login

| Attack | Status | What CareBridge does today | v2 fix |
|---|---|---|---|
| Guess someone's login | ⚠️ **P0** | Patient login is **patient ID + name**. IDs are sequential (P1001, P1002…) and names aren't secret. | A per-patient secret: access code or QR printed on the discharge papers, or SMS OTP |
| "Sign up" as anyone's family | ⚠️ **P0** | Family join needs only a patient ID + any name + any phone; the **first joiner becomes Hub Manager** | Invite code shown in the patient's app, or the patient approves each joiner |
| Sign up 10,000 times | ⚠️ P1 | No rate limit on family join | Rate limit per IP and per patient ID; cap members per patient |
| Guess a login code by brute force | ⚠️ P1 | No rate limit or lockout on any login | Rate limit + temporary lockout after N failures |
| Type emails at login to see who has an account | ✅ mostly | Logins answer "Invalid ID or name/password" without saying which part failed. Family join does say "Patient ID not found". | Make join's error generic too |
| Reuse an old password-reset link | ➖ | No reset flow exists | If added: single-use, 15-min expiry, invalidated on use |
| Weak passwords | ⚠️ P1 | Seeded test passwords (doctor123 / admin123) | Rotate before any real use; minimum strength on create |
| Make myself admin at sign-up | ✅ | Roles are assigned by the server, never taken from the request | n/a |
| Change the role to admin in the browser | ✅ | Role lives inside a server-signed JWT; editing it breaks the signature | Keep. Shorten token life (24 h → hours) and add logout revocation |
| Just type /admin | ✅ | The website hides /admin pages, but every admin API also checks `management` role server-side | n/a |

## 2. Data access

| Attack | Status | Today | v2 fix |
|---|---|---|---|
| Change the ID in the URL | ✅ | Patients only ever see their own `patient_id` from the token; doctors get 404 for patients not assigned to them | Add automated tests for this |
| Read your database with the public key | ✅ | Apps never receive Supabase keys; all access goes through the backend. RLS is on, with no public policies | Keep. Never ship the service key to a client |
| Download everything in your storage bucket | ✅ | Private bucket; files reachable only via short-lived signed URLs from the backend | Keep expiry short; check signed URLs are per-request |
| Just type a query into your database | ✅ | Every SQL statement is parameterized (psycopg) | Keep; lint for f-string SQL with user input |
| Script in my username (XSS) | ✅ mostly | React / React Native escape text by default | Add length + character limits on names; never use raw HTML rendering |

## 3. Secrets and code

| Attack | Status | Today | v2 fix |
|---|---|---|---|
| Find your API key in the browser | ✅ | Groq, Supabase service and JWT secrets live only in `backend/.env` | Keep; scan builds for key patterns before release |
| Find your .env and .git | ✅ | `.env` files are git-ignored; the repo was scanned for secrets before the first push | Add a pre-commit secret scanner |
| An old API key with no login | ⚠️ P2 | Keys were recovered from editor history during the folder recovery | Rotate Groq, Supabase and Expo keys once; set usage limits |
| Read your code through source maps | ✅ | Vite production builds ship without source maps by default | Keep it that way when deploying |
| Open CORS | ⚠️ P1 | Backend allows every origin (`*`) | Allow only the website's origin (the mobile app doesn't need CORS) |

## 4. Uploads

| Attack | Status | Today | v2 fix |
|---|---|---|---|
| Upload a 2 GB file | ✅ | Reads at most 10 MB and rejects anything bigger | Also cap at the web server/proxy |
| Upload something that isn't a photo | ⚠️ P1 | File type is trusted from the **file extension** | Check magic bytes, re-encode images, parse PDFs in a size/time-limited step |
| Upload spam | ⚠️ P1 | No per-patient upload limit | Rate limit uploads per patient per day |

## 5. AI

| Attack | Status | Today | v2 fix |
|---|---|---|---|
| Tell your AI to ignore its instructions (prompt injection inside a document) | ✅ partly | The AI only *reads*; every value must exist word for word in the source, rules decide, and **nothing reaches a patient before a doctor approves** | Flag instruction-like lines in documents; keep the model's output schema strict |

## 6. Payments and promos

Edit the price · fake a payment · type /premium · redeem a coupon 100 times · order -1 items: ➖ **CareBridge has no
payments**. If v2 ever adds them: prices only from the server, payment confirmed by provider webhooks only,
single-use codes enforced in the database, quantities validated server-side.

## Proposed order

1. **P0:** secure patient login and family join (needs a product decision, see below).
2. **P1:** rate limits + lockout, CORS lock-down, real file-type checks, rotate seeded passwords.
3. **P2:** rotate API keys, shorter tokens + revocation, prompt-injection flags, secret scanner, access tests.

## Decisions (2026-11-27)

1. **Patient identity: a hospital invite code.** Partner hospitals print a unique QR code / invite number on the
   discharge sheet. The patient scans or types it once to open their CareBridge account. The doctor is already in
   the loop for approval, so the hospital is the trusted party that hands it out. Without a code, no access.
2. **Family join: WhatsApp invite link.** The patient (or Hub Manager) taps "Invite family" and shares a one-time
   link on WhatsApp, the way gaming groups share Discord invites. WhatsApp is on nearly every phone in India,
   grandparents included. Opening the link joins that family member; links expire and can be revoked.
3. **Attack tests: every change goes through a test pass.** Automated tests that try these attacks run on each
   change and on a fixed schedule, with results kept as a dated record.

## V2 Package 1 status (2026-12-07)

Closed: P0 login and family join (QR key + OTP, one-time invites) · P1 rate limits + lockout · P1 CORS · P1 file type by
magic bytes · P1 seeded passwords rotated · P2 short tokens + revocation · join error made generic · access tests
automated (`backend/tests/test_attacks.py`, 40 tests). Still open: rotate Groq/Supabase/Expo keys (manual), secret
scanner, prompt-injection flags, per-patient upload limit (uploads move to the hospital desk in Package 2).
