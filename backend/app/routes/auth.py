"""Login for every role (V2).

Patient, first time:  QR key (printed by the hospital) + phone -> OTP -> consent -> session. Key is single-use.
Patient / family after that: phone -> OTP -> session.
Family, first time:   one-time invite code from the patient + name + phone -> OTP -> consent -> session.
Doctor / admin:       ID + password, plus an OTP once per day per device.
The old patient ID + name login and the open family join are gone.
"""
import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.auth import (check_password, current_user, refresh_session, require_roles, revoke_sessions,
                      start_session)
from app.config import APP_ENV, CONSENT_NOTICE_VERSION, STAFF_DEVICE_TRUST_HOURS
from app.db import get_conn
from app.otp import bad_otp, check_otp, issue_otp
from app.security import (audit, audit_now, check_not_locked, check_send_limit, clear_failures, client_ip,
                          hash_secret, mask_phone, normalize_code, normalize_phone, record_failure)

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger("auth")

Language = Literal["en", "ta", "hi"]
_BAD_CODE = {"code": "BAD_CODE", "message": "This code is not valid. Ask the hospital desk for a new sheet."}
_BAD_INVITE = {"code": "BAD_INVITE", "message": "This invite is not valid. Ask the patient for a new one."}


def _require_consent(consent: bool) -> None:
    if consent is not True:
        raise HTTPException(422, {"code": "CONSENT_REQUIRED", "message": "Please agree to continue"})


def _record_consent(conn, subject_id: str, role: str, patient_id: str, purpose: str, language: str) -> None:
    conn.execute(
        """insert into consents (subject_id, subject_role, patient_id, purpose, notice_version, language)
           values (%s, %s, %s, %s, %s, %s)""",
        (subject_id, role, patient_id, purpose, CONSENT_NOTICE_VERSION, language),
    )


def _patient_claims(p: dict, language: str) -> dict:
    return {"sub": p["id"], "role": "patient", "name": p["name"], "patient_id": p["id"], "language": language}


def _family_claims(m: dict, language: str) -> dict:
    return {"sub": str(m["id"]), "role": "family", "name": m["name"], "patient_id": m["patient_id"],
            "language": language}


# ---------------------------------------------------------------- patient: first time (QR key)

def _active_key(conn, code: str):
    return conn.execute(
        """select k.*, p.phone as patient_phone from patient_keys k join patients p on p.id = k.patient_id
           where k.token_hash = %s and k.used_at is null and k.revoked_at is null""",
        (hash_secret(code),),
    ).fetchone()


class ClaimIn(BaseModel):
    code: str = Field(max_length=64)
    phone: str = Field(max_length=32)
    language: Language = "en"


@router.post("/patient/claim")
def patient_claim(body: ClaimIn, request: Request, conn=Depends(get_conn)):
    """Step 1: the printed key + the patient's phone. Sends an OTP to that phone."""
    ip, code, phone = client_ip(request), normalize_code(body.code), normalize_phone(body.phone)
    check_not_locked(f"claim:{ip}", ip)
    key = _active_key(conn, code)
    if not key:
        record_failure(f"claim:{ip}", ip)
        audit_now(None, "claim.fail", ip=ip)
        raise HTTPException(401, _BAD_CODE)
    owner = conn.execute("select id from patients where phone = %s and id <> %s", (phone, key["patient_id"])).fetchone()
    if owner:
        raise HTTPException(409, {"code": "PHONE_TAKEN",
                                  "message": "This number is linked to another patient. Ask the hospital desk."})
    check_send_limit(f"phone:{phone}", ip)
    issue_otp(conn, "patient_claim", f"{key['id']}:{phone}", phone, body.language)
    return {"otp_sent": True, "phone_hint": mask_phone(phone)}


class ClaimVerifyIn(ClaimIn):
    otp: str = Field(max_length=10)
    consent: bool = False


