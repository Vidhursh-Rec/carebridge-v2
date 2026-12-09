"""Tokens and sessions.

Access token: JWT, ACCESS_TOKEN_MINUTES long, carries the session id as `jti`; every request
checks the session is still open, so logout / removing a family member / withdrawing consent
ends access at once.
Refresh token: random, stored hashed, rotated on every use. Using an old refresh token again
(a stolen copy) ends the whole session.
"""
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.types.json import Jsonb

from app.config import ACCESS_TOKEN_MINUTES, JWT_SECRET, REFRESH_DAYS_PATIENT, REFRESH_HOURS_STAFF
from app.db import get_conn
from app.security import hash_secret

_bearer = HTTPBearer(auto_error=False)
STAFF_ROLES = ("doctor", "management")


def _unauthorized(code: str, message: str) -> HTTPException:
    return HTTPException(401, {"code": code, "message": message})


def make_access_token(claims: dict, session_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({**claims, "jti": session_id, "iat": now, "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES)},
                      JWT_SECRET, algorithm="HS256")


def start_session(conn, claims: dict) -> dict:
    """New session for claims {sub, role, name, patient_id?, language}. Returns the login response."""
    refresh = secrets.token_urlsafe(32)
    life = timedelta(hours=REFRESH_HOURS_STAFF) if claims["role"] in STAFF_ROLES else timedelta(days=REFRESH_DAYS_PATIENT)
    sid = conn.execute(
        """insert into sessions (subject_id, role, patient_id, claims, refresh_hash, expires_at)
           values (%s, %s, %s, %s, %s, now() + %s) returning id""",
        (claims["sub"], claims["role"], claims.get("patient_id"), Jsonb(claims), hash_secret(refresh), life),
    ).fetchone()["id"]
    return session_response(claims, str(sid), refresh)


def session_response(claims: dict, session_id: str, refresh: str) -> dict:
    return {"token": make_access_token(claims, session_id), "refresh_token": refresh,
            "expires_in": ACCESS_TOKEN_MINUTES * 60,
            "id": claims["sub"], **{k: v for k, v in claims.items() if k != "sub"}}


def refresh_session(conn, refresh: str) -> dict:
    h = hash_secret(refresh or "")
    s = conn.execute("select * from sessions where refresh_hash = %s for update", (h,)).fetchone()
    if not s:
        # An old, already-rotated token: someone kept a copy. End that session for safety.
        stolen = conn.execute(
            "update sessions set revoked_at = now() where prev_refresh_hash = %s and revoked_at is null returning id",
            (h,),
        ).fetchone()
        if stolen:
            conn.commit()
        raise _unauthorized("SESSION_ENDED", "Please log in again")
    if s["revoked_at"] or s["expires_at"] <= datetime.now(timezone.utc):
        raise _unauthorized("SESSION_ENDED", "Please log in again")
    new_refresh = secrets.token_urlsafe(32)
    conn.execute(
        """update sessions set refresh_hash = %s, prev_refresh_hash = %s, last_used_at = now() where id = %s""",
        (hash_secret(new_refresh), h, s["id"]),
    )
    return session_response(s["claims"], str(s["id"]), new_refresh)


def revoke_sessions(conn, role: str, subject_id: str) -> None:
    conn.execute("update sessions set revoked_at = now() where role = %s and subject_id = %s and revoked_at is null",
                 (role, subject_id))


def check_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), conn=Depends(get_conn)) -> dict:
    if not cred:
        raise _unauthorized("NO_TOKEN", "Please log in")
    try:
        claims = jwt.decode(cred.credentials, JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "jti"]})
    except jwt.ExpiredSignatureError:
        raise _unauthorized("TOKEN_EXPIRED", "Session expired")
    except jwt.PyJWTError:
        raise _unauthorized("BAD_TOKEN", "Invalid token")
    s = conn.execute("select revoked_at, expires_at from sessions where id::text = %s", (claims["jti"],)).fetchone()
    if not s or s["revoked_at"] or s["expires_at"] <= datetime.now(timezone.utc):
        raise _unauthorized("SESSION_ENDED", "Please log in again")
    return claims


def require_roles(*roles: str):
    def dep(user: dict = Depends(current_user)) -> dict:
        if user.get("role") not in roles:
            raise HTTPException(403, "Not allowed for this role")
        return user

    return dep
