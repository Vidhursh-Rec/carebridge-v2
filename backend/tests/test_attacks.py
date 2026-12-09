"""Attack tests (docs/security-layer.md). Each test tries one attack and checks it fails."""
from datetime import datetime, timedelta, timezone

import jwt

from app.config import JWT_SECRET
from app.db import pool
from app.security import format_code, hash_secret, normalize_code
from conftest import (PHONE_ADMIN, PHONE_DOCTOR, PHONE_FAMILY_A, PHONE_FAMILY_B, PHONE_PATIENT, PHONE_PATIENT2,
                      bearer, claim, invite, issue_key, join, patient_session, staff_login)


def q(sql, args=()):
    with pool.connection() as conn:
        return conn.execute(sql, args).fetchall()


# ------------------------------------------------------------------ old login is gone

def test_old_patient_id_name_login_is_gone(client, world):
    r = client.post("/auth/login", json={"role": "patient", "id": "TST9001", "name": "Test Patient One"})
    assert r.status_code in (404, 405)


def test_old_open_family_join_is_gone(client, world):
    r = client.post("/auth/family/join", json={"patient_id": "TST9001", "name": "X", "phone": PHONE_FAMILY_A,
                                               "role": "hub_manager"})
    assert r.status_code == 422  # needs an invite code now


# ------------------------------------------------------------------ QR key

def test_qr_key_is_single_use(client, world, admin, outbox):
    code = issue_key(client, admin)
    assert claim(client, code, PHONE_PATIENT, outbox).status_code == 200
    r = client.post("/auth/patient/claim", json={"code": code, "phone": PHONE_PATIENT2})
    assert r.status_code == 401


def test_reprint_kills_old_key(client, world, admin, outbox):
    old = issue_key(client, admin)
    new = issue_key(client, admin)
    assert client.post("/auth/patient/claim", json={"code": old, "phone": PHONE_PATIENT}).status_code == 401
    assert claim(client, new, PHONE_PATIENT, outbox).status_code == 200


def test_reprint_logs_out_old_phone(client, world, admin, outbox):
    first = patient_session(client, admin, outbox)
    patient_session(client, admin, outbox)  # lost sheet: new key, claimed again
    assert client.get("/patient/home", headers=bearer(first)).status_code == 401


def test_guessing_qr_keys_locks_out(client, world, admin):
    issue_key(client, admin)
    codes = [client.post("/auth/patient/claim", json={"code": f"WRONG-CODE-{i:04d}", "phone": PHONE_PATIENT})
             .status_code for i in range(6)]
    assert codes[:5] == [401] * 5 and codes[5] == 429


def test_consent_is_required(client, world, admin, outbox):
    r = claim(client, issue_key(client, admin), PHONE_PATIENT, outbox, consent=False)
    assert r.status_code == 422
    assert q("select count(*) as n from consents where patient_id = 'TST9001'")[0]["n"] == 0


