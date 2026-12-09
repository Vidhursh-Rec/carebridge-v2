"""Patient manages their family: one-time invites (shared on WhatsApp), revoke, remove.
Also: consent records (DPDP) and withdrawing consent."""
from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import require_roles, revoke_sessions
from app.config import INVITE_LINK_BASE, INVITE_TTL_HOURS, PUBLIC_BASE_URL
from app.db import get_conn
from app.security import audit, client_ip, format_code, hash_secret, mask_phone, new_code

router = APIRouter(tags=["family"])
patient_only = require_roles("patient")

MAX_ACTIVE_INVITES = 5
MAX_FAMILY = 10

_SHARE = {
    "en": "Join me on CareBridge to help with my medicines. Open the CareBridge app, choose \"I'm family\" "
          "and enter this invite code: {code}\nOr tap: {link}\nThe code works once and expires in {hours} hours.",
    "ta": "என் மருந்துகளுக்கு உதவ CareBridge-இல் சேருங்கள். CareBridge செயலியைத் திறந்து \"நான் குடும்பத்தினர்\" "
          "என்பதைத் தேர்ந்து இந்தக் குறியீட்டை உள்ளிடுங்கள்: {code}\nஅல்லது: {link}\nஇது ஒருமுறை மட்டும், {hours} மணி நேரத்தில் காலாவதியாகும்.",
    "hi": "मेरी दवाइयों में मदद के लिए CareBridge से जुड़ें। CareBridge ऐप खोलें, \"मैं परिवार से हूँ\" चुनें "
          "और यह इनवाइट कोड डालें: {code}\nया टैप करें: {link}\nयह कोड एक बार चलेगा और {hours} घंटे में समाप्त होगा।",
}


@router.post("/family/invites")
def create_invite(request: Request, user: dict = Depends(patient_only), conn=Depends(get_conn)):
    pid = user["patient_id"]
    active = conn.execute(
        """select count(*) as n from family_invites where patient_id = %s and used_at is null
             and revoked_at is null and expires_at > now()""", (pid,)).fetchone()["n"]
    if active >= MAX_ACTIVE_INVITES:
        raise HTTPException(429, {"code": "TOO_MANY_INVITES",
                                  "message": "Too many open invites. Cancel one first."})
    if conn.execute("select count(*) as n from family_members where patient_id = %s",
                    (pid,)).fetchone()["n"] >= MAX_FAMILY:
        raise HTTPException(409, {"code": "FAMILY_FULL", "message": f"Up to {MAX_FAMILY} family members"})
    code = new_code()
    inv = conn.execute(
        """insert into family_invites (patient_id, token_hash, expires_at)
           values (%s, %s, now() + make_interval(hours => %s)) returning id, expires_at""",
        (pid, hash_secret(code), INVITE_TTL_HOURS),
    ).fetchone()
    audit(conn, user, "invite.create", target_type="invite", target_id=inv["id"], ip=client_ip(request))
    shown = format_code(code)
    link = f"{PUBLIC_BASE_URL}/l/join/{code}" if PUBLIC_BASE_URL else INVITE_LINK_BASE + code
    lang = user.get("language") if user.get("language") in _SHARE else "en"
    return {"id": str(inv["id"]), "code": shown, "link": link, "expires_at": inv["expires_at"],
            "share_text": _SHARE[lang].format(code=shown, link=link, hours=INVITE_TTL_HOURS)}


@router.get("/family/invites")
def list_invites(user: dict = Depends(patient_only), conn=Depends(get_conn)):
    """Invites without their codes (codes are shown once, at creation)."""
    rows = conn.execute(
        """select i.id, i.created_at, i.expires_at, i.used_at, i.revoked_at, f.name as used_by_name
           from family_invites i left join family_members f on f.id = i.used_by
           where i.patient_id = %s order by i.created_at desc limit 20""", (user["patient_id"],)).fetchall()
    out = []
    for r in rows:
        state = ("used" if r["used_at"] else "revoked" if r["revoked_at"] else "open")
        out.append({**r, "id": str(r["id"]), "state": state})
    return out


@router.delete("/family/invites/{invite_id}")
def revoke_invite(invite_id: str, user: dict = Depends(patient_only), conn=Depends(get_conn)):
    row = conn.execute(
        """update family_invites set revoked_at = now() where id::text = %s and patient_id = %s
             and used_at is null and revoked_at is null returning id""", (invite_id, user["patient_id"])).fetchone()
    if not row:
        raise HTTPException(404, "Invite not found")
    audit(conn, user, "invite.revoke", target_type="invite", target_id=invite_id)
    return {"ok": True}


@router.get("/family/members")
def members(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    rows = conn.execute(
        "select id, name, phone, language, created_at from family_members where patient_id = %s order by created_at",
        (user["patient_id"],)).fetchall()
    return [{**r, "id": str(r["id"]), "phone": mask_phone(r["phone"]), "is_me": str(r["id"]) == user["sub"]}
            for r in rows]


@router.delete("/family/members/{member_id}")
def remove_member(member_id: str, user: dict = Depends(patient_only), conn=Depends(get_conn)):
    """Patient removes a family member: their access ends at once."""
    m = conn.execute("delete from family_members where id::text = %s and patient_id = %s returning id, name",
                     (member_id, user["patient_id"])).fetchone()
    if not m:
        raise HTTPException(404, "Family member not found")
    revoke_sessions(conn, "family", str(m["id"]))
    conn.execute("update consents set withdrawn_at = now() where subject_role = 'family' and subject_id = %s "
                 "and withdrawn_at is null", (str(m["id"]),))
    audit(conn, user, "family.remove", target_type="family_member", target_id=m["id"], detail={"name": m["name"]})
    return {"ok": True}


# ---------------------------------------------------------------- consent (DPDP)

@router.get("/me/consents")
def my_consents(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    return conn.execute(
        """select purpose, notice_version, language, granted_at, withdrawn_at from consents
           where subject_role = %s and subject_id = %s order by granted_at desc""",
        (user["role"], user["sub"])).fetchall()


@router.post("/me/consents/withdraw")
def withdraw_consent(user: dict = Depends(require_roles("patient", "family")), conn=Depends(get_conn)):
    """Withdrawing consent ends access on every device. A family member is removed; a patient's
    plan stays with the hospital (medical record) but the app stops working until a new QR claim."""
    conn.execute("update consents set withdrawn_at = now() where subject_role = %s and subject_id = %s "
                 "and withdrawn_at is null", (user["role"], user["sub"]))
    revoke_sessions(conn, user["role"], user["sub"])
    if user["role"] == "family":
        conn.execute("delete from family_members where id::text = %s", (user["sub"],))
    else:
        conn.execute("update patients set phone = null, claimed_at = null where id = %s", (user["sub"],))
    audit(conn, user, "consent.withdraw")
    return {"ok": True}