@router.post("/patient/claim/verify")
def patient_claim_verify(body: ClaimVerifyIn, request: Request, conn=Depends(get_conn)):
    """Step 2: OTP + consent. Uses up the key, saves the phone, logs in."""
    ip, code, phone = client_ip(request), normalize_code(body.code), normalize_phone(body.phone)
    check_not_locked(f"claim:{ip}", ip)
    _require_consent(body.consent)
    key = _active_key(conn, code)
    if not key or not check_otp(conn, "patient_claim", f"{key['id']}:{phone}", body.otp):
        record_failure(f"claim:{ip}", ip)
        audit_now(None, "claim.fail", ip=ip, patient_id=key["patient_id"] if key else None)
        raise bad_otp() if key else HTTPException(401, _BAD_CODE)
    # Single use, even if two phones race with the same key: only one update matches.
    if not conn.execute("update patient_keys set used_at = now() where id = %s and used_at is null returning id",
                        (key["id"],)).fetchone():
        raise HTTPException(401, _BAD_CODE)
    p = conn.execute(
        "update patients set phone = %s, claimed_at = now(), language = %s where id = %s returning *",
        (phone, body.language, key["patient_id"]),
    ).fetchone()
    revoke_sessions(conn, "patient", p["id"])  # a reprinted sheet logs out the old phone
    _record_consent(conn, p["id"], "patient", p["id"], "care_plan", body.language)
    claims = _patient_claims(p, body.language)
    audit(conn, claims, "claim.ok", target_type="patient_key", target_id=key["id"], ip=ip)
    clear_failures(f"claim:{ip}")
    return start_session(conn, claims)


# ---------------------------------------------------------------- patient / family: phone + OTP

class OtpRequestIn(BaseModel):
    role: Literal["patient", "family"]
    phone: str = Field(max_length=32)
    language: Language = "en"


def _account(conn, role: str, phone: str):
    if role == "patient":
        return conn.execute("select * from patients where phone = %s", (phone,)).fetchone()
    # One phone can belong to family of several patients; the latest join is used.
    return conn.execute("select * from family_members where phone = %s order by created_at desc limit 1",
                        (phone,)).fetchone()


@router.post("/otp/request")
def otp_request(body: OtpRequestIn, request: Request, conn=Depends(get_conn)):
    """Same answer whether or not the number has an account (no way to test who is registered)."""
    ip, phone = client_ip(request), normalize_phone(body.phone)
    check_send_limit(f"phone:{phone}", ip)
    if _account(conn, body.role, phone):
        issue_otp(conn, f"login_{body.role}", phone, phone, body.language)
    elif APP_ENV != "production":  # dev help only: the phone still gets the same answer either way
        log.warning("DEV: no %s account for %s (family must join with an invite first)", body.role, mask_phone(phone))
    return {"otp_sent": True, "phone_hint": mask_phone(phone)}


class OtpVerifyIn(OtpRequestIn):
    otp: str = Field(max_length=10)


@router.post("/otp/verify")
def otp_verify(body: OtpVerifyIn, request: Request, conn=Depends(get_conn)):
    ip, phone = client_ip(request), normalize_phone(body.phone)
    account_key = f"{body.role}:{phone}"
    check_not_locked(account_key, ip)
    acct = _account(conn, body.role, phone)
    if not acct or not check_otp(conn, f"login_{body.role}", phone, body.otp):
        record_failure(account_key, ip)
        audit_now(None, "login.fail", ip=ip, detail={"role": body.role, "phone": mask_phone(phone)})
        raise bad_otp()
    table = "patients" if body.role == "patient" else "family_members"
    conn.execute(f"update {table} set language = %s where id = %s", (body.language, acct["id"]))
    claims = _patient_claims(acct, body.language) if body.role == "patient" else _family_claims(acct, body.language)
    audit(conn, claims, "login.ok", ip=ip)
    clear_failures(account_key)
    return start_session(conn, claims)


# ---------------------------------------------------------------- family: join with an invite

def _active_invite(conn, code: str):
    return conn.execute(
        """select * from family_invites where token_hash = %s and used_at is null and revoked_at is null
             and expires_at > now()""",
        (hash_secret(code),),
    ).fetchone()


