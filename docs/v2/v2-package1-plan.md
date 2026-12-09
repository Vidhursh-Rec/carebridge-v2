# V2 Package 1: Security + login (plan)

Source: `docs/v2/v2-decisions.md`. Branch `v2`. All data synthetic.

## 1. Database (`backend/db/migrate_006_v2_security.sql`, safe to run twice)

| Table / change | Holds |
|---|---|
| `patient_keys` | QR secret per patient: `token_hash` (HMAC-SHA256), `used_at`, `revoked_at`, `created_by`. Single-use. Reprint revokes the old one. |
| `patients.phone`, `claimed_at` | Phone set on first QR claim; unique. |
| `otp_codes` | `purpose`, `subject`, `code_hash`, `expires_at` (5 min), `attempts` (max 5), `used_at`. Code never stored plain. |
| `family_invites` | `token_hash`, `expires_at` (48 h), `used_at`, `revoked_at`. One use each. |
| `family_members.role` | `hub_manager` / `viewer` → one role `family`. Old rows migrated. Hub-manager unique index dropped. |
| `tasks.marked_by_id`, `marked_by_role` | Signed mark: who (id + name) and when. |
| `doctors.phone`, `admins.phone`, `staff_devices` | Staff OTP; device trusted for one day after OTP. |
| `sessions` | Refresh tokens (hashed), `jti`, `revoked_at`. Logout revokes. |
| `auth_failures` | Rate limit + lockout counters in the DB (works with 2 servers). |
| `audit_log` | `at`, actor id/role, action, target, patient, ip, detail. Append-only. |
| `consents` | DPDP: who, purpose, notice version, language, granted / withdrawn. |

Seeds: new (stronger) synthetic staff passwords + synthetic staff phones in `seed.sql`; a synthetic QR key per seeded patient printed by a dev script.

## 2. Backend

- `app/otp.py`: `send_otp(phone, code, purpose)` → sender chosen by `OTP_SENDER` env. `log` sender now (refuses to run when `APP_ENV=production`). `whatsapp` and `telegram` senders as stubs for later.
- `app/security.py`: HMAC hashing (pepper from env), rate-limit/lockout helper (5 fails / 15 min → 15 min lock, per phone/ID and per IP), magic-byte file check (PDF `%PDF`, JPEG, PNG, plain text), audit writer.
- `app/auth.py`: access token 15 min with `jti` checked against `sessions`; refresh token (30 days patient/family, 12 h staff), rotated on use; `POST /auth/refresh`, `POST /auth/logout`.
- Routes (old patient ID + name login and old family join **deleted**):
  - `POST /auth/patient/claim` (QR key + phone → OTP) and `/auth/patient/claim/verify` (OTP + consent → key used, session).
  - `POST /auth/otp/request` and `/auth/otp/verify` (patient or family, phone + OTP). Same answer whether the phone exists or not.
  - `POST /family/invites`, `GET /family/invites`, `DELETE /family/invites/{id}`, `GET /family/members`, `DELETE /family/members/{id}` (patient only).
  - `POST /auth/family/join` (invite token + name + phone → OTP) and `/auth/family/join/verify` (OTP + consent).
  - `POST /auth/staff/login` (ID + password + device id → token if device trusted today, else OTP) and `/auth/staff/verify`.
  - `POST /mgmt/patients/{id}/key` (desk issues / reprints the QR key; used by Package 2).
- Dose marks: any family member or the patient marks; undo own mark, patient undoes anyone's; every mark/undo audited "Marked by <name>, <time>". Missed-dose alerts to every family member.
- CORS locked to `CORS_ORIGINS` (default the local website). Security headers. Magic-byte checks on summary + pill photo uploads. Audit on login, failed login, plan view, edit, approve, reassign, mark/undo, invite, revoke, file view.

## 3. Clients

- Mobile: login = "Scan or type your code" (QR opens `carebridge://claim?k=…` deep link; typed code fallback) → phone → OTP → consent. Returning users: phone → OTP. Family join through the invite deep link. Patient "Family" screen: invite (share to WhatsApp), revoke, remove. Hub/Viewer UI removed. Doctor login: password + OTP. Tokens in `expo-secure-store` (already installed), auto-refresh.
- Website: password → OTP step, logout button, token refresh.

## 4. Attack tests (`backend/tests/`, pytest + FastAPI TestClient)

Old login gone · QR key reuse / revoked / wrong · OTP brute force locks · OTP expiry and reuse · phone enumeration gives same answer · invite reuse / expired / revoked · family can't read another patient · patient ID swap in URL · role tampering in JWT · expired / revoked token · logout kills refresh · CORS blocks other origins · fake PDF / EXE renamed as JPG rejected · OTP and QR never stored plain · audit row written per mark · undo rules.

## Done when

Migration applied, all tests pass, mobile + website log in end to end with the log sender.