def test_consent_is_recorded(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    rows = q("select * from consents where patient_id = 'TST9001' and subject_role = 'patient'")
    assert len(rows) == 1 and rows[0]["purpose"] == "care_plan" and rows[0]["notice_version"]


# ------------------------------------------------------------------ OTP

def _returning_login(client, outbox, phone=PHONE_PATIENT, role="patient"):
    assert client.post("/auth/otp/request", json={"role": role, "phone": phone}).status_code == 200
    return client.post("/auth/otp/verify", json={"role": role, "phone": phone, "otp": outbox.codes[phone]})


def test_returning_patient_logs_in_with_phone_and_otp(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    r = _returning_login(client, outbox)
    assert r.status_code == 200 and r.json()["patient_id"] == "TST9001"


def test_otp_brute_force_locks_out(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    client.post("/auth/otp/request", json={"role": "patient", "phone": PHONE_PATIENT})
    right = outbox.codes[PHONE_PATIENT]
    wrong = [f"{i:06d}" for i in range(6) if f"{i:06d}" != right][:5]
    for w in wrong:
        assert client.post("/auth/otp/verify", json={"role": "patient", "phone": PHONE_PATIENT, "otp": w}).status_code == 401
    # Locked: even the right code is refused now.
    r = client.post("/auth/otp/verify", json={"role": "patient", "phone": PHONE_PATIENT, "otp": right})
    assert r.status_code == 429


def test_otp_dies_after_max_attempts(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    client.post("/auth/otp/request", json={"role": "patient", "phone": PHONE_PATIENT})
    with pool.connection() as conn:
        conn.execute("update otp_codes set attempts = 5 where subject = %s and used_at is null", (PHONE_PATIENT,))
    r = client.post("/auth/otp/verify", json={"role": "patient", "phone": PHONE_PATIENT,
                                              "otp": outbox.codes[PHONE_PATIENT]})
    assert r.status_code == 401


def test_expired_otp_is_refused(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    client.post("/auth/otp/request", json={"role": "patient", "phone": PHONE_PATIENT})
    with pool.connection() as conn:
        conn.execute("update otp_codes set expires_at = now() - interval '1 minute' where subject = %s", (PHONE_PATIENT,))
    r = client.post("/auth/otp/verify", json={"role": "patient", "phone": PHONE_PATIENT,
                                              "otp": outbox.codes[PHONE_PATIENT]})
    assert r.status_code == 401


def test_otp_works_once(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    assert _returning_login(client, outbox).status_code == 200
    r = client.post("/auth/otp/verify", json={"role": "patient", "phone": PHONE_PATIENT,
                                              "otp": outbox.codes[PHONE_PATIENT]})
    assert r.status_code == 401


def test_otp_send_is_rate_limited(client, world, admin, outbox):
    patient_session(client, admin, outbox)  # used 1 send for this phone
    codes = [client.post("/auth/otp/request", json={"role": "patient", "phone": PHONE_PATIENT}).status_code
             for _ in range(3)]
    assert codes == [200, 200, 429]


def test_unknown_phone_gets_the_same_answer(client, world, admin, outbox):
    patient_session(client, admin, outbox)
    known = client.post("/auth/otp/request", json={"role": "patient", "phone": PHONE_PATIENT})
    unknown = client.post("/auth/otp/request", json={"role": "patient", "phone": PHONE_PATIENT2})
    assert known.status_code == unknown.status_code == 200
    assert known.json().keys() == unknown.json().keys()
    assert PHONE_PATIENT2 not in outbox.codes  # no code sent to a number with no account


def test_secrets_are_stored_only_as_hashes(client, world, admin, outbox):
    code = issue_key(client, admin)
    claim(client, code, PHONE_PATIENT, outbox)
    otp_code = outbox.codes[PHONE_PATIENT]
    keys = q("select token_hash from patient_keys where patient_id = 'TST9001'")
    assert keys[0]["token_hash"] == hash_secret(normalize_code(code))
    assert all(normalize_code(code) not in r["token_hash"] for r in keys)
    otps = q("select code_hash from otp_codes where subject like %s", (f"%{PHONE_PATIENT}",))
    assert otps and all(r["code_hash"] != otp_code and len(r["code_hash"]) == 64 for r in otps)


# ------------------------------------------------------------------ family invites

def test_family_joins_with_invite_and_marks_a_dose(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    fam = join(client, invite(client, patient), "Test Son", PHONE_FAMILY_A, outbox)
    assert fam["role"] == "family" and fam["patient_id"] == "TST9001"
    r = client.patch(f"/task/{world['tasks']['TST9001']}/done", json={"done": True}, headers=bearer(fam))
    assert r.status_code == 200 and r.json()["marked_by"] == "Test Son"
    audit = q("select * from audit_log where action = 'dose.mark' and patient_id = 'TST9001'")
    assert len(audit) == 1 and audit[0]["detail"]["signed"].startswith("Marked by Test Son, ")


def test_invite_works_once(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    code = invite(client, patient)
    join(client, code, "Test Son", PHONE_FAMILY_A, outbox)
    r = client.post("/auth/family/join", json={"code": code, "name": "Intruder", "phone": PHONE_FAMILY_B})
    assert r.status_code == 401


def test_revoked_invite_is_refused(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    code = invite(client, patient)
    inv = client.get("/family/invites", headers=bearer(patient)).json()[0]
    assert client.delete(f"/family/invites/{inv['id']}", headers=bearer(patient)).status_code == 200
    assert client.post("/auth/family/join", json={"code": code, "name": "X", "phone": PHONE_FAMILY_A}).status_code == 401


def test_expired_invite_is_refused(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    code = invite(client, patient)
    with pool.connection() as conn:
        conn.execute("update family_invites set expires_at = now() - interval '1 minute' where patient_id = 'TST9001'")
    assert client.post("/auth/family/join", json={"code": code, "name": "X", "phone": PHONE_FAMILY_A}).status_code == 401


def test_family_cannot_create_invites(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    fam = join(client, invite(client, patient), "Test Son", PHONE_FAMILY_A, outbox)
    assert client.post("/family/invites", headers=bearer(fam)).status_code == 403


def test_removed_family_member_loses_access_at_once(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    fam = join(client, invite(client, patient), "Test Son", PHONE_FAMILY_A, outbox)
    assert client.get("/patient/home", headers=bearer(fam)).status_code == 200
    assert client.delete(f"/family/members/{fam['id']}", headers=bearer(patient)).status_code == 200
    assert client.get("/patient/home", headers=bearer(fam)).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": fam["refresh_token"]}).status_code == 401


def test_undo_rules(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    a = join(client, invite(client, patient), "Test Son", PHONE_FAMILY_A, outbox)
    b = join(client, invite(client, patient), "Test Daughter", PHONE_FAMILY_B, outbox)
    task = world["tasks"]["TST9001"]
    client.patch(f"/task/{task}/done", json={"done": True}, headers=bearer(a))
    assert client.patch(f"/task/{task}/done", json={"done": False}, headers=bearer(b)).status_code == 403
    r = client.patch(f"/task/{task}/done", json={"done": False}, headers=bearer(patient))  # patient undoes anyone's
    assert r.status_code == 200 and r.json()["status"] in ("pending", "missed")
    client.patch(f"/task/{task}/done", json={"done": True}, headers=bearer(b))
    assert client.patch(f"/task/{task}/done", json={"done": False}, headers=bearer(b)).status_code == 200  # own mark
    actions = [r["action"] for r in q("select action from audit_log where patient_id = 'TST9001' "
                                      "and action like 'dose.%%' order by id")]
    assert actions == ["dose.mark", "dose.undo", "dose.mark", "dose.undo"]


# ------------------------------------------------------------------ data access

def test_family_cannot_touch_another_patients_dose(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    fam = join(client, invite(client, patient), "Test Son", PHONE_FAMILY_A, outbox)
    r = client.patch(f"/task/{world['tasks']['TST9002']}/done", json={"done": True}, headers=bearer(fam))
    assert r.status_code == 404


def test_doctor_cannot_open_unassigned_patient(client, world, outbox):
    doc = staff_login(client, "doctor", "TSTD1", world["staff_password"], outbox, PHONE_DOCTOR)
    assert client.get("/doctor/patient/P1001/plan", headers=bearer(doc)).status_code == 404


def test_patient_cannot_use_admin_or_doctor_routes(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    assert client.get("/mgmt/patients", headers=bearer(patient)).status_code == 403
    assert client.get("/doctor/patients", headers=bearer(patient)).status_code == 403
    assert client.post("/mgmt/patient/TST9001/key", headers=bearer(patient)).status_code == 403


# ------------------------------------------------------------------ tokens

def test_tampered_role_is_refused(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    claims = jwt.decode(patient["token"], options={"verify_signature": False})
    forged = jwt.encode({**claims, "role": "management"}, "not-the-secret", algorithm="HS256")
    assert client.get("/mgmt/patients", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    unsigned = jwt.encode({**claims, "role": "management"}, None, algorithm="none")
    assert client.get("/mgmt/patients", headers={"Authorization": f"Bearer {unsigned}"}).status_code == 401


def test_expired_access_token_is_refused(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    claims = jwt.decode(patient["token"], options={"verify_signature": False})
    old = jwt.encode({**claims, "exp": datetime.now(timezone.utc) - timedelta(seconds=1)}, JWT_SECRET, algorithm="HS256")
    r = client.get("/patient/home", headers={"Authorization": f"Bearer {old}"})
    assert r.status_code == 401 and r.json()["detail"]["code"] == "TOKEN_EXPIRED"


def test_token_without_session_is_refused(client, world):
    fake = jwt.encode({"sub": "TST9001", "role": "patient", "patient_id": "TST9001", "name": "X",
                       "jti": "00000000-0000-0000-0000-000000000000",
                       "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, JWT_SECRET, algorithm="HS256")
    assert client.get("/patient/home", headers={"Authorization": f"Bearer {fake}"}).status_code == 401


def test_logout_ends_access_and_refresh(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    assert client.post("/auth/logout", headers=bearer(patient)).status_code == 200
    assert client.get("/patient/home", headers=bearer(patient)).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": patient["refresh_token"]}).status_code == 401


def test_refresh_rotates_and_reuse_ends_session(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    r = client.post("/auth/refresh", json={"refresh_token": patient["refresh_token"]})
    assert r.status_code == 200
    fresh = r.json()
    assert fresh["refresh_token"] != patient["refresh_token"]
    # Someone replays the old refresh token: the whole session ends, for the thief and the owner.
    assert client.post("/auth/refresh", json={"refresh_token": patient["refresh_token"]}).status_code == 401
    assert client.get("/patient/home", headers=bearer(fresh)).status_code == 401


def test_access_token_is_short(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    claims = jwt.decode(patient["token"], options={"verify_signature": False})
    assert claims["exp"] - claims["iat"] <= 15 * 60


# ------------------------------------------------------------------ staff login

def test_staff_needs_otp_on_new_device_then_not_today(client, world, outbox):
    r = client.post("/auth/staff/login", json={"role": "doctor", "id": "TSTD1", "password": world["staff_password"],
                                               "device_id": "device-new-0000000001"})
    assert r.json() == {"otp_required": True, "phone_hint": "******0301"}
    staff_login(client, "doctor", "TSTD1", world["staff_password"], outbox, PHONE_DOCTOR, "device-new-0000000001")
    r = client.post("/auth/staff/login", json={"role": "doctor", "id": "TSTD1", "password": world["staff_password"],
                                               "device_id": "device-new-0000000001"})
    assert "token" in r.json()  # trusted for the day


def test_staff_otp_without_password_is_useless(client, world, outbox):
    r = client.post("/auth/staff/verify", json={"role": "doctor", "id": "TSTD1", "device_id": "device-x-00000000001",
                                                "otp": "123456"})
    assert r.status_code == 401


def test_staff_password_guessing_locks_out(client, world):
    codes = [client.post("/auth/staff/login", json={"role": "management", "id": "TSTA1", "password": f"guess{i}",
                                                    "device_id": "device-x-00000000001"}).status_code
             for i in range(6)]
    assert codes[:5] == [401] * 5 and codes[5] == 429


def test_staff_otp_from_another_device_is_refused(client, world, outbox):
    client.post("/auth/staff/login", json={"role": "management", "id": "TSTA1", "password": world["staff_password"],
                                           "device_id": "device-a-00000000001"})
    r = client.post("/auth/staff/verify", json={"role": "management", "id": "TSTA1", "device_id": "device-b-00000000001",
                                                "otp": outbox.codes[PHONE_ADMIN]})
    assert r.status_code == 401


# ------------------------------------------------------------------ CORS + headers

def test_cors_only_allows_the_website(client, world):
    evil = client.options("/health", headers={"Origin": "https://evil.example",
                                              "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in evil.headers
    good = client.options("/health", headers={"Origin": "http://localhost:5173",
                                              "Access-Control-Request-Method": "GET"})
    assert good.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_security_headers_and_no_api_docs(client, world):
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["cache-control"] == "no-store"
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


# ------------------------------------------------------------------ uploads

_DESK = {"patient_id": "TST9003", "name": "Test Patient Three", "age": "61", "sex": "F", "doctor_id": "TSTD1",
         "admitted_on": "2026-12-01", "discharged_on": "2026-12-06", "ward": "Cardiac 2B", "diagnosis": "Test diagnosis"}


def _desk_upload(client, admin, name, data, **extra):
    return client.post("/mgmt/discharge", headers=bearer(admin), data={**_DESK, **extra}, files={"file": (name, data)})


def test_patients_have_no_upload_path(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    r = client.post("/patient/upload", headers=bearer(patient), files={"file": ("s.txt", b"Discharge summary")})
    assert r.status_code in (404, 405)


def test_only_the_desk_can_upload(client, world, admin, outbox):
    patient = patient_session(client, admin, outbox)
    r = client.post("/mgmt/discharge", headers=bearer(patient), data=_DESK, files={"file": ("s.txt", b"x")})
    assert r.status_code == 403


def test_fake_files_are_refused(client, world, admin, monkeypatch):
    stored = []
    monkeypatch.setattr("app.storage.upload", lambda *a, **k: stored.append(a))  # never write test files
    exe = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 200
    assert _desk_upload(client, admin, "summary.pdf", exe).status_code == 400            # .exe renamed .pdf
    js_pdf = b"%PDF-1.4\n1 0 obj << /OpenAction << /S /JavaScript /JS (app.alert(1)) >> >> endobj\n%%EOF"
    assert _desk_upload(client, admin, "summary.pdf", js_pdf).status_code == 400          # PDF with scripts
    assert _desk_upload(client, admin, "photo.png", b"\x89PNG\r\n\x1a\n" + b"junk" * 50).status_code == 400  # broken image
    assert not stored
    assert q("select count(*) as n from patients where id = 'TST9003'")[0]["n"] == 0     # nothing registered
    assert q("select count(*) as n from audit_log where action = 'upload.refused' and patient_id = 'TST9003'")[0]["n"] == 3


def test_desk_registers_and_queues(client, world, admin, monkeypatch):
    stored = []
    monkeypatch.setattr("app.storage.upload", lambda *a, **k: stored.append(a))
    r = _desk_upload(client, admin, "summary.txt", b"DISCHARGE SUMMARY\nPatient Name: Test Patient Three")
    assert r.status_code == 202, r.text
    p = q("select * from patients where id = 'TST9003'")[0]
    assert (p["age"], p["sex"], p["ward"], p["registered_by"]) == (61, "F", "Cardiac 2B", "TSTA1")
    doc = q("select * from discharge_docs where patient_id = 'TST9003'")[0]
    assert doc["uploaded_by"] == "TSTA1" and doc["file_type"] == "text" and len(stored) == 1
    assert _desk_upload(client, admin, "again.txt", b"DISCHARGE SUMMARY").status_code == 409  # one at a time


def test_sheet_new_code_each_print_and_old_one_dies(client, world, admin, outbox):
    first = client.post("/mgmt/patient/TST9001/sheet", headers=bearer(admin)).json()
    second = client.post("/mgmt/patient/TST9001/sheet", headers=bearer(admin)).json()
    assert first["login"]["code"] != second["login"]["code"] and second["reprint"] is True
    assert "<svg" in second["login"]["qr_svg"] and normalize_code(second["login"]["code"]) not in second["login"]["qr_svg"]
    assert client.post("/auth/patient/claim", json={"code": first["login"]["code"], "phone": PHONE_PATIENT}).status_code == 401
    assert claim(client, second["login"]["code"], PHONE_PATIENT, outbox).status_code == 200


def test_sheet_prints_medicines_only_after_approval(client, world, admin):
    approved = client.post("/mgmt/patient/TST9001/sheet", headers=bearer(admin)).json()
    assert approved["plan"]["meds"][0]["drug"] == "Testamol 500 mg"  # exactly as written
    with pool.connection() as conn:
        conn.execute("update discharge_docs set status = 'pending_review' where patient_id = 'TST9002'")
    waiting = client.post("/mgmt/patient/TST9002/sheet", headers=bearer(admin)).json()
    assert waiting["plan"] is None and waiting["status"] == "pending_review"


def test_qr_holds_no_medical_data(client, world, admin):
    import re as _re
    sheet = client.post("/mgmt/patient/TST9001/sheet", headers=bearer(admin)).json()
    svg = sheet["login"]["qr_svg"]
    assert "Testamol" not in svg and "TST9001" not in svg and not _re.search(r"Test Patient", svg)


def test_codes_are_easy_to_type():
    assert format_code("ABCDEFGHJKMN") == "ABCD-EFGH-JKMN"
    assert normalize_code(" abcd-efgh jkmn ") == "ABCDEFGHJKMN"
