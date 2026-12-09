"""Hashing of secrets, rate limits + lockout, audit log, phone numbers.

Every secret a user types or scans (QR key, OTP, invite code, refresh token, device id) is
stored only as an HMAC-SHA256 hash with a server-side pepper, so a database leak gives
nothing that can be used to log in.
"""
import hashlib
import hmac
import json
import logging
import re
import secrets

from fastapi import HTTPException, Request

from app.config import IP_FAILURES, JWT_SECRET, LOCK_FAILURES, LOCK_MINUTES, OTP_SENDS_PER_WINDOW
from app.db import pool

log = logging.getLogger("security")

_PEPPER = hmac.new(JWT_SECRET.encode(), b"carebridge-secret-hash-v1", hashlib.sha256).digest()

# Codes people may have to type: no 0/O, 1/I/L, 5/S, 8/B.
_CODE_ALPHABET = "ACDEFGHJKMNPQRTUVWXYZ2345679"


def hash_secret(value: str) -> str:
    return hmac.new(_PEPPER, value.encode(), hashlib.sha256).hexdigest()


def new_code(length: int = 12) -> str:
    """Random typed code, e.g. QR key or family invite: 12 chars ≈ 57 bits."""
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def normalize_code(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def format_code(code: str) -> str:
    return "-".join(code[i:i + 4] for i in range(0, len(code), 4))


def new_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def normalize_phone(value: str) -> str:
    """Digits only, Indian 10-digit numbers get the 91 prefix. Raises 422 if not a phone number."""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        digits = "91" + digits
    if not 11 <= len(digits) <= 15:
        raise HTTPException(422, {"code": "BAD_PHONE", "message": "Enter a valid mobile number"})
    return digits


def mask_phone(phone: str | None) -> str:
    return f"******{phone[-4:]}" if phone else ""


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# ---------------------------------------------------------------- rate limits
# Counters live in the database so two servers share them. Writes use their own connection
# and commit at once: the request's own transaction is rolled back when it raises an error.

def _count(key: str, minutes: int) -> int:
    with pool.connection() as conn:
        return conn.execute(
            "select count(*) as n from rate_events where key = %s and at > now() - make_interval(mins => %s)",
            (key, minutes),
        ).fetchone()["n"]


def _record(*keys: str) -> None:
    with pool.connection() as conn:
        for key in keys:
            conn.execute("insert into rate_events (key) values (%s)", (key,))


def check_not_locked(account_key: str, ip: str) -> None:
    """429 if this account/code or this IP has too many recent failures."""
    if _count(f"fail:{account_key}", LOCK_MINUTES) >= LOCK_FAILURES or \
            _count(f"failip:{ip}", LOCK_MINUTES) >= IP_FAILURES:
        raise HTTPException(429, {"code": "LOCKED",
                                  "message": f"Too many tries. Try again in {LOCK_MINUTES} minutes."})


def record_failure(account_key: str, ip: str) -> None:
    _record(f"fail:{account_key}", f"failip:{ip}")


def clear_failures(account_key: str) -> None:
    with pool.connection() as conn:
        conn.execute("delete from rate_events where key = %s", (f"fail:{account_key}",))


def check_send_limit(key: str, ip: str) -> None:
    """At most OTP_SENDS_PER_WINDOW codes per phone/account per window (stops SMS/WhatsApp bombing)."""
    if _count(f"send:{key}", LOCK_MINUTES) >= OTP_SENDS_PER_WINDOW or \
            _count(f"sendip:{ip}", LOCK_MINUTES) >= IP_FAILURES:
        raise HTTPException(429, {"code": "TOO_MANY_CODES",
                                  "message": f"Too many codes asked for. Try again in {LOCK_MINUTES} minutes."})
    _record(f"send:{key}", f"sendip:{ip}")


# ---------------------------------------------------------------- audit log

_AUDIT_SQL = """insert into audit_log (actor_id, actor_role, actor_name, action, target_type, target_id,
                                       patient_id, ip, detail)
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""


def _audit_row(user, action, target_type, target_id, patient_id, ip, detail):
    user = user or {}
    return (user.get("sub"), user.get("role"), user.get("name"), action, target_type,
            str(target_id) if target_id is not None else None,
            patient_id if patient_id is not None else user.get("patient_id"), ip, json.dumps(detail or {}))


def audit(conn, user: dict | None, action: str, *, target_type: str | None = None, target_id=None,
          patient_id: str | None = None, ip: str | None = None, detail: dict | None = None) -> None:
    """Audit inside the request's transaction: saved together with the change it records."""
    conn.execute(_AUDIT_SQL, _audit_row(user, action, target_type, target_id, patient_id, ip, detail))


def audit_now(user: dict | None, action: str, **kw) -> None:
    """Audit that must survive the request failing (e.g. a failed login)."""
    try:
        with pool.connection() as conn:
            audit(conn, user, action, **kw)
    except Exception:  # never let audit failure hide the real answer
        log.exception("audit write failed: %s", action)