class JoinIn(BaseModel):
    code: str = Field(max_length=64)
    name: str = Field(min_length=1, max_length=60)
    phone: str = Field(max_length=32)
    language: Language = "en"


@router.post("/family/join")
def family_join(body: JoinIn, request: Request, conn=Depends(get_conn)):
    ip, code, phone = client_ip(request), normalize_code(body.code), normalize_phone(body.phone)
    check_not_locked(f"join:{ip}", ip)
    inv = _active_invite(conn, code)
    if not inv:
        record_failure(f"join:{ip}", ip)
        audit_now(None, "join.fail", ip=ip)
        raise HTTPException(401, _BAD_INVITE)
    check_send_limit(f"phone:{phone}", ip)
    issue_otp(conn, "family_join", f"{inv['id']}:{phone}", phone, body.language)
    return {"otp_sent": True, "phone_hint": mask_phone(phone)}


class JoinVerifyIn(JoinIn):
    otp: str = Field(max_length=10)
    consent: bool = False


@router.post("/family/join/verify")
def family_join_verify(body: JoinVerifyIn, request: Request, conn=Depends(get_conn)):
    ip, code, phone = client_ip(request), normalize_code(body.code), normalize_phone(body.phone)
    check_not_locked(f"join:{ip}", ip)
    _require_consent(body.consent)
    name = " ".join(body.name.split())
    if not name or any(c in name for c in "<>{}"):
        raise HTTPException(422, {"code": "BAD_NAME", "message": "Enter your name"})
    inv = _active_invite(conn, code)
    if not inv or not check_otp(conn, "family_join", f"{inv['id']}:{phone}", body.otp):
        record_failure(f"join:{ip}", ip)
        audit_now(None, "join.fail", ip=ip, patient_id=inv["patient_id"] if inv else None)
        raise bad_otp() if inv else HTTPException(401, _BAD_INVITE)
    member = conn.execute(
        """insert into family_members (patient_id, name, phone, role, language, invite_id)
           values (%s, %s, %s, 'family', %s, %s)
           on conflict (patient_id, phone) do update set name = excluded.name, language = excluded.language
           returning *""",
        (inv["patient_id"], name, phone, body.language, inv["id"]),
    ).fetchone()
    if not conn.execute("update family_invites set used_at = now(), used_by = %s where id = %s and used_at is null "
                        "returning id", (member["id"], inv["id"])).fetchone():
        raise HTTPException(401, _BAD_INVITE)
    _record_consent(conn, str(member["id"]), "family", member["patient_id"], "family_access", body.language)
    claims = _family_claims(member, body.language)
    audit(conn, claims, "family.join", target_type="invite", target_id=inv["id"], ip=ip)
    clear_failures(f"join:{ip}")
    return start_session(conn, claims)


# ---------------------------------------------------------------- doctor / admin

class StaffLoginIn(BaseModel):
    role: Literal["doctor", "management"]
    id: str = Field(max_length=32)
    password: str = Field(max_length=128)
    device_id: str = Field(min_length=16, max_length=128)  # random id the device keeps


def _staff(conn, role: str, uid: str):
    table = "doctors" if role == "doctor" else "admins"
    return conn.execute(f"select * from {table} where id = %s", (uid,)).fetchone()


def _staff_claims(role: str, s: dict) -> dict:
    return {"sub": s["id"], "role": role, "name": s["name"], "language": "en"}


