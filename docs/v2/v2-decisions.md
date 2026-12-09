# CareBridge V2: decisions so far

Setting: one hospital group (Apollo-like, hypothetical); every branch runs CareBridge; all data belongs to that group.

## Getting the summary in
- Only hospital staff upload. The discharge desk uploads the summary in the admin website. Patients have no upload path.
- The AI reads it straight away; the doctor gets it in their approval list. Clean plans approve in one tap; "Needs Review" lines must be fixed or confirmed first.
- CareBridge generates a QR code for the patient, printed at the top of the discharge sheet. The QR holds only a secret key, never medical data.
- Lost or damaged sheet: the desk reprints it with a new code, and the old code stops working.

## Patient login
- The old login (patient ID + name) is deleted.
- First time: scan the QR code and enter a phone number. The code is single-use.
- After that: phone number + a one-time code (OTP) by WhatsApp, with SMS as the fallback.
- Messaging: WhatsApp Business API (Meta, or a provider such as Twilio, Gupshup or MSG91 that also does SMS). Templates need Meta approval; SMS in India needs DLT registration. Development mode writes OTPs to the server log, so the login can be built without a messaging account.

## Family
- Join only through a one-time, expiring, revocable WhatsApp invite link from the patient.
- One family role (Hub Manager / Viewer split removed). Any family member can mark a dose.
- Every mark is signed: "Marked by <name>, <time>", stored in the audit log, so a false mark is visible.
- Anyone can undo their own mark; the patient can undo anyone's. Missed-dose alerts go to every family member.

## Measuring accuracy (my call: correct me if wrong)
- Every doctor edit is already saved (before and after). V2 shows "approved without changes" per plan and per item type in the admin console.
- This is the board's accuracy number, and it costs nothing extra to collect.

## Doctor and admin login
- Password + WhatsApp OTP (one check per day per device), using the same messaging service as patients.
- Hospital single sign-on (SSO) comes later, when a real hospital IT team is involved.

## Security and compliance (accepted from the board)
- Close all P0/P1 items: rate limits and lockout, CORS locked to the website, file checks by magic bytes, rotated seeded passwords, shorter tokens with logout revocation.
- Audit log: who saw or changed what, and when.
- Consent records under the DPDP Act.
- Automated attack tests run on every change.

## Map and emergencies (board vote 2–1, founder rule: split → group-only)
- The map shows only the hospital group's own branches, labs and pharmacies, reached from a plan item ("nearest branch lab"), not as its own tab.
- A one-tap SOS button for 112 / 108, always visible and also beside every warning sign in the plan.
- Parked: an emergency-only "nearest 24-hour specialist, any owner" view. Possible only with buyer agreement plus a named data source and owner (memos in founder/board/map-*.md).

## Offline (decided: A)
- Phone keeps a copy of the plan; app opens without internet.
- Dose marks saved on the phone, sent when signal returns.
- Next 48 h of reminders rescheduled on every app open / check-in.
- Missed-dose check waits for queued marks, so family alerts can arrive late.

## Team lead's V2 list
1. Skip button on the intro animation (tap anywhere to skip).
2. Language screen: always show "Choose your language", English included.
3. Map: open Google Maps directions (`google.com/maps/dir/?api=1&destination=lat,lng`) instead of `geo:`.
4. Give doctors more to do (open).
5. QR signup, authentication, encryption (QR + OTP decided; encryption open).
6. Design the printed discharge sheet with the QR at the top (open).
7. Strip markdown `*` / `**` from AI text, in the backend and as an app-side guard.
8. Distribute the APK through Komi Store (open-source app store that installs from GitHub Releases).

## Build order
1. Security + login, as one package (QR, OTP, family links, rate limits, audit, consent, attack tests).
2. Hospital upload + QR + printed discharge sheet, as one linked flow.
3. Quick fixes (skip intro, language heading, map link, strip `**`, logo-only assets, SOS, accuracy number).
4. Offline mode.
5. Shipping last (APK, release repo, Komi Store, hosted backend).

## OTP delivery (no WhatsApp Business number available)
- One `send_otp` interface with swappable senders:
  - `log`: development; the code is printed in the server log.
  - WhatsApp Cloud API test number: free, no business verification; sends only to up to 5 verified numbers. Enough for demos.
  - Telegram bot: free, open API, no business account. The user taps a `t.me/<bot>?start=<token>` link once to link the chat.
- Choose the production sender when a hospital partner exists.

## Doctor role (decided)
- Review the AI-generated plan against the summary, checking every dose, then approve (as today).
- Manage patient appointments: create, reschedule, cancel follow-ups.
- A personal reminder list for the doctor.
- Quick "call patient" button.

## Printed discharge sheet (decided)
- A4, styled like the Owner's Handbook (Night Desk: bottle green #0f2a24, paper #f4efe2, marigold #f2b63c; Fraunces / Hanken Grotesk / DM Mono). Source: `docs/handbook/`.
- Header: CareBridge logo and hospital name on the left; the patient's QR code at the top right.
- Sections: patient bio-data (name, age, sex, patient ID, admission and discharge dates, ward, doctor, diagnosis), medicines (drug name, dose, timing, duration; drug names and doses never translated), appointments and tests, warning signs.
- Generated by the console at discharge; demo data is synthetic.

## Encryption (decided, small)
- HTTPS everywhere; QR token and OTPs stored only as hashes; Supabase encrypts data at rest.

## Release repo (decided)
- New public repo `carebridge-app`: APK releases and a README with screenshots only, no source. Komi Store installs from its releases.

## Later
- Hosting the backend (Render, Railway, Fly.io or own server): after the V2 build.
- Enhancements