@router.post("/staff/login")
def staff_login(body: StaffLoginIn, request: Request, conn=Depends(get_conn)):
    ip, uid = client_ip(request), body.id.strip().upper()
    account_key = f"{body.role}:{uid}"
    check_not_locked(account_key, ip)
    s = _staff(conn, body.role, uid)
    if not s or not check_password(body.password, s["password_hash"]):
        record_failure(account_key, ip)
        audit_now(None, "login.fail", ip=ip, detail={"role": body.role, "id": uid})
        raise HTTPException(401, {"code": "BAD_LOGIN", "message": "Wrong ID or password"})
    trusted = conn.execute(
        """select 1 from staff_devices where staff_role = %s and staff_id = %s and device_hash = %s
             and verified_at > now() - make_interval(hours => %s)""",
        (body.role, uid, hash_secret(body.device_id), STAFF_DEVICE_TRUST_HOURS),
    ).fetchone()
    if trusted:
        claims = _staff_claims(body.role, s)
        audit(conn, claims, "login.ok", ip=ip, detail={"otp": False})
        clear_failures(account_key)
        return start_session(conn, claims)
    if not s.get("phone"):
        raise HTTPException(409, {"code": "NO_PHONE", "message": "No phone number on file. Ask an admin."})
    check_send_limit(f"staff:{account_key}", ip)
    issue_otp(conn, "staff_login", f"{account_key}:{hash_secret(body.device_id)}", s["phone"])
    return {"otp_required": True, "phone_hint": mask_phone(s["phone"])}


class StaffVerifyIn(BaseModel):
    role: Literal["doctor", "management"]
    id: str = Field(max_length=32)
    device_id: str = Field(min_length=16, max_length=128)
    otp: str = Field(max_length=10)


@router.post("/staff/verify")
def staff_verify(body: StaffVerifyIn, request: Request, conn=Depends(get_conn)):
    """The OTP only exists after a correct password on this device, so it proves both."""
    ip, uid = client_ip(request), body.id.strip().upper()
    account_key = f"{body.role}:{uid}"
    check_not_locked(account_key, ip)
    device_hash = hash_secret(body.device_id)
    s = _staff(conn, body.role, uid)
    if not s or not check_otp(conn, "staff_login", f"{account_key}:{device_hash}", body.otp):
        record_failure(account_key, ip)
        audit_now(None, "login.fail", ip=ip, detail={"role": body.role, "id": uid, "step": "otp"})
        raise bad_otp()
    conn.execute(
        """insert into staff_devices (staff_role, staff_id, device_hash) values (%s, %s, %s)
           on conflict (staff_role, staff_id, device_hash) do update set verified_at = now()""",
        (body.role, uid, device_hash),
    )
    claims = _staff_claims(body.role, s)
    audit(conn, claims, "login.ok", ip=ip, detail={"otp": True})
    clear_failures(account_key)
    return start_session(conn, claims)


# ---------------------------------------------------------------- session

class RefreshIn(BaseModel):
    refresh_token: str = Field(max_length=200)


@router.post("/refresh")
def refresh(body: RefreshIn, conn=Depends(get_conn)):
    return refresh_session(conn, body.refresh_token)


@router.post("/logout")
def logout(request: Request, user: dict = Depends(current_user), conn=Depends(get_conn)):
    conn.execute("update sessions set revoked_at = now() where id::text = %s", (user["jti"],))
    audit(conn, user, "logout", ip=client_ip(request))
    return {"ok": True}


# ---------------------------------------------------------------- settings kept from V1

class LanguageIn(BaseModel):
    language: Language


@router.patch("/language")
def set_language(body: LanguageIn, user: dict = Depends(require_roles("patient", "family")),
                 conn=Depends(get_conn)):
    """Patient / family changed language in the app. Messages are sent in this language."""
    table = "patients" if user["role"] == "patient" else "family_members"
    conn.execute(f"update {table} set language = %s where id::text = %s", (body.language, user["sub"]))
    return {"language": body.language}


class PushTokenIn(BaseModel):
    token: str | None = Field(None, max_length=200)  # None = no push on this device (in-app alerts instead)


@router.patch("/push-token")
def set_push_token(body: PushTokenIn, user: dict = Depends(require_roles("family")), conn=Depends(get_conn)):
    """Family member's Expo push token, used for missed-dose alerts."""
    token = body.token if body.token and body.token.startswith("ExponentPushToken[") else None
    conn.execute("update family_members set push_token = %s where id::text = %s", (token, user["sub"]))
    return {"push": bool(token)}

